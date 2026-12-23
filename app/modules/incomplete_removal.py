# engine: python-polars (counts the rows a condition would still remove at another place, and lists the ids that remain beside a removed one)
"""The two sentences "incomplete removal" beside the sample counts of the right panel in Audit mode (D-1650, D-1266, D-0149; Eve's answer to question 322, 2026-12-23; words PROVISIONAL).

PURPOSE (the rule, with its reason). The problem: a removal written at a place that is too narrow, or an id that is not written the same way everywhere, leaves a sample in a figure after the
user removed it. The context: the data that reaches the app should already be clean, produced by a pipeline, so look-alike ids should not normally exist; but the app does not assume it, and a
step written at one place does not change a table beside it. What it protects: the figure. Both sentences only inform and block nothing (D-1650); each is shown only when it is true (D-0149); the
app never changes an id and never writes a step for the user.

(a) THE SAME CONDITION ELSEWHERE. After a committed row step, the same condition would still remove rows at another place of the lineage that holds the column and where the decision was not written.
The places are the ticked lines of the lineage walk (`utils.lineage_walk.walk`, the same walk the audit dialog uses: the column is the same one, proved by the plan and the readings) and no second walker.
Only a place from which a plot is read that no written place feeds is looked at (the figure that would keep the sample: a place above or beside the written one that feeds only plots the step already reaches
cannot keep it in any figure). For each such place the step is applied to the table the place shows now (the audited one, else the original) and the rows (and samples) it would still remove are counted.

(b) LOOK-ALIKE IDS REMAIN. After the committed steps, ids of the table shown still look like an id that the steps removed ("S2" removed, " S2" or "s2" remain). The groups come from the SHARED check of the id warning
(`utils.value_variants.variant_groups`, D-1287, one function for HOME and TEST_LAB): only the keyed kinds, never the similar-spelling guess, so a remaining id is named only when it differs from the removed one by
a named kind of difference. The sentence says what the data holds; it blames nobody.

Pure: no Shiny, no file. The tables are handed in by the caller (`table_of`, a place to its lazy table).

Consumed by: app/handlers/home_theater.py (`_incomplete_at`), app/handlers/audit_stack.py (the sentences under the counts line). If deleted: the panel loses the two sentences.

# @deps
# provides: function:condition_elsewhere, function:lookalikes_remaining, function:elsewhere_sentence, function:lookalike_sentence, class:StillThere, class:ConditionElsewhere, class:LookAlikes
# consumes: libs/utils/src/utils/lineage_walk.py (walk), libs/utils/src/utils/value_variants.py (variant_groups, KINDS, spelled), app/modules/place_samples.py (sample_counts), app/modules/t3_audit_engine.py (_apply_filter_rows, describe_filter), app/modules/audit_places.py (plots_below)
# consumed_by: app/handlers/home_theater.py, app/handlers/audit_stack.py, app/tests/test_incomplete_removal.py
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
MAX_PLACES_CHECKED = 12    # the most places whose table is read for one step: a bound on the cost; the sentence says when it was reached
MAX_STEPS_CHECKED = 8      # the most decisions looked at for one table shown


@dataclass(frozen=True)
class StillThere:
    """A place where the condition would still remove rows: the rows, and the samples when the place has an entity id column (None when it has none: no number is made up)."""
    place: str
    column: str          # the name of the column AT that place (it can differ from the step's)
    rows: int
    samples: Optional[int]


@dataclass(frozen=True)
class ConditionElsewhere:
    """One decision: the words of its condition, and the places where it would still remove rows (empty: nothing to say). `not_checked` is True when more places were candidates than the bound read."""
    decision: str
    condition: str
    places: Tuple[StillThere, ...]
    not_checked: bool = False
    unjudged: Tuple[str, ...] = ()      # places whose column cannot take the condition (another type there): said, never counted as clean


@dataclass(frozen=True)
class LookAlikes:
    """The ids that remain and look like a removed one: `pairs` are (remaining id, removed id it looks like), sorted by the remaining id."""
    column: str
    pairs: Tuple[Tuple[str, str], ...]


def is_row_step(node: Dict[str, Any]) -> bool:
    return node.get("node_type") in ROW_STEP_TYPES and bool((node.get("params") or {}).get("column"))


def candidate_places(graph: RecipeGraph, plans: Any, written: Sequence[str], column: str) -> List[Tuple[str, str]]:
    """(place, column name there) of every place of the lineage that holds `column` (a ticked line of the walk from the first written place), is not written, and feeds a plot that no written place feeds.

    Raises nothing the walk raises on a start it cannot follow: a `LineageError` gives no candidate (the step is then judged by the places the user chose only, nothing is invented)."""
    if not written or not graph.has_node(written[0]):
        return []
    try:
        found = walk(graph, plans, Start(written[0], column), levels=(T1, T2, T3), kind="filter")
    except LineageError:
        return []
    written_set = set(written)
    covered = set(plots_below(graph, [p for p in written if graph.has_node(p)]))
    out: List[Tuple[str, str]] = []
    for line in found.lines:
        if line.state != TICK or line.kind == "plot" or line.place in written_set or line.is_start or not graph.has_node(line.place) or graph.is_metadata_node(line.place):    # a figure is never a place (D-1456), nor is the metadata table (D-0632)
            continue
        if not (set(line.reach.plots) - covered):
            continue
        names = {o.name for o in line.occurrences}
        if len(names) != 1:
            continue
        out.append((line.place, next(iter(names))))
    return out


def condition_elsewhere(graph: RecipeGraph, plans: Any, nodes: Sequence[Dict[str, Any]], written_of: Callable[[str], Sequence[str]], table_of: Callable[[str], Any],
                        id_columns: Sequence[str], max_steps: int = MAX_STEPS_CHECKED) -> List[ConditionElsewhere]:
    """For each decision among the committed row steps `nodes` (each decision once), the places where its condition would still remove rows. `written_of(decision id)` gives the places the decision is
    written at. `table_of(place)` gives the table the place shows now (audited, else original); what it raises is not caught here (the caller tells the fault)."""
    out: List[ConditionElsewhere] = []
    seen = set()
    for node in nodes:
        if not is_row_step(node):
            continue
        gid = str(node.get("id"))
        if gid in seen:
            continue
        seen.add(gid)
        if len(seen) > max_steps:
            break
        params = dict(node.get("params") or {})
        written = list(written_of(gid))
        candidates = candidate_places(graph, plans, written, params["column"])
        checked = candidates[:MAX_PLACES_CHECKED]
        found: List[StillThere] = []
        unjudged: List[str] = []
        for place, column in checked:
            before = table_of(place)
            try:
                kept = _apply_filter_rows(before, [{**params, "column": column}])
                rows = int(before.select(pl.len()).collect().item()) - int(kept.select(pl.len()).collect().item())
            except (FilterValueError, pl.exceptions.PolarsError):
                unjudged.append(place)
                continue
            if rows <= 0:
                continue
            counts = sample_counts(before, kept, id_columns)
            found.append(StillThere(place, column, rows, (counts.before - counts.after) if counts is not None else None))
        if found:
            condition = describe_filter(params["column"], params.get("op", "eq"), params.get("value"), params.get("na"), params.get("closed"))
            out.append(ConditionElsewhere(gid, condition, tuple(found), len(candidates) > len(checked), tuple(unjudged)))
    return out


def elsewhere_sentence(item: ConditionElsewhere, name_of: Callable[[str], str]) -> str:
    """(a): "The same condition (identity < 99) would still remove rows at ResFinder: Table, T1 (12 rows, 3 samples) and 2 more places, where no audit step is written. ..." (PROVISIONAL words)."""
    def one(p: StillThere) -> str:
        what = f"{p.rows} row{'s' if p.rows != 1 else ''}" + (f", {p.samples} sample{'s' if p.samples != 1 else ''}" if p.samples is not None else "")
        return f"{name_of(p.place)} ({what})"
    shown = ", ".join(one(p) for p in item.places[:PLACES_LISTED])
    more = len(item.places) - PLACES_LISTED
    tail = f" and {more} more place{'s' if more > 1 else ''}" if more > 0 else ""
    words = f"The same condition ({item.condition}) would still remove rows at {shown}{tail}, where no audit step is written. They feed a plot that the step does not reach."
    if item.unjudged:
        words += f" Not judged, the condition does not fit the column there: {', '.join(name_of(p) for p in item.unjudged[:PLACES_LISTED])}."
    if item.not_checked:
        words += f" Only the first {MAX_PLACES_CHECKED} places were looked at."
    return words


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
