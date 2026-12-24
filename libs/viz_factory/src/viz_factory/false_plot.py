# engine: python-plotnine (reads the layers of a plotnine plot while it is built; knows its scales, its bars and coord_trans)
"""A plot that would show something the data does not say is refused and named.

# @deps
# provides: class:FalsePlot, class:Watch
# consumes: libs/viz_factory/src/viz_factory/errors.py (Refused), libs/viz_factory/src/viz_factory/axis_limits.py, plotnine
# consumed_by: libs/viz_factory/src/viz_factory/plot_size.py (GuardedPlot), libs/viz_factory/src/viz_factory/checked_plot.py
# doc: .claude/design/current_limits.md, .claude/design/plot_config_cascade.md
# @end_deps

plotnine draws these plots without an error, and the picture is false:

- a value that a scale has no place for: a 0 on a log axis is half a point on the edge, a negative value is not there, an infinite value sits at the largest
  one. In a colour, a 0 on a log scale has the colour of the smallest value and a negative one the colour of a missing value;
- a bar that the limits of an axis leave out, or cut by a hair: it is not drawn, and reads as zero;
- a shape that a statistic calculates (a boxplot, a smooth line, a mean) when the limits of an axis leave rows out: plotnine calculates it without them, and the
  numbers it shows are not the numbers of the data;
- an area, a tile, an error bar or another shape with a size that the limits cut or leave out: a hole, or nothing at all, is drawn in its place;
- pieces stacked on an axis that does not keep lengths (a logarithm): two pieces of the same value are not drawn with the same length.

`Watch` compares what plotnine holds before and after each of its own steps, so none of its rules is copied: a value that was there and has no place after the
transformation of its scale; a bar that was whole and has no edge after the limits. What is no such case:

- a missing value (the cell is empty): it is counted and told (`rows_not_drawn.py`), and so are points outside the limits;
- an infinite value written in the recipe itself (`annotate`, a layer with its own data): it means "to the edge of the picture", where the axis has such an edge
  (a log axis has none for minus infinity: plotnine leaves the shape out, so that is refused);
- an infinite value that a statistic makes itself (an ECDF starts at minus infinity): only the values of the table and of the recipe count;
- a bin of a histogram with no rows on a log axis: there is no bar, and none is drawn.
"""
from __future__ import annotations

from typing import Iterator, Optional

import numpy as np
import pandas as pd
from utils.component_names import plotnine_name_of, scale_aesthetic

from viz_factory.axis_limits import in_words, without_a_place
from viz_factory.errors import Refused

_BAR_EDGES = ("xmin", "xmax", "ymin", "ymax")
_POSITIONS = {"x", "y", *_BAR_EDGES, "xend", "yend", "xintercept", "yintercept", "lower", "middle", "upper"}


# What a statistic calculates from many rows, in the words of a user. A statistic that is in neither list is told by its own name and refused like these.
CALCULATED = {"stat_boxplot": "the boxplot", "stat_ydensity": "the violin", "stat_density": "the density", "stat_density_2d": "the density", "stat_pointdensity": "the number of neighbours of each point",
              "stat_smooth": "the smooth line", "stat_quantile": "the quantile lines", "stat_summary": "the summary", "stat_summary_bin": "the summary",
              "stat_count": "the counts", "stat_bin": "the counts", "stat_bin_2d": "the counts", "stat_bindot": "the counts", "stat_ecdf": "the cumulative curve",
              "stat_ellipse": "the ellipse", "stat_hull": "the hull", "stat_qq_line": "the line"}
# One mark for each row or place, which stays what it is without the others: such a row is counted and told (`rows_not_drawn.py`), as a point is (D-1510).
ONE_MARK_FOR_A_ROW = ("stat_identity", "stat_unique", "stat_sum", "stat_sina", "stat_qq")


# A shape with a size, in the words of a user, is refused when the limits cut it or leave it out (what the limits do to every component: test_limits_of_every_component.py):
# one that is drawn as one piece from many places, and a mark of its own, which plotnine does not draw when one of its ends is past a limit.
ONE_PIECE = {"geom_area": "the area", "geom_ribbon": "the ribbon", "geom_density": "the area", "geom_violin": "the violin", "geom_smooth": "the band of the smooth line",
             "geom_polygon": "the polygon"}
MARKS = {"geom_tile": "tile", "geom_raster": "cell", "geom_rect": "rectangle", "geom_bin_2d": "cell", "geom_errorbar": "error bar", "geom_errorbarh": "error bar",
         "geom_crossbar": "crossbar", "geom_linerange": "line range", "geom_pointrange": "point range", "geom_segment": "segment", "geom_spoke": "segment",
         "geom_boxplot": "boxplot"}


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
_OTHER_AXIS = "use another scale in the recipe (`trans: pseudo_log` holds 0 and values below 0, `trans: sqrt` holds 0)"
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
        if _own_data(self.lay) and np.isinf(_numbers(after)[bad]).all() and np.isinf(values).all():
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


def _calculates(lay, ae: str) -> bool:
    """The statistic of the layer makes the values of this aesthetic; they are not in the table."""
    from plotnine import aes
    return ae in aes(**lay.stat.DEFAULT_AES)._calculated | lay.mapping._calculated


def _calculated_shape(lay) -> Optional[str]:
    """What the statistic of the layer calculates from many rows, in words; None when each row keeps its own mark."""
    name = type(lay.stat).__name__
    return None if name in ONE_MARK_FOR_A_ROW else CALCULATED.get(name, f"what {name} calculates")


def _shape(lay) -> Optional[str]:
    name = type(lay.geom).__name__
    return ONE_PIECE.get(name) or MARKS.get(name)


def _keeps_lengths(trans) -> bool:
    """A piece of a stack has the same length wherever it sits: true on a plain or reversed axis, not with a logarithm or a square root."""
    low, middle, high = trans.transform(np.array([0.1, 0.2, 0.3]))
    return bool(np.isclose(middle - low, high - middle))


def _padding(lay, ae: str) -> np.ndarray:
    """The two ends that an ECDF adds, at minus and plus infinity: they carry its line to the edges of the picture and are no values."""
    from plotnine import stat_ecdf
    if not isinstance(lay.stat, stat_ecdf) or "x" not in lay.data:
        return np.zeros(len(lay.data), dtype=bool)
    return np.isinf(_numbers(lay.data["x"]))


def _is_bar(lay) -> bool:
    from plotnine import geom_bar   # geom_col and geom_histogram are geom_bar too
    return isinstance(lay.geom, geom_bar)


def _continuous(scales, data: pd.DataFrame) -> Iterator[tuple]:
    for scale in scales:
        if _is_number_scale(scale):
            for ae in scale.aesthetics:
                if ae in data:
                    yield scale, ae


class Watch:
    """What the layers hold after each step of plotnine, kept until the next step can be compared with it."""

    def __init__(self):
        self.table: dict = {}    # layer index -> the position columns before the statistic: the values of the table
        self.placed: dict = {}   # layer index -> the position columns of a layer with bars or another shape, on their axes and before any limit
        self.ends: dict = {}     # layer index -> the ends of each bar or shape, before the limits

    # --- values that a scale has no place for
    @staticmethod
    def written_ends(scales) -> None:
        for scale in scales:
            bad = without_a_place(scale)
            if bad:
                ae, trans = scale.aesthetics[0], _name_of(scale._trans)
                known = [_shown(value) for value in bad if np.isfinite(value)]
                raise FalsePlot(f"the recipe writes {'the limit ' + ' and '.join(known) if known else 'a limit'} for {ae}, and {_place(trans, ae)} has no place for it",
                                "write a limit that this axis can hold" + (", above 0," if trans.startswith("log") else "") + " or `null` for an end that follows the data",
                                asked_by=lambda name, params, ae=ae: _writes_limits(name, params, ae))

    def transform(self, layers, scales, transform) -> None:
        before = [{ae: lay.data[ae].copy() for _, ae in _continuous(scales, lay.data)} for lay in layers]
        transform()
        for index, (lay, columns) in enumerate(zip(layers, before)):
            found = _NoPlace(index, lay)
            for scale, ae in _continuous(scales, lay.data):
                found.look(ae, columns[ae], lay.data[ae], _name_of(scale._trans))
            found.refuse()
            if _is_bar(lay) or _shape(lay) or _calculated_shape(lay):
                self.placed[index] = lay.data[[ae for ae in lay.data if ae in _POSITIONS]].copy()

    def computed(self, layers, scales) -> None:
        """After the statistics: a count of 0 on a log axis is a line to the edge. A bar of 0 is no bar."""
        for index, lay in enumerate(layers):
            for scale, ae in _continuous(scales, lay.data):
                if not _calculates(lay, ae) or (_is_bar(lay) and ae in ("x", "y")):
                    continue
                endless = np.isinf(_numbers(lay.data[ae])) & ~_padding(lay, ae)
                if endless.any():
                    raise FalsePlot(f"{endless.sum():,} of {len(lay.data):,} values that the statistic calculates for {ae} are 0 or infinite, and "
                                    f"{_place(_name_of(scale._trans), ae)} has no place for them", _OTHER_AXIS, layer_index=index)

    def coordinates(self, plot) -> None:
        """`coord_trans` transforms the finished picture, the start of every bar at 0 included: one value without a place empties the whole panel."""
        from plotnine import coord_trans
        if not isinstance(plot.coordinates, coord_trans):
            return
        for index, lay in enumerate(plot.layers):
            found, table = _NoPlace(index, lay), self.table.get(index, lay.data)
            for scale, trans in ((plot.layout.panel_scales_x[0], plot.coordinates.trans_x), (plot.layout.panel_scales_y[0], plot.coordinates.trans_y)):
                for ae in scale.aesthetics:
                    if ae in lay.mapping and ae in table:
                        found.look(ae, table[ae], trans.transform(table[ae]), _name_of(trans))
                if found.clauses:
                    continue
                for ae in scale.aesthetics:
                    if ae not in lay.data:
                        continue
                    bad = _finite(lay.data[ae]) & ~_finite(trans.transform(lay.data[ae]))   # already infinite (the ends of an ECDF): no value
                    if not bad.any():
                        continue
                    where = f"{_place(_name_of(trans), ae)} (plotnine_coord_trans)"
                    if ae in _BAR_EDGES or not _calculates(lay, ae):
                        raise FalsePlot(f"the shapes of this layer {'start at' if ae in _BAR_EDGES else 'reach'} {_shown(_numbers(lay.data[ae])[bad][0])}, and {where} has no place for it: the picture would be empty",
                                        "write `trans` in the scale of the axis (plotnine_scale_y_continuous) and not in plotnine_coord_trans, or draw points", layer_index=index)
                    raise FalsePlot(f"{bad.sum():,} of {len(bad):,} values that the statistic calculates for {ae} have no place on {where}", _OTHER_AXIS, layer_index=index)
            found.refuse()

    # --- rows and bars that the limits leave out
    def cut_before_the_statistic(self, layers, layout) -> None:
        self.table = {index: lay.data[[ae for ae in lay.data if ae in _POSITIONS]].copy() for index, lay in enumerate(layers)}
        for index, columns in self.placed.items():
            lay = layers[index]
            shape, bars = _calculated_shape(lay), _is_bar(lay)
            reads = lay.stat.REQUIRED_AES | lay.stat.NON_MISSING_AES | ({"y"} if type(lay.stat).__name__ == "stat_density_2d" else set())   # it needs y and does not say so
            needed = [ae for ae in columns if bars or (ae in reads if shape else ae in lay.geom.REQUIRED_AES)]
            used = columns[needed].notna().all(axis=1).to_numpy()   # a row with an empty cell is not in the calculation anyway
            for ae in needed:
                lost = _present(columns[ae]) & ~_present(lay.data[ae]) & (used | bars)
                if not lost.any():
                    continue
                if shape and not (bars and type(lay.stat).__name__ in ("stat_count", "stat_bin")):
                    self._refuse_shape(shape, lay, lost.sum(), len(columns), ae, columns.loc[lost, ae], layout)
                if bars:
                    self._refuse_bars(lost.sum(), len(columns), "rows", ae, columns.loc[lost, ae], layout, "the bars do not show them")
                self._refuse_cut(lay, lost.sum(), len(columns), ae, columns.loc[lost, ae], layout, rows=True)

    def stacked(self, layers, scales, coordinates) -> None:
        """Before the pieces are put on one another: two of them in one place, on an axis where their lengths cannot be compared."""
        from plotnine import coord_trans, geom_ribbon, position_stack   # geom_area is a geom_ribbon, position_fill a position_stack
        for index, lay in enumerate(layers):
            if not isinstance(lay.position, position_stack) or not (_is_bar(lay) or isinstance(lay.geom, geom_ribbon)) or not {"x", "y"} <= set(lay.data):
                continue
            kinds = [scale._trans for scale, ae in _continuous(scales, lay.data) if ae == "y" and _is_number_scale(scale)]
            values = kinds[0].inverse(_numbers(lay.data["y"])) if kinds else _numbers(lay.data["y"])
            # What is above 0 is stacked upwards and what is below 0 downwards; a piece of 0 has no length. Rows of one group that look the same are one bar with the right total
            looks = [ae for ae in ("group", "fill", "color", "alpha", "linetype") if ae in lay.data]
            pieces = lay.data[["PANEL", "x", *looks]].assign(side=np.sign(values))[np.isfinite(values) & (values != 0)].drop_duplicates()
            if not pieces.duplicated(["PANEL", "x", "side"]).any():
                continue
            for trans in kinds + ([coordinates.trans_y] if isinstance(coordinates, coord_trans) else []):
                if not _keeps_lengths(trans):
                    raise FalsePlot(f"this layer stacks its pieces, and a stack adds up lengths, which {_place(_name_of(trans), 'y')} does not keep: two pieces of the same value would get "
                                    "different lengths", "draw them side by side (`position: dodge` in the layer), draw points, or use a plain axis for the stack", layer_index=index)

    def edges(self, layers) -> None:
        for index in self.placed:
            lay = layers[index]
            if _is_bar(lay) and set(_BAR_EDGES) <= set(lay.data):
                self.ends[index] = lay.data[list(_BAR_EDGES)].copy()
            elif _shape(lay):
                line = {"y"} if type(lay.geom).__name__ == "geom_smooth" else set()   # its line is a line: only the band has a size
                self.ends[index] = lay.data[[ae for ae in lay.data if ae in _POSITIONS - line]].copy()

    def cut_after_the_statistic(self, layers, layout) -> None:
        for index, before in self.ends.items():
            after, lay = layers[index].data, layers[index]
            if not _is_bar(lay):
                for ae in before:
                    lost = _present(before[ae]) & ~_present(after[ae])
                    if lost.any():
                        self._refuse_cut(lay, lost.sum(), len(before), ae, before.loc[lost, ae], layout, rows=False)
                continue
            holds = _present(before["ymin"]) & _present(before["ymax"]) & (before["ymin"] != before["ymax"]).to_numpy()
            gone = {ae: holds & _present(before[ae]) & ~_present(after[ae]) for ae in _BAR_EDGES}
            for axis in "yx":
                lost = gone[axis + "min"] | gone[axis + "max"]
                if lost.any():
                    edges = pd.concat([before.loc[lost, axis + "min"], before.loc[lost, axis + "max"]])
                    self._refuse_bars(lost.sum(), int(holds.sum()), "bars", axis, edges, layout, "plotnine does not draw a bar that is not wholly inside: it would read as 0")

    @staticmethod
    def _refuse_shape(shape: str, lay, lost: int, of: int, ae: str, outside: pd.Series, layout) -> None:
        axis = ae[0]
        scale = getattr(layout, f"panel_scales_{axis}")[0]
        numbers = _is_number_scale(scale)
        raise FalsePlot(f"the limits written for {axis} ({_ends(scale)}) leave out {lost:,} of {of:,} rows of {_named(lay, ae)} ({_seen(scale, outside)}), and {shape} would be "
                        "calculated without them" + (": the plot would show a number that is not the number of the data" if numbers else ""),
                        (f"take the limits of {axis} out of the recipe, so that the axis follows the data. To show only a part, use a zoom (plotnine_coord_cartesian with "
                         f"`{axis}lim`), which changes no number" if numbers else f"name every category in the limits of {axis}, or take them out of the recipe")
                        + ". To leave rows out on purpose, write a filter step before the plot",
                        asked_by=lambda name, params: _writes_limits(name, params, axis))

    @staticmethod
    def _refuse_cut(lay, lost: int, of: int, ae: str, outside: pd.Series, layout, *, rows: bool) -> None:
        """`rows`: rows of the table are past the limits; else an end that plotnine made (the side of a tile, the top of a stack, a point of a curve) is."""
        axis = "y" if ae in ("lower", "middle", "upper") else ae[0]
        scale, name = getattr(layout, f"panel_scales_{axis}")[0], type(lay.geom).__name__
        where, many, numbers = _seen(scale, outside), "" if of == 1 else "s", _is_number_scale(scale)
        if name in ONE_PIECE:
            what = (f"leave out {lost:,} of {of:,} rows of {_named(lay, ae)} ({where}), and" if rows else f"cut what lies {where}:") + f" {ONE_PIECE[name]} would not be whole"
        else:
            what = (f"leave out {lost:,} of {of:,} {MARKS[name] + many} ({_named(lay, ae) + (' ' if numbers else ': ') if rows else ''}{where}): plotnine does not draw a {MARKS[name]} that is not wholly inside").replace(" a error", " an error")
        raise FalsePlot(f"the limits written for {axis} ({_ends(scale)}) {what}",
                        (f"take the limits of {axis} out of the recipe, so that the axis follows the data. To show only a part, use a zoom (plotnine_coord_cartesian with `{axis}lim`), "
                         "which takes nothing away" if numbers else f"name every category in the limits of {axis}, or take them out of the recipe")
                        + ". To leave rows out on purpose, write a filter step before the plot",
                        asked_by=lambda name, params: _writes_limits(name, params, axis))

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


def _is_number_scale(scale) -> bool:
    from plotnine.scales.scale_continuous import scale_continuous
    return isinstance(scale, scale_continuous)


def _ends(scale) -> str:
    if _is_number_scale(scale):
        return in_words(scale, _shown)
    return _first(scale.final_limits)


def _seen(scale, outside: pd.Series) -> str:
    """Where the bars are, in the numbers of the table: the user can write limits that hold them."""
    if not _is_number_scale(scale):
        return _first(dict.fromkeys(outside))
    values = _numbers(outside)
    values = values[np.isfinite(values)]
    low, high = (_shown(end) for end in scale.inverse(np.asarray([values.min(), values.max()])))
    return f"at {low}" if low == high else f"from {low} to {high}"


def _first(values, most: int = 5) -> str:
    values = [f"'{value}'" for value in values]
    return ", ".join(values[:most]) + (f" and {len(values) - most:,} more" if len(values) > most else "")
