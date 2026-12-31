# engine: python-plotnine (counts the rows of the table that a plotnine plot does not draw, by watching the build of a copy)
"""Which rows of its table a plot does not draw, and at which moment each one was lost (PLOT-ROWS-NOT-DRAWN, slice S1).

# @deps
# provides: function:rows_not_drawn, function:nothing_can_be_lost, class:PlotCount, class:LayerCount, class:Loss, class:MarksLost
# consumes: plotnine, pandas, numpy, matplotlib, libs/viz_factory/src/viz_factory/checked_plot.py
# consumed_by: app/shared/plot_rows_line.py, libs/viz_factory/tests/test_rows_not_drawn_vanished_groups.py, libs/viz_factory/tests/test_rows_not_drawn.py, libs/viz_factory/tests/test_rows_not_drawn_components.py, libs/viz_factory/tests/test_rows_not_drawn_short_way.py
# doc: .claude/design/current_limits.md, .claude/knowledge/decision_ledger.md (D-1508 to D-1513, D-1886)
# @end_deps

plotnine's own warnings are no count: they say nothing for a gap in a line, count the copies of a facet margin, count
bars as if they were rows, and add up a missing value and a value outside the limits. So the count is read where the
truth is: in plotnine's own build. `rows_not_drawn` copies the plot, gives every row of the table a number that travels
through the build of the copy, and looks at each stage which numbers are gone. The plot itself is never built, changed
or drawn here; the hooks sit on the objects of the copy, never on plotnine's classes.
They hang on plotnine's internals (`ggplot._build` and the methods of a layer, a statistic and the layout): when an upgrade
changes one, the test that compares the watched build with plotnine's own fails, and a step that the build passes by, or
takes in another order, gives no count (`_STEPS`). Nothing shows the count yet (slices S2 to S6).

What a caller gets (`PlotCount`), layer by layer, and what is kept apart because it is not the same thing:

- `losses`: rows that are not drawn (or not used by a statistic), each row once, with its cause. The rows of all causes
  are disjoint, so the numbers of a sentence always add up.
- `marks_lost`: marks a statistic made (bars, bins) that are not drawn. A mark stands for several rows, so it is no row.
- `at_edge`: rows that ARE drawn although the axis has no place for their value (0 on a log axis, an infinite value).
- `hidden_by_zoom`: rows that exist in the picture but lie outside the part shown (`coord_cartesian` with limits).
- `partly`: rows with one of two marks missing (a rug tick on one side).
- `unheld`: rows with a value that an axis has no place for (0 or a negative value on a log axis, an infinite value). A plot
  with such a row is refused (`false_plot.py`); these rows are the ones to take out. They can also stand in `losses` or `at_edge`.
- `broken`: lost rows at which a drawn line, step, path or band really has a gap. `across`: lost rows that a shape is drawn
  straight across. Both are read from the order in which the geom draws: a row without a place along the line, or at an end of
  a line, is in neither.
- `without_band`: the groups whose trend line is drawn without the confidence band that was asked for (too few rows for one).

"Drawn" means that the row has a mark, or a part in one, inside the panel. A mark that no eye can find is still drawn: one
under another mark, one the author made invisible (`alpha: 0`, `size: 0`), a bar of height 0 or a rectangle of no width. The
one exception (D-1886): a mark that has no paint at all because its row has no value in the colour or fill column, and the
scale gives such a value none (`na_value: none` or a transparent colour), is not drawn. A word, a label and a raster tile
are no such mark: plotnine draws them black, so their rows are on the figure.

Ask for the count BEFORE the plot is drawn, for every plot: a draw uses up random numbers, and some statistics write their
own settings over the author's while they are drawn, so that the same plot cannot be built a second time.

How the last four are told to the user is not decided (current_limits.md), so they are never added to the losses.

A count that cannot be trusted is not given: an unknown geom, statistic, position or coordinate system, or a build that
fails, gives `known = False` with the reason in `why_unknown`, never a number and never silence. Its `layers` then hold nothing but
`unheld`, and only where there are such rows: they are read before any statistic works, so they are known when a statistic fails
on the very value the figure is refused for (a histogram with an infinite value), and for a plot that is not counted at all (a dot plot).
"""
from __future__ import annotations

import copy
import logging
import types
import warnings
from dataclasses import dataclass, field, replace
from typing import Optional

import numpy as np
import pandas as pd
from matplotlib.colors import to_rgba

logger = logging.getLogger(__name__)

ROW = "spv_row_number"      # the number of the row (or of the mark, after a statistic that traces rows)
SOURCE = "spv_source_group"  # which group of rows a computed mark came from
HELD = "spv_holds_rows"      # does a computed bin hold any row (a bin of rows with weight 0 does, its count does not tell)

# The causes. One row has one cause: the first thing that happened to it.
NO_VALUE = "no_value"            # the cell is empty (null or NaN)
INFINITE = "infinite"            # the cell holds an infinite value and the statistic leaves it out
AXIS = "axis_cannot_show"        # the transformation of the axis has no place for the value (negative on a log axis)
LIMITS = "outside_limits"        # the author wrote limits and the value is outside them
NOT_IN_SCALE = "not_in_scale"    # a shape, size or similar scale gives nothing for the value
OUTSIDE_BINS = "outside_bins"    # the author wrote `breaks` or `clip` and the statistic leaves the value out
ONE_VALUE = "one_value_in_group"  # no shape for a group with one value: the statistic gives none, or its line has no length
EMPTY_PANEL = "empty_panel"      # the panel has no finite range: nothing in it is drawn
ALONE = "alone_between_gaps"     # the value is there, but a line needs two neighbours
NO_COLOUR = "no_value_no_colour"  # no value in the colour or fill column, and the scale paints nothing for it: the mark is not seen
OTHER = "other"                  # lost, and none of the causes above is proven
_ORDER = (NO_VALUE, NO_COLOUR, INFINITE, AXIS, LIMITS, NOT_IN_SCALE, OUTSIDE_BINS, ONE_VALUE, EMPTY_PANEL, ALONE, OTHER)
_CODE = {name: number for number, name in enumerate(_ORDER, start=1)}

# What a lost row means for the layer.
ROWS = "rows"          # the row has no mark
GAP = "gap"            # a line, step, ribbon or polygon is broken there
ACROSS = "across"      # an area is drawn straight across it
NOT_USED = "not_used"  # a statistic is calculated without it


@dataclass(frozen=True)
class Loss:
    """Rows lost for one cause. `rows` are positions (from 0) in the table the plot is drawn from, after its filters."""
    cause: str
    aesthetics: tuple[str, ...]   # what had no usable value, for example ("y",); "facet" for a column that chooses the panel
    columns: tuple[str, ...]      # the column (or formula) mapped to it, in the same order
    rows: tuple[int, ...]


@dataclass(frozen=True)
class MarksLost:
    """Marks made by a statistic that are not drawn. `rows` is None when the rows behind them are not known."""
    cause: str
    aesthetics: tuple[str, ...]
    marks: int
    rows: Optional[tuple[int, ...]]
    columns: tuple[str, ...] = ()   # the columns mapped to `aesthetics`, for the cause NO_COLOUR


@dataclass(frozen=True)
class Unheld:
    """Rows whose value in one column the axis has no place for. `trans` is the name of the transformation of that axis."""
    column: str
    trans: str
    rows: tuple[int, ...]


@dataclass(frozen=True)
class LayerCount:
    number: Optional[int]     # the number of the layer in the recipe's `layers:`, or None when it is not known
    component: str            # the registered name, or the plotnine name when the plot was not made by the factory
    geom: str
    stat: str
    na_rm: bool
    kind: str
    losses: tuple[Loss, ...] = ()
    marks: Optional[int] = None          # how many marks the statistic made (None: every row is its own mark)
    marks_are_curve_points: bool = False  # the marks are the points of one curve, not things a reader can count
    marks_lost: tuple[MarksLost, ...] = ()
    at_edge: tuple[Loss, ...] = ()
    hidden_by_zoom: tuple[int, ...] = ()
    partly: tuple[Loss, ...] = ()
    without_band: tuple[tuple[int, ...], ...] = ()   # one group of rows each: the trend line is drawn, the band asked for is not
    unheld: tuple[Unheld, ...] = ()
    broken: tuple[int, ...] = ()         # lost rows at which the drawn line or band has a gap
    across: tuple[int, ...] = ()         # lost rows that the drawn line or area goes straight across
    # the values plotnine splits this layer into groups by, one line for each row (index: the position of the row); a column
    # for each discrete aesthetic, none when the layer is split by nothing
    split_by: Optional[pd.DataFrame] = field(default=None, compare=False, repr=False)

    @property
    def rows(self) -> tuple[int, ...]:
        """Every row of this layer that is not drawn, whatever the cause."""
        return tuple(sorted(row for loss in self.losses for row in loss.rows))


@dataclass(frozen=True)
class PlotCount:
    known: bool
    why_unknown: str = ""
    error_kind: str = ""   # the kind of an unforeseen error, for the run record only: no text of a report holds it
    rows: int = 0                          # M: the rows of the table the plot is drawn from
    layers: tuple[LayerCount, ...] = ()    # only the layers that draw rows of that table
    empty_panels: tuple[int, ...] = ()     # the numbers (from 1) of the panels that show nothing at all


class _CannotCount(Exception):
    """The count cannot be trusted; the text is the reason."""


# --- what was studied -------------------------------------------------------------------------------------------------
# How each geom turns the final data into marks (tests/test_rows_not_drawn_components.py judges each by its pictures). A geom that is not here has not been studied, so it is not counted.
_MARK, _PATH, _STEP, _RIBBON, _POLYGON, _RASTER, _RUG, _NOTHING = "mark", "path", "step", "ribbon", "polygon", "raster", "rug", "nothing"
GEOMS = {
    **dict.fromkeys(("geom_point", "geom_count", "geom_jitter", "geom_pointdensity", "geom_qq", "geom_sina", "geom_text",
                     "geom_label", "geom_bar", "geom_col", "geom_histogram", "geom_rect", "geom_tile", "geom_bin_2d",
                     "geom_segment", "geom_spoke", "geom_linerange", "geom_errorbar", "geom_errorbarh", "geom_crossbar",
                     "geom_pointrange", "geom_boxplot", "geom_dotplot", "geom_violin", "geom_hline", "geom_vline",
                     "geom_abline"), _MARK),
    **dict.fromkeys(("geom_path", "geom_line", "geom_density_2d", "geom_freqpoly", "geom_qq_line", "geom_quantile",
                     "geom_smooth"), _PATH),
    "geom_step": _STEP,
    **dict.fromkeys(("geom_ribbon", "geom_area", "geom_density"), _RIBBON),
    "geom_polygon": _POLYGON, "geom_raster": _RASTER, "geom_rug": _RUG,
    # these draw no row of the table: an empty layer that stretches the axes, and two decorations of the panel
    **dict.fromkeys(("geom_blank", "_geom_logticks", "_geom_stripes"), _NOTHING),
}
# A body with four sides: every side needs a place, and a body squeezed flat against the edge of the panel is not seen.
_RECTANGLES = {"geom_bar", "geom_col", "geom_histogram", "geom_rect", "geom_tile", "geom_bin_2d"}
# Drawn with a line only, and no line has an empty width. plotnine does not list `size` among what these cannot miss.
_LINES_ONLY = {"geom_linerange", "geom_errorbar", "geom_errorbarh", "geom_pointrange", "geom_rug", "geom_crossbar"}
_WORDS = {"geom_text", "geom_label"}
_CURVES = {"geom_violin"}   # one shape made of many computed points, like the paths and ribbons
# The statistics whose marks can be followed back to their rows one by one; the others make one shape out of many rows.
_TRACED = {"stat_identity", "stat_unique", "stat_sum", "stat_sina", "stat_pointdensity", "stat_qq"}
_ONE_FOR_ONE = {"stat_sina", "stat_pointdensity", "stat_qq"}
_BY_X = {"stat_count", "stat_summary"}   # one mark for each group and x
STATS = _TRACED | _BY_X | {
    "stat_bin", "stat_bin_2d", "stat_bindot", "stat_boxplot", "stat_density", "stat_density_2d", "stat_ecdf",
    "stat_ellipse", "stat_hull", "stat_qq_line", "stat_quantile", "stat_smooth", "stat_summary_bin", "stat_ydensity"}
# In the first ones an empty weight counts as 0, so the row is not used. In the others it spoils the whole group, or
# nothing at all, by the method chosen: that was not studied, so a layer with such a weight is not counted.
_EMPTY_WEIGHT_IS_ZERO = {"stat_count", "stat_bin", "stat_bin_2d", "stat_bindot"}
_EMPTY_WEIGHT_SPOILS = {"stat_boxplot", "stat_density", "stat_ydensity", "stat_smooth", "stat_quantile", "stat_sum"}
POSITIONS = {"position_identity", "position_stack", "position_fill", "position_dodge", "position_dodge2",
             "position_jitter", "position_jitterdodge", "position_nudge"}
COORDS = {"coord_cartesian", "coord_fixed", "coord_flip", "coord_trans"}
# These draw rows of the table outside the panel, where the page cuts them off, and how many depends on the size of the
# picture or on what no scale was told: no number can be right before the draw. A layer with data of its own is no matter.
_CUT_OFF = {
    "geom_dotplot": "a dot plot cuts off the stacks that are higher than its panel, and how high they are is known only in the picture",
    "geom_abline": "the axes are not made for the lines of a geom_abline, so a line of the table can lie outside the panel",
}
_JOINING = (_PATH, _STEP, _RIBBON)   # what is drawn from one row to the next; a polygon is a filled shape, not a line with gaps
_NOT_SEEN = 1e-6   # a line shorter than this share of the drawn axis, along x and along y, shows nothing: a hundredth of a pixel on a panel of 10,000
_NEAR = 0.01   # this near the edge (a share of the axis), a text that points outwards is cut off
_NOT_BY_GROUP = {"stat_unique", "stat_sum", "stat_summary"}   # they work on a whole panel; every other statistic group by group
# The steps of plotnine's build, for each layer. The cause of a loss is read from the step at which the value went, so a
# build that passes one by, repeats one or changes their order is not a build that was studied.
_STEPS = ("compute_aesthetics", "train_position", "map_position", "compute_statistic", "setup_data", "compute_position",
          "train_position", "map_position")
_FIXED_SUMMARIES = {"mean_cl_normal", "mean_sdl", "median_hilow", "mean_se"}   # the others draw random samples of the values

_X = ("x", "xmin", "xmax", "xend", "xintercept")
_Y = ("y", "ymin", "ymax", "yend", "yintercept", "lower", "middle", "upper")
_POSITION = frozenset(_X + _Y)
_FACET = "facet "   # with the name of its column: what gives a row its panel is no aesthetic, but it can be empty too
_STYLE = ("color", "fill", "shape", "size", "linetype", "alpha", "stroke")
_PAINTS = ("color", "fill")
# Drawn with the colour alone; what fills them is not painted.
_OUTLINE_ONLY = _LINES_ONLY - {"geom_crossbar", "geom_pointrange"} | {"geom_segment", "geom_spoke"}
# plotnine gives these an opacity of its own, which turns "no colour" into black: their mark is always on the page.
_BLACK_WITHOUT_PAINT = {"geom_text", "geom_label", "geom_raster"}
_POINTS = {"geom_point", "geom_count", "geom_jitter", "geom_pointdensity", "geom_qq", "geom_sina"}
_WATCHED = _POSITION | set(_STYLE) | {"label", "width", "height", "angle", "radius", "sample", "weight", "slope", "intercept"}
# Where a column that plotnine computes comes from, to name the column the author mapped.
_PARENTS = {"xmin": ("x", "width"), "xmax": ("x", "width"), "xend": ("x", "angle", "radius"), "ymin": ("y", "height"),
            "ymax": ("y", "height"), "yend": ("y", "angle", "radius"), "y": ("sample",), "x": ("sample",)}


def rows_not_drawn(plot) -> PlotCount:
    """Count, for each layer of `plot` (what `VizFactory.render` returned), the rows of its table that are not drawn.

    The count is about a plot that can be drawn. Whether it can is told by the draw itself: a plot that fails there shows its
    error in place of a picture, and no count belongs beside it."""
    rows = 0
    followed: list = []
    try:
        rows = len(plot.data) if plot.data is not None else 0
        _refuse_what_was_not_studied(plot)
        return _watch(plot, rows, followed)
    except _CannotCount as why:
        failed = PlotCount(known=False, why_unknown=str(why), rows=rows)
    except Exception as exc:   # any failure inside plotnine's internals: the honest answer is "not counted", with the reason
        logger.warning("the build of a plot could not be watched", exc_info=True)
        # The reason goes into an export: the kind of the error only, its text may hold a value of the data or a path.
        failed = PlotCount(known=False, why_unknown="the build of the plot could not be watched", rows=rows, error_kind=type(exc).__name__)
    return replace(failed, layers=_only_unheld(plot, rows, followed))


def _only_unheld(plot, total: int, followed: list) -> tuple:
    """For a plot that is not counted: its layers with `unheld` alone, or none when no row is of that kind. Where the plot was
    refused a count before its build, it is built here for this one reading."""
    if not followed:
        try:
            _watch(plot, total, followed)
        except Exception as error:   # the count is already refused with its reason; here only what was read before the failure is kept
            logger.debug("the build of a plot that is not counted stopped: %s", type(error).__name__)
    if not any(layer.unheld for layer in followed):
        return ()
    return tuple(LayerCount(number=layer.number, component=layer.component, geom=layer.geom, stat=layer.stat, kind=_kind(layer),
                            na_rm=bool(layer.lay.geom.params.get("na_rm", False)), unheld=layer.unheld) for layer in followed)


def _refuse_what_was_not_studied(plot) -> None:
    def need(kind: str, thing, known) -> None:
        name = type(thing).__name__
        if name not in known:
            raise _CannotCount(f"{name} is a {kind} whose lost rows this app has not studied")

    for lay in plot.layers:
        need("geom", lay.geom, GEOMS)
        if GEOMS[type(lay.geom).__name__] != _NOTHING:
            need("statistic", lay.stat, STATS)
            need("position", lay.position, POSITIONS)
            if lay._data is None:
                _refuse_what_the_panel_cuts(lay)
    need("coordinate system", plot.coordinates, COORDS)
    if hasattr(plot, "figure") and any(_rewritten_by_a_draw(lay.stat) for lay in plot.layers):
        raise _CannotCount("the draw wrote its own settings over the ones of the statistic, so the plot cannot be built again: "
                           "count it before drawing it")
    if hasattr(plot, "figure") and _limits_written(plot) and any(_moved_by_a_draw(lay) for lay in plot.layers):
        raise _CannotCount("the plot has randomly placed marks and limits, and it is already drawn: count it before drawing it")


def _refuse_what_the_panel_cuts(lay) -> None:
    geom, name = lay.geom, type(lay.geom).__name__
    if name in _CUT_OFF:
        raise _CannotCount(_CUT_OFF[name])
    if name == "geom_rug" and geom.params["length"] <= 0:
        raise _CannotCount("the ticks of a rug whose length is not above 0 are not inside the panel")
    if type(lay.stat).__name__ == "stat_sina" and type(lay.position).__name__ in ("position_jitter", "position_jitterdodge"):
        raise _CannotCount("the points of a sina are placed after the axes are made, so points that are shifted too can lie outside them")
    if name in _WORDS and geom.params["adjust_text"] is not None:
        raise _CannotCount("adjust_text moves the texts while they are drawn, and where they end is known only in the picture")


def _rewritten_by_a_draw(stat) -> bool:
    """Did a draw leave the settings of this statistic in a form that a second build cannot read?"""
    name, params = type(stat).__name__, stat.params
    if name == "stat_bin_2d":   # one value for both axes became a pair, and a pair is not read again
        return any(isinstance(params.get(key), types.SimpleNamespace) for key in ("bins", "breaks", "binwidth"))
    if name == "stat_quantile":   # what the formula may name was put there, and it cannot be copied
        return "eval_env" in params
    return name == "stat_sina" and isinstance(params.get("bins"), np.ndarray)   # a number of bins became their edges


def _moved_by_a_draw(lay) -> bool:
    """Would a second build put the marks of this layer elsewhere, because the draw used up a part of the random numbers?

    plotnine copies the generator of `position_jitter` for every build, so jittered points stay where they were."""
    stat, position = type(lay.stat).__name__, type(lay.position).__name__
    if position == "position_jitterdodge":
        return True
    if stat in ("stat_summary", "stat_summary_bin"):
        params = lay.stat.params
        own = any(params.get(name) for name in ("fun_y", "fun_ymin", "fun_ymax"))
        return not own and params.get("fun_data") not in _FIXED_SUMMARIES
    return position == "position_jitter" and not lay.position.params["random_state"]   # no seed: the generator all share


def _limits_written(plot) -> bool:
    return _zoom_written(plot) or any(getattr(scale, "limits", None) is not None for scale in plot.scales)


def _zoom_written(plot) -> bool:
    """Does the page show less than the axes hold: limits of the coordinate system, or an axis that is made shorter (`expand` below 0)?"""
    zoom = getattr(plot.coordinates, "limits", None)
    return (zoom is not None and (zoom.x is not None or zoom.y is not None)) or any(
        min(getattr(scale, "expand", None) or (0,)) < 0 for scale in plot.scales)


# --- the cause of a missing value, for every row and aesthetic --------------------------------------------------------
class _Blame:
    """For `size` rows (or marks) and every watched aesthetic: does it lack a value now, and what took the value first."""

    def __init__(self, size: int):
        self.size = size
        self.state: dict[str, np.ndarray] = {}   # 0 has a value, 1 missing, 2 infinite
        self.code: dict[str, np.ndarray] = {}    # the cause (a number of _CODE), 0 when it has a value
        self.lost = np.zeros(size, dtype=np.uint8)          # the cause of the loss of the row, 0 when none was seen
        self.lost_by: list[Optional[tuple]] = []            # the aesthetics of a loss, by index
        self.lost_index = np.zeros(size, dtype=np.int32)    # index in lost_by

    def update(self, ids: np.ndarray, frame: pd.DataFrame, cause: str, infinite: str = AXIS,
               outside: Optional[dict] = None, inherit: bool = False) -> None:
        """Look at `frame` (line i belongs to id `ids[i]`): a value that is missing for the first time is due to `cause`."""
        for name in _WATCHED.intersection(frame.columns):
            state = _state_of(frame[name])
            if name not in self.state:
                if not state.any():
                    continue
                self.state[name] = np.zeros(self.size, dtype=np.uint8)
                self.code[name] = np.zeros(self.size, dtype=np.uint8)
            codes = self.code[name]
            old = codes[ids]
            new = np.where(state == 2, _CODE[infinite], _CODE[cause]).astype(np.uint8)
            if outside is not None and name in _POSITION:
                new = np.where(outside.get(name, np.zeros(len(ids), dtype=bool)), _CODE[LIMITS], _CODE[OTHER]).astype(np.uint8)
            if inherit:
                for parent in reversed(_PARENTS.get(name, ())):
                    if parent in self.code and name not in ("x", "y"):
                        of_parent = self.code[parent][ids]
                        new = np.where(of_parent > 0, of_parent, new)
            self.state[name][ids] = state
            codes[ids] = np.where(state == 0, 0, np.where(old > 0, old, new))

    def lose(self, ids: np.ndarray, needed: set, infinite_too: bool = False, otherwise: str = OTHER, by: tuple = ()) -> None:
        """The rows `ids` are gone. The cause is the first one among the needed aesthetics that lack a value; else `otherwise`, due to `by`."""
        ids = np.unique(ids)
        ids = ids[self.lost[ids] == 0]
        if not len(ids):
            return
        names = sorted(needed.intersection(self.state))
        table = np.zeros((len(names), len(ids)), dtype=np.uint8)
        for line, name in enumerate(names):
            state = self.state[name][ids]
            at_fault = (state == 1) | (infinite_too & (state == 2))
            table[line] = np.where(at_fault, self.code[name][ids], 0)
        none = np.iinfo(np.uint8).max
        first = np.where(table == 0, none, table).min(axis=0) if names else np.full(len(ids), none, dtype=np.uint8)
        for code in np.unique(first):
            chosen = first == code
            if code == none:
                self._note(ids[chosen], otherwise, by)
                continue
            blamed = (table[:, chosen] == code)
            patterns, which = np.unique(blamed, axis=1, return_inverse=True)
            which = np.asarray(which).reshape(-1)
            for number in range(patterns.shape[1]):
                at = tuple(name for name, on in zip(names, patterns[:, number]) if on)
                self._note(ids[chosen][which == number], _ORDER[code - 1], at)

    def _note(self, ids: np.ndarray, cause: str, aesthetics: tuple) -> None:
        self.lost[ids] = _CODE[cause]
        self.lost_index[ids] = len(self.lost_by)
        self.lost_by.append(aesthetics)

    def groups(self, ids: np.ndarray):
        """(cause, aesthetics, ids) of the rows `ids`, each row in exactly one group."""
        ids = np.unique(ids)
        unseen = ids[self.lost[ids] == 0]
        if len(unseen):
            self._note(unseen, OTHER, ())
        found: dict = {}
        for index in np.unique(self.lost_index[ids]):
            of_index = ids[self.lost_index[ids] == index]
            key = (_ORDER[self.lost[of_index[0]] - 1], self.lost_by[index])
            found.setdefault(key, []).append(of_index)
        for (cause, aesthetics), parts in sorted(found.items(), key=lambda item: (_CODE[item[0][0]], item[0][1])):
            yield cause, aesthetics, np.sort(np.concatenate(parts))


def _state_of(column: pd.Series) -> np.ndarray:
    state = column.isna().to_numpy(dtype=bool).astype(np.uint8)
    if column.dtype.kind == "f":
        state[np.isinf(column.to_numpy())] = 2
    elif column.dtype == object and len(column):
        state[[isinstance(value, float) and np.isinf(value) for value in column]] = 2
    return state


# --- the watched build ------------------------------------------------------------------------------------------------
@dataclass
class _Layer:
    """What is known about one layer of the copy while it is built."""
    lay: object
    index: int
    component: str          # the registered name of the component, and its number in the recipe
    number: Optional[int]
    draws: str
    geom: str
    stat: str
    blame: _Blame
    present: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))    # the rows the layer started with
    mark_blame: Optional[_Blame] = None
    # which rows are behind each traced mark: mark token_of[i] stands for row row_of[i]; None while a mark is a row
    token_of: Optional[np.ndarray] = None
    row_of: Optional[np.ndarray] = None
    links: list = field(default_factory=list)
    tokens: int = 0
    entered: list = field(default_factory=list)
    empty: list = field(default_factory=list)       # (rows, cause) of the groups the statistic gave nothing for
    sources: list = field(default_factory=list)     # the rows of each group that gave marks
    mark_source: Optional[np.ndarray] = None
    exact: Optional[pd.DataFrame] = None            # mark -> row, for the statistics with one mark for each x
    marks: Optional[np.ndarray] = None              # the marks a reader can see (an empty bin is none)
    broken: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))     # marks at which the drawn line has a gap
    bandless: list = field(default_factory=list)    # the rows of each group whose trend line got no band
    unheld: tuple = ()                              # `Unheld`, read after the axes transformed the values
    before_position: Optional[pd.DataFrame] = None  # for a layer that draws a line or a band: mark, panel, group and x before the geom and the position took rows away
    steps: list = field(default_factory=list)       # the steps of the build this layer went through
    split_by: Optional[pd.DataFrame] = None         # the values the rows are split into groups by
    by_group: bool = False                          # did the statistic work on a group of the panel it is at
    no_colour: dict = field(default_factory=dict)        # colour or fill -> which rows have no value there, before the scale
    mark_no_colour: dict = field(default_factory=dict)   # the same for the marks of a statistic

    @property
    def traced(self) -> bool:
        return self.stat in _TRACED

    @property
    def needed(self) -> set:
        geom = self.lay.geom
        more = {"xmin", "xmax", "ymin", "ymax"} if self.geom in _RECTANGLES else {"xend", "yend"} if self.geom == "geom_spoke" else set()
        if self.geom == "geom_violin":   # beside a violin of several x, plotnine gives the one of a single x no width
            more = {"xmin", "xmax"}
        return set(geom.REQUIRED_AES) | set(geom.NON_MISSING_AES) | more

    @property
    def stat_needs(self) -> set:
        # plotnine's list for stat_density_2d has only x. A y that the others do not ask for (a density under points) takes no row away
        more = {"y"} if self.stat == "stat_density_2d" else {"weight"} if self.stat in _EMPTY_WEIGHT_IS_ZERO else set()
        return set(self.lay.stat.REQUIRED_AES) | set(self.lay.stat.NON_MISSING_AES) | more

    def ids(self) -> np.ndarray:
        data = self.lay.data
        return data[ROW].to_numpy(dtype=int) if ROW in data else _no_ids(data, self.geom)

    def with_every_value(self, rows: np.ndarray) -> bool:
        """Is there a row that has every value the statistic needs? Then the statistic must have seen it."""
        lacks = self.blame.lost[rows] > 0   # a row without a panel never gets there
        for name in self.stat_needs.intersection(self.blame.state):
            lacks |= self.blame.state[name][rows] > 0
        return not lacks.all()

    def rows_of(self, tokens: np.ndarray) -> np.ndarray:
        if self.token_of is None:
            return np.unique(tokens)
        wanted = np.zeros(self.tokens, dtype=bool)
        wanted[tokens] = True
        return np.unique(self.row_of[wanted[self.token_of]])

    def look(self, cause: str, **kwargs) -> None:
        """Bring the blame up to date with the data of the layer as it is now."""
        data = self.lay.data
        ids = self.ids()
        if not len(ids):
            return
        if not self.traced and self.mark_blame is not None:
            self.mark_blame.update(ids, data, cause, **kwargs)
        elif self.token_of is None:
            self.blame.update(ids, data, cause, **kwargs)
        else:   # a mark that stands for several equal rows: each of them gets what the mark has
            line_of = np.full(self.tokens, -1, dtype=int)
            line_of[ids] = np.arange(len(ids))
            line = line_of[self.token_of]
            there = line >= 0
            frame = data[[name for name in data.columns if name in _WATCHED]].iloc[line[there]]
            outside = kwargs.pop("outside", None)
            if outside is not None:
                outside = {name: mask[line[there]] for name, mask in outside.items()}
            self.blame.update(self.row_of[there], frame, cause, outside=outside, **kwargs)

    def gone(self, before: np.ndarray) -> None:
        """The marks or rows of `before` that the data does not hold any more are lost, for want of what they needed."""
        missing = np.setdiff1d(before, self.ids())
        if len(missing):
            needed = self.needed | {"x", "y", "xmin", "xmax"}
            if self.traced:
                self.blame.lose(self.rows_of(missing), needed)
            else:
                self.mark_blame.lose(missing, needed)


def _no_ids(data: pd.DataFrame, geom: str) -> np.ndarray:
    if len(data):
        raise _CannotCount(f"the rows of the {geom} layer could not be followed through the build")
    return np.zeros(0, dtype=int)


def _copy_to_watch(plot):
    """A copy that shares nothing plotnine writes to while it builds."""
    from plotnine.facets.layout import Layout

    if ROW in plot.data.columns:
        raise _CannotCount(f"the table has a column named {ROW}")
    watched = copy.deepcopy(plot)
    watched._build_objs = types.SimpleNamespace()   # a deep copy of a ggplot shares this one with the original
    watched.layout = Layout()                       # a plot that was drawn keeps the trained axes of that draw
    watched.refuse_false = False                    # `plot_size.GuardedPlot`: what a plot loses can be asked of a plot that is refused for it
    if hasattr(watched, "_sparmvet"):
        watched._sparmvet = None                    # no message drawn in place of a failure: the failure must arrive here
    watched.data = plot.data.assign(**{ROW: np.arange(len(plot.data), dtype=float)})
    return watched


def _watch(plot, total: int, followed: list) -> PlotCount:
    """`followed` is filled with the layers of the copy, so that the caller still has what was read when the build fails."""
    names = _names_of_layers(plot)
    watched = _copy_to_watch(plot)
    for index, lay in enumerate(watched.layers):
        geom = type(lay.geom).__name__
        if lay._data is not None or GEOMS[geom] == _NOTHING:
            continue   # a layer with data of its own (a line at a height, an annotation) draws no row of the table
        lay.mapping[ROW] = ROW
        layer = _Layer(lay=lay, index=index, component=names[index][0], number=names[index][1], draws=GEOMS[geom], geom=geom, stat=type(lay.stat).__name__, blame=_Blame(total))
        _hook_layer(layer)
        followed.append(layer)
    _hook_layout(watched.layout, followed)

    random_state = np.random.get_state()   # a statistic without a seed of its own draws from the global generator
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")   # the real draw gives plotnine's warnings; twice would mislead
            watched._build()
            for layer in followed:
                _reached(layer, "end")
            empty_panels = _empty_panels(watched.layout)
            layers = tuple(_count_layer(layer, watched, empty_panels) for layer in followed)
    finally:
        np.random.set_state(random_state)
    return PlotCount(known=True, rows=total, layers=layers, empty_panels=tuple(sorted(empty_panels)))


def _reached(layer: _Layer, step: str) -> None:
    """The build is at `step` for this layer. A step that comes too early means that the one before it was not watched, and
    then a number would say "nothing lost" out of ignorance; the word "end" is what follows the last step."""
    expected = (*_STEPS, "end")[len(layer.steps)] if len(layer.steps) <= len(_STEPS) else "end"
    if step != expected:
        raise _CannotCount(f"plotnine's build is not the one that was studied: {expected} was expected and {step} was reached")
    layer.steps.append(step)


def _names_of_layers(plot) -> list:
    """(registered name, number in the recipe) of every plotnine layer; adding the steps one by one tells which made it."""
    fallback = [(type(lay.geom).__name__, None) for lay in plot.layers]
    context = getattr(plot, "_sparmvet", None)
    if context is None:
        return fallback
    names = []
    made = context.build(0)
    for step in context.steps:
        before = len(made.layers)
        made = step.func(made, dict(step.params))
        names.extend([(step.name, step.layer_no)] * (len(made.layers) - before))
    return names if len(names) == len(fallback) else fallback


def _hook_layer(layer: _Layer) -> None:
    lay, stat = layer.lay, layer.lay.stat
    compute_aesthetics, compute_statistic, setup_data = lay.compute_aesthetics, lay.compute_statistic, lay.setup_data
    compute_position, compute_panel, compute_group = lay.compute_position, stat.compute_panel, stat.compute_group

    def watched_aesthetics(plot):
        _reached(layer, "compute_aesthetics")
        compute_aesthetics(plot)
        layer.present = np.unique(layer.ids())
        layer.split_by = _split_by(lay, plot)
        _rows_without_a_panel(layer, plot)
        layer.look(NO_VALUE, infinite=INFINITE)
        layer.no_colour = _without_paint_value(lay.data, total=layer.blame.size)

    def watched_statistic(layout):
        _reached(layer, "compute_statistic")
        before = layer.ids()
        if layer.stat in _EMPTY_WEIGHT_SPOILS and layer.blame.state.get("weight", np.zeros(1)).any():
            raise _CannotCount(f"a weight of {layer.geom} is empty or infinite, and what {layer.stat} does with it was not studied")
        compute_statistic(layout)
        if layer.stat == "stat_identity" or not len(before):
            return
        if not layer.entered and layer.with_every_value(before):
            raise _CannotCount(f"compute_panel of {layer.stat} was not reached in the build")
        _after_statistic(layer, before)

    def watched_setup():
        _reached(layer, "setup_data")
        before = layer.ids()
        if layer.draws in _JOINING and layer.traced and len(before) and {"PANEL", "group", "x"} <= set(lay.data):
            layer.before_position = pd.DataFrame({"mark": before, **{name: lay.data[name].to_numpy() for name in ("PANEL", "group", "x")}})
        setup_data()
        layer.gone(before)
        layer.look(OTHER, inherit=True)

    def watched_position(layout):
        _reached(layer, "compute_position")
        before = layer.ids()
        compute_position(layout)
        layer.gone(before)

    def watched_panel(data, scales):
        return _panel(layer, compute_panel, data, scales)

    def watched_group(data, scales):
        return _group(layer, compute_group, data, scales)

    lay.compute_aesthetics, lay.compute_statistic, lay.setup_data = watched_aesthetics, watched_statistic, watched_setup
    lay.compute_position = watched_position
    if layer.stat != "stat_identity":
        stat.compute_panel, stat.compute_group = watched_panel, watched_group


def _split_by(lay, plot) -> pd.DataFrame:
    """The values that split the rows of a layer into groups, by plotnine's own rule (`plotnine.layer.add_group`): the column
    of `group` where one is mapped, else the discrete columns of the evaluated aesthetics. A number or a date splits nothing."""
    from plotnine.layer import discrete_columns
    from plotnine.mapping.aes import SCALED_AESTHETICS

    data = lay.data
    mapped = lay.mapping.get("group")
    if mapped is None:
        names = discrete_columns(data, ignore=data.columns.difference(list(SCALED_AESTHETICS)))
        # a column that two looks hold (fill and x) is named once: by what is mapped, not by equal values
        once = {str(lay.mapping.get(name, name)): name for name in reversed(names)}
        values = data[[name for name in names if name in once.values()]]
    elif isinstance(mapped, str) and mapped in plot.data.columns:
        values = plot.data[[mapped]].iloc[data[ROW].to_numpy(dtype=int)]
    else:   # a formula as `group`: its values are replaced by numbers in the build
        values = data[[]]
    values = values.set_axis(data[ROW].to_numpy(dtype=int))
    return values[~values.index.duplicated()]


def value_words(one) -> str:
    """A value of the table as the name of a group or a panel shows it."""
    return "(empty)" if pd.api.types.is_scalar(one) and pd.isna(one) else str(one)


def facet_columns(facet) -> list:
    """The variables that choose the panel of a row (facet_wrap has `vars`, facet_grid `rows` and `cols`)."""
    return [*getattr(facet, "vars", ()), *getattr(facet, "rows", ()), *getattr(facet, "cols", ())]


def _rows_without_a_panel(layer: _Layer, plot) -> None:
    """With `drop: false` plotnine makes the panels from the categories, and an empty value is none of them: its row has no
    panel, before anything else happens to it. A row that a margin draws as well has one."""
    data = layer.lay.data
    if "PANEL" not in data:
        return
    without = np.setdiff1d(layer.present, layer.ids()[data["PANEL"].notna().to_numpy()])
    if not len(without):
        return
    table = plot.data.set_index(ROW).loc[without]
    names = [name for name in dict.fromkeys(facet_columns(plot.facet)) if name in table]
    empty = np.array([table[name].isna().to_numpy(dtype=bool) for name in names]).reshape(len(names), len(without))
    for pattern in np.unique(empty, axis=1).T:
        by = tuple(_FACET + name for name, on in zip(names, pattern) if on)
        layer.blame.lose(without[(empty.T == pattern).all(axis=1)], set(), otherwise=NO_VALUE if by else OTHER, by=by)


def _hook_layout(layout, followed: list) -> None:
    train, map_position = layout.train_position, layout.map_position
    trained = []

    def watched_train(layers, scales):
        for layer in followed:
            _reached(layer, "train_position")
        if not trained:   # only the transformation of the axes happened since the aesthetics were computed
            for layer in followed:
                layer.look(AXIS)
                layer.unheld = _unheld(layer, scales)
        trained.append(True)
        train(layers, scales)

    def watched_map(layers):
        for layer in followed:
            _reached(layer, "map_position")
        outside = [_outside_limits(layer.lay.data, layout) for layer in followed]
        map_position(layers)
        for layer, mask in zip(followed, outside):
            layer.look(OTHER, outside=mask)

    layout.train_position, layout.map_position = watched_train, watched_map


def _unheld(layer: _Layer, scales) -> tuple:
    """The rows whose value a position axis has no place for, one entry for each mapped column. Read right after the axes
    transformed the values: an infinite result, or a value that the transformation could not take."""
    found: dict = {}
    for name in sorted(_POSITION.intersection(layer.blame.state)):
        mapped = layer.lay.mapping.get(name)
        if mapped is None:
            continue
        state, code = layer.blame.state[name], layer.blame.code[name]
        rows = np.flatnonzero((state == 2) | ((state == 1) & np.isin(code, (_CODE[INFINITE], _CODE[AXIS]))))      # a value was there; -inf on a logarithm becomes no number
        if not len(rows):
            continue
        scale = scales.get_scales(name)
        trans = type(getattr(scale, "_trans", None)).__name__
        found.setdefault((_column_of(mapped), trans), set()).update(int(row) for row in rows)
    return tuple(Unheld(column, trans, tuple(sorted(rows))) for (column, trans), rows in found.items())


def _outside_limits(data: pd.DataFrame, layout) -> dict:
    """For every position column: which values are outside limits that the AUTHOR wrote (before the scale takes them away)."""
    masks = {}
    for scales, names in ((getattr(layout, "panel_scales_x", None), _X), (getattr(layout, "panel_scales_y", None), _Y)):
        if not scales or scales[0].limits is None:
            continue
        scale = scales[0]
        limits = scale.final_limits if callable(scale.limits) else scale.limits
        for name in names:
            if name not in data:
                continue
            column = data[name]
            if column.dtype.kind in "fiu" and all(value is None or np.isreal(value) for value in limits) and len(limits) == 2:
                ends = [value for value in limits if value is not None]
                low = min(ends) if len(ends) == 2 else limits[0]
                high = max(ends) if len(ends) == 2 else limits[1]
                values = column.to_numpy(dtype=float)
                mask = np.zeros(len(values), dtype=bool)
                if low is not None:
                    mask |= values < low
                if high is not None:
                    mask |= values > high
            else:   # categories: a value that is there and is not listed
                mask = (~column.isin(list(limits)) & column.notna()).to_numpy()
            masks[name] = mask
    return masks


# --- the statistics ---------------------------------------------------------------------------------------------------
def _panel(layer: _Layer, compute_panel, data: pd.DataFrame, scales):
    """One panel of a statistic. The row number is taken off first: some statistics compare whole lines of the table."""
    rows = data[ROW].to_numpy(dtype=int)
    data = data.drop(columns=ROW)
    layer.entered.append(rows)
    keys = None
    if layer.stat == "stat_unique":
        keys = list(data.columns)
    elif layer.stat == "stat_sum":
        from plotnine.mapping.aes import ALL_AESTHETICS
        keys = sorted((set(data.columns) & set(ALL_AESTHETICS)) - {"weight"})
    elif layer.stat in _BY_X:
        keys = ["group", "x"]
    lines = data[keys].copy() if keys else None
    layer.links = [rows, data["group"].to_numpy(), data]
    outside = _outside_bins(layer.lay.stat, data, scales)
    if outside.any():
        layer.empty.append((rows[outside], OUTSIDE_BINS))
    layer.by_group = False
    result = compute_panel(data, scales)
    if not layer.by_group and layer.stat not in _NOT_BY_GROUP and len(data):
        raise _CannotCount(f"compute_group of {layer.stat} was not reached in the build")
    if keys is None or not len(result):
        return result
    # which line of the result stands for which row: the lines with equal keys (an empty cell equals an empty cell)
    both = pd.concat([lines, result[keys]], ignore_index=True)
    number = both.groupby(keys, dropna=False, sort=False, observed=True).ngroup().to_numpy()
    pairs = pd.DataFrame({"key": number[:len(lines)], "row": rows}).merge(
        pd.DataFrame({"key": number[len(lines):], "line": np.arange(len(result))}), on="key")
    result = result.copy()
    result[ROW] = np.arange(len(result), dtype=float) + layer.tokens
    pairs["line"] += layer.tokens
    layer.tokens += len(result)
    layer.exact = pairs if layer.exact is None else pd.concat([layer.exact, pairs], ignore_index=True)
    return result


def _group(layer: _Layer, compute_group, data: pd.DataFrame, scales):
    """One group of a statistic. Whether it gave nothing is judged here: a statistic may rename its groups later."""
    if not layer.links:
        raise _CannotCount(f"compute_panel of {layer.stat} was not reached in the build")
    layer.by_group = True
    rows, groups, _ = layer.links
    of_group = rows[groups == data["group"].iloc[0]]
    order = None
    if layer.stat in _ONE_FOR_ONE:
        order = np.argsort(data["sample"].to_numpy(), kind="stable") if layer.stat == "stat_qq" else np.arange(len(data))
        if len(data) != len(of_group):
            raise _CannotCount(f"the rows of a group of {layer.stat} could not be followed")
    # one row, or one value only of a position (a trend line needs two x, a two-dimensional density two of each)
    few = len(of_group) < 2 or any(data[axis].nunique() == 1 for axis in ("x", "y") if axis in data)
    bins_of_rows = _bins_of_rows(layer.lay.stat, compute_group, data, scales) if "weight" in data else None
    result = compute_group(data, scales)
    if not len(result):
        layer.empty.append((of_group, ONE_VALUE if few else OTHER))
        return result
    if layer.stat == "stat_smooth" and layer.lay.stat.params["se"] and result[["ymin", "ymax"]].isna().all(axis=None):
        layer.bandless.append(of_group)   # two rows fit a straight line exactly: there is nothing to judge its spread by
    if order is not None:
        if len(result) != len(of_group):
            raise _CannotCount(f"{layer.stat} did not give one mark for each row")
        result = result.copy()
        result[ROW] = np.arange(len(result), dtype=float) + layer.tokens
        pairs = pd.DataFrame({"key": 0, "row": of_group[order], "line": np.arange(len(result)) + layer.tokens})
        layer.tokens += len(result)
        layer.exact = pairs if layer.exact is None else pd.concat([layer.exact, pairs], ignore_index=True)
        return result
    result = result.copy()
    if bins_of_rows is not None:
        if len(bins_of_rows) != len(result):
            raise _CannotCount(f"the bins of {layer.stat} change with the weights")
        result[HELD] = bins_of_rows
    result[SOURCE] = float(len(layer.sources))
    layer.sources.append(of_group)
    return result


def _bins_of_rows(stat, compute_group, data: pd.DataFrame, scales) -> Optional[np.ndarray]:
    """For each bin of a weighted histogram: does it hold a row? The bins are made once more without the weights, because a
    weighted bin whose sum is 0 looks like an empty one. None for the statistics that have no such bins."""
    if type(stat).__name__ not in ("stat_bin", "stat_bin_2d"):
        return None
    return compute_group(data.drop(columns="weight"), scales)["count"].to_numpy() != 0


def _outside_bins(stat, data: pd.DataFrame, scales) -> np.ndarray:
    """The rows a statistic leaves out without a word because the author wrote `breaks` or `clip` that do not hold them."""
    name, params = type(stat).__name__, stat.params
    out = np.zeros(len(data), dtype=bool)

    def cut(axis: str, breaks, right: bool, lowest: bool) -> np.ndarray:
        scale = getattr(scales, axis)
        if breaks is None or not hasattr(scale, "transform"):
            return np.zeros(len(data), dtype=bool)
        edges = np.asarray(scale.transform(np.asarray(breaks)), dtype=float)
        return np.isnan(pd.cut(data[axis].to_numpy(dtype=float), bins=edges, labels=False, right=right, include_lowest=lowest))

    if name == "stat_bin" or (name == "stat_bindot" and params["method"] == "histodot"):
        breaks = params["breaks"]
        right = params["closed"] == "right" if name == "stat_bin" else bool(params["right"])
        out |= cut("x", breaks, right, True)
    elif name == "stat_summary_bin":
        out |= cut("x", params["breaks"], True, True)
    elif name == "stat_bin_2d":
        out |= cut("x", params["breaks"].x, True, False) | cut("y", params["breaks"].y, True, False)
    elif name in ("stat_density", "stat_ydensity"):
        low, high = params["clip"]
        values = data["x" if name == "stat_density" else "y"].to_numpy(dtype=float)
        out |= (values <= low) | (values >= high)
    return out


def _after_statistic(layer: _Layer, before: np.ndarray) -> None:
    lay, data = layer.lay, layer.lay.data
    entered = np.unique(np.concatenate(layer.entered)) if layer.entered else np.zeros(0, dtype=int)
    layer.blame.lose(np.setdiff1d(before, entered), layer.stat_needs, infinite_too=True)
    for rows, cause in layer.empty:
        if cause == OUTSIDE_BINS:
            layer.blame.lose(rows, set(), otherwise=OUTSIDE_BINS)
    if layer.traced:
        pairs = layer.exact if layer.exact is not None else pd.DataFrame({"row": [], "line": []}, dtype=int)
        layer.token_of, layer.row_of = pairs["line"].to_numpy(dtype=int), pairs["row"].to_numpy(dtype=int)
        if ROW in data and not layer.entered:
            lay.data = data.drop(columns=ROW)
        # stat_sum groups by every aesthetic and drops the lines where one of them is empty
        layer.blame.lose(np.setdiff1d(entered, layer.row_of), layer.stat_needs | set(_WATCHED), infinite_too=True)
        layer.look(OTHER)
        return
    # a statistic that did not leave out an empty value is spoiled by it: the row is still a row without a value
    for name in layer.stat_needs.intersection(layer.blame.state):
        state = layer.blame.state[name][entered]
        spoiled = state == 1 if name == "weight" else state > 0   # an infinite weight is used: it makes an infinite bar
        layer.blame.lose(entered[spoiled], layer.stat_needs, infinite_too=True)
    for rows, cause in layer.empty:
        layer.blame.lose(rows, set(), otherwise=cause)
    _check_the_sum(layer, data)
    data = data.copy()
    source = data.pop(SOURCE).to_numpy() if SOURCE in data else None
    if ROW in data and not (layer.exact is not None and len(data)):
        data = data.drop(columns=ROW)
    if ROW not in data:
        data[ROW] = np.arange(len(data), dtype=float)
    ids = data[ROW].to_numpy(dtype=int)
    size = int(ids.max()) + 1 if len(ids) else 0
    layer.mark_source = np.full(size, -1, dtype=int)
    if source is not None:
        layer.mark_source[ids] = source.astype(int)
    held = data.pop(HELD).to_numpy(dtype=bool) if HELD in data else None
    seen = np.ones(len(data), dtype=bool)   # every bar, box and point of a curve was made from rows, whatever its value is
    if layer.stat in ("stat_bin", "stat_bin_2d", "stat_bindot") and len(data):
        seen = held if held is not None else data["count"].to_numpy() != 0
    layer.marks = np.unique(ids[seen])
    layer.mark_blame = _Blame(size)
    layer.mark_no_colour = _without_paint_value(data, total=size)
    lay.data = data
    layer.look(OTHER)


def _without_paint_value(data: pd.DataFrame, total: int) -> dict:
    """colour or fill -> for each of `total` rows (or marks) of `data`, whether it has no value there. Read before the scale gives it one."""
    found = {}
    for name in _PAINTS:
        if name not in data or ROW not in data:
            continue
        lacking = np.zeros(total, dtype=bool)
        lacking[data[ROW].to_numpy(dtype=int)[data[name].isna().to_numpy()]] = True
        if lacking.any():
            found[name] = lacking
    return found


def _check_the_sum(layer: _Layer, data: pd.DataFrame) -> None:
    """A histogram can be checked: the bins must hold exactly the rows that are not counted as left out."""
    if layer.stat not in ("stat_bin", "stat_bin_2d", "stat_count") or not layer.entered or "count" not in data:
        return
    if "weight" in layer.lay.mapping or "weight" in layer.lay.geom.aes_params or "weight" in data:
        return
    out = sum(len(np.unique(rows)) for rows, cause in layer.empty if cause == OUTSIDE_BINS)
    held = sum(len(rows) for rows in layer.entered)
    if int(round(float(data["count"].sum()))) != held - out:
        raise _CannotCount(f"the bins hold {data['count'].sum():g} rows and {held - out} were expected")


# --- the end of the build ---------------------------------------------------------------------------------------------
def _empty_panels(layout) -> set:
    """The panels whose range is not finite: matplotlib shows an empty panel, whatever is in the data."""
    empty = set()
    for number, view in enumerate(layout.panel_params, start=1):
        if not all(np.isfinite(np.asarray(axis.range, dtype=float)).all() for axis in (view.x, view.y)):
            empty.add(number)
    return empty


def _count_layer(layer: _Layer, plot, empty_panels: set) -> LayerCount:
    lay = layer.lay
    counted = dict(number=layer.number, component=layer.component, geom=layer.geom, stat=layer.stat, kind=_kind(layer),
                   na_rm=bool(lay.geom.params.get("na_rm", False)),
                  without_band=tuple(_numbers(rows) for rows in layer.bandless), split_by=layer.split_by, unheld=layer.unheld)
    layer.look(NOT_IN_SCALE)
    before = layer.ids()
    blame = layer.blame if layer.traced else layer.mark_blame
    seen, edge, zoomed, partly = np.zeros(0, dtype=int), [], np.zeros(0, dtype=int), []
    if len(before):
        final = lay.geom.handle_na(lay.data.copy())
        kept = final[ROW].to_numpy(dtype=int) if len(final) else np.zeros(0, dtype=int)
        dropped = np.setdiff1d(before, kept)
        rows_of = layer.rows_of if layer.traced else np.unique
        blame.lose(rows_of(dropped), layer.needed | {"x", "y"})
        if len(final):
            seen, edge, zoomed, partly = _seen(layer, final, plot, empty_panels, blame, rows_of)
    if layer.traced:
        drawn = layer.rows_of(seen)
        lost = np.setdiff1d(layer.present, drawn)
        counted["losses"] = _losses(layer, blame.groups(lost))
        counted["broken"] = _numbers(np.intersect1d(layer.rows_of(layer.broken), lost))
        counted["across"] = _numbers(np.intersect1d(layer.rows_of(_across(layer, seen)), lost))
        counted["at_edge"] = _apart(layer, edge, drawn)
        counted["partly"] = _apart(layer, partly, drawn)
        counted["hidden_by_zoom"] = _numbers(np.intersect1d(np.setdiff1d(zoomed, layer.rows_of(
            np.setdiff1d(seen, _tokens(layer, zoomed)))), drawn))
        return LayerCount(**counted)
    lost_rows = np.flatnonzero(layer.blame.lost)
    counted["losses"] = _losses(layer, layer.blame.groups(lost_rows))
    if layer.marks is not None:
        lost_marks = np.setdiff1d(layer.marks, seen)
        counted["marks"] = len(layer.marks)
        counted["marks_are_curve_points"] = layer.draws != _MARK or layer.geom in _CURVES
        by_axis: dict = {}
        for cause, aesthetics, marks in blame.groups(lost_marks):   # one bar cut at its left or its right side is one kind of loss
            axes = tuple(sorted({"x" if name in _X else "y" if name in _Y else name for name in aesthetics}))
            by_axis.setdefault((cause, axes), []).append(marks)
        counted["marks_lost"] = tuple(_marks_lost(layer, lost_marks, cause, axes, np.concatenate(parts))
                                      for (cause, axes), parts in by_axis.items())
    return LayerCount(**counted)


def _tokens(layer: _Layer, rows: np.ndarray) -> np.ndarray:
    if layer.token_of is None:
        return rows
    return np.unique(layer.token_of[np.isin(layer.row_of, rows)])


def _kind(layer: _Layer) -> str:
    if not layer.traced:
        return NOT_USED
    if layer.geom in ("geom_area", "geom_density"):
        return ACROSS
    return GAP if layer.draws in (_PATH, _STEP, _RIBBON, _POLYGON) else ROWS


def _numbers(ids: np.ndarray) -> tuple:
    return tuple(int(value) for value in np.unique(ids))


def _apart(layer: _Layer, found: list, drawn: np.ndarray) -> tuple:
    """Rows that are drawn, but not where or not as the author would expect, as losses of their own kind."""
    kept = ((cause, aesthetics, np.intersect1d(rows, drawn)) for cause, aesthetics, rows in found)
    return _losses(layer, [group for group in kept if len(group[2])])


def _losses(layer: _Layer, groups) -> tuple:
    """One loss for each cause and column: two computed columns (xmin, xmax) of one mapped column are one loss for the author."""
    merged: dict = {}
    for cause, aesthetics, rows in groups:
        loss = _loss(layer, cause, aesthetics, rows)
        merged.setdefault((loss.cause, loss.aesthetics, loss.columns), set()).update(loss.rows)
    return tuple(Loss(*key, rows=tuple(sorted(rows))) for key, rows in merged.items())


def _loss(layer: _Layer, cause: str, aesthetics: tuple, rows: np.ndarray) -> Loss:
    """The loss in the author's words: the aesthetics she mapped, not the ones plotnine computed from them."""
    if aesthetics and aesthetics[0].startswith(_FACET):
        columns = tuple(name.removeprefix(_FACET) for name in aesthetics)
        return Loss(cause=cause, aesthetics=("facet",) * len(columns), columns=columns, rows=_numbers(rows))
    mapping = layer.lay.mapping
    named: list[str] = []
    for name in aesthetics:
        if name not in mapping:   # the parent that has the same fault in these rows, else the first one she mapped
            parents = [parent for parent in _PARENTS.get(name, ()) if parent in mapping]
            at_fault = [parent for parent in parents if cause != OTHER and parent in layer.blame.code
                        and (layer.blame.code[parent][rows] == _CODE[cause]).any()]
            name = next(iter(at_fault + parents), name)
        if name not in named:
            named.append(name)
    if cause in (ONE_VALUE, EMPTY_PANEL, ALONE) or (cause == OTHER and not aesthetics):
        named = []
    named.sort()
    return Loss(cause=cause, aesthetics=tuple(named), columns=tuple(_column_of(mapping.get(name)) for name in named),
                rows=_numbers(rows))


def _column_of(mapped) -> str:
    start = getattr(mapped, "start", None)
    return str(start if start is not None else mapped) if mapped is not None else ""


def _marks_lost(layer: _Layer, lost: np.ndarray, cause: str, aesthetics: tuple, marks: np.ndarray) -> MarksLost:
    rows = None
    if layer.exact is not None and layer.stat in _BY_X:
        rows = _numbers(layer.exact.loc[layer.exact["line"].isin(marks), "row"].to_numpy(dtype=int))
    else:   # the rows are known only when nothing of their group is left
        sources = np.unique(layer.mark_source[marks])
        left = layer.mark_source[np.setdiff1d(layer.marks, lost)]
        if (sources >= 0).all() and not np.isin(sources, left).any():
            rows = _numbers(np.concatenate([layer.sources[number] for number in sources]))
    columns = tuple(_column_of(layer.lay.mapping.get(name)) for name in aesthetics) if cause == NO_COLOUR else ()
    return MarksLost(cause=cause, aesthetics=aesthetics, marks=len(marks), rows=rows, columns=columns)


# --- what the geom does with the final data ---------------------------------------------------------------------------
def _seen(layer: _Layer, final: pd.DataFrame, plot, empty_panels: set, blame: _Blame, rows_of):
    """The ids that have something on the page, and what is to be told apart: values at the edge, rows a zoom hides."""
    ids = final[ROW].to_numpy(dtype=int)
    panels = pd.Series(final["PANEL"]).astype(float).to_numpy()
    in_empty = np.isin(panels, sorted(empty_panels))
    no_panel = np.isnan(panels)
    no_place, at_infinity = _after_coord(final, plot.coordinates)
    # the places this geom uses: an empty or infinite y that a line range or a box has no use for takes nothing away
    places = [name for name in no_place if name in layer.needed or (layer.draws == _RUG and name in ("x", "y"))]
    at_infinity = {name: at_infinity[name] for name in places}
    has_place = np.ones(len(final), dtype=bool)
    if layer.draws != _RUG:
        for name in places:
            has_place &= ~no_place[name]
    flat = _flat_at_the_edge(final, at_infinity) if layer.geom in _RECTANGLES else np.zeros(len(final), dtype=bool)
    # a word with no size is a speck: plotnine draws no letters for it
    no_width = final["size"].isna().to_numpy() if layer.geom in _LINES_ONLY | _WORDS else np.zeros(len(final), dtype=bool)
    if layer.geom == "geom_crossbar":
        no_width = no_width & ~_paints(final["fill"])   # its box is still seen when it is filled
    visible = has_place & ~in_empty & ~no_panel & ~flat & ~no_width
    lacking = _lacking(layer, ids)
    unpainted = np.zeros(len(final), dtype=bool)
    if lacking:
        unpainted = np.logical_or.reduce(list(lacking.values())) & ~_has_paint(layer, final)
    alone = np.zeros(len(final), dtype=bool)
    point = np.zeros(len(final), dtype=bool)
    taken = np.zeros(len(final), dtype=bool)
    partly = []
    if layer.draws in (_PATH, _STEP, _RIBBON, _POLYGON):
        joined = _joined(layer, final, visible, no_place, panels)
        if unpainted.any() and layer.draws in (_PATH, _RIBBON):   # a piece takes the colour of its first value: a value is lost only with every piece it touches
            unpainted = visible & unpainted & ~_joined(layer, final, visible, no_place, panels, paint=~unpainted)
        point = _without_length(layer, final, joined, plot, panels)
        alone, visible = visible & ~joined, visible & joined & ~point
        if layer.traced and layer.draws in _JOINING:
            layer.broken = ids[_between(layer, final, visible, panels)]
    elif layer.draws == _RASTER:
        taken = _tile_taken(final, plot, panels, visible)
        visible &= ~taken
    elif layer.draws == _RUG:
        visible, partly = _rug_ticks(layer, final, no_place, visible)

    if layer.geom in _WORDS:
        silent = visible & (final["label"].astype(str) == "").to_numpy()   # an empty text has nothing on the page, not even the box of a label
        blame.lose(rows_of(ids[silent]), {"label"}, otherwise=NO_VALUE, by=("label",))
        visible &= ~silent
        _refuse_words_that_point_outwards(final, plot, panels, visible)

    without = ~has_place & ~in_empty
    coord_took = np.zeros(len(final), dtype=bool)
    for name in places:
        coord_took |= no_place[name] & final[name].notna().to_numpy()
    blame.lose(rows_of(ids[without & ~coord_took]), layer.needed | {"x", "y"})
    blame.lose(rows_of(ids[without & coord_took]), set(), otherwise=AXIS)
    unpainted &= visible | alone
    for names in _patterns(lacking, unpainted):
        blame.lose(rows_of(ids[names[1]]), set(), otherwise=NO_COLOUR, by=names[0])
    visible &= ~unpainted
    alone &= ~unpainted
    point &= ~unpainted
    # an empty panel hides the rows that had a value; those without one keep their own cause
    blame.lose(rows_of(ids[in_empty]), layer.needed | {"x", "y"}, otherwise=EMPTY_PANEL)
    blame.lose(rows_of(ids[no_panel]), set())
    blame.lose(rows_of(ids[no_width]), {"size"})
    for cause, at, rows in _at_infinity(blame, at_infinity, flat, ids, rows_of):
        blame.lose(rows, set(), otherwise=cause, by=at)
    blame.lose(rows_of(ids[alone]), set(), otherwise=ALONE)
    blame.lose(rows_of(ids[point]), set(), otherwise=ONE_VALUE)
    blame.lose(rows_of(ids[taken]), set())
    blame.lose(rows_of(ids[~visible]), layer.needed | {"x", "y"})
    if not _zoom_written(plot) and (visible & _outside_the_view(final, plot, panels, places, infinite_too=False)).any():
        raise _CannotCount("a mark lies outside its panel although the plot has no zoom, so the panel cuts it off")
    if not layer.traced:
        return ids[visible], [], np.zeros(0, dtype=int), []
    edge = _at_infinity(blame, at_infinity, visible, ids, rows_of)
    hidden = _outside_the_view(final, plot, panels, places) if _zoom_written(plot) else np.zeros(len(final), dtype=bool)
    zoomed = rows_of(ids[visible & hidden])
    return ids[visible], edge, zoomed, partly


def _lacking(layer: _Layer, ids: np.ndarray) -> dict:
    """colour or fill -> which of the final lines (their ids) come from a row or a mark without a value there."""
    found = {}
    for name, of_all in (layer.no_colour if layer.traced else layer.mark_no_colour).items():
        if layer.traced and layer.token_of is not None:
            of_tokens = np.zeros(layer.tokens, dtype=bool)
            of_tokens[layer.token_of[of_all[layer.row_of]]] = True
            of_all = of_tokens
        found[name] = of_all[ids]
    return found


def _patterns(lacking: dict, chosen: np.ndarray):
    """((the names that lack a value), lines) for the chosen lines, each line once."""
    names = tuple(lacking)
    for number in range(1, 2 ** len(names)):
        with_them = tuple(name for place, name in enumerate(names) if number >> place & 1)
        lines = chosen.copy()
        for name in names:
            lines &= lacking[name] == (name in with_them)
        if lines.any():
            yield with_them, lines


def _has_paint(layer: _Layer, final: pd.DataFrame) -> np.ndarray:
    """Which of the final lines have something of their own to be seen by: a colour of the outline or of the face that the geom draws."""
    nothing = np.zeros(len(final), dtype=bool)
    colour = _paints(final["color"]) if "color" in final else nothing
    fill = _paints(final["fill"]) if "fill" in final else nothing
    geom = layer.geom
    if geom in _BLACK_WITHOUT_PAINT:
        return ~nothing
    if geom in _POINTS:   # plotnine fills a point of a filled shape with its fill, and with its colour when the layer has no fill at all
        from plotnine.scales.scale_shape import FILLED_SHAPES
        filled = final["shape"].map(lambda one: one in FILLED_SHAPES).to_numpy(dtype=bool)
        if "fill" in final and not all(one is None for one in final["fill"]):
            return colour | (filled & fill)
        return colour
    band = geom == "geom_smooth" and layer.lay.stat.params.get("se")
    if geom in _OUTLINE_ONLY or geom == "geom_rug" or (layer.draws in (_PATH, _STEP) and not band):
        return colour
    return colour | fill


def _at_infinity(blame: _Blame, at_infinity: dict, chosen: np.ndarray, ids: np.ndarray, rows_of) -> list:
    """(cause, aesthetics, rows) of the chosen lines with an infinite place: the table held it, or the axis made it."""
    names = sorted(at_infinity)
    lines = np.flatnonzero(chosen & np.logical_or.reduce([at_infinity[name] for name in names])) if names else []
    if not len(lines):
        return []
    patterns, which = np.unique(np.array([at_infinity[name][lines] for name in names]), axis=1, return_inverse=True)
    which = np.asarray(which).reshape(-1)
    found = []
    for number in range(patterns.shape[1]):
        at = tuple(name for name, on in zip(names, patterns[:, number]) if on)
        rows = rows_of(ids[lines[which == number]])
        in_table = np.zeros(len(rows), dtype=bool)
        for name in at:
            if name in blame.code:
                in_table |= blame.code[name][rows] == _CODE[INFINITE]
        found += [(cause, at, rows[mask]) for cause, mask in ((INFINITE, in_table), (AXIS, ~in_table)) if mask.any()]
    return found


def _after_coord(final: pd.DataFrame, coord):
    """For every position column: no place on the page (NaN), and drawn at an edge (infinite), after the coordinate system."""
    no_place, at_infinity = {}, {}
    for name in final.columns:
        if name not in _POSITION:
            continue
        values = pd.to_numeric(final[name], errors="coerce").to_numpy(dtype=float)
        if type(coord).__name__ == "coord_trans":
            with np.errstate(all="ignore"):
                values = np.asarray((coord.trans_x if name in _X else coord.trans_y).transform(values), dtype=float)
        no_place[name], at_infinity[name] = np.isnan(values), np.isinf(values)
    return no_place, at_infinity


def _one_paints(colour) -> bool:
    """Whether something drawn in this colour is seen: not for no colour, and not for a transparent one."""
    if colour is None or (pd.api.types.is_scalar(colour) and pd.isna(colour)) or str(colour).lower() in ("", "none"):
        return False
    try:
        return to_rgba(colour)[3] > 0
    except ValueError:   # not a colour matplotlib knows: the draw says so
        return True


def _paints(colours: pd.Series) -> np.ndarray:
    return colours.map(_one_paints).to_numpy(dtype=bool)


def _flat_at_the_edge(final: pd.DataFrame, at_infinity: dict) -> np.ndarray:
    """A rectangle with two opposite sides at the same infinity is drawn without any width: nothing is seen, unless it has an outline."""
    flat = np.zeros(len(final), dtype=bool)
    for low, high in (("xmin", "xmax"), ("ymin", "ymax")):
        if low in at_infinity and high in at_infinity:
            both = at_infinity[low] & at_infinity[high]
            if both.any():
                flat |= both & (np.sign(final[low].to_numpy(dtype=float)) == np.sign(final[high].to_numpy(dtype=float)))
    return flat & ~_paints(final["color"]) if flat.any() else flat


def _joined(layer: _Layer, final: pd.DataFrame, valid: np.ndarray, no_place: dict, panels: np.ndarray,
            paint: Optional[np.ndarray] = None) -> np.ndarray:
    """For lines, steps, ribbons and polygons: which values touch a piece that is drawn (a line needs two neighbours)."""
    joined = np.zeros(len(final), dtype=bool)
    lines, same = _drawing_order(layer, final, panels)
    if layer.draws == _STEP:
        return _joined_steps(layer, lines, same, no_place, joined)
    good = valid[lines]
    if layer.draws == _POLYGON:
        for part in np.split(np.arange(len(lines)), np.flatnonzero(~same)[:-1] + 1 if len(lines) else []):
            ok = good[part]
            touches = ok & (np.roll(ok, 1) | np.roll(ok, -1)) if ok.sum() > 2 else np.zeros(len(part), dtype=bool)
            joined[lines[part]] = touches
        return joined
    piece = np.zeros(len(lines), dtype=bool)
    piece[:-1] = same[:-1] & good[:-1] & good[1:]
    if paint is not None:
        piece &= paint[lines]
    joined[lines] = piece | np.concatenate([[False], piece[:-1]])
    return joined


def _drawing_order(layer: _Layer, final: pd.DataFrame, panels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The lines of `final` in the order the geom joins them, and whether each one and the next belong to one shape. A step and a
    band are drawn in the order of x, where a row without x comes last; a path and a line in the order of the data (a line was
    sorted by x before)."""
    order = pd.DataFrame({"panel": panels, "group": final["group"].to_numpy(), "line": np.arange(len(final))})
    if layer.draws in (_STEP, _RIBBON):
        order["x"] = pd.to_numeric(final["x"], errors="coerce").to_numpy(dtype=float)
        order = order.sort_values(["panel", "group", "x"], kind="mergesort")
    else:
        order = order.sort_values(["panel", "group"], kind="mergesort")
    lines = order["line"].to_numpy()
    same = np.zeros(len(lines), dtype=bool)   # line i and the next one belong to one group
    same[:-1] = (order["group"].to_numpy()[1:] == order["group"].to_numpy()[:-1]) & (order["panel"].to_numpy()[1:] == order["panel"].to_numpy()[:-1])
    return lines, same


def _between(layer: _Layer, final: pd.DataFrame, visible: np.ndarray, panels: np.ndarray) -> np.ndarray:
    """Which lines of `final` are not seen although something of their shape is drawn before them and after them: a gap."""
    lines, same = _drawing_order(layer, final, panels)
    found = np.zeros(len(final), dtype=bool)
    for part in np.split(np.arange(len(lines)), np.flatnonzero(~same)[:-1] + 1 if len(lines) else []):
        seen = visible[lines[part]]
        found[lines[part]] = ~seen & (np.cumsum(seen) > 0) & (np.cumsum(seen[::-1])[::-1] > 0)
    return found


def _across(layer: _Layer, seen: np.ndarray) -> np.ndarray:
    """The marks that were taken away before the drawing and have a place along x between two drawn ones of their shape."""
    table = layer.before_position
    if table is None:
        return np.zeros(0, dtype=int)
    kept = set(layer.ids().tolist())
    found = []
    for _, shape in table.groupby(["PANEL", "group"], observed=True):
        x = pd.to_numeric(shape["x"], errors="coerce").to_numpy(dtype=float)
        marks = shape["mark"].to_numpy(dtype=int)
        drawn = x[np.isin(marks, seen) & np.isfinite(x)]
        if len(drawn):
            gone = np.array([mark not in kept for mark in marks]) & (x > drawn.min()) & (x < drawn.max())
            found.extend(marks[gone].tolist())
    return np.array(found, dtype=int)


def _without_length(layer: _Layer, final: pd.DataFrame, joined: np.ndarray, plot, panels: np.ndarray) -> np.ndarray:
    """The values of a line or step whose points are all at one place of the page: it has no length, so nothing of it is seen
    (a line of equal rows, a trend or quantile line of a group with one value). An area or a polygon is not judged here.

    Judged against the part of the axis that is drawn, never against the size of the values: a line over one second of a
    date-time, or over 1 at 1,700,000,000, fills its axis and is seen."""
    point = np.zeros(len(final), dtype=bool)
    if layer.draws not in (_PATH, _STEP):
        return point
    for panel in np.unique(panels[joined & ~np.isnan(panels)]):
        here = np.flatnonzero(joined & (panels == panel))
        view = plot.layout.panel_params[int(panel) - 1]
        moved = plot.coordinates.transform(final.iloc[here][["x", "y"]].copy(), view)
        lines = moved.astype(float).groupby(final["group"].to_numpy()[here], sort=False)
        spread = lines.transform("max") - lines.transform("min")
        room = np.array([abs(view.x.range[1] - view.x.range[0]), abs(view.y.range[1] - view.y.range[0])])
        point[here] = (spread[["x", "y"]].to_numpy() <= _NOT_SEEN * room).all(axis=1)
    return point


def _joined_steps(layer: _Layer, lines: np.ndarray, same: np.ndarray, no_place: dict, joined: np.ndarray) -> np.ndarray:
    """A step has a flat piece of its own for (nearly) every value, so a value beside a gap can still be seen."""
    direction = layer.lay.geom.params["direction"]
    x, y = ~no_place["x"][lines], ~no_place["y"][lines]
    for part in np.split(np.arange(len(lines)), np.flatnonzero(~same)[:-1] + 1 if len(lines) else []):
        n = len(part)
        if n < 2:
            continue
        px, py = x[part], y[part]
        if direction == "vh":
            at_x, at_y = np.repeat(range(n), 2)[:-1], np.repeat(range(n), 2)[1:]
            there = px[at_x] & py[at_y]
        elif direction == "hv":
            at_x, at_y = np.repeat(range(n), 2)[1:], np.repeat(range(n), 2)[:-1]
            there = px[at_x] & py[at_y]
        else:   # "mid": the level changes half way between two values
            middle = px[:-1] & px[1:]
            at_y = np.repeat(range(n), 2)
            there = np.hstack([px[:1], np.repeat(middle, 2), px[-1:]]) & py[at_y]
        drawn = there[:-1] & there[1:]
        touched = np.zeros(n, dtype=bool)
        touched[at_y[:-1][drawn]] = True
        touched[at_y[1:][drawn]] = True
        joined[lines[part]] = touched
    return joined


def _tile_taken(final: pd.DataFrame, plot, panels: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """A raster has one cell for each step of its grid; when x or y is uneven two tiles fall in one cell and one is lost."""
    from plotnine._utils import resolution

    taken = np.zeros(len(final), dtype=bool)
    for panel in np.unique(panels[valid]):
        here = np.flatnonzero(valid & (panels == panel))
        cells = {}
        for name in ("x", "y"):
            values = plot.coordinates.transform(final.iloc[here][["x", "y"]].copy(), plot.layout.panel_params[int(panel) - 1])[name]
            values = np.asarray(values, dtype=float)
            cells[name] = ((values - values.min()) / resolution(values, False)).astype(int)
        frame = pd.DataFrame({"cx": cells["x"], "cy": cells["y"], "x": final["x"].to_numpy()[here], "y": final["y"].to_numpy()[here]})
        last = frame.groupby(["cx", "cy"])[["x", "y"]].transform("last")   # the last tile written in a cell is the one seen
        taken[here] = ((last["x"] != frame["x"]) | (last["y"] != frame["y"])).to_numpy()
    return taken


def _rug_ticks(layer: _Layer, final: pd.DataFrame, no_place: dict, visible: np.ndarray):
    """A rug has a tick on the x side and one on the y side; a row is not drawn when it has neither."""
    sides = layer.lay.geom.params["sides"]
    ids = final[ROW].to_numpy(dtype=int)
    asked = [name for name, letters in (("x", "bt"), ("y", "lr")) if name in final and set(letters) & set(sides)]
    ticks = {name: visible & ~no_place[name] for name in asked}
    some = np.logical_or.reduce(list(ticks.values())) if ticks else np.zeros(len(final), dtype=bool)
    partly = []
    for name in asked:
        rows = layer.rows_of(ids[some & ~ticks[name]])
        codes = layer.blame.code.get(name, np.zeros(layer.blame.size, dtype=np.uint8))[rows]
        for code in np.unique(codes):
            partly.append((_ORDER[code - 1] if code else OTHER, (name,), rows[codes == code]))
    return some, partly


def _refuse_words_that_point_outwards(final: pd.DataFrame, plot, panels: np.ndarray, visible: np.ndarray) -> None:
    """A text at the edge of its panel (`expand` of 0) that is aligned outwards is cut off, as far as its letters are wide."""
    for panel in np.unique(panels[visible]):
        here = np.flatnonzero(visible & (panels == panel))
        view = plot.layout.panel_params[int(panel) - 1]
        moved = plot.coordinates.transform(final.iloc[here][["x", "y"]].copy(), view)
        for name, axis, setting, below, above in (("x", view.x, "ha", ("right",), ("left",)),
                                                  ("y", view.y, "va", ("top",), ("bottom", "baseline"))):
            low, high = min(axis.range), max(axis.range)
            share = (moved[name].to_numpy(dtype=float) - low) / ((high - low) or 1)
            points = final.iloc[here][setting]
            if ((share >= 0) & (share < _NEAR) & points.isin(below) | (share <= 1) & (share > 1 - _NEAR) & points.isin(above)).any():
                raise _CannotCount("a text stands at the edge of its panel and points outwards, so the panel cuts it off")


def _outside_the_view(final: pd.DataFrame, plot, panels: np.ndarray, places: list, infinite_too: bool = True) -> np.ndarray:
    """The marks that lie wholly outside the part of the page that is shown; one at infinity is drawn at the edge."""
    hidden = np.zeros(len(final), dtype=bool)
    for panel in np.unique(panels[~np.isnan(panels)]):
        here = np.flatnonzero(panels == panel)
        view = plot.layout.panel_params[int(panel) - 1]
        moved = plot.coordinates.transform(final.iloc[here][places].copy(), view)
        for names, axis in ((_X, view.x), (_Y, view.y)):
            columns = [name for name in names if name in moved]
            if not columns:
                continue
            values = moved[columns].to_numpy(dtype=float)
            low, high = min(axis.range), max(axis.range)
            if not infinite_too:
                values = np.where(np.isinf(values), np.nan, values)
                low, high = low - 1e-9 * (high - low), high + 1e-9 * (high - low)   # a rounding is no loss
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")   # a line with no value at all has no smallest one; it is not visible anyway
                hidden[here] |= (np.nanmax(values, axis=1) < low) | (np.nanmin(values, axis=1) > high)
    return hidden


# --- the short way ----------------------------------------------------------------------------------------------------
# What is PROVEN to draw every row of a table without an empty or infinite value: these statistics with these geoms and
# positions, and nothing else. The proof is a walk over everything a recipe can write, on tables made to lose rows
# (tests/test_rows_not_drawn_short_way.py). What is not listed is not "unsafe", it is not proven, and the answer is False.
# Not here on purpose: `position_fill` (an x whose values are all 0 has no share), the summaries (a group of one value has
# no interval), the lines and areas (a group of one value has no line), the densities, the raster (an uneven grid), any
# weight (a sum of 0 has no share), a rug (it draws nothing on a side that is not mapped), texts (an empty one, and one at
# the edge that points outwards, are not seen), dot plots (`_CUT_OFF`), and what plotnine cannot build for a panel with one
# row (tiles of a two-dimensional histogram, the density at each point). A second walk looks for marks that lie outside their
# panel in the drawn picture.
_IN_PLACE = {"position_identity"}
_AS_BARS = _IN_PLACE | {"position_stack", "position_dodge", "position_dodge2"}
_AS_POINTS = _IN_PLACE | {"position_jitter", "position_nudge"}
_PROVEN = {   # (statistic, geom): positions
    **{("stat_identity", geom): _AS_BARS for geom in ("geom_bar", "geom_col")},
    **{("stat_identity", geom): _AS_POINTS for geom in ("geom_point", "geom_jitter")},
    **{("stat_identity", geom): _IN_PLACE for geom in ("geom_rect", "geom_tile", "geom_segment", "geom_spoke", "geom_linerange",
                                                       "geom_errorbarh", "geom_crossbar", "geom_pointrange")},
    ("stat_identity", "geom_errorbar"): _IN_PLACE | {"position_dodge", "position_dodge2"},
    ("stat_count", "geom_bar"): _AS_BARS, ("stat_bin", "geom_histogram"): _AS_BARS, ("stat_bin", "geom_bar"): _AS_BARS,
    ("stat_boxplot", "geom_boxplot"): _IN_PLACE | {"position_dodge", "position_dodge2"},
    ("stat_qq", "geom_qq"): _IN_PLACE,
    ("stat_sum", "geom_count"): _IN_PLACE, ("stat_sum", "geom_point"): _IN_PLACE,
}
_PROVEN_FACETS = {"facet_null", "facet_wrap", "facet_grid"}
_PROVEN_COORDS = {"coord_cartesian", "coord_fixed", "coord_flip"}
_PROVEN_WITH = "0.15.4"   # the plotnine of the walk: run it again before this number is raised
_LARGEST = 1e100          # beyond it a sum or a square of values can become infinite


def nothing_can_be_lost(plot) -> bool:
    """True when a look at the columns and the settings proves that every row is drawn, so that no build has to be watched.

    False says nothing about the plot: it only means "not proven here", and `rows_not_drawn` has the answer."""
    import plotnine

    coord = plot.coordinates
    if plotnine.__version__ != _PROVEN_WITH or plot.data is None or type(coord).__name__ not in _PROVEN_COORDS:
        return False
    if type(plot.facet).__name__ not in _PROVEN_FACETS or ROW in plot.data.columns or _limits_written(plot):
        return False
    if any(name not in plot.data.columns or _state_of(plot.data[name]).any() for name in facet_columns(plot.facet)):
        return False   # with `drop: false` a row whose facet value is empty has no panel
    return all(_draws_all(scale) for scale in plot.scales) and all(_draws_every_row(lay, plot) for lay in plot.layers)


def _draws_all(scale) -> bool:
    """A scale of an axis or of a colour, without a transformation: an empty colour is drawn grey, an empty shape is not drawn."""
    if {"color", "fill"} & set(scale.aesthetics) and not _one_paints(getattr(scale, "na_value", None)):
        return False   # a value without a colour gets none at all; an identity scale draws what the cell says, "none" as well
    return (set(scale.aesthetics) <= _POSITION | {"color", "fill", "ymin_final", "ymax_final"}
            and type(getattr(scale, "_trans", None)).__name__ in ("NoneType", "identity_trans", "reverse_trans")
            and getattr(scale, "na_translate", True) is True)


def _draws_every_row(lay, plot) -> bool:
    geom, stat = type(lay.geom).__name__, type(lay.stat).__name__
    if GEOMS.get(geom) == _NOTHING:
        return True
    if lay._data is not None:
        return geom in GEOMS   # it draws no row of the table
    if type(lay.position).__name__ not in _PROVEN.get((stat, geom), ()):
        return False
    if lay.stat.params.get("breaks") is not None or None in lay.geom.aes_params.values() or not all(
            _finite(params) for params in (lay.geom.aes_params, lay.geom.params, lay.stat.params, lay.position.params)):
        return False
    for mapping in ((plot.mapping, lay.mapping) if lay.inherit_aes else (lay.mapping,)):
        for name, mapped in mapping.items():
            if not isinstance(mapped, str) or mapped not in plot.data.columns or name in ("shape", "linetype", "size", "alpha", "weight"):
                return False   # a formula can make an empty value, a shape scale can run out of shapes, weights can cancel
            column = plot.data[mapped]
            if _state_of(column).any() or (column.dtype.kind in "fiu" and column.abs().max() > _LARGEST):
                return False
    return True


def _finite(written) -> bool:
    """No number that is empty or infinite among the written settings (a line whose size is nothing is not seen)."""
    if isinstance(written, dict):
        return all(_finite(value) for value in written.values())
    if isinstance(written, (list, tuple)):
        return all(_finite(value) for value in written)
    return not isinstance(written, (float, np.floating)) or bool(np.isfinite(written))
