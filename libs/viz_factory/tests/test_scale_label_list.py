"""Names for a legend or an axis given as a plain list are refused at the drawing: the list does not say which value each name belongs to (FOR_EVE item 557).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_scale_label_list.py -q
"""
import polars as pl
import pytest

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
    assert "labels: {'R': 'Resistant', 'S': 'Susceptible'}" in told and "check that each name" in told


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
