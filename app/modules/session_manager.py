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
# provides: exception:SessionGone (an export of a session that was deleted), method:SessionManager.write_session_part (ES-2: the ONE writer of the session part of a zip, used by export_session_zip and by the export bundle), function:steps_hash_refusal (D-1296: a save whose audit steps do not match their hash, or have none, is refused at Restore and at the import of a session zip), function:files_now (S5: the files this view reads now), function:found_on_disk_notice, function:found_on_disk_detail, function:session_metadata_words, function:data_source_of, function:session_data_refusal (G1), function:save_data_refusal, function:session_metadata_change, class:SessionManager (W4a: folder_of, new_intake_dir, follow_session_data, run_of_session, session_contents; delete_session deletes the folder), class:DeletedSession, typedef:AuditStep, function:make_audit_step, function:normalise_audit_steps, function:extract_primary_keys, function:split_key_drops, function:key_drop_notice, class:SessionImportLimits, function:session_import_limits_from (D-0283), function:session_input_id_part, function:session_input_id_parts (two listed sessions never share a button), exception:SessionImportRefused, exception:SessionIdExists (D-0281), method:SessionManager.loaded, method:SessionManager.changed_elsewhere (item 665), function:deleted_in, function:away_in, method:SessionManager.folder_away
# consumes: app/modules/session_part.py (write_session_part), app/modules/audit_log.py (log_path: the audit log is carried in the session part, D-1318), app/modules/recipe_copy.py (copy_check_refusal: the recipe check of a session zip's copy, D-1313), app/modules/session_data.py (take_into_session, session_files_of_register, prune_intake, copies_of_register, data_copies, put: the copies in a session folder, W4a), app/modules/app_root.py (app_folder), app/modules/session_register.py (SESSION_FORMAT_VERSION, LegacySessionError, session_format_problem and the register functions), libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2, lazy), libs/utils/src/utils/na_choice.py, stdlib (hashlib, json, re, shutil, zipfile, pathlib, datetime, uuid), utils.table_keys (audit_steps_hash — REPRO-RESTORE-HASH-1, D-1330; batch_hash_of, dataset_file_hashes: the one reading of the data files for the keys, ADR-101)
# consumes: libs/utils/src/utils/zip_check.py (size_problem), libs/utils/src/utils/zip_write.py (ZipWriter), libs/utils/src/utils/join_keys.py (recipe_join_keys: extract_primary_keys returns it; the join keys of joins.*.tier1 and tier2, read as the engine runs them, D-0250: the warning of a filter on a key), libs/utils/src/utils/key_drop.py (DropGate: split_key_drops asks the rule of a key drop by place, D-0358, D-0297)
# consumed_by: app/modules/session_part.py (SessionManager, files_now, data_source_of, normalise_audit_steps), app/src/bootloader.py (limits), app/tests/test_session_import_safety.py, app/src/server.py, app/handlers/home_theater.py, app/handlers/audit_stack.py, app/handlers/session_handlers.py, app/handlers/filter_and_audit_handlers.py (make_audit_step), app/modules/session_import.py (LegacySessionError)
# doc: .claude/design/session_register.md, .claude/knowledge/architecture_decisions.md#ADR-097
# @end_deps

import contextlib
import hashlib
import json
import os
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
from app.modules.import_switch import ASK_FOR_UPLOAD, WHERE_NO_SESSION_PANEL, Uploads, upload_way
from app.modules import session_data
from app.modules.recipe_copy import copy_check_refusal
from utils import timestamps, zip_check
from utils.zip_write import ZipWriter
from app.modules import session_register as sr
from app.modules.trial_guard import refuse_trial_steps
from app.modules.app_root import app_folder
from utils.recipe_fault import SESSION_COPY_ADVICE
from utils.table_keys import audit_steps_hash, batch_hash_of, dataset_file_hashes
from app.modules.session_register import SESSION_FORMAT_VERSION, LegacySessionError, session_format_problem
from utils import join_keys, key_drop
from utils.place_names import place_name
from utils.step_for_one_plot import with_places_for_plots
from utils.id_completion import METADATA_ID
from utils.id_log import log_path as id_log_path
from utils.links import is_any_link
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
    place: str                  # where the step is written: `T1:<table>`, `T2:<named T2>` or `T3:<named T3>` (the three tiers are one mechanism): it IS the scope of the step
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

    An audit step carries `place` (`T1:<table>`, `T2:<named T2>` or `T3:<named T3>`: where it is written, HOME audit) and `started_from` (the plot sub-tab the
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
    """Separate the stored `drop_column` steps that the rule of a key drop, or the rule of a later use (a later step or a plot reads the column, D-0782 b), refuses AT THEIR PLACE from the rest of the stored audit steps.

    WHY: the audit refuses to drop a column that a join step later reads as a key, by place (D-0358, which modulates D-0297; `utils.key_drop`), but a session saved
    before that rule, or written by hand, can hold such a step, and Restore puts stored steps straight into the view. Every stored step carries its `place`
    (`T1:<table>`, `T2:<named T2>` or `T3:<named T3>`) and is judged THERE: a key that a join reads later is refused and not restored; at the tier 3 of a plot nothing is built from it, so the
    rule finds nothing to refuse and the step is kept (the question is still asked). Returns `(kept, refused)`: `kept` is a copy of
    `steps` without the refused steps (every other step, in its order); `refused` lists them, one entry per step copy
    as `{"place", "id", "column", "reason", "problem"}` (`reason` is what the user wrote, `problem` the sentence of the rule). Without a recipe nothing is judged. The
    argument is not changed. `plans`: the engine's plan book of the open recipe (`app/shared/plan_composer.py`); without it the rule reads only the names the recipe declares and
    a drop it cannot follow is refused too, with the sentence "The app cannot YET follow ..." (D-0460, `utils.key_drop`); a key that a join reads behind a step it cannot read is named as a key only when the plan is there.
    """
    judged = isinstance(recipe_raw, dict) and bool(recipe_raw)      # an empty recipe is no recipe (the stand-in of a recipe not usable yet, e.g. at the start of a Restore): nothing is judged
    # a step may be written at a place the audit made for one plot, which the recipe on disk does not have: the steps are judged, and their places named, on the recipe WITH those places
    with_places = with_places_for_plots(recipe_raw, [n["for_plot"] for n in steps or [] if isinstance(n, dict) and n.get("for_plot")]) if judged else recipe_raw
    gate = key_drop.DropGate(with_places, plans, copy_advice=SESSION_COPY_ADVICE) if judged else None      # a Restore: HOME runs the session's own copy of the recipe
    kept: list[dict] = []
    refused: list[dict] = []
    for node in steps or []:
        column = (node.get("params") or {}).get("column") if isinstance(node, dict) else None
        place = (node.get("place") or "") if isinstance(node, dict) else ""
        is_drop = gate is not None and place and node.get("node_type") == "drop_column" and isinstance(column, str)
        if is_drop and node.get("for_plot"):
            # "only this plot": Try judges it at the place the audit writes it at (made for that plot), not at the stored place; the copy does the same, so ITS verdict is the only one
            # asked (the key rule at the stored place would be stricter than Try and lose a step the user could write)
            problem = _copy_refusal(node, recipe_raw, plans, whole=True)
        else:
            problem = gate.problem(place, [column]) if is_drop else None
            if is_drop and not problem:
                problem = _copy_refusal(node, with_places, plans)
        if problem:
            refused.append({"place": place, "place_words": place_name(with_places, place), "id": node.get("id", ""), "column": column, "reason": node.get("reason", ""), "problem": problem, "for_plot": node.get("for_plot") or "", "dependents": []})
        else:
            kept.append(node)
    for item in refused:
        if item["for_plot"] and not any(n.get("for_plot") == item["for_plot"] for n in kept):      # another kept step for the same plot still makes the place: its steps work      # another kept step for the same plot still makes the place: its steps work
            item["dependents"] = _written_at_the_place_of(item["for_plot"], kept)
    return kept, refused


def certain_key_drop_refusals(steps: list, recipe_raw: dict) -> list[str]:
    """One plain sentence per stored column drop that removes the key of a later join, judged on the names the recipe declares, with no data and no engine plan.

    Restore judges every drop with the engine's plan (`split_key_drops`) and takes the refused steps away. An import has no plan of a session that is not stored yet, so it asks
    only for what the names alone PROVE (`facts.refused`): a drop that only the plan could judge is left to Restore, which says it. A step "only for this plot" is written after every join.
    """
    drops = [n for n in steps or [] if isinstance(n, dict) and n.get("node_type") == "drop_column" and n.get("place") and not n.get("for_plot")
             and isinstance((n.get("params") or {}).get("column"), str)]
    if not drops:
        return []
    gate = key_drop.DropGate(recipe_raw)
    found = []
    for node in drops:
        place, column = node["place"], node["params"]["column"]
        facts = gate.facts(place, column)
        if facts is not None and facts.refused:
            found.append(gate.plain_refusal(place, [column]))
    return list(dict.fromkeys(found))


def _written_at_the_place_of(plot: str, kept: list[dict]) -> list[dict]:
    """The kept steps written at the place the audit makes for the steps of ONE plot (`audit_for_<plot>`, D-1514): they need the step "this plot only" that makes it, so when that step is not
    restored they cannot be applied. One entry per step as `{"id", "place", "words", "reason"}`; `words` is the step as a sentence part (what it does, on which column)."""
    from utils.audit_place_id import audit_place_id, is_place_id_of_plot
    found = []
    for node in kept:
        name = ((node.get("place") or "").partition(":")[2]) if isinstance(node, dict) else ""
        if name and is_place_id_of_plot(name, plot, {audit_place_id(plot)}):
            column = (node.get("params") or {}).get("column", "?")
            kind = {"filter_row": "a row filter on", "exclusion_row": "a row exclusion on", "drop_column": "dropping the column"}.get(node.get("node_type"), "a step on")
            found.append({"id": node.get("id", ""), "place": node.get("place") or "", "words": f"{kind} {column}", "reason": node.get("reason", "")})
    return found


def _copy_refusal(node: dict, recipe_raw: dict, plans: Any, whole: bool = False) -> str | None:
    """The sentence of the later-use rule (D-0782 b) for one stored drop, or None. It is asked of the SAME function that writes a step into the audit copy (`audit_places.audit_copy_for`:
    `add_step`, or `add_step_for_plot` for a step "only for this plot"), so there is no second copy of the rule and a step the copy would refuse is the one told here.
    PROVISIONAL (the coordinator's choice until Eve answers): a stored drop that the rule refuses is split off like a key drop."""
    from app.modules.audit_places import audit_copy_for
    from utils.audit_copy import AuditCopyError
    try:
        audit_copy_for(recipe_raw, [node], plans)
    except AuditCopyError as error:
        cause = error.__cause__
        return str(cause) if cause is not None and (whole or "Cannot drop" in str(cause)) else None
    except Exception:
        return None      # any other defect of a stored step is the business of the run, as before
    return None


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
        entry["places"].append(item.get("place_words") or item["place"])
        entry["reason"] = entry["reason"] or item["reason"]
    parts = []
    for entry in by_decision.values():
        why = f", your reason was: \"{entry['reason']}\"" if entry["reason"] else ""
        parts.append(f"dropping the column {entry['column']} (written at {', '.join(entry['places'])}{why}): {entry['problem']}")
    n = len(by_decision)
    waiting: dict[tuple, dict] = {}      # the steps that need a step not restored: kept (card and bin), but they cannot be applied
    for item in refused:
        for dependent in item.get("dependents") or []:
            waiting.setdefault((dependent["id"], dependent["place"]), dependent)
    if waiting:
        names = "; ".join(f"{d['words']} (your reason was: \"{d['reason']}\")" if d["reason"] else d["words"] for d in waiting.values())
        parts.append(f"{len(waiting)} step(s) written at the place that step made need it and cannot be applied until you remove them with the bin: {names}.")
    what = f"{n} step(s) of the saved session were not restored: {' '.join(parts)} The other {max(restored_ids - len({d['id'] for d in waiting.values()}), 0)} step(s) were restored"
    return notice(what, "use a row filter or row exclusion instead; the saved file is not changed")


# ---------------------------------------------------------------------------
# SessionManager
# ---------------------------------------------------------------------------

class SessionDeleteError(Exception):
    """`delete_all_sessions` could not delete every session: what was done and what was not (D-0050).

    `deleted`: the keys removed; `failed`: `(key, the error)` of each session that could not be removed and is still listed."""

    def __init__(self, deleted: list[str], failed: list[tuple[str, BaseException]]):
        self.deleted, self.failed = deleted, failed
        why = "; ".join(f"{key} ({type(cause).__name__}: {cause})" for key, cause in failed)
        super().__init__(f"{len(deleted)} session(s) deleted; {len(failed)} could not be deleted: {why}")


class SessionDeleteFailed(OSError):
    """A session that was not deleted, or not completely. `what` says what is true now (whether files are gone, whether the session is still listed) and `remedy` what to do:
    the one source of those words, for the message of one Delete and of Delete all. `partial`: something of the session is gone, so a view of it must not go on."""

    def __init__(self, what: str, remedy: str, *, partial: bool = False):
        super().__init__(f"{what} {remedy[0].upper()}{remedy[1:]}.")
        self.what, self.remedy, self.partial = what, remedy, partial


_SESSION_RECORDS = (sr.REGISTER_FILE, "assembly.json")      # the files that make a folder a listed session: removed last


def _cannot_be_removed(folder: Path, logs: list[Path]) -> Path | None:
    """The first folder that would stop the removal of the session folder `folder` or of its log files, else None. Looked for BEFORE anything is removed. It reads the
    rights of the folders (on Windows also the read-only mark of the files); a file that another program holds open cannot be seen here."""
    change = os.R_OK | os.W_OK | os.X_OK
    for log in logs:
        if log.exists() and not os.access(log.parent, os.W_OK | os.X_OK):
            return log.parent
    if not folder.exists():
        return None
    if not os.access(folder.parent, os.W_OK | os.X_OK):
        return folder.parent
    todo = [folder]
    while todo:
        current = todo.pop()
        if not os.access(current, change):
            return current
        with os.scandir(current) as entries:
            for entry in entries:
                if entry.is_dir(follow_symlinks=False) and not is_any_link(entry.path):
                    todo.append(Path(entry.path))
                elif os.name == "nt" and not os.access(entry.path, os.W_OK):
                    return current
    return None


def session_data_refusal(register: dict, current_files: dict | None, *, uploads: Uploads) -> str | None:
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
        [upload_way(problem["tables"], uploads, every="upload the same data files again (the files must be identical to the ones of the session), then restore the session",
                    none=ASK_FOR_UPLOAD, some="upload the same files again in the Data Import panel for {offered}, and for {others} " + ASK_FOR_UPLOAD + ", then restore the session"),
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


def steps_hash_of_save(save: dict | None) -> str:
    """THE checksum of the audit steps of a save (D-1330, D-1325): `utils.table_keys.audit_steps_hash` of the steps and the Reshuffle seed pins as the save stores them; the checksum of no
    steps when there is no save. The duplicate rule of the import and the session list ask it, and no other place spells the rule."""
    save = save or {}
    return audit_steps_hash(save.get("audit_pipeline") or [], save.get("plot_overrides") or {})


def steps_hash_refusal(register: dict, save: dict, action: str = "restored") -> str | None:
    """The plain line that refuses a SAVE whose audit steps do not match their recorded hash, or None (D-1296).

    The hash is recomputed with the one function `utils.table_keys.audit_steps_hash` from the steps and the Reshuffle seed pins as the file stores them (D-1330) and compared with
    the `audit_steps_sha256` the save wrote. A save with NO hash is refused like one that does not match: no older file gets an exception. `action` is "restored" or "imported".
    The files of a session are not to be edited by hand. PROVISIONAL wording, in the form of `save_data_refusal`."""
    from utils.error_notice import notice
    name = register.get("label") or register.get("session_id") or "this session"
    stored = save.get("audit_steps_sha256") or ""
    if stored and audit_steps_hash(save.get("audit_pipeline") or [], save.get("plot_overrides") or {}) == stored:
        return None
    when = str(save.get("saved_at") or "")[:16].replace("T", " ") or "an unknown time"
    what = ("does not record a checksum of its audit steps" if not stored
            else "holds audit steps that do not match their recorded checksum (the file was changed after the app wrote it)")
    consequence, remedy = {
        "restored": ("no audit step of it was put into this view",
                     "do not edit the files of a session by hand; delete this save file (or the whole session), or restore from a copy of the session folder"),
        "imported": ("nothing was written: the session is not in this app",
                     "do not edit the files of a session by hand; make the zip again with the app that made it"),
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
            "restored": ("nothing of it was put into this view", f"delete the session in the session panel {WHERE_NO_SESSION_PANEL} and start a new one (sessions are not converted)"),
            "imported": ("nothing was written: the session is not in this app", "export the session again from this version, or start a new session here (sessions are not converted)"),
            "opened": ("HOME runs nothing for it", f"delete the session in the session panel {WHERE_NO_SESSION_PANEL} and start a new one (sessions are not converted)"),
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
        "restored": ("nothing of it was put into this view", f"delete the session in the session panel {WHERE_NO_SESSION_PANEL} and start a new one (sessions of another version are not converted)"),
        "imported": ("nothing was written: the session is not in this app", "export the session again from an app of the same version, or start a new session here (sessions of another version are not converted)"),
        "opened": ("HOME runs nothing for it", f"delete the session in the session panel {WHERE_NO_SESSION_PANEL} and start a new one (sessions of another version are not converted)"),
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
        f"The data file(s) of this template were changed since the session {session_record['label']} (made {session_record['created'] or 'earlier'}) was saved: {shown}. "
        "This data is opened as another session; the earlier session and its audit steps are as they were, and its steps are not applied to this data",
        ["to work on the earlier data again, put the original file back and choose the template again: the earlier session is found again",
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


def not_a_mapping_line(where: str, data) -> str:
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


class SessionGone(Exception):
    """The session is no longer on disk (deleted in another tab, another copy of the app or by hand): there is nothing to export."""


def deleted_in(user_data, session_id: str) -> bool:
    """True when the session `session_id` of the user folder `user_data` was deleted (D-0982). For a writer of a session's logs that has no SessionManager."""
    return sr.is_deleted(app_folder(user_data, "sessions"), session_id)


def away_in(user_data) -> str | None:
    """The line for the user when the sessions folder of the user folder `user_data` cannot be reached, else None. For a writer of a session's logs that has no SessionManager."""
    return sr.folder_away_words(app_folder(user_data, "sessions"))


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
        self.write_error: OSError | None = None
        self.writable = self._probe_writable()
        self.skipped_registers: list = []
        self._seen: dict[str, tuple] = {}      # item 665: per session, what THIS page holds of it (`session_register.change_token`); the app makes one manager per page
        self._unloaded: set[str] = set()       # sessions this page never put into the view (no Restore, no save of its own)
        self._replaced: set[str] = set()       # sessions this page replaced by an import of its own and has not loaded since
        self.no_lock = False                   # the file system gave no lock at a save
        self.no_lock_told = False              # said once to the person

    def loaded(self, register: dict) -> None:
        """This page holds the session as `register` says it (a Restore put its steps and metadata in the view)."""
        self._seen[register["session_id"]] = sr.change_token(register)
        self._unloaded.discard(register["session_id"])
        self._replaced.discard(register["session_id"])

    def not_loaded(self, session_id: str) -> tuple[int, int]:
        """(saved steps, pinned figures) of the newest save of a session that this page never put into its view; (0, 0) when the page has loaded it, or there is none. A page opened later,
        or reloaded, holds neither: its save would hide both (a pinned seed is a recorded choice that changes a figure, D-0341)."""
        if session_id not in self._unloaded:
            return 0, 0
        try:
            saves = self.list_t3_ghosts(session_id)
        except Exception:      # noqa: BLE001 - not a question to ask: the write reads the record again and reports it
            return 0, 0
        if not saves:
            return 0, 0
        pins = sum(1 for override in saves[0]["plot_overrides"].values() if (override or {}).get("random_state") is not None)
        return len({node.get("id") for node in saves[0]["audit_pipeline"]}), pins

    def replaced_by_own_import(self, session_id: str) -> bool:
        return session_id in self._replaced

    def deleted(self, session_id: str) -> bool:
        return sr.is_deleted(self.root, session_id)

    def folder_away(self) -> str | None:
        return sr.folder_away_words(self.root)

    def changed_elsewhere(self, session_id: str) -> bool:
        """True when the session on disk holds another newest save or other metadata than this page holds: somebody else wrote it. False for a session this page never loaded,
        and for one that is gone or unreadable (the write then says what is wrong)."""
        held = self._seen.get(session_id)
        if held is None:
            return False
        try:
            register = sr.read_register(self.root / session_id)
        except Exception:      # noqa: BLE001 - not a change to tell: the write reads the record again and reports it
            return False
        return register is not None and sr.change_token(register) != held

    def _refuse_changed(self, session_id: str) -> None:
        if self.changed_elsewhere(session_id):
            raise sr.SessionChangedElsewhere(f"The session {session_id} was changed somewhere else since this page loaded it.")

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
        except OSError as error:
            self.write_error = error      # kept for the warning: the real cause, never a guess (D-1553)
            return False

    def start_warning(self) -> str | None:
        """The one warning to show at session start: the text when saving is off, else None."""
        return None if self.writable else self.not_writable_text()

    def not_writable_text(self) -> str:
        """PROVISIONAL wording (the owner reads it): the one plain warning shown when sessions cannot be saved."""
        from app.shared.write_failure import reason_words
        reason = f" ({reason_words(self.write_error)[0]})" if self.write_error is not None else ""
        return (f"The user folder cannot be written ({self.root.parent}){reason}: sessions cannot be saved in this "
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
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise sr.SessionFileRefused(f"a file of the session is damaged: {label} ({path.name}) cannot be read") from exc      # PROVISIONAL words
        if not isinstance(data, dict):
            raise sr.SessionFileRefused(not_a_mapping_line(f"{label} ({path.name})", data))
        problem = (session_format_problem(data, f"{label} ({path.name})")
                   or legacy_session_problem(data, f"{label} ({path.name})")
                   or refused_audit_step_in_ghost(data, f"{label} ({path.name})"))
        if problem:
            raise LegacySessionError(problem)
        return data

    # ------------------------------------------------------------------
    # The register of a session (S1, `.claude/design/session_register.md`)
    # ------------------------------------------------------------------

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

    def steps_hash_of_session(self, register: dict) -> str:
        """The checksum of the audit steps of a stored session's newest save (`steps_hash_of_save`); an unreadable session gets a unique value (it equals no other session)."""
        try:
            saves = self.list_t3_ghosts(str(register.get("session_id")))
        except Exception:      # noqa: BLE001 - a stored session whose saves cannot be read is not a duplicate of anything
            return "unreadable:" + uuid.uuid4().hex
        return steps_hash_of_save(saves[0] if saves else None)

    def _refuse_several(self, recipe_id: str, found: list) -> None:
        """D-1339 (it changes D-1325 and D-0999 in part): with more than one stored session on this recipe, template content and data, the app opens none of them by itself (D-1057, D-1058):
        `DuplicateSessions` with the line that says to continue one from the list. Identical sessions (the same audit steps too) are no refusal to run and nobody is asked to delete one:
        they are both listed, the line SAYS which are identical, and the user picks (PROVISIONAL words)."""
        if len(found) < 2:
            return
        # two sessions of one template on one data can have the same label and the same day: each is named by its label, its id and the moment it was made, to the second
        def name(r: dict) -> str:
            return f"\"{r.get('label') or r['session_id']}\" (session id {r['session_id']}, made {str(r.get('created_at') or 'at an unknown time')[:19].replace('T', ' ')})"
        identical = identical_words([{"session_id": r["session_id"], "label": r.get("label"), "data_analysis_recipe_id": recipe_id,      # every one of `found` is on the same data
                                      "main_data_hash": "found", "steps_hash": self.steps_hash_of_session(r)} for r in found])
        raise DuplicateSessions(f"Several sessions of the template {recipe_id} on this data are stored: {'; '.join(name(r) for r in found)}.{' ' if identical else ''}{identical} The app does not choose between them. "
                                "Continue the one you want from the list of sessions (Session panel; where this app has none, ask the person who runs it).", identical)

    def find_session(self, recipe_id: str, files: dict, content_sha256: str | None = None, prefer: str | None = None, *, only_prefer: bool = False) -> dict | None:
        """READ ONLY: the register of this template on this exact set of main data files (D-0999), or None. With `content_sha256` (D-1062) the register must also hold a copy of the template
        with that content: a changed template on the same data is another session. With more than one stored, `prefer` (the id of the session the view is on) is the one found while it
        is one of them (a restored session stays the open one, D-1339); without it `DuplicateSessions` is raised (an error state, told plainly, never a choice made in silence). The opener of a session's copy asks it before anything is written (`recipe_copy.CopyOpener`)."""
        if not self.writable:
            return None
        found = sr.find_registers(self.root, recipe_id, sr.main_data_hash_of(files), content_sha256=content_sha256)
        for r in found:
            if prefer and r.get("session_id") == prefer:
                return r
        if only_prefer:      # item 633: a new session was asked for, so no other session on these data counts
            return None
        self._refuse_several(recipe_id, found)
        return found[0] if found else None

    def version_refusal_of(self, register: dict) -> str | None:
        """W8: the plain line that refuses to open a stored session made with another app, polars or plotnine version (judged on its newest save, as at a Restore), or None."""
        try:
            saves, _ = self.scan_t3_ghosts(register["session_id"])
        except LegacySessionError:
            saves = []
        return session_version_refusal(register, saves[0] if saves else None, "opened")

    def ensure_register(self, recipe_id: str, files: dict, *, copy=None, prefer: str | None = None, recipe_name: str | None = None,
                        source: str | None = None, intake: dict | None = None, new: bool = False) -> dict | None:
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

        Item 633: with `new` (the user asked for a new session) only `prefer` can be found again; any other session on the same data is left as it is and a register is made.
        `self.earlier_on_same_data` then says how many sessions of this template content already held these data.
        """
        self.created_register, self.found_on_disk, self.earlier_on_same_data = False, None, 0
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
            if new:
                self.earlier_on_same_data = len(found)
            else:
                self._refuse_several(recipe_id, found)      # more than one: told plainly, never a choice made in silence (D-0999; D-1325: other audit steps are kept apart)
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
                    record = rc.keep(folder, rc.FlatCopy(recipe_id=copy.recipe_id, text=copy.text, guide=getattr(copy, "guide", None), comments_problem=getattr(copy, "comments_problem", "")), timestamps.now_iso(), getattr(copy, "label", None))
                held = session_data.take_into_session(folder, intake, files)
                register = sr.new_register(recipe_id, (record or {}).get("sha256", ""), files, session_id=session_id, recipe_name=recipe_name, source=source, intake=held,
                                           recipe_copy=record, taken_labels=sr.labels_under(self.root))      # D-1709: the label is made different from every session's that exists
                written = sr.write_register(folder, register)
            except BaseException:
                shutil.rmtree(folder, ignore_errors=True)
                raise
            self.created_register = True
            self.loaded(written)
            self._look_for_changed_files(written, prefer, source, intake, files)
            return written

        if register["session_id"] not in self._seen:      # item 665: the first look of this page; later ones keep what it holds
            self._seen[register["session_id"]] = sr.change_token(register)
            self._unloaded.add(register["session_id"])

        held = session_data.take_into_session(self.folder_of(register["session_id"]), intake, files)      # W4a: an upload of this session is copied into its own folder

        def change(reg: dict) -> bool:
            metadata_changed = sr.note_metadata(reg, files, source=source, intake=held)
            kept = bool(sr.note_stored(reg, held))      # S5: the same bytes uploaded again: from now on the session reads its own copy
            return metadata_changed or kept
        version_before = register.get("current_metadata_version")
        events_before = len(register.get("events") or [])
        if change(json.loads(json.dumps(register))):
            with sr.save_lock(self.root):
                self._refuse_changed(register["session_id"])      # a page that holds older metadata does not write them back
                register, _ = sr.update_register(self.root / register["session_id"], change)
                self._seen[register["session_id"]] = sr.change_token(register)      # the metadata is this page's; the saved steps are not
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
        plot_overrides: dict | None = None,
        notification_log: list | None = None,
        *,
        recipe_sha256: str = "",
        from_reshuffle: bool = False,
    ) -> Path:
        """Raises `session_register.SessionChangedElsewhere`, writing nothing, when the session was changed somewhere else since this page loaded it (item 665).

        Write a timestamped save of the audit steps, `audits/<audit id>/audit_<time>.json`, into the session, in the ACTIVE audit of its register.

        The destination is the register id and the audit id, never a hash: no recipe or data key can send steps to another session (S1, M721 point 1). The audit is started when the session
        has none (it carries `audit_of`, the link to its original session, and the main data hash and metadata version it is made on, M727). The steps are ONE flat list `audit_pipeline` in
        the order they were added, each with its `place` (FLOW-3, D-0665); the file name `audit_<time>.json` is the name of the kind of file (D-0823; a file of the older name `t3_<time>.json` is not read). A session with no register cannot be saved into
        (FileNotFoundError): the record is made when the recipe and its data are loaded.

        `from_reshuffle` (D-1337): the save is the one a Reshuffle (or the removal of a pin) makes. It is marked `from_reshuffle` in the file, and when the newest save of the active audit is
        marked too, the new save REPLACES it (the file and its line in the register): repeated clicks do not pile up saved versions, the last arrangement and its seed stay saved. A save of
        a step, or a save that is not marked, is never replaced.
        """
        if not self.writable:
            return None
        with sr.save_lock(self.root) as locked:
            self.no_lock = self.no_lock or not locked
            folder = self.root / session_id
            register = sr.read_register(folder, f"Session {session_id}")
            if register is None:
                raise FileNotFoundError(f"The session {session_id} has no record ({sr.REGISTER_FILE}), so the audit steps cannot be saved into it.")
            self._refuse_changed(session_id)      # item 665: never over what another tab or app wrote
            if any(self.not_loaded(session_id)):
                raise sr.SessionChangedElsewhere(f"The session {session_id} holds saved steps or pinned seeds that this page has not loaded.")
            replaced = self._newest_reshuffle_save(folder, register) if from_reshuffle else None
            steps = normalise_audit_steps(audit_steps or [])
            refuse_trial_steps(steps)      # trial slice T0: a tried step is never saved
            ts = now_timestamp()
            _overrides = plot_overrides or {}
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
                "plot_overrides": _overrides,
                "notification_log": notification_log or [],
                # REPRO-RESTORE-HASH-1 (ADR-097 decision 3/§6d, D-1330): a fingerprint of this save's own audit content, by the one function `utils.table_keys.audit_steps_hash`
                # that export and restore call too, so a save, an export and a restore of the same session agree.
                "audit_steps_sha256": audit_steps_hash(steps, _overrides),
            }
            if from_reshuffle:
                ghost["from_reshuffle"] = True      # optional field (D-1337): the format number does not change; no reader or hash looks at it
            path = folder / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(ghost, indent=2), encoding="utf-8")

            def change(reg: dict) -> None:
                current = sr.current_audit(reg) or sr.start_audit(reg)
                if current["id"] != audit_id:
                    raise sr.StaleRegister(f"The active audit of the session {session_id} changed while it was saved.")
                if replaced and replaced != rel and replaced in current["saves"]:
                    current["saves"].remove(replaced)
                if rel not in current["saves"]:
                    current["saves"].append(rel)
            try:
                written, _ = sr.update_register(folder, change)
            except BaseException:
                with contextlib.suppress(OSError):      # the error of the save is the one the user reads, not the error of this removal
                    path.unlink(missing_ok=True)      # a save that the register does not name is not left behind
                raise
            self.loaded(written)
            if replaced and replaced != rel:
                # The new save is written and named: a file that cannot be removed is no failed save. Unnamed, it sorts before every named save (`sr.save_order`), so it is never restored as the newest.
                with contextlib.suppress(OSError):
                    (folder / replaced).unlink(missing_ok=True)      # the register no longer names it
            return path

    @staticmethod
    def _newest_reshuffle_save(folder: Path, register: dict) -> str | None:
        """The register line of the newest save of the active audit when that save is marked `from_reshuffle`, else None (an unreadable file is not replaced)."""
        audit = sr.current_audit(register)
        saves = list((audit or {}).get("saves") or [])
        if not saves:
            return None
        try:
            return saves[-1] if json.loads((folder / saves[-1]).read_text(encoding="utf-8")).get("from_reshuffle") is True else None
        except (OSError, ValueError, AttributeError):
            return None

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
        order = sr.save_order(audit)
        for f in sorted(d.glob("audit_*.json"), key=lambda f: order(f.name), reverse=True):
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
                "plot_overrides": data.get("plot_overrides", {}),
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
                    "last_changed_at": sr.last_change(register, latest_t3)[0],
                    "last_changed_by": sr.last_change(register, latest_t3)[1],
                    "steps_hash": steps_hash_of_save(t3_ghosts[0] if t3_ghosts else None),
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
        and the audit log of the session beside its files (D-0983, D-1318). Returns `{member name: sha256}` (`session_part.write_session_part`).

        Raises `SessionGone`, writing nothing, when the session has no record: it was deleted, and an export never makes its folder again. Raises `sr.SessionsFolderAway`
        when the sessions folder itself cannot be reached."""
        from app.modules.audit_log import log_path as audit_log_path
        from app.modules.session_part import write_session_part
        folder = self.root / session_id
        away = self.folder_away()
        if away:
            raise sr.SessionsFolderAway(away)
        if self.deleted(session_id):
            raise SessionGone(f"The session {session_id} has no record ({sr.REGISTER_FILE}).")
        return write_session_part(zf, folder, session_id, prefix=prefix,
                                  id_log=id_log_path(app_folder(self.location_4, "id_logs"), session_id),
                                  audit_log=audit_log_path(app_folder(self.location_4, "audit_logs"), session_id))

    def export_session_zip(self, session_id: str) -> bytes:
        """Zip {session_id}/ into in-memory bytes for download: the same session part as the export bundle (one writer, D-1317)."""
        if not self.writable:
            raise SessionsNotWritable(self.not_writable_text())
        import io
        buf = io.BytesIO()
        with ZipWriter(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            self.write_session_part(zf, session_id)
        return buf.getvalue()

    # ------------------------------------------------------------------
    # 22-A-13: Import a zip (a session zip or an export bundle): ONE reader, `app/modules/session_import.py` (ES-3, D-1317)
    # ------------------------------------------------------------------

    def import_session_zip(self, zip_bytes: bytes, *, limits: "SessionImportLimits | None" = None, on_exists: str | None = None, expect: str | None = None) -> str:
        """Unpack the session part of a zip into SPARMVET-VIZ_APP/sessions/ and return the key it is stored under. Both import buttons call this, each with its own `expect` ("bundle" or "session",
        D-1342); every check runs before anything is written (`session_import.import_zip`)."""
        from app.modules.session_import import import_zip
        session_id = import_zip(self, zip_bytes, limits=limits, on_exists=on_exists, expect=expect)
        if on_exists == "replace" and session_id in self._seen:
            self._replaced.add(session_id)
        return session_id

    def registers_equal_to(self, zipped: dict) -> list[dict]:
        """D-0743, D-1062: the stored registers with the same recipe and the same main data (and the same template content) as the register of an imported zip, the one touched last first.
        A zip with no recorded recipe, data or content equals none. D-1325: the caller also compares the audit steps."""
        recipe_id = zipped.get("data_analysis_recipe_id")
        data_hash = (zipped.get("main_data") or {}).get("data_hash")
        if not recipe_id or not data_hash:
            return []
        return sr.find_registers(self.root, recipe_id, data_hash, content_sha256=sr.copy_content_of(zipped) or "")      # D-1062: the same template content too; a zip with no recorded content equals none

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
        the folder held. The user's own files are never touched.

        All or nothing as far as it can be known: a folder that cannot be changed refuses the deletion before anything is removed (PermissionError, naming it). The register
        is removed last, so that a removal that fails midway leaves a session that is still listed and can be deleted again."""
        if not self.writable:
            return None
        d = self._folder_to_delete(session_id)
        if is_any_link(d):
            raise SessionDeleteFailed(f"The folder {d} is a link to another folder, so nothing of the session was deleted: the app does not delete through a link.",
                                      "put the session folder itself in place of the link and delete the session again")
        contents = self.session_contents([session_id])
        from app.modules.audit_log import delete_for_session, log_path      # D-0683: the audit log goes with its session
        audit_logs = app_folder(self.location_4, "audit_logs")
        idl = id_log_path(app_folder(self.location_4, "id_logs"), session_id)      # D-0982: the id log goes with its session; exports made before keep their copy
        blocked = _cannot_be_removed(d, [log_path(audit_logs, session_id), idl])
        if blocked is not None:
            raise SessionDeleteFailed(f"The folder {blocked.resolve()} cannot be changed, so nothing of the session was deleted.",
                                      "check that the folder can be written and delete the session again")
        before = [p for p in (log_path(audit_logs, session_id), idl) if p.exists()]
        for here, folders, files in os.walk(d):      # a link is listed, never entered (`os.walk` does not follow a symbolic link; a junction is pruned below)
            before += [Path(here) / name for name in folders + files]
            folders[:] = [name for name in folders if not is_any_link(Path(here) / name)]
        try:
            if d.exists():
                for child in d.iterdir():
                    if child.name in _SESSION_RECORDS:
                        continue
                    if child.is_dir() and not is_any_link(child):
                        shutil.rmtree(child)
                    else:
                        child.unlink()      # a file, or a link: the link goes, what it points to is never touched
            delete_for_session(audit_logs, session_id)
            idl.unlink(missing_ok=True)
            if d.exists():
                shutil.rmtree(d)      # only the register is left
        except OSError as exc:
            listed = any((d / name).exists() for name in _SESSION_RECORDS)
            raise SessionDeleteFailed(f"Not everything could be removed ({exc}); a part of the session's files may already be removed, and the session is "
                                      f"{'still' if listed else 'no longer'} in the list.",
                                      "close the program that uses the file and delete it again" if listed else f"remove the folder {d} by hand if it is left",
                                      partial=any(not os.path.lexists(p) for p in before)) from exc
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
        A session that cannot be deleted does not stop the others; then `SessionDeleteError` names those that stayed.
        Returns the number of sessions deleted."""
        if not self.writable:
            return 0
        keys = [s["session_id"] for s in self.list_all_sessions()]
        deleted: list[str] = []
        failed: list[tuple[str, BaseException]] = []
        for sk in keys:
            try:
                self.delete_session(sk)      # W4a: each deletion removes the session's folder with its copies (D-1034)
            except Exception as exc:
                failed.append((sk, exc))
                continue
            deleted.append(sk)
        if failed:
            raise SessionDeleteError(deleted, failed)
        return len(deleted)

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def get_session_label(self, session_id: str) -> str:
        """Return the session's label, or ''. The label lives in the register (REPRO-SESSION-LABELS-1, #50): it exists before any save."""
        register = self.read_register(session_id)
        return (register or {}).get("label", "") or ""

    def set_session_label(self, session_id: str, label: str) -> str | None:
        """Set the session's label in its register (works before any save) and return the label that was stored: a label that another session of the sessions folder has gets " (2)", " (3)" (D-1764). None when nothing is written (a register of another format number is not written to)."""
        if not self.writable:
            return None
        if not (self.root / session_id / sr.REGISTER_FILE).exists():
            return None
        saved = sr.unique_label(label, sr.labels_under(self.root, skip=session_id))
        sr.update_register(self.root / session_id, lambda reg: reg.__setitem__("label", saved))
        return saved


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
    """More than one stored session holds the same recipe and the same main data (an imported copy kept beside the original): the app does not choose between them.
    `identical` is the sentence that names the ones among them that are identical (`identical_words`), "" when none are."""

    def __init__(self, message: str, identical: str = ""):
        super().__init__(message)
        self.identical = identical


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
        self.text = (f"The zip was refused and nothing was written: you already have a session for this template on this data with the same audit steps: "
                     f"\"{stored.get('label') or stored.get('session_id')}\" (data: {data}). "
                     f"Use that session, or delete it in the Session panel {WHERE_NO_SESSION_PANEL} and import the zip again.")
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


def zip_too_large_words(size: int, limits: SessionImportLimits, what: str) -> str:
    """The line for a zip file of `size` bytes above the zip limit; also said by the handler, which asks the size before it reads the file."""
    return (f"The file is {_human_bytes(size)} and the limit for an imported {what} zip is "
            f"{_human_bytes(limits.max_zip_bytes)}. The limit is set by {limits.where}.")


def check_zip_limits(zip_bytes: bytes, infos, limits: SessionImportLimits, what: str) -> None:
    """Raise SessionImportRefused when the zip file or its declared unpacked size is over the limits (D-0972, D-0973); `what` names the kind of zip."""
    problem = zip_check.size_problem(len(zip_bytes), infos, max_zip_bytes=limits.max_zip_bytes, max_unpacked_bytes=limits.max_unpacked_bytes)
    if problem == zip_check.ZIP_TOO_LARGE:
        raise SessionImportRefused(zip_too_large_words(len(zip_bytes), limits, what))
    if problem == zip_check.UNPACKED_TOO_LARGE:
        declared = sum(i.file_size for i in infos)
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


KEY_CHARS = re.compile(r"[A-Za-z0-9_:]+")


def session_input_id_part(session_id: str) -> str:
    """The part of a Shiny input id that stands for a session key (letters, digits, underscore only).

    WHY: Shiny refuses any other character in an id, and one refused id breaks the whole Session panel.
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


def identical_sessions(sessions) -> dict[str, list[str]]:
    """For each listed session that is identical to another listed one (the same template on the same main data AND the same audit steps, D-1339), the ids of the others. Identical sessions
    are all kept and listed; the list says so and the user picks which to continue. `sessions` are the entries of `list_all_sessions`; a refused session (`legacy_problem`) or one with no
    recorded data takes no part."""
    groups: dict[tuple, list[str]] = {}
    for s in sessions:
        if s.get("legacy_problem") or not s.get("main_data_hash"):
            continue
        groups.setdefault((s.get("data_analysis_recipe_id"), s.get("main_data_hash"), s.get("steps_hash")), []).append(s["session_id"])      # D-1325: the same audit steps too
    return {sid: [o for o in ids if o != sid] for ids in groups.values() if len(ids) > 1 for sid in ids}


# What two identical sessions share, in the words of every place that says it: the cards of both lists and `identical_words` (PROVISIONAL words)
SAME_WHAT = "same recipe, data and audit steps"


def identical_words(sessions) -> str:
    """D-1339: the sentence that names the sessions of `sessions` that are identical (`identical_sessions`), group by group, "" when none are: said where the user is asked to pick
    (the alert of HOME) and in the line of the session panel. A session is named as the list shows it, by its label (its id when it has none); a label that two of them have gets the id too."""
    names = {s["session_id"]: (s.get("label") or "").strip() or s["session_id"] for s in sessions}
    shown = list(names.values())
    names = {sid: f"{name} (id {sid})" if shown.count(name) > 1 else name for sid, name in names.items()}
    groups = {frozenset((sid, *others)): [sid, *others] for sid, others in identical_sessions(sessions).items()}
    said = "; ".join(" and ".join(names[sid] for sid in sorted(group, key=list(names).index)) for group in groups.values())
    return f"Identical ({SAME_WHAT}): {said}." if said else ""


def shown_name(text: str, limit: int = 60) -> str:
    """A name shortened for a message (a hostile zip may hold a very long one)."""
    return text if len(text) <= limit else text[:limit] + "... (shortened)"


def mark_as_imported_copy(folder: Path, new_id: str, original_id: str) -> None:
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


def now_timestamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")


def _file_sha256(path: str | Path) -> str:
    p = Path(path)
    if not p.exists():
        return f"MISSING"
    return hashlib.sha256(p.read_bytes()).hexdigest()
