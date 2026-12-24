"""Labels given by name that do not pair with the values of the data are reported with the pairing (D-0278 point 3)."""
from decimal import Decimal

import polars as pl
import pytest

from viz_factory.viz_factory import VizFactory, plot_warnings

DATA = pl.DataFrame({"g": ["r", "s", "s"], "n": [1, 2, 3]})


def warnings_of(*scales, mapping=None, data=DATA):
    recipe = {"plots": {"p": {"mapping": mapping or {"x": "g", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}, *scales]}}}
    return [w.problem for w in plot_warnings(VizFactory().render(data, recipe, "p")) if "do not pair" in w.problem]


def scale(labels, name="plotnine_scale_fill_discrete", **params):
    return {"name": name, "params": {"labels": labels, **params}}


def test_wrong_capital_and_missing_label_are_reported_with_the_pairing():
    found = warnings_of(scale({"R": "Resistant", "s": "Susceptible"}))
    assert len(found) == 1
    text = found[0]
    assert "no value of the data has the name 'R' (the data writes 'r')" in text
    assert "no label and are written as they are: 'r'" in text
    assert "'r' -> (no label), 's' -> 'Susceptible'" in text


@pytest.mark.parametrize("scales", [
    [scale({"r": "Resistant", "s": "Susceptible"})],
    [scale(["Resistant", "Susceptible"])],                                  # a list is paired by place, not by name
    [scale({"r": "Resistant"}, breaks=["r"])],                              # the value without a label is not in the legend
    [scale({"r": "Resistant", "s": "S", "i": "I"}, limits=["r", "i", "s"])],   # a value the limits add to the legend
    [scale({"R": "x"}), scale({"r": "Resistant", "s": "S"})],               # plotnine keeps the last scale of an aesthetic
    [],
])
def test_labels_that_pair_say_nothing(scales):
    assert warnings_of(*scales) == []


def test_the_colour_spelling_and_a_layer_mapping_are_read():
    found = warnings_of(scale({"R": "x", "s": "y"}, name="plotnine_scale_colour_discrete"), mapping={"x": "g", "colour": "g"})
    assert len(found) == 1 and "color scale" in found[0]


def test_a_column_of_numbers_is_not_compared():
    assert warnings_of(scale({"a": "b"}, name="modif_scale_x_continuous"), mapping={"x": "n"}) == []


@pytest.mark.parametrize("column, labels, said", [
    ([True, False], {"True": "Yes"}, "'True' (it is text and the data hold true or false: write it true)"),
    (["1", "2"], {1: "one"}, "name 1 (it is a number and the data hold text: write it '1')"),
    (["1.5", "2.5"], {1.5: "x"}, "name 1.5 (it is a number and the data hold text: write it '1.5')"),
    ([Decimal("1.5"), Decimal("2.5")], {"1.5": "x"}, "'1.5' (it is text and the data hold a number: write it 1.5)"),
    ([Decimal("0.1"), Decimal("0.2")], {"0.1": "x"}, "turn the column into text"),
])
def test_a_name_of_another_kind_than_the_value_is_said_so(column, labels, said):
    found = warnings_of(scale(labels, name="plotnine_scale_x_discrete"), mapping={"x": "g"}, data=pl.DataFrame({"g": column}))
    assert len(found) == 1 and said in found[0]
    assert "the data writes" not in found[0]


@pytest.mark.parametrize("column, labels", [([True, False], {True: "Yes", False: "No"}), ([Decimal("1.5")], {1.5: "x"})])
def test_names_of_the_kind_of_the_values_say_nothing(column, labels):
    assert warnings_of(scale(labels, name="plotnine_scale_x_discrete"), mapping={"x": "g"}, data=pl.DataFrame({"g": column})) == []
