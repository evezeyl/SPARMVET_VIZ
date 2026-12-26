"""Names given to labels and colours, and the values of the data (D-0278 point 3; items 610, 675).

Two readers. `plot_warnings` (HOME, the export) holds a line only for a NEAR-MISS: a name that is almost a value of the data (capitals, spaces at the ends
or doubled), naming both. `plot_name_advices` (BLUEPRINT only) holds the full comparison: names that fit no value and values without a name. The grey-groups
line of a colour (item 689) is a warning of its own and stays.
"""
from decimal import Decimal

import polars as pl
import pytest

from utils.errors import VisualizationError
from viz_factory.label_pairing import gives_names
from viz_factory.viz_factory import VizFactory, plot_name_advices, plot_warnings

DATA = pl.DataFrame({"g": ["r", "s", "s"], "n": [1, 2, 3]})
GREY = "with no colour of their own"


def built(*scales, mapping=None, data=DATA):
    recipe = {"plots": {"p": {"mapping": mapping or {"x": "g", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}, *scales]}}}
    return VizFactory().render(data, recipe, "p")


def home(*scales, **kw):
    return [w.problem for w in plot_warnings(built(*scales, **kw))]


def near(*scales, **kw):
    return [t for t in home(*scales, **kw) if "but the data writes" in t]


def maker(*scales, **kw):
    return [a.text for a in plot_name_advices(built(*scales, **kw))]


def scale(labels, name="plotnine_scale_fill_discrete", **params):
    return {"name": name, "params": {"labels": labels, **params}}


def colours(values, name="plotnine_scale_fill_manual", **params):
    return {"name": name, "params": {"values": values, **params}}


def test_a_near_miss_is_told_to_everybody_and_names_both():
    found = near(scale({"R": "Resistant", "s": "Susceptible"}))
    assert found == ["Plot 'p': In layer 2 (plotnine_scale_fill_discrete), the recipe gives a label for 'R' but the data writes 'r': the label is not used."]
    full = maker(scale({"R": "Resistant", "s": "Susceptible"}))
    assert len(full) == 1
    assert "no value of the data has the name 'R' (the data writes 'r')" in full[0]
    assert "no label and are written as they are: 'r'" in full[0]
    assert "'r' -> (no label), 's' -> 'Susceptible'" in full[0]


@pytest.mark.parametrize("name, value", [("in vitro ", "in vitro"), (" in vitro", "in vitro"), ("in  vitro", "in vitro"), ("in vitro", "in  vitro"), ("In Vitro ", "in vitro")])
def test_capitals_and_spaces_at_the_ends_or_doubled_are_near_misses(name, value):
    found = near(scale({name: "x"}), data=pl.DataFrame({"g": [value, value]}))
    assert len(found) == 1 and repr(name) in found[0] and repr(value) in found[0]


@pytest.mark.parametrize("name, value", [("invitro", "in vitro"), ("in_vitro", "in vitro"), ("in-vitro", "in vitro"), ("Resistnat", "Resistant"), ("R", "Resistant")])
def test_another_difference_is_told_to_the_recipe_maker_only(name, value):
    data = pl.DataFrame({"g": [value, value]})
    assert home(scale({name: "x"}), data=data) == []
    assert len(maker(scale({name: "x"}), data=data)) == 1


@pytest.mark.parametrize("scales", [
    [scale({"r": "Resistant", "s": "S", "i": "I"})],                          # a list written for more data than this month has
    [scale({"r": "Resistant"})],                                              # a value left as the data writes it
    [scale({"r": "Resistant", "R": "Resistant", "s": "S"})],                  # both spellings written: the value of the data has its name
])
def test_a_right_figure_gets_no_line_and_the_recipe_maker_is_told(scales):
    assert home(*scales) == []
    assert len(maker(*scales)) == 1


@pytest.mark.parametrize("scales", [
    [scale({"r": "Resistant", "s": "Susceptible"})],
    [scale({"r": "Resistant"}, breaks=["r"])],                              # the value without a label is not in the legend
    [scale({"r": "Resistant", "s": "S", "i": "I"}, limits=["r", "i", "s"])],   # a value the limits add to the legend
    [scale({"R": "x"}), scale({"r": "Resistant", "s": "S"})],               # plotnine keeps the last scale of an aesthetic
    [colours({"r": "red", "s": "blue"})],
    [colours(["red", "blue"])],                                             # a list has no names
    [],
])
def test_names_that_pair_say_nothing_to_anybody(scales):
    assert home(*scales) == [] and maker(*scales) == []


def test_a_colour_near_miss_names_both_and_the_grey_line_stays():
    said = home(colours({"R": "red", "s": "blue"}))
    assert len(said) == 2
    assert any(GREY in t and "'r'" in t for t in said)
    assert any(t.endswith("the recipe gives a colour for 'R' but the data writes 'r': that colour is not used.") for t in said)
    full = maker(colours({"R": "red", "s": "blue"}))
    assert len(full) == 1 and "the colours of the fill scale do not pair" in full[0] and "drawn in the colour of a missing value: 'r'" in full[0]


def test_a_colour_for_a_category_the_data_do_not_hold_is_for_the_recipe_maker_only():
    extra = colours({"r": "red", "s": "blue", "i": "black"})
    assert home(extra) == []
    full = maker(extra)
    assert len(full) == 1 and "no value of the data has the name 'i', so that colour is not used" in full[0]


def test_a_value_without_a_colour_keeps_the_grey_line_alone():
    said = home(colours({"r": "red"}))
    assert len(said) == 1 and GREY in said[0]


def test_colours_and_labels_of_one_scale_are_both_compared():
    both = colours({"r": "red", "s": "blue", "i": "black"}, labels={"R": "x", "s": "y"})
    assert len(near(both)) == 1 and "a label for 'R'" in near(both)[0]
    assert len(maker(both)) == 2


def test_the_colour_spelling_and_a_layer_mapping_are_read():
    said = near(scale({"R": "x", "s": "y"}, name="plotnine_scale_colour_discrete"), mapping={"x": "g", "colour": "g"})
    assert len(said) == 1
    full = maker(scale({"R": "x", "s": "y"}, name="plotnine_scale_colour_discrete"), mapping={"x": "g", "colour": "g"})
    assert len(full) == 1 and "color scale" in full[0]


def test_a_column_of_numbers_is_not_compared():
    assert maker(scale({"a": "b"}, name="modif_scale_x_continuous"), mapping={"x": "n"}) == []


def test_a_table_with_no_row_says_that_nothing_was_compared():
    empty = DATA.clear()
    full = maker(scale({"r": "x"}), data=empty)
    assert len(full) == 1 and "were not compared with the data: the table holds no value" in full[0]


def test_the_advice_says_which_layer_it_is_on():
    [advice] = plot_name_advices(built(scale({"R": "x"})))
    assert (advice.layer, advice.tier, advice.layer_no) == ("layer 2 (plotnine_scale_fill_discrete)", "L4", 2)


def test_the_layers_that_give_names_are_found():
    assert gives_names([scale({"a": "b"}), colours({"a": "red"}, name="plotnine_scale_color_manual"), colours(["red"]),
                        {"name": "plotnine_scale_x_discrete", "params": {"labels": ["a"]}}, {"name": "plotnine_labs", "params": {"x": "a"}}]) == [
        "plotnine_scale_fill_discrete", "plotnine_scale_color_manual"]


@pytest.mark.parametrize("column, labels, said", [
    ([True, False], {"True": "Yes"}, "'True' (it is text and the data hold true or false: write it true)"),
    ([True, False], {"true": "Yes"}, "'true' (it is text and the data hold true or false: write it true)"),
    (["1", "2"], {1: "one"}, "1 (it is a number and the data hold text: write it '1')"),
    (["1.5", "2.5"], {1.5: "x"}, "1.5 (it is a number and the data hold text: write it '1.5')"),
    ([Decimal("1.5"), Decimal("2.5")], {"1.5": "x"}, "'1.5' (it is text and the data hold a number: write it 1.5)"),
    ([Decimal("0.1"), Decimal("0.2")], {"0.1": "x"}, "turn the column into text"),
])
def test_the_same_text_in_another_kind_is_a_near_miss(column, labels, said):
    kw = {"mapping": {"x": "g"}, "data": pl.DataFrame({"g": column})}
    [line] = home(scale(labels, name="plotnine_scale_x_discrete"), **kw)
    assert said in line and line.endswith("the label is not used.")
    found = maker(scale(labels, name="plotnine_scale_x_discrete"), **kw)
    assert len(found) == 1 and said in found[0]


@pytest.mark.parametrize("column, labels", [
    (["1", "2"], {1.0: "one"}),                       # 1.0 is written otherwise than "1"
    (["1.0", "2.0"], {1: "one"}),
    (["1", None], {"None": "x", "nan": "y"}),         # a missing value has no name to be almost
    (["true", None], {"true": "Yes"}),
])
def test_numbers_written_otherwise_and_missing_values_give_no_line(column, labels):
    kw = {"mapping": {"x": "g"}, "data": pl.DataFrame({"g": column})}
    assert home(scale(labels, name="plotnine_scale_x_discrete"), **kw) == []


@pytest.mark.parametrize("column, labels", [([True, False], {True: "Yes", False: "No"}), ([Decimal("1.5")], {1.5: "x"})])
def test_names_of_the_kind_of_the_values_say_nothing(column, labels):
    assert maker(scale(labels, name="plotnine_scale_x_discrete"), mapping={"x": "g"}, data=pl.DataFrame({"g": column})) == []


LOOKS = [("shape", "plotnine_geom_point", ["o", "s"], "shape"), ("linetype", "plotnine_geom_line", ["solid", "dashed"], "line type"),
         ("size", "plotnine_geom_point", [2, 4], "size"), ("alpha", "plotnine_geom_point", [0.4, 1.0], "transparency")]
XY = {"x": [1, 2, 3, 4], "y": [1, 2, 3, 4]}


def refused(look, geom, values, column, **params):
    scaled = {"name": f"plotnine_scale_{look}_manual", "params": {"values": values, **params}}
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", look: "g"}, "layers": [{"name": geom, "params": {}}, scaled]}}}
    with pytest.raises(VisualizationError) as caught:
        VizFactory().render(pl.DataFrame({**XY, "g": column}), recipe, "p").draw()
    return str(caught.value)


@pytest.mark.parametrize("look, geom, marks, word", LOOKS)
def test_a_value_with_no_entry_is_refused_in_plain_words(look, geom, marks, word):
    said = refused(look, geom, dict(zip(["a", "b"], marks)), ["a", "b", "c", "c"])
    assert f"layer 2 (plotnine_scale_{look}_manual)" in said
    assert f"the {look} scale gives a {word} by name, and these values of the data have no entry: 'c'. The names the recipe gives: 'a', 'b'." in said
    assert "Fix: add an entry under values in this layer for 'c', written as the data writes it." in said


@pytest.mark.parametrize("look, geom, marks, word", LOOKS)
def test_a_missing_value_with_no_entry_is_refused_in_plain_words(look, geom, marks, word):
    said = refused(look, geom, dict(zip(["a", "b"], marks)), ["a", "b", None, "b"])
    assert "have no entry: a missing value (an empty cell of the data)." in said
    assert "na_value" in said and "add an entry" not in said


@pytest.mark.parametrize("look, geom, marks, word", LOOKS)
def test_a_list_that_is_too_short_is_refused_in_plain_words(look, geom, marks, word):
    said = refused(look, geom, marks, ["a", "b", "c", "c"])
    assert f"the {look} scale gives 2 {"transparencies" if word == "transparency" else word + "s"} as a list, in the order of the groups, and the data have 3 groups: 'a', 'b', 'c'." in said
    assert "Fix: write 3 under values in this layer, one for each group in that order, or give them by name." in said


@pytest.mark.parametrize("look, geom, marks, word", LOOKS)
def test_a_missing_value_beside_a_list_is_refused_in_plain_words(look, geom, marks, word):
    said = refused(look, geom, marks, ["a", "b", None, "b"])
    assert "has no entry for a missing value (an empty cell of the data)." in said and "as a list" not in said and "na_value" in said


def test_names_of_another_kind_are_said_in_the_refusal():
    said = refused("shape", "plotnine_geom_point", {"True": "o", "False": "s"}, [True, False, True, False])
    assert "'True' (it is text and the data hold true or false: write it true)" in said


def test_a_failure_that_the_names_do_not_cause_is_not_blamed_on_them():
    said = refused("shape", "plotnine_geom_point", {"a": "no such mark"}, ["a", "a", "b", "b"])
    assert "have no entry" not in said
