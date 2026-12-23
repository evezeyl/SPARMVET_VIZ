# engine: python-polars (counts the rows a condition would still remove at another place, and lists the ids that remain beside a removed one)
"""The two sentences "incomplete removal" beside the sample counts of the right panel in Audit mode (D-1650, D-1266, D-0149; Eve's answer to question 322, 2026-12-23; words PROVISIONAL).

PURPOSE (the rule, with its reason). The problem: a removal written at a place that is too narrow, or an id that is not written the same way everywhere, leaves a sample in a figure after the
user removed it. The context: the data that reaches the app should already be clean, produced by a pipeline, so look-alike ids should not normally exist; but the app does not assume it, and a
step written at one place does not change a table beside it. What it protects: the figure. Both sentences only inform and block nothing (D-1650); each is shown only when it is true (D-0149); the
app never changes an id and never writes a step for the user.

(a) THE SAME CONDITION ELSEWHERE. After a committed row step, the same condition would still remove rows at another place of the lineage that holds the column and where the decision was not written.
The places are the ticked lines of the lineage walk (`utils.lineage_walk.walk`, the same walk the audit dialog uses: the column is the same one, proved by the plan and the readings) and no second walker.
Only a place from which a plot is read that no written place feeds is looked at (the figure that would keep the sample: a place above or beside the written one that feeds only plots the step already reaches
cannot keep it in any figure). For each such place the step is applied to the table the place shows now (the audited one, else the original) and the rows (and samples) it would still remove are counted. The places are read from
every place the condition is written at (each independent graph has its own).

ONE CONDITION, ONCE, AND DONE IS DONE. The unit is the CONDITION, not the audit step: the steps that write the same condition (the same operator and values on the same column, or on the column the
walk links to it under another name) are one. Every place that any committed step wrote it at, whether or not that step reaches the table shown, is done: it is neither named nor "not checked", and its
plots count as reached. So a place is never both "would still remove rows" and "not checked" for a condition, a sentence is never repeated, and a user who follows the advice sees the note shrink.

A PLACE THAT WAS NOT CHECKED IS SAID (answers 366 to 368 and the open point of the gate; D-0050): the note must never let silence read as "complete". A place is not checked when the condition cannot take
its column (another type there), when its table cannot be read, when the walk cannot follow the column to it, when more places than the bound are candidates, or when more different conditions than the bound
reach the table. The bounds protect the right panel from a wait: every place is one table read for each condition, again at every change of the steps.

The words of the note (`note_of`): sentence (a) as built (three places and the count); one line "N places were not checked"; the full list of places, opened by the user (367); what the user can do (368) and
the limit (366). No sentence points to "remove from all the data", which has no screen.

(b) LOOK-ALIKE IDS REMAIN. After the committed steps, ids of the table shown still look like an id that the steps removed ("S2" removed, " S2" or "s2" remain). The groups come from the SHARED check of the id warning
(`utils.value_variants.variant_groups`, D-1287, one function for HOME and TEST_LAB): only the keyed kinds, never the similar-spelling guess, so a remaining id is named only when it differs from the removed one by
a named kind of difference. The sentence says what the data holds; it blames nobody.

Pure: no Shiny, no file. The tables are handed in by the caller (`table_of`, a place to its lazy table).

Consumed by: app/handlers/home_theater.py (`_incomplete_at`); app/handlers/audit_stack.py draws the note it returns under the counts line. If deleted: the panel loses the note.

# @deps
# provides: function:note_of, function:candidate_places, class:Note, class:NotChecked, function:condition_elsewhere, function:lookalikes_remaining, function:elsewhere_sentence, function:lookalike_sentence, class:StillThere, class:ConditionElsewhere, class:LookAlikes
# consumes: libs/utils/src/utils/filter_values.py (FilterValueError), libs/utils/src/utils/lineage_walk.py (walk), libs/utils/src/utils/value_variants.py (variant_groups, KINDS, spelled), app/modules/place_samples.py (sample_counts), app/modules/t3_audit_engine.py (_apply_filter_rows, describe_filter), app/modules/audit_places.py (plots_below)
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
from app.modules.audit_places import plots_below
from app.modules.place_samples import sample_counts
from app.modules.t3_audit_engine import _apply_filter_rows, describe_filter

ROW_STEP_TYPES = ("filter_row", "exclusion_row")     # the committed steps that remove rows by a condition
PLACES_LISTED = 3          # places or ids named in a sentence before "and N more" (the same few as `value_variants.LINE_LIMIT`)
MAX_PLACES_CHECKED = 40    # PROVISIONAL: the most places whose table is read for one condition, a bound on the wait of the right panel; the places beyond it are named as not checked
MAX_CONDITIONS_CHECKED = 8 # the most different conditions whose places are read for one table shown; the places of the others are named as not checked

# why a place was not checked (PROVISIONAL words)
NOT_FIT = "the condition does not fit the column there"
NOT_READ = "its table could not be read"
NOT_FOLLOWED = "the app cannot follow the column to it"
OVER_PLACES = f"only the first {MAX_PLACES_CHECKED} places are read for one condition"
OVER_CONDITIONS = f"only the first {MAX_CONDITIONS_CHECKED} different conditions are checked"

# what the user can do (answer 368), and what the note does not name (answer 366); PROVISIONAL words.
# NOT "choose those places ... and try": two places of one independent graph cannot always be chosen together (the lineage view gives one place per graph, or all its first places; `RecipeGraph.chosen_places_problem`).
ACTION_SENTENCE = "To remove them there too, take one of those places at a time: choose it in Path of the data, Show, and try the same condition."
LIMIT_SENTENCE = "Only places that feed a plot this removal does not reach are named. Other tables may still hold these rows, and are exported as they are."


@dataclass(frozen=True)
class StillThere:
    """A place where the condition would still remove rows: the rows, and the samples when the place has an entity id column (None when it has none: no number is made up)."""
    place: str
    column: str          # the name of the column AT that place (it can differ from the step's)
    rows: int
    samples: Optional[int]


@dataclass(frozen=True)
class NotChecked:
    """A place the condition was not judged at, with the reason (one of the words above): said, never counted as clean."""
    place: str
    why: str


@dataclass(frozen=True)
class ConditionElsewhere:
    """One condition (`decision`: the id of the first step that writes it): its words, the places where it would still remove rows and the places that were not checked (both empty only when `not_followed`: the walk of the lineage
    could not run, so no place is known)."""
    decision: str
    condition: str
    places: Tuple[StillThere, ...]
    not_checked: Tuple[NotChecked, ...] = ()
    not_followed: bool = False
    column: str = ""                    # the column of the step, to say when it has another name at a place


@dataclass(frozen=True)
class Note:
    """The words of the note under the counts line, in the order they are shown. `listed` is the full list the user can open: (heading, lines); empty when the sentences already name every place."""
    sentences: Tuple[str, ...]
    listed: Tuple[Tuple[str, Tuple[str, ...]], ...] = ()
    advice: Tuple[str, ...] = ()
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


def _lines(graph: RecipeGraph, plans: Any, place: str, column: str) -> Optional[Sequence[Any]]:
    """The lines of the walk from the column `column` of the written place, or None when the walk cannot run from there."""
    if not graph.has_node(place):
        return None
    try:
        return walk(graph, plans, Start(place, column), levels=(T1, T2, T3), kind="filter").lines
    except LineageError:
        return None


def candidate_places(graph: RecipeGraph, plans: Any, written: Sequence[Tuple[str, str]]) -> Tuple[List[Tuple[str, str]], List[str], bool]:
    """(candidates, not followed, walk failed): the places of the lineage that hold the column, do not hold the condition yet, and feed a plot that no written place feeds. `written` are
    (place, column name there) of every place the condition is written at; `candidates` are (place, column name there) for the ticked lines of the walk from each of them; `not followed` are the places the
    walk cannot follow the column to (a grey line, or two columns of that name); `walk failed` is True when the walk could not run from a written place, so that the places it would have given are unknown."""
    done = {place for place, _ in written}
    covered = set(plots_below(graph, [p for p in done if graph.has_node(p)]))
    found: Dict[str, str] = {}
    unsure: List[str] = []
    failed = not written
    for start, column in dict.fromkeys(written):
        lines = _lines(graph, plans, start, column)
        if lines is None:
            failed = True
            continue
        for line in lines:
            if line.kind == "plot" or line.place in done or line.is_start or not graph.has_node(line.place) or graph.is_metadata_node(line.place):    # a figure is never a place (D-1456), nor is the metadata table (D-0632)
                continue
            if not (set(line.reach.plots) - covered):
                continue
            names = {o.name for o in line.occurrences}
            if line.state == TICK and len(names) == 1:
                found.setdefault(line.place, next(iter(names)))
            else:
                unsure.append(line.place)
    return list(found.items()), [p for p in dict.fromkeys(unsure) if p not in found], failed


@dataclass
class _Condition:
    """One condition of the committed row steps: the id and parameters of the first step that writes it, and every (place, column there) it is written at."""
    decision: str
    params: Dict[str, Any]
    written: List[Tuple[str, str]]


def _same_values(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    return all(a.get(k) == b.get(k) for k in ("op", "value", "na", "closed"))


def _conditions(graph: RecipeGraph, plans: Any, reaching: Sequence[Dict[str, Any]], committed: Sequence[Dict[str, Any]], written_of: Callable[[str], Sequence[str]]) -> List[_Condition]:
    """The different conditions of the steps `reaching` the table shown, in the order committed, each with the places ANY step of `committed` wrote it at. Two steps write the same condition when operator
    and values are equal and the column is the same: the same name, or the name the walk gives that column at the other step's place."""
    out: List[_Condition] = []
    linked: Dict[int, set] = {}      # the (place, column) the walk of a condition leads to, by the condition

    def holds(index: int, condition: _Condition, params: Dict[str, Any], places: Sequence[str]) -> bool:
        if not _same_values(condition.params, params):
            return False
        if params["column"] == condition.params["column"]:
            return True
        if index not in linked:
            linked[index] = {(line.place, o.name) for place, column in condition.written for line in (_lines(graph, plans, place, column) or ()) for o in line.occurrences}
        return any((place, params["column"]) in linked[index] for place in places)

    for node, shown in [(n, True) for n in reaching] + [(n, False) for n in committed]:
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
            if shown:
                out.append(_Condition(str(node.get("id")), params, at))
    return out


def condition_elsewhere(graph: RecipeGraph, plans: Any, nodes: Sequence[Dict[str, Any]], written_of: Callable[[str], Sequence[str]], table_of: Callable[[str], Any],
                        id_columns: Sequence[str], max_conditions: int = MAX_CONDITIONS_CHECKED, faults: Tuple[type, ...] = (), committed: Optional[Sequence[Dict[str, Any]]] = None) -> List[ConditionElsewhere]:
    """For each condition of the committed row steps `nodes` (the steps that reach the table shown), the places where it would still remove rows and the places that were not checked. A condition with
    neither is left out. `committed` are all the committed steps (`nodes` when not given): a place where one of them wrote the condition is done. `written_of(decision id)` gives the places the decision is
    written at. `table_of(place)` gives the table the place shows now (audited, else original); an exception of `faults` from reading it makes that place "not checked" (the table itself tells the fault
    where it is shown); any other is not caught here (the caller tells it)."""
    out: List[ConditionElsewhere] = []
    for number, condition in enumerate(_conditions(graph, plans, nodes, nodes if committed is None else committed, written_of), start=1):
        params = condition.params
        candidates, unsure, failed = candidate_places(graph, plans, condition.written)
        read = candidates[:MAX_PLACES_CHECKED] if number <= max_conditions else []
        skipped_why = OVER_PLACES if number <= max_conditions else OVER_CONDITIONS
        found: List[StillThere] = []
        not_checked: List[NotChecked] = [NotChecked(p, NOT_FOLLOWED) for p in unsure]
        for place, column in read:
            try:
                before = table_of(place)
                total = int(before.select(pl.len()).collect().item())
            except faults:
                not_checked.append(NotChecked(place, NOT_READ))
                continue
            try:
                kept = _apply_filter_rows(before, [{**params, "column": column}])
                rows = total - int(kept.select(pl.len()).collect().item())
                counts = sample_counts(before, kept, id_columns) if rows > 0 else None
            except (FilterValueError, pl.exceptions.PolarsError):
                not_checked.append(NotChecked(place, NOT_FIT))
                continue
            if rows > 0:
                found.append(StillThere(place, column, rows, (counts.before - counts.after) if counts is not None else None))
        not_checked += [NotChecked(p, skipped_why) for p, _ in candidates[len(read):]]
        if found or not_checked or failed:
            words = describe_filter(params["column"], params.get("op", "eq"), params.get("value"), params.get("na"), params.get("closed"))
            out.append(ConditionElsewhere(condition.decision, words, tuple(found), tuple(not_checked), failed, params["column"]))
    return out


def _still_words(p: StillThere, name_of: Callable[[str], str], column: str = "") -> str:
    what = f"{p.rows} row{'s' if p.rows != 1 else ''}" + (f", {p.samples} sample{'s' if p.samples != 1 else ''}" if p.samples is not None else "")
    other = f", column {p.column} there" if column and p.column != column else ""
    return f"{name_of(p.place)} ({what}{other})"


def elsewhere_sentence(item: ConditionElsewhere, name_of: Callable[[str], str]) -> str:
    """(a): "The same condition (identity < 99) would still remove rows at ResFinder: Table, T1 (12 rows, 3 samples) and 2 more places." (PROVISIONAL words)."""
    shown = ", ".join(_still_words(p, name_of, item.column) for p in item.places[:PLACES_LISTED])
    more = len(item.places) - PLACES_LISTED
    tail = f" and {more} more place{'s' if more > 1 else ''}" if more > 0 else ""
    return f"The same condition ({item.condition}) would still remove rows at {shown}{tail}."


def note_of(items: Sequence[ConditionElsewhere], lookalikes: Optional["LookAlikes"], name_of: Callable[[str], str]) -> Note:
    """The note of one table shown: sentence (a) of each condition, one line for the places that were not checked, the full list when a sentence does not name them all, what the user can do and the limit,
    and sentence (b). An empty note is false."""
    with_places = [i for i in items if i.places]
    sentences = [elsewhere_sentence(i, name_of) for i in with_places]
    unchecked = {n.place for i in items for n in i.not_checked}
    if unchecked:
        n = len(unchecked)
        sentences.append(f"{n} place{'s were' if n > 1 else ' was'} not checked for the same condition, so rows may remain there.")
    unfollowed = [i for i in items if i.not_followed]
    for item in unfollowed:
        sentences.append(f"The other places could not be checked for the condition ({item.condition}), so rows may remain there.")
    listed: List[Tuple[str, Tuple[str, ...]]] = []
    if unchecked or any(len(i.places) > PLACES_LISTED for i in with_places):
        for item in with_places:
            listed.append((f"Would still remove rows ({item.condition})",
                           tuple(_still_words(p, name_of, item.column) for p in item.places)))
        for item in items:
            if item.not_checked:
                listed.append((f"Not checked ({item.condition})", tuple(f"{name_of(n.place)}: {n.why}" for n in item.not_checked)))
    advice = ((ACTION_SENTENCE,) if with_places else ()) + ((LIMIT_SENTENCE,) if items else ())
    return Note(tuple(sentences), tuple(listed), advice, lookalike_sentence(lookalikes) if lookalikes is not None else "")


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
    shown = ", ".join(f"`{vv.spelled(a)}` (like `{vv.spelled(b)}`)" for a, b in found.pairs[:PLACES_LISTED])
    more = len(found.pairs) - PLACES_LISTED
    tail = f" and {more} more" if more > 0 else ""
    return f"The data holds ids that look like one the audit removed: {shown}{tail}. They were not removed, and the app changes no id."
