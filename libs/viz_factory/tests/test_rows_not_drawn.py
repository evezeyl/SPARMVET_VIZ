"""The count of the rows a plot does not draw, case by case, with the row numbers a person can check by hand.

# @deps
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/plot_rows_cases.py
# doc: .claude/knowledge/decision_ledger.md (D-1508 to D-1513), .claude/design/current_limits.md
# @end_deps

Every case is a table of a few rows and the rows that must be counted, each with its cause. The components are checked one
by one in `test_rows_not_drawn_components.py`; here are the causes, what is kept apart, and what the count must not touch.
"""
import copy

import numpy as np
import polars as pl
import pytest
from plot_rows_cases import INF, NAN, TEN, XY, layer, make, picture, read_count
from viz_factory import rows_not_drawn as counting
from viz_factory.rows_not_drawn import nothing_can_be_lost, rows_not_drawn

X1TO6 = [1.0, 2, 3, 4, 5, 6]
ZERO = TEN.with_columns(pl.Series("y", [1.0, 9, 0, None, -2, NAN, 7, 2, 10, 4], strict=False))
INFINITE = TEN.with_columns(pl.Series("y", [1.0, 9, INF, None, 5, NAN, 7, 2, 10, 4], strict=False))
NO_Y = {("no_value", ("y",)): [3, 5]}
EMPTY_AND_LIMITS = {**NO_Y, ("outside_limits", ("y",)): [0, 1, 8]}


def table(**columns):
    return pl.DataFrame(columns, strict=False)


# name: (table, mapping, layers, kind of the first layer, its losses)
CASES = {
    "points with an empty and a NaN value": (TEN, XY, [layer("geom_point")], "rows", NO_Y),
    "na_rm counts the same rows": (TEN, XY, [layer("geom_point", na_rm=True)], "rows", NO_Y),
    "limits of a scale, apart from the empty values": (
        TEN, XY, [layer("geom_point"), layer("scale_y_continuous", limits=[2, 8])], "rows", EMPTY_AND_LIMITS),
    "limits written with lims": (TEN, XY, [layer("geom_point"), layer("lims", y=[2, 8])], "rows", EMPTY_AND_LIMITS),
    "limits on a reversed axis": (
        TEN, XY, [layer("geom_point"), layer("scale_y_reverse", limits=[8, 2])], "rows", EMPTY_AND_LIMITS),
    "limits on a log axis": (
        TEN, XY, [layer("geom_point"), layer("scale_y_log10", limits=[2, 8])], "rows", EMPTY_AND_LIMITS),
    "a limit on one side only": (
        TEN, XY, [layer("geom_point"), layer("scale_y_continuous", limits=[2, None])], "rows",
        {**NO_Y, ("outside_limits", ("y",)): [0]}),
    "limits of a discrete axis": (
        TEN, {"x": "g", "y": "x"}, [layer("geom_point"), layer("scale_x_discrete", limits=["a"])], "rows",
        {("outside_limits", ("g",)): [2, 3, 6, 7, 9]}),
    "a value a log axis cannot show": (
        ZERO, XY, [layer("geom_point"), layer("scale_y_log10")], "rows", {**NO_Y, ("axis_cannot_show", ("y",)): [4]}),
    "a value a square root axis cannot show": (
        ZERO, XY, [layer("geom_point"), layer("scale_y_sqrt")], "rows", {**NO_Y, ("axis_cannot_show", ("y",)): [4]}),
    "a log coordinate system with a 0 empties the panel": (
        ZERO, XY, [layer("geom_point"), layer("coord_trans", y="log10")], "rows",
        {**NO_Y, ("empty_panel", ()): [0, 1, 2, 4, 6, 7, 8, 9]}),
    "an empty label": (
        TEN, {**XY, "label": "lab"}, [layer("geom_text")], "rows", {("no_value", ("lab",)): [0], **NO_Y}),
    "an empty shape": (TEN, {"x": "x", "y": "x", "shape": "c"}, [layer("geom_point")], "rows", {("no_value", ("c",)): [2]}),
    "an empty size": (TEN, {"x": "x", "y": "x", "size": "cn"}, [layer("geom_point")], "rows", {("no_value", ("cn",)): [1]}),
    "an empty colour is drawn grey": (TEN, {"x": "x", "y": "x", "color": "c"}, [layer("geom_point")], "rows", {}),
    "an empty number as colour is drawn grey": (TEN, {"x": "x", "y": "x", "color": "cn"}, [layer("geom_point")], "rows", {}),
    "a fill that is not in the limits is drawn grey": (
        TEN, {"x": "x", "y": "x", "fill": "c"}, [layer("geom_col"), layer("scale_fill_manual", values=["red"], limits=["r"])], "rows", {}),
    "an empty category has a place on the axis": (TEN, {"x": "c", "y": "x"}, [layer("geom_point")], "rows", {}),
    "an empty facet value has a panel": (TEN, {"x": "x", "y": "x"}, [layer("geom_point"), layer("facet_wrap", facets="c")], "rows", {}),
    "the copies of a facet margin count once": (
        TEN, XY, [layer("geom_point"), layer("facet_grid", rows="g", margins=True)], "rows", NO_Y),
    "a line with a gap, and the value alone in it": (
        TEN, XY, [layer("geom_line")], "gap", {**NO_Y, ("alone_between_gaps", ()): [4]}),
    "a line with single values": (
        table(x=X1TO6, y=[1.0, None, 3, None, 5, 6]), XY, [layer("geom_line")], "gap",
        {("no_value", ("y",)): [1, 3], ("alone_between_gaps", ()): [0, 2]}),
    "a line with an empty x": (
        table(x=[1.0, 2, None, 4, 5, 6], y=X1TO6), XY, [layer("geom_line")], "gap", {("no_value", ("x",)): [2]}),
    "a line with limits": (
        TEN, XY, [layer("geom_line"), layer("scale_y_continuous", limits=[2, 9.5])], "gap",
        {**NO_Y, ("outside_limits", ("y",)): [0, 8], ("alone_between_gaps", ()): [4, 9]}),
    "a group of one value has no line": (
        table(x=X1TO6, y=X1TO6, g=list("aaaaab")), {**XY, "color": "g"}, [layer("geom_line")], "gap",
        {("alone_between_gaps", ()): [5]}),
    "a step beside a gap keeps its flat piece": (TEN, XY, [layer("geom_step")], "gap", NO_Y),
    "an area goes straight across": (TEN, XY, [layer("geom_area")], "across", NO_Y),
    "stacked columns": (TEN, XY, [layer("geom_col")], "rows", NO_Y),
    "stacked columns with na_rm": (TEN, XY, [layer("geom_col", na_rm=True)], "rows", NO_Y),
    "columns cut by a limit": (
        TEN, XY, [layer("geom_col"), layer("scale_y_continuous", limits=[0, 6])], "rows",
        {**NO_Y, ("outside_limits", ("y",)): [1, 6, 8]}),
    "a raster on an uneven grid loses tiles": (
        table(x=[1.0, 2, 3, 3.4], y=[1.0] * 4, f=X1TO6[:4]), {**XY, "fill": "f"}, [layer("geom_raster")], "rows", None),
    "a histogram": (TEN, {"x": "y"}, [layer("geom_histogram", bins=5)], "not_used", NO_Y),
    "a histogram and an infinite value": (
        INFINITE, {"x": "y"}, [layer("geom_histogram", breaks=[0, 5, 10])], "not_used",
        {**NO_Y, ("infinite", ("y",)): [2]}),
    "a histogram with breaks that leave rows out": (
        TEN, {"x": "y"}, [layer("geom_histogram", breaks=[2, 5, 8])], "not_used",
        {**NO_Y, ("outside_bins", ()): [0, 1, 8]}),
    "a boxplot with limits": (
        TEN, {"x": "g", "y": "y"}, [layer("geom_boxplot"), layer("scale_y_continuous", limits=[2, 8])], "not_used",
        EMPTY_AND_LIMITS),
    "a smooth": (TEN, XY, [layer("geom_smooth", method="lm", se=False)], "not_used", NO_Y),
    "a violin of one value has no shape": (
        table(g=list("aaaaab"), y=[1.0, 2, 4, 5, 7, 3]), {"x": "g", "y": "y"}, [layer("geom_violin")], "not_used",
        {("one_value_in_group", ()): [5]}),
    "a density of one value has no shape": (
        table(g=list("aaaaab"), y=[1.0, 2, 4, 5, 7, 3]), {"x": "y", "fill": "g"}, [layer("geom_density")], "not_used",
        {("one_value_in_group", ()): [5]}),
    "an empty weight counts for nothing": (
        table(g=list("aabb"), w=[1.0, None, 2, 3]), {"x": "g", "weight": "w"}, [layer("geom_bar")], "not_used",
        {("no_value", ("w",)): [1]}),
    "a bar with no place on a log axis, on either side": (
        table(x=[1.0, 2, 3], y=[1.0, 0, 10]), XY, [layer("geom_col"), layer("scale_y_log10")], "rows",
        {("axis_cannot_show", ("y",)): [1]}),
    "an infinite weight makes an infinite bar": (
        table(g=list("aabb"), w=[1.0, INF, 2, 3]), {"x": "g", "weight": "w"}, [layer("geom_bar")], "not_used", {}),
    "a line range with an empty size has no line": (
        table(x=[1.0, 2, 3], s=[1.0, None, 2]), {"x": "x", "ymin": "x", "ymax": "x", "size": "s"}, [layer("geom_linerange")], "rows",
        {("no_value", ("s",)): [1]}),
    "a tile with an empty width": (
        table(x=[1.0, 2, 3], w=[1.0, None, 1]), {"x": "x", "y": "x", "width": "w"}, [layer("geom_tile")], "rows",
        {("no_value", ("w",)): [1]}),
    "equal points are one mark, and a lost one is all its rows": (
        table(x=[1.0, 1, 2, 3, 3], y=[1.0, 1, 2, None, None]), XY, [layer("stat_unique")], "rows", {("no_value", ("y",)): [3, 4]}),
    "a count of points drops a row with an empty colour": (
        table(x=[1.0, 1, 2, 3], y=[1.0, 1, 2, 3], c=["a", "a", None, "a"]), {**XY, "color": "c"}, [layer("geom_count")], "rows",
        {("no_value", ("c",)): [2]}),
}


@pytest.mark.parametrize("name", [name for name, case in CASES.items() if case[4] is not None])
def test_the_rows_that_are_not_drawn(name):
    data, mapping, layers, kind, expected = CASES[name]
    count = rows_not_drawn(make(data, mapping, *layers))
    assert count.known, count.why_unknown
    assert count.rows == data.height
    assert read_count(count.layers[0]) == expected
    assert count.layers[0].kind == kind
    assert list(count.layers[0].rows) == sorted(row for rows in expected.values() for row in rows), "each row has one cause"


@pytest.mark.parametrize("name", list(CASES))
def test_the_short_way_never_says_nothing_when_something_is_lost(name):
    data, mapping, layers, _, _ = CASES[name]
    plot = make(data, mapping, *layers)
    if nothing_can_be_lost(plot):
        count = rows_not_drawn(plot)
        assert count.known and not any(one.losses or one.marks_lost or one.at_edge or one.hidden_by_zoom for one in count.layers)


def test_the_short_way_answers_for_an_ordinary_plot():
    assert nothing_can_be_lost(make(TEN, {"x": "x", "y": "x", "color": "g"}, layer("geom_point"), layer("labs", title="t")))
    assert nothing_can_be_lost(make(TEN, {"x": "g", "fill": "g"}, layer("geom_bar"), layer("facet_wrap", facets="g")))


@pytest.mark.parametrize("name", ["geom_line", "geom_violin", "geom_density", "geom_density_2d", "geom_raster", "geom_smooth"])
def test_the_short_way_does_not_answer_for_what_can_lose_rows_without_an_empty_value(name):
    mapping = {"x": "x"} if name == "geom_density" else {"x": "x", "y": "x"}
    assert not nothing_can_be_lost(make(TEN, mapping, layer(name)))


# --- what is kept apart: how these are told is not decided (current_limits.md), so none is in the losses --------------
def test_a_zero_on_a_log_axis_is_drawn_at_the_edge_and_said_apart():
    one = rows_not_drawn(make(ZERO, XY, layer("geom_point"), layer("scale_y_log10"))).layers[0]
    assert [(loss.cause, loss.columns, loss.rows) for loss in one.at_edge] == [("axis_cannot_show", ("y",), (2,))]
    assert 2 not in one.rows


def test_an_infinite_value_is_drawn_at_the_edge_and_said_apart():
    one = rows_not_drawn(make(INFINITE, XY, layer("geom_point"))).layers[0]
    assert [(loss.cause, loss.columns, loss.rows) for loss in one.at_edge] == [("infinite", ("y",), (2,))]
    assert read_count(one) == NO_Y


def test_the_points_a_zoom_hides_are_said_apart():
    one = rows_not_drawn(make(TEN, XY, layer("geom_point"), layer("coord_cartesian", ylim=[2, 8]))).layers[0]
    assert one.hidden_by_zoom == (0, 1, 8)
    assert read_count(one) == NO_Y


def test_a_zoom_on_flipped_axes_hides_the_same_points():
    one = rows_not_drawn(make(TEN, XY, layer("geom_point"), layer("coord_flip", ylim=[2, 8]))).layers[0]
    assert one.hidden_by_zoom == (0, 1, 8)


def test_a_zoom_says_nothing_about_a_statistic():
    one = rows_not_drawn(make(TEN, {"x": "g", "y": "y"}, layer("geom_boxplot"), layer("coord_cartesian", ylim=[2, 8]))).layers[0]
    assert one.hidden_by_zoom == ()


def test_bars_cut_by_the_limits_are_bars_and_not_rows():
    bars = make(table(g=list("aaabbbbbc")), {"x": "g"}, layer("geom_bar"), layer("scale_y_continuous", limits=[0, 4]))
    one = rows_not_drawn(bars).layers[0]
    assert one.losses == () and one.marks == 3 and not one.marks_are_curve_points
    assert [(lost.cause, lost.aesthetics, lost.marks, lost.rows) for lost in one.marks_lost] == [
        ("outside_limits", ("y",), 1, (3, 4, 5, 6, 7))]


def test_the_edge_bars_of_a_histogram_with_limits():
    one = rows_not_drawn(make(TEN, {"x": "y"}, layer("geom_histogram", bins=5), layer("scale_x_continuous", limits=[2, 8]))).layers[0]
    assert read_count(one) == EMPTY_AND_LIMITS
    assert [(lost.cause, lost.aesthetics, lost.marks) for lost in one.marks_lost] == [("outside_limits", ("x",), 2)]


def test_one_empty_value_takes_a_whole_density_away():
    random = np.random.RandomState(0)
    full = table(x=random.rand(30), y=random.rand(30))
    hole = full.with_columns(pl.Series("y", [None, *full["y"][1:].to_list()]))
    assert rows_not_drawn(make(full, XY, layer("geom_density_2d"))).layers[0].losses == ()
    one = rows_not_drawn(make(hole, XY, layer("geom_density_2d"))).layers[0]
    assert read_count(one) == {("no_value", ("y",)): [0], ("other", ()): list(range(1, 30))}


def test_a_rug_with_one_empty_side_is_drawn_in_part():
    one = rows_not_drawn(make(TEN, XY, layer("geom_rug"))).layers[0]
    assert one.losses == ()
    assert [(loss.columns, loss.rows) for loss in one.partly] == [(("y",), (3, 5))]
    left = rows_not_drawn(make(TEN, XY, layer("geom_rug", sides="l"))).layers[0]
    assert read_count(left) == NO_Y


# --- layers ------------------------------------------------------------------------------------------------------------
def test_each_layer_loses_its_own_rows():
    count = rows_not_drawn(make(TEN, {**XY, "label": "lab"}, layer("geom_point"), layer("geom_text")))
    assert [(one.component, one.number, len(one.rows)) for one in count.layers] == [
        ("plotnine_geom_point", 1, 2), ("plotnine_geom_text", 2, 3)]


def test_the_same_layer_written_twice_is_counted_twice():
    count = rows_not_drawn(make(TEN, XY, layer("geom_point", na_rm=True), layer("labs", title="t"), layer("geom_point", size=5)))
    assert [(one.component, one.number, one.na_rm, one.rows) for one in count.layers] == [
        ("plotnine_geom_point", 1, True, (3, 5)), ("plotnine_geom_point", 3, False, (3, 5))]


def test_a_layer_with_data_of_its_own_is_never_in_the_number():
    plot = make(TEN, XY, layer("geom_point"), layer("geom_hline", yintercept=20), layer("scale_y_continuous", limits=[0, 12]))
    assert [(one.component, one.rows) for one in rows_not_drawn(plot).layers] == [("plotnine_geom_point", (3, 5))]


# --- the plot is not touched -------------------------------------------------------------------------------------------
TOUCH = {name: CASES[name] for name in (
    "limits of a scale, apart from the empty values", "a line with a gap, and the value alone in it", "a histogram", "stacked columns")}
TOUCH["points placed at random"] = (TEN, XY, [layer("modif_geom_jitter", height=1)], "rows", None)


@pytest.mark.parametrize("name", list(TOUCH))
def test_the_picture_is_the_same_after_counting(name):
    data, mapping, layers = TOUCH[name][:3]
    counted = make(data, mapping, *layers)
    before = np.random.get_state()[1].copy()
    assert rows_not_drawn(counted).known
    assert np.array_equal(np.random.get_state()[1], before), "the global random generator moved"
    assert np.array_equal(picture(counted), picture(make(data, mapping, *layers)))


@pytest.mark.parametrize("name", ["limits of a scale, apart from the empty values", "a line with a gap, and the value alone in it",
                                  "a histogram", "a log coordinate system with a 0 empties the panel"])
def test_the_count_is_the_same_before_and_after_the_draw(name):
    data, mapping, layers = CASES[name][:3]
    plot = make(data, mapping, *layers)
    before = rows_not_drawn(plot)
    picture(plot)
    assert rows_not_drawn(plot) == before


def test_the_table_of_the_plot_is_not_changed():
    plot = make(TEN, XY, layer("geom_line"))
    before = plot.data.copy()
    rows_not_drawn(plot)
    assert list(plot.data.columns) == list(before.columns) and plot.data.equals(before)
    assert not any(counting.ROW in one.mapping for one in plot.layers)


# --- no count is said, never guessed -----------------------------------------------------------------------------------
def unknown(plot):
    count = rows_not_drawn(plot)
    assert not count.known and count.layers == () and count.rows == TEN.height
    assert not nothing_can_be_lost(plot)
    return count.why_unknown


def test_a_geom_that_was_not_studied_is_not_counted(monkeypatch):
    monkeypatch.delitem(counting.GEOMS, "geom_point")
    assert "geom_point" in unknown(make(TEN, XY, layer("geom_point")))


def test_a_statistic_that_was_not_studied_is_not_counted(monkeypatch):
    monkeypatch.setattr(counting, "STATS", counting.STATS - {"stat_bin"})
    assert "stat_bin" in unknown(make(TEN, {"x": "y"}, layer("geom_histogram", bins=5)))


def test_a_build_that_fails_is_not_counted(monkeypatch):
    from plotnine.layer import layer as plotnine_layer

    def broken(self, layout):
        raise RuntimeError("the inside of plotnine changed")

    monkeypatch.setattr(plotnine_layer, "compute_position", broken)
    assert "the inside of plotnine changed" in rows_not_drawn(make(TEN, XY, layer("geom_point"))).why_unknown


def test_random_points_with_limits_are_not_counted_after_the_draw():
    layers = layer("modif_geom_jitter", height=2, width=0), layer("scale_y_continuous", limits=[1, 10])
    plot = make(TEN, XY, *layers)
    first = rows_not_drawn(plot)
    assert first.known and read_count(first.layers[0])[("no_value", ("y",))] == [3, 5]
    picture(plot)
    assert "before drawing" in unknown(plot)


@pytest.mark.parametrize("name, mapping", [("geom_boxplot", {"x": "g", "y": "x"}), ("geom_density", {"x": "x"}), ("geom_violin", {"x": "g", "y": "x"}),
                                           ("geom_smooth", {"x": "x", "y": "x"}), ("geom_count", {"x": "x", "y": "x"})])
def test_an_empty_weight_that_was_not_studied_is_not_counted(name, mapping):
    params = {"method": "lm"} if name == "geom_smooth" else {}
    assert "weight" in unknown(make(TEN, {**mapping, "weight": "cn"}, layer(name, **params)))
    if name not in ("geom_density", "geom_violin"):   # with any weight these two fail in plotnine itself, so there is no picture
        assert rows_not_drawn(make(TEN, {**mapping, "weight": "x"}, layer(name, **params))).known


def test_two_computed_columns_of_one_mapped_column_are_one_loss():
    data = table(x=[1.0, 2, 3, 4], y=X1TO6[:4], w=[1.0, 1, None, 1])
    one = rows_not_drawn(make(data, {**XY, "width": "w"}, layer("geom_tile"), layer("scale_x_continuous", limits=[1, 10]))).layers[0]
    keys = [(loss.cause, loss.columns) for loss in one.losses]
    assert len(keys) == len(set(keys)) and read_count(one) == {("no_value", ("w",)): [2], ("outside_limits", ("x",)): [0]}


def test_a_table_that_already_has_the_name_of_the_number_is_not_counted():
    named = TEN.with_columns(pl.lit(1.0).alias(counting.ROW))
    assert counting.ROW in rows_not_drawn(make(named, XY, layer("geom_point"))).why_unknown


def test_a_plain_plotnine_plot_is_counted_too():
    from plotnine import aes, geom_point, ggplot

    count = rows_not_drawn(ggplot(TEN.to_pandas(), aes("x", "y")) + geom_point())
    assert [(one.component, one.number, one.rows) for one in count.layers] == [("geom_point", None, (3, 5))]


def test_a_copy_of_a_plot_gives_the_same_count():
    plot = make(TEN, XY, layer("geom_line"))
    assert rows_not_drawn(copy.deepcopy(plot)) == rows_not_drawn(plot)
