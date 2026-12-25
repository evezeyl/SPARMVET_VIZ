"""Names for a legend or an axis given as a plain list are refused at the drawing: the list does not say which value each name belongs to (FOR_EVE item 557).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_scale_label_list.py -q
"""
import re

import polars as pl
import pytest
import yaml

from utils.errors import VisualizationError
from utils.scale_labels import label_list_refusal
from viz_factory.viz_factory import VizFactory

DATA = pl.DataFrame({"result": ["S", "R", "S"], "n": [2, 4, 8]})


def render(mapping, layer_name, **params):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": [
        {"name": "plotnine_geom_bar" if "y" not in mapping else "plotnine_geom_point"}, {"name": layer_name, "params": params}]}}}
    return VizFactory().render(DATA, recipe, "p")


@pytest.mark.parametrize("scale, aesthetic", [("plotnine_scale_fill_manual", "fill"), ("plotnine_scale_fill_discrete", "fill"), ("plotnine_scale_x_discrete", "x")])
def test_a_plain_list_is_refused_and_the_message_shows_what_to_write(scale, aesthetic):
    extra = {"values": ["red", "blue"]} if scale.endswith("manual") else {}
    mapping = {"x": "result", "fill": "result"} if aesthetic == "fill" else {"x": "result"}
    with pytest.raises(VisualizationError) as refused:
        render(mapping, scale, labels=["Resistant", "Susceptible"], **extra)
    told = str(refused.value)
    assert 'labels: {<value 1>: "Resistant", <value 2>: "Susceptible"}' in told and 'The values of the data are: "R", "S"' in told


def test_a_list_on_a_number_axis_without_breaks_is_refused():
    with pytest.raises(VisualizationError, match="list of names"):
        render({"x": "result", "y": "n"}, "plotnine_scale_y_continuous", labels=["low", "high"])


@pytest.mark.parametrize("params", [{"labels": {"R": "Resistant", "S": "Susceptible"}}, {"breaks": ["R", "S"], "labels": ["Resistant", "Susceptible"]}, {}])
def test_names_that_are_paired_in_the_recipe_are_drawn(params):
    render({"x": "result"}, "plotnine_scale_x_discrete", **params).draw()


@pytest.mark.parametrize("name, params", [
    ("plotnine_scale_fill_discrete", {"labels": ["a", "b"], "limits": ["R", "S"]}),        # limits say the order of the values, not the pairing with breaks
    ("plotnine_scale_fill_discrete", {"labels": ["a", "b"], "breaks": ["R"]}),             # other number of breaks
    ("modif_scale_y_continuous", {"labels": ["a"], "breaks": 4}),
    ("plotnine_scale_fill_discrete", {"labels": []}),
])
def test_the_rule_refuses(name, params):
    assert label_list_refusal(name, params) is not None


@pytest.mark.parametrize("name, params", [
    ("plotnine_geom_text", {"labels": ["a"]}),                                  # not a scale
    ("plotnine_scale_fill_discrete", {"labels": False}),
    ("plotnine_scale_fill_discrete", {"labels": "percent_format"}),
    ("plotnine_scale_fill_discrete", {"labels": ["a"], "breaks": ["R"]}),
])
def test_the_rule_allows(name, params):
    assert label_list_refusal(name, params) is None


NAMES = ["Resistant\nfully", 'a "quoted" \\ name: {1}', "yes", "100", "naïve café \U0001F600", " spaced ", "tab\there", "no\x85break", "#x"]


def written_form(told):
    """The line of YAML that a message suggests, as a person copies it, with the values in the places it leaves."""
    return re.search(r"labels: (\{.*\})", told, flags=re.S).group(1)


@pytest.mark.parametrize("name", NAMES)
def test_the_suggested_line_is_read_back_by_yaml_with_the_same_names(name):
    what, fix = label_list_refusal("plotnine_scale_x_discrete", {"labels": [name, "other"]}, ["R", "S"])
    line = written_form(fix.split(". The values")[0]).replace("<value 1>", '"R"').replace("<value 2>", '"S"')
    assert "\n" not in line and yaml.safe_load(line) == {"R": name, "S": "other"}


def test_the_values_listed_are_read_back_too():
    values = ["a\nb", "S", True, 3]
    _, fix = label_list_refusal("plotnine_scale_x_discrete", {"labels": ["a"]}, values)
    assert yaml.safe_load("[" + fix.split("The values of the data are: ")[1] + "]") == values


@pytest.mark.parametrize("levels", [["lo", "hi"], ["hi", "lo"]])
def test_no_name_is_paired_with_a_value_of_an_ordered_column(levels):
    data = DATA.with_columns(result=pl.Series(["lo", "hi", "lo"], dtype=pl.Enum(levels)))
    recipe = {"plots": {"p": {"mapping": {"x": "result"}, "layers": [{"name": "plotnine_geom_bar"},
                                                                  {"name": "plotnine_scale_x_discrete", "params": {"labels": ["N1", "N2"]}}]}}}
    with pytest.raises(VisualizationError) as refused:
        VizFactory().render(data, recipe, "p")
    told = str(refused.value)
    assert '{<value 1>: "N1", <value 2>: "N2"}' in told and '"lo": ' not in told and '"hi": ' not in told


@pytest.mark.parametrize("text", ["[A, B]", "{R: Resistant}"])
def test_a_text_written_for_labels_is_not_told_to_write_a_list(text):
    with pytest.raises(VisualizationError) as refused:
        render({"x": "result"}, "plotnine_scale_x_discrete", labels=text)
    told = str(refused.value)
    assert "labels: [" not in told and yaml.safe_load(written_form(told).replace("<value 1>", "R").replace("<value 2>", "S")) == {"R": "name 1", "S": "name 2"}
