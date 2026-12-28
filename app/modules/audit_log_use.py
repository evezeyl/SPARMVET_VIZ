"""The audit log in use: where a session's log is, and the writes the audit entry makes to it (no Shiny; ledger D-0679, D-0748, D-0817; AUDIT-LOG-DESIGN-AND-BUILD).

A step (added, removed, the pinned seed of a Reshuffle) is made only when its line is on the disk (item 577): `record_added`, `record_removed` say whether it is, and the caller waits when it is not
(`app/modules/log_wait.py`). The other records (export, metadata update, Restore, steps applied again) are made after the work and never stop it: they return a plain warning. A tried step has no record
(D-0783). The initials are the ones typed once per session (D-0677).

# @deps
# provides: function:entity_id_columns, function:log_of, function:record_added, function:record_removed, function:record_not_done, class:LogResult, function:record_restored, function:record_export, function:warning_of
# consumes: app/modules/session_manager.py (deleted_in), app/modules/changed_elsewhere.py (DELETED_WORDS), app/modules/audit_log.py, app/modules/app_root.py (app_folder), app/modules/session_choice.py (the words of the button of a new session)
# consumed_by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/session_handlers.py, app/handlers/export_handlers.py
# doc: .claude/knowledge/decision_ledger.md (D-0679, D-0748, D-0817)
# @end_deps
"""
from __future__ import annotations

import json
import logging
from typing import Any, Callable, List, Mapping, NamedTuple, Optional, Sequence, Tuple

from app.shared.machine_text import bundle_text
from app.modules import app_versions
from app.modules import audit_log as L
from app.modules.app_root import app_folder
from app.modules.session_manager import away_in, deleted_in
from app.modules.session_register import SessionsFolderAway
from app.modules.changed_elsewhere import DELETED_WORDS
from app.modules.export_fault import reader_reason
from app.modules.session_choice import NEW_WORDS_NO_UPLOAD



def entity_id_columns(raw: Any) -> List[str]:
    """The names of the columns the recipe declares `is_entity_id` (the metadata first, then the tables of `data_schemas`), each once: the columns whose values the audit log writes for the removed entities."""
    from utils.id_completion import candidate_tables, declared_id_columns
    names: List[str] = []
    try:
        for _table, _kind, schema in candidate_tables(raw if isinstance(raw, dict) else {}):
            for column in declared_id_columns(schema):
                if column not in names:
                    names.append(column)
    except Exception:
        return []
    return names


class LogResult(NamedTuple):
    """What a write that a step waits for came to: `written` (the lines are on the disk) and a line to show: why they are not, or the quiet size warning of a log that is (None: nothing to say)."""
    written: bool
    message: Optional[str]
    damaged: bool = False      # the file is cut or was changed: trying again cannot work


DAMAGED_WORDS = ("The audit log of this session is damaged, so no step can be added or removed in this session. "      # PROVISIONAL words; the button is the one of the Session panel
                 f'Use "{NEW_WORDS_NO_UPLOAD}" in the Session panel: the new session uses the same data and starts with none of the added steps.')


def _plain(error: BaseException) -> str:
    """The line for the screen; the log of the app keeps the error with its name."""
    logging.getLogger(__name__).warning("The audit log could not be written", exc_info=error)
    return f"The audit log could not be written ({reader_reason(error, 'write')})."


class SessionDeleted(Exception):
    """A record of a session that was deleted: nothing is written (the log goes with its session, D-0683)."""


def folder_away_of(user_data, state: Mapping[str, Any]) -> Optional[str]:
    """The line for the user when the view has a session and the sessions folder cannot be reached, else None. A change that writes a line first (add, remove, pin) asks this before
    it asks whether the session was changed elsewhere, so that the app waits for the folder and offers "Try again" (item 577)."""
    return away_in(user_data) if str((state or {}).get("session_id") or "") else None


def log_of(user_data, state: Mapping[str, Any], recipe_id: str = "", wait: Optional[float] = None) -> Optional[L.AuditLog]:
    """The log of the session the view is on (`state["session_id"]`), opened with its first record when it is new; None when the view has no session yet. Raises `SessionDeleted`,
    writing nothing, when the session was deleted, and `SessionsFolderAway` when the sessions folder cannot be reached: every record of the app comes through here."""
    session_id = str((state or {}).get("session_id") or "")
    if not session_id:
        return None
    away = away_in(user_data)
    if away:
        raise SessionsFolderAway(away)
    if deleted_in(user_data, session_id):
        raise SessionDeleted(DELETED_WORDS)
    log = L.AuditLog(L.log_path(app_folder(user_data, "audit_logs"), session_id))
    log.open_if_new(session_id, recipe_id or str(state.get("data_analysis_recipe_id") or ""), str(state.get("data_analysis_recipe_sha256") or ""), str(state.get("data_batch_hash") or ""),
                    app_versions.app_version(), wait=wait)
    return log


def warning_of(log_or_none: Optional[L.AuditLog]) -> str:
    """The quiet size line for the panel and the export ("" when below every limit or when there is no log)."""
    if log_or_none is None:
        return ""
    return L.size_line(log_or_none.size())


def _guarded(fn: Callable[[], Optional[str]]) -> Optional[str]:
    try:
        return fn()
    except (SessionDeleted, SessionsFolderAway) as error:
        return str(error)
    except Exception as error:         # AuditLogError, OSError: told, never raised into the caller
        return _plain(error)


def _write_now(user_data, state: Mapping[str, Any], recipe_id: str, records: Callable[[], List[Tuple[str, Mapping[str, Any]]]]) -> LogResult:
    """One short try to put these records in the log of the view's session, ALL OR NONE (item 577: a step is made only when its line is on the disk)."""
    try:
        log = log_of(user_data, state, recipe_id, wait=L.LOCK_TRY_SECONDS)
        if log is None:
            return LogResult(False, "The audit log could not be written: this view has no session yet.")
        written = log.append_many(records(), wait=L.LOCK_TRY_SECONDS)
        length = max((len(json.dumps(r, ensure_ascii=False)) for r in written), default=0)
        return LogResult(True, L.size_line(log.size(), length) or None)
    except SessionDeleted as error:
        return LogResult(False, str(error), True)      # trying again cannot work
    except SessionsFolderAway as error:
        return LogResult(False, str(error))      # the folder may come back: the caller waits and offers to try again
    except L.AuditLogDamaged as error:
        return LogResult(False, f"{DAMAGED_WORDS} ({error})", True)
    except Exception as error:         # AuditLogError, OSError: the caller waits and tells; nothing was added to the log
        return LogResult(False, _plain(error))


def record_added(user_data, state: Mapping[str, Any], recipe_id: str, nodes: Sequence[Mapping[str, Any]], *, what_words: Callable[[Mapping[str, Any]], str], place_words: str, initials: str,
                 reaches: Sequence[Mapping[str, Any]] = (), warnings: Callable[[Mapping[str, Any]], Sequence[Mapping[str, str]]] = lambda node: (), removed_ids: Optional[Mapping[str, Any]] = None,
                 place_number=(1, 1), figures: Any = None) -> LogResult:
    """Write the `step_added` records of the nodes written at one place, BEFORE the step is made (item 577)."""
    return _write_now(user_data, state, recipe_id, lambda: [
        (L.EVENT_ADDED, L.step_added_record(node, what_words=what_words(node), place_words=place_words, initials=initials, reaches=reaches, warnings=warnings(node), removed_ids=removed_ids,
                                            order_in_decision=place_number, figures=figures if node is nodes[-1] else None)) for node in nodes])      # told once, with the last line


def record_removed(user_data, state: Mapping[str, Any], recipe_id: str, nodes: Sequence[Mapping[str, Any]], *, place_words: Callable[[Mapping[str, Any]], str], initials: str,
                   now_in_force: Sequence[Mapping[str, Any]], figures_now: Any = None) -> LogResult:
    """Write the SHORT `step_removed` records (no reason, D-0684, D-0817), BEFORE the steps are taken out (item 577)."""
    return _write_now(user_data, state, recipe_id, lambda: [
        (L.EVENT_REMOVED, L.step_removed_record(node, place_words=place_words(node), initials=initials, now_in_force=now_in_force, figures_now=figures_now if node is nodes[-1] else None))
        for node in nodes])


def record_not_done(user_data, state: Mapping[str, Any], recipe_id: str, nodes: Sequence[Mapping[str, Any]], *, place_words: Callable[[Mapping[str, Any]], str], initials: str, not_done: str,
                    why: str, shown: Optional[Callable[[object], str]] = None) -> LogResult:
    """Take back lines that were written before a change that then failed: a second line per node (the file is only added to). `why` is often the text of an error: it is written without the folders of this computer
    (`shown`, the log goes into a bundle), and the app's own log keeps it in full."""
    said, why = why, (shown or bundle_text())(why)
    if said != why:
        logging.getLogger(__name__).warning("A step was not %s: %s", not_done, said)
    return _write_now(user_data, state, recipe_id, lambda: [
        (L.EVENT_REMOVED, L.not_done_record(node, place_words=place_words(node), initials=initials, not_done=not_done, why=why)) for node in nodes])


def record_restored(user_data, state: Mapping[str, Any], recipe_id: str, steps_in_force: int) -> Optional[str]:
    """Write the `session_restored` record."""
    def go() -> Optional[str]:
        log = log_of(user_data, state, recipe_id)
        if log is None:
            return None
        log.append(L.EVENT_RESTORED, {"session_id": state.get("session_id"), "steps_in_force": int(steps_in_force)})
        return None
    return _guarded(go)


def record_metadata_change(user_data, state: Mapping[str, Any], recipe_id: str, event: Mapping[str, Any]) -> Optional[str]:
    """Write the `metadata_changed` record (S7, D-1017): the version before and now, why, the tables built again. Returns a plain warning when it could not be written."""
    def go() -> Optional[str]:
        log = log_of(user_data, state, recipe_id)
        if log is None:
            return None
        log.append(L.EVENT_METADATA, {k: event.get(k) for k in ("from", "to", "old_sha256", "new_sha256", "same_bytes_as", "why", "tables_rebuilt")})
        return None
    return _guarded(go)


def record_steps_reapplied(user_data, state: Mapping[str, Any], recipe_id: str, result, figures_now: Any = None) -> Optional[str]:
    """Write the `steps_reapplied` record (S7, D-1019): each step applied again, re-measured, set aside or back; after a removal (`result.after_removal`) each later step measured again.
    `result` is a `metadata_update.ReapplyResult`."""
    from app.modules.metadata_update import event_steps

    def go() -> Optional[str]:
        log = log_of(user_data, state, recipe_id)
        if log is None:
            return None
        log.append(L.EVENT_REAPPLIED, {"metadata_version": result.version, "metadata_sha256": result.sha256, "step_results": event_steps(result, names=True),
                                       **({"after_removal": result.after_removal} if result.after_removal else {}),
                                       **({"figures_now": figures_now} if figures_now is not None else {})})
        return None
    return _guarded(go)


def record_export(user_data, state: Mapping[str, Any], recipe_id: str, steps_in_force: List[str], recipe_sha256: str, data_batch_hash: str, bundle_last_hash: str = "") -> Optional[str]:
    """Write the `export_made` record (which steps were in force, the hashes of the export and the hash the bundle's own copy of the log ends on). Called when the bundle is complete, not before."""
    def go() -> Optional[str]:
        log = log_of(user_data, state, recipe_id)
        if log is None:
            return None
        log.append(L.EVENT_EXPORT, {"steps_in_force": list(steps_in_force), "recipe_sha256": recipe_sha256, "data_batch_hash": data_batch_hash,
                                         "bundle_log_last_hash": bundle_last_hash})
        return None
    return _guarded(go)
