"""A text where plotnine takes a list is found by the recipe check too, before the plot is drawn, with the same words as the plot factory (ADR-106 V4).

The set of parameters is the one `viz_factory.arguments.list_only_catalog` reads from plotnine; `app.shared.catalogues.checker_catalogs` hands it to the checker.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_text_where_a_list_is_meant_recipe.py -q

# @deps
# consumes: app/shared/catalogues.py (checker_catalogs), libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/list_params.py
# @end_deps
"""
import pytest

from app.shared.catalogues import checker_catalogs
from app.tests.test_checker_names_what_a_component_is import _recipe
from utils.list_params import text_for_list
from utils.recipe_check import check_recipe

CATALOGS = checker_catalogs()


def problems_of(layer):
    return [p for p in check_recipe(_recipe(layer), "run", catalogs=CATALOGS, file_stem="r").problems if p.code == "PS04" and "list there" in p.message]


def test_the_catalogue_carries_the_parameters_read_from_plotnine():
    assert {"limits", "breaks"} <= CATALOGS["component_list_only"]["plotnine_scale_x_discrete"]
    assert "plotnine_geom_point" not in CATALOGS["component_list_only"]


def test_the_recipe_check_refuses_a_text_for_a_list_naming_the_place_and_the_fix():
    found = problems_of({"name": "plotnine_scale_x_discrete", "params": {"limits": "abc"}})
    assert len(found) == 1
    assert "limits" in found[0].path and "'abc'" in found[0].message and "limits: [abc]" in found[0].fix


@pytest.mark.parametrize("params", [{"limits": ["a", "b"]}, {"limits": None}, {"breaks": True}, {"labels": {"a": "A"}}, {"name": "x"}])
def test_what_is_not_a_text_for_a_list_is_not_refused(params):
    assert problems_of({"name": "plotnine_scale_x_discrete", "params": params}) == []


def test_a_text_plotnine_means_is_not_refused():
    assert problems_of({"name": "plotnine_scale_x_continuous", "params": {"trans": "sqrt"}}) == []
    assert problems_of({"name": "plotnine_facet_wrap", "params": {"facets": "h"}}) == []
    assert problems_of({"name": "plotnine_scale_x_datetime", "params": {"breaks": "1 month"}}) == []


def test_the_check_and_the_factory_use_one_function_so_the_words_are_equal():
    """The recipe check puts the problem and the fix of `utils.list_params.text_for_list` in its message unchanged."""
    problem, fix = text_for_list("plotnine_scale_x_discrete", "limits", "abc", ["limits"])
    found = problems_of({"name": "plotnine_scale_x_discrete", "params": {"limits": "abc"}})[0]
    assert found.message == problem and found.fix == fix
    assert text_for_list("c", "limits", "abc", []) is None and text_for_list("c", "limits", ["abc"], ["limits"]) is None


def test_the_recipe_check_refuses_a_text_in_plotnine_lims():
    found = problems_of({"name": "plotnine_lims", "params": {"x": "cb"}})
    assert len(found) == 1 and "'cb'" in found[0].message and "two or more values" in found[0].fix
    assert problems_of({"name": "plotnine_lims", "params": {"x": ["c", "b"]}}) == []


def test_the_recipe_check_refuses_a_text_in_another_component_with_free_names():
    assert CATALOGS["component_arguments"]["plotnine_annotation_stripes"] is None
    assert len(problems_of({"name": "plotnine_annotation_stripes", "params": {"fill": "red"}})) == 1
