"""Bins and breaks that would fill the memory, or draw for hours, are refused and named before they are made.

# @deps
# consumes: libs/viz_factory/src/viz_factory/plot_size.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/viz_factory.py
# doc: .claude/design/current_limits.md
# @end_deps

The real sizes run in one process of their own whose memory is limited, so that a missing guard fails a test and never stops the machine.
The rules are tested with small limits, on plots that are harmless without the guard. The raster has its own file (`test_raster_grid_too_big.py`).
"""
import dataclasses
import datetime
import json
import math
import subprocess
import sys
import textwrap
import warnings
from zoneinfo import ZoneInfo

import numpy as np
import polars as pl
import pytest
from matplotlib import pyplot as plt
from mizani.breaks import breaks_date_width
from utils.errors import VisualizationError
from viz_factory import plot_size
from viz_factory.viz_factory import VizFactory, draw_checked


def layer(name, **params):
    return {"name": name if name.startswith("modif_") else f"plotnine_{name}", "params": params}


def make(table, mapping, *layers):
    return VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")


def refusal(plot) -> str:
    with pytest.raises(VisualizationError) as caught:
        draw_checked(plot)
    assert plt.get_fignums() == [], "nothing was drawn"
    return str(caught.value)


def draw(plot):
    plt.close(draw_checked(plot))


@pytest.fixture
def at_most(monkeypatch):
    def limit(kind, most):
        monkeypatch.setitem(plot_size.KINDS, kind, dataclasses.replace(plot_size.KINDS[kind], most=most))
    return limit


@pytest.fixture
def counted(monkeypatch):
    """Every need that is counted, as (kind, count)."""
    seen, judge = [], plot_size.refuse_too_big
    monkeypatch.setattr(plot_size, "refuse_too_big", lambda needs, *more, **named: (seen.extend((need.kind, need.count) for _, need in needs), judge(needs, *more, **named)))
    return seen


ONE_TO_TEN = pl.DataFrame({"v": [float(number) for number in range(11)], "w": [float(number) for number in range(11)], "two": ["a", "b"] * 5 + ["a"]})


# --- the real sizes, under a memory limit ------------------------------------------------------------------------------
HUGE = 10 ** 9
REAL = {   # case: (mapping, layers, the start of the line, words in it)
    "histogram, tiny width": ({"x": "x"}, [layer("geom_histogram", binwidth=1e-7)], "layer 1 (plotnine_geom_histogram): it needs 9", "each bin is 1e-07 wide"),
    "histogram, no width and one far value": ({"x": "far"}, [layer("geom_histogram")], "layer 1 (plotnine_geom_histogram): it needs ", "One value that lies far from the others, or a limit written in the recipe"),
    "frequency line": ({"x": "x"}, [layer("geom_freqpoly", bins=HUGE)], "layer 1 (plotnine_geom_freqpoly): it needs 1,000,000,002 bins", "asks for 1,000,000,000 bins"),
    "area of bins": ({"x": "x"}, [layer("geom_area", stat="stat_bin", binwidth=1e-7)], "layer 1 (plotnine_geom_area): it needs 9", "each bin is 1e-07 wide"),
    "dotplot, histodot": ({"x": "x"}, [layer("geom_dotplot", method="histodot", binwidth=1e-7)], "layer 1 (plotnine_geom_dotplot): it needs 9", "bins"),
    "sina": ({"x": "g", "y": "y"}, [layer("geom_sina", method="counts", bins=HUGE, random_state=1)], "layer 1 (plotnine_geom_sina): it needs 1,000,000,002 bins", "along y ('y')"),
    "summary of bins": ({"x": "x", "y": "y"}, [layer("stat_summary_bin", bins=HUGE, fun_data="mean_se")], "layer 1 (plotnine_stat_summary_bin): it needs 1,000,000,002", "bins"),
    "bins in two directions": ({"x": "x", "y": "y"}, [layer("geom_bin_2d", binwidth=0.001)], "layer 1 (plotnine_geom_bin_2d): it needs ", "along x ('x') and "),
    "date breaks": ({"x": "d", "y": "y"}, [layer("geom_point"), layer("scale_x_date", date_breaks="1 second")], "layer 2 (plotnine_scale_x_date): the scale of x needs 3", "one break every 1 second"),
    "minor date breaks": ({"x": "d", "y": "y"}, [layer("geom_point"), layer("scale_x_date", date_minor_breaks="1 second")], "layer 2 (plotnine_scale_x_date): the scale of x needs 3", "date_minor_breaks"),
    "dates of a colour": ({"x": "x", "y": "y", "color": "d"}, [layer("geom_point"), layer("scale_color_datetime", date_breaks="1 second")],
                          "layer 2 (plotnine_scale_color_datetime): the scale of color needs 3", "one break every 1 second"),
}
CHILD = """
    import datetime, json, resource, signal, sys
    import numpy as np, polars as pl
    from matplotlib import pyplot as plt
    from viz_factory.viz_factory import VizFactory, draw_checked
    rng = np.random.default_rng(3)
    x, y = rng.uniform(0, 100, (2, 150))
    table = pl.DataFrame({"x": x, "y": y, "g": ["a", "b"] * 75, "far": [*(x[:-1] / 100), 1e8],
                          "d": [datetime.date(2015, 1, 1) + datetime.timedelta(days=int(value * 36)) for value in x]})
    plots = {name: VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": layers}}}, "p")
             for name, (mapping, layers) in json.loads(sys.stdin.read()).items()}   # before the limit: Polars starts its threads here
    now = int(open("/proc/self/statm").read().split()[0]) * resource.getpagesize()
    resource.setrlimit(resource.RLIMIT_AS, (now + 1024 ** 3, now + 1024 ** 3))   # one gigabyte more than it holds now
    def too_long(*_):
        raise TimeoutError("more than 20 seconds")
    signal.signal(signal.SIGALRM, too_long)
    for name, plot in plots.items():
        signal.alarm(20)
        try:
            draw_checked(plot)
            said = "drawn"
        except BaseException as refused:
            said = str(refused) or type(refused).__name__
        signal.alarm(0)
        plt.close("all")
        print("RESULT " + json.dumps([name, said]), flush=True)
"""


@pytest.fixture(scope="module")
def said_under_a_memory_limit():
    asked = json.dumps({name: case[:2] for name, case in REAL.items()})
    try:
        done = subprocess.run([sys.executable, "-c", textwrap.dedent(CHILD)], input=asked, capture_output=True, text=True, timeout=300)
        out, error = done.stdout, done.stderr
    except subprocess.TimeoutExpired as stopped:
        out, error = (stopped.stdout or b"").decode(), "stopped after 300 seconds"
    return dict(json.loads(line.removeprefix("RESULT ")) for line in out.splitlines() if line.startswith("RESULT")), error


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the memory limit of a process is set the Linux way; without it the test must not run")
@pytest.mark.parametrize("case", REAL)
def test_the_real_size_is_refused_by_name(case, said_under_a_memory_limit):
    lines, error = said_under_a_memory_limit
    assert case in lines, f"the process ended before this case: {error[-600:]}"
    _, _, start, words = REAL[case]
    assert lines[case].startswith("Plot 'p', " + start), lines[case]
    assert words in lines[case] and "and the app draws at most " in lines[case] and "Fix: " in lines[case], lines[case]


# --- the count: never less than plotnine makes ----------------------------------------------------------------------------
LOGS = pl.DataFrame({"v": [1.0, 10, 100, 1e6]})


@pytest.mark.parametrize("params", [{"binwidth": 0.7}, {"binwidth": 0.7, "center": 0.1}, {"binwidth": 0.7, "boundary": 0.3}, {"binwidth": 5}, {"binwidth": 100},
                                    {"bins": 1}, {"bins": 7}, {"bins": 40}, {"binwidth": 1, "pad": True}, {}])
@pytest.mark.parametrize("table, scales", [(ONE_TO_TEN, []), (LOGS, [layer("scale_x_log10")]), (ONE_TO_TEN, [layer("scale_x_continuous", limits=[-20, 50])])])
def test_the_bins_that_are_counted_are_no_fewer_than_the_bins_that_are_made(params, table, scales, counted):
    built = make(table, {"x": "v"}, layer("geom_histogram", **params), *scales)
    built.refuse_false = False   # one of the cases loses a wide bar to the limits: here only the bins are counted
    built._build()
    count, made = dict(counted)["bins"], len(built.layers[0].data)
    assert made - 2 * bool(params.get("pad")) <= count <= made + 4, "plotnine's own `pad` adds two empty bins"


def test_the_width_is_measured_on_the_axis_after_its_transformation(at_most):
    at_most("bins", 50)
    table, wide = pl.DataFrame({"v": [1.0, 10, 100]}), layer("geom_histogram", binwidth=0.1)
    draw(make(table, {"x": "v"}, wide, layer("scale_x_log10")))   # 2 powers of ten: 20 bins
    said = refusal(make(table, {"x": "v"}, wide))
    assert "it needs 993 bins" in said and "the axis is 99 long" in said and "go from 1 to 100" in said


@pytest.mark.parametrize("params", [{"bins": 5}, {"binwidth": 3}, {"bins": [4, 6]}, {"binwidth": [1, 4]}, {"breaks": [[0, 3, 10], [0, 5, 10]]}])
def test_the_cells_that_are_counted_are_no_fewer_than_the_cells_that_are_made(params, counted):
    built = make(ONE_TO_TEN, {"x": "v", "y": "w"}, layer("geom_bin_2d", drop=False, **params))
    built._build()
    assert len(built.layers[0].data) <= dict(counted)["grid cells"]


# --- what is added up, and who is named --------------------------------------------------------------------------------------
def test_the_limit_itself_is_drawn_and_one_bin_more_is_refused(at_most):
    at_most("bins", 32)
    draw(make(ONE_TO_TEN, {"x": "v"}, layer("geom_histogram", bins=30)))
    assert "it needs 33 bins, and the app draws at most 32: the recipe asks for 31 bins along x ('v')" in refusal(make(ONE_TO_TEN, {"x": "v"}, layer("geom_histogram", bins=31)))


def test_groups_panels_and_layers_are_added_up(at_most):
    at_most("bins in all", 40)
    ten = layer("geom_histogram", bins=10)
    draw(make(ONE_TO_TEN, {"x": "v"}, ten))
    draw(make(ONE_TO_TEN, {"x": "v"}, ten, ten, ten))
    assert "12 bins in the largest of 4 panels and layers, 48 in all" in refusal(make(ONE_TO_TEN, {"x": "v"}, ten, ten, ten, ten))
    facet = layer("facet_wrap", facets="two")
    draw(make(ONE_TO_TEN, {"x": "v"}, ten, facet))
    assert "12 bins in the largest of 4 panels and layers, 48 in all" in refusal(make(ONE_TO_TEN, {"x": "v"}, ten, ten, facet))
    said = refusal(make(ONE_TO_TEN, {"x": "v", "fill": "two"}, layer("geom_histogram", bins=20)))
    assert "it needs 44 bins, and the app draws at most 40: 22 for each group, 2 groups here" in said and "map fewer groups" in said


def test_each_panel_is_measured_on_its_own_axis(at_most):
    at_most("bins", 20)
    at_most("bins in all", 20)
    table = pl.DataFrame({"v": [0.0, 1, 2, 0, 5, 10], "place": ["a"] * 3 + ["b"] * 3})
    histogram = layer("geom_histogram", binwidth=1)
    draw(make(table, {"x": "v"}, histogram, layer("facet_wrap", facets="place", scales="free_x")))   # 2 + 3 and 10 + 3
    assert "the axis is 10 long" in refusal(make(table, {"x": "v"}, layer("geom_histogram", binwidth=0.5), layer("facet_wrap", facets="place", scales="free_x")))
    assert "26 in all" in refusal(make(table, {"x": "v"}, histogram, layer("facet_wrap", facets="place")))


def test_the_layer_that_asks_for_the_most_is_named(at_most):
    at_most("bins in all", 100)
    said = refusal(make(ONE_TO_TEN, {"x": "v"}, layer("geom_histogram", bins=60), layer("labs", title="t"), layer("geom_freqpoly", bins=90), layer("geom_rug")))
    assert said.startswith("Plot 'p', layer 3 (plotnine_geom_freqpoly): it needs 92 bins")


def test_the_scale_that_is_in_force_is_named(at_most):
    at_most("axis breaks", 20)
    days = pl.DataFrame({"d": [datetime.date(2020, 1, 1), datetime.date(2020, 3, 1)], "v": [1.0, 2]})
    said = refusal(make(days, {"x": "d", "y": "v"}, layer("scale_x_date", date_breaks="1 month"), layer("geom_point"), layer("scale_x_date", date_breaks="1 day")))
    assert said.startswith("Plot 'p', layer 3 (plotnine_scale_x_date): the scale of x needs ")


def test_a_second_draw_of_the_same_plot_says_the_same(at_most):
    at_most("axis breaks", 20)
    days = pl.DataFrame({"d": [datetime.date(2020, 1, 1), datetime.date(2020, 3, 1)], "v": [1.0, 2]})
    plot = make(days, {"x": "d", "y": "v"}, layer("geom_point"), layer("scale_x_date", date_breaks="1 day"))
    first = refusal(plot)
    assert "one break every 1 day from 2019-12-2" in first and refusal(plot) == first
    at_most("axis breaks", 100)
    draw(plot)


# --- one far value and no width: a wrong value in the data, and no strange number in the recipe -------------------------------
FAR = pl.DataFrame({"age": [1.0, 2, 3, 4, 5, 6, 7, 9999]})


def test_the_line_for_one_far_value_names_the_column_its_ends_and_what_to_do(at_most):
    at_most("bins", 100)
    said = refusal(make(FAR, {"x": "age"}, layer("geom_histogram")))
    assert "the values of x ('age') go from 1 to 9,999" in said and "no width is written" in said
    assert "is enough to cause this. Fix: look at the smallest and the largest value and at any limit in the recipe" in said and "write `bins` (for example 30)" in said


def test_no_value_is_dropped_and_no_width_is_chosen(at_most):
    """The plot with `bins` written, and the plot of the table without the value, draw as plotnine draws them: the guard changes neither."""
    at_most("bins", 100)
    built = make(FAR, {"x": "age"}, layer("geom_histogram", bins=30))
    built._build()
    assert built.layers[0].data["count"].sum() == 8 and built.layers[0].data["xmax"].max() >= 9999
    draw(make(FAR.head(7), {"x": "age"}, layer("geom_histogram")))


def test_the_ends_are_told_as_the_table_holds_them(at_most):
    """On an axis of powers of ten, and for dates: the value to look for, not its place on the axis."""
    at_most("bins", 5)
    said = refusal(make(pl.DataFrame({"v": [1.0, 10, 100]}), {"x": "v"}, layer("geom_histogram", binwidth=0.1), layer("scale_x_log10")))
    assert "go from 1 to 100, the axis is 2 long" in said
    days = pl.DataFrame({"d": [datetime.date(2020, 1, 1), datetime.date(2020, 3, 1)]})
    said = refusal(make(days, {"x": "d"}, layer("geom_histogram", binwidth=1)))
    assert "go from 2020-01-01" in said and "to 2020-03-01" in said


def test_a_width_in_two_directions_tells_the_ends_of_both_columns(at_most):
    at_most("grid cells", 100)
    said = refusal(make(ONE_TO_TEN.with_columns(pl.col("w") * 3), {"x": "v", "y": "w"}, layer("geom_bin_2d", binwidth=0.5)))
    assert "23 along x ('v') and 63 along y ('w'); the values of x ('v') go from 0 to 10; the values of y ('w') go from 0 to 30. One value" in said


# --- what is not refused ----------------------------------------------------------------------------------------------------
def test_a_large_but_fine_histogram_is_drawn():
    """200,000 rows and 1,000 bins in one layer: many more rows and bins than any recipe of the app has today."""
    values = pl.DataFrame({"v": np.random.default_rng(1).normal(size=200_000)})
    figure = draw_checked(make(values, {"x": "v"}, layer("geom_histogram", bins=1000)))
    bars = sum(len(one.get_paths()) for one in figure.axes[0].collections)
    plt.close(figure)
    assert bars >= 1000


@pytest.mark.parametrize("wrong, own_words", [({"binwidth": 0}, "bin"), ({"bins": 0}, "bin")])
def test_what_plotnine_refuses_itself_is_left_to_plotnine(wrong, own_words):
    said = refusal(make(ONE_TO_TEN, {"x": "v"}, layer("geom_histogram", **wrong)))
    assert "layer 1 (plotnine_geom_histogram)" in said and "the app draws at most" not in said and own_words in said


@pytest.mark.parametrize("name, params", [("stat_summary_bin", {}), ("geom_bin_2d", {})])
def test_a_layer_without_its_column_is_not_counted_and_keeps_its_own_line(name, params):
    said = refusal(make(ONE_TO_TEN, {"x": "v"}, layer(name, **params)))
    assert f"layer 1 (plotnine_{name})" in said and "needs the aesthetic 'y'" in said


@pytest.mark.parametrize("width", ["1 week", "2 months", "3 days", "12 hours"])
def test_the_dates_of_the_breaks_are_plotnines_own(width):
    limits = (datetime.datetime(2020, 1, 5), datetime.datetime(2020, 9, 7))
    counted_dates = plot_size._CountedDates(width)
    counted_dates.aesthetic, counted_dates.key = "x", "date_breaks"
    assert list(counted_dates(limits)) == list(breaks_date_width(width)(limits))


@pytest.mark.parametrize("limits", [(datetime.datetime(2020, 1, 5), datetime.datetime(2020, 9, 7)), (datetime.date(2020, 1, 5), datetime.date(2021, 9, 7)),
                                    (np.datetime64("2020-01-05"), np.datetime64("2020-09-07"))])
def test_the_dates_that_are_counted_are_no_fewer_than_the_dates_that_are_made(limits, counted):
    dates = plot_size._CountedDates("3 days")
    dates.aesthetic, dates.key = "x", "date_breaks"
    made = len(dates(limits))
    assert made - 1 <= counted[0][1] <= made + 3


@pytest.mark.parametrize("rows", [0, 1])
def test_an_empty_table_and_a_single_row_are_not_counted_wrong(rows):
    plot = make(ONE_TO_TEN.head(rows), {"x": "v"}, layer("geom_histogram", binwidth=1))
    try:
        draw(plot)
    except VisualizationError as error:
        assert "the app draws at most" not in str(error)


# --- the breaks of dates give no warning of their own --------------------------------------------------------------------
@pytest.mark.parametrize("days", [
    [datetime.date(2020, 1, 1), datetime.date(2020, 3, 1)],
    [datetime.datetime(2020, 1, 1), datetime.datetime(2020, 3, 1)],
    [datetime.datetime(2020, 1, 1, tzinfo=ZoneInfo("Europe/Oslo")), datetime.datetime(2020, 3, 1, tzinfo=ZoneInfo("Europe/Oslo"))],
], ids=["date", "datetime", "datetime with a zone"])
def test_written_date_breaks_are_drawn_without_a_warning(days):
    scale = "scale_x_date" if type(days[0]) is datetime.date else "scale_x_datetime"
    plot = make(pl.DataFrame({"d": days, "v": [1.0, 2]}), {"x": "d", "y": "v"}, layer("geom_point"),
                layer(scale, date_breaks="1 month", date_minor_breaks="1 week"))
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        draw(plot)
    assert [str(warning.message) for warning in seen] == []


# --- the large number is a limit of the recipe, not a value of the data -------------------------------------------------
@pytest.mark.parametrize("cause", [layer("scale_x_continuous", limits=[0, 1e9]), layer("expand_limits", x=1e9)],
                         ids=["scale limit", "expand_limits"])
def test_the_line_is_true_when_a_limit_of_the_recipe_makes_the_axis_long(at_most, cause):
    at_most("bins", 100)
    said = refusal(make(ONE_TO_TEN, {"x": "v"}, layer("geom_histogram", binwidth=1), cause))
    assert "or a limit written in the recipe (`limits` of a scale, `expand_limits`)" in said
    assert "look at the smallest and the largest value and at any limit in the recipe" in said


# --- a curved trend line: rows of one group -----------------------------------------------------------------------------
TREND = pl.DataFrame({"x": [float(n) for n in range(30)] + [float(n) for n in range(20)], "y": [float(n % 7) for n in range(50)], "g": ["a"] * 30 + ["b"] * 20})


def trend(method, mapping=None):
    return make(TREND, mapping or {"x": "x", "y": "y"}, layer("geom_smooth", **({"method": method} if method else {})))


@pytest.mark.parametrize("method", ["loess", "lowess", "auto", None])
def test_a_curved_trend_line_is_drawn_at_the_limit_and_refused_one_row_above_it(at_most, method):
    """`auto` is loess for a table as small as this one."""
    at_most("trend rows", 50)
    draw(trend(method))
    at_most("trend rows", 49)
    said = refusal(trend(method))
    assert "the largest group has 50 rows for a curved trend line" in said and "at most 49" in said and "`method: lm`" in said, said


def test_a_curved_trend_line_counts_each_group_on_its_own(at_most):
    at_most("trend rows", 30)
    draw(trend("loess", {"x": "x", "y": "y", "color": "g"}))
    at_most("trend rows", 29)
    assert "the largest group ('a') has 30 rows" in refusal(trend("loess", {"x": "x", "y": "y", "color": "g"}))


def test_a_straight_trend_line_has_no_limit(at_most):
    at_most("trend rows", 2)
    draw(trend("lm"))


# --- every limit can be set by the deployment ---------------------------------------------------------------------------
ONE_OF_EACH_KIND = {   # kind: (table, mapping, layers) of a small plot that counts it
    "raster cells": (ONE_TO_TEN, {"x": "v", "y": "w", "fill": "v"}, [layer("geom_raster")]),
    "bins": (ONE_TO_TEN, {"x": "v"}, [layer("geom_histogram", bins=12)]),
    "bins in all": (ONE_TO_TEN, {"x": "v", "fill": "two"}, [layer("geom_histogram", bins=12)]),
    "sorting bins": (ONE_TO_TEN, {"x": "v", "y": "w"}, [layer("stat_summary_bin", bins=5, fun_data="mean_se")]),
    "grid cells": (ONE_TO_TEN, {"x": "v", "y": "w"}, [layer("geom_bin_2d", bins=5)]),
    "axis breaks": (pl.DataFrame({"d": [datetime.date(2020, 1, 1), datetime.date(2020, 2, 1)], "y": [1.0, 2.0]}), {"x": "d", "y": "y"},
                    [layer("geom_point"), layer("scale_x_date", date_breaks="1 week")]),
    "density rows": (ONE_TO_TEN, {"x": "v"}, [layer("geom_density")]),
    "trend rows": (ONE_TO_TEN, {"x": "v", "y": "w"}, [layer("geom_smooth", method="loess", span=1.0, se=False)]),
}


def test_every_kind_of_limit_has_a_key_of_its_own_and_a_plot_to_try_it():
    keys = [kind.setting for kind in plot_size.KINDS.values()]
    assert None not in keys and len(set(keys)) == len(keys)
    assert set(ONE_OF_EACH_KIND) == set(plot_size.KINDS)


@pytest.mark.parametrize("kind", ONE_OF_EACH_KIND)
def test_the_number_of_the_deployment_is_the_limit_and_the_line_names_its_key(kind, monkeypatch):
    table, mapping, layers = ONE_OF_EACH_KIND[kind]
    seen, judge = [], plot_size.refuse_too_big
    monkeypatch.setattr(plot_size, "refuse_too_big", lambda needs, *more, **named: (seen.append([need.count for _, need in needs if need.kind == kind]), judge(needs, *more, **named)))

    def with_limit(most):
        recipe = {"plots": {"p": {"mapping": mapping, "layers": layers}}}
        return VizFactory(plot_limits=None if most is None else {kind: most}).render(table.lazy(), recipe, "p")

    draw(with_limit(None))
    counts = [max(found) if not plot_size.KINDS[kind].added_up else sum(found) for found in seen if found]
    needed = math.ceil(max(counts))
    draw(with_limit(needed))
    said = refusal(with_limit(needed - 1))
    assert f"`plot_limits.{plot_size.KINDS[kind].setting}` in the deployment file" in said
