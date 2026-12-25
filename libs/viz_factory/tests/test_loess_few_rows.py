"""A loess trend line with too few rows is refused before skmisc is asked: it would run without end, or end the program.

Every draw that can do so runs in a child process with a time limit, so that a broken check fails these tests and never stops the suite.
"""
import json
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
from viz_factory.viz_factory import VizFactory, show_draw_errors

# 6 rows: with these x the band of skmisc 0.5.3 never ends (RAN 2026-12-25)
HANG_X = [8.564916714362436, 9.412864224039918, 23.68105065960997, 43.31269402364738, 58.21620360643678, 80.1274465206397]
HANG_Y = [-23.269889154220145, 14.187080895196047, 30.057839793721104, 153.08537838019242, 120.948139477432, 153.20227715444747]

LIMIT_SECONDS = 90

CHILD = """
import json, sys
from test_loess_few_rows import figure_of
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
asked = json.loads(sys.argv[1])
try:
    draw_checked(figure_of(**asked))
    print("DRAWN")
except VisualizationError as error:
    print("REFUSED " + str(error).replace(chr(10), " "))
"""


def figure_of(x, y, params=None, group=None, mapping=None):
    table = {"x": x, "y": y, **({"g": group} if group else {})}
    entry = {"mapping": mapping or {"x": "x", "y": "y", **({"color": "g"} if group else {})},
             "layers": [{"name": "plotnine_geom_smooth", "params": params or {}}]}
    return VizFactory().render(pl.DataFrame(table, strict=False), {"plots": {"p": entry}}, "p")


def in_a_child(**asked) -> str:
    try:
        run = subprocess.run([sys.executable, "-c", CHILD, json.dumps(asked)], capture_output=True, text=True, timeout=LIMIT_SECONDS,
                             cwd=Path(__file__).parent)
    except subprocess.TimeoutExpired:
        pytest.fail(f"the draw did not end within {LIMIT_SECONDS} s")
    assert run.returncode == 0, f"the program ended with {run.returncode}: {run.stderr[-500:]}"
    return run.stdout.strip().splitlines()[-1]


@pytest.mark.parametrize("params", [{}, {"method": "loess"}], ids=["auto", "loess"])
def test_a_band_that_would_never_end_is_refused(params):
    said = in_a_child(x=HANG_X, y=HANG_Y, params=params)
    assert said.startswith("REFUSED")
    assert "1 of the 1 groups of the trend line have fewer than 8 rows (the smallest has 6)" in said and "plotnine_geom_smooth" in said
    assert "se: false" in said and "method: lm" in said and ("method auto" in said) == (not params)


@pytest.mark.parametrize("params", [{"se": False}, {"method": "lm"}], ids=["no_band", "straight_line"])
def test_the_ways_out_draw_the_same_rows(params):
    assert in_a_child(x=HANG_X, y=HANG_Y, params=params) == "DRAWN"


def test_a_neighbourhood_with_no_row_is_refused_and_does_not_end_the_program():
    """span 0.3 of 3 rows is less than one row: skmisc ends the process (segmentation fault), with or without a band."""
    for se in (True, False):
        said = in_a_child(x=[1.0, 2.0, 3.0], y=[2.0, 1.0, 4.0], params={"span": 0.3, "se": se})
        assert said.startswith("REFUSED") and "the smallest has 3" in said, said


def test_a_small_group_beside_large_ones_is_counted():
    x = [float(v) for v in range(12)] + HANG_X
    y = [float(v % 5) for v in range(12)] + HANG_Y
    said = in_a_child(x=x, y=y, group=["a"] * 12 + ["b"] * 6)
    assert "1 of the 2 groups" in said and "take the colour, facet or group that splits them out" in said


def test_rows_without_x_or_y_are_not_counted():
    said = in_a_child(x=[*HANG_X, 90.0, None], y=[*HANG_Y, None, 3.0], params={})
    assert "the smallest has 6" in said, said


@pytest.mark.parametrize("params, needed", [({}, 8), ({"span": 0.5}, 12), ({"span": 0.3}, 20), ({"method_args": {"span": 0.5}}, 12),
                                            ({"method_args": {"degree": 1}}, 7), ({"se": False}, 6), ({"se": False, "span": 0.5}, 8)],
                         ids=["default", "span_0_5", "span_0_3", "span_in_method_args", "degree_1", "no_band", "no_band_span_0_5"])
def test_the_number_of_rows_that_is_needed(params, needed):
    x = [float(v * v % 101 + v / 7) for v in range(1, needed + 1)]
    y = [float((v * 7) % 11) for v in range(1, needed + 1)]
    said = in_a_child(x=x[:-1], y=y[:-1], params=params)
    assert f"fewer than {needed} rows (the smallest has {needed - 1})" in said, said
    assert ("se: false" in said) == (params.get("se", True) and needed - 1 >= 4)
    assert in_a_child(x=x, y=y, params=params) == "DRAWN"


def test_se_false_is_not_offered_when_it_would_fail_too():
    """6 rows in even steps (six years) with the default span: skmisc fits them neither with a band nor without."""
    x = [float(v) for v in range(2019, 2025)]
    said = in_a_child(x=x, y=[2.0, 5.0, 1.0, 7.0, 3.0, 8.0])
    assert said.startswith("REFUSED") and "se: false" not in said and "method: lm" in said, said
    assert in_a_child(x=x, y=[2.0, 5.0, 1.0, 7.0, 3.0, 8.0], params={"method": "lm"}) == "DRAWN"


def test_a_group_of_one_row_gets_no_line_and_refuses_nothing():
    x = [float(v) for v in range(12)] + [3.0]
    draw_checked(figure_of(x, [float(v % 5) for v in range(13)], group=["a"] * 12 + ["b"]))


def test_from_1000_rows_in_a_group_auto_is_no_loess_and_a_small_group_is_not_refused():
    x = [float(v % 97) for v in range(1000)] + [1.0, 2.0, 3.0, 5.0, 8.0, 13.0]
    y = [float(v % 13) for v in range(1006)]
    draw_checked(figure_of(x, y, group=["a"] * 1000 + ["b"] * 6))


def test_a_table_that_a_filter_made_small_is_a_message_at_the_plot_and_the_app_goes_on():
    """What HOME does: the filtered table is rendered, and the refusal is drawn in the place of the plot (`show_draw_errors`)."""
    table = pl.DataFrame({"x": [float(v) for v in range(20)], "y": [float(v % 7) for v in range(20)]})

    def shown(rows):
        errors = []
        figure = VizFactory().render(table.head(rows), {"plots": {"p": {"mapping": {"x": "x", "y": "y"},
                                                                       "layers": [{"name": "plotnine_geom_smooth", "params": {}}]}}}, "p")
        show_draw_errors(figure, on_error=errors.append, on_warning=lambda warning: None).draw()
        return errors

    [error] = shown(6)
    assert isinstance(error, VisualizationError) and "fewer than 8 rows" in str(error)
    assert shown(20) == []
