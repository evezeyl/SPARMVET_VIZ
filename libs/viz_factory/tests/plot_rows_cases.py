"""The plots of the count of rows that are not drawn: how to make one, take its picture and read its count (helper, no test).

# @deps
# provides: function:make, function:picture, function:layer, function:read_count, constant:TEN
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/rows_not_drawn.py
# consumed_by: libs/viz_factory/tests/test_rows_not_drawn.py, libs/viz_factory/tests/test_rows_not_drawn_components.py
# @end_deps
"""
import warnings

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from viz_factory.viz_factory import VizFactory

NAN, INF = float("nan"), float("inf")

# ten rows: y is empty (null) in row 3 and NaN in row 5; row 4 stands alone between them
TEN = pl.DataFrame({
    "x": [1.0, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "y": [1.0, 9, 3, None, 5, NAN, 7, 2, 10, 4],
    "g": list("aabbaabbab"),
    "lab": [None, *"BCDEFGHIJ"],
    "c": ["r", "s", None, "r", "s", "r", "s", "r", "s", "r"],
    "cn": [1.0, None, 3, 4, 5, 6, 7, 8, 9, 10],
}, strict=False)
XY = {"x": "x", "y": "y"}


def layer(name, **params):
    """One layer of a recipe; a name without a prefix is the exact plotnine component."""
    return {"name": name if name.startswith(("modif_", "step_")) else f"plotnine_{name}", "params": params}


def make(table, mapping, *layers):
    return VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")


def picture(plot):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = plot.draw(show=False)
        figure.set_dpi(60)
        figure.canvas.draw()
        pixels = np.asarray(figure.canvas.buffer_rgba()).copy()
        plt.close("all")
    return pixels


def read_count(layer_count):
    """{(cause, columns): rows} of one layer, which is how the expected values are written."""
    return {(loss.cause, loss.columns): list(loss.rows) for loss in layer_count.losses}
