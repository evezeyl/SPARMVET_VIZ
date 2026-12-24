"""A plot that would show something the data does not say is refused and named (FOR_EVE items 445 and 446); a plot that is only cut or has an empty cell is drawn.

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
    assert "`trans: symlog` or `trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0" in refusal(make(values(0, 1, 10), XY, POINTS, LOG_Y))
    draw(make(values(-5, 0, 1, 100), XY, POINTS, layer("scale_y_continuous", trans="symlog")))
    draw(make(values(-5, 0, 0.3, 0.6), XY, POINTS, layer("scale_y_continuous", trans="pseudo_log")))
    draw(make(values(0, 1, 10), XY, POINTS, layer("scale_y_continuous", trans="sqrt")))


@pytest.mark.parametrize("bad", [INF, -INF])
@pytest.mark.parametrize("mapping", [XY, YX, {"x": "n", "y": "n", "color": "conc"}])
def test_an_infinite_value_has_no_place_on_any_scale_and_another_scale_is_no_fix(bad, mapping):
    text = refusal(make(values(1, 2, bad), mapping, POINTS))
    assert "1 of 3 rows hold a value in 'conc'" in text and "(1 is infinite)" in text
    assert "a division by 0?" in text and "symlog" not in text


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
])
def test_what_is_not_false_is_drawn(table, mapping, layers):
    draw(make(table, mapping, *layers))


def test_a_value_written_in_a_layer_of_the_recipe_is_told_as_such():
    text = refusal(make(values(1, 2, 3), XY, POINTS, layer("geom_hline", yintercept=0), LOG_Y))
    assert "layer 2 (plotnine_geom_hline): the recipe writes a value for 'yintercept' that the log10 axis of y has no place for (1 is 0)" in text
    assert "write another value in this layer" in text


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
