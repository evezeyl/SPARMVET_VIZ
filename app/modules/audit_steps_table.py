"""What the README, the report and `audit_steps.yaml` say of each audit step: what was done, where, why, the rows removed, the samples removed, the plots affected and the date (D-1292, D-1320, D-1335).

Pure: no Shiny, no file, no engine call.

The two counts are NOT the same thing (D-1335): ROWS removed is `rows_before - rows_after` at the place, stored with the step; SAMPLES removed is the number of sample ids that lost ALL their rows at that place,
and it is read from the `step_added` record of the audit log (`removed_ids.distinct`, written when the step was added, `audit_run.removed_ids`): there is no second definition and no new computation at export.
After a metadata update the step counts as applied anew (D-1338): both counts are the ones measured again on the new data (`remeasured`, written by `metadata_update.reapply`), against what the
original recipe gives, never the count of the day the step was added and never a difference from the previous upload.
A row condition at tier 1 that removes some rows of a sample and keeps others removes rows and no sample. Where the number cannot be given the row says why in plain words (a column drop removes no
sample; a place with no sample id column; a step the audit log has no record of), never an invented number.

Consumed by: app/handlers/export_handlers.py (README.txt, report.qmd, audit_steps.yaml), app/tests/test_audit_steps_table.py. If deleted: the three files lose the counts and the words of a step.

# @deps
# provides: function:removed_of, function:removed_names_lines, function:removed_names_heading, function:card_removed, function:step_facts, function:rows_removed_words, function:samples_removed_words, function:readme_line
# consumes: app/modules/audit_try.py (stage_sentence: the one sentence of a condition), app/modules/audit_log.py (EVENT_ADDED)
# consumed_by: app/handlers/export_handlers.py, app/handlers/audit_stack.py (the step card), app/tests/test_audit_steps_table.py
# doc: .claude/design/studies/export_as_session_2026-12/DESIGN.md section 4
# @end_deps
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from app.modules.audit_log import EVENT_ADDED, ids_shortened
from app.modules.audit_try import stage_sentence
from utils.entity_words import EntityWords

DROP = "drop_column"
NO_LOG = "not given: the audit log has no record of this step (it was written before the log existed, or the log could not be read)"
NOT_REMEASURED_NOTE = ("not given: this step was measured again after a metadata update before the app counted the {plural} again; apply the steps again with an update to give "
                       "the count")
DROP_WHY = "a column drop removes no row, so no {noun}"
NAMES_NOT_KEPT = ("the names were not kept when this step was measured again after a metadata update; apply the steps again with an update to give them")   # PROVISIONAL words
NAMES_NOT_A_LIST = "the names stored in the session file are not a list of names"   # PROVISIONAL words
NOT_MEASURED_AGAIN = "not given: a step was removed and this step has not been measured again"   # PROVISIONAL words


def what_words(record: Mapping[str, Any]) -> str:
    """The one sentence of the step: the words of the condition, or the column that is dropped (the same words the audit log records)."""
    params = record.get("params") or {}
    if record.get("action") == DROP:
        return f"drop the column {params.get('column')}"
    try:
        return stage_sentence(params)
    except (KeyError, TypeError):
        return f"{record.get('action', 'step')} {params}"


def _count(value: Any) -> Optional[int]:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _log_record(audit_records: Sequence[Mapping[str, Any]], step_id: Any, place: Any) -> Optional[Mapping[str, Any]]:
    """The `step_added` record of a step at a place (the last one when it was added again after a removal)."""
    found = None
    for record in audit_records:
        if record.get("event") == EVENT_ADDED and record.get("step_id") == step_id and record.get("place") == place:
            found = record
    return found


def removed_of(record: Mapping[str, Any], audit_records: Sequence[Mapping[str, Any]], entity: EntityWords) -> Dict[str, Any]:
    """The entities that lost ALL their rows at the place of one step, the one reading of it for the step card, `audit_steps.yaml` and the report (D-2064): `samples_removed` (int or None),
    `samples_note`, `removed_ids` (the list, or None when no names can be given) and `names_why` (why not; "" when there is a list). `record`: a step record of the export or a node of the session.
    Nothing is counted here: the number and the names are the ones written when the step was added (audit log) or measured again after a metadata update or a removal."""
    again = record.get("remeasured") or {}
    samples: Optional[int] = None
    names: Optional[List[str]] = None
    note = why = ""
    if (record.get("action") or record.get("node_type")) == DROP:
        samples, note, names = 0, DROP_WHY.format(noun=entity.noun), []
    elif again.get("not_known"):
        note = NOT_MEASURED_AGAIN
    elif _count(again.get("rows_before")) is not None and _count(again.get("rows_after")) is not None:
        # D-1338: after a metadata update the step counts as applied anew, so the samples are the ones counted on the new data against what the original recipe gives there
        # (`metadata_update.reapply`), never the count of the day the step was added and never a difference from the previous upload
        if "samples_removed" in again:
            samples, note = _count(again.get("samples_removed")), str(again.get("samples_note") or "")
            names = [] if samples == 0 else again.get("samples_removed_ids")
            why = NAMES_NOT_KEPT if samples and names is None else ""
            if names is not None and not (isinstance(names, list) and all(isinstance(n, str) for n in names)):
                names, why = None, NAMES_NOT_A_LIST      # a value of a session file is not shown as names before it is checked
        else:
            note = NOT_REMEASURED_NOTE.format(plural=entity.plural)
    else:
        logged = _log_record(audit_records, record.get("id"), record.get("place"))
        removed = (logged or {}).get("removed_ids") or {}
        if logged is None:
            note = NO_LOG
        elif removed.get("ids") is None:
            note = f"not given: {removed.get('why') or 'the audit log gives no ids for this step'}"
        else:
            samples, note, names = _count(removed.get("distinct")), f"by the column {removed.get('column')}", list(removed["ids"])
    if samples is None:
        why = note.removeprefix("not given: ")
    return {"samples_removed": samples, "samples_note": note, "removed_ids": None if samples is None or names is None else [str(n) for n in names], "names_why": why}


def removed_names_lines(facts: Sequence[Mapping[str, Any]], entity: EntityWords) -> List[str]:
    """The names under the audit table of the report (D-2064): plain text, one line per step that removes rows, numbered as in the table; a long list is shortened and says where the whole one is.
    [] when no step removes rows. The reader escapes each line. PROVISIONAL words."""
    lines: List[str] = []
    for number, fact in enumerate(facts, 1):
        if fact.get("action") == DROP:
            continue
        names = fact.get("removed_ids")
        if names is None:
            said = f"no names can be given ({fact.get('names_why')})"
        elif not names:
            said = "none"
        else:
            said = ids_shortened(names, f"the whole list is in audit_steps.yaml, removed_ids of step {fact.get('id')}")
        lines.append(f"Step {number}: {said}")
    return lines


def removed_names_heading(entity: EntityWords) -> str:
    return f"{entity.title()} with no row left at the place of each step (one that only lost some of its rows is not named):"


def card_removed(removed: Mapping[str, Any], entity: EntityWords) -> tuple:
    """(the line of a step card, the text behind it or "") from `removed_of` (PROVISIONAL words)."""
    names = removed.get("removed_ids")
    if names is None:
        return f"No {entity.noun} names can be given: {removed.get('names_why')}.", ""
    if not names:
        return f"No {entity.noun} lost all its rows at this place.", ""
    return (f"{len(names)} {entity.word(len(names))} with no row left at this place",
            ids_shortened(names, "the whole list is in audit_steps.yaml of an export (removed_ids of this step)"))


def step_facts(records: Sequence[Mapping[str, Any]], audit_records: Sequence[Mapping[str, Any]], entity: EntityWords) -> List[Dict[str, Any]]:
    """One dict per step record (`audit_places.place_step_records`), in the same order: `what`, `where`, `why` (the reason, then the note of the place), `rows_removed` (int or None), `samples_removed`
    (int or None), `samples_note` (why the number is not given, or what it means; "" when it is a plain count), `plots`, `date` (the day), `committed_at`."""
    facts: List[Dict[str, Any]] = []
    for record in records:
        again = record.get("remeasured") or {}          # the rows measured again after a metadata update win over the rows of the day the step was added (audit_add)
        remeasured = _count(again.get("rows_before")) is not None and _count(again.get("rows_after")) is not None
        before, after = (_count(again.get("rows_before")), _count(again.get("rows_after"))) if remeasured else (_count(record.get("rows_before")), _count(record.get("rows_after")))
        not_known = bool(again.get("not_known"))      # never the rows of the day the step was added: a removal changed what stands before it
        if not_known:
            before = after = None
        rows = before - after if before is not None and after is not None else None
        removed = removed_of(record, audit_records, entity)
        if record.get("action") == DROP:
            rows = 0 if rows is None else rows
            not_known = False
        reason = str(record.get("reason") or "")
        why = f"{reason} Note at this place: {record['place_note']}" if record.get("place_note") else reason
        stamp = str(record.get("committed_at") or "")
        facts.append({
            "what": what_words(record), "where": record.get("place_words") or record.get("place") or "", "why": why, "rows_removed": rows, "rows_not_known": not_known, **removed, "id": record.get("id"), "action": record.get("action"), "plots": list(record.get("plots") or []), "date": stamp[:10], "committed_at": stamp,
        })
    return facts


def rows_removed_words(fact: Mapping[str, Any]) -> str:
    if fact.get("rows_not_known"):
        return "not known"
    return str(fact["rows_removed"]) if fact.get("rows_removed") is not None else "not recorded"


def samples_removed_words(fact: Mapping[str, Any]) -> str:
    """The cell of the samples removed: the count, or the plain reason it is not given."""
    if fact.get("samples_removed") is None:
        return str(fact.get("samples_note") or "not given")
    return f"{fact['samples_removed']} ({fact['samples_note']})" if fact.get("samples_note") else str(fact["samples_removed"])


def readme_line(number: int, fact: Mapping[str, Any], entity: EntityWords, plot_name: Callable[[str], str] = str) -> str:
    """One step of the README: what, where, why, the two counts, the plots and the date."""
    plots = ", ".join(map(plot_name, fact["plots"])) or "none"
    return (f"  {number}. {fact['what']} -- where: {fact['where']} -- why: {fact['why'] or '(no reason)'} -- rows removed: {rows_removed_words(fact)} -- {entity.plural} removed: {samples_removed_words(fact)}"
            f" -- plots affected: {plots} -- date: {fact['date'] or 'not recorded'}")
