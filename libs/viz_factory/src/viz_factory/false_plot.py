# engine: python-plotnine (reads the layers of a plotnine plot while it is built; knows its scales, its bars and coord_trans)
"""A plot that would show something the data does not say is refused and named.

# @deps
# provides: class:FalsePlot, class:Watch
# consumes: libs/viz_factory/src/viz_factory/errors.py (Refused), plotnine
# consumed_by: libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot), libs/viz_factory/src/viz_factory/checked_plot.py
# doc: .claude/design/current_limits.md, .claude/design/plot_config_cascade.md
# @end_deps

plotnine draws these plots without an error, and the picture is false:

- a value that a scale has no place for: a 0 on a log axis is half a point on the edge, a negative value is not there, an infinite value sits at the largest
  one. In a colour, a 0 on a log scale has the colour of the smallest value and a negative one the colour of a missing value;
- a bar that the limits of an axis leave out, or cut by a hair: it is not drawn, and reads as zero.

`Watch` compares what plotnine holds before and after each of its own steps, so none of its rules is copied: a value that was there and has no place after the
transformation of its scale; a bar that was whole and has no edge after the limits. What is no such case:

- a missing value (the cell is empty): it is counted and told (`rows_not_drawn.py`), and so are points outside the limits;
- an infinite value written in the recipe itself (`annotate`, a layer with its own data): it means "to the edge of the picture";
- a bin of a histogram with no rows on a log axis: there is no bar, and none is drawn.
"""
from __future__ import annotations

from typing import Iterator, Optional

import numpy as np
import pandas as pd
from utils.component_names import plotnine_name_of, scale_aesthetic

from viz_factory.errors import Refused

_BAR_EDGES = ("xmin", "xmax", "ymin", "ymax")


class FalsePlot(Refused):
    """The plot can be drawn, and would show something the data does not say."""


def _present(column: pd.Series) -> np.ndarray:
    return column.notna().to_numpy()


def _finite(column) -> np.ndarray:
    return np.isfinite(pd.to_numeric(pd.Series(np.asarray(column)), errors="coerce").to_numpy(dtype=float, na_value=np.nan))


def _numbers(column) -> np.ndarray:
    return pd.to_numeric(pd.Series(np.asarray(column)), errors="coerce").to_numpy(dtype=float, na_value=np.nan)


def _kinds(values: np.ndarray) -> str:
    """'2 are 0, 1 is below 0': what the values without a place are, so that the user knows what to look for in the table."""
    infinite = np.isinf(values)
    counts = [(infinite, "infinite"), (values == 0, "0"), ((values < 0) & ~infinite, "below 0"), ((values > 0) & ~infinite, "above what this scale can hold")]
    return ", ".join(f"{found.sum():,} {'is' if found.sum() == 1 else 'are'} {word}" for found, word in counts if found.any())


# PROVISIONAL words
_OTHER_AXIS = "use another scale in the recipe (`trans: symlog` or `trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0)"
_STEP = ("write a step before the plot (a filter that leaves these rows out, or a step that replaces the value). In Audit mode of HOME, an audit step that leaves "
         "these rows out lets the plot be drawn")


def _place(scale_name: str, ae: str) -> str:
    axis = "y" if ae in ("lower", "middle", "upper") else ae[0] if ae[0] in "xy" else None
    return f"the {'' if scale_name == 'identity' else scale_name + ' '}" + (f"axis of {axis}" if axis else f"scale of {ae}")


def _named(lay, ae: str) -> str:
    mapped = lay.mapping.get(ae)
    return f"'{mapped}'" if isinstance(mapped, str) else ae


def _name_of(trans) -> str:
    return type(trans).__name__.removesuffix("_trans")


def _own_data(lay) -> bool:
    return isinstance(lay._data, pd.DataFrame)   # its values are written in the recipe (`annotate`, a reference line)


class _NoPlace:
    """The values of one layer that a scale has no place for, column by column."""

    def __init__(self, index: int, lay):
        self.index, self.lay, self.clauses, self.infinite_only = index, lay, [], True

    def look(self, ae: str, before: pd.Series, after, trans_name: str) -> None:
        bad = _present(before) & ~_finite(after)
        if not bad.any():
            return
        values = _numbers(before)[bad]
        if _own_data(self.lay) and np.isinf(values).all():
            return
        self.infinite_only &= bool(np.isinf(values).all())
        who = "the recipe writes a value for" if _own_data(self.lay) else f"{bad.sum():,} of {len(before):,} rows hold a value in"
        self.clauses.append(f"{who} {_named(self.lay, ae)} that {_place(trans_name, ae)} has no place for ({_kinds(values)})")

    def refuse(self) -> None:
        if not self.clauses:
            return
        what = "; ".join(self.clauses)
        if _own_data(self.lay):
            raise FalsePlot(what, "write another value in this layer, or " + _OTHER_AXIS, layer_index=self.index)
        fix = "look where the infinite value comes from (a division by 0?), and " + _STEP if self.infinite_only else f"{_OTHER_AXIS}, or {_STEP}"
        raise FalsePlot(what, fix, layer_index=self.index)


def _is_bar(lay) -> bool:
    from plotnine import geom_bar   # geom_col and geom_histogram are geom_bar too
    return isinstance(lay.geom, geom_bar)


def _continuous(scales, data: pd.DataFrame) -> Iterator[tuple]:
    from plotnine.scales.scale_continuous import scale_continuous
    for scale in scales:
        if isinstance(scale, scale_continuous):
            for ae in scale.aesthetics:
                if ae in data:
                    yield scale, ae


class Watch:
    """What the layers hold after each step of plotnine, kept until the next step can be compared with it."""

    def __init__(self):
        self.placed: dict = {}   # layer index -> the position columns of a bar layer, on their axes and before any limit
        self.bars: dict = {}     # layer index -> the four edges of each bar, before the limits

    # --- values that a scale has no place for
    def transform(self, layers, scales, transform) -> None:
        before = [{ae: lay.data[ae].copy() for _, ae in _continuous(scales, lay.data)} for lay in layers]
        transform()
        for index, (lay, columns) in enumerate(zip(layers, before)):
            found = _NoPlace(index, lay)
            for scale, ae in _continuous(scales, lay.data):
                found.look(ae, columns[ae], lay.data[ae], _name_of(scale._trans))
            found.refuse()
            if _is_bar(lay):
                self.placed[index] = {ae: lay.data[ae].copy() for ae in ("x", "y", *_BAR_EDGES) if ae in lay.data}

    def computed(self, layers, scales) -> None:
        """After the statistics: a count of 0 on a log axis is a line to the edge. A bar of 0 is no bar."""
        from plotnine import aes
        for index, lay in enumerate(layers):
            calculated = aes(**lay.stat.DEFAULT_AES)._calculated | lay.mapping._calculated
            for scale, ae in _continuous(scales, lay.data):
                if ae not in calculated or (_is_bar(lay) and ae in ("x", "y")):
                    continue
                endless = np.isinf(_numbers(lay.data[ae]))
                if endless.any():
                    raise FalsePlot(f"{endless.sum():,} of {len(lay.data):,} values that the statistic calculates for {ae} are 0 or infinite, and "
                                    f"{_place(_name_of(scale._trans), ae)} has no place for them", _OTHER_AXIS, layer_index=index)

    def coordinates(self, plot) -> None:
        """`coord_trans` transforms the finished picture, the start of every bar at 0 included: one value without a place empties the whole panel."""
        from plotnine import coord_trans
        if not isinstance(plot.coordinates, coord_trans):
            return
        for index, lay in enumerate(plot.layers):
            found = _NoPlace(index, lay)
            for scale, trans in ((plot.layout.panel_scales_x[0], plot.coordinates.trans_x), (plot.layout.panel_scales_y[0], plot.coordinates.trans_y)):
                own = [ae for ae in scale.aesthetics if ae in lay.data]
                mapped = [ae for ae in own if ae in lay.mapping]
                for ae in mapped:
                    found.look(ae, lay.data[ae], trans.transform(lay.data[ae]), _name_of(trans))
                if found.clauses:
                    continue
                start = next((ae for ae in own if ae not in mapped and (_present(lay.data[ae]) & (_numbers(lay.data[ae]) == 0) & ~_finite(trans.transform(lay.data[ae]))).any()), None)
                if start is not None:
                    raise FalsePlot(f"the shapes of this layer start at 0, and {_place(_name_of(trans), ae=start[0])} (plotnine_coord_trans) has no place for 0: the picture would be empty",
                                    "write `trans` in the scale of the axis (plotnine_scale_y_continuous) and not in plotnine_coord_trans, or draw points", layer_index=index)
            found.refuse()

    # --- bars that the limits leave out
    def cut_before_the_statistic(self, layers, layout) -> None:
        for index, columns in self.placed.items():
            lay = layers[index]
            for ae, before in columns.items():
                lost = _present(before) & ~_present(lay.data[ae])
                if lost.any():
                    self._refuse_bars(lost.sum(), len(before), "rows", ae, before[lost], layout, "the bars do not show them")

    def edges(self, layers) -> None:
        for index in self.placed:
            data = layers[index].data
            if set(_BAR_EDGES) <= set(data.columns):
                self.bars[index] = data[list(_BAR_EDGES)].copy()

    def cut_after_the_statistic(self, layers, layout) -> None:
        for index, before in self.bars.items():
            after = layers[index].data
            holds = _present(before["ymin"]) & _present(before["ymax"]) & (before["ymin"] != before["ymax"]).to_numpy()
            gone = {ae: holds & _present(before[ae]) & ~_present(after[ae]) for ae in _BAR_EDGES}
            for axis in "yx":
                lost = gone[axis + "min"] | gone[axis + "max"]
                if lost.any():
                    edges = pd.concat([before.loc[lost, axis + "min"], before.loc[lost, axis + "max"]])
                    self._refuse_bars(lost.sum(), int(holds.sum()), "bars", axis, edges, layout, "plotnine does not draw a bar that is not wholly inside: it would read as 0")

    @staticmethod
    def _refuse_bars(lost: int, of: int, unit: str, ae: str, outside: pd.Series, layout, so: str) -> None:
        axis = ae[0]
        scale = getattr(layout, f"panel_scales_{axis}")[0]
        raise FalsePlot(f"the limits written for {axis} ({_ends(scale)}) leave out {lost:,} of {of:,} {unit} ({_seen(scale, outside)}), and {so}",
                        f"take the limits of {axis} out of the recipe, so that the axis follows the data, or write limits that hold every bar. To leave rows out on purpose, write a filter step before the plot",
                        asked_by=lambda name, params: _writes_limits(name, params, axis))


def _writes_limits(name: str, params: dict, axis: str) -> bool:
    return (scale_aesthetic(name) == axis and "limits" in params) or (plotnine_name_of(name) == "lims" and axis in params) or plotnine_name_of(name) == f"{axis}lim"


def _shown(value) -> str:
    return f"{float(value):,.6g}" if isinstance(value, (int, float, np.number)) else str(value)


def _ends(scale) -> str:
    from plotnine.scales.scale_continuous import scale_continuous
    if isinstance(scale, scale_continuous):
        return " to ".join(_shown(end) for end in scale.inverse(np.asarray(scale.final_limits)))
    return _first(scale.final_limits)


def _seen(scale, outside: pd.Series) -> str:
    """Where the bars are, in the numbers of the table: the user can write limits that hold them."""
    from plotnine.scales.scale_continuous import scale_continuous
    if not isinstance(scale, scale_continuous):
        return _first(dict.fromkeys(outside))
    values = _numbers(outside)
    values = values[np.isfinite(values)]
    low, high = (_shown(end) for end in scale.inverse(np.asarray([values.min(), values.max()])))
    return f"at {low}" if low == high else f"from {low} to {high}"


def _first(values, most: int = 5) -> str:
    values = [f"'{value}'" for value in values]
    return ", ".join(values[:most]) + (f" and {len(values) - most:,} more" if len(values) > most else "")
