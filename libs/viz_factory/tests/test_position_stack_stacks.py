"""`modif_position_stack` must stack: the registered example has one bar per place, so its picture looks the same stacked or side by side.

Two points at one place x, with y 3 and y 2, tell the two apart: stacked, one is drawn at the height of both (5); side by side they keep their own heights and
move apart along x.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_position_stack_stacks.py -q
"""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import polars as pl

from viz_factory.viz_factory import VizFactory


def _points(layers: list) -> list[tuple[float, float]]:
    """The (x, y) of the drawn points."""
    rows = pl.DataFrame({"place": ["a", "a"], "count": [3, 2], "group": ["g1", "g2"]})
    recipe = {"plots": {"p": {"mapping": {"x": "place", "y": "count", "fill": "group"}, "layers": layers}}}
    figure = VizFactory().render(rows, recipe, "p").draw()
    try:
        drawn = [c for axis in figure.axes for c in axis.collections]
        return sorted((float(x), float(y)) for c in drawn for x, y in c.get_offsets())
    finally:
        plt.close(figure)


def test_a_position_stack_puts_one_value_on_top_of_the_other():
    before = _points([{"name": "plotnine_geom_point"}])
    assert [y for _, y in before] == [2.0, 3.0]
    after = _points([{"name": "plotnine_geom_point"}, {"name": "modif_position_stack"}])
    assert len({x for x, _ in after}) == 1, "stacked values stay at one place"
    assert max(y for _, y in after) == 5.0, "the top one is drawn at the height of both"
