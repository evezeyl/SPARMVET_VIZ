"""DATETIME-AXIS-UNDER-A-SECOND: some date-time spans of about a second or less stop the library that places the marks (mizani). The figure says so in plain
words and names what to do; what it names works. The library is not patched.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_date_axis_under_a_second.py -q
"""
import datetime as dt

import matplotlib.pyplot as plt
import polars as pl
import pytest

from viz_factory.checked_plot import draw_checked
from viz_factory.errors import VisualizationError
from viz_factory.viz_factory import VizFactory

START = dt.datetime(2024, 1, 1, 12)
TIMES = [START + dt.timedelta(milliseconds=100 * i) for i in range(10)]


def _plot(mapping, extra=()):
    spec = {"plots": {"p": {"mapping": mapping, "layers": [{"name": "plotnine_geom_point", "params": {}}, *extra]}}}
    return VizFactory().render(pl.DataFrame({"t": TIMES, "n": list(range(10))}), spec, "p")


@pytest.mark.parametrize("mapping", [{"x": "t", "y": "n"}, {"x": "n", "y": "t"}, {"x": "n", "y": "n", "color": "t"}], ids=["x", "y", "legend"])
def test_the_figure_says_why_it_is_not_drawn(mapping):
    with pytest.raises(VisualizationError) as refused:
        draw_checked(_plot(mapping))
    said = str(refused.value)
    assert "date-time" in said and "about a second or less" in said and "`breaks`" in said, said
    assert "microsecond must be" not in said and "0..999999" not in said, said


def test_the_remedy_it_names_works():
    plt.close(draw_checked(_plot({"x": "t", "y": "n"}, [{"name": "plotnine_scale_x_datetime", "params": {"breaks": [TIMES[0], TIMES[-1]]}}])))


def test_another_fault_of_a_value_is_not_given_these_words():
    with pytest.raises(VisualizationError) as refused:
        draw_checked(_plot({"x": "t", "y": "n"}, [{"name": "plotnine_geom_text", "params": {"size": "big"}}]))
    assert "about a second or less" not in str(refused.value)
