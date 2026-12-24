"""The plots of the count of rows that are not drawn: how to make one, take its picture and read its count (helper, no test).

# @deps
# provides: function:make, function:picture, function:layer, function:read_count, function:removed_by_plotnine, function:less_than_plotnine_says, function:outside_their_panel, constant:TEN
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/rows_not_drawn.py
# consumed_by: libs/viz_factory/tests/test_rows_not_drawn.py, libs/viz_factory/tests/test_rows_not_drawn_components.py, libs/viz_factory/tests/test_rows_not_drawn_short_way.py
# @end_deps
"""
import copy
import re
import warnings

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.collections import PathCollection
from viz_factory import rows_not_drawn as counting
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
    plot = VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")
    plot.refuse_false = False   # the count must be right for a plot that is refused too (`false_plot.py`), and its picture is the judge
    return plot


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


# --- the second witness: what plotnine itself says it removed ----------------------------------------------------------
_REMOVED = re.compile(r"^(\w+) ?: Removed (\d+) rows")


def removed_by_plotnine(plot):
    """For each layer (rows a statistic removed, marks removed after it), read from plotnine's own "Removed N rows" warnings.

    The build and the last step before the drawing run layer by layer on a copy, with `na_rm` off, so that no warning is
    silenced and each one is known to belong to its layer. A bin that holds no row is no loss: those are taken off."""
    twin = copy.deepcopy(plot)
    if hasattr(twin, "_sparmvet"):
        twin._sparmvet = None
    twin.refuse_false = False
    found = []

    def listen(step, *args, told, place):
        with warnings.catch_warnings(record=True) as heard:
            warnings.simplefilter("always")
            result = step(*args)
        told[place] += sum(int(one[2]) for warning in heard if (one := _REMOVED.match(str(warning.message))))
        return result

    for lay in twin.layers:
        told = [0, 0]
        found.append(told)
        lay.geom.params["na_rm"] = lay.stat.params["na_rm"] = False
        for name, place in (("compute_statistic", 0), ("compute_position", 1)):
            setattr(lay, name, lambda layout, step=getattr(lay, name), told=told, place=place: listen(step, layout, told=told, place=place))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        twin._build()
    for lay, told in zip(twin.layers, found):   # a plot without a layer gets an empty one in the build
        data = lay.data
        kept = listen(lay.geom.handle_na, data.copy(), told=told, place=1)
        if type(lay.stat).__name__ in ("stat_bin", "stat_bin_2d") and "weight" not in lay.mapping:
            told[1] -= int((data["count"] == 0).sum() - (kept["count"] == 0).sum())
    return [tuple(told) for told in found]


def less_than_plotnine_says(plot, count, copies=1):
    """The layers for which the count says less than plotnine's own warnings; [] when the count holds.

    `copies` is how often one row is drawn (the margins of a facet draw it more than once, and plotnine counts each)."""
    said, short = removed_by_plotnine(plot), []
    followed = [index for index, lay in enumerate(plot.layers) if lay._data is None and counting.GEOMS[type(lay.geom).__name__] != "nothing"]
    for index, one in zip(followed, count.layers, strict=True):
        by_stat, after = said[index]
        marks = sum(lost.marks for lost in one.marks_lost)
        enough = len(one.rows) * copies >= by_stat + after if one.stat in counting._TRACED else (
            len(one.rows) * copies >= by_stat and marks >= after)
        if not enough:
            short.append((one.component, said[index], one.losses, one.marks_lost))
    return short


def _corners(ax):
    """The points, in the picture, of every mark matplotlib was given for this panel: one array for each mark."""
    for collection in ax.collections:
        if isinstance(collection, PathCollection):   # points: a point is in the panel when its middle is
            yield from collection.get_offset_transform().transform(np.ma.filled(collection.get_offsets(), np.nan))[:, None, :]
        else:
            yield from (collection.get_transform().transform(path.vertices) for path in collection.get_paths())
    for one in [*ax.lines, *ax.patches]:
        yield one.get_transform().transform(one.get_path().vertices)
    for one in [*ax.texts, *ax.images]:
        box = one.get_window_extent()
        yield np.array([[box.x0, box.y0], [box.x1, box.y1]])


def outside_their_panel(plot):
    """(marks in the drawn picture, how many of them lie wholly outside their panel or nowhere): the page shows none of those."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = plot.draw(show=False)
        figure.canvas.draw()
    marks = lost = 0
    for ax in figure.axes:
        panel = np.array([[ax.bbox.x0, ax.bbox.y0], [ax.bbox.x1, ax.bbox.y1]])
        for corners in _corners(ax):
            corners = np.asarray(corners, dtype=float)
            corners = corners[np.isfinite(corners).all(axis=1)]
            marks += 1
            lost += not len(corners) or bool((corners.max(axis=0) < panel[0] - .01).any() or (corners.min(axis=0) > panel[1] + .01).any())
    plt.close(figure)
    return marks, lost
