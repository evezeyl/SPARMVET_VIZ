"""Names given to labels and colours, and the values of the data (D-0278 point 3; items 610, 675).

Two readers. `plot_warnings` (HOME, the export) holds a line only for a NEAR-MISS: a name that is almost a value of the data (capitals, spaces at the ends
or doubled), naming both. `plot_name_advices` (BLUEPRINT only) holds the full comparison: names that fit no value and values without a name. The grey-groups
line of a colour (item 689) is a warning of its own and stays.
"""
import io
from decimal import Decimal

import matplotlib.pyplot as plt
import polars as pl
import pytest

from utils.errors import VisualizationError
from viz_factory.checked_plot import Step
from viz_factory.label_pairing import gap_scales, gives_names
from viz_factory.viz_factory import VizFactory, plot_name_advices, plot_warnings

DATA = pl.DataFrame({"g": ["r", "s", "s"], "n": [1, 2, 3]})
GREY = "Shown in grey, because the list of colours does not name them"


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
    assert len(full) == 1 and "colour scale" in full[0]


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
    assert f"the {look} scale gives 2 {"transparencies" if word == "transparency" else word + "s"} as a list, and there are 3 groups, which take them in this order: 'a', 'b', 'c'." in said
    assert "Fix: write 3 under values in this layer, one for each group in that order, or give them by name." in said


@pytest.mark.parametrize("look, geom, marks, word", LOOKS)
def test_a_missing_value_beside_a_list_is_refused_in_plain_words(look, geom, marks, word):
    said = refused(look, geom, marks, ["a", "b", None, "b"])
    assert "has no entry for a missing value (an empty cell of the data)." in said and "as a list" not in said and "na_value" in said


LEVELS = ["low", "mid", "high"]   # text sorts them high, low, mid: not the order of an Enum or a Categorical


@pytest.mark.parametrize("column, order", [
    (pl.Series(["mid", "low", "high", "mid"], dtype=pl.Enum(LEVELS)), "'low', 'mid', 'high'"),
    (pl.Series(["mid", "low", "high", "mid"], dtype=pl.Enum(["low", "mid", "never", "high"])), "'low', 'mid', 'never', 'high'"),
    (pl.Series(["mid", "low", "high", "mid"], dtype=pl.Categorical), "'mid', 'low', 'high'"),
    (pl.Series(["mid", "low", "high", "mid"]), "'high', 'low', 'mid'"),
    (pl.Series(["b", "10", "B", "a"]), "'10', 'B', 'a', 'b'"),
    (pl.Series([Decimal("10"), Decimal("1.5"), Decimal("2"), Decimal("10")]), "1.5, 2.0, 10.0"),
])
def test_a_short_list_names_the_groups_in_the_order_the_marks_are_given(column, order):
    said = refused("shape", "plotnine_geom_point", ["o", "s"], column)
    assert f"which take them in this order: {order}" in said


def test_a_short_list_of_true_and_false_names_false_first():
    said = refused("shape", "plotnine_geom_point", ["o"], [True, False, True, False])
    assert "which take them in this order: false, true." in said


def drawn(geom, look, values, column, mapping=None, params=None, data=None, **scaled):
    """The figure is drawn (or refused: the error is raised). The look is mapped on the plot, or where `mapping` says."""
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", **({look: "g"} if mapping is None else mapping)},
                              "layers": [{"name": geom, "params": params or {}}, {"name": f"plotnine_scale_{look}_manual", "params": {"values": values, **scaled}}]}}}
    VizFactory().render(data if data is not None else pl.DataFrame({**XY, "g": column}), recipe, "p").draw()


TWO = {"size": {"a": 2, "b": 4}, "shape": {"a": "o", "b": "s"}, "linetype": {"a": "solid", "b": "dashed"}, "alpha": {"a": 0.5, "b": 1.0}}


@pytest.mark.parametrize("geom, look, params", [
    ("plotnine_geom_line", "size", {}), ("plotnine_geom_errorbar", "size", {}), ("plotnine_geom_boxplot", "size", {}), ("plotnine_geom_text", "size", {}),
    ("plotnine_geom_bar", "size", {"color": "black"}), ("plotnine_geom_point", "size", {}),
])
@pytest.mark.parametrize("values", ["names", "list"])
def test_a_group_that_would_vanish_in_silence_is_refused(geom, look, params, values):
    mapping = {"size": "g"}
    data = {**XY, "g": ["a", "b", "c", "c"]}
    if geom == "plotnine_geom_errorbar":
        mapping.update(ymin="y", ymax="x")
        data["z"] = data["y"]
    if geom == "plotnine_geom_text":
        mapping["label"] = "g"
    if geom == "plotnine_geom_bar":
        data.pop("y")
    recipe = {"plots": {"p": {"mapping": {k: v for k, v in {"x": "x", "y": "y", **mapping}.items()
                                          if not (k == "y" and geom in ("plotnine_geom_bar", "plotnine_geom_errorbar"))},
                              "layers": [{"name": geom, "params": params}, {"name": "plotnine_scale_size_manual", "params": {"values": TWO[look] if values == "names" else [2, 4]}}]}}}
    with pytest.raises(VisualizationError) as caught:
        VizFactory().render(pl.DataFrame(data), recipe, "p").draw()
    assert "layer 2 (plotnine_scale_size_manual)" in str(caught.value)
    assert ("no entry: 'c'" if values == "names" else "in this order: 'a', 'b', 'c'") in str(caught.value)


@pytest.mark.parametrize("look, geom", [("linetype", "plotnine_geom_line"), ("alpha", "plotnine_geom_point")])
def test_the_other_looks_of_a_layer_are_refused_too(look, geom):
    with pytest.raises(VisualizationError, match="no entry: 'c'"):
        drawn(geom, look, TWO[look], ["a", "b", "c", "c"])


THREE = ["a", "b", "c", "c"]


@pytest.mark.parametrize("case", [
    dict(geom="plotnine_geom_bar", look="size", bar=True),                               # a bar with no outline has no size to show
    dict(geom="plotnine_geom_boxplot", look="shape"),                                    # a box plot draws no mapped shape
    dict(geom="plotnine_geom_line", look="size", params={"size": 1}),                    # the look is set to a fixed value
    dict(geom="plotnine_geom_point", look="size", scaled={"limits": ["a", "b"]}),        # the scale shows these groups only
])
def test_a_right_figure_is_not_refused(case):
    look, column = case["look"], THREE
    data = pl.DataFrame({"x": XY["x"], "g": column}) if case.get("bar") else None
    mapping = {"x": "x", look: "g"} if case.get("bar") else None
    if case.get("bar"):
        recipe = {"plots": {"p": {"mapping": mapping, "layers": [{"name": case["geom"], "params": {}}, {"name": f"plotnine_scale_{look}_manual", "params": {"values": TWO[look]}}]}}}
        VizFactory().render(data, recipe, "p").draw()
    else:
        drawn(case["geom"], look, TWO[look], column, params=case.get("params"), **case.get("scaled", {}))


def test_a_value_with_no_row_after_the_plots_own_filter_is_not_refused():
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "size": "g"}, "filters": [{"column": "g", "op": "ne", "value": "c"}],
                              "layers": [{"name": "plotnine_geom_line", "params": {}}, {"name": "plotnine_scale_size_manual", "params": {"values": TWO["size"]}}]}}}
    VizFactory().render(pl.DataFrame({**XY, "g": pl.Series(THREE, dtype=pl.Enum(["a", "b", "c"]))}), recipe, "p").draw()


def test_an_unused_category_at_the_end_of_a_list_is_not_refused():
    drawn("plotnine_geom_line", "size", [2, 4], pl.Series(["a", "b", "a", "b"], dtype=pl.Enum(["a", "b", "c"])))


def test_an_empty_cell_is_not_refused_where_the_figure_can_be_drawn():
    drawn("plotnine_geom_line", "size", TWO["size"], ["a", "b", None, "b"])


def test_a_box_plot_is_the_same_picture_with_and_without_a_shape_entry():
    """Why a box plot's shape is not refused: a group without an entry loses nothing, its box and its outliers included."""
    frame = pl.DataFrame({"x": ["u"] * 12 + ["v"] * 12, "y": [*range(1, 12), 100] * 2, "g": ["a"] * 12 + ["b"] * 12})

    def picture(values):
        recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "shape": "g"},
                                  "layers": [{"name": "plotnine_geom_boxplot", "params": {}}, {"name": "plotnine_scale_shape_manual", "params": {"values": values}}]}}}
        figure = VizFactory().render(frame, recipe, "p").draw()
        points = sorted(tuple(xy) for c in figure.axes[0].collections if type(c).__name__ == "PathCollection" for xy in c.get_offsets().tolist())
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png")
        plt.close(figure)
        return points, buffer.getvalue()

    full, without = picture({"a": "o", "b": "s"}), picture({"a": "o"})
    assert [y for _, y in full[0]] == [100, 100]   # one outlier in each of the two boxes
    assert without == full


def test_limits_say_which_groups_need_a_mark():
    frame = pl.DataFrame({"g": THREE}).to_pandas()
    step = Step("plotnine_scale_size_manual", {"values": {"a": 2}, "limits": ["a", "b", "z"]}, None, "layer 2")
    [(_, _, _, shown, bare, _, empty)] = gap_scales(frame, {"size": "g"}, [step])
    assert shown == ["a", "b", "z"] and bare == ["b"] and empty == ["z"]   # 'c' is not shown; 'z' has no row


def test_names_of_another_kind_are_said_in_the_refusal():
    said = refused("shape", "plotnine_geom_point", {"True": "o", "False": "s"}, [True, False, True, False])
    assert "'True' (it is text and the data hold true or false: write it true)" in said


def test_a_failure_that_the_names_do_not_cause_is_not_blamed_on_them():
    said = refused("shape", "plotnine_geom_point", {"a": "no such mark", "b": "o"}, ["a", "a", "b", "b"])
    assert "have no entry" not in said


FOUR_LOOKS = [("shape", ["o", "s", "^"]), ("size", [2, 3, 4]), ("linetype", ["solid", "dashed", "dotted"]), ("alpha", [0.4, 0.7, 1.0])]


def of_an_enum(look, values, levels, data=("a", "a", "b", "b"), geom=None, **scaled):
    """A figure of a column that declares `levels` and holds `data`. A line type is a line's; the other looks are drawn with points."""
    drawn(geom or ("plotnine_geom_line" if look == "linetype" else "plotnine_geom_point"), look, values, pl.Series(list(data), dtype=pl.Enum(list(levels))), **scaled)


@pytest.mark.parametrize("levels", [["a", "never", "b"], ["a", "b", "never"]])
@pytest.mark.parametrize("look, marks", FOUR_LOOKS)
def test_a_declared_category_with_no_row_and_no_entry_is_named(look, marks, levels):
    with pytest.raises(VisualizationError) as caught:
        of_an_enum(look, {"a": marks[0], "b": marks[1]}, levels)
    said = str(caught.value)
    assert "have no entry: 'never' (no row holds 'never'; the column or the scale still lists it)." in said
    assert "Fix: add an entry under values in this layer for 'never', written as the data writes it." in said
    of_an_enum(look, dict(zip(levels, marks)), levels)   # every declared category named: the figure is drawn


@pytest.mark.parametrize("look, marks", FOUR_LOOKS)
def test_a_list_that_leaves_only_a_category_with_no_row_out_is_refused_in_plain_words(look, marks):
    with pytest.raises(VisualizationError) as caught:
        of_an_enum(look, marks[:2], ["a", "b", "never"])
    said = str(caught.value)
    assert "which take them in this order: 'a', 'b', 'never' (no row holds 'never'" in said and "write 3 under values" in said
    of_an_enum(look, marks, ["a", "b", "never"])


@pytest.mark.parametrize("look, marks", FOUR_LOOKS)
def test_a_group_with_rows_and_a_category_with_none_are_named_in_one_message(look, marks):
    with pytest.raises(VisualizationError) as caught:
        of_an_enum(look, {"a": marks[0]}, ["a", "never", "b"])
    said = str(caught.value)
    assert "for 'b', 'never', written as the data writes it" in said and "no row holds 'never'" in said


def test_a_category_that_the_figure_does_not_need_is_not_named_beside_a_group_with_rows():
    with pytest.raises(VisualizationError) as caught:
        of_an_enum("size", {"a": 2}, ["a", "never", "b"], geom="plotnine_geom_line")
    assert "have no entry: 'b'." in str(caught.value)


def two_scales(shape_column, shape_values, size_values={"a": 2, "b": 3}):
    """A size on a line that declares a category "never" (it needs no mark), written before a shape scale on points."""
    frame = pl.DataFrame({**XY, "g": pl.Series(["a", "a", "b", "b"], dtype=pl.Enum(["a", "never", "b"])), "h": shape_column})
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "size": "g", "shape": "h", "group": "one"}, "layers": [
        {"name": "plotnine_geom_line", "params": {}},
        {"name": "plotnine_geom_point", "params": {"size": 3}},   # the points take no size from the data: only the line does
        {"name": "plotnine_scale_size_manual", "params": {"values": size_values}},
        {"name": "plotnine_scale_shape_manual", "params": {"values": shape_values}}]}}}
    with pytest.raises(VisualizationError) as caught:
        VizFactory().render(frame.with_columns(one=pl.lit("o")), recipe, "p").draw()
    return str(caught.value)


@pytest.mark.parametrize("column, said_of_shape", [
    (["u", "u", "v", None], "have no entry: a missing value"),
    (pl.Series(["u", "u", "v", "v"], dtype=pl.Enum(["u", "gone", "v"])), "have no entry: 'gone'"),
])
def test_a_scale_that_is_not_the_cause_is_not_blamed(column, said_of_shape):
    said = two_scales(column, {"u": "o", "v": "s"})
    assert "layer 4 (plotnine_scale_shape_manual): the shape scale" in said and said_of_shape in said
    assert "size scale" not in said and "'never'" not in said


def test_two_scales_at_fault_are_both_named():
    said = two_scales(pl.Series(["u", "u", "v", "v"], dtype=pl.Enum(["u", "gone", "v"])), {"u": "o", "v": "s"}, size_values={"a": 2})
    assert "no entry: 'b'" in said and "no entry: 'gone'" in said and "Also, in layer 4" in said
    assert "for 'b'" in said and "for 'gone'" in said


@pytest.mark.parametrize("levels", [["a", "b"], ["a", "never", "b"], ["a", "b", "never"]])
@pytest.mark.parametrize("data", [["a", "a", "b", "b"], ["a", "a", "b", None]])
@pytest.mark.parametrize("given", ["a by name", "both by name", "one in a list", "two in a list"])
def test_no_message_of_this_kind_has_an_empty_name_or_an_empty_advice(levels, data, given):
    for look, marks in FOUR_LOOKS:
        values = {"a by name": {"a": marks[0]}, "both by name": {"a": marks[0], "b": marks[1]}, "one in a list": marks[:1], "two in a list": marks[:2]}[given]
        try:
            of_an_enum(look, values, levels, data=data)
        except VisualizationError as error:
            said = str(error)
            assert ": ." not in said and "Fix: ." not in said and "''" not in said and " ( " not in said, said
            assert "plotnine refused it" not in said, said
