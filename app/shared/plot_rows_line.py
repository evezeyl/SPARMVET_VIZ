"""The line under a figure: how many rows of its table are not drawn, and why (PLOT-ROWS-NOT-DRAWN, slice S2).

# @deps
# provides: function:no_line_words, function:show_rows_words, constant:ADDED_TO_COMPLETE, function:has_no_row, function:no_row_line, function:plot_lines, function:sentences, function:column_origins, function:place_origins, class:Line, class:Cause, class:Origin
# consumes: libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/utils/src/utils/lineage_walk.py, libs/utils/src/utils/id_completion.py
# consumed_by: app/handlers/export_handlers.py, app/modules/audit_try.py, app/tests/test_export_rows_line.py, app/tests/test_plot_rows_line.py
# doc: .claude/design/current_limits.md, .claude/knowledge/decision_ledger.md (D-1508 to D-1513, D-1886, D-1965)
# @end_deps

One function for HOME, the export, the Gallery and BLUEPRINT. The count is `rows_not_drawn`'s; this module only says it.
A number is given only when it is sure: a split of the empty values into "the table has no line for them" and "empty in the
data" is made only where the lineage walk shows that the column is one table's own column and that table's marker is in
the table of the plot. The text names the counted thing "rows"; the words are PROVISIONAL (D-1513).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from typing import Callable, Mapping, Optional, Sequence

from utils.id_completion import resolve_markers
from utils.lineage_records import CAST, RENAMED, UNCHANGED, UNKNOWN, Start
from utils.lineage_walk import T1, T2, T3, LineageError, walk
from viz_factory import rows_not_drawn as rnd
from viz_factory.errors import NO_ROW_SENTENCE

logger = logging.getLogger(__name__)

NOT_COUNTED = "The app could not count the rows that are not drawn in this plot."
_NAMES_SHOWN = 5
_NO_COLOUR_GIVEN = "and the recipe gives missing values no colour"
ADDED_TO_COMPLETE = "a line was added there to complete the ids"


def show_rows_words(one: bool) -> str:
    """The words of the button that shows the rows of a line, in HOME and in BLUEPRINT; `one`: the line names one row. PROVISIONAL words."""
    return "Show this row" if one else "Show these rows"


def no_line_words(number: int, table: str) -> str:
    """Of rows already spoken of, how many are there with no line of `table`: the one sentence for HOME's trial box and for the line under a figure. It says what the table
    lacks, never that the row was made by the app: in a joined table the other columns of such a row are measured."""
    return f"{number} of them: table {table} has no line for {_is(number, 'it', 'them')} ({ADDED_TO_COMPLETE})."


@dataclass(frozen=True)
class Origin:
    """Where a column of a plot's table comes from: "table" (one table's own column, with that table's marker), "step" (a
    step of the recipe made or changed it) or "unknown" (the app cannot tell)."""
    kind: str
    table: str = ""
    marker: str = ""


_UNKNOWN = Origin("unknown")

# For a line of rows lost for one cause: why no step "has a value" is offered ("" = it can be). Every cause of `rows_not_drawn` is here (tested), so that a new one gets its own true line.
NO_REMOVAL_OF_CAUSE = {
    rnd.NO_VALUE: "",
    rnd.NO_COLOUR: "colour",
    rnd.INFINITE: "value",
    rnd.AXIS: "value",
    rnd.LIMITS: "value",
    rnd.NOT_IN_SCALE: "value",
    rnd.OUTSIDE_BINS: "value",
    rnd.ONE_VALUE: "value",
    rnd.EMPTY_PANEL: "panel",
    rnd.ALONE: "value",
    rnd.OTHER: "other",
}


@dataclass(frozen=True)
class Cause:
    """Why rows of one line are not drawn: `kind` is a cause of `rows_not_drawn` (`rnd.NO_VALUE`, ...), "zoom" or "too_few" (a trend line with no band);
    `columns` are the columns the cause speaks of (none for a zoom or a group)."""
    kind: str
    columns: tuple = ()


@dataclass(frozen=True)
class Line:
    """One sentence, or one group of sentences, under a figure, and the rows (positions in the plot's table) it is about."""
    text: str
    rows: tuple[int, ...] = ()
    causes: tuple[Cause, ...] = ()
    why_not_counted: str = ""   # set on the line that says the rows could not be counted: the reason, for the run record (of an error its kind only; the log has its text)
    can_remove: tuple = ()      # the columns a removal step can act on: their empty values are the only cause of the line, no layer draws the rows and no line is broken at them (D-1854), or
                                # the figure is refused for their values (`keep`, D-1859). The figure is calculated again
                                # without the rows: its axes, categories, panels, colours, sizes and jittered points can still change
    no_removal: str = ""        # where `can_remove` is empty, why: a value of `NO_REMOVAL_OF_CAUSE`, or "reasons" (several causes), "broken", "layer", "partly" (each row has one of its two
                                # marks) or "shape" (the line is about a shape calculated from several rows: whether any of it is drawn is not said), "axis" (no condition is known for what this axis holds)
                                # or "polygon" (the rows are corners of a shape)
    keep: tuple = ()            # for a figure refused for values an axis has no place for: the conditions (operator, value, ends) a step could keep rows by, the first exact one is used; empty: "has a value"


def column_origins(graph, plans, markers: Mapping, place: str, columns: Sequence[str]) -> dict[str, Origin]:
    """The origin of each of `columns` at the place `place` (a node id such as "T1:J"), by the lineage walk.

    `markers` is `resolve_markers(recipe)`. What the walk cannot follow is "unknown", never a guess."""
    found: dict[str, Origin] = {}
    for column in columns:
        try:
            result = walk(graph, plans, Start(place, column), levels=(T1, T2, T3), kind="filter")
        except LineageError:
            found[column] = _UNKNOWN
            continue
        here = {_origin(o, markers) for line in result.lines if line.is_start for o in line.occurrences if o.name == column}
        found[column] = here.pop() if len(here) == 1 else _UNKNOWN
    return found


def _origin(occurrence, markers: Mapping) -> Origin:
    if occurrence.how == UNKNOWN:
        return _UNKNOWN
    if occurrence.how not in (UNCHANGED, RENAMED, CAST) or len(occurrence.sources) != 1:
        return Origin("step")
    table = occurrence.sources[0].table
    return Origin("table", table, markers[table][0]) if table in markers else _UNKNOWN


def place_origins(raw: dict, graph, plans_of: Callable[[], object], place: str) -> Callable[[Sequence[str]], dict]:
    """The `origins_of` of `plot_lines` for one plot. The plan book is made only when a split is asked for. When it cannot
    be made or walked, the app cannot tell what the empty values are: the line then gives the number and no split."""
    def of(columns: Sequence[str]) -> dict:
        try:
            return column_origins(graph, plans_of(), resolve_markers(raw), place, columns)
        except Exception as error:
            logger.warning("the empty values of a plot could not be explained: %s", error)
            return {}
    return of


def has_no_row(plot) -> bool:
    """Whether the table of the figure has no row (after the filters of the plot). The figure then carries `no_row_line`, never a line about rows not drawn."""
    return len(plot.data) == 0


def no_row_line(reason: str = "") -> Line:
    """The sentence at a figure whose table has no row; `reason` says which audit step took the rows (`app/modules/no_row_reason.py`)."""
    return Line(f"{NO_ROW_SENTENCE} {reason}".strip())


def plot_lines(plot, origins_of: Optional[Callable[[Sequence[str]], dict]] = None) -> list[Line]:
    """The lines under the figure of `plot` (what `VizFactory.render` returned). Ask BEFORE the plot is drawn.

    It never raises: a line about the figure must not cost the figure. A failure gives the line that says the rows could
    not be counted, with the reason on the line."""
    try:
        if has_no_row(plot):   # the figure has `no_row_line` alone: there is no row to be drawn or not
            return []
        if rnd.nothing_can_be_lost(plot):
            return []
        return sentences(rnd.rows_not_drawn(plot), plot, origins_of)
    except Exception as error:
        logger.warning("the rows that a plot does not draw could not be counted", exc_info=True)
        return [Line(f"{NOT_COUNTED} Reason: the count failed inside the app.", why_not_counted=type(error).__name__)]


def sentences(count, plot, origins_of=None) -> list[Line]:
    """The lines for a count of `plot`. A layer that says `na_rm: true` is silent (D-1509)."""
    if not count.known:
        refused = [(layer, _of_unheld(layer, count.rows)) for layer in count.layers]
        if any(found for _, found in refused):   # the figure is refused: these rows are known, a count of the others says nothing
            return _by_layer(count, refused)
        return [Line(f"{NOT_COUNTED} Reason: {count.why_unknown}.", why_not_counted=count.error_kind or count.why_unknown)]
    said = []   # (layer, its lines)
    for layer in count.layers:
        refused = _of_unheld(layer, count.rows)
        if not layer.na_rm:
            said.append((layer, refused + _of_layer(_without_unheld(layer), count.rows, plot, origins_of)))
        elif refused:      # `na_rm` is about missing values: a figure that is refused for a value says it all the same
            said.append((layer, refused))
    return _by_layer(count, [(layer, [_without_removal_where_drawn(line, count) for line in found]) for layer, found in said])


def _by_layer(count, said: list) -> list[Line]:
    """The lines of the layers in `said` ((layer, its lines)) as they stand under the figure."""
    lines = [(layer, found) for layer, found in said if found]
    if not lines:
        return []
    if len(said) == len(count.layers) and len(lines) == len(said) and len({tuple(found) for _, found in lines}) == 1:
        return lines[0][1]   # every layer says the same about the same rows: once
    if len(count.layers) == 1:
        return lines[0][1]
    return [replace(line, text=f"{_layer_name(layer, count)}: {line.text}") for layer, found in lines for line in found]


def _without_removal_where_drawn(line: Line, count) -> Line:
    """No removal is offered when a layer still draws one of the rows, when the figure has a gap at one (removing the row would close it), or in a figure with a polygon
    (its rows are its corners: without one the shape is another). Question 150 is open on the first two."""
    if not line.can_remove:
        return line
    if line.keep:      # the figure is refused: nothing of it is drawn, so nothing can be joined or still be shown (D-1859)
        return line
    if any(layer.geom == "geom_polygon" for layer in count.layers):
        return replace(line, can_remove=(), no_removal="polygon")
    rows = set(line.rows)
    for layer in count.layers:
        lost = {row for loss in layer.losses for row in loss.rows}
        if rows & set(layer.broken):
            return replace(line, can_remove=(), no_removal="broken")
        if not rows <= lost:
            return replace(line, can_remove=(), no_removal="layer")
    return line


def _layer_name(layer, count) -> str:
    number = layer.number if layer.number is not None else count.layers.index(layer) + 1
    return f"{layer.geom.split('_', 1)[-1].replace('_', ' ').capitalize()} (layer {number})"


def _rows(n: int) -> str:
    return f"{n} row{'' if n == 1 else 's'}"


def _is(n: int, one: str = "is", many: str = "are") -> str:
    return one if n == 1 else many


def _column_words(columns: Sequence[str]) -> str:
    return " and ".join(dict.fromkeys(columns))


def _the_columns(columns: Sequence[str]) -> str:
    """ "the column y", "the columns x and y"."""
    return f"the column{'s' if len(set(columns)) > 1 else ''} {_column_words(columns)}"


def _rows_of(n: int, total: int) -> str:
    return f"{n} of {total} row{'' if total == 1 else 's'} {_is(n)}"


def _of_layer(layer, total: int, plot, origins_of) -> list[Line]:
    out: list[Line] = []
    losses = layer.losses
    if losses:
        out.append(_of_losses(layer, total, plot, origins_of))
    for lost in layer.marks_lost:
        cause = _cause_alone(lost.cause, lost.aesthetics, lost.columns or lost.aesthetics, layer, plot, (), lost.marks > 1)
        what = "Part of the shape of this layer is not drawn" if layer.marks_are_curve_points else (
            f"{lost.marks} of the {layer.marks} shapes this layer calculates {_is(lost.marks)} not drawn")
        if lost.cause == rnd.NO_COLOUR:   # a shape stands for several rows: the reader counts rows
            cause = cause.removeprefix("it has ").removeprefix("they have ")
            if lost.rows:
                what += f" ({len(lost.rows)} of {total} rows)"
        out.append(Line(f"{what}: {cause}.", lost.rows or (), (Cause(lost.cause, tuple(lost.columns or lost.aesthetics)),), no_removal="shape"))
    if layer.hidden_by_zoom:
        n = len(layer.hidden_by_zoom)
        out.append(Line(f"{_rows_of(n, total)} outside the part of the plot that is shown (a zoom written in the recipe). "
                        "Check the limits in the recipe.", layer.hidden_by_zoom, (Cause("zoom"),), no_removal="value"))
    for loss in layer.partly:
        n = len(loss.rows)
        out.append(Line(f"{_rows(n)} {_is(n, 'has', 'have')} only one of the two marks: no value in {_the_columns(loss.columns)}.",
                        loss.rows, (Cause(rnd.NO_VALUE, tuple(loss.columns)),), no_removal="partly"))
    for rows in layer.without_band:
        names, panels = _group_names(layer, plot, rows)
        of_group = f"the group {names[0]}" if len(names) == 1 else "one group"
        if not names and len(panels) == 1:
            of_group += f" in the panel {panels[0]}"
        out.append(Line(f"No band around the trend line of {of_group}: it has {_rows(len(rows))}, too few to calculate one.", rows, (Cause("too_few"),), no_removal="value"))
    return out


_AXIS_HOLDS = {      # what an axis with this transformation cannot hold, in words
    "log": "0 or below, or infinite", "sqrt": "below 0, or infinite", "": "infinite",
}
_FINITE = ("not_in", (float("inf"), float("-inf")), "both")   # tuples: a line is hashable


def _axis_kind(trans: str) -> Optional[str]:
    if trans.startswith("log"):
        return "log"
    if trans == "sqrt_trans":
        return "sqrt"
    return "" if trans in ("NoneType", "identity_trans", "reverse_trans", "pseudo_log_trans") else None   # pseudo_log holds 0 and values below 0


def _keeping(kind: Optional[str]) -> tuple:
    """The conditions that keep what an axis of this kind holds, to try in this order: the first one that removes exactly the rows of the line is used."""
    endless = float("inf")
    return {
        "log": (("gt", 0, "both"), _FINITE, ("between", (0, endless), "none")),
        "sqrt": (("ge", 0, "both"), _FINITE, ("between", (0, endless), "left")),
        "": (_FINITE,),
    }.get(kind, ())


def _of_unheld(layer, total: int) -> list[Line]:
    """One line for each column with values the axis has no place for: the figure is refused for them, and these are the rows to look at or take out (D-1859)."""
    out = []
    for one in layer.unheld:
        kind = _axis_kind(one.trans)
        holds = _AXIS_HOLDS.get(kind)
        what = f"the axis cannot show ({holds})" if holds else "the axis cannot show"
        n = len(one.rows)
        keep = _keeping(kind)
        out.append(Line(f"{n} of {total} row{'' if total == 1 else 's'} {_is(n, 'holds', 'hold')} a value in the column {one.column} that {what}. "
                        "The figure cannot be drawn with them.",
                        one.rows, (Cause(rnd.INFINITE if kind == "" else rnd.AXIS, (one.column,)),), can_remove=(one.column,) if keep else (), no_removal="" if keep else "axis",
                        keep=keep))
    return out


def _without_unheld(layer):
    """The layer without the losses that the lines of `_of_unheld` already tell: the same row is said once."""
    told = {(one.column, row) for one in layer.unheld for row in one.rows}
    if not told:
        return layer
    losses = []
    for loss in layer.losses:
        if loss.cause in (rnd.AXIS, rnd.INFINITE):
            rows = tuple(row for row in loss.rows if not any((column, row) in told for column in loss.columns))
            if rows:
                losses.append(replace(loss, rows=rows))
        else:
            losses.append(loss)
    return replace(layer, losses=tuple(losses))


def _broken_or_across(layer, rows: tuple) -> str:
    """What the figure shows at rows without a value, when it is more than that they are not there: a gap, or a shape drawn straight across. "" otherwise."""
    n = len(rows)
    geom = layer.geom
    shape = "band" if geom == "geom_ribbon" else "area" if geom in ("geom_area", "geom_density") else "line"
    broken, across = len(set(rows) & set(layer.broken)), len(set(rows) & set(layer.across))
    if broken:
        return f"the {shape} is broken there" if broken == n else f"the {shape} is broken at {broken} of them"
    if across and shape != "line":      # a line that runs on past a row is only a row that is not drawn
        return (f"the {shape} is drawn straight across {_is(n, 'it', 'them')}" if across == n else
                f"the {shape} is drawn straight across {across} of them")
    return ""


def _of_losses(layer, total: int, plot, origins_of) -> Line:
    losses = layer.losses
    rows = tuple(sorted(row for loss in losses for row in loss.rows))
    n = len(rows)
    detail = _split_detail(losses, plot, origins_of)
    causes = tuple(Cause(loss.cause, tuple(loss.columns)) for loss in losses)
    # an empty value in a curve, or one that breaks a line or an area, has a sentence of its own (D-1511): only where the figure shows it
    then = ""
    if len(losses) == 1 and losses[0].cause == rnd.NO_VALUE:
        then = (f"the curve is calculated without {_is(n, 'it', 'them')}" if layer.stat in ("stat_smooth", "stat_quantile")
                else _broken_or_across(layer, rows))
    if then:
        head = f"{_rows(n)} {_is(n, 'has', 'have')} no value in {_the_columns(losses[0].columns)}: {then}."
        return Line(" ".join([head, *detail]), rows, causes, **_removal_of(layer, losses))
    used = "used" if layer.kind == rnd.NOT_USED else "drawn"
    head = f"None of the {total} rows is {used}" if n == total and total > 1 else f"{_rows_of(n, total)} not {used}"
    if len(losses) == 1:
        loss = losses[0]
        tail = _cause_alone(loss.cause, loss.aesthetics, loss.columns, layer, plot, loss.rows, n > 1)
    else:
        tail = "; ".join(_cause_counted(loss, layer, plot) for loss in losses)
    if layer.kind == rnd.NOT_USED and any(loss.cause == rnd.LIMITS for loss in losses):
        tail += ", and left out of the calculation"
    text = f"{head}: {tail}."
    if any(loss.cause in (rnd.LIMITS, rnd.OUTSIDE_BINS) for loss in losses):
        text += " Check the limits in the recipe."
    return Line(" ".join([text, *detail]), rows, causes, **_removal_of(layer, losses))


def _removal_of(layer, losses) -> dict:
    """`can_remove` and `no_removal` of a line of losses. A column can be removed when all its rows are lost for an empty value; not where the figure has a gap at one of them
    (without the row it would be closed, which is another figure)."""
    causes = {loss.cause for loss in losses}
    if len(causes) > 1:
        return {"no_removal": "reasons"}
    why = NO_REMOVAL_OF_CAUSE.get(causes.pop(), "other")
    if why:
        return {"no_removal": why}
    if set(layer.broken) & {row for loss in losses for row in loss.rows}:
        return {"no_removal": "broken"}
    return {"can_remove": tuple(dict.fromkeys(column for loss in losses for column in loss.columns))}


def _cause_alone(cause: str, aesthetics, columns, layer, plot, rows, many: bool) -> str:
    """What follows "N of M rows are not drawn:" when all of them have one cause. `many`: more than one row or mark is told of."""
    column = _the_columns(columns or aesthetics)
    it_is, it_has = ("they are", "they have") if many else ("it is", "it has")
    if cause == rnd.NO_VALUE:
        return f"{it_has} no value in {column}"
    if cause == rnd.NO_COLOUR:
        return f"{it_has} no value in {column}, {_NO_COLOUR_GIVEN}"
    if cause == rnd.LIMITS:
        return f"{it_is} outside the axis limits you set"
    if cause == rnd.ONE_VALUE:
        names, panels = _group_names(layer, plot, rows)
        if not names:
            if len(panels) > 1:
                return f"groups in the panels {_listed(panels)} have only one value each, too few for this shape"
            where = f" in the panel {panels[0]}" if panels else ""
            return f"a group{where} has only one value, too few for this shape"
        if len(names) == 1:
            return f"the group {names[0]} has only one value, too few for this shape"
        return f"the groups {_listed(names)} have only one value each, too few for this shape"
    return {
        rnd.INFINITE: f"{column} {'hold' if len(set(columns or aesthetics)) > 1 else 'holds'} an infinite value",
        rnd.AXIS: f"the axis cannot show the value in {column}",
        rnd.NOT_IN_SCALE: f"the scale of the plot has nothing for the value in {column}",
        rnd.OUTSIDE_BINS: f"{it_is} outside the bins written in the recipe",
        rnd.EMPTY_PANEL: "the panel has no axis range",
        rnd.ALONE: f"{it_has} no neighbouring value to draw a line to",
    }.get(cause, "the app cannot tell why")


def _cause_counted(loss, layer, plot) -> str:
    """One part of "N of M rows are not drawn: 2 ...; 3 ...." """
    n = len(loss.rows)
    if loss.cause == rnd.NO_VALUE:
        return f"{n} {_is(n, 'has', 'have')} no value in {_the_columns(loss.columns or loss.aesthetics)}"
    if loss.cause == rnd.NO_COLOUR:
        return f"{n} {_is(n, 'has', 'have')} no value in {_the_columns(loss.columns)}, {_NO_COLOUR_GIVEN}"
    if loss.cause == rnd.LIMITS:
        return f"{n} {_is(n)} outside the axis limits you set"
    if loss.cause == rnd.ALONE:
        return f"{n} {_is(n, 'has', 'have')} no neighbouring value to draw a line to"
    return f"{n}: {_cause_alone(loss.cause, loss.aesthetics, loss.columns, layer, plot, loss.rows, n > 1)}"


def _split_detail(losses, plot, origins_of) -> list[str]:
    """What the empty values are, when the app can tell for every one of them (one column each)."""
    empty = [loss for loss in losses if loss.cause == rnd.NO_VALUE]
    if not empty or origins_of is None or any(len(set(loss.columns)) != 1 for loss in empty):
        return []
    origins = origins_of(tuple(dict.fromkeys(loss.columns[0] for loss in empty)))
    data = plot.data
    added: dict[str, int] = {}
    in_data = made = 0
    for loss in empty:
        origin = origins.get(loss.columns[0], _UNKNOWN)
        if origin.kind == "step":
            made += len(loss.rows)
            continue
        if origin.kind != "table" or origin.marker not in data.columns:
            return []
        marker = data[origin.marker].iloc[list(loss.rows)]
        lacking = marker.isna()
        made += int(lacking.sum())   # the join found no partner for this row
        true = int(marker[~lacking].astype(bool).sum())
        if true:
            added[origin.table] = added.get(origin.table, 0) + true
        in_data += int((~lacking).sum()) - true
    parts = [no_line_words(n, table) for table, n in added.items()]
    if in_data:
        parts.append(f"{in_data} {_is(in_data)} empty in the data.")
    if made:
        parts.append(f"{made} {_is(made, 'has', 'have')} no value because a step of the recipe gives none.")
    return parts


def _listed(names: list[str]) -> str:
    if len(names) <= _NAMES_SHOWN:
        return ", ".join(names)
    return f"{', '.join(names[:_NAMES_SHOWN])} and {len(names) - _NAMES_SHOWN} others"


def _group_names(layer, plot, rows) -> tuple[list[str], list[str]]:
    """The names of the groups plotnine draws that hold `rows`, and the panels they are in (a column and its value). A group
    name has the panel when the plot has facets. Without a value that splits the groups there are no names, only panels."""
    if not rows:
        return [], []
    split = layer.split_by.loc[list(rows)].reset_index(drop=True)
    facets = [name for name in dict.fromkeys(rnd.facet_columns(plot.facet)) if name in plot.data.columns]
    panel_of = plot.data[facets].iloc[list(rows)].reset_index(drop=True)
    panels = [", ".join(f"{name} = {rnd.value_words(one)}" for name, one in zip(facets, line))
              for line in panel_of.itertuples(index=False, name=None)] if facets else [""] * len(rows)
    if not len(split.columns):
        return [], [panel for panel in dict.fromkeys(panels) if panel]
    names = [" / ".join(rnd.value_words(one) for one in line) for line in split.itertuples(index=False, name=None)]
    found = dict.fromkeys(zip(names, panels))
    return [f"{name} in the panel {panel}" if panel else name for name, panel in found], []
