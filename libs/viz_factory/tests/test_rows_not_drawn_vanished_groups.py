"""A group of which nothing is seen in the picture is counted as not drawn (groups_not_drawn_1226).

# @deps
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/plot_rows_cases.py
# @end_deps

Group `b` is drawn red, group `a` black: the picture is the witness that nothing of `b` is in it, the count must say so.
"""
import pytest
import polars as pl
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
