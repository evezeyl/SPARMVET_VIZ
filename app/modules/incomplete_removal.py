# engine: python-polars (counts, in the table of each figure, the rows a condition would still remove, and lists the ids that remain beside a removed one)
"""The note "incomplete removal" beside the sample counts of the right panel in Audit mode (D-1650, D-1266, D-0149; Eve's answers to questions 322, 367, 368 and 412; words PROVISIONAL).

PURPOSE (the rule, with its reason). The problem: a removal written at one place does not change a table beside it, so a figure can still hold the rows the user removed. The context: a user can
want that (a poor sample stays in the quality control and is removed from the results), so it is never called a mistake; and a removal at the wrong place is hard to see afterwards. What it
protects: the figure. The note only informs and blocks nothing, and it never just disappears while a row condition is committed: it ends as one short line that says what was checked and what
cannot be checked. An observation removed by its id is removed as early as possible (the lowest level), so that the removal carries forward.

(a) FOR EACH CONDITION, THE DATA OF EVERY FIGURE. The unit is the CONDITION, not the audit step: steps that write the same condition (the same operator and values on the same column, or on the
column the lineage walk links to it under another name) are one. The conditions are those of ALL committed row steps, whatever table is shown. For every plot of the recipe the table the figure is
drawn from, as it is now (audited where an audit step changes it, else original), is read and one of three outcomes follows:
  - holds: the condition would still remove rows there (rows, the samples they belong to, and apart the rows that only match because the column has no value, `na: remove`, D-0167);
  - clean: the column is there and no row matches;
  - cannot be checked, with the reason: the table has no such column, the walk cannot follow the column to the figure (never followed by its name alone), the condition cannot take the column
    there, the table cannot be read, or the figure is beyond the bound. Never counted as clean.
A figure that cannot be checked because the column is not followed (or was removed on the way), and whose table has a column of the same name, says so as a fact (`NotChecked.same_name`): the
same name is not proof of the same thing, so it is not counted as holding rows and no place is named for it; the user looks at it.

A FIGURE WHOSE TABLE HAS NO COLUMN OF THE CONDITION (a count, a total) can still count the removed rows, so it is never passed over. On each path back from the figure the first place that has
the column (by the name the walk proves) is looked at, as it is now (`_nearest_places`): all of them still hold rows the condition removes: the figure may still count them, and it is one of the
figures to act on; none does, and every side its rows come from has the column (`_row_parents`: a join can take it from a side that only adds columns):
it does not count them; else (they differ, a table on the way has a column of that name the walk does not link or cannot be read, no path holds it): the app cannot
tell, and says so. "May": a step inside the counting table can drop those rows before it counts. No table is built for this: the places of the recipe are read as they are.

The column in a figure's table is the one the lineage walk (`utils.lineage_walk.walk`, the walk of the audit dialog) gives for that figure from the places the condition is written at.

(b) WHERE TO ACT. For the figures that hold rows, the places upstream of them, in the order of the recipe (tier 1 before tier 2 before tier 3), whose table still holds matching rows and where a
step can be written: the earliest ones (a place is not named when a place before it on the same path holds rows). A figure with none is said to have none. The metadata table is never a place.

THE WORDS are short where they are always shown (how many figures hold the rows or may count them, that it can be right, the first places, the figures to look at because their table has a
column of the same name, any other reason, the totals the app cannot tell about, and the number of totals that do not count them) and full in "All places" (the conditions written out, every
figure with its rows or reason, how to remove them, what the note does not check). Every figure named can be clicked. A reason is said once for its group. On a table no audit step reaches, the words do not speak of a step there.

THE BOUNDS protect the right panel from a wait: at most `MAX_FIGURES_CHECKED` figures per condition and `MAX_CONDITIONS_CHECKED` conditions. What is beyond them is said, and the end line
"No checked figure holds rows ..." is never written for a condition with a figure that was left out by a bound.

(c) LOOK-ALIKE IDS REMAIN. After the committed steps, ids of the table shown still look like an id that the steps removed ("S2" removed, " S2" or "s2" remain). The groups come from the SHARED
check of the id warning (`utils.value_variants.variant_groups`, D-1287, one function for HOME and TEST_LAB): only the keyed kinds, never the similar-spelling guess, so a remaining id is named only
when it differs from the removed one by a named kind of difference. The sentence says what the data holds; it blames nobody.

Pure: no Shiny, no file. The tables are handed in by the caller (`figure_table`, a plot id to its lazy table; `place_table`, a place to its lazy table).

Consumed by: app/handlers/home_theater.py (`_incomplete_at`); app/handlers/audit_stack.py draws the note it returns under the counts line. If deleted: the panel loses the note.

# @deps
# provides: function:check_conditions, function:note_of, class:Note, class:Condition, class:FigureRows, class:NotChecked, function:lookalikes_remaining, function:lookalike_sentence, class:LookAlikes
# consumes: app/modules/audit_readers.py (worked_out_over_rows), libs/utils/src/utils/filter_values.py (FilterValueError), libs/utils/src/utils/lineage_walk.py (walk), libs/utils/src/utils/value_variants.py (variant_groups, KINDS, spelled), app/modules/t3_audit_engine.py (_apply_filter_rows, describe_filter)
# consumed_by: app/handlers/home_theater.py (the Note it returns is drawn by app/handlers/audit_stack.py), app/tests/test_incomplete_removal.py
# doc: .claude/design/home_audit_steps.md (C3), .claude/design/home_guardrails.md
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import polars as pl

from utils.entity_words import EntityWords
from utils import action_names, value_variants as vv
from utils.filter_values import FilterValueError
from utils.lineage_records import T1, T2, T3, TICK, Start
from utils.lineage_walk import LineageError, walk
from utils.recipe_graph import RecipeGraph
from app.modules.audit_readers import worked_out_over_rows
from app.modules.t3_audit_engine import _apply_filter_rows, describe_filter

ROW_STEP_TYPES = ("filter_row", "exclusion_row")     # the committed steps that remove rows by a condition
NAMED = 3                    # places or ids named in a sentence before "and N more" (the same few as `value_variants.LINE_LIMIT`)
FIGURES_NAMED = 2            # PROVISIONAL: the figures named in the box before "and N more" (at most 3; 2 keeps the box short on the narrow panel); "All places" names all
PLACES_NAMED = 2             # PROVISIONAL: the places listed under "start at" before "and N more" (answer 412: the earliest places)
MAX_FIGURES_CHECKED = 40     # PROVISIONAL: the most figures whose table is read for one condition, a bound on the wait of the right panel
MAX_CONDITIONS_CHECKED = 8   # PROVISIONAL: the most different conditions that are checked

# why a figure cannot be checked (PROVISIONAL words)
NOT_FOLLOWED = "the app cannot follow the column to it"
NOT_FIT = "the condition does not fit the column there"
NOT_READ = "its table could not be read"
OVER_FIGURES = f"only the first {MAX_FIGURES_CHECKED} figures are checked"


def no_column(column: str) -> str:
    return f"its table has no column {column}"


# how to remove the rows at a named place (PROVISIONAL words); said in "All places"
HOW_SENTENCE = "Choose one of these places in Path of the data, press Show, and try the same condition. Its lineage shows which figures it reaches."
# what the note does not check (PROVISIONAL words); said once, in "All places" of every note that has a condition
LIMIT_SENTENCE = ("Only figures are checked. Totals and scores computed before the place of a step still include the removed rows and are not checked; "
                  "original tables are exported as they are.")
RIGHT_SENTENCE = "This can be right, for example for quality control."
START_HEADING = "To remove them there too, start at"      # the places written after it are the earliest ones where the condition can be added too (answer 412)


@dataclass(frozen=True)
class FigureRows:
    """A figure whose table still holds rows the condition removes: `column` its name there, the rows, the samples they belong to (None without an entity id column) and `empty`, the rows among them
    that match only because the column has no value."""
    plot: str
    column: str
    rows: int
    samples: Optional[int]
    empty: int = 0
    first_ids: Tuple[str, ...] = field(default=(), compare=False)      # up to two ids of those samples: tells one sample from several over the figures


@dataclass(frozen=True)
class NotChecked:
    """A figure that was not judged, with the reason (one of the words above): said, never counted as clean. `same_name` is the name of a column its table has that is called like the column of the
    condition although the lineage does not link the two ("" when it has none): a fact to look at, never taken as the same column."""
    plot: str
    why: str
    same_name: str = ""


@dataclass(frozen=True)
class Condition:
    """One condition checked: `decision` the id of the first step that writes it, `words` how it reads in full and `short` without the words about rows with no value, `column` the column of the step; the figures that hold rows, the number of clean figures,
    the figures not checked, `places` where to act (earliest first) and `no_place` the holding figures that have none. `skipped` is True for a condition beyond the bound: nothing was read."""
    decision: str
    words: str
    column: str
    holds: Tuple[FigureRows, ...] = ()
    clean: int = 0
    not_checked: Tuple[NotChecked, ...] = ()
    places: Tuple[str, ...] = ()
    no_place: Tuple[str, ...] = ()
    skipped: bool = False
    counted: Tuple[str, ...] = ()           # figures without the column whose nearest tables with it all still hold rows the condition removes: they may still be counted there
    totals_clean: Tuple[str, ...] = ()      # figures without the column whose nearest tables with it hold none: they do not count them
    unknown: Tuple[str, ...] = ()           # figures without the column for which the app cannot tell
    short: str = ""
    on_id: bool = False      # the condition is on an entity id column of the recipe, under one of the names it has where it is written
    one: bool = False      # one sample is known to be removed: an id condition that names one value to remove, and that value is seen still there or counted
    read_fault: bool = False      # a read of a table failed: what is said may be different at the next read


@dataclass(frozen=True)
class Figure:
    """A figure named in the note: its plot id (the page shows that figure when the name is clicked), the name "Path of the data" writes and what is said after it ("All places" only)."""
    plot: str
    name: str
    tail: str = ""

    def __str__(self) -> str:
        return self.name + self.tail


@dataclass(frozen=True)
class Part:
    """One short part of a block of the note: `head` the bold line ("" for a part that is one plain sentence), `lines` its plain lines, `places` the places (written in one line), `figures` the
    figures named (a click shows one), `more` how many figures are not named, `after` the lines under them."""
    head: str = ""
    lines: Tuple[str, ...] = ()
    places: Tuple[str, ...] = ()
    after: Tuple[str, ...] = ()
    figures: Tuple[Figure, ...] = ()
    more: int = 0

    def rest(self) -> str:
        return f" and {self.more} more" if self.more else ""

    def places_line(self) -> str:
        return "; ".join(self.places) + self.rest() if self.places else ""

    def names(self) -> Tuple[str, ...]:
        """The figures named, one to a line; the last says how many more there are."""
        return tuple(f.name + (self.rest() if i == len(self.figures) - 1 else "") for i, f in enumerate(self.figures))

    def text(self) -> Tuple[str, ...]:
        """The lines of the part in the order shown; the places are written after the head, on the same line."""
        head = f"{self.head} {self.places_line()}" if self.places else self.head
        return tuple(line for line in (head, *self.lines, *self.names(), *self.after) if line)


@dataclass(frozen=True)
class Block:
    """One box of the note: `title` the condition it is about ("" when there is only one), and its parts."""
    parts: Tuple[Part, ...]
    title: str = ""

    def text(self) -> Tuple[str, ...]:
        """The lines of the block in the order shown."""
        head = [self.title] if self.title else []
        return tuple(head + [line for p in self.parts for line in p.text()])


@dataclass(frozen=True)
class Note:
    """The words of the note under the counts line: `blocks` the short boxes that are always shown (one for each condition with something to say),
    `listed` the full account the user can open ("All places"): (heading, lines); a line that is a `Figure` is a figure the user can click."""
    blocks: Tuple[Block, ...]
    listed: Tuple[Tuple[str, Tuple[Any, ...]], ...] = ()
    lookalikes: str = ""
    warnings: Tuple[str, ...] = ()      # what the title of the folded samples box must still say (item 584)

    def __bool__(self) -> bool:
        return bool(self.blocks or self.lookalikes)


@dataclass(frozen=True)
class LookAlikes:
    """The ids that remain and look like a removed one: `pairs` are (remaining id, removed id it looks like), sorted by the remaining id."""
    column: str
    pairs: Tuple[Tuple[str, str], ...]


def is_row_step(node: Dict[str, Any]) -> bool:
    return node.get("node_type") in ROW_STEP_TYPES and bool((node.get("params") or {}).get("column"))


@dataclass
class _Written:
    """One condition of the committed row steps: the id and parameters of the first step that writes it, and every (place, column there) it is written at."""
    decision: str
    params: Dict[str, Any]
    written: List[Tuple[str, str]]


def _same_values(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    return all(a.get(k) == b.get(k) for k in ("op", "value", "na", "closed"))


def _walk(graph: RecipeGraph, plans: Any, place: str, column: str) -> Optional[Any]:
    """The walk from the column `column` of the written place, or None when the walk cannot run from there."""
    if not graph.has_node(place):
        return None
    try:
        return walk(graph, plans, Start(place, column), levels=(T1, T2, T3), kind="filter")
    except LineageError:
        return None


def _conditions(graph: RecipeGraph, plans: Any, committed: Sequence[Dict[str, Any]], written_of: Callable[[str], Sequence[str]]) -> List[_Written]:
    """The different conditions of the committed row steps, in the order committed, each with every place it is written at. Two steps write the same condition when operator and values are equal and
    the column is the same: the same name, or the name the walk gives that column at the other step's place."""
    out: List[_Written] = []
    linked: Dict[int, set] = {}      # the (place, column) the walk of a condition leads to, by the condition

    def holds(index: int, condition: _Written, params: Dict[str, Any], places: Sequence[str]) -> bool:
        if not _same_values(condition.params, params):
            return False
        if params["column"] == condition.params["column"]:
            return True
        if index not in linked:
            walks = [_walk(graph, plans, place, column) for place, column in condition.written]
            linked[index] = {(line.place, o.name) for w in walks if w is not None for line in w.lines for o in line.occurrences}
        return any((place, params["column"]) in linked[index] for place in places)

    for node in committed:
        if not is_row_step(node):
            continue
        params = dict(node.get("params") or {})
        places = list(written_of(str(node.get("id"))))
        at = [(place, params["column"]) for place in places]
        for index, condition in enumerate(out):
            if holds(index, condition, params, places):
                condition.written += [w for w in at if w not in condition.written]
                break
        else:
            out.append(_Written(str(node.get("id")), params, at))
    return out


class _Followed:
    """The column of one condition in the lineage, from every place it is written at: `name(node)` the one name it has at a place or figure that the walk proves (None otherwise)."""

    def __init__(self, graph: RecipeGraph, plans: Any, written: Sequence[Tuple[str, str]]) -> None:
        names: Dict[str, set] = {}
        for place, column in dict.fromkeys(written):
            found = _walk(graph, plans, place, column)
            if found is None:
                continue
            for line in found.lines:
                if line.state == TICK and len({o.name for o in line.occurrences}) == 1:
                    for node in (line.place, *line.covers):
                        names.setdefault(node, set()).add(line.occurrences[0].name)
        self._names = names

    def name(self, node: str) -> Optional[str]:
        found = self._names.get(node, set())
        return next(iter(found)) if len(found) == 1 else None


@dataclass(frozen=True)
class _Matching:
    rows: int
    samples: Optional[int]
    empty: int
    first_ids: Tuple[str, ...] = ()


class _NotJudged(Exception):
    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def _matching(read: Callable[[], Any], params: Dict[str, Any], column: str, id_columns: Sequence[str], faults: Tuple[type, ...], unread: List[bool]) -> _Matching:
    """The rows of one table that the condition would remove, or `_NotJudged` with the reason."""
    try:
        before = read()
        names = before.collect_schema().names()
        if column not in names:
            raise _NotJudged(no_column(column))
        total = int(before.select(pl.len()).collect().item())
    except faults:
        unread.append(True)
        raise _NotJudged(NOT_READ) from None
    try:
        kept = _apply_filter_rows(before, [{**params, "column": column}])
        rows = total - int(kept.select(pl.len()).collect().item())
        if rows == 0:
            return _Matching(0, None, 0)
        nothing = pl.col(column).is_null()
        empty = int(before.filter(nothing).select(pl.len()).collect().item()) - int(kept.filter(nothing).select(pl.len()).collect().item())
        samples, first_ids = None, ()
        usable = [c for c in id_columns if c in names]
        if usable:                       # the samples the removed rows belong to: the ids whose number of rows goes down
            def per_id(lazy: Any, label: str) -> Any:
                return lazy.select(pl.col(usable[0]).cast(pl.String).alias("_id")).drop_nulls().group_by("_id").len(label)
            joined = per_id(before, "_before").join(per_id(kept, "_after"), on="_id", how="left")
            gone = joined.filter(pl.col("_after").is_null() | (pl.col("_after") < pl.col("_before"))).select("_id").collect()
            samples, first_ids = gone.height, tuple(gone["_id"].head(2).to_list())
    except (FilterValueError, pl.exceptions.PolarsError):
        raise _NotJudged(NOT_FIT) from None
    return _Matching(rows, samples, empty, first_ids)


def _same_name(read: Callable[[], Any], called: Sequence[str], faults: Tuple[type, ...], unread: List[bool]) -> Optional[str]:
    """The first of the names of the condition's column that the table also has, "" when it has none, None when the table cannot be read."""
    try:
        names = read().collect_schema().names()
    except faults:
        unread.append(True)
        return None
    return next((c for c in called if c in names), "")


def _nearest_places(graph: RecipeGraph, followed: _Followed, called: Sequence[str], plot: str, place_table: Callable[[str], Any], faults: Tuple[type, ...],
                    columns_of: Dict[str, Optional[Sequence[str]]], on_id: bool, unread: List[bool]) -> Optional[List[str]]:
    """For a figure whose table has no column of the condition: on each path back from it, the first place where the column is (by the name the lineage walk proves there), so that what the figure
    was counted from can be looked at. None when that cannot be told: a table on the way has a column of the same name the walk does not link (a join the app does not follow), cannot be read, or
    no path holds the column, or (for a sample id) a path ends without it at a table that declares a sample id. Any other path with no such column is left out. Only the
    places of the recipe are looked at (never the source file, never the metadata). `columns_of` keeps the columns of a place read once."""
    places = set(graph.places())
    found: List[str] = []
    seen: set = set()
    stack = [p for p in graph.parents(f"P:{plot}") if p in places]
    while stack:
        place = stack.pop(0)
        if place in seen:
            continue
        seen.add(place)
        if place not in columns_of:
            columns_of[place] = _columns(lambda p=place: place_table(p), faults, unread)
        names = columns_of[place]
        if names is None:
            return None
        column = followed.name(place)
        if column is not None and column in names:
            found.append(place)
        elif any(c in names for c in called):
            return None
        else:
            above = [p for p in graph.parents(place) if p in places]
            if not above and on_id and graph.declared_entity_keys(graph.node(place).table):
                return None          # a table of samples that lost the column: what was counted from it cannot be looked at
            stack.extend(above)
    return found or None


def _columns(read: Callable[[], Any], faults: Tuple[type, ...], unread: List[bool]) -> Optional[Sequence[str]]:
    """The columns of a table, None when it cannot be read."""
    try:
        return read().collect_schema().names()
    except faults:
        unread.append(True)
        return None


_JOINS = (action_names.JOIN, action_names.JOIN_ASOF, action_names.JOIN_WHERE)


def _row_parents(graph: RecipeGraph, place: str, places: set) -> List[str]:
    """The places the rows of a place come from. For a joined table: the first table of its `from:`, then by each join step: a left, semi or anti join and the as-of join add columns only; a right
    join takes its rows from the joined table alone; every other join (inner, full, cross, on conditions) takes them from both. A join with no `how` is an inner join."""
    above = [p for p in graph.parents(place) if p in places]
    if len(above) < 2:
        return above
    rows = [above[0]]
    for step in graph.node(place).steps:
        action = step.get("action")
        if action not in _JOINS:
            continue
        how = "left" if action == action_names.JOIN_ASOF else "inner" if action == action_names.JOIN_WHERE else str(step.get("how") or "inner")
        other = f"T1:{step.get('right_ingredient')}"
        if how == "right":
            rows = [other]
        elif how not in ("left", "semi", "anti") and other not in rows:
            rows.append(other)
    return [p for p in rows if p in places]


def _totals(graph: RecipeGraph, followed: _Followed, called: Sequence[str], plots: Sequence[str], params: Dict[str, Any], place_table: Callable[[str], Any], id_columns: Sequence[str],
            faults: Tuple[type, ...], written: Sequence[Tuple[str, str]], unread: List[bool]) -> Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]:
    """(counted, clean, unknown) for the figures without the column: counted when every nearest place with the column still holds rows the condition removes, clean when none does, unknown
    when that cannot be told or when they differ (a count of a join that is not a place of its own: which side it counts is not known). A figure is clean only when, besides, every side its rows come
    from has the column up to its source, or the step is written on the way: a join can take the column from a side that only adds columns, and the rows of the other side are still counted.
    And only when it is proved that nothing it is built from was worked out from the rows before they were removed: a step is applied after the steps of its place, so a flag, a count, a rank or
    a choice of rows made there or before it still knows the removed rows (question 609)."""
    counted: List[str] = []
    clean: List[str] = []
    unknown: List[str] = []
    on_id = any(c in id_columns for c in called)
    columns_of: Dict[str, Optional[Sequence[str]]] = {}
    holding: Dict[Tuple[str, str], Optional[bool]] = {}
    carried: Dict[str, bool] = {}
    of_graph = set(graph.places())
    applied: Dict[str, str] = dict(written)
    made_before: Dict[str, bool] = {}

    def stale(plot: str, nearest: Sequence[str]) -> bool:
        """True when a value of the figure may have been worked out with the rows the step removes: at a place of the step or before it, or before the rows are gone on a part the step does
        not change (the recipe may have dropped them itself there, after working the value out). `nearest` are the places where the rows are seen to be absent: what is worked out after
        them cannot hold them."""
        look = set(graph.lineage_back(f"P:{plot}")) & set(applied)
        for near in nearest:
            look.update(p for p in [*graph.lineage_back(near), near] if p in of_graph and not set(graph.lineage_back(p)) & set(applied))
        for place in look:
            if place not in made_before:
                made_before[place] = worked_out_over_rows(graph, place)
            if made_before[place]:
                return True
        return False

    def holds(place: str, column: str) -> Optional[bool]:
        if (place, column) not in holding:
            try:
                holding[(place, column)] = _matching(lambda: place_table(place), params, column, id_columns, faults, unread).rows > 0
            except _NotJudged:
                holding[(place, column)] = None
        return holding[(place, column)]

    def carries(place: str) -> bool:
        """True when no row without the removed values' column can come through this place: the step is applied here or on every side above, or every source of its rows has the column."""
        if place not in carried:
            if place in applied and holds(place, followed.name(place) or applied[place]) is False:
                carried[place] = True
            elif above := _row_parents(graph, place, of_graph):
                carried[place] = all([carries(p) for p in above])
            else:
                if place not in columns_of:
                    columns_of[place] = _columns(lambda p=place: place_table(p), faults, unread)
                names = columns_of[place] or ()
                keys = graph.declared_entity_keys(graph.node(place).table) if on_id else ()
                carried[place] = followed.name(place) in names or any(c in names and c in keys for c in called)
        return carried[place]

    for plot in plots:
        places = _nearest_places(graph, followed, called, plot, place_table, faults, columns_of, on_id, unread)
        states = {holds(place, followed.name(place)) for place in places or ()}
        if states == {False} and (stale(plot, places) or not all([carries(p) for p in graph.parents(f"P:{plot}") if p in of_graph])):
            states = {None}
        (counted if states == {True} else clean if states == {False} else unknown).append(plot)
    return tuple(counted), tuple(clean), tuple(unknown)


def _removes_one_value(params: Dict[str, Any]) -> bool:
    """True for a condition that names one value to remove ("is not x", "is none of [x]"): no other condition says how many it removes."""
    value = params.get("value")
    return params.get("op") in ("ne", "not_in") and len(value if isinstance(value, (list, tuple)) else [value]) == 1


def check_conditions(graph: RecipeGraph, plans: Any, committed: Sequence[Dict[str, Any]], written_of: Callable[[str], Sequence[str]], figure_table: Callable[[str], Any],
                     place_table: Callable[[str], Any], id_columns: Sequence[str], faults: Tuple[type, ...] = (), max_conditions: int = MAX_CONDITIONS_CHECKED,
                     max_figures: int = MAX_FIGURES_CHECKED) -> List[Condition]:
    """For each condition of the committed row steps, what the figures hold now. `written_of(decision id)` gives the places the decision is written at. `figure_table(plot id)` gives the table the
    figure is drawn from as it is now (audited, else original), `place_table(node)` the same for a place. An exception of `faults` from reading one makes that figure "not checked" (the table itself
    tells the fault where it is shown); any other is not caught here (the caller tells it)."""
    out: List[Condition] = []
    places = graph.places()           # in the order of the recipe: a place comes after the places it is built from
    plots = graph.plots()
    for number, condition in enumerate(_conditions(graph, plans, committed, written_of), start=1):
        params = condition.params
        words = describe_filter(params["column"], params.get("op", "eq"), params.get("value"), params.get("na"), params.get("closed"))
        short = describe_filter(params["column"], params.get("op", "eq"), params.get("value"), None, params.get("closed"))
        if number > max_conditions:
            out.append(Condition(condition.decision, words, params["column"], skipped=True, short=short))
            continue
        followed = _Followed(graph, plans, condition.written)
        unread: List[bool] = []
        called = tuple(dict.fromkeys([params["column"], *(c for _, c in condition.written)]))      # the names the condition has where it is written
        holds: List[FigureRows] = []
        not_checked: List[NotChecked] = []
        clean = 0
        without: List[str] = []           # the figures whose table has no column of the condition
        for index, plot in enumerate(plots):
            node = f"P:{plot}"
            column = followed.name(node)
            if column is None:
                if index >= max_figures:      # not read, so nothing can be said of its columns
                    not_checked.append(NotChecked(plot, OVER_FIGURES))
                    continue
                same = _same_name(lambda p=plot: figure_table(p), called, faults, unread)
                if same is None:
                    not_checked.append(NotChecked(plot, NOT_READ))
                    continue
                if not same:
                    without.append(plot)
                    continue
                not_checked.append(NotChecked(plot, NOT_FOLLOWED, same))
                continue
            if index >= max_figures:
                not_checked.append(NotChecked(plot, OVER_FIGURES))
                continue
            try:
                found = _matching(lambda p=plot: figure_table(p), params, column, id_columns, faults, unread)
            except _NotJudged as told:
                if told.why == no_column(column) and not _same_name(lambda p=plot: figure_table(p), called, faults, unread):
                    without.append(plot)
                else:
                    not_checked.append(NotChecked(plot, told.why))
                continue
            if found.rows:
                holds.append(FigureRows(plot, column, found.rows, found.samples, found.empty, found.first_ids))
            else:
                clean += 1
        counted, totals_clean, unknown = _totals(graph, followed, called, without, params, place_table, id_columns, faults, condition.written, unread)
        act, no_place = _where_to_act(graph, places, followed, [*(f.plot for f in holds), *counted], params, place_table, id_columns, faults, unread)
        on_id = any(c in id_columns for c in called)
        out.append(Condition(condition.decision, words, params["column"], tuple(holds), clean, tuple(not_checked), act, no_place, short=short, on_id=on_id,
                             counted=counted, totals_clean=totals_clean, unknown=unknown, read_fault=bool(unread),
                             one=on_id and _removes_one_value(params) and bool(holds or counted)))      # nothing seen: the value may match nothing
    return out


def storable(conditions: Sequence[Condition]) -> bool:
    """True when the conditions may be kept until the steps or the data change."""
    return not any(c.read_fault for c in conditions)


def _where_to_act(graph: RecipeGraph, places: Sequence[str], followed: _Followed, holds: Sequence[str], params: Dict[str, Any], place_table: Callable[[str], Any],
                  id_columns: Sequence[str], faults: Tuple[type, ...], unread: List[bool]) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """(the places where to act, the holding figures with none): for each holding figure, the places it is built from whose table still holds matching rows, without those that come after another
    such place."""
    matches: Dict[str, bool] = {}

    def still(place: str) -> bool:
        if place not in matches:
            column = followed.name(place)
            try:
                matches[place] = column is not None and _matching(lambda: place_table(place), params, column, id_columns, faults, unread).rows > 0
            except _NotJudged:
                matches[place] = False
        return matches[place]

    act: set = set()
    none: List[str] = []
    for figure in holds:
        upstream = set(graph.lineage_back(f"P:{figure}"))
        found: List[str] = []
        for place in places:
            if place in upstream and not set(found) & set(graph.lineage_back(place)) and still(place):
                found.append(place)
        act.update(found)
        if not found:
            none.append(figure)
    return tuple(p for p in places if p in act), tuple(none)


def _some(items: Sequence[str], what: str = "") -> str:
    """The first few, then "and N more"."""
    more = len(items) - NAMED
    return "; ".join(items[:NAMED]) + (f" and {more} more{what}" if more > 0 else "")


def _plural(number: int, word: str) -> str:
    return f"{number} {word}{'s' if number != 1 else ''}"


def _rows_words(f: FigureRows, column: str, entity: EntityWords) -> str:
    what = _plural(f.rows, "row") + (f" of {entity.counted(f.samples)}" if f.samples is not None else "")
    if f.empty:
        what += f", {'all' if f.empty == f.rows else f.empty} with no value in {f.column}"
    if f.column != column:
        what += f", column {f.column} there"
    return what


def _not_checked_groups(item: Condition) -> Tuple[Dict[str, List[str]], Dict[str, List[str]]]:
    """The figures that were not judged, split by what the user can do: (column of the same name to its figures: look at them; reason to its figures: any other reason). Plot ids."""
    look: Dict[str, List[str]] = {}
    other: Dict[str, List[str]] = {}
    for n in item.not_checked:
        if n.same_name:
            look.setdefault(n.same_name, []).append(n.plot)
        else:
            other.setdefault(n.why, []).append(n.plot)
    return look, other


def _named(plots: Sequence[str], figure_name: Callable[[str], str]) -> Tuple[Tuple[Figure, ...], int]:
    return tuple(Figure(p, figure_name(p)) for p in plots[:FIGURES_NAMED]), max(0, len(plots) - FIGURES_NAMED)


def _thing(item: Condition, entity: EntityWords) -> str:
    return (entity.noun if item.one else entity.plural) if item.on_id else "rows"


def _several_held(holds: Sequence[FigureRows], on_id: bool) -> bool:
    """True when the figures that still hold what was removed show more than one entity (rows, for a condition on another column)."""
    ids = len({i for f in holds for i in f.first_ids}) if on_id else 0
    return ids > 1 or any((f.samples if on_id and f.samples is not None else f.rows) > 1 for f in holds)


def _removed(item: Condition, entity: EntityWords) -> Tuple[str, str]:
    """(what was removed, "is" or "are"), for a sentence about figures that show no rows of it: a number is said only when it is known."""
    if not item.on_id:
        return "the removed rows", "are"
    if item.one:
        return f"the removed {entity.noun}", "is"
    if _several_held(item.holds, True):
        return f"the removed {entity.plural}", "are"
    return "what was removed", "is"


def _capital(words: str) -> str:
    return words[:1].upper() + words[1:]


def _counted_part(item: Condition, figure_name: Callable[[str], str], entity: EntityWords) -> Part:
    figures, more = _named(item.counted, figure_name)
    return Part(f"{_capital(_removed(item, entity)[0])} may still be counted in {_plural(len(item.counted), 'figure')}", figures=figures, more=more)


def _not_checked_parts(item: Condition, figure_name: Callable[[str], str], entity: EntityWords) -> Tuple[Part, ...]:
    """The parts of the figures not judged, each reason said once: the figures to look at (named, clickable), any other reason, the figures that show totals the app cannot tell about, and one
    quiet line for the figures that show totals which do not count the removed rows."""
    look, other = _not_checked_groups(item)
    parts: List[Part] = []
    if look:
        plots = [p for found in look.values() for p in found]
        figures, more = _named(plots, figure_name)
        hold = "it holds" if len(plots) == 1 else "they hold"
        parts.append(Part(f"Look at {_plural(len(plots), 'figure')}", (f"The app cannot tell if {hold} the same {_thing(item, entity)}.",), figures=figures, more=more))
    for why, plots in other.items():
        figures, more = _named(plots, figure_name)
        parts.append(Part(lines=(f"{_plural(len(plots), 'figure')} not checked, {why}:",), figures=figures, more=more))
    if item.unknown:
        number = len(item.unknown)
        figures, more = _named(item.unknown, figure_name)
        what, be = _removed(item, entity)
        parts.append(Part(lines=(f"{_plural(number, 'figure')} {'shows' if number == 1 else 'show'} totals: the app cannot tell if {what} {be} counted in {'it' if number == 1 else 'them'}.",),
                          figures=figures, more=more))
    if item.totals_clean:
        number = len(item.totals_clean)
        parts.append(Part(lines=(f"{_plural(number, 'figure')} with totals {'does' if number == 1 else 'do'} not count {_removed(item, entity)[0]}.",)))
    return tuple(parts)


def _still_head(holds: Sequence[FigureRows], on_id: bool, entity: EntityWords, one_behind: bool = True) -> str:
    """The head of the box: what is still there, then in how many figures. "samples" is the word of the samples line of the panel; a condition on another column removes rows, not samples. One or
    several follows the number of samples (or rows) still there, never the number of figures: several when a figure holds several, or the figures hold different ones."""
    several = _several_held(holds, on_id)
    figures = len({f.plot for f in holds})
    if not several and not one_behind:
        return f"What was removed is still in {_plural(figures, 'figure')}"
    what = (entity.word(2 if several else 1) if on_id else f"row{'s' if several else ''}")
    return f"Removed {what} still in {_plural(figures, 'figure')}"


def _holding_block(item: Condition, title: str, figure_name: Callable[[str], str], place_name: Callable[[str], str], entity: EntityWords) -> Block:
    """The box of a condition with rows left in figures, or counted in them: in how many figures (and that it can be right), where to start removing them, what was not judged."""
    no_place = (f"No place to add the condition was found for {_plural(len(item.no_place), 'figure')}.",) if item.no_place else ()
    first = (RIGHT_SENTENCE,) + (() if item.places else no_place)
    parts: List[Part] = []
    if item.holds:
        parts.append(Part(_still_head(item.holds, item.on_id, entity), first))
    if item.counted:
        part = _counted_part(item, figure_name, entity)
        parts.append(part if item.holds else replace(part, lines=first))
    if item.places:
        parts.append(Part(START_HEADING, places=tuple(place_name(p) for p in item.places[:PLACES_NAMED]), after=no_place, more=max(0, len(item.places) - PLACES_NAMED)))
    parts.extend(_not_checked_parts(item, figure_name, entity))
    return Block(tuple(parts), title)


def _full_account(item: Condition, label: str, figure_name: Callable[[str], str], place_name: Callable[[str], str], entity: EntityWords) -> List[Tuple[str, Tuple[Any, ...]]]:
    """The groups of "All places" for one condition: the condition in full, the figures with their rows, where and how to remove them, what has no place, what was not judged. Every figure
    named can be clicked."""
    tail = f" ({label})" if label else ""

    def figures(plots: Sequence[str]) -> Tuple[Figure, ...]:
        return tuple(Figure(p, figure_name(p)) for p in plots)

    out: List[Tuple[str, Tuple[Any, ...]]] = [(f"Condition{tail}", (item.words,))]
    if item.holds:
        out.append((f"Figures that still hold rows{tail}", tuple(Figure(f.plot, figure_name(f.plot), f" ({_rows_words(f, item.column, entity)})") for f in item.holds)))
    if item.counted:
        out.append((f"Figures with totals that may still count {_removed(item, entity)[0]}{tail}", figures(item.counted)))
    if item.places:
        out.append((f"Where to remove them{tail}", tuple(place_name(p) for p in item.places)))
        out.append((f"How{tail}", (HOW_SENTENCE,)))
    if item.no_place:
        out.append((f"No place to add the condition was found for{tail}", figures(item.no_place)))
    look, other = _not_checked_groups(item)
    for column, plots in look.items():
        out.append((f"Look at these: the app cannot tell if their {column} holds the same ids{tail}", figures(plots)))
    for why, plots in other.items():
        out.append((f"Not checked, {why}{tail}", figures(plots)))
    if item.unknown:
        what, be = _removed(item, entity)
        out.append((f"Figures with totals: the app cannot tell if {what} {be} counted{tail}", figures(item.unknown)))
    if item.totals_clean:
        out.append((f"Figures with totals that do not count {_removed(item, entity)[0]}{tail}", figures(item.totals_clean)))
    return out


def _title_warnings(conditions: Sequence[Condition], lookalikes: str, entity: EntityWords) -> Tuple[str, ...]:
    """The short warnings of the title of the box of the counts, so that a fold hides none: in how many figures what was removed still is and in how many others it may still be counted (the two are
    different figures: a figure is counted only when its own table has no column of the condition), that not every figure could be checked, that ids like a removed one remain. PROVISIONAL words."""
    holds = {f.plot for c in conditions for f in c.holds}
    counted = {p for c in conditions for p in c.counted} - holds
    on_id = all(c.on_id for c in conditions if c.holds or c.counted)
    out: List[str] = []
    behind = [c for c in conditions if c.holds or counted.intersection(c.counted)]      # the conditions the line speaks of
    if holds:
        one_behind = len(behind) == 1 and (not counted or behind[0].one)
        out.append(_still_head([f for c in conditions for f in c.holds], on_id, entity, one_behind) + (f"; may still be counted in {len(counted)} other{'s' if len(counted) != 1 else ''}" if counted else ""))
    elif counted:
        said = _removed(behind[0], entity)[0] if len(behind) == 1 else "the removed rows" if not any(c.on_id for c in behind) else "what was removed"
        out.append(f"{_capital(said)} may still be counted in {_plural(len(counted), 'figure')}")
    if any(c.skipped or c.not_checked or c.unknown or not (c.holds or c.counted or c.clean or c.totals_clean) for c in conditions):
        out.append("Not every figure could be checked")
    if lookalikes:
        out.append("Ids that look like a removed one remain")
    return tuple(out)


def note_of(conditions: Sequence[Condition], lookalikes: Optional["LookAlikes"], figure_name: Callable[[str], str], place_name: Callable[[str], str], here: bool = True, *,
            entity: EntityWords) -> Note:
    """The note: boxes that are always shown (for each condition with rows left in figures, their number, where to start and what was not checked; the conditions whose checked figures hold
    nothing, in one box; the conditions beyond the bound), the full account for "All places" (the conditions in full, the figures, the places, what is not checked) and the look-alike ids.
    `here` is False when no audit step reaches the table shown: the words then do not speak of "this step". With several conditions every box says which one it is about. An empty note is false."""
    checked = [c for c in conditions if not c.skipped]
    shorts = [c.short for c in conditions]
    labels = {id(c): "" if len(conditions) == 1 else c.short if shorts.count(c.short) == 1 else c.words for c in conditions}
    step = "this step" if here else "your step"
    blocks: List[Block] = []
    listed: List[Tuple[str, Tuple[Any, ...]]] = []
    ends: List[Condition] = []

    def said(line: str, title: str = "", item: Optional[Condition] = None) -> None:
        parts = (Part(lines=(line,)), *(_not_checked_parts(item, figure_name, entity) if item is not None else ()))
        blocks.append(Block(parts, title))

    for item in checked:
        label = labels[id(item)]
        listed.extend(_full_account(item, label, figure_name, place_name, entity))
        if item.holds or item.counted:
            blocks.append(_holding_block(item, label, figure_name, place_name, entity))
        elif any(n.why == OVER_FIGURES for n in item.not_checked):
            said(f"Only the first {MAX_FIGURES_CHECKED} figures are checked, so rows may remain in the others.", label)
        elif item.clean or item.totals_clean:
            ends.append(item)
        else:
            said("No figure could be checked.", label, item)
    if len(ends) == 1:
        label = labels[id(ends[0])]
        said("No checked figure holds rows it removes." if label else f"No checked figure holds rows {step} removes.", label, ends[0])
    elif ends:
        line = f"For {len(ends)} conditions ({'; '.join(labels[id(c)] for c in ends)}), no checked figure holds the rows they remove."
        cannot = [_not_checked_parts(c, figure_name, entity) for c in ends]
        if len(set(cannot)) == 1:
            parts = list(cannot[0])
        else:
            parts = [p for c, found in zip(ends, cannot) if found for p in (Part(labels[id(c)]), *found)]
        blocks.append(Block((Part(lines=(line,)), *parts)))
    skipped = [c for c in conditions if c.skipped]
    if skipped:
        said(f"Only the first {len(checked)} conditions are checked; {len(skipped)} more {'is' if len(skipped) == 1 else 'are'} not, so rows may remain.")
        listed.append(("Conditions that are not checked", tuple(c.words for c in skipped)))
    if conditions:
        listed.append(("What this note does not check", (LIMIT_SENTENCE,)))
    alike = lookalike_sentence(lookalikes) if lookalikes is not None else ""
    return Note(tuple(blocks), tuple(listed), alike, _title_warnings(conditions, alike, entity))


def lookalikes_remaining(before: Any, after: Optional[Any], id_columns: Sequence[str]) -> Optional[LookAlikes]:
    """The ids that remain in `after` and look like an id that is in `before` and not in `after`, by one of the keyed kinds of `utils.value_variants` (D-1287), or None when there are none, nothing was
    removed, or the table has no entity id column. Values are compared as text, as the sample counts and the audit log do."""
    if after is None:
        return None
    names_before, names_after = before.collect_schema().names(), after.collect_schema().names()
    usable = [c for c in id_columns if c in names_before]
    if not usable or usable[0] not in names_after:
        return None
    column = usable[0]

    def ids(lazy: Any) -> set:
        return set(lazy.select(pl.col(column).cast(pl.String).drop_nulls().unique()).collect()[column].to_list())

    ids_before, ids_after = ids(before), ids(after)
    removed = sorted(ids_before - ids_after)
    if not removed:
        return None
    where = {v: [("table", None)] for v in ids_before | ids_after}
    removed_set = set(removed)
    pairs: Dict[str, str] = {}
    for group in vv.variant_groups(where, vv.KINDS):
        gone = [m.value for m in group.members if m.value in removed_set]
        left = [m.value for m in group.members if m.value in ids_after]
        if gone and left:
            for value in left:
                pairs.setdefault(value, gone[0])
    if not pairs:
        return None
    return LookAlikes(column, tuple(sorted(pairs.items())))


def lookalike_sentence(found: LookAlikes) -> str:
    """(b): "The data holds ids that look like one the audit removed: ' S2' (like S2), 's2' (like S2). They were not removed, and the app changes no id." (PROVISIONAL words; a statement about the data)."""
    shown = ", ".join(f"`{vv.spelled(a)}` (like `{vv.spelled(b)}`)" for a, b in found.pairs[:NAMED])
    more = len(found.pairs) - NAMED
    tail = f" and {more} more" if more > 0 else ""
    return f"The data holds ids that look like one the audit removed: {shown}{tail}. They were not removed, and the app changes no id."
