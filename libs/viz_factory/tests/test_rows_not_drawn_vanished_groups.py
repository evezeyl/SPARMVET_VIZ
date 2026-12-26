"""A group of which nothing is seen in the picture is counted as not drawn (groups_not_drawn_1226).

# @deps
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/plot_rows_cases.py
# @end_deps

Group `b` is drawn red, group `a` black: the picture is the witness that nothing of `b` is in it, the count must say so.
"""
import datetime

import polars as pl
import pytest
from plot_rows_cases import layer, make, picture, read_count

from viz_factory import rows_not_drawn as counting

A = [("a", float(x), y) for x, y in zip(range(1, 8), (2.0, 5.0, 3.0, 8.0, 6.0, 4.0, 9.0))]
SAME = [("b", 4.0, 7.0)] * 3
ONE = [("b", 4.0, 7.0)]
ONE_X = [("b", 4.0, 3.0), ("b", 4.0, 7.0), ("b", 4.0, 5.0)]


def counted(mapping, one_layer, b):
    rows = A + b
    table = pl.DataFrame({"g": [r[0] for r in rows], "x": [r[1] for r in rows], "y": [r[2] for r in rows]})
    colours = layer("scale_color_manual", values=["#000000", "#ff0000"])
    plot = make(table, {**mapping, "color": "g", "group": "g"}, one_layer, colours)
    count = counting.rows_not_drawn(plot)
    assert count.known, count.why_unknown
    pixels = picture(make(table, {**mapping, "color": "g", "group": "g"}, {**one_layer, "params": {**one_layer["params"], "show_legend": False}}, colours)).astype(int)
    red = int(((pixels[..., 0] > 200) & (pixels[..., 0] - pixels[..., 1] > 40) & (pixels[..., 0] - pixels[..., 2] > 40)).sum())
    return count.layers[0], red


XY = {"x": "x", "y": "y"}


@pytest.mark.parametrize("mapping, name, params, b", [
    (XY, "geom_line", {}, SAME),
    (XY, "geom_step", {}, SAME),
    ({"sample": "y"}, "geom_qq_line", {}, ONE),
    (XY, "geom_quantile", {}, ONE),
    (XY, "geom_quantile", {}, SAME),
    (XY, "geom_smooth", {"method": "lm", "se": False}, ONE_X),
    (XY, "geom_density_2d", {}, SAME),
])
def test_a_group_of_which_nothing_is_seen_is_counted_with_its_reason(mapping, name, params, b):
    found, red = counted(mapping, layer(name, size=2, **params), b)
    assert red == 0, "the picture holds nothing of the group"
    lost_rows = [row for loss in found.losses for row in loss.rows] + [row for mark in found.marks_lost for row in (mark.rows or ())]
    assert sorted(set(lost_rows)) == list(range(len(A), len(A) + len(b)))
    assert {loss.cause for loss in found.losses} | {mark.cause for mark in found.marks_lost} == {counting.ONE_VALUE}


@pytest.mark.parametrize("name", ["geom_line", "geom_step"])
def test_equal_rows_beside_another_value_are_drawn(name):
    found, red = counted(XY, layer(name, size=2), ONE + ONE + [("b", 5.0, 3.0)])
    assert red > 0 and read_count(found) == {}


# A line that is short beside the size of its values and long on its axis: it is seen, so it is not counted (review of 2026-12-26).
_DAY = datetime.datetime(2026, 3, 1, 12, 0, 0)
FLAT = [7.0] * 10        # the other axis holds one value: a line that is called too short on one axis is called lost
SEEN = {
    "x about 1.7e9 with a spread of 1": ([1.7e9 + 0.1 * i for i in range(10)], FLAT),
    "y about 1e10 with a spread of 1": (FLAT, [1e10 + 0.1 * i for i in range(10)]),
    "a date-time x that spans one second": ([_DAY + datetime.timedelta(milliseconds=111 * i) for i in range(10)], FLAT),
}


@pytest.mark.parametrize("name", sorted(SEEN))
@pytest.mark.parametrize("geom", ["geom_line", "geom_step"])
def test_a_line_that_is_seen_is_not_counted_however_large_its_values_are(name, geom):
    x, y = SEEN[name]
    plot = make(pl.DataFrame({"x": x, "y": y}), XY, layer(geom, size=2, color="#ff0000"))
    count = counting.rows_not_drawn(plot)
    assert count.known and read_count(count.layers[0]) == {}, count
    pixels = picture(make(pl.DataFrame({"x": x, "y": y}), XY, layer(geom, size=2, color="#ff0000"))).astype(int)
    assert int(((pixels[..., 0] > 200) & (pixels[..., 0] - pixels[..., 1] > 40)).sum()) > 100, "the picture holds the line"


def test_equal_points_far_from_zero_are_still_counted():
    found, red = counted(XY, layer("geom_line", size=2), [("b", 4.0, 7.0)] * 3)
    assert red == 0 and read_count(found) == {(counting.ONE_VALUE, ()): [7, 8, 9]}
    table = pl.DataFrame({"x": [1.7e9] * 3, "y": [1e10] * 3})
    count = counting.rows_not_drawn(make(table, XY, layer("geom_line", size=2)))
    assert read_count(count.layers[0]) == {(counting.ONE_VALUE, ()): [0, 1, 2]}, count
