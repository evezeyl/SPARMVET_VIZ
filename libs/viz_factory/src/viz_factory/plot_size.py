# engine: python-plotnine (counts what a plotnine plot would make before plotnine makes it; reads its statistics, scales and geoms)
"""A plot that would fill the memory or never end is refused and named before its numbers are made.

# @deps
# provides: class:GuardedPlot, class:TooBig, class:Kind, constant:KINDS
# consumes: libs/viz_factory/src/viz_factory/errors.py (Refused), libs/viz_factory/src/viz_factory/false_plot.py (Watch), libs/viz_factory/src/viz_factory/axis_limits.py, libs/viz_factory/src/viz_factory/kept_colours.py (keep_in_build), plotnine, mizani
# consumed_by: libs/viz_factory/src/viz_factory/checked_plot.py
# doc: .claude/design/current_limits.md, .claude/rules/rules_viz_factory.md
# @end_deps

Some layers make their numbers from a width or a step and not from the rows of the table: 150 rows between 0 and 1 and one wrong value
of 100,000,000 are more than 500 million bins, with no width written at all. The memory cannot be asked for and given back: the system stops
the app, and no message can be given afterwards; or the draw goes on for hours. So the count is computed first, from the values of the
layer as plotnine will see them (after the transformation of the axis, panel by panel), and a plot above the limit of its kind (`KINDS`)
is refused with one line. No value is dropped and no width is chosen for the user.

Where it looks (plotnine's own code runs in between and is not copied; a count that plotnine alone knows is an upper bound):

- before the statistics are computed (`_GuardedLayers`): bins in one and in two directions, and the rows of one group of a density or of a curved trend line;
- when the breaks of a date axis or legend are asked for (`_CountedDates`);
- after the build and before the draw: the grid of a raster.

What plotnine refuses itself (a width of zero, a text where a number belongs) is left to plotnine: nothing is counted there. A number
that only somebody who writes it on purpose can make absurd (`n` of a density, `levels`, `nbin` ...) is not judged: `current_limits.md`.
"""
from __future__ import annotations

import copy
import math
import warnings
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Iterator, Mapping, NamedTuple, Optional

import numpy as np
import pandas as pd
from mizani.breaks import breaks_date_width
from plotnine import ggplot
from plotnine.layer import Layers
from utils.component_names import scale_aesthetic
from utils.size_limits import DEFAULT_TREND_LINE_ROWS

from viz_factory.kept_colours import keep_in_build
from viz_factory.axis_limits import let_free_ends_follow, on_limit_if_rounding, pieces_of_a_stack
from viz_factory.errors import Refused
from viz_factory.false_plot import Watch, refuse_too_few_for_loess, weigh_the_trend_line


@dataclass(frozen=True)
class Kind:
    """The most of one kind of thing that the app makes for a plot. `added_up`: all groups, panels and layers are held or worked through together; otherwise
    each one is made and given back before the next, and the largest counts.
    `setting`: the key of the deployment file that changes it (`app/modules/plot_limits.py`), for a limit that depends on the computer; None: it is fixed here."""
    most: int
    added_up: bool
    setting: Optional[str] = None


# PROVISIONAL limits, written here only. Measured 2026-12-24 for one plot of 150 rows, on a busy machine; the app before the draw holds 0.2 GB. The reason
# is the memory where it grows, and the time where the memory does not: a draw above the limit takes more than a few minutes, and nobody can use the app meanwhile.
# Every limit is a key of `plot_limits` in the deployment file (`setting`). One plot AT its limit, measured 2026-12-25 (peak of the whole process): at most 1.7 GB
# (axis breaks); the slowest is bins in all, 9 minutes.
KINDS = {
    # 4 million cells 0.5 GB, 10 million 0.9 GB, 20 million 1.5 GB, 50 million more than 3 GB; a picture of 8 by 5 inches at 300 dpi has 3.6 million points.
    "raster cells": Kind(10_000_000, added_up=True, setting="raster_cells"),
    # The bins of one group along one axis, a bar or a point of the line for each: 1,000 bins 3 s, 10,000 bins 18 to 34 s, 29,500 bins 0.55 GB in 115 s,
    # 59,000 bins 0.84 GB in 265 s, a thousand million killed at 2 GB. A picture is at most 2,400 points wide (8 inches at 300 dpi).
    "bins": Kind(50_000, added_up=False, setting="bins"),
    # The same over all groups, panels and layers. Many small groups are quicker: 1,000 groups of 30 bins 26 s.
    "bins in all": Kind(200_000, added_up=True, setting="bins_in_all"),
    # Bins that only sort the rows, nothing is drawn for an empty one: 10 million 0.6 GB in 1 s, 1,000 million killed at 2 GB.
    "sorting bins": Kind(20_000_000, added_up=False, setting="sorting_bins"),
    # Cells of bins in two directions, worked through one by one: 90,000 cells 7 s, a million more than 60 s.
    "grid cells": Kind(2_000_000, added_up=True, setting="grid_cells"),
    # Breaks of a date axis or legend, a line and a label for each: 370 breaks 7 s, 1,800 breaks 23 s, 3,650 breaks (one a day for ten years) 0.6 GB in 49 s.
    "axis breaks": Kind(10_000, added_up=False, setting="axis_breaks"),
    # Rows of one group of a density or violin: statsmodels holds every row times every point of the curve (1,024), and gives it back before the next group.
    # 40,000 rows 1.2 GB, 50,000 rows 1.5 GB (10 groups of them 1.6 GB; with `n: 2048` 2.7 GB), 100,000 rows killed at 2 GB. Eve's number (item 429).
    "density rows": Kind(50_000, added_up=False, setting="density_rows"),
    # Rows of one group of a curved trend line (loess, lowess): the curve is fitted again at every row, so the time grows with the square of the rows.
    # loess 10,000 rows 15 s, 30,000 more than 45 s; lowess 10,000 rows 16 s, 50,000 more than 45 s. Eve's number (item 572).
    "trend rows": Kind(DEFAULT_TREND_LINE_ROWS, added_up=False, setting="trend_line_rows"),
}


class TooBig(Refused):
    """A plot needs more of one kind of thing than the app makes."""


class Need(NamedTuple):
    """What one group, panel or layer needs. The line reads: `subject` `count` `unit` ..., and the app makes at most ...: `why()`. Fix: `fix`."""
    kind: str
    count: float
    unit: str
    why: Callable[[], str]   # asked only for a plot that is refused
    fix: str
    subject: str | Callable[[], str] = "it needs"   # a function: asked only for a plot that is refused
    part: str = "panels and layers"


# PROVISIONAL words
_WHO_CHANGES_IT = ". Whoever set up the app can change the limit: `plot_limits.{}` in the deployment file"


def in_words(count: float) -> str:
    return f"{math.ceil(count):,}" if count < 10 ** 12 else "more than a million million"


def refuse_too_big(needs: list, asked_by: Callable[[str, dict], bool] = lambda name, params: False, limits: Optional[Mapping[str, int]] = None) -> None:
    """`needs`: (index of the layer or None, Need) of all layers. The one that needs the most is named. `limits`: what the deployment changes in `KINDS`."""
    for kind in dict.fromkeys(need.kind for _, need in needs):
        mine = [(index, need) for index, need in needs if need.kind == kind]
        index, worst = max(mine, key=lambda one: one[1].count)
        limit = KINDS[kind]
        most = (limits or {}).get(kind, limit.most)
        total = sum(need.count for _, need in mine) if limit.added_up else worst.count
        if total > most:
            parts = f" in the largest of {len(mine)} {worst.part}, {in_words(total)} in all" if limit.added_up and len(mine) > 1 else ""
            subject = worst.subject if isinstance(worst.subject, str) else worst.subject()
            raise TooBig(f"{subject} {in_words(worst.count)} {worst.unit}{parts}, and the app draws at most {in_words(most)}: {worst.why()}",
                         worst.fix + (_WHO_CHANGES_IT.format(limit.setting) if limit.setting else ""), layer_index=index, asked_by=asked_by)


# --- before the statistics: bins, in one and in two directions ---------------------------------------------------------
class _Panel(NamedTuple):
    lay: object
    stat: object    # a copy of the layer's statistic, its parameters completed by plotnine (`setup_params`)
    scales: object  # the x and y scales of the panel, trained: the axis after its transformation
    data: object    # the rows of the panel
    named: list     # the facet values of the panel

    def rows(self, at_least: int = 1):
        """The number of rows of each group that has enough of them for this statistic (plotnine leaves the others out)."""
        sizes = self.data.groupby("group", observed=True).size()
        return sizes[sizes >= at_least]

    def axis(self, name: str) -> str:
        return axis_of(self.lay, name)

    def written(self, name: str) -> bool:
        """The recipe writes this parameter, with another value than plotnine's own."""
        return self.lay.stat.params.get(name) != self.stat.DEFAULT_PARAMS.get(name)


def axis_of(lay, name: str) -> str:
    mapped = lay.mapping.get(name)
    return f"{name} ('{mapped}')" if isinstance(mapped, str) else name


def _number(value) -> Optional[float]:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _span(scale) -> Optional[float]:
    return None if scale.is_empty() else _number(np.ptp([_number(end) or 0.0 for end in scale.dimension()]))


def _slots(span: Optional[float], width, number) -> Optional[float]:
    """The most bins that `width`, or else `number`, can make over `span`: plotnine adds at most a half bin at each end and one more edge. None: nothing to count."""
    width, number = _number(width), _number(number)
    if width is not None:
        return span / width + 3 if span is not None and width > 0 else None
    return number + 2 if number is not None else None


def _in_figures(value) -> str:
    return f"{value:,.10g}" if isinstance(value, (int, float)) else str(value)


def _from_to(panel: _Panel, name: str) -> str:
    """The smallest and the largest value of the column, as the table holds them (before the transformation of the axis)."""
    values = panel.lay.data[name]
    low, high = (_in_figures(value) for value in getattr(panel.scales, name).inverse([float(values.min()), float(values.max())]))
    return f"the values of {panel.axis(name)} go from {low} to {high}"


# PROVISIONAL words; true whether the cause is in the data or in a limit of the recipe: the code does not tell them apart
_ONE_FAR = "One value that lies far from the others, or a limit written in the recipe (`limits` of a scale, `expand_limits`), is enough to cause this"


def _why_bins(panel: _Panel, name: str, width, number, span) -> str:
    if _number(width) is None and panel.written("bins"):
        return f"the recipe asks for {_number(number):,.0f} bins along {panel.axis(name)}"
    each = f"each bin is {_number(width):g} wide" if _number(width) is not None else "no width is written, so plotnine takes one from the middle half of the values, which lie close together"
    return f"{_from_to(panel, name)}, the axis is {span:,.10g} long, and {each}. {_ONE_FAR}"


_FIX_BINS = "look at the smallest and the largest value and at any limit in the recipe (is one of them wrong, or a code for a missing value?), or write `bins` (for example 30) or a larger `binwidth` in this layer"


def _bins(panel: _Panel, name: str = "x", kind: str = "bins") -> Iterator[Need]:
    params = panel.stat.params
    if params.get("breaks") is not None:
        return   # as many as the recipe writes
    span = _span(getattr(panel.scales, name))
    slots, groups = _slots(span, params["binwidth"], params["bins"]), len(panel.rows())
    if slots is None:
        return
    yield Need(kind, slots, "bins", lambda: _why_bins(panel, name, params["binwidth"], params["bins"], span), _FIX_BINS)
    if kind == "bins":
        yield Need("bins in all", slots * groups, "bins", lambda: f"{slots:,.0f} for each group, {groups:,} groups here", "write fewer `bins`, or map fewer groups or panels")


def _dot_bins(panel: _Panel) -> Iterator[Need]:
    if panel.stat.params["method"] == "histodot":   # the other method makes a bin only where there is a dot
        yield from _bins(panel, panel.stat.params["binaxis"])


def _cells_of_bins(panel: _Panel) -> Iterator[Need]:
    from plotnine.scales.scale_discrete import scale_discrete
    params, sides, wide = panel.stat.params, {}, []
    for name in ("x", "y"):
        scale, breaks, width, number = getattr(panel.scales, name), *(getattr(params[key], name) for key in ("breaks", "binwidth", "bins"))
        span = _span(scale)
        if isinstance(scale, scale_discrete):
            sides[name] = span
        elif breaks is not None:
            sides[name] = len(breaks)
        else:
            sides[name] = _slots(span, width, number)
            wide += [name] if _number(width) is not None else []
        if sides[name] is None:
            return
    groups = len(panel.rows())

    def why() -> str:
        many = f", for each of the {groups:,} groups" if groups > 1 else ""
        values = "".join(f"; {_from_to(panel, name)}" for name in wide) + (f". {_ONE_FAR}" if wide else "")
        return " and ".join(f"{in_words(side)} along {panel.axis(name)}" for name, side in sides.items()) + many + values
    yield Need("grid cells", sides["x"] * sides["y"] * groups, "cells", why,
               ("look at the smallest and the largest value and at any limit in the recipe, or " if wide else "") + "write fewer `bins` or a larger `binwidth` in this layer (one number, or one for x and one for y)")


def _group_in_words(panel: _Panel, group) -> str:
    """Which group it is, by its place on the x axis, its colour and its panel, as far as they are names."""
    from plotnine.scales.scale_discrete import scale_discrete
    first, names = panel.data[panel.data["group"] == group].iloc[0], []
    if isinstance(panel.scales.x, scale_discrete) and "x" in panel.lay.mapping:
        names.append(panel.scales.x.final_limits[int(first["x"]) - 1])
    names += [first[ae] for ae in ("color", "fill", "linetype") if ae in panel.lay.mapping and (isinstance(first.get(ae), str) or pd.isna(first.get(ae)))]
    words = dict.fromkeys("no value" if pd.isna(name) else repr(str(name)) for name in [*names, *panel.named])
    return "the largest group" + (f" ({', '.join(words)})" if words else "")


def _density(panel: _Panel, value: str = "x") -> Iterator[Need]:
    rows = panel.data.dropna(subset=[ae for ae in ("x", value) if ae in panel.data]).groupby("group", observed=True).size()
    if not len(rows):
        return
    yield Need("density rows", int(rows.max()), "rows to calculate a density from",
               lambda: "every row is held in the memory with every point of the curve, for one group at a time",
               "draw a histogram (plotnine_geom_histogram), a frequency line (plotnine_geom_freqpoly) or a boxplot (plotnine_geom_boxplot), which read each row once",
               subject=lambda: f"{_group_in_words(panel, rows.idxmax())} has")


def _violin(panel: _Panel) -> Iterator[Need]:
    yield from _density(panel, "y")


def _sina(panel: _Panel) -> Iterator[Need]:
    yield from _bins(panel, "y", kind="sorting bins")
    if panel.stat.params["method"] == "density":
        yield from _density(panel, "y")


def _trend_line(panel: _Panel) -> Iterator[Need]:
    method = panel.stat.params["method"]   # `auto` is replaced by plotnine here already
    if method not in ("loess", "lowess"):
        return
    rows = panel.data.dropna(subset=[ae for ae in ("x", "y") if ae in panel.data]).groupby("group", observed=True).size()
    if not len(rows):
        return
    yield Need("trend rows", int(rows.max()), "rows for a curved trend line",   # PROVISIONAL words
               lambda: f"a {method} line is fitted again at every row, so the time grows with the square of the rows and nobody can use the app meanwhile",
               "draw a straight line (`method: lm` in this layer), which reads each row once, or make one row for many in the recipe before the plot (for example one mean for each day)",
               subject=lambda: f"{_group_in_words(panel, rows.idxmax())} has")


def _summary_bins(panel: _Panel) -> Iterator[Need]:
    yield from _bins(panel, kind="sorting bins")


def _counters() -> list:
    import plotnine as p9
    return [(p9.stat_bin, _bins), (p9.stat_bindot, _dot_bins), (p9.stat_sina, _sina), (p9.stat_summary_bin, _summary_bins), (p9.stat_bin_2d, _cells_of_bins),
            (p9.stat_ydensity, _violin), (p9.stat_density, _density), (p9.stat_smooth, _trend_line)]   # a violin is a density of plotnine's too: it comes first


def _statistic_needs(lay, layout) -> Iterator[Need]:
    if not len(lay.data):
        return
    stat = copy.deepcopy(lay.stat)
    counter = next((counter for kind, counter in _counters() if isinstance(stat, kind)), None)
    if counter is None:
        return
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # plotnine says it again when it computes
        try:
            stat.setup_params(lay.data)
        except Exception:
            return   # plotnine refuses these parameters itself, in the next step, and that error is explained as every other
        if not stat.REQUIRED_AES <= set(lay.data.columns):
            return   # the same
        facets = layout.layout.set_index("PANEL").drop(columns=["ROW", "COL", "SCALE_X", "SCALE_Y", "AXIS_X", "AXIS_Y"], errors="ignore")
        for panel, data in lay.data.groupby("PANEL", observed=True):
            yield from counter(_Panel(lay, stat, layout.get_scales(panel), data, list(facets.loc[panel])))


class _GuardedLayers(Layers):
    """The layers of a plot, counted just before plotnine computes their statistics: the values are on the axes then, and no bin exists yet."""

    def __init__(self, layers=(), limits=None):
        super().__init__(layers)
        self.limits = limits

    def compute_statistic(self, layout):
        refuse_too_big([(index, need) for index, lay in enumerate(self) for need in _statistic_needs(lay, layout)], limits=self.limits)
        for index, lay in enumerate(self):
            weigh_the_trend_line(lay)
            refuse_too_few_for_loess(lay, index)
        super().compute_statistic(layout)


class _WatchedLayers(_GuardedLayers):
    """Watched between the steps of plotnine's build as well, for a plot that would show something false (`false_plot.py`)."""

    def __init__(self, layers=(), limits=None, plot=None):
        super().__init__(layers, limits)
        self.watch, self.plot = Watch(getattr(plot, "coordinates", None)), plot

    def transform(self, scales):
        self.watch.transform(self, scales, lambda: super(_WatchedLayers, self).transform(scales))
        on_limit_if_rounding(self, scales, [1] * len(self))   # before plotnine takes away what is past a limit

    def map_statistic(self, plot):
        super().map_statistic(plot)
        self.watch.computed(self, plot.scales)

    def map(self, scales):
        keep_in_build(self.plot, scales)   # the audited figure keeps the colours of the original (item 690)
        super().map(scales)

    def compute_position(self, layout):
        self.watch.stacked(self, self.plot.scales)
        pieces = [pieces_of_a_stack(lay) for lay in self]
        super().compute_position(layout)
        on_limit_if_rounding(self, self.plot.scales, pieces)
        self.watch.edges(self)

    def compute_statistic(self, layout):
        self.watch.ignored_weight(self)   # before the statistic: it replaces the word `auto` by the method it chose
        self.watch.cut_before_the_statistic(self, layout)
        super().compute_statistic(layout)


# --- after the build, before the draw: the grid of a raster -------------------------------------------------------------
def _raster_needs(built) -> list:
    """geom_raster makes one cell for every smallest step between two values of x, times the same for y, however few rows there are: 150 rows with 2 decimals
    can ask for 97 million cells. The pictures of all panels are held at the same time."""
    from plotnine import geom_raster
    from plotnine.coords import coord_cartesian
    if not isinstance(built.coordinates, coord_cartesian):
        return []   # plotnine refuses a raster there itself, before it makes the grid
    return [(index, Need("raster cells", columns * rows, "cells",
                         lambda columns=columns, rows=rows, lay=lay: f"it has one cell for every smallest step between two values, {in_words(columns)} along {axis_of(lay, 'x')} and {in_words(rows)} along {axis_of(lay, 'y')}",
                         "round the values in the recipe to an even grid (rows that fall in one cell hide each other), or use plotnine_geom_tile with a "
                         "written width and height: it draws every row and needs no grid", subject="the raster needs", part="grids"))
            for index, lay in enumerate(built.layers) if isinstance(lay.geom, geom_raster) for columns, rows in raster_grids(lay, built)]


def raster_grids(lay, built) -> Iterator[tuple]:
    """(columns, rows) of the grid of each panel, by the rule of `geom_raster.draw_panel`."""
    from plotnine._utils import resolution
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # the draw tells about the rows that are left out
        data = lay.geom.handle_na(lay.data.copy())
    for panel, part in data.groupby("PANEL", observed=True):
        part = built.coordinates.transform(part.copy(), built.layout.panel_params[int(panel) - 1])
        steps = []
        for name in ("x", "y"):
            values = part[name].to_numpy().astype(float)
            steps.append((values.max() - values.min()) / resolution(values, False))
        if np.isfinite(steps).all():   # a panel without a finite range has no grid: the draw says what is wrong with it
            columns, rows = (int(step) + 1 for step in steps)
            yield columns, rows


# --- the breaks of a date axis or legend ----------------------------------------------------------------------------------
def _without_zone(limit):
    """A time with a zone as the same moment in UTC without one: numpy holds no zone and warns when it is given one."""
    if isinstance(limit, datetime) and limit.tzinfo is not None:
        return limit.astimezone(timezone.utc).replace(tzinfo=None)
    return limit


class _CountedDates(breaks_date_width):
    """`date_breaks: 1 second` over ten years: plotnine makes the list of all dates before it drops one. Counted when plotnine asks, with the limits it asks for."""
    limits: Optional[Mapping[str, int]] = None   # of `refuse_too_big`; `ends` below are the ends of the axis

    def __call__(self, ends):
        from mizani._datetime.utils import as_datetime, as_relativedelta
        start = datetime(2000, 1, 1)
        try:
            low, high = as_datetime([np.datetime64(_without_zone(end)).astype("datetime64[us]").astype(datetime) for end in ends])
            step, span = (start + as_relativedelta(self.width) - start).total_seconds(), (high - low).total_seconds()
        except (TypeError, ValueError, AttributeError, OverflowError):   # no dates, or no width that mizani reads: it says so itself
            step, span = 0, 0
        if step > 0:
            refuse_too_big([(None, Need("axis breaks", span / step + 2, "breaks", lambda: f"one break every {self.width} from {low:%Y-%m-%d} to {high:%Y-%m-%d}",
                                        f"write a larger step in `{self.key}`, and look at the first and the last date", subject=f"the scale of {self.aesthetic} needs"))],
                           lambda name, params: scale_aesthetic(name) == self.aesthetic, self.limits)
        return super().__call__(ends)


def _count_the_dates(plot) -> None:
    for scale in plot.scales:
        for part, key in (("breaks", "date_breaks"), ("minor_breaks", "date_minor_breaks")):
            written = getattr(scale, part, None)
            if type(written) is breaks_date_width:
                counted = _CountedDates(written.width, written.offset)
                counted.aesthetic, counted.key, counted.limits = scale.aesthetics[0], key, plot.plot_limits
                setattr(scale, part, counted)


# --- the plot itself --------------------------------------------------------------------------------------------------------
class GuardedPlot(ggplot):
    """A ggplot that is counted while plotnine builds and draws it, and refused when it is too big or would show something false.
    `plot_limits`: {kind of `KINDS`: number}, the limits that the deployment changes; the app hands them in, this library reads no file (ADR-011)."""

    plot_limits: Optional[Mapping[str, int]] = None
    refuse_false = True   # False on the copy that `rows_not_drawn` builds: it counts what such a plot loses, and shows no picture

    def _build(self):
        _count_the_dates(self)
        let_free_ends_follow(self)
        if self.refuse_false:
            Watch.written_ends(self.scales)
        self.layers = _WatchedLayers(self.layers, self.plot_limits, self) if self.refuse_false else _GuardedLayers(self.layers, self.plot_limits)
        super()._build()
        if self.refuse_false:
            self.layers.watch.cut_after_the_statistic(self.layers, self.layout)
            self.layers.watch.coordinates(self)
            self.layers.watch.widths(self.layers, self.data, self.scales)
        refuse_too_big(_raster_needs(self), limits=self.plot_limits)
