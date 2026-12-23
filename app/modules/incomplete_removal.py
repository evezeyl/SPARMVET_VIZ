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
The column in a figure's table is the one the lineage walk (`utils.lineage_walk.walk`, the walk of the audit dialog) gives for that figure from the places the condition is written at.

(b) WHERE TO ACT. For the figures that hold rows, the places upstream of them, in the order of the recipe (tier 1 before tier 2 before tier 3), whose table still holds matching rows and where a
step can be written: the earliest ones (a place is not named when a place before it on the same path holds rows). A figure with none is said to have none. The metadata table is never a place.

THE BOUNDS protect the right panel from a wait: at most `MAX_FIGURES_CHECKED` figures per condition and `MAX_CONDITIONS_CHECKED` conditions. What is beyond them is said, and the end line
"No checked figure holds rows ..." is never written for a condition with a figure that was left out by a bound.

(c) LOOK-ALIKE IDS REMAIN. After the committed steps, ids of the table shown still look like an id that the steps removed ("S2" removed, " S2" or "s2" remain). The groups come from the SHARED
check of the id warning (`utils.value_variants.variant_groups`, D-1287, one function for HOME and TEST_LAB): only the keyed kinds, never the similar-spelling guess, so a remaining id is named only
when it differs from the removed one by a named kind of difference. The sentence says what the data holds; it blames nobody.

Pure: no Shiny, no file. The tables are handed in by the caller (`figure_table`, a plot id to its lazy table; `place_table`, a place to its lazy table).

Consumed by: app/handlers/home_theater.py (`_incomplete_at`); app/handlers/audit_stack.py draws the note it returns under the counts line. If deleted: the panel loses the note.

# @deps
# provides: function:check_conditions, function:note_of, class:Note, class:Condition, class:FigureRows, class:NotChecked, function:lookalikes_remaining, function:lookalike_sentence, class:LookAlikes
# consumes: libs/utils/src/utils/filter_values.py (FilterValueError), libs/utils/src/utils/lineage_walk.py (walk), libs/utils/src/utils/value_variants.py (variant_groups, KINDS, spelled), app/modules/t3_audit_engine.py (_apply_filter_rows, describe_filter)
# consumed_by: app/handlers/home_theater.py (the Note it returns is drawn by app/handlers/audit_stack.py), app/tests/test_incomplete_removal.py
# doc: .claude/design/home_audit_steps.md (C3), .claude/design/home_guardrails.md
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import polars as pl

from utils import value_variants as vv
from utils.filter_values import FilterValueError
from utils.lineage_records import T1, T2, T3, TICK, Start
from utils.lineage_walk import LineageError, walk
from utils.recipe_graph import RecipeGraph
from app.modules.t3_audit_engine import _apply_filter_rows, describe_filter

ROW_STEP_TYPES = ("filter_row", "exclusion_row")     # the committed steps that remove rows by a condition
NAMED = 3                    # figures, places or ids named in a sentence before "and N more" (the same few as `value_variants.LINE_LIMIT`)
MAX_FIGURES_CHECKED = 40     # PROVISIONAL: the most figures whose table is read for one condition, a bound on the wait of the right panel
MAX_CONDITIONS_CHECKED = 8   # PROVISIONAL: the most different conditions that are checked

# why a figure cannot be checked (PROVISIONAL words)
NOT_FOLLOWED = "the app cannot follow the column to it"
NOT_FIT = "the condition does not fit the column there"
NOT_READ = "its table could not be read"
OVER_FIGURES = f"only the first {MAX_FIGURES_CHECKED} figures are checked"


def no_column(column: str) -> str:
    return f"its table has no column {column}"


# what the note does not check (PROVISIONAL words); said once, under every note that has a condition
LIMIT_SENTENCE = ("Only figures are checked. Totals and scores computed before the place of a step still include the removed rows and are not checked; "
                  "original tables are exported as they are.")
RIGHT_SENTENCE = "That can be right, for example for quality control."


@dataclass(frozen=True)
class FigureRows:
    """A figure whose table still holds rows the condition removes: `column` its name there, the rows, the samples they belong to (None without an entity id column) and `empty`, the rows among them
    that match only because the column has no value."""
    plot: str
    column: str
    rows: int
    samples: Optional[int]
    empty: int = 0


@dataclass(frozen=True)
class NotChecked:
    """A figure that was not judged, with the reason (one of the words above): said, never counted as clean."""
    plot: str
    why: str


@dataclass(frozen=True)
class Condition:
    """One condition checked: `decision` the id of the first step that writes it, `words` how it reads, `column` the column of the step; the figures that hold rows, the number of clean figures,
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


@dataclass(frozen=True)
class Note:
    """The words of the note under the counts line, one block each, in the order they are shown. `listed` is the full list the user can open: (heading, lines); empty when the sentences already say everything."""
    sentences: Tuple[str, ...]
    listed: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()
    caveat: Tuple[str, ...] = ()
    lookalikes: str = ""

    def __bool__(self) -> bool:
        return bool(self.sentences or self.lookalikes)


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
    """The column of one condition in the lineage, from every place it is written at: `name(node)` the one name it has at a place or figure that the walk proves (None otherwise), `gone(node)` True
    when a step removed it on the way there, `lines` the ticked places (never a figure, never the metadata)."""

    def __init__(self, graph: RecipeGraph, plans: Any, written: Sequence[Tuple[str, str]]) -> None:
        names: Dict[str, set] = {}
        self._gone: set = set()
        for place, column in dict.fromkeys(written):
            found = _walk(graph, plans, place, column)
            if found is None:
                continue
            for line in found.lines:
                if line.state == TICK and len({o.name for o in line.occurrences}) == 1:
                    for node in (line.place, *line.covers):
                        names.setdefault(node, set()).add(line.occurrences[0].name)
            for gone in found.gone:
                self._gone.update((gone.place, *gone.covers))
        self._names = names

    def name(self, node: str) -> Optional[str]:
        found = self._names.get(node, set())
        return next(iter(found)) if len(found) == 1 else None

    def gone(self, node: str) -> bool:
        return node in self._gone


@dataclass(frozen=True)
class _Matching:
    rows: int
    samples: Optional[int]
    empty: int


class _NotJudged(Exception):
    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def _matching(read: Callable[[], Any], params: Dict[str, Any], column: str, id_columns: Sequence[str], faults: Tuple[type, ...]) -> _Matching:
    """The rows of one table that the condition would remove, or `_NotJudged` with the reason."""
    try:
        before = read()
        names = before.collect_schema().names()
        if column not in names:
            raise _NotJudged(no_column(column))
        total = int(before.select(pl.len()).collect().item())
    except faults:
        raise _NotJudged(NOT_READ) from None
    try:
        kept = _apply_filter_rows(before, [{**params, "column": column}])
        rows = total - int(kept.select(pl.len()).collect().item())
        if rows == 0:
            return _Matching(0, None, 0)
        nothing = pl.col(column).is_null()
        empty = int(before.filter(nothing).select(pl.len()).collect().item()) - int(kept.filter(nothing).select(pl.len()).collect().item())
        samples = None
        usable = [c for c in id_columns if c in names]
        if usable:                       # the samples the removed rows belong to: the ids whose number of rows goes down
            def per_id(lazy: Any, label: str) -> Any:
                return lazy.select(pl.col(usable[0]).cast(pl.String).alias("_id")).drop_nulls().group_by("_id").len(label)
            joined = per_id(before, "_before").join(per_id(kept, "_after"), on="_id", how="left")
            samples = int(joined.filter(pl.col("_after").is_null() | (pl.col("_after") < pl.col("_before"))).select(pl.len()).collect().item())
    except (FilterValueError, pl.exceptions.PolarsError):
        raise _NotJudged(NOT_FIT) from None
    return _Matching(rows, samples, empty)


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
        if number > max_conditions:
            out.append(Condition(condition.decision, words, params["column"], skipped=True))
            continue
        followed = _Followed(graph, plans, condition.written)
        holds: List[FigureRows] = []
        not_checked: List[NotChecked] = []
        clean = 0
        for index, plot in enumerate(plots):
            node = f"P:{plot}"
            column = followed.name(node)
            if column is None:
                not_checked.append(NotChecked(plot, no_column(params["column"]) if followed.gone(node) else NOT_FOLLOWED))
                continue
            if index >= max_figures:
                not_checked.append(NotChecked(plot, OVER_FIGURES))
                continue
            try:
                found = _matching(lambda p=plot: figure_table(p), params, column, id_columns, faults)
            except _NotJudged as told:
                not_checked.append(NotChecked(plot, told.why))
                continue
            if found.rows:
                holds.append(FigureRows(plot, column, found.rows, found.samples, found.empty))
            else:
                clean += 1
        act, no_place = _where_to_act(graph, places, followed, holds, params, place_table, id_columns, faults)
        out.append(Condition(condition.decision, words, params["column"], tuple(holds), clean, tuple(not_checked), act, no_place))
    return out


def _where_to_act(graph: RecipeGraph, places: Sequence[str], followed: _Followed, holds: Sequence[FigureRows], params: Dict[str, Any], place_table: Callable[[str], Any],
                  id_columns: Sequence[str], faults: Tuple[type, ...]) -> Tuple[Tuple[str, ...], Tuple[str, ...]]:
    """(the places where to act, the holding figures with none): for each holding figure, the places it is built from whose table still holds matching rows, without those that come after another
    such place."""
    matches: Dict[str, bool] = {}

    def still(place: str) -> bool:
        if place not in matches:
            column = followed.name(place)
            try:
                matches[place] = column is not None and _matching(lambda: place_table(place), params, column, id_columns, faults).rows > 0
            except _NotJudged:
                matches[place] = False
        return matches[place]

    act: set = set()
    none: List[str] = []
    for figure in holds:
        upstream = set(graph.lineage_back(f"P:{figure.plot}"))
        found: List[str] = []
        for place in places:
            if place in upstream and not set(found) & set(graph.lineage_back(place)) and still(place):
                found.append(place)
        act.update(found)
        if not found:
            none.append(figure.plot)
    return tuple(p for p in places if p in act), tuple(none)


def _some(items: Sequence[str], what: str = "") -> str:
    """The first few, then "and N more"."""
    more = len(items) - NAMED
    return "; ".join(items[:NAMED]) + (f" and {more} more{what}" if more > 0 else "")


def _plural(number: int, word: str) -> str:
    return f"{number} {word}{'s' if number != 1 else ''}"


def _rows_words(f: FigureRows, column: str) -> str:
    what = _plural(f.rows, "row") + (f" of {_plural(f.samples, 'sample')}" if f.samples is not None else "")
    if f.empty:
        what += f", {'all' if f.empty == f.rows else f.empty} with no value in {f.column}"
    if f.column != column:
        what += f", column {f.column} there"
    return what


def _cannot_words(item: Condition) -> str:
    """"4 figures cannot be checked (its table has no column sample_id)." (the reason only when all have the same one)."""
    if not item.not_checked:
        return ""
    reasons = {n.why for n in item.not_checked}
    tail = f" ({next(iter(reasons))})" if len(reasons) == 1 else ""
    number = len(item.not_checked)
    return f"{_plural(number, 'figure')} cannot be checked{tail}."


def note_of(conditions: Sequence[Condition], lookalikes: Optional["LookAlikes"], figure_name: Callable[[str], str], place_name: Callable[[str], str]) -> Note:
    """The note: for each condition with rows left in figures, those figures and where to act; the conditions whose checked figures hold nothing, in one line; the conditions beyond the bound; the
    full list; what is not checked; and the look-alike ids. An empty note is false."""
    checked = [c for c in conditions if not c.skipped]
    sentences: List[str] = []
    listed: List[Tuple[str, Tuple[str, ...]]] = []
    ends: List[Condition] = []
    for item in checked:
        cut = sum(n.why == OVER_FIGURES for n in item.not_checked)
        if item.holds:          # one block for the condition: its figures, where to act, what has no place, what cannot be checked
            names = [f"{figure_name(f.plot)} ({_rows_words(f, item.column)})" for f in item.holds]
            block = [f"These figures still hold rows this step removes ({item.words}): {_some(names)}. {RIGHT_SENTENCE}"]
            if item.places:
                block.append(f"To remove them there too, do it as early as possible: {_some([place_name(p) for p in item.places])}. "
                             "Choose one in Path of the data, Show, and try the same condition. Its lineage shows which figures it reaches.")
            if item.no_place:
                block.append(f"No place where this condition can be added was found for: {_some([figure_name(p) for p in item.no_place])}.")
            block.append(_cannot_words(item))
            sentences.append(" ".join(t for t in block if t))
        elif cut:
            sentences.append(f"Only the first {MAX_FIGURES_CHECKED} figures are checked for the condition ({item.words}), so rows may remain in the others.")
        elif item.clean:
            ends.append(item)
        else:
            sentences.append(f"No figure could be checked for the condition ({item.words}). {_cannot_words(item)}".strip())
        if len(item.holds) > NAMED or len(item.places) > NAMED or len(item.no_place) > NAMED:
            listed.append((f"Figures that still hold rows ({item.words})", tuple(f"{figure_name(f.plot)} ({_rows_words(f, item.column)})" for f in item.holds)))
            if item.places:
                listed.append((f"Where to remove them ({item.words})", tuple(place_name(p) for p in item.places)))
        if item.not_checked:
            listed.append((f"Figures that cannot be checked ({item.words})", tuple(f"{figure_name(n.plot)}: {n.why}" for n in item.not_checked)))
    if len(ends) == 1:
        sentences.append(" ".join(t for t in (f"No checked figure holds rows this step removes ({ends[0].words}).", _cannot_words(ends[0])) if t))
    elif ends:
        unchecked = " Figures that cannot be checked are listed under All places." if any(c.not_checked for c in ends) else ""
        sentences.append(f"For {len(ends)} conditions, no checked figure holds the rows they remove.{unchecked}")
    skipped = [c for c in conditions if c.skipped]
    if skipped:
        sentences.append(f"Only the first {len(checked)} conditions are checked; {len(skipped)} more {'is' if len(skipped) == 1 else 'are'} not, so rows may remain.")
        listed.append(("Conditions that are not checked", tuple(c.words for c in skipped)))
    return Note(tuple(sentences), tuple(listed), (LIMIT_SENTENCE,) if conditions else (), lookalike_sentence(lookalikes) if lookalikes is not None else "")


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
