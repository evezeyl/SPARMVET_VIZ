"""app/modules/session_manager.py
Session identity, ghost save/restore, and session lifecycle management.

Spec: .claude/design/session_register.md, and the HOME return rule in .claude/design/spaces/HOME.md section 21
Two-Category Law (ADR-045): Pure Python — no Shiny imports. Safe to use from
tests, CLI scripts, and server code.

Session identity (S1, `.claude/design/session_register.md`)
-----------------------------------------------------------
A session is a REGISTER: `{app folder}/sessions/<session_id>/session.json`, in a folder named by a stable id that is made once and never derived from content
(`app/modules/session_register.py`). It holds the recipe, ONE main dataset (other main data is another session, M727), the versions of the metadata, the audits and the events.
The saves of the audit steps are `audits/<audit id>/audit_<timestamp>.json`, written by the register id and the audit id, never by a hash.

A session is a SANDBOX (W4a, D-1034): its folder holds its register, its saves, its own copy of its template (one file named by the template id) and its own copy of every data file
it was given (`app/modules/session_data.py`, `data/<12 hex><suffix>`); the register names each copy by a path relative to the folder (`copy_path`, D-1036). Deleting a session deletes
its folder; the session zip is the folder. Before a session exists, its copies wait in the view's intake folder; `ensure_register` copies them into the session's folder.

Both kinds of file carry `schema_version` = SESSION_FORMAT_VERSION; every reader refuses a file with another number (D-0312).
"""

from __future__ import annotations

# @deps
# provides: method:SessionManager.write_session_part (ES-2: the ONE writer of the session part of a zip, used by export_session_zip and by the export bundle), function:steps_hash_refusal (D-1296: a save whose audit steps do not match their hash, or have none, is refused at Restore and at the import of a session zip), function:files_now (S5: the files this view reads now), function:found_on_disk_notice, function:found_on_disk_detail, function:session_metadata_words, function:data_source_of, function:session_recipe_refusal (D-0317), function:session_data_refusal (G1), function:save_data_refusal, function:session_metadata_change, class:SessionManager (W4a: folder_of, new_intake_dir, follow_session_data, run_of_session, session_contents; delete_session deletes the folder), class:DeletedSession, typedef:AuditStep, function:make_audit_step, function:normalise_audit_steps, function:extract_primary_keys, function:split_key_drops, function:key_drop_notice, class:SessionImportLimits, function:session_import_limits_from (D-0283), function:session_input_id_part, function:session_input_id_parts (two listed sessions never share a button), exception:SessionImportRefused, exception:SessionIdExists (D-0281)
# consumes: app/modules/session_part.py (write_session_part), app/modules/audit_log.py (log_path: the audit log is carried in the session part, D-1318), app/modules/recipe_copy.py (copy_check_refusal: the recipe check of a session zip's copy, D-1313), app/modules/session_data.py (take_into_session, session_files_of_register, prune_intake, copies_of_register, data_copies, put: the copies in a session folder, W4a), app/modules/app_root.py (app_folder), app/modules/session_register.py (SESSION_FORMAT_VERSION, LegacySessionError, session_format_problem and the register functions), libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2, lazy), libs/utils/src/utils/na_choice.py, stdlib (hashlib, json, re, shutil, zipfile, pathlib, datetime, uuid), utils.table_keys (audit_steps_hash — REPRO-RESTORE-HASH-1, D-1330; batch_hash_of, dataset_file_hashes: the one reading of the data files for the keys, ADR-101)
# consumes: libs/utils/src/utils/join_keys.py (recipe_join_keys: extract_primary_keys returns it; the join keys of joins.*.tier1 and tier2, read as the engine runs them, D-0250: the warning of a filter on a key), libs/utils/src/utils/key_drop.py (DropGate: split_key_drops asks the rule of a key drop by place, D-0358, D-0297)
# consumed_by: app/modules/session_part.py (SessionManager, files_now, data_source_of, normalise_audit_steps), app/src/bootloader.py (limits), app/tests/test_session_import_safety.py, app/src/server.py, app/handlers/home_theater.py, app/handlers/audit_stack.py, app/handlers/session_handlers.py, app/handlers/filter_and_audit_handlers.py (make_audit_step), app/modules/bundle_importer.py (LegacySessionError)
# doc: .claude/design/session_register.md, .claude/knowledge/architecture_decisions.md#ADR-097
# @end_deps

import hashlib
import json
import re
import shutil
import tempfile
import uuid
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TypedDict

from app.modules import app_versions as av
from app.modules import session_data
from app.modules.recipe_copy import copy_check_refusal
from utils import timestamps
from app.modules import session_register as sr
from app.modules.app_root import app_folder
from app.modules.audit_places import place_words
from utils.table_keys import audit_steps_hash, batch_hash_of, dataset_file_hashes
from app.modules.session_register import SESSION_FORMAT_VERSION, LegacySessionError, session_format_problem
from utils import join_keys, key_drop
from utils.id_completion import METADATA_ID
from utils.id_log import log_path as id_log_path
from utils.na_choice import with_na

# The node types that are a row filter: each one records `na` (keep or remove the rows with no value).
_FILTER_NODE_TYPES = ("filter_row", "exclusion_row")
INTAKE_TOKEN_HEX = 12      # the name of a view's intake folder: 12 hex characters of a random id (short on purpose, D-1115; 48 bits, and a view that finds its name taken makes another)


# ---------------------------------------------------------------------------
# AuditStep schema (§12b)
# ---------------------------------------------------------------------------

class AuditStep(TypedDict, total=False):
    node_type: str              # filter_row | exclusion_row | drop_column
    id: str                     # hex UUID — the copies of one decision at several places SHARE this id (linked removal)
    created_at: str             # ISO timestamp
    params: dict                # node-type-specific payload
    reason: str                 # mandatory for filter/exclusion/drop nodes
    active: bool                # legacy soft-delete flag — Phase 22-I switched to hard delete
    primary_key_warning: bool   # True when authoring touched a join key (ADR-049, §12g.5)
    gallery_source: dict        # optional: {gallery_id, gallery_yaml_hash}
    place: str                  # where the step is written: `T1:<table>`, `T2:<table>` or `T3:<plot>` (the three tiers are one mechanism): it IS the scope of the step
    started_from: str           # the plot sub-tab the user was on when sending the step


def make_audit_step(
    node_type: str,
    params: dict,
    reason: str = "",
    gallery_source: dict | None = None,
    primary_key_warning: bool = False,
    node_id: str | None = None,
    place: str | None = None,
    started_from: str | None = None,
) -> AuditStep:
    """Create a new AuditStep.

    An audit step carries `place` (`T1:<table>`, `T2:<table>` or `T3:<plot>`: where it is written, HOME audit) and `started_from` (the plot sub-tab the
    user sent it from); the place is the scope of the step (FLOW-3, D-0665: there is no `plot_scope` field any more).

    Parameters
    ----------
    node_id : str | None
        Optional explicit id — used when propagating one user decision into N
        plot stacks (all copies share the same id for linked deletion, §12g.1).
        Default: fresh hex UUID.
    primary_key_warning : bool
        Set True when the targeted column is a join key (§12g.5). Persists in
        the ghost; renders as a warning banner on the audit card and as a marker in
        the export Methods section.
    """
    if node_type in _FILTER_NODE_TYPES:
        params = with_na(params)    # NA-RULE-63: a filter step is never written without `na`
    node: AuditStep = {
        "node_type": node_type,
        "id": node_id or uuid.uuid4().hex,
        "created_at": timestamps.now_iso(),
        "params": params,
        "reason": reason,
        "active": True,
    }
    if primary_key_warning:
        node["primary_key_warning"] = True
    if gallery_source:
        node["gallery_source"] = gallery_source
    if place:
        node["place"] = place
        node["started_from"] = started_from or ""
    return node


def normalise_audit_steps(steps: list[dict]) -> list[dict]:
    """A copy of the audit steps in which every filter step records `na`.

    A step made before the choice existed has no `na` and always removed the rows with no value, so it is carried as
    "remove" (shown as such, written as such when next saved or exported). A step that has `na` is left as it is.
    The argument is not changed.
    """
    return [
        {**n, "params": with_na(n.get("params") or {})} if n.get("node_type") in _FILTER_NODE_TYPES else dict(n)
        for n in (steps or [])
    ]


def extract_primary_keys(data_analysis_recipe_raw_config: dict) -> list[str]:
    """Return the union of join-key column names across all assembly steps.

    A column is a primary key if it is a key column (`on`, `left_on`, `right_on`, and the `by` groups of an as-of join: the rule of
    `utils.join_keys.key_columns`) of a join step of `joins.*.tier1` or `joins.*.tier2` (`utils.join_keys.recipe_join_keys`, written once). This includes both true PKs
    (sample_id) and secondary/accessory keys for long-format joins (gene_id).

    See ADR-049 / §12g.2.
    """
    # The set of join keys of the recipe: the warning of a filter on a key column (ADR-049). It no longer decides which drops are refused: that is by place (`utils.key_drop`, D-0358)
    return join_keys.recipe_join_keys(data_analysis_recipe_raw_config)


def split_key_drops(steps: list[dict], recipe_raw: Any, plans: Any = None) -> tuple[list[dict], list[dict]]:
    """Separate the stored `drop_column` steps that the rule of a key drop refuses AT THEIR PLACE from the rest of the stored audit steps.

    WHY: the audit refuses to drop a column that a join step later reads as a key, by place (D-0358, which modulates D-0297; `utils.key_drop`), but a session saved
    before that rule, or written by hand, can hold such a step, and Restore puts stored steps straight into the view. Every stored step carries its `place`
    (`T1:<table>`, `T2:<table>` or `T3:<plot>`) and is judged THERE: a key that a join reads later is refused and not restored; at the tier 3 of a plot nothing is built from it, so the
    rule finds nothing to refuse and the step is kept (the question is still asked). Returns `(kept, refused)`: `kept` is a copy of
    `steps` without the refused steps (every other step, in its order); `refused` lists them, one entry per step copy
    as `{"place", "id", "column", "reason", "problem"}` (`reason` is what the user wrote, `problem` the sentence of the rule). Without a recipe nothing is judged. The
    argument is not changed. `plans`: the engine's plan book of the open recipe (`app/modules/plan_composer.py`); without it the rule reads only the names the recipe declares and
    a drop it cannot follow is refused too, with the sentence "The app cannot YET follow ..." (D-0460, `utils.key_drop`); a key that a join reads behind a step it cannot read is named as a key only when the plan is there.
    """
    gate = key_drop.DropGate(recipe_raw, plans) if isinstance(recipe_raw, dict) else None
    kept: list[dict] = []
    refused: list[dict] = []
    for node in steps or []:
        column = (node.get("params") or {}).get("column") if isinstance(node, dict) else None
        place = (node.get("place") or "") if isinstance(node, dict) else ""
        problem = gate.problem(place, [column]) if gate is not None and place and node.get("node_type") == "drop_column" and isinstance(column, str) else None
        if problem:
            refused.append({"place": place, "id": node.get("id", ""), "column": column, "reason": node.get("reason", ""), "problem": problem})
        else:
            kept.append(node)
    return kept, refused


def key_drop_notice(refused: list[dict], restored_ids: int) -> str:
    """The sentence that tells the user which stored steps were not restored because they drop a column a join still needs, and why (the sentence of the rule).

    PROVISIONAL wording (D-0297 asks for plain words; the texts go to Eve with the other texts). One entry per decision (a decision written at several places has
    one copy per place and one id): its column, the places, the reason the user wrote, the sentence of the rule. `restored_ids` is how many other decisions were restored.
    """
    from utils.error_notice import notice
    by_decision: dict[tuple, dict] = {}
    for item in refused:
        entry = by_decision.setdefault((item["id"] or f"{item['place']}/{item['column']}", item["column"]),
                                       {"column": item["column"], "places": [], "reason": item["reason"], "problem": item.get("problem", "")})
        entry["places"].append(place_words(item["place"]))
        entry["reason"] = entry["reason"] or item["reason"]
    parts = []
    for entry in by_decision.values():
        why = f", your reason was: \"{entry['reason']}\"" if entry["reason"] else ""
        parts.append(f"dropping the column {entry['column']} (written at {', '.join(entry['places'])}{why}): {entry['problem']}")
    n = len(by_decision)
    what = f"{n} step(s) of the saved session were not restored: {' '.join(parts)} The other {restored_ids} step(s) were restored"
    return notice(what, "use a row filter or row exclusion instead; the saved file is not changed")


# ---------------------------------------------------------------------------
# SessionManager
# ---------------------------------------------------------------------------

class SessionDeleteError(Exception):
    """`delete_all_sessions` stopped at a session it could not delete: what was done and what was not (D-0050).

    `deleted`: keys removed before the failure; `failed_key`: the one that could not be removed; `not_attempted`: the keys
    after it, still there; `cause`: the error of the operating system."""

    def __init__(self, deleted: list[str], failed_key: str, not_attempted: list[str], cause: BaseException):
        self.deleted, self.failed_key, self.not_attempted, self.cause = deleted, failed_key, not_attempted, cause
        super().__init__(f"{len(deleted)} session(s) deleted; {failed_key} could not be deleted ({type(cause).__name__}: {cause})")



def session_recipe_refusal(ghost: dict, open_recipe_id: str, session_id: str) -> str | None:
    """The plain line that refuses a Restore of a session that belongs to another recipe (D-0317), or None when it may go on.

    Compares the recipe id of the session record with the id of the open recipe. Same id: None (a different content hash or data
    batch is the business of the warnings, not of this refusal). PROVISIONAL wording. A record without a recipe id, or no open
    recipe, cannot be compared, and nothing is applied then either.
    """
    name = ghost.get("label") or session_id
    saved_id = ghost.get("data_analysis_recipe_id") or ""
    if not saved_id:
        return (f"Session {name} does not say which recipe it belongs to, so it cannot be restored. "
                "Delete it and start a new session.")
    if not open_recipe_id:
        return (f"Session {name} belongs to the recipe {saved_id}, and no recipe is open. "
                "Open that recipe first, then restore the session.")
    if saved_id != open_recipe_id:
        return (f"Session {name} belongs to another recipe ({saved_id}). "
                "Open that recipe first, then restore the session.")
    return None


def session_data_refusal(register: dict, current_files: dict | None) -> str | None:
    """The plain line that refuses a Restore of a session made on other main data (G1; Eve 2026-11-28: audit steps never mix across data), or None.

    `register` is the session's register; `current_files` is `{table: {"path", "sha256"}}` for the data files now on disk, as HOME keeps them. The register keeps ONE main dataset (M727):
    the hash of the main data of `current_files` is compared with the hash the register recorded, and the recorded hash with the one recomputed from the recorded per-file hashes, so
    an edited record is not trusted (`session_register.data_problem`). Other data: the refusal, naming each table that differs with its file name and short hash on both sides. A
    comparison that cannot be made is refused too (steps are never put on data nobody checked). THE METADATA IS DIFFERENT (Eve 2026-11-28): it is updatable; a difference of the metadata
    file alone is no refusal and `session_metadata_change` tells what changed. PROVISIONAL wording. Carrying the steps over to other data is not built and is not promised here.
    """
    from utils.error_notice import notice
    name = register.get("label") or register.get("session_id") or "this session"
    problem = sr.data_problem(register, current_files)
    if problem is None:
        return None
    if problem["reason"] == "missing":
        return notice(f"Session {name} was not restored: its data could not be compared with the data now loaded (the data of the open view or of the saved session is missing), "
                      "so nobody checked that its audit steps were made on these data",
                      "load the recipe and its data in this view first, then restore again")
    recorded = ((register.get("main_data") or {}).get("files") or {})
    if problem["reason"] == "record":
        return notice(f"Session {name} was not restored: its record of the data is not consistent (the hashes of its files do not give the hash it names), so nobody can check "
                      "that its audit steps were made on these data",
                      "delete the session and start a new one on the data now loaded")

    def _line(entries: dict) -> str:
        shown = []
        for table in problem["tables"]:
            info = entries.get(table)
            # the name and the date first, the short hash after them: the user knows his files by name and date, never by a hash
            what = "no such file" if not info else (f"{info.get('original_name') or Path(str(info.get('path') or '?')).name}, {info.get('date') or 'no date'}, "
                                                    f"hash {str(info.get('sha256') or '?')[:8]}")
            shown.append(f"{table} ({what})")
        return "; ".join(shown) or "no per-file record"

    now_main = sr.describe_files({t: current_files[t] for t in problem["tables"] if t in (current_files or {}) and t != METADATA_ID})
    when = str(register.get("created_at") or "")[:10] or "an earlier day"
    return notice(
        f"Session {name} was made on other data, so it was not restored: no audit step and nothing else of it was put into this view. "
        f"Data this session needs (session made {when}, data key {str((register.get('main_data') or {}).get('data_hash') or '')[:8]}): {_line(recorded)}. "
        f"Data now loaded (data key {sr.main_data_hash_of(current_files)[:8]}): {_line(now_main)}",
        ["upload the same data files again (the files must be identical to the ones of the session), then restore the session",
         "or start a new session on the data now loaded"])


def save_data_refusal(register: dict, save: dict) -> str | None:
    """The plain line that refuses a Restore of a SAVE whose own main data hash is not the register's, or None (review of S1, finding L2; D-0711).

    Every save records the main data hash it was written on. A save file moved by hand between sessions, or edited, would put steps made on other data into a view that passed the
    register's check; this compares the save with the register too. A save with no hash cannot be compared and is refused (steps are never put on data nobody checked). PROVISIONAL wording.
    """
    from utils.error_notice import notice
    name = register.get("label") or register.get("session_id") or "this session"
    want = (register.get("main_data") or {}).get("data_hash") or ""
    got = save.get("main_data_hash") or ""
    if got and got == want:
        return None
    when = str(save.get("saved_at") or "")[:16].replace("T", " ") or "an unknown time"
    what = "does not record the data it was made on" if not got else f"was made on other data (data key {got[:8]}, the session's data key is {want[:8]})"
    return notice(f"The save of {when} of session {name} {what}, so it was not restored: no audit step of it was put into this view",
                  "delete this save file by hand (or the whole session), or restore from a copy of the session folder")


def steps_hash_refusal(register: dict, save: dict, action: str = "restored") -> str | None:
    """The plain line that refuses a SAVE whose audit steps do not match their recorded hash, or None (D-1296; it replaces D-1272 where that let an altered file through).

    The hash is recomputed with the one function `utils.table_keys.audit_steps_hash` from the steps and the Reshuffle seed pins as the file stores them (D-1330) and compared with
    the `audit_steps_sha256` the save wrote. A save with NO hash is refused like one that does not match: no older file gets an exception. `action` is "restored" or "imported".
    The files of a session are not to be edited by hand. PROVISIONAL wording, in the form of `save_data_refusal`."""
    from utils.error_notice import notice
    name = register.get("label") or register.get("session_id") or "this session"
    stored = save.get("audit_steps_sha256") or ""
    if stored and audit_steps_hash(save.get("audit_pipeline") or [], save.get("t3_plot_overrides") or {}) == stored:
        return None
    when = str(save.get("saved_at") or "")[:16].replace("T", " ") or "an unknown time"
    what = ("does not record a checksum of its audit steps" if not stored
            else "holds audit steps that do not match their recorded checksum (the file was changed after the app wrote it)")
    consequence, remedy = {
        "restored": ("no audit step of it was put into this view",
                     "do not edit the files of a session by hand; delete this save file (or the whole session), or restore from a copy of the session folder"),
        "imported": ("nothing was written: the session is not in this app",
                     "do not edit the files of a session by hand; make the zip again from the Session Management panel"),
    }[action]
    return notice(f"The save of {when} of session {name} {what}, so it was not {action}: {consequence}", remedy)


def session_version_refusal(register: dict, save: dict | None = None, action: str = "restored") -> str | None:
    """The plain line that refuses a Restore of a session made with another app, polars or plotnine version, or None (W1; D-0956, D-0961, D-0962, D-0963).

    The versions compared are the ones the SAVE was made with (a save records its own, so a session that was extended after an upgrade is judged on what the steps were made on); a save with no
    versions falls back to the register's. Only the app, polars and plotnine versions are compared: the git commit is recorded for traceability and never compared (D-0961). A record with no
    versions at all (made before W1) cannot be checked and is refused too (W8, question 66 option b, Eve 2026-12-03). Nothing is converted: a refused session is deleted by the user (D-0962). PROVISIONAL words."""
    from utils.error_notice import notice
    recorded = (save or {}).get("versions") or register.get("versions")
    name = register.get("label") or register.get("session_id") or "this session"
    if not recorded:
        # PROVISIONAL words; the same three consequences as the refusal of another version
        consequence, remedy = {
            "restored": ("nothing of it was put into this view", "delete the session in the session panel and start a new one (sessions are not converted)"),
            "imported": ("nothing was written: the session is not in this app", "export the session again from this version, or start a new session here (sessions are not converted)"),
            "opened": ("HOME runs nothing for it", "delete the session in the session panel and start a new one (sessions are not converted)"),
        }[action]
        return notice(f"Session {name} was not {action}: it was made before the app recorded the software versions, so it cannot be checked against this app, and a recipe and its steps are only "
                      f"reproduced with the same software, so {consequence}. This app: {av.versions_words(av.current_versions())}", remedy)
    differing = av.versions_problem(recorded)
    if not differing:
        return None
    now = av.current_versions()
    what = "; ".join(f"{'app' if key == 'app' else key} version {old} (session) against {new} (this app)" for key, (old, new) in differing.items())
    # W8 (D-0961, D-0962): the same refusal at a Restore, at the import of a session zip and when the view opens a stored session; only the consequence and the remedy differ (PROVISIONAL words)
    consequence, remedy = {
        "restored": ("nothing of it was put into this view", "delete the session in the session panel and start a new one (sessions of another version are not converted)"),
        "imported": ("nothing was written: the session is not in this app", "export the session again from an app of the same version, or start a new session here (sessions of another version are not converted)"),
        "opened": ("HOME runs nothing for it", "delete the session in the session panel and start a new one (sessions of another version are not converted)"),
    }[action]
    return notice(f"Session {name} was not {action}: it was made with other software ({what}), and a recipe and its steps are only reproduced with the same software, so {consequence}. "
                  f"Made with: {av.versions_words(recorded)}. This app: {av.versions_words(now)}", remedy)


def _metadata_record_of(register: dict, version: str | None) -> dict:
    """The record of the metadata version `version` of a register (S7: the version a save was made on), else of the current version; {} when there is none."""
    wanted = next((v for v in register.get("metadata_versions") or [] if version and v.get("id") == version), None)
    return dict(wanted or sr.current_metadata(register) or {})


def session_metadata_change(register: dict, current_files: dict | None, version: str | None = None) -> tuple[str, str] | None:
    """`(old, new)` short hashes of the metadata file when it differs between the register's current metadata version and the files now loaded, else None.

    `new` is "no metadata file" when the metadata is missing now; `old` likewise when the register has none. Used with `session_data_refusal`: when only the metadata differs the
    Restore goes on and the user is told (the recipe is run again, the audit steps are applied again; a step that cannot run on the new metadata is shown by the audit's own error, never
    dropped; the rules of the metadata update itself are slice S6).
    """
    old = (_metadata_record_of(register, version).get("sha256") or "")[:8] or "no metadata file"
    entry = (current_files or {}).get(METADATA_ID) or {}
    new = str(entry.get("sha256") or "")[:8] or "no metadata file"
    return (old, new) if old != new else None


def found_on_disk_detail(items: list[dict]) -> str:
    """The one plain sentence an event `found_on_disk` carries: name and date first, the short hash after."""
    return "; ".join(f"{i['table']}: the file there is now {sr.file_words(i['found'])}, the session was made on {sr.file_words(i['recorded'])}" for i in items)


def found_on_disk_notice(session_record: dict) -> str:
    """The plain notice for a file at the recipe's place that is not the one an earlier session was made on (S4; PROVISIONAL wording). `session_record` is `SessionManager.found_on_disk`.

    The file name and its date come first and the short hash after (the user knows his files by name and date, D-0724). It says what the app did (a new session on this file, the earlier session
    and its steps untouched, the steps not applied to other data: D-0711) and what the user can do."""
    from utils.error_notice import notice
    items = session_record["items"]
    shown = "; ".join(f"{i['table']}: now {sr.file_words(i['found'])}, the session was made on {sr.file_words(i['recorded'])}" for i in items)
    return notice(
        f"The data file(s) of this recipe were changed since the session {session_record['label']} (made {session_record['created'] or 'earlier'}) was saved: {shown}. "
        "This data is opened as another session; the earlier session and its audit steps are as they were, and its steps are not applied to this data",
        ["to work on the earlier data again, put the original file back and reopen the recipe: the earlier session is found again",
         "or keep working on this data in its own session"])


def session_metadata_words(register: dict, current_files: dict | None, version: str | None = None) -> str | None:
    """The metadata change of `session_metadata_change` in the user's words: the recorded file name and date, and the file now, the short hash after each (D-0724). None when it is the same file."""
    if session_metadata_change(register, current_files, version) is None:
        return None
    old = _metadata_record_of(register, version)
    new = sr.describe_files({METADATA_ID: current_files[METADATA_ID]})[METADATA_ID] if METADATA_ID in (current_files or {}) else None
    return f"file {sr.file_words(old) if old.get('sha256') else 'none recorded'}, now {sr.file_words(new) if new else 'no metadata file'}"


def files_now(orchestrator, recipe_id: str) -> dict:
    """`{table: {"path", "sha256"}}` of the files this view reads now for `recipe_id` (the per-session mapping included, S5): the one reading HOME's sync and a Restore
    compare with a register. Raises what the lookup raises (a kept copy that is gone: `StoredFileMissing`)."""
    files = orchestrator.get_source_files(recipe_id)
    hashes = dataset_file_hashes(files) if files else {}
    return {table: {"path": str(path), "sha256": hashes[table]} for table, path in (files or {}).items()}


def data_source_of(orchestrator, recipe_id: str) -> str:
    """Where the data files of `recipe_id` come from in this deployment (the source recorded for a file that carries no origin of its own): a recipe imported from a
    bundle, a deployment whose pipeline hands its data in, else the example data of the template (W5: a recipe names no data file, D-0967; a session's copy always
    carries its own origin, so this is said only of a file read where the view holds no copy). One value for every table of the recipe."""
    if getattr(orchestrator, "pipeline_data", None) is not None:
        return sr.SOURCE_PIPELINE
    return sr.SOURCE_EXAMPLE


def _not_a_mapping_line(where: str, data) -> str:
    """The plain line for a session file whose JSON is not a mapping (a list, a number, text), naming the file."""
    kind = {list: "a list", dict: "a mapping", str: "text", bool: "true or false", int: "a number", float: "a number",
            type(None): "nothing (null)"}.get(type(data), type(data).__name__)
    return f"{where} is not a session file: it holds {kind}, not the record of a session."


@dataclass
class DeletedSession:
    """What the deletion of a session deleted with its folder (W4a, D-1034, D-1036 point 6): the number and size of its data files and whether it held its own copy of its template."""
    session_id: str
    copies: "session_data.DataCopies"


class SessionsNotWritable(RuntimeError):
    """The sessions folder cannot be written: nothing is saved, exported or imported (D-0581)."""


def words_metadata_version(register: dict) -> str:
    """The metadata of a session on its card: "metadata m2: file.tsv (date)", or "no metadata" (PROVISIONAL words)."""
    current = sr.current_metadata(register)
    if not current:
        return "no metadata"
    return f"metadata {current.get('id')}: {current.get('original_name') or 'file'} ({current.get('date') or 'no date'})"


class SessionManager:
    """Manages the registers of the sessions and the saves of their audit steps.

    All file I/O is under {app folder}/sessions/{session_id}/ (`app_root.app_folder(location_4, "sessions")`, D-0720).
    Pure Python — no Shiny state.
    """

    # S4: what the last `ensure_register` found (class defaults, so that `__init__` is not touched): whether it made a new register, and the files found at the recipe's place that
    # are not the ones an earlier session of the recipe was made on (`found_on_disk_notice` words it).
    created_register: bool = False
    found_on_disk: dict | None = None
    metadata_change: dict | None = None         # S7, D-1017: the `metadata_update` event the last `ensure_register` wrote (None when the metadata read did not change); HOME tells it
    index_write_problem: str | None = None      # S3: why `sessions/index.json` could not be written at the last scan (None when it could)

    def __init__(self, location_4: Path, growth_limits=None):
        self.growth_limits = growth_limits      # `session_growth.GrowthLimits` from the deployment file (Bootloader); None = the defaults
        self.root = app_folder(location_4, "sessions")
        self.intake_root = app_folder(location_4, session_data.INTAKE_FOLDER_KEY)   # W4a: the intake folders of the views (copies made before their session exists); scratch
        self.location_4 = Path(location_4)                           # the user's directory: the audit log of a session is in its app folder (`logs/audit_logs`, D-0748)
        self.writable = self._probe_writable()
        self.skipped_registers: list = []

    def _probe_writable(self) -> bool:
        """True when the sessions folder can be made and a file written in it (a real write: mkdir alone passes on a read-only folder).

        D-0581: a folder that cannot be written is a warning, never a stop: saving is off and the session still starts.
        """
        try:
            self.root.mkdir(parents=True, exist_ok=True)   # the app folder is built at start; this keeps a SessionManager of its own (tests, scripts) working
            probe = self.root / ".write_probe"
            probe.write_text("x", encoding="utf-8")
            probe.unlink()
            return True
        except OSError:
            return False

    def start_warning(self) -> str | None:
        """The one warning to show at session start: the text when saving is off, else None."""
        return None if self.writable else self.not_writable_text()

    def not_writable_text(self) -> str:
        """PROVISIONAL wording (the owner reads it): the one plain warning shown when sessions cannot be saved."""
        return (f"The user folder cannot be written ({self.root.parent}): sessions cannot be saved in this "
                "deployment. Everything else works.")

    # ------------------------------------------------------------------
    # 22-A-2: Data analysis recipe SHA256
    # ------------------------------------------------------------------

    @staticmethod
    def compute_data_analysis_recipe_sha256(data_analysis_recipe_path: Path) -> str:
        """Hash of the data analysis recipe file set: the entry file and every included file (ADR-089).

        Sorted `relative_path:sha256` lines, hashed again. Independently verifiable with sha256sum.
        """
        from utils.table_keys import load_data_analysis_recipe
        return load_data_analysis_recipe(data_analysis_recipe_path).data_analysis_recipe_sha256

    # ------------------------------------------------------------------
    # 22-A-3: Data batch hash
    # ------------------------------------------------------------------

    @staticmethod
    def compute_data_batch_hash(source_files: dict[str, Path]) -> str:
        """SHA256 of all per-file SHA256s concatenated in sorted key order.

        source_files: {dataset_id: path}
        """
        return batch_hash_of(dataset_file_hashes(source_files))

    @staticmethod
    def _read_current_json(path: Path, label: str) -> dict:
        """Read a stored session file; refuse one written before the rename, naming the fix."""
        from app.modules.renamed_keys import legacy_session_problem, refused_audit_step_in_ghost
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(_not_a_mapping_line(f"{label} ({path.name})", data))
        problem = (session_format_problem(data, f"{label} ({path.name})")
                   or legacy_session_problem(data, f"{label} ({path.name})")
                   or refused_audit_step_in_ghost(data, f"{label} ({path.name})"))
        if problem:
            raise LegacySessionError(problem)
        return data

    # ------------------------------------------------------------------
    # The register of a session (S1, `.claude/design/session_register.md`)
    # ------------------------------------------------------------------

    def session_dir(self, session_id: str) -> Path:
        """Returns (and creates) the session directory."""
        d = self.root / session_id
        if self.writable:
            d.mkdir(parents=True, exist_ok=True)
        return d

    def folder_of(self, session_id: str) -> Path:
        """THE folder of a session (W4a, D-1034): its register, its saves, its copy of its template and its data files. Never created here. Every reader of a session's files asks it
        (`test_recipe_file_authority.py`); raises ValueError for an id that is not a session id."""
        if not sr.valid_session_id(session_id):
            raise ValueError(f"'{session_id}' is not a session id")
        return self.root / session_id

    def new_intake_dir(self) -> Path:
        """A new intake folder for one view (W4a, `session_data`): its uploads and the fresh copy of a template wait there until HOME's sync makes the session. Not created here."""
        while True:
            folder = self.intake_root / (session_data.intake_owner_prefix() + uuid.uuid4().hex[:INTAKE_TOKEN_HEX])
            if not folder.exists():
                return folder

    def _duplicates_line(self, recipe_id: str, found: list) -> str:
        # two sessions of one template on one data can have the same label and the same day: each is named by its label, its id and the moment it was made, to the second
        names = "; ".join(f"\"{r.get('label') or r['session_id']}\" (session id {r['session_id']}, made {str(r.get('created_at') or 'at an unknown time')[:19].replace('T', ' ')})" for r in found)
        return (f"More than one session of the recipe {recipe_id} on this data is stored: {names}. The app does not choose between them, so none of them runs. "
                "Delete the ones you do not need in the Session Management panel (the cards of these sessions show their session id).")

    def find_session(self, recipe_id: str, files: dict, content_sha256: str | None = None) -> dict | None:
        """READ ONLY: the register of this template on this exact set of main data files (D-0999), or None. With `content_sha256` (D-1062) the register must also hold a copy of the template
        with that content: a changed template on the same data is another session. Raises `DuplicateSessions` when more than one is stored (an error state, told
        plainly, never a choice made in silence). The opener of a session's copy asks it before anything is written (`recipe_copy.CopyOpener`)."""
        if not self.writable:
            return None
        found = sr.find_registers(self.root, recipe_id, sr.main_data_hash_of(files), content_sha256=content_sha256)
        if len(found) > 1:
            raise DuplicateSessions(self._duplicates_line(recipe_id, found))
        return found[0] if found else None

    def version_refusal_of(self, register: dict) -> str | None:
        """W8: the plain line that refuses to open a stored session made with another app, polars or plotnine version (judged on its newest save, as at a Restore), or None."""
        try:
            saves, _ = self.scan_t3_ghosts(register["session_id"])
        except LegacySessionError:
            saves = []
        return session_version_refusal(register, saves[0] if saves else None, "opened")

    def ensure_register(self, recipe_id: str, files: dict, *, copy=None, prefer: str | None = None, recipe_name: str | None = None,
                        source: str | None = None, intake: dict | None = None) -> dict | None:
        """The register of this template on this main data: found, or made. `files` is `{table: {"path", "sha256"}}` (what HOME keeps as `data_files`).

        A session is ONE template content on ONE exact set of main data files (M727, D-0999, D-1062): the register is looked up by the recipe id, the content hash of the copy (when `copy` is given) and the hash of the main data, never by a content key;
        other main data is another register and the earlier one is not touched. `prefer` is the id of the register the view is on: it is kept while it still matches (so a restored
        duplicate stays the open one). A change of the metadata file is recorded in the register (events), nothing else changes. None when the sessions folder cannot be written.

        W2 (D-0954, D-0975): `copy` is the flat copy of the template the view runs (`recipe_copy.RecipeRun` or `FlatCopy`). A NEW register is made with it: the copy is written into the new
        session's folder (W4a, `recipe_copy.keep`, one file named by the template id) and is the session's own copy, made once; a copy that cannot be kept makes no register (raises OSError: a session without its copy could not be opened
        again). A register found keeps ITS copy: the recipe of a session never changes (no update act, D-0958); the caller runs the view on the register's copy (`copy_record`).

        S4: `source` (see `session_register.SOURCES`) and `intake` (the per-session mapping of the view, `session_data.session_intake`) say where each recorded file came from. W4a
        (D-1034): every file of `intake` the session reads is copied into the session's own folder (`session_data.take_into_session`) before the register records it. When a NEW register is
        made, the files found are compared with the registers of the same recipe (the open one first): a file at the recipe's place that is not the one an earlier session was made on
        is `self.found_on_disk` (the caller tells the user) and an event `found_on_disk` is written into the NEW register (the earlier session is never touched). `self.created_register` says whether a register was made.
        """
        self.created_register, self.found_on_disk = False, None
        self.metadata_change = None
        if not self.writable:
            return None
        data_hash = sr.main_data_hash_of(files)
        content = getattr(copy, "content_sha256", None)      # D-1062: with the copy of a template at hand the session is that template content on that data
        register = None
        if prefer and sr.valid_session_id(prefer):
            kept = sr.read_register(self.root / prefer)      # a damaged record of the open session raises: it is never replaced in silence by another session
            if kept and kept.get("data_analysis_recipe_id") == recipe_id and (kept.get("main_data") or {}).get("data_hash") == data_hash \
                    and (content is None or sr.copy_content_of(kept) == content):
                register = kept
        if register is None:
            skipped: list = []
            found = sr.find_registers(self.root, recipe_id, data_hash, skipped, content_sha256=content)
            self.skipped_registers = skipped      # the folders that were not used (unreadable, other format, copied by hand): the caller tells the user, never in silence
            if len(found) > 1:
                # one session per recipe and main data (small point 3, D-0999): more than one is an error state, told plainly, never a choice made in silence
                raise DuplicateSessions(self._duplicates_line(recipe_id, found))
            register = found[0] if found else None
        if register is None:
            # W4a (D-1034): the new session's folder is made first and holds its own copy of the template and of every file of the view's intake it reads; the register is written
            # last, so a session never points to a file it does not hold. A copy that cannot be made leaves no folder (raises: no register is written).
            session_id = sr.new_session_id()
            folder = self.folder_of(session_id)
            folder.mkdir(parents=True)
            try:
                record = None
                if copy is not None:
                    from app.modules import recipe_copy as rc
                    record = rc.keep(folder, rc.FlatCopy(recipe_id=copy.recipe_id, text=copy.text), timestamps.now_iso(), getattr(copy, "label", None))
                held = session_data.take_into_session(folder, intake, files)
                register = sr.new_register(recipe_id, (record or {}).get("sha256", ""), files, session_id=session_id, recipe_name=recipe_name, source=source, intake=held,
                                           recipe_copy=record)
                written = sr.write_register(folder, register)
            except BaseException:
                shutil.rmtree(folder, ignore_errors=True)
                raise
            self.created_register = True
            self._look_for_changed_files(written, prefer, source, intake, files)
            return written

        held = session_data.take_into_session(self.folder_of(register["session_id"]), intake, files)      # W4a: an upload of this session is copied into its own folder

        def change(reg: dict) -> bool:
            metadata_changed = sr.note_metadata(reg, files, source=source, intake=held)
            kept = bool(sr.note_stored(reg, held))      # S5: the same bytes uploaded again: from now on the session reads its own copy
            return metadata_changed or kept
        version_before = register.get("current_metadata_version")
        events_before = len(register.get("events") or [])
        if change(json.loads(json.dumps(register))):
            register, _ = sr.update_register(self.root / register["session_id"], change)
            # D-1017: the change of the metadata is told and written to the audit log by the caller, never silent
            new_events = (register.get("events") or [])[events_before:]
            self.metadata_change = next((e for e in reversed(new_events) if e.get("kind") == "metadata_update"), None) \
                if register.get("current_metadata_version") != version_before or any(e.get("kind") == "metadata_update" for e in new_events) else None
        return register

    def note_steps_reapplied(self, session_id: str, metadata_version: str | None, steps: list[dict]) -> dict | None:
        """S7: write the event `steps_reapplied` (the metadata version, each step with its state and its rows now and before) into the register of the session. None when the
        sessions folder cannot be written or the session has no register; raises what the write raises."""
        if not (self.writable and sr.valid_session_id(session_id)) or sr.read_register(self.root / session_id) is None:
            return None
        register, _ = sr.update_register(self.root / session_id, lambda reg: sr.add_event(reg, sr.EVENT_STEPS_REAPPLIED, metadata_version=metadata_version, steps=steps))
        return register

    def _look_for_changed_files(self, new_register: dict, prefer: str | None, source: str | None, intake: dict | None, files: dict) -> None:
        """S4: the files of a NEW register against the earlier registers of the same recipe (the one the view was on first, then the one used last): the first that holds a main file
        at the recipe's place which is not the one it was made on is `self.found_on_disk`, and the new register gets the event `found_on_disk` naming it. Only the first is told (one plain notice); never raises."""
        try:
            earlier = [r for r in sr.registers_of_recipe(self.root, new_register["data_analysis_recipe_id"]) if r["session_id"] != new_register["session_id"]]
            earlier.sort(key=lambda r: r["session_id"] != prefer)      # stable: the open session first, the others keep their last-used order
            now = sr.describe_files(files, source=source, intake=intake)
            for reg in earlier:
                items = sr.found_on_disk(reg, now)
                if not items:
                    continue
                self.found_on_disk = {"session_id": reg["session_id"], "label": reg.get("label") or reg["session_id"], "created": str(reg.get("created_at") or "")[:10],
                                      "new_session_id": new_register["session_id"], "items": items}
                # the event goes into the NEW register: the earlier session and its audits are not touched (M722, M727)
                self.add_event(new_register["session_id"], sr.EVENT_FOUND_ON_DISK, earlier_session=reg["session_id"],
                               detail=found_on_disk_detail(items), tables=[{"table": i["table"], "recorded_sha256": i["recorded"].get("sha256"), "found_sha256": i["found"].get("sha256"),
                                                                           "found_name": i["found"].get("original_name"), "found_date": i["found"].get("date")} for i in items])
                return
        except Exception:      # noqa: BLE001 - the detector must never stop a session from opening; the new register is already written and the notice is only lost
            self.found_on_disk = None

    def add_event(self, session_id: str, kind: str, **fields) -> dict | None:
        """Append one event (append only, `who` reserved: "not recorded") to the register of `session_id` and write it. Returns the event, or None when the folder is not writable.
        Raises when the register cannot be read or written: the caller says so (a missing record is never silent, D-0050)."""
        if not self.writable:
            return None
        _, event = sr.update_register(self.root / session_id, lambda reg: sr.add_event(reg, kind, **fields))
        return event

    def read_register(self, session_id: str) -> dict | None:
        """The register of a session, or None when it has none; another format number raises `LegacySessionError` (D-0312)."""
        return sr.read_register(self.root / session_id, f"Session {session_id}")

    # ------------------------------------------------------------------
    # 22-A-9: Write T3 ghost
    # ------------------------------------------------------------------

    def write_t3_ghost(
        self,
        session_id: str,
        audit_steps: list[dict] | None = None,
        t3_plot_overrides: dict | None = None,
        notification_log: list | None = None,
        *,
        recipe_sha256: str = "",
    ) -> Path:
        """Write a timestamped save of the audit steps, `audits/<audit id>/audit_<time>.json`, into the session, in the ACTIVE audit of its register.

        The destination is the register id and the audit id, never a hash: no recipe or data key can send steps to another session (S1, M721 point 1). The audit is started when the session
        has none (it carries `audit_of`, the link to its original session, and the main data hash and metadata version it is made on, M727). The steps are ONE flat list `audit_pipeline` in
        the order they were added, each with its `place` (FLOW-3, D-0665); the file name `audit_<time>.json` is the name of the kind of file (D-0823; a file of the older name `t3_<time>.json` is not read). A session with no register cannot be saved into
        (FileNotFoundError): the record is made when the recipe and its data are loaded.
        """
        if not self.writable:
            return None
        folder = self.root / session_id
        register = sr.read_register(folder, f"Session {session_id}")
        if register is None:
            raise FileNotFoundError(f"The session {session_id} has no record ({sr.REGISTER_FILE}), so the audit steps cannot be saved into it.")
        steps = normalise_audit_steps(audit_steps or [])
        ts = _timestamp()
        _overrides = t3_plot_overrides or {}
        audit = sr.current_audit(register)
        audit_id = audit["id"] if audit else f"a{len(register.get('audits') or []) + 1}"
        rel = f"{sr.AUDITS_DIR}/{audit_id}/audit_{ts}.json"
        ghost = {
            "session_id": session_id,
            "audit_id": audit_id,
            "data_analysis_recipe_id": register.get("data_analysis_recipe_id", ""),
            "data_analysis_recipe_sha256": recipe_sha256 or register.get("data_analysis_recipe_sha256", ""),
            "main_data_hash": (register.get("main_data") or {}).get("data_hash", ""),
            # S7: the metadata version the steps of this save were applied and measured on (a Restore reads that version again); optional fields, the format number does not change
            "metadata_version": register.get("current_metadata_version"),
            "metadata_sha256": (sr.current_metadata(register) or {}).get("sha256"),
            "saved_at": timestamps.now_iso(),
            "versions": av.current_versions(),      # W1 (D-0961): the software this save was made with; Restore refuses another app, polars or plotnine version
            # D-0312: one format number for every session file (a lower or higher one is refused by every reader).
            "schema_version": SESSION_FORMAT_VERSION,
            "audit_pipeline": steps,
            "t3_plot_overrides": _overrides,
            "notification_log": notification_log or [],
            # REPRO-RESTORE-HASH-1 (ADR-097 decision 3/§6d, D-1330): a fingerprint of this save's own audit content, by the one function `utils.table_keys.audit_steps_hash`
            # that export and restore call too, so a save, an export and a restore of the same session agree.
            "audit_steps_sha256": audit_steps_hash(steps, _overrides),
        }
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(ghost, indent=2), encoding="utf-8")

        def change(reg: dict) -> None:
            current = sr.current_audit(reg) or sr.start_audit(reg)
            if current["id"] != audit_id:
                raise sr.StaleRegister(f"The active audit of the session {session_id} changed while it was saved.")
            if rel not in current["saves"]:
                current["saves"].append(rel)
        try:
            sr.update_register(folder, change)
        except BaseException:
            path.unlink(missing_ok=True)      # a save that the register does not name is not left behind
            raise
        return path

    # ------------------------------------------------------------------
    # 22-A-10: List the saves of the active audit of a session
    # ------------------------------------------------------------------

    def list_t3_ghosts(self, session_id: str) -> list[dict]:
        """All readable saves of the active audit of a session, sorted newest-first (`scan_t3_ghosts` also says which files it skipped)."""
        return self.scan_t3_ghosts(session_id)[0]

    def scan_t3_ghosts(self, session_id: str) -> tuple[list[dict], list[dict]]:
        """`(saves, skipped)`: the readable `audit_*.json` of the ACTIVE audit of a session, newest first, and the files that could not be read.

        A skipped file is still skipped (nothing is restored from it); it is no longer skipped silently: each one is `{"file", "name", "reason"}` so that the caller can tell the user which
        save was left out and why (D-0050). Each save carries `audit_pipeline` (one flat list) and its checksum `audit_steps_sha256` (FLOW-3). A session with no register or no audit has no saves.
        """
        folder = self.root / session_id
        register = sr.read_register(folder, f"Session {session_id}")
        audit = sr.current_audit(register) if register else None
        if audit is None:
            return [], []
        d = folder / sr.AUDITS_DIR / audit["id"]
        ghosts = []
        skipped = []
        for f in sorted(d.glob("audit_*.json"), reverse=True):
            try:
                data = self._read_current_json(f, f"Session {session_id}")
            except LegacySessionError:
                raise
            except Exception as exc:
                skipped.append({"file": str(f), "name": f.name, "reason": _reason(exc)})
                continue
            ghosts.append({
                "file": str(f),
                "audit_id": audit["id"],
                "saved_at": data.get("saved_at", ""),
                "data_analysis_recipe_sha256": data.get("data_analysis_recipe_sha256", ""),
                "main_data_hash": data.get("main_data_hash", ""),
                "metadata_version": data.get("metadata_version"),      # S7: the metadata the steps of the save were measured on (None in a save made before S7)
                "metadata_sha256": data.get("metadata_sha256"),
                "versions": data.get("versions"),      # W1: the software the save was made with (None in a save made before W1)
                "schema_version": data.get("schema_version"),
                "audit_pipeline": data.get("audit_pipeline") or [],
                "t3_plot_overrides": data.get("t3_plot_overrides", {}),
                "notification_log": data.get("notification_log") or [],
                # "" means "nothing to check", not a mismatch (see the self-consistency check in session_handlers.py::_restore_session).
                "audit_steps_sha256": data.get("audit_steps_sha256", ""),
            })
        return ghosts, skipped

    # ------------------------------------------------------------------
    # 22-A-11: List all sessions
    # ------------------------------------------------------------------

    def list_all_sessions(self) -> list[dict]:
        """All sessions, sorted by most-recent save (newest first). `scan_sessions` also names what it left out."""
        return self.scan_sessions()[0]

    def scan_sessions(self) -> tuple[list[dict], list[dict]]:
        """`(sessions, unreadable)`: the list `list_all_sessions` gives, and the files that were left out of it.

        An unreadable `session.json` leaves its session out of the list, and an unreadable save is not counted in its session; both are still the case, and each is named as
        `{"session_id", "name", "reason", "kind"}` (kind "session": the session is not listed; "save": it is listed) so that the screen can tell the user (D-0050). A folder of an older
        version (an `assembly.json` and no `session.json`) is listed as refused, with its plain line, so that it can be deleted from the panel (D-0312).
        """
        if not self.writable:
            return [], []
        sessions = []
        unreadable = []
        index = sr.refresh_index(self.root)      # S3: never the truth, rebuilt from the registers; the cards read their size from it
        self.index_write_problem = index.get("index_write_problem")
        index_entries = index.get("sessions") or {}
        legacy_row = lambda name, why: {"session_id": name, "legacy_problem": why, "data_analysis_recipe_id": "", "data_analysis_recipe_sha256": "",   # noqa: E731
                                        "main_data_hash": "", "assembled_at": "", "latest_t3_saved_at": "", "t3_count": 0}
        for folder in sorted(p for p in self.root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            register_file = folder / sr.REGISTER_FILE
            if not register_file.exists():
                if (folder / "assembly.json").exists():
                    sessions.append(legacy_row(folder.name, session_format_problem({}, f"Session {folder.name} (assembly.json)")))
                continue
            try:
                register = sr.read_register(folder, f"Session {folder.name}")
                t3_ghosts, skipped = self.scan_t3_ghosts(folder.name)
                unreadable += [{"session_id": folder.name, "name": item["name"], "reason": item["reason"], "kind": "save"} for item in skipped]
                latest_t3 = t3_ghosts[0].get("saved_at", "") if t3_ghosts else ""
                version_problem = session_version_refusal(register, t3_ghosts[0] if t3_ghosts else None, "opened")
                if version_problem:
                    # W8 (D-0961, D-0962): listed with its refusal and the Delete button, never run; deleted by the user, not converted
                    sessions.append({**legacy_row(folder.name, version_problem), "data_analysis_recipe_id": register.get("data_analysis_recipe_id", ""),
                                     "latest_t3_saved_at": latest_t3, "assembled_at": register.get("created_at", ""), "t3_count": len(t3_ghosts)})
                    continue
                steps = len({n.get("id") for n in (t3_ghosts[0].get("audit_pipeline") or [])}) if t3_ghosts else 0
                files = (register.get("main_data") or {}).get("files") or {}
                sessions.append({
                    "session_id": register.get("session_id", folder.name),
                    "data_names": [f"{rec.get('original_name') or table} ({rec.get('date') or 'no date'})" for table, rec in sorted(files.items())],
                    "data_size": sum(int(rec.get("size") or 0) for rec in files.values()),
                    "step_count": steps,
                    "audit_name": sr.audit_display_name(register, sr.current_audit(register) or {}),      # D-0728: "Audit of <session label>" unless the audit has a name of its own
                    "last_used": register.get("last_used", ""),
                    "data_analysis_recipe_id": register.get("data_analysis_recipe_id", ""),
                    "data_analysis_recipe_sha256": register.get("data_analysis_recipe_sha256", ""),
                    "main_data_hash": (register.get("main_data") or {}).get("data_hash", ""),
                    "assembled_at": register.get("created_at", ""),
                    "latest_t3_saved_at": latest_t3,
                    "t3_count": len(t3_ghosts),
                    "label": register.get("label", ""),
                    "metadata_version": words_metadata_version(register),
                    "size": int((index_entries.get(folder.name) or {}).get("size") or 0),
                })
            except LegacySessionError as exc:
                # shown in the session panel with the fix, never skipped silently
                sessions.append(legacy_row(folder.name, str(exc)))
            except Exception as exc:
                unreadable.append({"session_id": folder.name, "name": sr.REGISTER_FILE, "reason": _reason(exc), "kind": "session"})
                continue
        sessions.sort(key=lambda s: timestamps.sort_key(s["latest_t3_saved_at"] or s["assembled_at"]), reverse=True)
        return sessions, unreadable

    def growth(self) -> dict:
        """The warning that the stored sessions and data are growing (`session_growth.growth_report`): `{"level", "lines"}`. Nothing is blocked or deleted by it (D-0722)."""
        from app.modules import session_growth
        if not self.writable:
            return {"level": None, "lines": []}
        index = sr.refresh_index(self.root)
        return session_growth.growth_report(index, session_growth.app_folder_bytes(self.root.parent), limits=self.growth_limits or session_growth.LIMITS)

    # ------------------------------------------------------------------
    # 22-A-12: Export session as zip
    # ------------------------------------------------------------------

    def write_session_part(self, zf: "zipfile.ZipFile", session_id: str, prefix: str = "") -> dict[str, str]:
        """THE writer of the session part of a zip, for the session zip (no prefix) and for the export bundle (`<bundle>/session/`): the session folder byte for byte, then the id log
        and the audit log of the session beside its files (D-0983, D-1318). Returns `{member name: sha256}` (`session_part.write_session_part`)."""
        from app.modules.audit_log import log_path as audit_log_path
        from app.modules.session_part import write_session_part
        return write_session_part(zf, self.session_dir(session_id), session_id, prefix=prefix,
                                  id_log=id_log_path(app_folder(self.location_4, "id_logs"), session_id),
                                  audit_log=audit_log_path(app_folder(self.location_4, "audit_logs"), session_id))

    def export_session_zip(self, session_id: str) -> bytes:
        """Zip {session_id}/ into in-memory bytes for download: the same session part as the export bundle (one writer, D-1317)."""
        if not self.writable:
            raise SessionsNotWritable(self.not_writable_text())
        import io
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            self.write_session_part(zf, session_id)
        return buf.getvalue()

    # ------------------------------------------------------------------
    # 22-A-13: Import session zip
    # ------------------------------------------------------------------

    def import_session_zip(self, zip_bytes: bytes, *, limits: "SessionImportLimits | None" = None,
                           on_exists: str | None = None) -> str:
        """Unpack a session zip into SPARMVET-VIZ_APP/sessions/. Returns the session id it is stored under.

        Order (D-0281, D-0283): the file size, then every member name, then the declared unpacked size, then the
        content, are checked BEFORE anything is written. A key that already exists is never written over silently:
        with `on_exists=None` this raises `SessionIdExists` and writes nothing; the caller asks the user and calls again
        with "replace" (the stored session is replaced) or "keep_both" (the zip is stored under
        `<key>_imported_<time>`, PROVISIONAL naming, its own session_id and a label that says it was imported).
        A zip that is refused, or an import that fails, leaves no file behind.
        """
        if not self.writable:
            raise SessionsNotWritable(self.not_writable_text())
        import io
        limits = limits or SessionImportLimits.default()
        if on_exists not in (None, "replace", "keep_both"):
            raise ValueError(f"on_exists must be None, 'replace' or 'keep_both', not {on_exists!r}")
        check_zip_limits(zip_bytes, None, limits, "session")
        try:
            zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
        except zipfile.BadZipFile as exc:
            raise SessionImportRefused(f"The file is not a readable zip ({exc}).") from exc
        with zf:
            infos = zf.infolist()
            session_id = _checked_member_names(infos)
            check_zip_limits(zip_bytes, infos, limits, "session")
            names = [i.filename for i in infos if not i.is_dir()]
            assembly_files = [n for n in names if n.endswith("/" + sr.REGISTER_FILE)]
            t3_files = [n for n in names if "/audit_" in n and n.endswith(".json")]
            if not assembly_files and any(n.endswith("/assembly.json") for n in names):
                raise LegacySessionError("The zip holds a session saved by an older version of the app and cannot be opened. Nothing was written.")
            if not assembly_files and not t3_files:
                raise ValueError("ZIP does not contain a valid session (no session.json or audit_*.json found; a file of the older name t3_*.json is not read: such a session is refused, D-0823).")
            if not assembly_files:
                # A session is its register (D-0716): saves with no session.json would be stored as a folder that the list does not show and that
                # the same-register check cannot compare, so it is refused here, before anything is written.
                raise SessionImportRefused(
                    "The zip was refused and nothing was written: it holds saves of audit steps but no session.json, the register that makes it a session.")
            from app.modules.renamed_keys import legacy_session_problem, refused_audit_step_in_ghost
            for name in assembly_files + t3_files:
                try:
                    data = json.loads(zf.read(name))
                except ValueError as exc:
                    raise SessionImportRefused(
                        f"The zip was refused and nothing was written: the file {_shown(name)} is not readable JSON ({exc}).") from exc
                if not isinstance(data, dict):
                    raise SessionImportRefused(
                        "The zip was refused and nothing was written: "
                        + _not_a_mapping_line(f"the file {_shown(name)}", data))
                problem = (session_format_problem(data, f"Imported session file {name}")
                           or legacy_session_problem(data, f"Imported session file {name}")
                           or refused_audit_step_in_ghost(data, f"Imported session file {name}"))
                if problem:
                    raise LegacySessionError(problem)
            # W8 (D-0961, D-0962): a session made with another app, polars or plotnine version is refused here, before anything is written; the commit is never compared; a session with
            # no recorded versions is refused too (question 66 option b)
            saves_in_zip = [json.loads(zf.read(n)) for n in t3_files]
            newest_save = max(saves_in_zip, key=lambda sv: timestamps.sort_key(sv.get("saved_at") or ""), default=None)
            for name in assembly_files:
                refusal = session_version_refusal(json.loads(zf.read(name)), newest_save, "imported")
                if refusal:
                    raise SessionImportRefused(refusal)
            for name in assembly_files:
                inner = json.loads(zf.read(name)).get("session_id")
                if inner is not None and inner != session_id:
                    raise SessionImportRefused(
                        f"The zip was refused and nothing was written: the session folder is named '{_shown(session_id)}' "
                        f"but the session id inside {_shown(name)} is '{_shown(str(inner))}'. The two must be the same.")
            for name in t3_files:
                inner = json.loads(zf.read(name)).get("session_id")
                if inner is not None and inner != session_id:
                    raise SessionImportRefused(
                        f"The zip was refused and nothing was written: the session folder is named '{_shown(session_id)}' "
                        f"but the session id inside {_shown(name)} is '{_shown(str(inner))}'. The two must be the same.")
            if self.root.exists():
                for other in self.root.iterdir():
                    if other.name != session_id and not other.name.startswith(".") \
                            and session_input_id_part(other.name) == session_input_id_part(session_id):
                        raise SessionImportRefused(
                            f"The zip was refused and nothing was written: the session folder '{_shown(session_id)}' "
                            f"would look the same on the screen as the stored session '{_shown(other.name)}'. "
                            "Rename the folder inside the zip.")
            # D-1296: every save of the zip must match the checksum of its audit steps (a save with none is refused too), before anything is written
            for name, save in zip(t3_files, saves_in_zip):
                hash_refusal = steps_hash_refusal({"session_id": session_id}, save, "imported")
                if hash_refusal:
                    raise SessionImportRefused(f"The zip was refused and nothing was written ({_shown(name)}). {hash_refusal}")
            members = {i.filename for i in infos if not i.is_dir()}
            for name in assembly_files:
                zipped = json.loads(zf.read(name))
                # W4a (D-1034, D-0981): the zip is the session folder, so it holds every copy the register names (its template copy, its data files, every metadata version), each with
                # the content recorded when it was copied in. A copy outside the folder, missing from the zip or with other content refuses the whole zip before anything is written.
                for copy in session_data.copies_of_register(zipped):
                    try:
                        session_data.path_in(Path("."), copy["copy_path"])
                    except ValueError as exc:
                        raise SessionImportRefused(
                            f"The zip was refused and nothing was written: the register {_shown(name)} names a copy ({copy['name']}) at a place outside the session folder ({exc}).") from exc
                    member = f"{session_id}/{copy['copy_path']}"
                    if member not in members:
                        raise SessionImportRefused(
                            f"The zip was refused and nothing was written: it does not hold {copy['name']}, which the session holds in its folder. A session zip made by the app holds "
                            "every file of the session folder; make the zip again from the Session Management panel.")
                    if hashlib.sha256(zf.read(member)).hexdigest() != copy["sha256"]:
                        raise SessionImportRefused(
                            f"The zip was refused and nothing was written: its copy of {copy['name']} is not the file the session recorded (its content changed after the zip was made).")
                    if copy["what"] == "recipe":
                        # D-1313: the copy is judged by the recipe check with the profile `audit` before anything is written; a copy that fails refuses the whole zip
                        with tempfile.TemporaryDirectory() as scratch:
                            judged = Path(scratch) / member.rsplit("/", 1)[-1]
                            judged.write_bytes(zf.read(member))
                            check_refusal = copy_check_refusal(judged, "imported")
                        if check_refusal:
                            raise SessionImportRefused(f"The zip was refused and nothing was written. {check_refusal}")
                same = self._stored_register_equal_to(zipped)
                if same is not None:
                    raise SessionSameRegister(same, zipped)
            target = self.root / session_id
            if target.exists() and on_exists is None:
                raise SessionIdExists(session_id)
            stamp = _timestamp()
            work = self.root / f".i{uuid.uuid4().hex[:8]}"      # short (D-1115): the unpacked session sits below it
            try:
                staged = work / session_id
                for info in infos:
                    dest = work / info.filename
                    if info.is_dir():
                        dest.mkdir(parents=True, exist_ok=True)
                        continue
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, open(dest, "wb") as out:
                        shutil.copyfileobj(src, out)
                if on_exists == "keep_both" and target.exists():
                    stored_key = f"{session_id}_imported_{stamp}"
                    _mark_as_imported_copy(staged, stored_key, session_id)
                    self._note_import(staged, session_id)
                    staged.rename(self.root / stored_key)
                    return stored_key
                self._note_import(staged, session_id)
                if target.exists():
                    backup = self.root / f".r{uuid.uuid4().hex[:8]}"
                    target.rename(backup)
                    try:
                        staged.rename(target)
                    except Exception:
                        backup.rename(target)
                        raise
                    shutil.rmtree(backup, ignore_errors=True)
                else:
                    staged.rename(target)
                return session_id
            finally:
                shutil.rmtree(work, ignore_errors=True)

    def _note_import(self, staged: Path, zip_session_id: str) -> None:
        """S10: write the event `imported` into the register of the unpacked session (before it is moved into place). W4a: the zip is the session folder and carries every copy (checked
        before anything is written), so the event only says where the session came from. The register is otherwise as it was in the zip (events are append only)."""
        register = json.loads((staged / sr.REGISTER_FILE).read_text(encoding="utf-8"))
        sr.add_event(register, sr.EVENT_IMPORTED, from_session_id=zip_session_id,
                     detail="imported from a session zip, which holds the whole session folder: the register, the saves, the copy of the template and the data files")
        sr.write_register(staged, register)

    def _stored_register_equal_to(self, zipped: dict) -> dict | None:
        """D-0743: the stored register with the same recipe and the same main data as the register of an imported zip, or None. A folder that cannot be read is not a match."""
        recipe_id = zipped.get("data_analysis_recipe_id")
        data_hash = (zipped.get("main_data") or {}).get("data_hash")
        if not recipe_id or not data_hash:
            return None
        found = sr.find_registers(self.root, recipe_id, data_hash, content_sha256=sr.copy_content_of(zipped) or "")      # D-1062: the same template content too; a zip with no recorded content equals none
        return found[0] if found else None

    # ------------------------------------------------------------------
    # 22-A-14: Delete session
    # ------------------------------------------------------------------

    def session_contents(self, session_ids) -> "session_data.DataCopies":
        """What deleting these sessions deletes besides their registers and saves (D-1036 point 6): the number and size of the data files their folders hold, and whether one holds a copy of
        its template. The same file in two sessions is counted twice: it is two files on disk (D-1034)."""
        folders = []
        for session_id in session_ids:
            try:
                folders.append(self.folder_of(session_id))
            except ValueError:
                continue
        return session_data.data_copies(folders)

    def delete_session(self, session_id: str) -> DeletedSession | None:
        """Remove the session's folder (its register, its saves, its copy of its template and its data files: D-1034, nothing outside it is shared) and its audit log (D-0683). Returns what
        the folder held. The user's own files are never touched."""
        if not self.writable:
            return None
        d = self._folder_to_delete(session_id)
        contents = self.session_contents([session_id])
        if d.exists():
            shutil.rmtree(d)
        from app.modules.audit_log import delete_for_session      # D-0683: the audit log goes with its session
        delete_for_session(app_folder(self.location_4, "audit_logs"), session_id)
        idl = id_log_path(app_folder(self.location_4, "id_logs"), session_id)      # D-0982: the id log goes with its session; exports made before keep their copy
        idl.unlink(missing_ok=True)
        return DeletedSession(session_id, contents)

    def _folder_to_delete(self, session_id: str) -> Path:
        """The folder a deletion removes: THE folder of a session (`folder_of`), or a folder of an older version the panel lists as refused (D-0312: an `assembly.json` folder,
        whose old name is not a session id; one that is already gone is nothing to delete). Raises ValueError for a name that could leave the sessions folder (empty, `.`, `..`, a
        separator): a deletion never leaves the sessions folder (follow-up of the W4a review)."""
        if sr.valid_session_id(session_id):
            return self.folder_of(session_id)
        if not isinstance(session_id, str) or not session_id or session_id in (".", "..") or any(c in session_id for c in "/\\\x00"):
            raise ValueError(f"'{session_id}' is not a session of this sessions folder; nothing was deleted.")
        return self.root / session_id

    def follow_session_data(self, orchestrator, recipe_id: str, register: dict | None) -> bool:
        """W4a (D-1034): after HOME's sync found or made the register of the data this view reads, the view reads the SESSION'S OWN copies (its folder) instead of the intake copies of an
        upload, and the intake copies it no longer reads are removed. The bytes are the same (the copies were checked by hash, `take_into_session`), so the run on the session's copy of
        its template is kept. Returns True when the mapping changed. A table the session reads at its usual place (not copied in yet, W4b) stays as it is."""
        if register is None or not self.writable:
            return False
        own = session_data.session_files_of_register(register, self.folder_of(register["session_id"]))
        current = orchestrator.session_files(recipe_id)
        wanted = {**{t: f for t, f in current.items() if t not in own}, **own}
        changed = wanted != current
        if changed:
            orchestrator.set_session_files(recipe_id, wanted)
        session_data.prune_intake(getattr(orchestrator, "intake_dir", None), orchestrator.copy_paths_read())
        return changed

    def run_of_session(self, register: dict):
        """The run of a view on the session's OWN copy of its template, in its folder (W4a, D-1034), checked (`recipe_copy.read_kept`). Raises `recipe_copy.CopyError` in plain words when it
        cannot be used (D-0960)."""
        from app.modules import recipe_copy as rc
        folder = self.folder_of(register["session_id"])
        record = sr.copy_record(register)
        return rc.run_on_session(folder, rc.read_kept(folder, record), record, register["session_id"])

    def delete_all_sessions(self) -> int:
        """Delete every session — HOM-54 (Eve, 2026-11-08): faster test cleanup than
        deleting one by one. Reuses delete_session() per key rather than rmtree-ing the
        root directly, so a legacy/malformed session entry can't abort the whole sweep.
        Returns the number of sessions deleted."""
        if not self.writable:
            return 0
        keys = [s["session_id"] for s in self.list_all_sessions()]
        deleted: list[str] = []
        for i, sk in enumerate(keys):
            try:
                self.delete_session(sk)      # W4a: each deletion removes the session's folder with its copies (D-1034)
            except Exception as exc:
                raise SessionDeleteError(deleted, sk, keys[i + 1:], exc) from exc
            deleted.append(sk)
        return len(keys)

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def get_session_label(self, session_id: str) -> str:
        """Return the session's label, or ''. The label lives in the register (REPRO-SESSION-LABELS-1, #50): it exists before any save."""
        register = self.read_register(session_id)
        return (register or {}).get("label", "") or ""

    def set_session_label(self, session_id: str, label: str) -> None:
        """Set the session's label in its register (works before any save). A register of another format number is not written to."""
        if not self.writable:
            return None
        if not (self.root / session_id / sr.REGISTER_FILE).exists():
            return
        sr.update_register(self.root / session_id, lambda reg: reg.__setitem__("label", label))


# ---------------------------------------------------------------------------
# Private helpers
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Session import: limits, refusals, member-name check (D-0281, D-0283)
# ---------------------------------------------------------------------------

# D-0972: the zip limit starts at 500 MB; D-0973: the unpacked limit starts at 2 GB; both are settings of the deployment file
# (the 1 MB and 10 MB of D-0283 were provisional numbers of the builder). The key names are PROVISIONAL.
DEFAULT_SESSION_IMPORT_MAX_ZIP_MB = 500
DEFAULT_SESSION_IMPORT_MAX_UNPACKED_MB = 2048
_MB = 1024 * 1024
_SESSION_IMPORT_KEYS = ("max_zip_mb", "max_unpacked_mb")


class SessionImportRefused(ValueError):
    """The zip was refused before anything was written; the text is for the user (D-0050)."""


class DuplicateSessions(RuntimeError):
    """More than one stored session holds the same recipe and the same main data (an imported copy kept beside the original): the app does not choose between them."""


class SessionIdExists(Exception):
    """A session with this id is already stored; nothing was written. The caller asks the user (D-0281)."""

    def __init__(self, session_id: str):
        super().__init__(f"A session with the id {session_id} already exists.")
        self.session_id = session_id


class SessionSameRegister(SessionImportRefused):
    """D-0743: the zip holds a session of a recipe and main data that a stored session already has. Nothing was written; "keep both" is not offered for this case.

    `stored` is the stored register; `incoming` the register of the zip. `text` is the plain line (wording PROVISIONAL): the stored session by its label, its data names and dates first and
    the short hash after, and what the user can do."""

    def __init__(self, stored: dict, incoming: dict):
        files = (stored.get("main_data") or {}).get("files") or {}
        data = "; ".join(sr.file_words(files[t]) for t in sorted(files)) or "no data files recorded"
        self.stored_session_id = stored.get("session_id")
        self.text = (f"The zip was refused and nothing was written: you already have a session for this recipe on this data: "
                     f"\"{stored.get('label') or stored.get('session_id')}\" (data: {data}). "
                     "Use that session, or delete it in the Session Management panel and import the zip again.")
        super().__init__(self.text)


@dataclass(frozen=True)
class SessionImportLimits:
    max_zip_bytes: int
    max_unpacked_bytes: int
    where: str      # in words: which keys of which file set the limits

    @classmethod
    def default(cls) -> "SessionImportLimits":
        return session_import_limits_from({}, "")


def session_import_limits_from(deployment_config: dict, deployment_path: str) -> SessionImportLimits:
    """Read `session_import.max_zip_mb` and `session_import.max_unpacked_mb` of the deployment file (D-0283).

    A key that is absent takes the default; a wrong value or an unknown key under `session_import` raises ValueError
    naming the key and the file (the operator mistake is told, not guessed).
    """
    block = (deployment_config or {}).get("session_import")
    where_file = f"the deployment file {deployment_path}" if deployment_path else "the deployment file"
    if block is None:
        block = {}
    if not isinstance(block, dict):
        raise ValueError(f"session_import in {where_file} must be a block with {' and '.join(_SESSION_IMPORT_KEYS)}.")
    unknown = sorted(set(block) - set(_SESSION_IMPORT_KEYS))
    if unknown:
        raise ValueError(f"session_import.{unknown[0]} in {where_file} is not a known key; the keys are "
                         f"{' and '.join('session_import.' + k for k in _SESSION_IMPORT_KEYS)}.")
    values = {}
    for key, default in (("max_zip_mb", DEFAULT_SESSION_IMPORT_MAX_ZIP_MB),
                         ("max_unpacked_mb", DEFAULT_SESSION_IMPORT_MAX_UNPACKED_MB)):
        value = block.get(key, default) if key in block else default
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"session_import.{key} in {where_file} must be a number of megabytes above 0, not {value!r}.")
        values[key] = int(value * _MB)
    if block:
        where = f"session_import.max_zip_mb and session_import.max_unpacked_mb in {where_file} (a key that is absent uses its default)"
    else:
        where = (f"the default, because session_import.max_zip_mb and session_import.max_unpacked_mb are not in "
                 f"{where_file}; set them there to change the limit")
    return SessionImportLimits(values["max_zip_mb"], values["max_unpacked_mb"], where)


def export_size_warning(size_bytes: int, limits: SessionImportLimits) -> str | None:
    """D-1004: the plain line when an export zip is larger than the zip limit of the deployment (the same limit an import accepts), else None.

    The export is never blocked: the line only tells that the bundle may be refused by an app set to the same limit (wording PROVISIONAL)."""
    if size_bytes <= limits.max_zip_bytes:
        return None
    return (f"This export is {_human_bytes(size_bytes)}, more than the zip limit of {_human_bytes(limits.max_zip_bytes)}. It was made and is "
            f"yours to keep, but an app with the same limit will refuse to import it. The limit is set by {limits.where}.")


def check_zip_limits(zip_bytes: bytes, infos, limits: SessionImportLimits, what: str) -> None:
    """Raise SessionImportRefused when the zip file or its declared unpacked size is over the limits (D-0972, D-0973); `what` names the kind of zip."""
    if len(zip_bytes) > limits.max_zip_bytes:
        raise SessionImportRefused(
            f"The file is {_human_bytes(len(zip_bytes))} and the limit for an imported {what} zip is "
            f"{_human_bytes(limits.max_zip_bytes)}. The limit is set by {limits.where}.")
    if infos is not None:
        declared = sum(i.file_size for i in infos)
        if declared > limits.max_unpacked_bytes:
            raise SessionImportRefused(
                f"The zip is {_human_bytes(len(zip_bytes))} but would unpack to {_human_bytes(declared)} and the "
                f"limit for the unpacked size is {_human_bytes(limits.max_unpacked_bytes)}. The limit is set by "
                f"{limits.where}.")


def _human_bytes(n: int) -> str:
    if n >= _MB:
        return f"{n / _MB:.1f} MB ({n} bytes)"
    if n >= 1024:
        return f"{n / 1024:.1f} KB ({n} bytes)"
    return f"{n} bytes"


_S_IFMT, _S_IFLNK, _S_IFREG, _S_IFDIR = 0o170000, 0o120000, 0o100000, 0o040000


_KEY_CHARS = re.compile(r"[A-Za-z0-9_:]+")


def session_input_id_part(session_id: str) -> str:
    """The part of a Shiny input id that stands for a session key (letters, digits, underscore only).

    WHY: Shiny refuses any other character in an id, and one refused id breaks the whole Session Management panel.
    The panel looks the key up from the list of sessions, never from the id text, so two keys that give one id are
    refused when a zip is imported (`import_session_zip`).
    """
    return re.sub(r"[^A-Za-z0-9_]", "_", session_id)


def session_input_id_parts(listed_keys) -> dict[str, str]:
    """Key -> input id part for the sessions that are LISTED, unique by construction.

    WHY: two folders put in the store by hand, by a copy or by older code can give one safe form (`a:b` and `a_b`). They
    would share one button, so one Delete click would delete both. A key whose safe form is shared in the list gets the
    safe form plus `_` plus the first 8 hex characters of the sha256 of its exact key; the other keys keep the plain
    safe form. The panel and its effects look the key up in this mapping from the same listing, never from id text.
    """
    import hashlib
    keys = list(dict.fromkeys(listed_keys))
    count: dict[str, int] = {}
    for key in keys:
        part = session_input_id_part(key)
        count[part] = count.get(part, 0) + 1
    return {key: (session_input_id_part(key) if count[session_input_id_part(key)] == 1
                  else f"{session_input_id_part(key)}_{hashlib.sha256(key.encode('utf-8')).hexdigest()[:8]}")
            for key in keys}


def session_id_collisions(listed_keys) -> list[list[str]]:
    """Groups of listed keys whose plain safe forms are the same (two or more), in listing order."""
    groups: dict[str, list[str]] = {}
    for key in dict.fromkeys(listed_keys):
        groups.setdefault(session_input_id_part(key), []).append(key)
    return [g for g in groups.values() if len(g) > 1]


def duplicate_session_ids(sessions) -> set[str]:
    """The ids of the listed sessions that hold the same template on the same main data as another listed session (W2, D-0999: the app runs none of them). `sessions` are the
    entries of `list_all_sessions`; a refused session (`legacy_problem`) or one with no recorded data takes no part."""
    groups: dict[tuple, list[str]] = {}
    for s in sessions:
        if s.get("legacy_problem") or not s.get("main_data_hash"):
            continue
        groups.setdefault((s.get("data_analysis_recipe_id"), s.get("main_data_hash")), []).append(s["session_id"])
    return {sid for ids in groups.values() if len(ids) > 1 for sid in ids}


def _shown(text: str, limit: int = 60) -> str:
    """A name shortened for a message (a hostile zip may hold a very long one)."""
    return text if len(text) <= limit else text[:limit] + "... (shortened)"


def _checked_member_names(infos: list) -> str:
    """Refuse the whole zip at the first member that is not a plain file or folder inside ONE session folder.

    Returns the session key (the one top folder). Nothing has been written when this runs.
    """
    top = None
    seen: set[str] = set()
    for info in infos:
        name = info.filename
        parts = name.replace("\\", "/").split("/")
        problem = None
        if not name:
            problem = "an empty name"
        elif name.startswith(("/", "\\")) or (len(name) > 1 and name[1] == ":" and name[0].isalpha() and (len(name) == 2 or name[2] in "/\\")):
            problem = "an absolute path or a drive"
        elif ".." in parts:
            problem = "a path with a '..' part that goes up"
        elif "\\" in name:
            problem = "a name with a backslash"
        elif len(name) > 500 or any(len(p.encode("utf-8", "replace")) > 200 for p in parts):
            problem = "a name that is too long"
        elif name in seen:
            problem = "a name that appears twice in the zip"
        elif "\x00" in name:
            problem = "a name with a null character"
        else:
            kind = (info.external_attr >> 16) & _S_IFMT
            if kind not in (0, _S_IFREG, _S_IFDIR):
                problem = "a link or a special file"
            elif len(parts) < 2 and not info.is_dir():
                problem = "a file outside a session folder"
            else:
                first = parts[0]
                if not first or first.startswith("."):
                    problem = "a session folder name that is empty or starts with a dot"
                elif not _KEY_CHARS.fullmatch(first):
                    problem = (f"in a session folder named '{_shown(first)}'; a session folder name may hold only letters, "
                               "digits, '_' and ':'")
                elif top is None:
                    top = first
                elif first != top:
                    problem = f"a path outside the session folder {top}"
        seen.add(name)
        if problem:
            raise SessionImportRefused(
                f"The zip was refused and nothing was written: the member '{_shown(name)}' is {problem}. A session zip holds "
                "only plain files inside one session folder.")
    if top is None:
        raise ValueError("ZIP does not contain a valid session (no session.json or audit_*.json found; a file of the older name t3_*.json is not read: such a session is refused, D-0823).")
    return top


def _mark_as_imported_copy(folder: Path, new_id: str, original_id: str) -> None:
    """Make the unpacked copy a session of its own: its files carry the new id, its audits link to it, and the label says it was imported.

    PROVISIONAL (D-0281 "keep both"): the list, Restore and Delete find a session by the id inside its register.
    """
    when = timestamps.now_iso()
    for path in folder.rglob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict) or "session_id" not in data:
            continue
        data["session_id"] = new_id
        if path.name == sr.REGISTER_FILE and path.parent == folder:
            old = data.get("label", "")
            data["label"] = f"Imported {when} (copy of {original_id})" + (f": {old}" if old else "")
            data["imported_at"] = when
            data["imported_from_id"] = original_id
            for audit in data.get("audits") or []:
                audit["audit_of"] = new_id
            sr.add_event(data, "imported", when, imported_from=original_id)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _reason(exc: BaseException) -> str:
    """The error as one line of plain text: `ErrorType: its own words`."""
    return f"{type(exc).__name__}: {' '.join(str(exc).split()) or 'no message'}"


def _timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")


def _file_sha256(path: str | Path) -> str:
    p = Path(path)
    if not p.exists():
        return f"MISSING"
    return hashlib.sha256(p.read_bytes()).hexdigest()
