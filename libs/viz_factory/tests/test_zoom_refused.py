"""A zoom that would show another part of an axis than its numbers say is refused, and every zoom that is drawn shows its numbers (FOR_EVE item 573).

What is shown is read from the drawn figure: points at many known values, and which of them lie inside the drawn axis.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_zoom_refused.py -q
"""
import datetime as dt
import itertools

import matplotlib.pyplot as plt
import numpy as np
import polars as pl
import pytest

from utils.axis_zoom import zoom_refusals
from utils.errors import VisualizationError
from viz_factory.viz_factory import VizFactory

VALUES = np.sort(np.concatenate([np.geomspace(0.01, 1e6, 1500), np.linspace(0.05, 40, 800)]))
DATA = pl.DataFrame({"v": VALUES, "k": np.ones(len(VALUES))})

SCALES = {"plain": None, "log10": ("plotnine_scale_{a}_log10", {}), "sqrt": ("plotnine_scale_{a}_sqrt", {}), "reverse": ("plotnine_scale_{a}_reverse", {}),
          "trans: log2": ("modif_scale_{a}_continuous", {"trans": "log2"}),
          "lims reversed": ("plotnine_lims", {"{a}": [2e6, 0]}), "lims": ("plotnine_lims", {"{a}": [0, 2e6]}),
          "limits reversed": ("modif_scale_{a}_continuous", {"limits": [2e6, 0]})}
COORDS = {"cartesian": ("plotnine_coord_cartesian", {}), "flip": ("plotnine_coord_flip", {}), "trans": ("plotnine_coord_trans", {}),
          "trans log10": ("plotnine_coord_trans", {"{a}": "log10"}), "trans sqrt": ("plotnine_coord_trans", {"{a}": "sqrt"}),
          "trans reverse": ("plotnine_coord_trans", {"{a}": "reverse"}), "fixed": ("plotnine_coord_fixed", {"ratio": 1e-6})}
CASES = list(itertools.product(("x", "y"), SCALES, COORDS, ((2, 20), (20, 2))))


def layers_of(axis, scale, coord, ends):
    found = [{"name": "plotnine_geom_point"}]
    if SCALES[scale]:
        found.append({"name": SCALES[scale][0].format(a=axis), "params": {key.format(a=axis): value for key, value in SCALES[scale][1].items()}})
    name, params = COORDS[coord]
    found.append({"name": name, "params": {**{key.format(a=axis): value for key, value in params.items()}, f"{axis}lim": list(ends)}})
    return found


def draw(axis, layers):
    mapping = {"x": "k", "y": "v"} if axis == "y" else {"x": "v", "y": "k"}
    return VizFactory().render(DATA, {"plots": {"p": {"mapping": mapping, "layers": layers}}}, "p").draw()


def shown(figure, axis, flipped):
    """(smallest and largest value inside the drawn axis, how many tick labels the axis has)."""
    drawn = figure.axes[0]
    along_x = (axis == "x") != flipped
    places = drawn.collections[0].get_offsets()[:, 0 if along_x else 1]
    low, high = sorted(drawn.get_xlim() if along_x else drawn.get_ylim())
    inside = VALUES[(places >= low) & (places <= high)]
    labels = [t.get_text() for t in (drawn.get_xticklabels() if along_x else drawn.get_yticklabels()) if t.get_text()]
    plt.close(figure)
    return inside, len(labels)


@pytest.mark.parametrize("axis, scale, coord, ends", CASES)
def test_a_zoom_is_refused_or_shows_its_numbers(axis, scale, coord, ends):
    layers = layers_of(axis, scale, coord, ends)
    if zoom_refusals(layers):
        with pytest.raises(VisualizationError):
            draw(axis, layers)
        return
    inside, ticks = shown(draw(axis, layers), axis, coord == "flip")
    assert ticks >= 2, "an axis without numbers"
    # the two numbers, and no more than the padding of the axis past them (on the scale that the axis has)
    assert 1.0 <= inside.min() <= 2.05 and 19.6 <= inside.max() <= 24, (inside.min(), inside.max())


def test_the_right_ways_are_not_refused():
    refused = [case for case in CASES if zoom_refusals(layers_of(*case))]
    for axis in "xy":
        for scale, coord in itertools.product(("plain", "log10", "sqrt", "trans: log2"), ("cartesian", "flip", "fixed")):
            assert (axis, scale, coord, (2, 20)) not in refused
        assert (axis, "reverse", "cartesian", (20, 2)) not in refused and (axis, "plain", "trans", (2, 20)) not in refused


@pytest.mark.parametrize("axis, scale, coord, ends, told", [
    ("y", "plain", "trans log10", (2, 20), "plotnine_scale_y_log10) in the place of y: log10, and the zoom in plotnine_coord_cartesian"),
    ("x", "plain", "trans reverse", (2, 20), "from the high end to the low end"),
    ("y", "log10", "trans", (1, 8), "write the zoom in plotnine_coord_cartesian in the place of plotnine_coord_trans"),
    ("y", "reverse", "cartesian", (2, 20), "write ylim: [20, 2]"),
    ("x", "plain", "cartesian", (20, 2), "write xlim: [2, 20]"),
])
def test_the_message_says_what_to_write(axis, scale, coord, ends, told):
    with pytest.raises(VisualizationError) as refused:
        draw(axis, layers_of(axis, scale, coord, ends))
    assert told.lower() in str(refused.value).lower()


def test_only_the_last_coordinate_and_scale_count():
    zoom = {"name": "plotnine_coord_trans", "params": {"y": "log10", "ylim": [2, 20]}}
    flip = {"name": "plotnine_coord_flip"}
    assert zoom_refusals([zoom, flip]) == [] and zoom_refusals([flip, zoom]) != []
    log, plain = {"name": "plotnine_scale_y_log10"}, {"name": "plotnine_scale_y_continuous"}
    trans = {"name": "plotnine_coord_trans", "params": {"ylim": [2, 20]}}
    assert zoom_refusals([log, plain, trans]) == [] and zoom_refusals([plain, log, trans]) != []
    assert zoom_refusals([log, {"name": "plotnine_coord_trans", "params": {"xlim": [2, 20]}}]) == []


def test_a_zoom_with_one_free_end_on_a_reversed_axis_is_left_as_it_is():
    assert zoom_refusals([{"name": "plotnine_scale_y_reverse"}, {"name": "plotnine_coord_cartesian", "params": {"ylim": [2, None]}}]) == []


@pytest.mark.parametrize("axis, scale, coord, ends", list(itertools.product(("x", "y"), SCALES, COORDS, ((2, None), (None, 20)))))
def test_a_zoom_with_one_free_end_is_refused_or_shows_numbers(axis, scale, coord, ends):
    try:
        figure = draw(axis, layers_of(axis, scale, coord, ends))
    except VisualizationError as refusal:
        assert "has a free end" in str(refusal) or zoom_refusals(layers_of(axis, scale, coord, ends)), str(refusal)
        return
    inside, ticks = shown(figure, axis, coord == "flip")
    assert ticks >= 2 and len(inside), "an axis without numbers, or an empty one"


DAYS = pl.DataFrame({"d": [dt.date(2020, 1, 1) + dt.timedelta(days=n) for n in range(200)], "k": [1.0] * 200})


def draw_days(ends):
    layers = [{"name": "plotnine_geom_point"}, {"name": "plotnine_coord_cartesian", "params": {"ylim": list(ends)}}]
    return VizFactory().render(DAYS, {"plots": {"p": {"mapping": {"x": "k", "y": "d"}, "layers": layers}}}, "p").draw()


def test_a_zoom_on_dates_is_judged_like_one_on_numbers():
    ends = (dt.date(2020, 2, 1), dt.date(2020, 3, 1))
    figure = draw_days(ends)
    assert [t for t in figure.axes[0].get_yticklabels() if t.get_text()]
    plt.close(figure)
    with pytest.raises(VisualizationError, match=r"ylim: \[2020-02-01, 2020-03-01\]"):
        draw_days(ends[::-1])


def test_the_scale_of_the_plot_decides_the_direction_not_the_names_of_the_layers():
    reversed_axis = [{"name": "plotnine_geom_point"}, {"name": "plotnine_lims", "params": {"y": [2e6, 0]}}]
    zoom = {"name": "plotnine_coord_cartesian", "params": {"ylim": [20, 2]}}
    assert zoom_refusals([*reversed_axis, zoom], {"y": None})   # what the drawing passes wins over the layers
    assert not zoom_refusals([*reversed_axis, zoom])


def test_a_free_end_on_a_transformed_axis_is_told_in_plain_words():
    with pytest.raises(VisualizationError, match=r"ylim \[2, null\] has a free end"):
        draw("y", layers_of("y", "log10", "cartesian", (2, None)))
