"""A plot id may hold a hyphen (D-1344, interim under D-1343): check, BLUEPRINT form, build, HOME element id and export; a space stays refused.

Also reports what two table ids that differ only by `-` and `_` do in one recipe (they get the same default completion marker): see `test_table_ids_a_dash_b_and_a_underscore_b`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plot_id_hyphen.py -q
"""
import copy
import io
import zipfile

import polars as pl
import pytest

from app.handlers.home_theater import _bid
from app.tests import test_same_plot_id_two_recipes as base
from app.tests.test_same_plot_id_two_recipes import TwoRecipes, export, plot_rows
from utils import portable_names
from utils.table_keys import clear_data_analysis_recipe_cache

PLOT = "my-plot-2"
_ORIGINAL_TEXT = base.recipe_text


def _hyphen_text(recipe_id: str) -> str:
    text = _ORIGINAL_TEXT(recipe_id)
    assert "      p:\n" in text
    return text.replace("      p:\n", f"      {PLOT}:\n")


class HyphenRecipes(TwoRecipes):
    def write_data_analysis_recipe(self, **_ignored) -> None:
        base.recipe_text = _hyphen_text
        try:
            super().write_data_analysis_recipe()
        finally:
            base.recipe_text = _ORIGINAL_TEXT


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def test_the_one_definition_accepts_a_hyphen_and_refuses_a_space_a_capital_and_a_leading_hyphen():
    for good in ("my-plot", "a-b-c", "plot-1", "a-"):
        assert portable_names.is_snake(good), good
        assert portable_names.slug_problem(good, "plot") is None, good
    for bad in ("a b", "My-plot", "-a", "_a", "1-a", "a--b ", ""):
        assert not portable_names.is_snake(bad), bad
        assert portable_names.slug_problem(bad, "plot"), bad


def test_the_page_element_id_of_a_hyphenated_plot_id_has_no_hyphen():
    token = _bid(PLOT)
    assert "-" not in token and token != PLOT
    assert portable_names.from_ascii_token(token) == PLOT
    assert _bid("my-plot") != _bid("my_plot"), "two plot ids stay two element ids"


def test_the_recipe_check_and_the_blueprint_form_give_one_verdict_for_a_plot_id():
    import yaml
    from utils import recipe_check
    for pid in ("my-plot-2", "a-b", "my plot", "My-plot", "-a", "a_b"):
        recipe = yaml.safe_load(_hyphen_text("tiny").replace(PLOT, pid))
        codes = recipe_check.check_recipe(recipe, file_stem="tiny").codes()
        refused_by_check = "P03" in codes or "N01" in codes
        assert refused_by_check == bool(portable_names.slug_problem(pid, "plot")), (pid, codes)
        if pid in ("my-plot-2", "a-b", "a_b"):
            assert not refused_by_check, (pid, codes)
        else:
            assert "P03" in codes, (pid, codes)


def test_a_hyphenated_plot_id_goes_through_build_and_export_with_its_file_names(tmp_path, monkeypatch):
    world = HyphenRecipes(tmp_path)
    for rid in ("tiny", "other"):
        members = export(world, monkeypatch, rid)
        assert f"C/plots/{PLOT}.png" in members, sorted(members)
        rows = pl.read_csv(io.BytesIO(members[f"C/T3_data_{PLOT}.tsv"]), separator="\t", infer_schema_length=0)["sample_id"].to_list()
        assert rows == base.OWN_ROWS[rid], rid


def test_table_ids_a_dash_b_and_a_underscore_b(tmp_path):
    """REPORT ONLY (nothing is changed): what the recipe check says when `a-b` and `a_b` are two tables of one recipe."""
    from utils import recipe_check
    import yaml
    recipe = yaml.safe_load(_ORIGINAL_TEXT("tiny"))
    first = recipe["data_schemas"]["T"]
    recipe["data_schemas"] = {"a-b": copy.deepcopy(first), "a_b": copy.deepcopy(first)}
    from utils import id_completion
    for tid in recipe["data_schemas"]:
        recipe["data_schemas"][tid]["completion"]["marker"] = id_completion.default_marker(tid)
    recipe["joins"]["C"]["ingredients"] = [{"dataset_id": "a-b"}]
    result = recipe_check.check_recipe(recipe, file_stem="tiny")
    e06 = [p.message for p in result.problems if p.code == "E06"]
    print("TABLE-ID-PAIR:", e06)
    assert e06, "a-b and a_b get one default marker: the check refuses it as E06 (a recipe maker must name one marker)"
