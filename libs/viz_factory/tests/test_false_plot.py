"""A plot that would show something the data does not say is refused and named (FOR_EVE items 445, 446, 484 and 485); a plot that is only cut or has an empty cell is drawn.

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/viz_factory.py
# doc: .claude/design/current_limits.md
# @end_deps
"""
import datetime
import math

import polars as pl
import pytest
from matplotlib import pyplot as plt
from utils.errors import VisualizationError
from viz_factory.false_plot import CALCULATED, ONE_MARK_FOR_A_ROW
from viz_factory.rows_not_drawn import rows_not_drawn
from viz_factory.viz_factory import VizFactory, draw_checked, show_draw_errors

INF, NAN = math.inf, math.nan


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


POINTS, BARS = layer("geom_point"), layer("geom_col")
LOG_Y, LOG_X = layer("scale_y_log10"), layer("scale_x_log10")
Y_TO_10 = layer("scale_y_continuous", limits=[0, 10])


def make(table, mapping, *layers, **recipe):
    return VizFactory().render(pl.DataFrame(table, strict=False).lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}, **recipe}, "p")


def values(*y):
    return {"n": list(range(len(y))), "conc": [None if v is None else float(v) for v in y], "g": [f"s{i}" for i in range(len(y))]}


def refusal(plot) -> str:
    with pytest.raises(VisualizationError) as caught:
        draw_checked(plot)
    assert plt.get_fignums() == [], "nothing was drawn"
    return str(caught.value)


def draw(plot):
    plt.close(draw_checked(plot))


XY, YX, BY_G = {"x": "n", "y": "conc"}, {"x": "conc", "y": "n"}, {"x": "g", "y": "conc"}


# --- 445: values that a scale has no place for ------------------------------------------------------------------------------
@pytest.mark.parametrize("table, mapping, scale, words", [
    (values(0, 1, 10, 0), XY, LOG_Y, "2 of 4 rows hold a value in 'conc' that the log10 axis of y has no place for (2 are 0)"),
    (values(0, 1, 10, -5), YX, LOG_X, "2 of 4 rows hold a value in 'conc' that the log10 axis of x has no place for (1 is 0, 1 is below 0)"),
    (values(-5, 1, 10), XY, layer("scale_y_sqrt"), "that the sqrt axis of y has no place for (1 is below 0)"),
    (values(0, 1, 10), XY, layer("scale_y_continuous", trans="log2"), "the log2 axis of y has no place for (1 is 0)"),
    (values(0, 1, 10), XY, layer("scale_y_continuous", trans="reciprocal"), "the reciprocal axis of y has no place for (1 is 0)"),
    (values(-1, 1, 10), XY, layer("scale_y_continuous", trans="log1p"), "the log1p axis of y has no place for (1 is below 0)"),
    (values(0.2, 0.5, 2), XY, layer("scale_y_continuous", trans="asn"), "(1 is above what this scale can hold)"),
    (values(INF, 1, 10), XY, layer("scale_y_reverse"), "the reverse axis of y has no place for (1 is infinite)"),
    (values(0, 1, 10), {"x": "n", "y": "n", "color": "conc"}, layer("scale_color_continuous", trans="log10"), "the log10 scale of color has no place for (1 is 0)"),
    (values(-2, 1, 10), {"x": "n", "y": "n", "fill": "conc"}, layer("scale_fill_continuous", trans="log10"), "the log10 scale of fill has no place for (1 is below 0)"),
    (values(-2, 1, 10), {"x": "n", "y": "n", "size": "conc"}, layer("scale_size_continuous", trans="log10"), "the log10 scale of size has no place for (1 is below 0)"),
    (values(0, 1, 10), XY, layer("coord_trans", y="log10"), "the log10 axis of y has no place for (1 is 0)"),
])
def test_a_value_without_a_place_is_refused_with_its_column_and_the_number_of_rows(table, mapping, scale, words):
    text = refusal(make(table, mapping, POINTS, scale))
    assert text.startswith("Plot 'p', layer 1 (plotnine_geom_point): ") and words in text
    assert "a filter that leaves these rows out" in text and "audit step" in text


def test_the_fix_names_an_axis_that_holds_0_and_that_axis_draws():
    text = refusal(make(values(0, 1, 10), XY, POINTS, LOG_Y))
    assert "`trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0" in text and "symlog" not in text, "symlog fails in plotnine when the values are small"
    for numbers in [(-5, 0, 1, 100), (-5, 0, 0.3, 0.6), (0, 1, 2, 3), (0, 1, 2, 5, 8)]:
        draw(make(values(*numbers), XY, POINTS, layer("scale_y_continuous", trans="pseudo_log")))
    draw(make(values(0, 1, 10), XY, POINTS, layer("scale_y_continuous", trans="sqrt")))


@pytest.mark.parametrize("bad", [INF, -INF])
@pytest.mark.parametrize("mapping", [XY, YX, {"x": "n", "y": "n", "color": "conc"}])
def test_an_infinite_value_has_no_place_on_any_scale_and_another_scale_is_no_fix(bad, mapping):
    text = refusal(make(values(1, 2, bad), mapping, POINTS))
    assert "1 of 3 rows hold a value in 'conc'" in text and "(1 is infinite)" in text
    assert "a division by 0?" in text and "pseudo_log" not in text


def test_two_columns_are_both_named():
    text = refusal(make({"a": [0.0, 1, 2], "b": [1.0, 0, 0]}, {"x": "a", "y": "b"}, POINTS, LOG_X, LOG_Y))
    assert "1 of 3 rows hold a value in 'a'" in text and "2 of 3 rows hold a value in 'b'" in text


@pytest.mark.parametrize("table, mapping, layers", [
    (values(None, 1, 10), XY, [POINTS, LOG_Y]),                              # an empty cell keeps its rule: counted and told
    (values(NAN, 1, 10), XY, [POINTS, LOG_Y]),
    (values(0, 1, 10), XY, [POINTS]),
    (values(-1, 1, 10), XY, [POINTS, layer("scale_y_reverse")]),
    (values(1, 10, 50), XY, [POINTS, Y_TO_10]),                              # a point outside the limits: counted and told (D-1510)
    (values(1, 10, 50), XY, [layer("geom_line"), Y_TO_10]),
    (values(1, 10, 50), {"x": "n", "y": "n", "color": "conc"}, [POINTS, layer("scale_color_continuous", limits=[0, 10])]),
    ({"d": [datetime.date(2024, 1, d) for d in (1, 5, 9)], "y": [1, 2, 3]}, {"x": "d", "y": "y"}, [POINTS]),
    (values(1, 2, 3), XY, [POINTS, layer("annotate", geom="rect", xmin=0, xmax=1, ymin=-INF, ymax=INF, alpha=0.2)]),   # "to the edge", written on purpose
    (values(1, 2, 3), XY, [POINTS, layer("annotate", geom="rect", xmin=0, xmax=1, ymin=1, ymax=INF, alpha=0.2), LOG_Y]),
])
def test_what_is_not_false_is_drawn(table, mapping, layers):
    draw(make(table, mapping, *layers))


def test_a_value_written_in_a_layer_of_the_recipe_is_told_as_such():
    text = refusal(make(values(1, 2, 3), XY, POINTS, layer("geom_hline", yintercept=0), LOG_Y))
    assert "layer 2 (plotnine_geom_hline): the recipe writes a value for 'yintercept' that the log10 axis of y has no place for (1 is 0)" in text
    assert "write another value in this layer" in text


def test_minus_infinity_written_in_a_layer_is_no_edge_of_a_log_axis():
    """plotnine leaves the whole shape out there, without a word."""
    text = refusal(make(values(1, 2, 3), XY, POINTS, layer("annotate", geom="rect", xmin=0, xmax=1, ymin=-INF, ymax=INF, alpha=0.2), LOG_Y))
    assert "layer 2 (plotnine_annotate): the recipe writes a value for 'ymin' that the log10 axis of y has no place for (1 is infinite)" in text


@pytest.mark.parametrize("transformed", [{"y": "sqrt"}, {"y": "reverse"}, {"x": "log10"}, {"x": "sqrt", "y": "sqrt"}])
def test_the_infinite_ends_that_an_ecdf_makes_itself_are_no_values_of_the_table(transformed):
    draw(make(values(1, 2, 3, 4), {"x": "conc"}, layer("stat_ecdf"), layer("coord_trans", **transformed)))


def test_a_coordinate_system_refuses_the_values_of_the_table_and_an_ecdf_that_starts_at_0():
    ecdf = layer("stat_ecdf")
    assert "1 of 4 rows hold a value in 'conc' that the log10 axis of x has no place for (1 is 0)" in refusal(make(values(0, 1, 2, 3), {"x": "conc"}, ecdf, layer("coord_trans", x="log10")))
    text = refusal(make(values(1, 2, 3), {"x": "conc"}, ecdf, layer("coord_trans", y="log10")))
    assert "that the statistic calculates for y have no place on the log10 axis of y (plotnine_coord_trans)" in text, "the picture would be empty"
    draw(make(values(1, 2, 3), {"x": "conc"}, ecdf, LOG_Y))


# --- limits with one end that follows the data ----------------------------------------------------------------------------------
@pytest.mark.parametrize("scale, limits, shown", [
    ("scale_y_continuous", [0, None], (0, 10)), ("scale_y_continuous", [None, 100], (1, 100)),
    ("scale_y_log10", [0.1, None], (-1, 1)), ("scale_y_log10", [None, 100], (0, 2)),
    ("scale_y_sqrt", [0, None], (0, 10 ** 0.5)), ("scale_y_sqrt", [None, 100], (1, 10)),
    ("scale_y_reverse", [0, None], (-10, 0)), ("scale_y_reverse", [None, 100], (-100, -1)),
])
@pytest.mark.parametrize("bars", [False, True])
def test_a_free_end_follows_the_data_on_every_axis(scale, limits, shown, bars):
    """plotnine transforms the free end a second time: down to 1e-246 on a log axis, and most of the data cut off on a square root axis."""
    if bars and "log" not in scale:
        shown = (min(shown[0], 0), max(shown[1], 0))        # a bar starts at 0
    figure = draw_checked(make(values(1, 5, 10), BY_G if bars else XY, BARS if bars else POINTS, layer(scale, limits=limits, expand=[0, 0])))
    assert figure.axes[0].get_ylim() == pytest.approx(shown)
    plt.close(figure)


def test_a_free_end_of_a_date_axis_follows_the_data():
    days = [datetime.date(2024, 1, d) for d in (1, 5, 9)]
    for limits in ([days[0], None], [None, days[2]]):
        figure = draw_checked(make({"d": days, "y": [1, 2, 3]}, {"x": "d", "y": "y"}, POINTS, layer("scale_x_date", limits=limits, expand=[0, 0])))
        assert figure.axes[0].get_xlim() == pytest.approx((19723, 19731))
        plt.close(figure)


def test_a_cut_at_one_written_end_is_told_with_that_end_only():
    assert "the limits written for y (from 3) leave out 1 of 3 rows (at 1)" in refusal(make(values(1, 5, 10), BY_G, BARS, layer("scale_y_log10", limits=[3, None])))
    assert "the limits written for y (up to 6) leave out 1 of 3 rows (at 10)" in refusal(make(values(1, 5, 10), BY_G, BARS, layer("scale_y_continuous", limits=[None, 6])))


@pytest.mark.parametrize("limits", [[0, None], [0, 100], [None, 0], [-5, 100]])
def test_a_limit_that_the_axis_has_no_place_for_is_refused_and_not_drawn_down_to_nothing(limits):
    text = refusal(make(values(1, 5, 10), XY, POINTS, layer("scale_y_log10", limits=limits)))
    assert "layer 2 (plotnine_scale_y_log10): the recipe writes " in text and "for y, and the log10 axis of y has no place for it" in text
    assert "write a limit that this axis can hold, above 0, or `null` for an end that follows the data" in text and (0 not in limits or "the limit 0 " in text)


def test_a_count_of_0_is_no_bar_but_would_be_a_line_to_the_edge():
    table = {"v": [1.0, 1, 2, 2, 9, 9]}
    draw(make(table, {"x": "v"}, layer("geom_histogram", bins=8), LOG_Y))
    text = refusal(make(table, {"x": "v"}, layer("geom_freqpoly", bins=8), LOG_Y))
    assert "values that the statistic calculates for y are 0" in text


def test_bars_on_a_log_axis_draw_and_a_bar_of_0_from_the_data_is_refused():
    draw(make(values(0.5, 5, 50), BY_G, BARS, LOG_Y))
    assert "(1 is 0)" in refusal(make(values(0, 5, 50), BY_G, BARS, LOG_Y))


def test_bars_under_a_log_coordinate_system_would_be_an_empty_picture():
    assert "the shapes of this layer start at 0" in refusal(make(values(1, 5, 50), BY_G, BARS, layer("coord_trans", y="log10")))
    draw(make(values(1, 5, 50), BY_G, BARS, layer("coord_trans", y="sqrt")))


# --- 446: bars that the limits leave out --------------------------------------------------------------------------------------
COUNTED = {"g": ["a"] * 3 + ["b"] * 12}
SPREAD = {"v": [1.0, 1, 1, 2, 2, 3, 8, 9]}


@pytest.mark.parametrize("table, mapping, bars, limits, words", [
    (values(2, 5, 12), BY_G, BARS, Y_TO_10, "the limits written for y (0 to 10) leave out 1 of 3 rows (at 12)"),
    (values(2, 5, 12), BY_G, BARS, layer("lims", y=[0, 10]), "the limits written for y (0 to 10) leave out 1 of 3 rows (at 12)"),
    (values(2, 5, 12), BY_G, BARS, layer("scale_y_continuous", limits=[1, 20]), "leave out 3 of 3 bars (at 0)"),
    ({"g": ["a", "a", "b"], "k": ["u", "v", "u"], "y": [6, 7, 3]}, {"x": "g", "y": "y", "fill": "k"}, BARS, Y_TO_10, "leave out 1 of 3 bars"),
    (COUNTED, {"x": "g"}, layer("geom_bar"), Y_TO_10, "leave out 1 of 2 bars (at 12)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[1, 9]), "the limits written for x (1 to 9) leave out 2 of 5 bars (from 0.5 to 9.5)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[0, 5]), "the limits written for x (0 to 5) leave out 2 of 8 rows (from 8 to 9)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_y_continuous", limits=[0, 2]), "leave out 1 of 5 bars (at 3)"),
    (values(2, 5, 12), BY_G, BARS, layer("scale_x_discrete", limits=["s0", "s1"]), "the limits written for x ('s0', 's1') leave out 1 of 3 rows of 'g' ('s2')"),
    (values(20, 50, 120), BY_G, BARS, layer("scale_y_continuous", trans="log10", limits=[1, 100]), "the limits written for y (1 to 100) leave out 1 of 3 rows (at 120)"),
])
def test_a_bar_that_the_limits_leave_out_is_refused_and_the_scale_is_named(table, mapping, bars, limits, words):
    text = refusal(make(table, mapping, bars, limits))
    assert text.startswith(f"Plot 'p', layer 2 ({limits['name']}): ") and words in text
    assert ("name every category in the limits of x" if "discrete" in limits["name"] else "so that the axis follows the data") in text and "audit step" not in text


def test_the_limits_of_plot_defaults_are_named_where_they_are_written():
    text = refusal(make(values(2, 5, 12), BY_G, BARS, plot_defaults={"layers": [Y_TO_10]}))
    assert "plot_defaults layer 1 (plotnine_scale_y_continuous)" in text


@pytest.mark.parametrize("table, mapping, bars, more", [
    (values(2, 5, 12), BY_G, BARS, layer("scale_y_continuous", limits=[0, 12])),
    (values(2, 5, 12), BY_G, BARS, layer("coord_cartesian", ylim=[0, 10])),      # a zoom is told, not refused (READING)
    (values(2, 5, None), BY_G, BARS, layer("scale_y_continuous", limits=[0, 12])),
    (values(0, 5, 10), BY_G, BARS, layer("scale_x_discrete", limits=["s2", "s1", "s0"])),   # the order of the categories
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[0, 10])),   # the bins cut at 0 and 10 hold no row
])
def test_bars_that_are_all_there_are_drawn(table, mapping, bars, more):
    draw(make(table, mapping, bars, more))


# --- 484: rows that the limits leave out of a calculated shape ------------------------------------------------------------------
SAMPLES = {"g": ["a"] * 8 + ["b"] * 8, "v": [1.0, 1, 1, 2, 2, 3, 8, 9] * 2, "w": [1.0, 2, 3, 4, 5, 6, 7, 8] * 2}
G_V, W_V = {"x": "g", "y": "v"}, {"x": "w", "y": "v"}
MEAN = {"fun_data": "mean_se", "random_state": 0}
Y_TO_8, X_TO_6 = layer("scale_y_continuous", limits=[0, 8]), layer("scale_x_continuous", limits=[0, 6])
SHAPES = {
    "boxplot": (layer("geom_boxplot"), G_V, "the boxplot"), "its statistic": (layer("stat_boxplot"), G_V, "the boxplot"),
    "violin": (layer("geom_violin"), G_V, "the violin"), "smooth": (layer("geom_smooth", method="lm"), W_V, "the smooth line"),
    "summary": (layer("stat_summary", **MEAN), G_V, "the summary"), "bars of means": (layer("geom_bar", stat="summary", **MEAN), G_V, "the summary"),
    "line of means": (layer("geom_line", stat="summary", **MEAN), W_V, "the summary"), "quantiles": (layer("geom_quantile"), W_V, "the quantile lines"),
    "ellipse": (layer("stat_ellipse"), W_V, "the ellipse"), "hull": (layer("stat_hull"), W_V, "the hull"), "cells": (layer("geom_bin_2d", bins=4), W_V, "the counts"),
}


@pytest.mark.parametrize("name", list(SHAPES))
def test_a_calculated_shape_that_loses_rows_to_the_limits_is_refused(name):
    shape, mapping, words = SHAPES[name]
    text = refusal(make(SAMPLES, mapping, shape, Y_TO_8))
    assert text.startswith("Plot 'p', layer 2 (plotnine_scale_y_continuous): the limits written for y (0 to 8) leave out 2 of 16 rows of 'v' (at 9), and "
                           f"{words} would be calculated without them")
    for fix in ("take the limits of y out of the recipe", "a zoom (plotnine_coord_cartesian with `ylim`), which changes no number", "write a filter step before the plot"):
        assert fix in text
    draw(make(SAMPLES, mapping, shape, layer("coord_cartesian", ylim=[0, 8])))


@pytest.mark.parametrize("shape, mapping, words", [
    (layer("geom_smooth", method="lm"), W_V, "leave out 4 of 16 rows of 'w' (from 7 to 8), and the smooth line"),
    (layer("geom_density"), {"x": "v"}, "leave out 4 of 16 rows of 'v' (from 8 to 9), and the density"),
    (layer("stat_ecdf"), {"x": "v"}, "leave out 4 of 16 rows of 'v' (from 8 to 9), and the cumulative curve"),
    (layer("geom_freqpoly", bins=4), {"x": "v"}, "leave out 4 of 16 rows of 'v' (from 8 to 9), and the counts"),
])
def test_the_limits_of_x_count_too(shape, mapping, words):
    assert "the limits written for x (0 to 6) " + words in refusal(make(SAMPLES, mapping, shape, X_TO_6))


@pytest.mark.parametrize("limits, where", [
    ({"more": [layer("lims", y=[0, 8])]}, "layer 2 (plotnine_lims)"),
    ({"defaults": {"layers": [Y_TO_8]}}, "plot_defaults layer 1 (plotnine_scale_y_continuous)"),
    ({"more": [layer("scale_y_continuous", limits=[None, 8])]}, "the limits written for y (up to 8)"),
])
def test_the_limits_are_found_wherever_they_are_written(limits, where):
    assert where in refusal(make(SAMPLES, G_V, layer("geom_boxplot"), *limits.get("more", []), plot_defaults=limits.get("defaults", {})))


def test_a_category_that_the_limits_leave_out_is_told_as_a_category():
    text = refusal(make(SAMPLES, G_V, layer("geom_boxplot"), layer("scale_x_discrete", limits=["b"])))
    assert "the limits written for x ('b') leave out 8 of 16 rows of 'g' ('a'): plotnine would draw them at the place of another value" in text and "Fix: name every category" in text
    assert "zoom" not in text
    draw(make(SAMPLES, G_V, layer("geom_boxplot"), layer("scale_x_discrete", limits=["b", "a"])))


@pytest.mark.parametrize("table, mapping, layers", [
    (SAMPLES, G_V, [layer("geom_boxplot"), layer("scale_y_continuous", limits=[0, 9])]),     # every row is inside
    (SAMPLES, G_V, [layer("geom_boxplot"), layer("scale_y_continuous", limits=[0, None])]),
    ({"g": ["a"] * 5, "v": [1.0, 2, 3, None, NAN]}, G_V, [layer("geom_boxplot"), Y_TO_8]),   # an empty cell keeps its own rule
    ({"g": ["a"] * 4 + [None], "v": [1.0, 2, 3, 4, 5]}, G_V, [layer("geom_boxplot"), Y_TO_8]),
    (SAMPLES, W_V, [layer("geom_count"), Y_TO_8]),                                           # one mark for a place: a point (D-1510)
    (SAMPLES, G_V, [layer("geom_sina", random_state=1), Y_TO_8]),
    (SAMPLES, {"sample": "v"}, [layer("geom_qq"), Y_TO_8]),
    (SAMPLES, W_V, [layer("geom_line"), Y_TO_8]),
])
def test_what_is_calculated_from_every_row_and_points_are_drawn(table, mapping, layers):
    draw(make(table, mapping, *layers))


def test_a_row_without_a_category_is_not_a_row_that_the_limits_leave_out():
    """Its value is past the limit too, and it was never in the calculation: only the other row counts."""
    table = {"w": [1.0, 2, 3, 4, None], "v": [1.0, 2, 3, 9, 9]}
    assert "leave out 1 of 5 rows of 'v' (at 9)" in refusal(make(table, W_V, layer("geom_smooth", method="lm"), Y_TO_8))
    draw(make({"w": [1.0, 2, 3, 4, None], "v": [1.0, 2, 3, 4, 9]}, W_V, layer("geom_smooth", method="lm"), Y_TO_8))


def test_every_statistic_has_its_place_as_calculated_or_as_one_mark_for_a_row():
    """A new statistic of plotnine must be looked at and put in one of the two lists (until then it is refused under its own name)."""
    import plotnine
    known = {name.replace("bin2d", "bin_2d") for name in dir(plotnine) if name.startswith("stat_")}
    assert known - {"stat_function"} == {*CALCULATED, *ONE_MARK_FOR_A_ROW} and not set(CALCULATED) & set(ONE_MARK_FOR_A_ROW)


# --- 485: a shape with a size that the limits cut or leave out ------------------------------------------------------------------
# (every registered geom and statistic: test_limits_of_every_component.py)
THREE = {"x": [1.0, 2, 3], "g": ["a", "b", "c"], "k": ["u", "u", "v"], "y": [2.0, 5, 12], "lo": [1.0, 3, 4], "hi": [3.0, 6, 13]}
X_Y, ENDS = {"x": "x", "y": "y"}, {"x": "g", "ymin": "lo", "ymax": "hi"}


def y_to(top, low=0):
    return layer("scale_y_continuous", limits=[low, top])


@pytest.mark.parametrize("mapping, layers, words", [
    (X_Y, [layer("geom_area"), y_to(10)], "(0 to 10) leave out 1 of 3 rows of 'y' (at 12), and the area would not be whole"),
    ({"x": "x", "ymin": "lo", "ymax": "hi"}, [layer("geom_ribbon"), y_to(12)], "1 of 3 rows of 'hi' (at 13), and the ribbon would not be whole"),
    (ENDS, [layer("geom_errorbar"), y_to(12)], "leave out 1 of 3 rows ('hi' at 13): plotnine does not draw an error bar whole when one of its ends is past a limit"),
    (X_Y, [layer("geom_tile"), y_to(12)], "cut 1 of 3 tiles (at 13.5): plotnine does not draw a tile whole when one of its ends is past a limit"),     # its value is inside, its edge is not
    (X_Y, [layer("geom_tile"), layer("lims", x=[1, 3.5])], "the limits written for x (1 to 3.5) cut 1 of 3 tiles (at 0.5)"),
    (X_Y, [layer("geom_tile"), layer("lims", x=[1, 3])], "the limits written for x (1 to 3) cut 2 of 3 tiles (from 0.5 to 3.5)"),        # both ends of the axis count
    (ENDS, [layer("geom_errorbar"), y_to(12, 2)], "leave out 2 of 3 rows ('lo' at 1, 'hi' at 13)"),
    ({"y": "g", "xmin": "lo", "xmax": "hi"}, [layer("geom_errorbarh"), layer("scale_y_discrete", limits=["a", "b"])], "('a', 'b') leave out 1 of 3 rows of 'g' ('c')"),
    (X_Y, [layer("geom_point"), layer("annotate", geom="rect", xmin=1, xmax=2, ymin=0, ymax=50), y_to(20)], "leave out 1 of 1 row ('ymax' at 50)"),
    ({"x": "x", "y": "y", "fill": "k"}, [layer("geom_area", position="stack"), layer("geom_area", position="stack"), y_to(12)], None),       # the pieces lie beside one another
])
def test_a_shape_that_the_limits_cut_is_refused_and_named(mapping, layers, words):
    plot = make(THREE, mapping, *layers)
    if words is None:
        return draw(plot)
    text = refusal(plot)
    assert words in text and f"layer {len(layers)} (" in text, "the layer that writes the limits is named"
    assert ("name every category" if "discrete" in str(layers) else "which takes nothing away") in text
    assert ("write a filter step" in text) is ("1 of 1 " not in text), "no filter helps when every row is past a limit"


def test_the_top_of_a_stacked_area_and_the_end_of_a_calculated_error_bar_are_ends_too():
    """No row is past the limit: the sum of two is, and the end that a statistic makes is."""
    two = {"x": [1.0, 2, 1, 2], "k": ["u", "u", "v", "v"], "y": [6.0, 6, 7, 3]}
    assert "(0 to 10) cut what lies at 13: the area would not be whole" in refusal(make(two, {**X_Y, "fill": "k"}, layer("geom_area"), y_to(10)))
    assert "1 of 1 error bar (" in refusal(make({"g": ["a"] * 3, "v": [1.0, 5, 9]}, G_V, layer("stat_summary", fun_data="mean_sdl", geom="errorbar"), y_to(9.5)))


def test_the_band_of_a_smooth_line_is_an_area_and_its_line_is_a_line():
    table, line = {"x": [1.0, 2, 3, 4, 5], "y": [1.0, 4, 2, 6, 5]}, dict(method="lm")
    assert "the band of the smooth line would not be whole" in refusal(make(table, X_Y, layer("geom_smooth", **line), y_to(None)))
    draw(make(table, X_Y, layer("geom_smooth", se=False, **line), y_to(None)))


@pytest.mark.parametrize("mapping, layers", [
    (X_Y, [layer("geom_area"), y_to(12)]),
    (X_Y, [layer("geom_tile"), y_to(13.5)]),
    (ENDS, [layer("geom_errorbar"), y_to(None)]),
    (ENDS, [layer("geom_errorbar"), layer("coord_cartesian", ylim=[0, 5])]),                                          # a zoom
    (X_Y, [layer("geom_point"), layer("geom_line"), y_to(10)]),                                                       # points and lines are counted (D-1510)
    (X_Y, [layer("geom_point"), layer("annotate", geom="rect", xmin=1, xmax=2, ymin=-INF, ymax=INF), y_to(20)]),      # to the edge of the picture
])
def test_a_shape_that_is_whole_is_drawn(mapping, layers):
    draw(make(THREE, mapping, *layers))


def test_an_empty_cell_of_a_shape_is_not_cut_by_the_limits():
    draw(make({**THREE, "hi": [3.0, None, NAN]}, ENDS, layer("geom_errorbar"), y_to(12)))


# --- 485: a stack on an axis that does not keep lengths ---------------------------------------------------------------------------
PIECES, IN_COLOUR = {"g": ["a", "a", "b"], "k": ["u", "v", "u"], "y": [10.0, 100, 110]}, {"x": "g", "y": "y", "fill": "k"}


def test_the_same_value_has_another_length_in_a_stack_on_a_log_axis():
    """Why it is refused: 10 on top of 100 is 0.04 of a step of the axis, and 10 on top of 1 is 1.04. The total is right on every axis."""
    def length(below, scale):
        plot = make({"g": ["a", "a"], "k": ["u", "v"], "y": [10.0, below]}, IN_COLOUR, BARS, scale)
        plot.refuse_false = False
        plot._build()
        data = plot.layers[0].data
        assert scale["name"].endswith("continuous") or data["ymax"].max() == pytest.approx(plot.scales.get_scales("y")._trans.transform(10 + below))
        return round(float(data["ymax"].max() - data["ymin"].max()), 2)
    assert (length(100, LOG_Y), length(1, LOG_Y)) == (0.04, 1.04)
    assert (length(100, layer("scale_y_sqrt")), length(1, layer("scale_y_sqrt"))) == (0.49, 2.32)
    assert length(100, layer("scale_y_continuous")) == length(1, layer("scale_y_continuous")) == 10


@pytest.mark.parametrize("scale, axis", [(LOG_Y, "log10"), (layer("scale_y_continuous", trans="log2"), "log2"), (layer("scale_y_sqrt"), "sqrt"),
                                         (layer("scale_y_continuous", trans="pseudo_log"), "pseudo_log"), (layer("coord_trans", y="sqrt"), "sqrt")])
@pytest.mark.parametrize("position", ["stack", "fill"])
def test_a_stack_on_an_axis_that_does_not_keep_lengths_is_refused(scale, axis, position):
    text = refusal(make(PIECES, IN_COLOUR, layer("geom_col", position=position), scale))
    assert f"layer 1 (plotnine_geom_col): this layer stacks its pieces, and a stack adds up lengths, which the {axis} axis of y does not keep" in text
    assert "side by side (`position: dodge` in the layer), draw points, or use a plain axis" in text


def test_a_histogram_of_two_groups_and_a_stacked_area_are_stacks_too():
    counts = {"v": [1.0, 1, 2, 2, 3] * 2, "k": ["u"] * 5 + ["v"] * 5}
    assert "stacks its pieces" in refusal(make({"g": ["a", "a"], "k": [1.0, 2], "y": [10.0, 100]}, IN_COLOUR, BARS, LOG_Y)), "a colour from numbers makes no groups"
    assert "stacks its pieces" in refusal(make(counts, {"x": "v", "fill": "k"}, layer("geom_histogram", bins=3), LOG_Y))
    assert "stacks its pieces" in refusal(make({"x": [1.0, 2, 1, 2], "k": ["u", "u", "v", "v"], "y": [10.0, 10, 100, 100]}, {**X_Y, "fill": "k"}, layer("geom_area"), LOG_Y))


@pytest.mark.parametrize("table, layers", [
    (PIECES, [layer("geom_col", position="dodge"), LOG_Y]),                      # side by side: an advice in BLUEPRINT
    (PIECES, [BARS, layer("scale_y_continuous")]),
    (PIECES, [BARS, layer("scale_y_reverse")]),
    ({"g": ["a", "b"], "k": ["u", "v"], "y": [10.0, 100]}, [BARS, LOG_Y]),       # one piece in each place: no stack
    ({"g": ["a", "a"], "k": ["u", "v"], "y": [10.0, -100]}, [BARS, layer("scale_y_continuous", trans="pseudo_log")]),   # one up and one down: both start at 0
    ({"g": ["a", "a"], "k": ["u", "v"], "y": [10.0, 0]}, [BARS, layer("scale_y_sqrt")]),                                # a piece of 0 has no length
    ({"g": ["a", "a"], "k": ["u", "v"], "y": [10.0, None]}, [BARS, LOG_Y]),
    (PIECES, [layer("geom_point", position="stack"), LOG_Y]),                    # a point has no length
    ({"g": ["a", "a"], "k": ["u", "u"], "y": [10.0, 100]}, [BARS, LOG_Y]),       # two rows of one colour: one bar up to 110
])
def test_what_is_no_stack_of_lengths_is_drawn(table, layers):
    draw(make(table, IN_COLOUR, *layers))


# --- the refusal reaches every place that draws ---------------------------------------------------------------------------------
def test_a_file_is_refused_and_a_screen_shows_the_line_in_the_place_of_the_plot(tmp_path):
    with pytest.raises(VisualizationError, match="has no place for"):
        make(values(0, 1), XY, POINTS, LOG_Y).save(tmp_path / "p.png", verbose=False)
    assert list(tmp_path.iterdir()) == []
    told = []
    plt.close(show_draw_errors(make(values(0, 1), XY, POINTS, LOG_Y), told.append).draw())
    assert len(told) == 1 and "has no place for" in str(told[0]) and told[0].pipeline_error.who == "data_analysis_recipe_author"


def test_another_fault_of_the_plot_is_not_told_as_a_lost_bar():
    """The first layers alone lose a bar, and the whole plot fails before that is known: its own fault is told, at its own layer."""
    text = refusal(make(SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_y_continuous", limits=[0, 2]), layer("geom_density", kernel="nonsense")))
    assert "layer 3 (plotnine_geom_density)" in text and "leave out" not in text


def test_the_rows_of_a_refused_plot_can_be_asked_for():
    """HOME's "Show these rows" needs them: the count is not refused with the plot."""
    count = rows_not_drawn(make(values(0, 1, 10, 0), XY, POINTS, LOG_Y))
    assert count.known and [loss.rows for loss in count.layers[0].at_edge] == [(0, 3)]


@pytest.mark.parametrize("rows", [0, 1])
def test_an_empty_table_and_a_single_row_say_nothing_about_lost_bars(rows):
    table = pl.DataFrame(values(5)).head(rows).to_dict(as_series=False) if rows else {"g": pl.Series([], dtype=pl.String), "conc": pl.Series([], dtype=pl.Float64)}
    try:
        draw(make(table, BY_G, BARS, Y_TO_10, layer("scale_x_discrete")))
    except VisualizationError as error:
        assert "leave out" not in str(error) and "no place for" not in str(error)


# Every transformation that plotnine takes as the name of an axis: only the plain and the reversed one keep the length of a piece (item 563).
@pytest.mark.parametrize("how", ["scale", "coordinate"])
@pytest.mark.parametrize("trans", ["asn", "atanh", "exp", "log", "log10", "log1p", "log2", "logit", "probit", "pseudo_log", "reciprocal", "sqrt", "symlog", "identity", "reverse"])
def test_a_stack_on_every_transformation_of_the_axis(trans, how):
    shares = {"g": ["a", "a", "b", "b"], "k": list("uvuv"), "y": [0.2, 0.3, 0.4, 0.5]}
    plot = make(shares, {"x": "g", "y": "y", "fill": "k"}, BARS, layer("scale_y_continuous", trans=trans) if how == "scale" else layer("coord_trans", y=trans))
    if trans in ("identity", "reverse"):
        draw(plot)
    else:
        assert "this layer stacks its pieces" in refusal(plot)


@pytest.mark.parametrize("geom, mapping, axis, kept, missing", [
    ("geom_col", {"x": "g", "y": "y"}, "x", ["a"], "('b')"), ("geom_boxplot", {"x": "g", "y": "y"}, "x", ["a"], "'b'"), ("geom_tile", {"x": "g", "y": "k"}, "y", ["u"], "'v'")])
def test_a_category_left_out_by_the_limits_is_named(geom, mapping, axis, kept, missing):
    table = {"g": ["a", "a", "b", "b"], "k": list("uvuv"), "y": [0.2, 0.3, 0.4, 0.5]}
    text = refusal(make(table, mapping, layer(geom), layer(f"scale_{axis}_discrete", limits=kept)))
    assert f"the limits written for {axis}" in text and missing in text

