"""The audit log: one history file per session, one record per line, never rewritten (ledger D-0673, D-0677 to D-0679, D-0681, D-0683, D-0684, D-0688, D-0689, D-0748, D-0817; AUDIT-LOG-DESIGN-AND-BUILD).

Pure of Shiny. The design page is `.claude/design/studies/scratch_records_2026-11/panel/audit_log/DESIGN_FOR_THE_OWNER.md`; what follows is what was ACCEPTED and built:

- ONE history file per session, `audit_log.jsonl` (named `<session id>.audit_log.jsonl`, in `<app folder>/logs/audit_logs`, D-0748): one record per event, one line per record, fixed field names, added to
  and never rewritten. Each record carries the hash of the one before (`prev`) and its own (`hash`): an edit or a removed record in the middle is detected. The log does NOT prove who typed the initials, that
  the clock was right, or (without the last hash written elsewhere: the run file, the README and the view of an export) that the end was not cut.
- A closed list of events (`EVENTS`): the log is opened; a step is added (one record per place: the app writes a decision one place at a time, D-0780); a step is removed (one record per place, a SHORT
  record: who, when, no reason, D-0684, D-0817); a session is restored; an export is made. Nothing else: no trial, no exploration filter, no change of view (D-0783: a tried step has no record).
- "Who" is the initials typed once per session, written as "typed in the app, not checked", else "not recorded" (D-0677). The mark is written "user verified - marked" (D-0681).
- The ids of the removed rows are written ALL, complete, inside the step's record as ONE list per place (D-0688, D-0689): the entities that lost all their rows at that place. A place with no entity id column
  has no ids to write: the record says so and gives the counts (never invents a row number). A warning tells when a record or the file passes a limit (`LIMITS`; the numbers are PROVISIONAL and named here
  only); nothing is ever cut or blocked.
- The human view (`render_view`) is made from the file at each export, never edited; it opens with what it was made from and the last hash, and says what the log can and cannot show.
- The log goes with its session: deleting a session deletes its log, and the confirmation says so (`delete_notice`, D-0683).

The time is the local time with its UTC offset (D-0928); `export_made` is written after the bundle is complete (D-0929).

PROVISIONAL (the builder's words and choices; the owner reads them): every sentence of the view, the event names, the field names, the limits, that the file
sits in `logs/audit_logs` (the design said "in the session folder"; D-0748 puts the logs in the app's logs folder, D-0683 says it goes with the session, which `delete_for_session` does).

# @deps
# provides: function:check_chain_bytes, constant:EVENT_IMPORTED, class:AuditLog, class:AuditLogError, function:step_added_record, function:step_removed_record, function:not_done_record, function:render_view, function:log_path, function:delete_for_session, function:size_level, function:size_line, function:delete_notice, constant:EVENTS, constant:LIMITS
# consumes: app/modules/app_root.py (app_folder: the folder of the audit logs)
# consumed_by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/export_handlers.py, app/handlers/session_handlers.py, app/tests/test_audit_log.py
# doc: .claude/knowledge/decision_ledger.md (D-0673, D-0677 to D-0679, D-0681, D-0683, D-0684, D-0688, D-0689, D-0748, D-0817, D-0928, D-0929)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from app.modules.qmd_text import one_line
from app.modules.session_register import by_words
from app.modules.trial_guard import refuse_trial_steps
from utils import timestamps

try:                                    # an advisory lock is how two sessions of one app add to one file safely; where the OS has none the add still goes (one writer at a time in practice)
    import fcntl
except ImportError:                     # pragma: no cover - not on the platforms of the project
    fcntl = None                        # type: ignore[assignment]

LOCK_TRY_SECONDS = 0.2                # PROVISIONAL: the one short attempt of a record that a step waits for (item 577): another page of the same session writes in milliseconds, and the app never stands still for it
LOCK_WAIT_SECONDS = 10.0              # PROVISIONAL: how long a record waits for another program to let go of the log file (a write takes milliseconds)
EVENT_OPENED = "log_opened"
EVENT_ADDED = "step_added"
EVENT_REMOVED = "step_removed"
EVENT_RESTORED = "session_restored"
EVENT_EXPORT = "export_made"
EVENT_METADATA = "metadata_changed"         # S7, D-1017: the metadata the session reads changed: which version, why, the tables built again
EVENT_REAPPLIED = "steps_reapplied"         # S7, D-1019: after a metadata change the steps were applied again: re-measured, set aside or back
EVENT_IMPORTED = "imported"                 # ES-4, D-1318: the session was imported from a zip; the carried log goes on with this record (from which session id and export name, the run record's hashes; PROVISIONAL fields)
EVENTS = (EVENT_OPENED, EVENT_ADDED, EVENT_REMOVED, EVENT_RESTORED, EVENT_EXPORT, EVENT_METADATA, EVENT_REAPPLIED, EVENT_IMPORTED)   # the closed list: nothing else is ever written (D-0679; widened by D-1017, D-1019, D-1318)

LOG_SUFFIX = ".audit_log.jsonl"
NOT_RECORDED = "not recorded"
WHO_NOTE = "typed in the app, not checked"
SEED_STEP = "reshuffle_seed"          # the `action` of the records of a pinned seed (Reshuffle): an audit step that changes the picture and no row
NOT_ADDED = "not added"               # the `not_done` field of a `step_removed` record: the line of a step is written first (item 577), and the step then failed
NOT_REMOVED = "not removed"           # the same for the line of a removal whose save was refused
NOT_REAPPLIED = "not applied again"   # the same for the steps a metadata update applied again and could not save
MARK_WORDS = "user verified - marked"                      # D-0681
# PROVISIONAL limits (bytes) of the size warning (D-0689: the numbers are not decided; named here so that they change in one place). Nothing is blocked or cut at any of them.
LIMITS = {"record_notice": 1_000_000, "record_strong": 10_000_000, "log_notice": 10_000_000, "log_strong": 50_000_000}


class AuditLogError(Exception):
    """The log cannot be read as a log (a line that is not a record, a broken chain): the message names the line. Never repaired silently."""


class AuditLogDamaged(AuditLogError):
    """The file of the log is cut or was changed: no record is added to it, and trying again does not help (a log that another program holds is not this)."""


def log_path(folder: Path, session_id: str) -> Path:
    """The file of a session's log inside `folder` (`<app folder>/logs/audit_logs`). The session id has only letters, digits and underscore (S1)."""
    safe = "".join(c for c in str(session_id) if c.isalnum() or c in "_-")
    if not safe:
        raise ValueError("A log needs a session id.")
    return Path(folder) / f"{safe}{LOG_SUFFIX}"


def delete_for_session(folder: Path, session_id: str) -> bool:
    """Delete the log of a session with the session (D-0683). True when a file was removed. Never raises for a file that is not there."""
    path = log_path(folder, session_id)
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False


def check_chain_bytes(data: bytes, scratch: Path) -> List[Dict[str, Any]]:
    """The records of a log given as bytes (a copy carried in a zip), after the same chain check as `AuditLog.read` (D-1318, ES-4). `scratch` is a folder the caller owns and removes.
    Raises `AuditLogError` (naming the line) for a line that is not a record, a broken chain or a changed record; also for bytes that are not UTF-8."""
    path = Path(scratch) / "carried.audit_log.jsonl"
    path.write_bytes(data)
    return AuditLog(path).read()


def _text(raw: bytes) -> str:
    """The text of a log. Bytes that are no UTF-8 (a write cut inside a letter, a file saved in another encoding) are damage: trying again cannot work."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise AuditLogDamaged(f"The audit log is not readable text ({error}). The log is not used as it is; nothing was changed in it.") from error


def delete_notice(session_id: str) -> str:
    """The sentence a session's deletion adds to its confirmation (D-0683; PROVISIONAL words)."""
    return "The audit log of this session is deleted with it. The log of the ids is deleted with it too. Exports already made keep their own copy of both logs."


def _canonical(record: Mapping[str, Any]) -> str:
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def _hash_of(record: Mapping[str, Any]) -> str:
    body = {k: v for k, v in record.items() if k != "hash"}
    return hashlib.sha256(_canonical(body).encode("utf-8")).hexdigest()


def _who(initials: str) -> Dict[str, str]:
    typed = str(initials or "").strip()
    return {"who": typed, "who_note": WHO_NOTE} if typed else {"who": NOT_RECORDED, "who_note": ""}


def _lock(handle, wait: float) -> None:
    """The exclusive lock of one write, waited for at most `wait` seconds: a program that holds the file and does not move (stopped, or stuck on a slow drive) must not keep the app waiting for ever."""
    end = time.monotonic() + wait
    while True:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() >= end:
                raise AuditLogError(f"another program, perhaps a second copy of the app, is holding the log file (waited {wait:g} seconds); no record was added to it") from None
            time.sleep(0.05)


class AuditLog:
    """The log file of ONE session: add a record, read them all, check the chain. The file is opened for every call (no handle is kept), so two processes may add to it."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    # -- reading
    def _lines(self) -> List[str]:
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return []
        return [line for line in _text(raw).split("\n") if line.strip()]

    def read(self) -> List[Dict[str, Any]]:
        """Every record in the order written. `AuditLogError` (naming the line) for a line that is not a record, a broken chain, or a record whose hash does not match."""
        records: List[Dict[str, Any]] = []
        previous = ""
        for number, line in enumerate(self._lines(), start=1):
            try:
                record = json.loads(line)
            except ValueError as error:
                raise AuditLogDamaged(f"Line {number} of the audit log is not a record ({error}). The log is not used as it is; nothing was changed in it.") from error
            if not isinstance(record, dict) or record.get("event") not in EVENTS:
                raise AuditLogDamaged(f"Line {number} of the audit log is not a record of a known event. The log is not used as it is; nothing was changed in it.")
            if record.get("prev") != previous:
                raise AuditLogDamaged(f"Line {number} of the audit log does not follow the line before it (a record was removed or inserted). The log is not used as it is; nothing was changed in it.")
            if record.get("hash") != _hash_of(record):
                raise AuditLogDamaged(f"Line {number} of the audit log was changed after it was written (its hash does not match). The log is not used as it is; nothing was changed in it.")
            previous = record["hash"]
            records.append(record)
        return records

    def last_hash(self) -> str:
        """The hash of the last record ("" for an empty log). Written in the exports so that a later cut of the end can be seen."""
        records = self.read()
        return records[-1]["hash"] if records else ""

    def size(self) -> int:
        try:
            return self.path.stat().st_size
        except FileNotFoundError:
            return 0

    # -- writing
    def append(self, event: str, fields: Mapping[str, Any], when: Optional[str] = None, wait: Optional[float] = None) -> Dict[str, Any]:
        """Add one record at the end (`append_many` with one record)."""
        return self.append_many([(event, fields)], when=when, wait=wait)[0]

    def append_many(self, events: Sequence[Tuple[str, Mapping[str, Any]]], when: Optional[str] = None, wait: Optional[float] = None) -> List[Dict[str, Any]]:
        """Add records at the end, ALL OR NONE (item 577: a step written at several places has all its lines or none), under one exclusive lock: the order numbers and the hashes are taken from the
        file AS IT IS NOW (a second writer cannot make two records with one number). Every event must be in `EVENTS`. The lines are flushed to the disk before the lock is released; when the write or
        the flush fails (a full disk), the bytes THIS call put in the file are taken out again, so that the log stays readable and the next try can add to it; no earlier line is touched. Raises
        `AuditLogError` when the file already has a line that is not a record (a log that was cut or edited is never added to: the user is told, nothing is repaired), and when another program holds
        the file for longer than `wait` seconds (`LOCK_WAIT_SECONDS`; nothing is written then). `OSError` when the file cannot be opened or written."""
        for event, _fields in events:
            if event not in EVENTS:
                raise ValueError(f"'{event}' is not an event of the audit log; the known ones are {', '.join(EVENTS)}.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a+b", buffering=0) as handle:      # unbuffered: a failed write leaves nothing in memory that closing would still put in the file
            if fcntl is not None:
                _lock(handle, LOCK_WAIT_SECONDS if wait is None else wait)
            try:
                handle.seek(0)
                content = handle.read()
                lines = [line for line in _text(content).split("\n") if line.strip()]
                last: Dict[str, Any] = {}
                if lines:
                    try:
                        last = json.loads(lines[-1])
                    except ValueError as error:
                        raise AuditLogDamaged(f"The last line of the audit log is not a record ({error}); no record is added to a log that was cut or edited.") from error
                    if _hash_of(last) != last.get("hash"):
                        raise AuditLogDamaged("The last record of the audit log does not match its hash; no record is added to a log that was changed.")
                records: List[Dict[str, Any]] = []
                for event, fields in events:
                    record: Dict[str, Any] = {"seq": int(last.get("seq", 0)) + 1, "time": when or timestamps.now_iso(), "event": event, **fields, "prev": last.get("hash", "")}
                    record["hash"] = _hash_of(record)
                    records.append(record)
                    last = record
                data = memoryview("".join(_canonical(r) + "\n" for r in records).encode("utf-8"))
                try:
                    while data:
                        data = data[handle.write(data):]
                    os.fsync(handle.fileno())
                except BaseException:
                    handle.truncate(len(content))
                    raise
            finally:
                if fcntl is not None:
                    fcntl.flock(handle, fcntl.LOCK_UN)
        return records

    def open_if_new(self, session_id: str, recipe_id: str, recipe_sha256: str, data_batch_hash: str, app_version: str = "", wait: Optional[float] = None) -> None:
        """Write the record that opens the log (the recipe and the data the session was made on, their hashes, the app's version) when the file does not exist yet."""
        if self.path.exists() and self._lines():
            return
        self.append(EVENT_OPENED, {"session_id": session_id, "recipe_id": recipe_id, "recipe_sha256": recipe_sha256, "data_batch_hash": data_batch_hash, "app_version": app_version}, wait=wait)


# ------------------------------------------------------------------------------------------------------------------------------
# The records
# ------------------------------------------------------------------------------------------------------------------------------


def step_added_record(node: Mapping[str, Any], *, what_words: str, place_words: str, initials: str, reaches: Sequence[Mapping[str, Any]] = (), warnings: Sequence[Mapping[str, str]] = (),
                      removed_ids: Optional[Mapping[str, Any]] = None, order_in_decision: Tuple[int, int] = (1, 1), figures: Any = None) -> Dict[str, Any]:
    """The fields of a `step_added` record for the node written at one place (the node is the one `audit_add.stamp_added` made). `removed_ids`: `{"column", "ids", "distinct", "why"}` as
    `PlaceTrial.removed_ids` gives it (for a drop: None, the record lists the columns). `order_in_decision`: (this place's number, the number of places the decision was tried at)."""
    refuse_trial_steps([node])      # trial slice T0: a tried step has no record
    params = dict(node.get("params") or {})
    fields: Dict[str, Any] = {
        "step_id": node.get("id"), "action": node.get("node_type"), "what": what_words, "params": params, "reason": node.get("reason", ""),
        "place": node.get("place"), "place_words": place_words, "decision_places": list(node.get("decision_places") or [node.get("place")]), "place_number": list(order_in_decision),
        **_who(initials),
        "applied_at": node.get("applied_at", ""), "marked": MARK_WORDS if node.get("user_verified") else "not marked", "marked_at": node.get("verified_at", ""),
        "rows_before": node.get("rows_before"), "rows_after": node.get("rows_after"), "columns_before": node.get("columns_before"), "columns_after": node.get("columns_after"),
        "reaches": [{"node": r.get("node"), "words": r.get("words"), "kind": r.get("kind"), "state": r.get("state")} for r in reaches],
        "warnings": [{"name": w.get("name", ""), "text": w.get("text", "")} for w in warnings],
    }
    if str(node.get("place_note") or "").strip():
        fields["place_note"] = str(node["place_note"]).strip()          # the optional note of this place (D-0782 point 1); the reason above is the decision's
    if node.get("node_type") == "drop_column":
        fields["columns_dropped"] = [params.get("column")]
    else:
        fields["removed_ids"] = dict(removed_ids) if removed_ids is not None else {"column": None, "ids": None, "distinct": None, "why": "not computed"}
    if figures is not None:
        fields["figures"] = figures       # what this step takes away from each figure it reaches (`removal_facts.figure_records`), or {"not_computed": why}
    return fields


def not_done_record(node: Mapping[str, Any], *, place_words: str, initials: str, not_done: str, why: str) -> Dict[str, Any]:
    """The fields of a `step_removed` record that takes back a line written before a step that then failed (item 577): the file is only added to."""
    return {**step_removed_record(node, place_words=place_words, initials=initials), "not_done": not_done, "why": why}


def step_removed_record(node: Mapping[str, Any], *, place_words: str, initials: str, now_in_force: Optional[Sequence[Mapping[str, Any]]] = None, figures_now: Any = None) -> Dict[str, Any]:
    """The fields of a SHORT `step_removed` record (D-0684, D-0817): which step at which place, by whom; no reason is asked. `now_in_force`: the places the decision still holds."""
    return {"step_id": node.get("id"), "action": node.get("node_type"), "place": node.get("place"), "place_words": place_words, "params": dict(node.get("params") or {}),
            **_who(initials), "still_written_at": [n.get("place") for n in (now_in_force or ()) if n.get("id") == node.get("id")],
            **({"figures_now": figures_now} if figures_now is not None else {})}


# ------------------------------------------------------------------------------------------------------------------------------
# The size warning (D-0689)
# ------------------------------------------------------------------------------------------------------------------------------


def size_level(size: int, kind: str) -> str:
    """"" below the notice limit, "notice" above it, "strong" above the strong limit. `kind` is "record" or "log"."""
    if size > LIMITS[f"{kind}_strong"]:
        return "strong"
    if size > LIMITS[f"{kind}_notice"]:
        return "notice"
    return ""


def _megabytes(size: int) -> str:
    return f"{size / 1_000_000:.1f} MB"


def size_line(log_bytes: int, longest_record_bytes: int = 0) -> str:
    """The quiet line of the Pipeline Audit panel and of the Export panel when a limit is passed (D-0689; PROVISIONAL words); "" below every limit."""
    level = size_level(log_bytes, "log")
    record_level = size_level(longest_record_bytes, "record")
    if "strong" in (level, record_level):
        return f"The audit log is large ({_megabytes(log_bytes)}): the bundle will be slow to send and open. The log is complete; nothing is left out."
    if "notice" in (level, record_level):
        return f"Audit log: {_megabytes(log_bytes)} (some steps hold long lists of ids). It is in every export."
    return ""


# ------------------------------------------------------------------------------------------------------------------------------
# The human view
# ------------------------------------------------------------------------------------------------------------------------------
ID_DISPLAY = 20                        # the number of ids the view shows for a place before "and N more" (a display choice, set once)
NO_STEP_TEXT = ("NO AUDIT STEP WAS APPLIED in this session. The tables and figures are the result of the recipe as written. Exploration filters are for looking only: "
                "they are not logged and changed no table or figure.")                                                                      # D-0679
LIMITS_TEXT = ("WHAT THIS LOG CAN AND CANNOT SHOW: a change to the file after an export shows if you hold that export's last record hash. It cannot show who typed the initials, or that the "
               "computer's clock was right. A step that was only tried is not in this log.")                                                  # D-0681


def _ids_text(removed: Optional[Mapping[str, Any]], seq: Any) -> str:
    if not removed:
        return ""
    ids = removed.get("ids")
    if ids is None:
        return f"      Ids:    none to write ({removed.get('why') or 'no entity id column at this place'})"
    return f"      Ids ({removed.get('column')}): {len(ids)} lost all their rows here: {_ids_shown(ids, seq)}" if ids else f"      Ids ({removed.get('column')}): no id lost all its rows here"


def ids_shortened(ids: Sequence[Any], where: str) -> str:
    """The first `ID_DISPLAY` ids, then "and N more: <where>" (`where` says which file holds the whole list). Each id on one line, so that no id can look like a line of its own."""
    shown = ", ".join(one_line(i) for i in ids[:ID_DISPLAY])
    return shown + (f" and {len(ids) - ID_DISPLAY} more: {where}" if len(ids) > ID_DISPLAY else "")


def _ids_shown(ids: Sequence[Any], seq: Any) -> str:
    return ids_shortened(ids, f"see audit_log.jsonl, record {seq}")


def _figure_lines(figures: Any, seq: Any, now: bool) -> List[str]:
    """The figure lines of a record (item 577; PROVISIONAL words). `now`: the figures with every step in force, against the original recipe; else what one step takes away."""
    head = "Figures now, with the steps still in force, against the original recipe" if now else "Figures (what this step takes away)"
    if figures is None:
        return []
    if isinstance(figures, Mapping):
        return [f"      {head}: not computed ({figures.get('not_computed')})."]
    if not figures:
        return [f"      {head}: none loses anything by the audit steps."] if now else []
    lines = [f"      {head}:"]
    for f in figures:
        if f.get("why"):
            lines.append(f"        Figure \"{f.get('name')}\": the app cannot tell how many {f.get('entity')} it still counts.")
            continue
        lines.append(f"        Figure \"{f.get('name')}\": {f.get('entity')} {f.get('before')} before, {f.get('after')} after.")
        if f.get("gone"):
            lines.append(f"          No longer counted ({len(f['gone'])}): {_ids_shown(f['gone'], seq)}")
        if f.get("fewer"):
            lines.append(f"          With lines removed ({len(f['fewer'])}): {_ids_shown(f['fewer'], seq)}")
    return lines


BUNDLE_NOTE = ("This copy ends before the export it belongs to: an export is written into the log of the session only after the bundle is complete (an export that fails is never "
               "recorded as made). The log of the session then holds an EXPORT MADE record that names the last record hash below.")   # PROVISIONAL words


def _states(records: Sequence[Mapping[str, Any]]) -> Tuple[Dict[int, str], List[Mapping[str, Any]], List[Mapping[str, Any]]]:
    """(the state of each `step_added` record by its `seq`, the lines taken back as not added, the removals that stand), read in the order written: the same step at the same place can be
    written again after its line was taken back, so a later line never speaks for an earlier one (item 577)."""
    adds: Dict[Tuple[Any, Any], List[int]] = {}
    states: Dict[int, str] = {}
    not_added: List[Mapping[str, Any]] = []
    removals: List[Tuple[Mapping[str, Any], List[int]]] = []      # a removal that stands, with the adds it took
    for r in records:
        key = (r.get("step_id"), r.get("place"))
        if r["event"] == EVENT_ADDED:
            adds.setdefault(key, []).append(r["seq"])
        elif r["event"] != EVENT_REMOVED:
            continue
        elif r.get("not_done") == NOT_ADDED:
            not_added.append(r)
            standing = [n for n in adds.get(key, []) if n not in states]
            if standing:
                states[standing[-1]] = "NOT ADDED"
        elif r.get("not_done") == NOT_REMOVED:
            for i in range(len(removals) - 1, -1, -1):
                if (removals[i][0].get("step_id"), removals[i][0].get("place")) == key:
                    for n in removals.pop(i)[1]:
                        states.pop(n, None)
                    break
        elif not r.get("not_done"):
            took = [n for n in adds.get(key, []) if n not in states]
            states.update({n: "REMOVED" for n in took})
            removals.append((r, took))
    return states, not_added, [r for r, _ in removals]


def unrecorded_steps(records: Sequence[Mapping[str, Any]], nodes: Sequence[Mapping[str, Any]]) -> int:
    """How many of the applied `nodes` have no record in the log: no `step_added` line for the step at its place that is still in force (a line that takes another back removes nothing)."""
    states = _states(records)[0]
    recorded = {(r.get("step_id"), r.get("place")) for r in records if r["event"] == EVENT_ADDED and r["seq"] not in states}
    return sum(1 for n in nodes if (n.get("id"), n.get("place")) not in recorded)


def render_view(records: Sequence[Mapping[str, Any]], *, session_label: str = "", recipe_id: str = "", id_log_line: str = "", name: str = "audit_log.jsonl", unrecorded: int = 0, note: str = "") -> str:
    """The human view of a log: what it was made from, a summary, the steps with their state, then the events in order; every field of every record is shown; the words in capitals are fixed so that a text
    search finds every event of a kind. With no step it opens with `NO_STEP_TEXT`. Pure: the text depends only on the records."""
    last = records[-1]["hash"] if records else ""
    added = [r for r in records if r["event"] == EVENT_ADDED]
    states, not_added, removed = _states(records)
    in_force = [r for r in added if states.get(r["seq"], "in force") == "in force"]
    exports = [r for r in records if r["event"] == EVENT_EXPORT]
    unmarked = [r for r in added if r.get("marked") != MARK_WORDS and r.get("action") != SEED_STEP]      # a seed has no trial and no mark
    # the name each place was written with (a record holds the node id; the name is the one the record of the step stored, D-1766); a place no record names keeps its id
    named = {r.get("place"): r.get("place_words") for r in records if r.get("place") and r.get("place_words")}
    lines = [f"AUDIT LOG  session \"{session_label}\"  recipe {recipe_id}".rstrip(),
             f"Made from {name} ({len(records)} records). Do not edit: it is made again from the file. Last record hash: {last or 'none'}"]
    if id_log_line:
        lines.append(id_log_line)
    if note:
        lines.append(note)
    lines += ["", "SUMMARY"]
    if unrecorded:
        lines += [f"  {unrecorded} applied audit step(s) have NO RECORD in this log (made before the log existed, or the log could not be written). They are in audit_steps / audit_steps.yaml and in the audit recipe."]
    if not added and not unrecorded:
        lines += [f"  {NO_STEP_TEXT}"]
    elif added:
        lines += [f"  Steps added: {len(added) - len(not_added)} (one record for each place)    removed later: {len(removed)}    in force now: {len(in_force)}",
                  *([f"  Steps written here and then NOT ADDED (they changed nothing): {len(not_added)}"] if not_added else []),
                  f"  Exports: {len(exports)}",
                  f"  Places not marked user verified when a step was added: {len(unmarked)}",
                  "  Exploration filters are not in this log and change no table or figure."]
    lines += ["", "STEPS"]
    for r in added:
        state = states.get(r["seq"], "in force")
        lines.append(f"  {str(r.get('step_id'))[:8]}  {r.get('what')}   at {r.get('place_words')}   {state}")
    if not added:
        lines.append("  none")
    lines += ["", "EVENTS"]
    for r in records:
        stamp = f"[{r['seq']}] {r.get('time')}"
        if r["event"] == EVENT_OPENED:
            lines += [f"{stamp}  LOG OPENED  session {r.get('session_id')}  recipe {r.get('recipe_id')}", f"      recipe sha256 {r.get('recipe_sha256')}  data batch {r.get('data_batch_hash')}  app {r.get('app_version') or 'unknown'}"]
        elif r["event"] == EVENT_ADDED:
            lines += [f"{stamp}  STEP ADDED  {str(r.get('step_id'))[:8]} {by_words(r.get('who'))}" + (f" ({r.get('who_note')})" if r.get("who_note") else ""),
                      f"      What:   {r.get('what')}", f"      Why:    {r.get('reason')}",
                      *([f"      Note:   {r.get('place_note')}  (for this place only)"] if r.get("place_note") else []),
                      f"      Place:  {r.get('place_words')}  (place {r.get('place_number', ['?', '?'])[0]} of {r.get('place_number', ['?', '?'])[1]} of this decision)",
                      *([] if r.get("action") == SEED_STEP else [
                          f"      Rows:   {r.get('rows_before')} -> {r.get('rows_after')}   Columns: {r.get('columns_before')} -> {r.get('columns_after')}",
                          f"      Marked: {str(r.get('marked')).upper()} at {r.get('marked_at')}"])]
            if r.get("action") == SEED_STEP:
                continue                    # no rows, ids, places reached or mark
            if r.get("columns_dropped"):
                lines.append(f"      Dropped columns: {', '.join(str(c) for c in r['columns_dropped'])}")
            ids = _ids_text(r.get("removed_ids"), r["seq"])
            if ids:
                lines.append(ids)
            lines += _figure_lines(r.get("figures"), r["seq"], now=False)
            reached = r.get("reaches") or []
            lines.append(f"      Reaches: {len(reached)} " + ("(" + "; ".join(f"{x.get('words')} {x.get('state')}" for x in reached) + ")" if reached else "tables and plots"))
            for w in r.get("warnings") or []:
                lines.append(f"      WARNING shown ({w.get('name') or 'warning'}): \"{w.get('text')}\"")
        elif r["event"] == EVENT_REMOVED and r.get("not_done"):
            lines.append(f"{stamp}  STEP {str(r.get('not_done')).upper()}  {str(r.get('step_id'))[:8]}  at {r.get('place_words')}: the line before says it was, but the app could not do it, and nothing changed. {r.get('why') or ''}".rstrip())
        elif r["event"] == EVENT_REMOVED:
            lines += [f"{stamp}  STEP REMOVED  {str(r.get('step_id'))[:8]} {by_words(r.get('who'))}" + (f" ({r.get('who_note')})" if r.get("who_note") else ""),
                      f"      Place:  {r.get('place_words')}", f"      Still written at: {', '.join(named.get(x) or str(x) for x in r.get('still_written_at') or []) or 'no other place'}"]
            lines += _figure_lines(r.get("figures_now"), r["seq"], now=True)
        elif r["event"] == EVENT_RESTORED:
            lines.append(f"{stamp}  SESSION RESTORED  {r.get('steps_in_force')} steps in force")
        elif r["event"] == EVENT_METADATA:
            lines += [f"{stamp}  METADATA CHANGED  {r.get('from') or 'none'} -> {r.get('to')}  sha256 {r.get('new_sha256')}",
                      f"      Why:    {r.get('why')}", f"      Tables built again: {', '.join(r.get('tables_rebuilt') or []) or 'none'}"]
        elif r["event"] == EVENT_REAPPLIED:
            removed_first = ", ".join(f"{str(x.get('step_id'))[:8]} at {named.get(x.get('place')) or x.get('place')}" for x in r.get("after_removal") or [])
            lines.append(f"{stamp}  STEPS MEASURED AGAIN  after the removal of {removed_first}" if removed_first else f"{stamp}  STEPS APPLIED AGAIN  on metadata {r.get('metadata_version')}")
            for x in r.get("step_results") or []:
                state = {"set aside": "SET ASIDE (not applied)", "back": "BACK (runs again)", "not known": "applied, COULD NOT BE MEASURED"}.get(x.get("state"), "applied")
                rows = f"rows {x.get('rows_before')} -> {x.get('rows_after')}" if x.get("rows_before") is not None else ("rows and ids not known" if x.get("state") == "not known" else "no rows")
                before = f" (before: {x.get('previous_rows_before')} -> {x.get('previous_rows_after')})" if x.get("previous_rows_before") is not None else ""
                lines.append(f"      {str(x.get('id'))[:8]} at {named.get(x.get('place')) or x.get('place')}: {state}, {rows}{before}" + (f"; why: {x.get('reason')}" if x.get("reason") else ""))
                if x.get("removed_ids"):
                    lines.append(f"        Ids: {len(x['removed_ids'])} lost all their rows here: {_ids_shown(x['removed_ids'], r['seq'])}")
            lines += _figure_lines(r.get("figures_now"), r["seq"], now=True)
        elif r["event"] == EVENT_IMPORTED:
            source = f" from the export {r.get('from_export')}" if r.get("from_export") else " from a session zip"
            lines.append(f"{stamp}  SESSION IMPORTED  session {r.get('from_session_id')}{source}  the carried log ended on hash {r.get('carried_last_hash') or 'none'} ({r.get('carried_records')} records)")
            if r.get("export_run"):
                lines.append(f"      run record sha256 {r['export_run'].get('effective_run_sha256')}  audit steps sha256 {r['export_run'].get('audit_steps_sha256')}")
        elif r["event"] == EVENT_EXPORT:
            ended = f"  the bundle's copy of this log ends on hash {r.get('bundle_log_last_hash')}" if r.get("bundle_log_last_hash") else ""
            lines.append(f"{stamp}  EXPORT MADE  steps in force: {', '.join(str(s)[:8] for s in (r.get('steps_in_force') or [])) or 'none'}  recipe sha256 {r.get('recipe_sha256')}{ended}")
    lines += ["", LIMITS_TEXT]
    return "\n".join(lines) + "\n"
