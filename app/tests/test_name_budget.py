"""D-1117: a recipe whose names would make a stored path longer than the budget is refused in HOME's gate, in plain words, with the name and by how much.

Decision of where (the evidence): the check depends on the recipe's text and the system only, not on the data, so it belongs to the STRUCTURE gate (`validate_data_analysis_recipe` with
`home_gate`, run at the start and after a change), not to the opening: the recipe then leaves the list and is shown beneath the selector with its reason and contact (rules_data_analysis_recipe_structure.md
section 11a), and nothing is built before it fails at its first write. A problem of the opening (a plot that does not draw) is a problem of the data file and keeps the recipe in the list
(rules_data_engine.md, "The opening of a recipe"); a name too long is the recipe's own fault and is the same every time.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_name_budget.py -q
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.modules import name_budget
from app.shared.gate import validate_data_analysis_recipe
from app.tests.test_every_recipe_follows_the_spec import recipe_folders
from utils import path_length
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]
BUDGET = path_length.USER_DATA_RELATIVE_BUDGET


@pytest.fixture
def on_windows(monkeypatch):
    monkeypatch.setattr(path_length, "on_windows", lambda windows=None: True)


def _long_copy(tmp_path: Path, stem: str) -> Path:
    """The no-joins recipe of the tests, with its id and file name changed to `stem`, in a folder of its own with the fragments it includes."""
    folder = tmp_path / "recipes"
    shutil.copytree(ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy", folder / "1_test_data_ST22_dummy")
    text = (ROOT / "testing" / "recipes" / "3_test_no_joins.yaml").read_text(encoding="utf-8").replace("id: 3_test_no_joins", f"id: {stem}", 1)
    target = folder / f"{stem}.yaml"
    target.write_text(text, encoding="utf-8")
    return target


def test_a_recipe_with_a_very_long_id_is_refused_naming_the_stored_name_and_the_excess(on_windows, tmp_path):
    stem = "a_recipe_id_that_goes_on_" + "and_on_" * 12 + "forever"
    recipe = _long_copy(tmp_path, stem)
    problems = [p for p in validate_data_analysis_recipe(recipe, home_gate=True, name_check=name_budget.name_problem) if p.location == "names"]
    assert len(problems) == 1
    text = problems[0].text()
    raw, _ = load_recipe(recipe)
    path = name_budget.longest_paths(raw, stem)[0]
    over = len(path[1]) - BUDGET
    assert over > 0 and f"{over} more than the {BUDGET}" in text and path[0] in text and "Shorten the recipe id" in text and f"at least {over}" in text


def test_a_long_id_is_refused_on_every_system_not_only_on_windows(tmp_path, monkeypatch):
    long_stem = "a_recipe_id_that_goes_on_" + "and_on_" * 12 + "forever"
    short = _long_copy(tmp_path, "short_one")
    assert [p for p in validate_data_analysis_recipe(short, home_gate=True, name_check=name_budget.name_problem) if p.location == "names"] == []
    monkeypatch.setattr(path_length, "on_windows", lambda windows=None: False)      # D-1120: Linux and Mac refuse it too, with the same sentence
    assert len([p for p in validate_data_analysis_recipe(_long_copy(tmp_path / "x", long_stem), home_gate=True, name_check=name_budget.name_problem) if p.location == "names"]) == 1


def test_the_limit_is_exact_a_path_at_the_budget_passes_and_one_character_more_is_refused():
    """D-1348: no room is kept for an `_audit` name any more: the longest stored name of a recipe may be exactly the budget, and one character more is refused."""
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}}}, "analysis_groups": {}}
    base = len(name_budget.longest_paths(raw, "r")[0][1])
    ok = "r" + "x" * (BUDGET - base)
    too_long = ok + "x"
    assert max(len(p) for _, p in name_budget.longest_paths(raw, ok)) == BUDGET and name_budget.name_problem(raw, ok) is None
    problem = name_budget.name_problem(raw, too_long)
    assert problem is not None and "1 more than" in problem[0] and "_audit" not in problem[0] and "Keep recipe, table and plot ids short" in problem[1] and "current_limits.md" not in problem[1]


def test_a_recipe_that_fits_without_a_suffix_but_not_with_the_old_audit_suffix_is_accepted():
    """D-1348, the point of the change: 6 characters (the old `_audit` room) are back. A name at the budget minus 3 used to be refused."""
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}}}, "analysis_groups": {}}
    base = len(name_budget.longest_paths(raw, "r")[0][1])
    near = "r" + "x" * (BUDGET - base - 3)
    assert max(len(p) for _, p in name_budget.longest_paths(raw, near)) == BUDGET - 3 and name_budget.name_problem(raw, near) is None
    assert name_budget.name_problem(raw, near + "x" * 4) is not None and name_budget.name_problem(raw, near + "x" * 3) is None


def test_the_budget_module_and_the_audit_places_keep_no_audit_suffix_room():
    import app.modules.audit_places as places
    assert not hasattr(places, "AUDIT_RECIPE_SUFFIX")
    assert "AUDIT_RECIPE_SUFFIX" not in (ROOT / "app" / "modules" / "name_budget.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("longest, refused", [(BUDGET, False), (BUDGET + 1, True)])
def test_an_original_at_the_budget_is_accepted_and_one_more_refused(tmp_path, longest, refused):
    raw0, _ = load_recipe(_long_copy(tmp_path / "probe", "p"))
    base = len(name_budget.longest_paths(raw0, "p")[0][1]) - 1            # the longest path of a recipe with a 1-character id
    stem = "p" * (longest - base)
    recipe = _long_copy(tmp_path / "real", stem)
    raw, _ = load_recipe(recipe)
    assert len(name_budget.longest_paths(raw, stem)[0][1]) == longest
    names = [p for p in validate_data_analysis_recipe(recipe, home_gate=True, name_check=name_budget.name_problem) if p.location == "names"]
    assert bool(names) is refused


def test_an_id_the_stored_name_rule_refuses_is_not_judged_here(on_windows):
    raw = {"data_schemas": {"T@x": {}}, "analysis_groups": {}}
    assert name_budget.name_problem(raw, "r") is None


def test_a_long_named_t3_id_is_the_name_that_is_reported(on_windows):
    raw = {"data_schemas": {"T": {"tier1": {"steps": []}, "tier2": {"a": {"ui_label": "A", "steps": [{"action": "polars_head", "n": 3}]}},
                                  "tier3": {"q" * 90: {"ui_label": "Q", "from": "a", "steps": [{"action": "polars_head", "n": 2}]}}}},
           "analysis_groups": {"g": {"plots": {"p": {"from": "T"}}}}}
    problem = name_budget.name_problem(raw, "r")
    assert problem is not None and "__T3_" in problem[0]


def _shipped_recipes() -> list[Path]:
    files = [p for folder in recipe_folders() for p in sorted(folder.glob("*.yaml")) if not p.name.endswith(".data.yaml")]
    files += sorted((ROOT / "assets" / "gallery_data").glob("*/data_analysis_recipe.yaml"))
    return files


def test_every_shipped_recipe_and_gallery_example_is_within_the_budget():
    longest = []
    for path in _shipped_recipes():
        raw, _ = load_recipe(path)
        if not isinstance(raw, dict):
            continue
        rid = path.parent.name if path.name == "data_analysis_recipe.yaml" else path.stem
        found = name_budget.longest_paths(raw, rid)
        if found:
            longest.append((len(found[0][1]), path.name, rid))
        assert name_budget.name_problem(raw, rid) is None, (path, found[0])
    assert longest and max(longest)[0] >= 40, "the measurement reads recipes"
