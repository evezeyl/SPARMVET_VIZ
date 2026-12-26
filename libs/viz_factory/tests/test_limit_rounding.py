"""A value that passes a written limit by computer rounding only is on the limit and is drawn (item 568); the table keeps its value.

The size that counts as rounding: `axis_limits.ROUNDING_STEPS` x pieces added x machine epsilon x |limit|.
"""
import numpy as np
import pandas as pd
import pytest

from viz_factory.axis_limits import ROUNDING_STEPS
from viz_factory.viz_factory import VizFactory
from viz_factory.errors import Refused

EPS = np.finfo(float).eps


def built(table: dict, mapping: dict, *layers):
    """The plot as plotnine builds it, through the factory of the app; the frame that goes in is returned as well."""
    import polars as pl
    frame = pl.DataFrame(table)
    plot = VizFactory().render(frame.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")
    plot._build()
    return plot, frame


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


def test_percentages_that_add_up_to_a_hair_over_100_are_drawn_whole():
    table = {"g": ["a"] * 3, "k": list("uvw"), "y": [100 * n / 6 for n in (1, 4, 1)]}
    assert np.cumsum(table["y"])[-1] == 100.00000000000001
    plot, frame = built(table, {"x": "g", "y": "y", "fill": "k"}, layer("geom_col"), layer("scale_y_continuous", limits=[0, 100]))
    data = plot.layers[0].data
    assert len(data) == 3 and data["ymax"].max() == 100 and data["ymin"].notna().all() and data["ymax"].notna().all(), "all three pieces, the top one on the limit"
    assert frame["y"].to_list() == table["y"], "the table is as it was"


@pytest.mark.parametrize("scale", ["scale_y_continuous", "scale_y_reverse", "scale_y_log10", "scale_y_sqrt"])
def test_one_value_a_hair_past_a_limit_is_drawn_on_it(scale):
    plot, _ = built({"x": [1.0, 2], "y": [10.0, 100.00000000000001]}, {"x": "x", "y": "y"}, layer("geom_point"), layer(scale, limits=[1, 100]))
    assert plot.layers[0].data["y"].notna().all()


@pytest.mark.parametrize("limit", [100.0, -100.0, 0.07, 1e9])
@pytest.mark.parametrize("sign", [1, -1], ids=["upper", "lower"])
def test_both_sides_of_the_constant(limit, sign):
    """A single value (one piece): just inside `ROUNDING_STEPS` x eps x |limit| is drawn, well outside is refused."""
    other = limit - sign * abs(limit)
    limits = sorted([other, limit])
    inside, outside = limit + sign * (ROUNDING_STEPS - 1) * EPS * abs(limit), limit + sign * 4 * ROUNDING_STEPS * EPS * abs(limit)
    plot, _ = built({"x": [1.0], "y": [inside]}, {"x": "x", "y": "y"}, layer("geom_point"), layer("lims", y=limits))
    assert plot.layers[0].data["y"].iloc[0] == limit
    with pytest.raises(Refused):
        built({"x": [1.0, 2], "y": [outside, (other + limit) / 2]}, {"x": "x", "y": "y"}, layer("geom_boxplot"), layer("lims", y=limits))


@pytest.mark.parametrize("limits, value", [([0, 100], -3e-17), ([-100, 0], 3e-17), ([0, None], -3e-17)])
def test_a_limit_of_0_has_the_size_of_the_other_end(limits, value):
    plot, _ = built({"x": ["a", "b"], "y": [value, 50.0 if limits[1] != 0 else -50.0]}, {"x": "x", "y": "y"}, layer("geom_col"), layer("scale_y_continuous", limits=limits))
    assert plot.layers[0].data["ymax"].notna().all() and plot.layers[0].data["ymin"].notna().all()


@pytest.mark.parametrize("value", [100.1, 100.0000001, 100.000000001])
def test_more_than_rounding_stays_refused(value):
    with pytest.raises(Refused):
        built({"x": ["a", "b"], "y": [5.0, value]}, {"x": "x", "y": "y"}, layer("geom_col"), layer("scale_y_continuous", limits=[0, 100]))


def test_negative_limits_and_a_stack_of_many_pieces():
    pieces = 900
    table = {"x": ["a"] * pieces, "k": [f"{n:04d}" for n in range(pieces)], "y": [100 / pieces] * pieces}
    total = np.cumsum(table["y"])[-1]
    assert total - 100 > ROUNDING_STEPS * EPS * 100, "more than one value is off by: the number of pieces counts"
    for sign in (1, -1):
        signed = {**table, "y": [sign * value for value in table["y"]]}
        plot, _ = built(signed, {"x": "x", "y": "y", "fill": "k"}, layer("geom_col"), layer("scale_y_continuous", limits=sorted([0, sign * 100])))
        data = plot.layers[0].data
        assert len(data) == pieces and data[["ymin", "ymax"]].notna().all().all()
        assert data["ymax" if sign > 0 else "ymin"].abs().max() == pytest.approx(100, abs=1e-9)


def test_a_date_axis_is_left_as_it_is():
    import datetime
    table = {"x": [datetime.date(2020, 1, 1), datetime.date(2020, 1, 3)], "y": [1.0, 2.0]}
    plot, _ = built(table, {"x": "x", "y": "y"}, layer("geom_point"), layer("scale_x_date", limits=["2020-01-01", "2020-01-03"]))
    assert len(plot.layers[0].data) == 2
