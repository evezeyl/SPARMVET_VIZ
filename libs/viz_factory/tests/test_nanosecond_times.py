"""TIME-NANOSECONDS-DRAW-1: a Time with digits below a microsecond is drawn (cut to microseconds, and said), and shown in full.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_nanosecond_times.py -q
"""
import polars as pl
import pytest

from utils.polars_types import exact_times_as_text, times_finer_than_microseconds
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.viz_factory import VizFactory

SPEC = {"plots": {"p": {"mapping": {"x": "n"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}}}


def table(time_text):
    return pl.DataFrame({"n": ["a", "b"], "t": pl.Series([time_text, "11:00:00"]).str.to_time("%H:%M:%S%.f")})


def test_a_table_with_nanoseconds_is_drawn_and_the_cut_is_said():
    plot = VizFactory().render(table("10:00:00.000000007"), SPEC, "p")
    draw_checked(plot)
    said = [w.problem for w in plot_warnings(plot)]
    assert any("'t'" in s and "cut to microseconds" in s for s in said)


def test_a_table_without_such_digits_says_nothing():
    plot = VizFactory().render(table("10:00:00.000007"), SPEC, "p")
    assert not [w for w in plot_warnings(plot) if "microsecond" in w.problem]


def test_a_table_on_the_screen_keeps_every_digit():
    shown = exact_times_as_text(table("10:00:00.000000007"))
    assert shown["t"].to_list()[0] == "10:00:00.000000007" and shown["t"].dtype == pl.String
    plain = table("10:00:00.5")
    assert times_finer_than_microseconds(plain) == () and exact_times_as_text(plain) is plain
