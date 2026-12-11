"""BP-S11c-GATE-TEST: HOME's full data check after an input-field edit of `utils.recipe_edit` (design 2.5: "HOME's gate gives the same verdict").

The edits are made, as BLUEPRINT makes them (`change_for` + `Journal.commit`), on a COPY of the demo recipe under `tmp_path`; then the real
`check_data_analysis_recipe_data` (id completion, tier-1 steps included) runs on that copy. What is checked: a type change the data allows passes; one the
data refuses refuses that FILE with the column and the values named; deleting a field a tier-1 step uses is reported, never passed silently.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_edit_home_gate.py -q

# @deps
# consumes: app/modules/home_data_check.py, libs/utils/src/utils/recipe_edit.py
# doc: tmpAI/reports/bp-s11c_review.md (point 5)
# @end_deps
"""
import contextlib
import io
import shutil
from pathlib import Path

import pytest

from app.modules.home_data_check import check_data_analysis_recipe_data
from utils.recipe_edit import Journal, change_for, delete_field, set_field_type
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.listed_data import copy_listing

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "testing" / "recipes"
NAME = "1_test_data_ST22_dummy"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def edited_check(tmp_path, edit):
    """Copy the demo recipe (file, example-data file, fragments) into tmp_path, commit `edit` on the copy, run HOME's data check on it."""
    shutil.copytree(SOURCE / NAME, tmp_path / NAME)
    shutil.copy(SOURCE / f"{NAME}.yaml", tmp_path / f"{NAME}.yaml")
    copy_listing(SOURCE / f"{NAME}.data.yaml", tmp_path / f"{NAME}.data.yaml")      # the paths are written again from the copy's folder (D-1148)
    recipe = tmp_path / f"{NAME}.yaml"
    Journal(tmp_path, tmp_path / "journal").commit(change_for(recipe, edit, change_shared=True))
    with contextlib.redirect_stdout(io.StringIO()):
        # the paths of the example-data file are relative to the recipe's folder, and name files inside the project
        return check_data_analysis_recipe_data(recipe, with_ids=False, example_base=ROOT)


def test_the_demo_copy_passes_before_any_edit(tmp_path):
    shutil.copytree(SOURCE / NAME, tmp_path / NAME)
    shutil.copy(SOURCE / f"{NAME}.yaml", tmp_path / f"{NAME}.yaml")
    copy_listing(SOURCE / f"{NAME}.data.yaml", tmp_path / f"{NAME}.data.yaml")
    with contextlib.redirect_stdout(io.StringIO()):
        assert check_data_analysis_recipe_data(tmp_path / f"{NAME}.yaml", with_ids=False, example_base=ROOT).problems == []


def test_a_type_the_data_allows_passes_the_full_check(tmp_path):
    # total_reads holds whole numbers in the file: Float64 -> Int64 loses nothing
    assert edited_check(tmp_path, set_field_type(("data_schemas", "FastP"), "total_reads", "Int64")).problems == []


def test_a_type_the_data_refuses_refuses_that_file_with_a_plain_reason(tmp_path):
    problems = edited_check(tmp_path, set_field_type(("data_schemas", "FastP"), "gc_content", "Int64")).problems
    own = [p for p in problems if p.table == "FastP"]
    assert len(own) == 1 and own[0].kind == "wrong_file"                   # the file is refused, not the recipe
    assert "gc_content" in own[0].problem and "declared as Int64" in own[0].problem and "0.50" in own[0].problem


@pytest.mark.parametrize("field", ["phenotype", "ST"])
def test_deleting_a_field_a_tier1_step_uses_is_reported_not_passed_silently(tmp_path, field):
    # the tier 1 of Summary unpivots, explodes and de-duplicates on these columns
    problems = edited_check(tmp_path, delete_field(("data_schemas", "Summary"), field)).problems
    assert problems, "a deleted field that a step uses must be reported"
    assert any(p.table == "Summary" and f'"{field}" not found' in p.problem for p in problems)


def test_deleting_a_field_no_step_uses_passes(tmp_path):
    assert edited_check(tmp_path, delete_field(("data_schemas", "FastP"), "gc_content")).problems == []
