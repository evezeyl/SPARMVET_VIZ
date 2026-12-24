"""A plot that would show something the data does not say is refused and named (FOR_EVE items 445, 446 and 484); a plot that is only cut or has an empty cell is drawn.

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
    (values(2, 5, 12), BY_G, BARS, layer("scale_y_continuous", limits=[1, 20]), "leave out 3 of 3 bars (from 0 to 12)"),
    ({"g": ["a", "a", "b"], "k": ["u", "v", "u"], "y": [6, 7, 3]}, {"x": "g", "y": "y", "fill": "k"}, BARS, Y_TO_10, "leave out 1 of 3 bars"),
    (COUNTED, {"x": "g"}, layer("geom_bar"), Y_TO_10, "leave out 1 of 2 bars (from 0 to 12)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[1, 9]), "the limits written for x (1 to 9) leave out 2 of 5 bars (from 0.5 to 9.5)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_x_continuous", limits=[0, 5]), "the limits written for x (0 to 5) leave out 2 of 8 rows (from 8 to 9)"),
    (SPREAD, {"x": "v"}, layer("geom_histogram", binwidth=1), layer("scale_y_continuous", limits=[0, 2]), "leave out 1 of 5 bars (from 0 to 3)"),
    (values(2, 5, 12), BY_G, BARS, layer("scale_x_discrete", limits=["s0", "s1"]), "the limits written for x ('s0', 's1') leave out 1 of 3 rows ('s2')"),
    (values(20, 50, 120), BY_G, BARS, layer("scale_y_continuous", trans="log10", limits=[1, 100]), "the limits written for y (1 to 100) leave out 1 of 3 rows (at 120)"),
])
def test_a_bar_that_the_limits_leave_out_is_refused_and_the_scale_is_named(table, mapping, bars, limits, words):
    text = refusal(make(table, mapping, bars, limits))
    assert text.startswith(f"Plot 'p', layer 2 ({limits['name']}): ") and words in text
    assert "so that the axis follows the data" in text and "audit step" not in text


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
    assert "the limits written for x ('b') leave out 8 of 16 rows of 'g' ('a'), and the boxplot would be calculated without them. Fix: name every category" in text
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
