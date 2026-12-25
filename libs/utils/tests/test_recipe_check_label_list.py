"""PS04: the recipe check refuses names for a scale given as a plain list (FOR_EVE item 557).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_label_list.py -q
"""
import pytest

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid

SCALES = {**CATALOGS, "components": CATALOGS["components"] | {"plotnine_scale_fill_discrete"},
          "component_arguments": {**CATALOGS["component_arguments"], "plotnine_scale_fill_discrete": {"labels", "breaks"}}}


def problems(raw):
    return [p for p in check_recipe(raw, catalogs=SCALES).problems if p.path.endswith("params.labels")]


def layer(**params):
    return {"name": "plotnine_scale_fill_discrete", "params": params}


def test_a_list_in_a_plot_is_an_error_with_what_to_write():
    raw = valid()
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append(layer(labels=["A", "B"]))
    (problem,) = problems(raw)
    assert problem.severity == "E" and problem.code == "PS04" and 'labels: {<value 1>: "A", <value 2>: "B"}' in problem.fix


def test_a_list_in_plot_defaults_is_an_error_too():
    raw = valid()
    raw["plot_defaults"] = {"layers": [layer(labels=["A"])]}
    assert [p.severity for p in problems(raw)] == ["E"]


@pytest.mark.parametrize("params", [{"labels": {"a": "A"}}, {"labels": ["A"], "breaks": ["a"]}])
def test_paired_names_have_no_problem(params):
    raw = valid()
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"].append(layer(**params))
    assert problems(raw) == []
