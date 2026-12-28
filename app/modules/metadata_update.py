"""The metadata update of a session (slice S7): the rule of the ids, the steps applied again, re-measured or set aside, and the words.

What is decided (the ledger, EVE DECIDED lines): the metadata is the only part of a session with versions (D-0713); an update is uploaded in Data Import and kept by the
app (D-0720); an update that leaves entities of the session undescribed is ALLOWED, completed, with a warning that it is not complete (D-0714); the set of ids of a
session is the ids of its main tables plus the ids of the previous metadata (D-0985, the union of D-0572), and an update does not change it: a file that would change it
is refused as a FILE, with the ids named, and the session is not blocked (D-0986, D-0763); a metadata file with a repeated id is refused (D-0775, D-0828, in
`data_import_check`); after an update every audit step is applied again and the rows it removes are re-measured; a step that cannot run is shown in red and set aside,
not applied, until it is removed or the metadata is fixed (D-0715); both are shown on the card of the step and in the result of Data Import (D-0987); there is no
"update to the current recipe" act (D-0958).

THE RULE OF THE IDS (`check_id_set`). With S = the ids of the main tables and P = the ids of the metadata the session reads now (the previous metadata), the set of the
session is S | P (D-0985). A new file N:
  - an id of N that is not in S | P is NEW: the file is refused (D-0986: "the set of ids must not change");
  - an id of P that is not in S and not in N would LEAVE the set: the file is refused for the same reason (READING of D-0986, PROVISIONAL: the brief of the slice reads
    "a missing id of the set is refused", and D-0714 allows an update that leaves entities undescribed; both hold together only for an id the metadata alone held);
  - an id of S that is not in N is NOT DESCRIBED: allowed, the completion adds its line (D-0572), and the user is told that the metadata is not complete (D-0714).

THE STEPS APPLIED AGAIN (`reapply`). In the order they were added, each committed step (one node per place) is tried on top of the steps before it that still run, on the
new data, exactly as "Try" measured it when it was added (the rows at its place before and after it). A step that runs gets `remeasured` (the new rows and the rows it
removed before); a step that cannot run gets `set_aside` (the plain reason, the metadata version) and is not applied: `audit_places.place_nodes` leaves it out of the audit
copy, so the plots, the tables, the trial and the export never apply it. A step set aside earlier is tried again at the next update and comes back when it runs. Every node
gets `metadata_sha256`, the hash of the metadata its state was established on: a node whose hash is not the one the view reads is applied again (`needs_reapply`).

PROVISIONAL (the builder's): the reading of D-0986 above; the names `set_aside`, `remeasured`, `metadata_sha256`; that the order of the re-measure is the order of the list
(the order "Try" measured them in when they were added); every sentence.

Two-Category Law (ADR-045): pure, no Shiny, no file. Consumed by: app/modules/data_import_check.py (the rule of the ids), app/handlers/metadata_update_handlers.py (the steps),
app/handlers/audit_stack.py (the card), app/handlers/data_import_handlers.py (the result), app/modules/audit_places.py (SET_ASIDE), app/handlers/export_handlers.py.
If deleted: a metadata update is not checked against the ids of the session and the steps are never re-measured or set aside.

# @deps
# provides: function:metadata_change_line, function:check_id_set, function:effect_place, function:id_set_refusal, function:not_complete_words, function:reapply, function:needs_reapply, function:stamp, function:card_lines, function:result_lines, function:set_aside_nodes, class:IdSetCheck, class:StepOutcome, class:ReapplyResult, constant:SET_ASIDE, constant:REMEASURED, constant:MEASURED_ON
# consumes: -
# consumed_by: app/modules/data_import_check.py, app/modules/audit_places.py, app/handlers/metadata_update_handlers.py, app/handlers/audit_stack.py, app/handlers/data_import_handlers.py, app/handlers/export_handlers.py, app/tests/test_metadata_update.py
# doc: .claude/design/session_register.md (S7), .claude/knowledge/decision_ledger.md (D-0713 to D-0715, D-0763, D-0775, D-0828, D-0958, D-0985 to D-0987)
# @end_deps
"""
from __future__ import annotations

import logging

from dataclasses import dataclass, field
from typing import Callable, Iterable, List, Optional, Sequence, Set, Tuple, Union

from app.shared.machine_text import bundle_text

SET_ASIDE = "set_aside"            # on a node: the step cannot run on the metadata now read; it is not applied (D-0715)
REMEASURED = "remeasured"          # on a node: the rows at its place, measured again after a metadata update or after a step was removed
AFTER_REMOVAL = "after_removal"    # in REMEASURED: measured again because a step was removed (D-0817, D-0560)
NOT_KNOWN = "not_known"            # in REMEASURED: why the measurement failed; the rows and names of the step are not known
MEASURED_ON = "metadata_sha256"    # on a node: the hash of the metadata its state (rows, set aside) was established on; "" when the recipe has no metadata file

LISTED_IDS = 12                    # how many ids a sentence names (the count is always whole). PROVISIONAL.
SEPARATOR = " — "                  # the reason and the way out, shown on two lines by the Data Import panel (as `data_import_check.SEPARATOR`)


# ---------------------------------------------------------------------------------------------------------------------
# The rule of the ids
# ---------------------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class IdSetCheck:
    """The ids of an uploaded metadata file against the set of the session: `new` (not ids of the session: refused), `leaving` (ids only the earlier metadata held and the file
    lacks: refused, the set would change), `not_described` (ids of the main tables the file does not describe: allowed, completed, the metadata is not complete)."""
    new: Tuple[str, ...] = ()
    leaving: Tuple[str, ...] = ()
    not_described: Tuple[str, ...] = ()

    @property
    def refused(self) -> bool:
        return bool(self.new or self.leaving)


def check_id_set(main_ids: Iterable[str], previous_metadata_ids: Iterable[str], new_ids: Iterable[str]) -> IdSetCheck:
    """The rule of the ids of a metadata update (see the module text). Ids are compared as text, as `utils.id_completion.read_ids` gives them."""
    main, previous, new = set(main_ids), set(previous_metadata_ids), set(new_ids)
    session = main | previous
    return IdSetCheck(new=tuple(sorted(new - session)), leaving=tuple(sorted((previous - main) - new)), not_described=tuple(sorted(main - new)))


def _shown(ids: Sequence[str]) -> str:
    listed = ", ".join(f"'{i}'" for i in list(ids)[:LISTED_IDS])
    more = len(ids) - LISTED_IDS
    return listed + (f" and {more} more" if more > 0 else "")


def id_set_refusal(file_name: str, id_column: str, check: IdSetCheck) -> Optional[str]:
    """The refusal of a metadata file that would change the set of ids of the session, as `message — way out` (PROVISIONAL words), or None when it does not."""
    if not check.refused:
        return None
    parts = []
    if check.new:
        parts.append(f"{len(check.new)} id(s) in its column '{id_column}' are not ids of this session: {_shown(check.new)}")
    if check.leaving:
        parts.append(f"{len(check.leaving)} id(s) of the earlier metadata are missing from it and are in no data table of the session: {_shown(check.leaving)}")
    message = (f"The metadata file '{file_name}' would change the set of ids of this session; " + "; ".join(parts)
               + ". The ids of a session are those of its data tables and of its earlier metadata, and a metadata update keeps them.")
    way_out = ("A metadata update may add or correct information about the ids of the session, not add or remove ids. Correct the file "
               "(remove the new ids, put back the missing ones) and upload it again. The data of other ids is another session: upload its data files and this "
               "metadata file together, in one Apply. If those data are loaded already, open the app again first and, if it lists your sessions, start a new one.")
    return f"{message}{SEPARATOR}{way_out}"


def not_complete_words(file_name: str, check: IdSetCheck) -> Optional[str]:
    """The warning for an update that leaves ids of the session undescribed (D-0714: allowed, it must be clear that it is not complete), or None. PROVISIONAL words."""
    if not check.not_described:
        return None
    return (f"The metadata '{file_name}' does not describe {len(check.not_described)} id(s) of the data of this session: {_shown(check.not_described)}. "
            "The app adds a line for each of them, marked 'missing in original table'. This metadata is NOT complete; you can upload a complete file again.")


# ---------------------------------------------------------------------------------------------------------------------
# The steps applied again
# ---------------------------------------------------------------------------------------------------------------------

# What a try of one step answers: (rows before, rows after) at its place, or the plain reason it cannot run.
TryAnswer = Union[Tuple[int, int, Optional[dict]], str]


@dataclass(frozen=True)
class StepOutcome:
    """One step (a node at a place) measured again: `state` is "applied" (it runs), "set aside" (it cannot run), "back" (set aside before, it runs again) or "not known" (after a removal: it
    could not be measured);
    `rows` the rows at its place before and after it now; `previous` the rows it was measured with before (None when never measured); `reason` why it cannot run."""
    node_id: str
    place: str
    state: str
    rows: Optional[Tuple[int, int]] = None
    previous: Optional[Tuple[int, int]] = None
    reason: str = ""
    condition: str = ""
    samples: Optional[int] = None
    samples_ids: Optional[List[str]] = None      # the ids that lost all their rows at the place (D-2064)


@dataclass
class ReapplyResult:
    """The result of `reapply`: the nodes to keep (in the same order), one outcome per placed node, the metadata version and hash they were established on."""
    nodes: List[dict]
    outcomes: List[StepOutcome] = field(default_factory=list)
    version: Optional[str] = None
    sha256: str = ""
    after_removal: List[dict] = field(default_factory=list)      # `{step_id, place}` of the removed steps this measurement follows; empty for a metadata update

    @property
    def set_aside(self) -> List[StepOutcome]:
        return [o for o in self.outcomes if o.state == SET_ASIDE_STATE]

    @property
    def back(self) -> List[StepOutcome]:
        return [o for o in self.outcomes if o.state == BACK_STATE]


APPLIED_STATE, SET_ASIDE_STATE, BACK_STATE, NOT_KNOWN_STATE = "applied", "set aside", "back", "not known"
PENDING = "remeasure_pending"      # on a node: it waits to be measured again after a removal; not a part of any export
PENDING_REASON = "a step was removed and this step has not been measured again."      # PROVISIONAL


def _placed(node: dict) -> bool:
    return bool(node.get("place")) and node.get("active", True)


def needs_reapply(nodes: Iterable[dict], metadata_sha256: Optional[str]) -> bool:
    """Whether a committed step's state was established on another metadata than the one the view reads now (`metadata_sha256`; None when the recipe has no metadata file:
    nothing to apply again). A node with no hash (saved before S7) counts as established on another metadata."""
    if metadata_sha256 is None:
        return False
    return any(_placed(n) and n.get(MEASURED_ON) != metadata_sha256 for n in nodes or [])


def stamp(nodes: Iterable[dict], metadata_sha256: Optional[str]) -> List[dict]:
    """The nodes with the hash of the metadata they were measured on (a step added with "Confirm and add" is measured on the metadata the view reads)."""
    return [{**n, MEASURED_ON: metadata_sha256 or ""} for n in nodes]


def _previous_rows(node: dict) -> Optional[Tuple[int, int]]:
    last = node.get(REMEASURED) or {}
    if last.get(NOT_KNOWN):
        return None      # the rows of the day it was added are older than the change that could not be measured
    if last.get("rows_before") is not None and last.get("rows_after") is not None:
        return int(last["rows_before"]), int(last["rows_after"])
    if node.get("rows_before") is not None and node.get("rows_after") is not None:
        return int(node["rows_before"]), int(node["rows_after"])
    return None


def _samples_of(removed: Optional[dict]) -> Tuple[Optional[int], str, Optional[List[str]]]:
    """(the distinct sample ids that lost ALL their rows at the place, the plain words of where the count comes from or why it is not given), read from the `removed_ids` dict of
    `audit_run.removed_ids` on the table before and after the step, measured on the data now read (D-1338). None and the reason when the place has no entity id column. The third value: those ids themselves (D-2064)."""
    if not removed:
        return None, "not given: the app could not count the ids this step removes", None
    if removed.get("ids") is None or removed.get("distinct") is None:
        return None, f"not given: {removed.get('why') or 'the audit log gives no ids for this step'}", None
    return int(removed["distinct"]), f"by the column {removed.get('column')}", list(removed["ids"])


def mark_pending(before: Sequence[dict], remaining: Sequence[dict], reaches: Callable[[dict, dict], bool], *, version: Optional[str], now: str) -> Optional[List[dict]]:
    """`remaining` with each applied step that a removal can reach marked as not measured yet (its rows and names are not known from this moment, D-0817, D-0560); None when there is none.
    `before` is the list as it was; a step is reached when an applied step that stands before it was removed and `reaches(removed, step)`. The measurement it had is kept under `PENDING`,
    out of everything that shows numbers, so that the measurement can compare with it, also after the session was closed."""
    left = {_key(n) for n in remaining}
    removed: List[dict] = []
    marked: List[dict] = []
    found = False
    for node in before:
        if _key(node) not in left:
            if _placed(node) and not node.get(SET_ASIDE):
                removed.append(node)
            continue
        if not _placed(node) or node.get(SET_ASIDE):
            marked.append(node)
            continue
        by = [{"step_id": r.get("id"), "place": r.get("place")} for r in removed if reaches(r, node)]
        if not by:
            marked.append(node)
            continue
        found = True
        earlier = node.get(PENDING)
        kept = earlier if earlier else {"before": node.get(REMEASURED), "removed": []}
        marked.append({**node,
                       PENDING: {"before": kept["before"], "removed": [*kept["removed"], *(r for r in by if r not in kept["removed"])]},
                       REMEASURED: {AFTER_REMOVAL: True, NOT_KNOWN: PENDING_REASON, "metadata_version": version, "at": now}})
    return marked if found else None


def pending_keys(nodes: Iterable[dict]) -> Set[Tuple[str, str]]:
    """The (id, place) of the steps that wait to be measured."""
    return {_key(n) for n in nodes or [] if n.get(PENDING)}


def pending_removed(nodes: Iterable[dict]) -> List[dict]:
    """The removals the waiting steps wait for, `{step_id, place}`, each once."""
    found: List[dict] = []
    for node in nodes or []:
        found += [r for r in (node.get(PENDING) or {}).get("removed", []) if r not in found]
    return found


def _key(node: dict) -> Tuple[str, str]:
    return str(node.get("id")), str(node.get("place"))


def _as_before_pending(node: dict) -> dict:
    """The node with the measurement it had before it was marked as waiting."""
    if not node.get(PENDING):
        return node
    old = node[PENDING].get("before")
    plain = {k: v for k, v in node.items() if k not in (PENDING, REMEASURED)}
    return {**plain, REMEASURED: old} if old else plain


def reapply(nodes: Sequence[dict], try_step: Callable[[List[dict], dict], TryAnswer], *, version: Optional[str], metadata_sha256: Optional[str], now: str,
            condition_of: Callable[[dict], str] = lambda n: "", measure: Optional[Set[Tuple[str, str]]] = None) -> ReapplyResult:
    """Apply every committed step again on the data now read and measure it (see the module text). `try_step(applied, node)` tries `node` on top of `applied` (the steps before
    it that run) and answers its rows at its place, or the plain reason it cannot run. Nodes that are not placed (a step of another kind) are kept as they are.

    `measure`: the measurement after a removal (D-0817, D-0560). `nodes` are the steps that remain; only those with these (id, place) are measured (the others cannot be reached by the removal). The metadata is the same, so no step changes between applied and set aside: a set-aside step is left as it is, and one that cannot be measured stays applied and
    says that its rows and names are not known."""
    removal = measure is not None
    applied: List[dict] = []
    kept: List[dict] = []
    outcomes: List[StepOutcome] = []
    for node in nodes:
        if not _placed(node):
            kept.append(node)
            continue
        if removal and (_key(node) not in measure or node.get(SET_ASIDE)):
            kept.append(node)
            if not node.get(SET_ASIDE):
                applied.append(node)
            continue
        was_aside = bool(node.get(SET_ASIDE))
        waited = node.get(PENDING)
        node = _as_before_pending(node)
        base = {k: v for k, v in node.items() if k != SET_ASIDE}
        answer = try_step(list(applied), base)
        previous = _previous_rows(node)
        if isinstance(answer, str) and removal:
            kept.append({**base, **({PENDING: waited} if waited else {}),      # it still waits, so that it is tried again
                         REMEASURED: {AFTER_REMOVAL: True, NOT_KNOWN: answer, "metadata_version": version, "at": now}})
            applied.append(base)
            outcomes.append(StepOutcome(str(node.get("id") or ""), str(node["place"]), NOT_KNOWN_STATE, None, previous, answer, condition_of(node)))
            continue
        if isinstance(answer, str):
            kept.append({**base, SET_ASIDE: {"reason": answer, "metadata_version": version, "at": now}, MEASURED_ON: metadata_sha256 or ""})
            outcomes.append(StepOutcome(str(node.get("id") or ""), str(node["place"]), SET_ASIDE_STATE, None, previous, answer, condition_of(node)))
            continue
        rows = (int(answer[0]), int(answer[1]))
        samples = _samples_of(answer[2])
        measured_on = {} if removal else {MEASURED_ON: metadata_sha256 or ""}
        kept.append({**base, REMEASURED: {**({AFTER_REMOVAL: True} if removal else {}), "rows_before": rows[0], "rows_after": rows[1], "metadata_version": version, "at": now,
                                          "previous_rows_before": previous[0] if previous else None, "previous_rows_after": previous[1] if previous else None,
                                          "samples_removed": samples[0], "samples_note": samples[1],
                                          **({"samples_removed_ids": samples[2]} if samples[2] is not None else {})},
                     **measured_on})
        applied.append(base)
        outcomes.append(StepOutcome(str(node.get("id") or ""), str(node["place"]), BACK_STATE if was_aside else APPLIED_STATE, rows, previous, "", condition_of(node), samples[0], samples[2]))
    return ReapplyResult(kept, outcomes, version, metadata_sha256 or "")


def effect_place(node: dict, effects: Sequence) -> str:
    """The place the engine of "Try" reports the effect of `node` at: its own place, or for a step for one plot (`for_plot`, always tried alone) the place that plot reads in the audit copy,
    a place the audit may have made. Rows, entities and names are read there."""
    if node.get("for_plot") and effects:
        return str(effects[0].place)
    return str(node.get("place"))


def trial_try_step(trial, recipe_id: str, plans=None, id_columns: Sequence[str] = (), shown: Optional[Callable[[object], str]] = None) -> Callable[[List[dict], dict], TryAnswer]:
    """The `try_step` of `reapply` made from the engine of "Try" (`audit_trial.PlaceTrial`, duck-typed here so that this file stays pure): the node tried on top of the steps
    before it, its rows at its place before and after and the sample ids that lost all their rows (`trial.removed_ids` with the entity id columns `id_columns`), exactly as "Try"
    measured them when it was added, on the data now read; the engine's plain sentence when it cannot run. A column drop removes no row, so no sample: no ids are asked for it."""
    clean = shown or bundle_text()      # the reasons are stored with the steps and go into a bundle: no folder of this computer (the app's log keeps the full text)

    def told(text: object) -> str:
        said = clean(text)
        if said != str(text):
            logging.getLogger(__name__).warning("A step could not be measured again: %s", text)
        return said

    def run(applied: List[dict], node: dict) -> TryAnswer:
        try:
            result = trial.try_step(recipe_id, applied, [node], plans)
        except Exception as exc:  # noqa: BLE001 - a table the step needs cannot be built on the new data (a recipe step fails on it): the step cannot run, the reason is said
            return told(exc)
        if result.error:
            return told(result.error)
        place = effect_place(node, result.effects)
        effect = next((e for e in result.effects if e.place == place), None)
        if effect is None:
            return "the app could not measure this step at its place."
        removed = None
        if node.get("node_type") != "drop_column":
            try:
                removed = trial.removed_ids(place, list(id_columns))
            except Exception as exc:  # noqa: BLE001 - the rows are measured; the samples cannot be counted and the row says why
                removed = {"column": None, "ids": None, "distinct": None, "why": told(f"not computed: {exc}")}
        return int(effect.rows_before), int(effect.rows_after), removed
    return run


def set_aside_nodes(nodes: Iterable[dict]) -> List[dict]:
    """The committed steps that are set aside (written, not applied): listed apart on the cards and in the export."""
    return [n for n in nodes or [] if n.get("place") and n.get(SET_ASIDE)]


# ---------------------------------------------------------------------------------------------------------------------
# The words (PROVISIONAL)
# ---------------------------------------------------------------------------------------------------------------------


def _removed(rows: Tuple[int, int]) -> str:
    gone = rows[0] - rows[1]
    return "removes no row" if gone == 0 else f"removes {gone} of {rows[0]} rows"


def card_lines(node: dict) -> List[str]:
    """The lines on the card of a step about the last metadata update: set aside (red), or re-measured. Empty when the step was never applied again."""
    aside = node.get(SET_ASIDE)
    if aside:
        version = aside.get("metadata_version") or "the metadata now read"
        return [f"SET ASIDE, not applied: this step cannot run on metadata {version}. {aside.get('reason') or ''}".strip(),
                "Remove it, or upload a metadata file it can run on: it is tried again at the next update."]
    again = node.get(REMEASURED)
    if not again:
        return []
    if node.get(PENDING) and again.get(NOT_KNOWN) == PENDING_REASON:
        return [f"NOT KNOWN yet: {again[NOT_KNOWN]}", "The step is still applied; the rows and names it removes are not known."]
    if again.get(NOT_KNOWN):
        return [f"NOT KNOWN: a step was removed and the app could not measure this step again: {again[NOT_KNOWN]}",
                "The step is still applied; the rows and names it removes are not known.",
                *(["It is measured again when the session is opened again. You can also remove the step and add it again."] if node.get(PENDING) else [])]      # PROVISIONAL
    now = (int(again["rows_before"]), int(again["rows_after"]))
    before = (again.get("previous_rows_before"), again.get("previous_rows_after"))
    if again.get(AFTER_REMOVAL):
        changed = None not in before and (int(before[0]), int(before[1])) != now
        was = f" (before the removal it {_removed((int(before[0]), int(before[1])))})" if changed else ""
        return [f"Measured again after a step was removed: it {_removed(now)} here{was}."]
    was = f" (before the update it {_removed((int(before[0]), int(before[1])))})" if None not in before else ""
    return [f"Applied again on metadata {again.get('metadata_version') or '?'}: it {_removed(now)} here{was}."]


def result_lines(result: ReapplyResult, place_name: Callable[[str], str] = lambda p: p) -> List[str]:
    """The lines of the result of an update about the steps (Data Import, the notice, the event). PROVISIONAL words."""
    if not result.outcomes:
        return ["No audit step to apply again in this session."]
    lines = [f"{len(result.outcomes)} audit step(s) applied again on metadata {result.version or '?'} and re-measured:"]
    for o in result.outcomes:
        name = place_name(o.place)
        what = f"'{o.condition}' at {name}" if o.condition else f"the step at {name}"
        if o.state == SET_ASIDE_STATE:
            lines.append(f"SET ASIDE (not applied): {what} cannot run: {o.reason}")
            continue
        was = f"; before: it {_removed(o.previous)}" if o.previous else ""
        back = " (it was set aside and runs again)" if o.state == BACK_STATE else ""
        lines.append(f"{what}: it {_removed(o.rows)}{was}{back}.")
    if result.set_aside:
        lines.append(f"{len(result.set_aside)} step(s) are set aside: they are shown in red in the audit panel and are not applied to the plots, the tables or the export. "
                     "Remove them, or upload a metadata file they can run on.")
    return lines


def removal_measured_line(result: ReapplyResult) -> Optional[str]:
    """The one line told after a removal about the later steps, or None when none was measured. PROVISIONAL words."""
    if not result.outcomes:
        return None
    unknown = sum(1 for o in result.outcomes if o.state == NOT_KNOWN_STATE)
    said = f"{len(result.outcomes)} audit step(s) added after it measured again: see their cards."
    return said + (f" {unknown} could not be measured: what they remove is not known." if unknown else "")


def metadata_change_line(event: dict) -> str:
    """The one plain line told to the user when the metadata the session reads changes (D-1017): which version, why, and what it changes. PROVISIONAL words."""
    tables = ", ".join(event.get("tables_rebuilt") or []) or "none"
    head = f"Metadata of this session: {event.get('from') or 'none'} -> {event.get('to')}"
    return (f"{head}: {event.get('why') or 'no reason recorded'}. The tables that read it ({tables}) are built again from it, and so is every table and plot built from them; "
            "the audit steps of the session are applied again and re-measured.")


def event_steps(result: ReapplyResult, names: bool = False) -> List[dict]:
    """The steps of a `steps_reapplied` event (plain data). `names` (the audit log, D-2064): also the ids that lost all their rows at the place; the register holds the number only."""
    return [{"id": o.node_id, "place": o.place, "state": o.state, "rows_before": o.rows[0] if o.rows else None, "rows_after": o.rows[1] if o.rows else None,
             "previous_rows_before": o.previous[0] if o.previous else None, "previous_rows_after": o.previous[1] if o.previous else None, "reason": o.reason,
             "samples_removed": o.samples, **({"removed_ids": o.samples_ids} if names and o.samples_ids is not None else {})}
            for o in result.outcomes]
