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
from plot_rows_cases import INF, NAN, TEN, XY, layer, less_than_plotnine_says, make, outside_their_panel, picture, read_count, removed_by_plotnine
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
    "a line range has no use for the y of the plot": (   # often mapped once for all layers; plotnine draws every range
        TEN, {**XY, "ymin": "x", "ymax": "cn"}, [layer("geom_linerange"), layer("geom_blank")], "rows", {("no_value", ("cn",)): [1]}),
    "a density has no use for the y of the plot": (TEN, XY, [layer("geom_density")], "not_used", {}),
    "a cumulative curve has no use for the y of the plot": (TEN, XY, [layer("stat_ecdf")], "not_used", {}),
    "an infinite y that a line range has no use for": (
        INFINITE, {**XY, "ymin": "x", "ymax": "x"}, [layer("geom_errorbar"), layer("geom_blank")], "rows", {}),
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
def test_the_count_says_no_less_than_plotnine(name):
    data, mapping, layers, _, _ = CASES[name]
    plot = make(data, mapping, *layers)
    assert less_than_plotnine_says(plot, rows_not_drawn(plot), copies=2 if "margin" in name else 1) == []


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


# --- the variables of a facet: what chooses the panel can be empty too -----------------------------------------------------
_KEYS = ["a", "a", None, None, "b", "b"]
FACETS = table(x=X1TO6, y=X1TO6, y4=[1.0, 2, 3, None, 5, 6], full=list("aabbab"), text=_KEYS, number=[1.0, 1, None, None, 2, 2],
               whole=[1, 1, None, None, 2, 2], late=["p", None, None, "q", "p", "q"]).with_columns(
    pl.col("text").cast(pl.Categorical).alias("category"), pl.col("text").cast(pl.Enum(["a", "b", "z"])).alias("ordered"),
    pl.col("full").cast(pl.Enum(["a", "b", "z"])).alias("complete"), pl.col("late").cast(pl.Categorical))
SIDES = {"wrap": lambda name, **more: layer("facet_wrap", facets=name, **more), "rows": lambda name, **more: layer("facet_grid", rows=name, **more),
         "columns": lambda name, **more: layer("facet_grid", cols=name, **more)}
SAME = {"x": "x", "y": "y"}


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("drop", [True, False])
@pytest.mark.parametrize("name", ["text", "category", "ordered", "number", "whole"])
def test_a_row_with_an_empty_facet_value_has_a_panel_or_is_said(side, drop, name):
    """With `drop: false` plotnine makes the panels from the categories, and an empty value is none of them."""
    plot = make(FACETS, SAME, layer("geom_point"), SIDES[side](name, drop=drop))
    assert not nothing_can_be_lost(plot)
    count = rows_not_drawn(plot)
    if side != "wrap" and name in ("number", "whole"):   # plotnine cannot make this grid: the draw is refused, so is the count
        assert not count.known
        with pytest.raises(Exception, match="facet_grid"):
            picture(plot)
        return
    lost = not drop and name in ("category", "ordered")
    assert read_count(count.layers[0]) == ({("no_value", (name,)): [2, 3]} if lost else {})
    assert outside_their_panel(plot) == (4 if lost else 6, 0), "the picture"


@pytest.mark.parametrize("side", SIDES)
def test_the_short_way_answers_for_a_complete_facet_with_every_category(side):
    plot = make(FACETS, SAME, layer("geom_point"), SIDES[side]("complete", drop=False))
    assert nothing_can_be_lost(plot) and read_count(rows_not_drawn(plot).layers[0]) == {} and outside_their_panel(plot) == (6, 0)


def test_the_facet_column_that_is_empty_is_the_one_named():
    plot = make(FACETS, SAME, layer("geom_point"), layer("facet_grid", rows="category", cols="late", drop=False))
    assert read_count(rows_not_drawn(plot).layers[0]) == {
        ("no_value", ("late",)): [1], ("no_value", ("category", "late")): [2], ("no_value", ("category",)): [3]}
    assert outside_their_panel(plot) == (3, 0)


def test_no_panel_comes_before_an_empty_value():
    """The panel is given first, so it is the cause of row 3, which has no y either; each row has one cause."""
    plot = make(FACETS, {"x": "x", "y": "y4"}, layer("geom_point"), SIDES["wrap"]("category", drop=False))
    assert read_count(rows_not_drawn(plot).layers[0]) == {("no_value", ("category",)): [2, 3]}


@pytest.mark.parametrize("name, mapping", [("geom_bar", {"x": "full"}), ("geom_histogram", {"x": "x"}), ("geom_boxplot", {"x": "full", "y": "y"}),
                                           ("geom_smooth", SAME), ("geom_line", SAME), ("stat_unique", SAME), ("geom_count", SAME)])
def test_a_statistic_never_sees_a_row_without_a_panel(name, mapping):
    params = {"geom_histogram": {"bins": 3}, "geom_smooth": {"method": "lm", "se": False}}.get(name, {})
    count = rows_not_drawn(make(FACETS, mapping, layer(name, **params), SIDES["wrap"]("category", drop=False)))
    assert count.known, count.why_unknown
    assert read_count(count.layers[0]) == {("no_value", ("category",)): [2, 3]}


def test_a_margin_draws_a_row_that_has_no_panel_of_its_own():
    plot = make(FACETS, SAME, layer("geom_point"), layer("facet_grid", rows="category", margins=True, drop=False))
    assert read_count(rows_not_drawn(plot).layers[0]) == {} and outside_their_panel(plot) == (10, 0)   # 4 in their panel, 6 in the margin


def test_a_table_whose_facet_values_are_all_empty_gives_no_plot_and_no_count():
    empty = FACETS.with_columns(pl.lit(None).cast(pl.Enum(["a", "b"])).alias("category"))
    plot = make(empty, SAME, layer("geom_point"), SIDES["wrap"]("category", drop=False))
    assert not nothing_can_be_lost(plot) and not rows_not_drawn(plot).known
    with pytest.raises(Exception, match="facet_wrap|concatenate"):
        picture(plot)


# Every other variable of a plot, one by one: the short way reads it (True, and the picture has every mark) or leaves it to the count.
OTHER_VARIABLES = {   # name: (mapping, layers, does the short way answer)
    "the group": ({**SAME, "group": "full"}, [layer("geom_point")], True),
    "a group with empty values": ({**SAME, "group": "text"}, [layer("geom_point")], False),
    "a colour with empty values": ({**SAME, "color": "text"}, [layer("geom_point")], False),
    "a weight": ({"x": "full", "weight": "y"}, [layer("geom_bar")], False),
    "a size": ({**SAME, "size": "y"}, [layer("geom_point")], False),
    "a label": ({**SAME, "label": "full"}, [layer("geom_text")], False),
    "free axes and free panels": (SAME, [layer("geom_point"), layer("facet_grid", rows="full", scales="free", space="free")], True),
    "free axes, each value alone in its panel": (SAME, [layer("geom_point"), layer("facet_wrap", facets="x", scales="free")], True),
    "facet margins": (SAME, [layer("geom_point"), layer("facet_grid", rows="full", margins=True)], True),
    "facet labels": (SAME, [layer("geom_point"), layer("facet_wrap", facets="full"), layer("step_facet_labeller", labeller="label_both")], True),
    "a colour scale": ({**SAME, "color": "x"}, [layer("geom_point"), layer("scale_color_gradient", low="red", high="blue")], True),
    "a colour for no value of none": (
        {**SAME, "color": "full"}, [layer("geom_point"), layer("scale_color_manual", values={"a": "red"}, na_value="none")], False),
    "a colour for no value of null": (
        {**SAME, "color": "full"}, [layer("geom_point"), layer("scale_color_manual", values={"a": "red"}, na_value=None)], False),
    "a colour taken from the cell": ({**SAME, "color": "full"}, [layer("geom_point"), layer("scale_color_identity")], False),
}


@pytest.mark.parametrize("name", OTHER_VARIABLES)
def test_the_short_way_reads_or_leaves_every_other_variable(name):
    mapping, layers, answers = OTHER_VARIABLES[name]
    plot = make(FACETS, mapping, *layers)
    assert nothing_can_be_lost(plot) is answers
    if answers:
        marks, lost = outside_their_panel(plot)
        assert (marks, lost) == (12 if "margins" in name else 6, 0) and read_count(rows_not_drawn(plot).layers[0]) == {}


# --- complete tables that lose rows all the same: found by the review of the first version ------------------------------
SHARES = table(s=["s1", "s1", "s2", "s2"], g=list("abab"), n=[0.0, 0, 3, 7])
ONE_ALONE = table(g=list("aaab"), y=[1.0, 2, 4, 3])
LOST_ALTHOUGH_COMPLETE = {   # name: (table, mapping, layers, rows lost, (marks lost, the rows behind them) or None)
    "shares of a sample whose values are all 0": (
        SHARES, {"x": "s", "y": "n", "fill": "g"}, [layer("geom_col", position="fill")], (0, 1), None),
    "shares of a sample whose weights are all 0": (
        SHARES, {"x": "s", "weight": "n", "fill": "g"}, [layer("geom_bar", position="fill")], (), (2, (0, 1))),
    "shares of a sample whose weights cancel": (
        table(s=["s1", "s1", "s2", "s2"], g=list("aaab"), n=[-2.0, 2, 3, 7]), {"x": "s", "weight": "n", "fill": "g"},
        [layer("geom_bar", position="fill")], (), (1, (0, 1))),
    "a histogram as shares whose weights are 0 in one bin": (
        table(x=[1.0, 1, 9, 9], g=list("abab"), n=[0.0, 0, 3, 7]), {"x": "x", "weight": "n", "fill": "g"},
        [layer("geom_histogram", breaks=[0, 5, 10], position="fill")], (), (2, None)),
    "an error bar of a group with one value": (
        ONE_ALONE, {"x": "g", "y": "y"}, [layer("geom_errorbar", stat="summary", fun_data="mean_sdl")], (), (1, (3,))),
}


@pytest.mark.parametrize("name", list(LOST_ALTHOUGH_COMPLETE))
def test_a_complete_table_that_loses_rows_all_the_same(name):
    data, mapping, layers, rows, marks = LOST_ALTHOUGH_COMPLETE[name]
    plot = make(data, mapping, *layers)
    assert sum(removed_by_plotnine(plot)[0]) > 0, "plotnine removes something here, so there is something to find"
    count = rows_not_drawn(plot)
    assert count.known, count.why_unknown
    assert count.layers[0].rows == rows
    lost = count.layers[0].marks_lost
    assert (sum(one.marks for one in lost), lost[0].rows) == marks if marks else lost == ()
    assert less_than_plotnine_says(plot, count) == []
    assert not nothing_can_be_lost(plot)


def test_a_box_is_drawn_whatever_the_y_of_its_group_is():
    """plotnine leaves an empty y beside every box as soon as one group has a single value; no box needs it."""
    plot = make(ONE_ALONE, {"x": "g", "y": "y"}, layer("geom_boxplot"))
    one = rows_not_drawn(plot).layers[0]
    assert plot.layers[0].geom.REQUIRED_AES.isdisjoint({"y"})
    assert one.losses == () and one.marks == 2 and one.marks_lost == ()


def test_a_weight_of_0_that_is_drawn_is_not_lost():
    """A stacked bar of height 0 has its place on the page, as a column whose value is 0 has."""
    one = rows_not_drawn(make(SHARES, {"x": "s", "weight": "n", "fill": "g"}, layer("geom_bar"))).layers[0]
    assert one.losses == () and one.marks_lost == () and one.marks == 4


def test_an_empty_bin_of_weighted_rows_is_no_mark():
    data = table(x=[1.0, 1, 9, 9], n=[0.0, 0, 3, 7])
    one = rows_not_drawn(make(data, {"x": "x", "weight": "n"}, layer("geom_histogram", breaks=[0, 2, 5, 10]))).layers[0]
    assert one.marks == 2 and one.marks_lost == ()


# --- what is kept apart: how these are told is not decided (current_limits.md), so none is in the losses --------------
def test_a_zero_on_a_log_axis_is_drawn_at_the_edge_and_said_apart():
    one = rows_not_drawn(make(ZERO, XY, layer("geom_point"), layer("scale_y_log10"))).layers[0]
    assert [(loss.cause, loss.columns, loss.rows) for loss in one.at_edge] == [("axis_cannot_show", ("y",), (2,))]
    assert 2 not in one.rows


def test_an_infinite_value_is_drawn_at_the_edge_and_said_apart():
    one = rows_not_drawn(make(INFINITE, XY, layer("geom_point"))).layers[0]
    assert [(loss.cause, loss.columns, loss.rows) for loss in one.at_edge] == [("infinite", ("y",), (2,))]
    assert read_count(one) == NO_Y


def test_an_infinite_y_that_no_range_uses_is_not_at_an_edge():
    one = rows_not_drawn(make(INFINITE, {**XY, "ymin": "x", "ymax": "x"}, layer("geom_errorbar"), layer("geom_blank"))).layers[0]
    assert one.at_edge == () and one.losses == ()


def test_the_points_a_zoom_hides_are_said_apart():
    one = rows_not_drawn(make(TEN, XY, layer("geom_point"), layer("coord_cartesian", ylim=[2, 8]))).layers[0]
    assert one.hidden_by_zoom == (0, 1, 8)
    assert read_count(one) == NO_Y


def test_a_zoom_on_flipped_axes_hides_the_same_points():
    one = rows_not_drawn(make(TEN, XY, layer("geom_point"), layer("coord_flip", ylim=[2, 8]))).layers[0]
    assert one.hidden_by_zoom == (0, 1, 8)


def test_an_axis_made_shorter_hides_points_as_a_zoom_does():
    plot = make(TEN, {"x": "x", "y": "x"}, layer("geom_point"), layer("scale_y_continuous", expand=[-0.2, 0]))   # shows 2.8 to 8.2
    one = rows_not_drawn(plot).layers[0]
    assert one.losses == () and one.hidden_by_zoom == (0, 1, 8, 9)
    assert not nothing_can_be_lost(plot)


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


# --- what the edge of the panel cuts off ---------------------------------------------------------------------------------
MANY = pl.DataFrame({"x": np.random.default_rng(1).normal(5, 2, 200).round(1)}).with_columns(y=pl.col("x") * 2)


@pytest.mark.parametrize("mapping, params", [({"x": "x"}, {}), ({"x": "x"}, {"binwidth": 1}), ({"x": "x"}, {"method": "histodot"})])
def test_a_dot_plot_whose_stacks_are_higher_than_its_panel_is_not_counted(mapping, params):
    plot = make(MANY, mapping, layer("geom_dotplot", **params))
    count = rows_not_drawn(plot)
    assert not nothing_can_be_lost(plot) and not count.known and "higher than its panel" in count.why_unknown
    marks, lost = outside_their_panel(plot)
    assert marks == 200 and lost > 20 and removed_by_plotnine(plot) == [(0, 0)], "the picture cuts dots off and plotnine says nothing"


def test_a_line_of_the_table_that_the_axes_do_not_reach_is_not_counted():
    from plotnine import aes, geom_abline, geom_point, ggplot

    data = table(x=[1.0, 2], y=[1.0, 2], s=[1.0, 1], i=[0.0, 50])
    plot = ggplot(data.to_pandas(), aes("x", "y")) + geom_point() + geom_abline(aes(slope="s", intercept="i"))
    assert outside_their_panel(plot) == (4, 1)
    count = rows_not_drawn(plot)
    assert not nothing_can_be_lost(plot) and not count.known and "geom_abline" in count.why_unknown
    assert rows_not_drawn(make(data, XY, layer("geom_point"), layer("geom_abline", slope=1, intercept=50))).known   # a line of the author


@pytest.mark.parametrize("name", ["geom_text", "geom_label"])
@pytest.mark.parametrize("setting, axis", [({"va": "bottom"}, "y"), ({"va": "top"}, "y"), ({"ha": "left"}, "x"), ({"ha": "right"}, "x")])
def test_a_text_at_the_edge_that_points_outwards_is_not_counted(name, setting, axis):
    data = table(x=X1TO6, y=X1TO6, lab=list("ABCDEF"))
    no_space = layer(f"scale_{axis}_continuous", expand=[0, 0])
    count = rows_not_drawn(make(data, {**XY, "label": "lab"}, layer(name, **setting), no_space))
    assert not count.known and "points outwards" in count.why_unknown
    for layers in ([layer(name, **setting)], [layer(name), no_space]):   # with the usual space, or in the middle of its place
        plot = make(data, {**XY, "label": "lab"}, *layers)
        assert rows_not_drawn(plot).layers[0].rows == () and outside_their_panel(plot) == (6, 0) and not nothing_can_be_lost(plot)


def test_the_picture_has_no_letter_of_a_text_that_points_outwards():
    shown = [picture(make(table(x=X1TO6, y=X1TO6, lab=[*"ABCDE", last]), {**XY, "label": "lab"}, layer("geom_text", ha="left"),
                          layer("scale_x_continuous", expand=[0, 0]))) for last in ("F", " ")]
    assert np.array_equal(*shown), "the last letter is not on the page: the picture is the one without it"


@pytest.mark.parametrize("name", ["geom_text", "geom_label"])
def test_an_empty_text_has_nothing_on_the_page(name):
    data, mapping = table(x=X1TO6, y=X1TO6, lab=["A", "", "C", None, "E", " "]), {**XY, "label": "lab"}
    one = rows_not_drawn(make(data, mapping, layer(name))).layers[0]
    assert read_count(one) == {("no_value", ("lab",)): [1, 3]}
    without = make(data.with_columns(lab=pl.when(pl.col("lab") == "").then(None).otherwise(pl.col("lab"))), mapping, layer(name))
    assert np.array_equal(picture(make(data, mapping, layer(name))), picture(without))


@pytest.mark.parametrize("position, in_the_picture", [("dodge", (1, 0)), ("identity", (2, 1))])
def test_a_violin_that_gets_no_width_is_not_drawn(position, in_the_picture):
    """plotnine takes the width from the violin that has several x, and leaves the ones with a single x without any."""
    plot = make(table(x=[1.0, 1, 1, 2, 3, 3], y=[1.0, 2, 4, 1, 3, 4], g=list("aaabbb")), {**XY, "fill": "g"},
                layer("geom_violin", position=position))
    one = rows_not_drawn(plot).layers[0]
    assert [lost.rows for lost in one.marks_lost] == [(0, 1, 2)] and removed_by_plotnine(plot) == [(0, 0)]
    assert outside_their_panel(plot) == in_the_picture, "one shape can be seen, for two violins"


def test_a_sina_that_is_shifted_as_well_is_not_counted():
    assert "sina" in unknown(make(TEN, {"x": "g", "y": "x"}, layer("geom_sina", position="jitter", random_state=1)))


def test_a_mark_outside_its_panel_without_a_zoom_gives_no_count(monkeypatch):
    """The guard for what nobody has thought of: a build whose axes do not hold its marks (made here by hand)."""
    from plotnine.facets.layout import Layout

    own = Layout.setup_panel_params

    def narrow(self, coord):
        own(self, coord)
        for view in self.panel_params:
            view.x.range = (0, 5)

    monkeypatch.setattr(Layout, "setup_panel_params", narrow)
    assert "outside its panel" in not_watched(make(TEN, XY, layer("geom_point")))


def test_a_rug_whose_ticks_are_outside_is_not_counted():
    assert "rug" in unknown(make(TEN, XY, layer("geom_rug", length=-0.03)))
    assert "rug" in unknown(make(TEN, XY, layer("geom_rug", length=0)))


# --- a plot that was drawn already ---------------------------------------------------------------------------------------
REWRITTEN = {
    "a two-dimensional histogram with breaks": ({"x": "x", "y": "z"}, layer("geom_bin_2d", breaks=[[0, 5, 10], [0, 5, 10]])),
    "a two-dimensional histogram": ({"x": "x", "y": "z"}, layer("geom_bin_2d", bins=3)),
    "a sina": ({"x": "g", "y": "x"}, layer("geom_sina", random_state=0)),
    "quantile lines": ({"x": "x", "y": "z"}, layer("geom_quantile")),
}


@pytest.mark.parametrize("name", list(REWRITTEN))
def test_a_statistic_whose_settings_the_draw_changed_is_refused_by_name(name):
    mapping, one = REWRITTEN[name]
    plot = make(TEN.with_columns(z=pl.col("x")), mapping, one)
    assert rows_not_drawn(plot).known
    picture(plot)
    assert "wrote its own settings" in rows_not_drawn(plot).why_unknown


# --- no count is said, never guessed -----------------------------------------------------------------------------------
def unknown(plot):
    count = rows_not_drawn(plot)
    assert not count.known and count.layers == () and count.rows == TEN.height
    assert not nothing_can_be_lost(plot)
    return count.why_unknown


def not_watched(plot):
    """The short way knows nothing of a plotnine that changed: that is why it answers for one version only."""
    count = rows_not_drawn(plot)
    assert not count.known and count.layers == ()
    return count.why_unknown


def test_a_geom_that_was_not_studied_is_not_counted(monkeypatch):
    monkeypatch.delitem(counting.GEOMS, "geom_point")
    assert "geom_point" in unknown(make(TEN, XY, layer("geom_point")))


def test_a_statistic_that_was_not_studied_is_not_counted(monkeypatch):
    monkeypatch.setattr(counting, "STATS", counting.STATS - {"stat_bin"})
    assert "stat_bin" in unknown(make(TEN, {"x": "y"}, layer("geom_histogram", bins=5)))


def test_a_build_that_fails_is_not_counted(monkeypatch, caplog):
    from plotnine.layer import layer as plotnine_layer

    def broken(self, layout):
        raise RuntimeError("the inside of plotnine changed")

    monkeypatch.setattr(plotnine_layer, "compute_position", broken)
    count = rows_not_drawn(make(TEN, XY, layer("geom_point")))
    assert count.error_kind == "RuntimeError"      # for the run record
    why = count.why_unknown
    assert "RuntimeError" not in why and "the inside of plotnine changed" not in why      # the reason goes into an export: plain words only
    assert "the inside of plotnine changed" in caplog.text


# every place the count watches, and how a new plotnine could pass it by: the class calls its own method, not the copy's
WATCHED_PLACES = {
    "compute_aesthetics": ("layer", "Layers", "compute_aesthetics"), "setup_data": ("layer", "Layers", "setup_data"),
    "compute_statistic": ("layer", "Layers", "compute_statistic"), "compute_position": ("layer", "Layers", "compute_position"),
}


@pytest.mark.parametrize("place", list(WATCHED_PLACES))
@pytest.mark.parametrize("name", ["geom_point", "geom_smooth"])
def test_a_place_of_a_layer_that_is_passed_by_is_not_counted(place, name, monkeypatch):
    from plotnine.layer import Layers
    from plotnine.layer import layer as plotnine_layer

    own = getattr(plotnine_layer, place)
    monkeypatch.setattr(Layers, place, lambda self, *args: [own(one, *args) for one in self] and None)
    assert place in not_watched(make(TEN, XY, layer(name, **({"method": "lm"} if name == "geom_smooth" else {}))))


@pytest.mark.parametrize("place", ["compute_panel", "compute_group"])
@pytest.mark.parametrize("name, mapping, params", [
    ("geom_smooth", XY, {"method": "lm"}), ("geom_histogram", {"x": "x"}, {"bins": 5}), ("geom_sina", {"x": "g", "y": "x"}, {"random_state": 1}),
    ("stat_summary", {"x": "g", "y": "x"}, {"fun_data": "mean_se"}), ("geom_count", XY, {}), ("stat_unique", XY, {})])
def test_a_place_of_a_statistic_that_is_passed_by_is_not_counted(place, name, mapping, params, monkeypatch):
    from plotnine.stats.stat import stat as plotnine_stat

    plot = make(TEN, mapping, layer(name, **params))
    kind = type(plot.layers[0].stat)
    own_panel, own_group = kind.compute_panel, kind.compute_group
    if place == "compute_panel":
        def compute_layer(self, data, layout, own_layer=plotnine_stat.compute_layer):
            self.__dict__["compute_panel"] = lambda data, scales: own_panel(self, data, scales)
            return own_layer(self, data, layout)

        monkeypatch.setattr(kind, "compute_layer", compute_layer)
    elif name in ("stat_summary", "geom_count", "stat_unique"):
        assert rows_not_drawn(plot).known, "these work on a whole panel, never group by group"
        return
    else:
        def compute_panel(self, data, scales):
            self.__dict__["compute_group"] = lambda data, scales: own_group(self, data, scales)
            return own_panel(self, data, scales)

        monkeypatch.setattr(kind, "compute_panel", compute_panel)
    assert place in not_watched(plot)


@pytest.mark.parametrize("place", ["train_position", "map_position"])
def test_a_place_of_the_axes_that_is_passed_by_is_not_counted(place, monkeypatch):
    from plotnine.facets.layout import Layout

    own_setup, own = Layout.setup, getattr(Layout, place)

    def setup(self, *args):
        self.__dict__[place] = lambda *given: own(self, *given)
        return own_setup(self, *args)

    monkeypatch.setattr(Layout, "setup", setup)
    assert place in not_watched(make(TEN, XY, layer("geom_point")))


def test_steps_in_another_order_are_not_counted(monkeypatch):
    """The causes are read from the order of the steps, so another order is a build that was not studied."""
    from plotnine.layer import Layers

    own = Layers.setup_data
    monkeypatch.setattr(Layers, "setup_data", lambda self: (own(self), own(self)) and None)
    assert "setup_data" in not_watched(make(TEN, XY, layer("geom_point")))


def test_a_table_whose_rows_all_lack_a_value_is_counted():
    """No panel reaches the statistic then: that is no place passed by."""
    nothing = table(x=[1.0, 2], y=[None, None]).with_columns(pl.col("y").cast(pl.Float64))
    assert read_count(rows_not_drawn(make(nothing, {"x": "y"}, layer("geom_histogram", bins=3), layer("lims", x=[0, 3]))).layers[0]) == {
        ("no_value", ("y",)): [0, 1]}


CUT_JITTER = layer("modif_geom_jitter", height=2, width=0), layer("scale_y_continuous", limits=[1, 10])


def test_shifted_points_with_limits_are_the_same_after_the_draw(monkeypatch):
    """plotnine copies the generator of this position for every build, so the points counted are the points of the picture."""
    kept, make_copy = [], counting._copy_to_watch
    monkeypatch.setattr(counting, "_copy_to_watch", lambda one: kept.append(make_copy(one)) or kept[-1])
    plot = make(TEN, XY, *CUT_JITTER)
    first = rows_not_drawn(plot)
    assert first.known and {cause for cause, _ in read_count(first.layers[0])} == {"no_value", "outside_limits"}
    picture(plot)
    assert rows_not_drawn(plot) == first
    before, after = (one.layers[0].data["y"].to_numpy(dtype=float) for one in kept)
    assert np.array_equal(before, after, equal_nan=True)


@pytest.mark.parametrize("name, mapping, params", [
    ("geom_point", {"x": "g", "y": "x", "fill": "g"}, {"position": "jitterdodge", "random_state": 1}),
    ("stat_summary", {"x": "g", "y": "x"}, {"fun_data": "mean_cl_boot", "random_state": 1}),
    ("stat_summary_bin", {"x": "x", "y": "x"}, {"fun_data": "mean_cl_boot", "bins": 1, "random_state": 1})])
def test_what_a_draw_moves_is_not_counted_after_it(name, mapping, params, monkeypatch):
    """With limits another place can be a place outside them. The first half shows that the refusal has a reason."""
    kept, make_copy = [], counting._copy_to_watch
    monkeypatch.setattr(counting, "_copy_to_watch", lambda one: kept.append(make_copy(one)) or kept[-1])
    free = make(TEN, mapping, layer(name, **params))
    rows_not_drawn(free), picture(free), rows_not_drawn(free)
    before, after = (one.layers[0].data.select_dtypes("number") for one in kept)
    assert not before.equals(after)
    for cut in (layer("scale_y_continuous", limits=[1, 9]), layer("coord_cartesian", ylim=[1, 9])):
        plot = make(TEN, mapping, layer(name, **params), cut)
        assert rows_not_drawn(plot).known
        picture(plot)
        assert "before drawing" in unknown(plot)


def test_a_summary_without_random_samples_is_counted_after_the_draw():
    plot = make(TEN, {"x": "g", "y": "x"}, layer("stat_summary", fun_data="mean_se"), layer("scale_y_continuous", limits=[1, 9]))
    first = rows_not_drawn(plot)
    picture(plot)
    assert first.known and rows_not_drawn(plot) == first


def test_shifted_points_without_a_seed_are_not_counted_after_the_draw():
    """A plain plotnine plot can have no seed (a recipe cannot): the next build then shifts the points anew."""
    from plotnine import aes, geom_jitter, ggplot, scale_y_continuous

    plot = ggplot(TEN.to_pandas(), aes("x", "y")) + geom_jitter(height=2) + scale_y_continuous(limits=(1, 10))
    assert rows_not_drawn(plot).known
    plot.figure = None   # what a draw leaves on the plot
    assert "before drawing" in rows_not_drawn(plot).why_unknown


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


@pytest.mark.parametrize("name", ["geom_text", "geom_label"])
def test_words_whose_size_cell_is_empty_are_counted(name):
    # plotnine gives such a word no size: the page shows a speck in its place, nothing a reader can read
    table = TEN.with_columns(size=pl.Series([1.0, 2, None, 1, 2, 1, 2, 1, 2, 1], strict=False), y=pl.col("x"), lab=pl.col("g"))
    count = rows_not_drawn(make(table, {"x": "x", "y": "y", "label": "lab", "size": "size"}, layer(name)))
    assert count.known, count.why_unknown
    assert read_count(count.layers[0]) == {(counting.NO_VALUE, ("size",)): [2]}

    def inked(values, without):
        shown = values if without is None else values.filter(pl.int_range(pl.len()) != without)
        return picture(make(shown, {"x": "x", "y": "y", "label": "lab", "size": "size"}, layer(name), layer("theme_void"))).astype(int)

    speck = np.any(inked(table, None) != inked(table, 2), axis=-1).sum()
    word = np.any(inked(table, None) != inked(table, 1), axis=-1).sum()      # a word of the largest size
    assert speck < word / 4, (speck, word)   # no letter is there: what is left of the word is not to be read
