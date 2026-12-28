"""The texts beside a figure, `figure_caption` and `figure_remarks` (D-1961 to D-1963): what the recipe check accepts and says.

# @deps
# consumes: libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/recipe_spec.yaml
# @end_deps
"""
import pytest

from app.shared.catalogues import checker_catalogs
from app.tests.test_checker_names_what_a_component_is import _recipe
from utils.recipe_check import check_recipe, plot_keys

CATALOGS = checker_catalogs()
COL = {"name": "plotnine_geom_col", "params": {}}
HOSTILE = '<img src=x onerror=alert(1)> **bold** [link](javascript:alert(1))'


def problems(*layers, defaults=None, **entry):
    raw = _recipe(COL)
    raw["analysis_groups"]["g"]["plots"]["p"]["layers"] = [{"name": "plotnine_geom_point"}, *layers]
    plot = raw["analysis_groups"]["g"]["plots"]["p"]
    plot.pop("target_dataset")
    plot.update({"from": "A"}, **entry)
    if defaults is not None:
        raw["plot_defaults"] = {"layers": defaults}
    return check_recipe(raw, catalogs=CATALOGS).problems


def codes(found, *wanted):
    return [(p.code, p.path.split(".plots.")[-1]) for p in found if p.code in wanted]


def layer(name, **params):
    return {"name": name, "params": params}


def test_both_keys_belong_to_the_entry_not_to_the_plot_library():
    entry, content = plot_keys()
    assert {"figure_caption", "figure_remarks"} <= set(entry)
    assert not {"figure_caption", "figure_remarks"} & set(content)


@pytest.mark.parametrize("entry", [
    {"figure_caption": "Isolates by country, with a comma."},
    {"figure_remarks": ["Each dot is one isolate, coloured by country.", HOSTILE]},
    {"figure_remarks": []},
    {"figure_caption": "A caption.\nOn two lines.", "figure_remarks": ["One."]},
])
def test_accepted(entry):
    assert codes(problems(**entry), "P01", "D01") == []


@pytest.mark.parametrize("key, value", [
    ("figure_caption", ["a", "b"]), ("figure_caption", 3), ("figure_caption", "  "), ("figure_caption", None),
    ("figure_remarks", "one sentence"), ("figure_remarks", [1]), ("figure_remarks", ["ok", ""]), ("figure_remarks", {"a": "b"}), ("figure_remarks", None),
])
def test_wrong_type_refused(key, value):
    assert codes(problems(**{key: value}), "P01") == [("P01", f"p.{key}")]


def test_a_text_cut_by_an_unquoted_hash_is_said():
    found = problems(figure_caption="Counts (see item", figure_remarks=["Fine.", "Cut (item"])
    assert codes(found, "D01") == [("D01", "p.figure_caption"), ("D01", "p.figure_remarks[2]")]
    assert "figure_caption" in next(p for p in found if p.code == "D01").message


@pytest.mark.parametrize("component, params, key", [
    ("plotnine_labs", {"caption": "x"}, "caption"),
    ("plotnine_labs", {"subtitle": "x"}, "subtitle"),
    ("plotnine_ggtitle", {"title": "t", "subtitle": "x"}, "subtitle"),
    ("modif_ggtitle", {"title": "t", "subtitle": "x"}, "subtitle"),
])
def test_text_inside_the_picture_is_an_advice_that_names_the_keys(component, params, key):
    found = [p for p in problems(layer(component, **params)) if p.code == "PS17"]
    assert [p.path.split(".plots.")[-1] for p in found] == [f"p.layers[2].params.{key}"]
    assert found[0].severity == "A" and "figure_caption" in found[0].fix and "figure_remarks" in found[0].fix


def test_text_inside_the_picture_from_plot_defaults_is_said_too():
    assert codes(problems(defaults=[layer("plotnine_labs", caption="x")]), "PS17") == [("PS17", "plot_defaults.layers[1].params.caption")]


@pytest.mark.parametrize("params", [{"title": "t", "x": "y"}, {"caption": ""}, {"subtitle": None}])
def test_no_advice_without_a_text_in_the_picture(params):
    assert codes(problems(layer("plotnine_labs", **params)), "PS17") == []
