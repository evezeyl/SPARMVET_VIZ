"""The session part of a zip: ONE writer for the export bundle and the session zip of Session panel (EXPORT-AS-SESSION, slice ES-2).

What the HOME user gets: the export bundle always holds the session as it is on disk (`session/<session id>/`), and the session zip of Session panel holds the same files
under `<session id>/`: one layout (D-1317). The folder goes in byte for byte (the register, the copy of the original recipe, the data copies, every save of the audit steps);
the two logs of the session (the id log and the audit log, D-1318) are copied in beside them. Nothing inside the session folder is written at export (D-1292, C1).

When no session was saved, the export builds a session folder in a temporary place at export time and removes it afterwards (D-1321): `build_temporary_session`.

The steps check of C4 (D-1324): `steps_check` compares the steps the view shows with the newest save of its session.

Pure of Shiny. PROVISIONAL (the builder's words): every sentence of the refusal.

# @deps
# provides: function:write_session_part, function:session_part_members, function:build_temporary_session, function:run_record_of_session, function:steps_check, constant:SESSION_PART_DIR
# consumes: app/modules/session_manager.py (SessionManager, files_now, data_source_of, normalise_audit_steps), app/modules/session_register.py (source words), app/modules/session_data.py (session_intake), app/modules/recipe_copy.py (import_template), libs/utils/src/utils/table_keys.py (audit_steps_hash: D-1330, the one hash)
# consumed_by: app/modules/session_manager.py, app/handlers/export_handlers.py, app/tests/test_session_part_writer.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-108, .claude/design/studies/export_as_session_2026-12/DESIGN.md, .claude/knowledge/decision_ledger.md (D-1292, D-1315, D-1317, D-1318, D-1321, D-1324, D-1330)
# @end_deps
"""
from __future__ import annotations

import hashlib
import os
import zipfile
from pathlib import Path
from typing import Any, Mapping

from app.modules.import_switch import WHERE_NO_SESSION_PANEL
from app.modules.session_register import SessionFileRefused
from utils.error_notice import notice
from utils.links import files_below, is_any_link
from utils.table_keys import audit_steps_hash

SESSION_PART_DIR = "session"      # the folder of the bundle that holds `<session id>/`


def session_part_members(folder: Path, session_id: str, *, id_log: Path | None = None, audit_log: Path | None = None) -> list[tuple[Path, str]]:
    """`(file on disk, name below the prefix)` for every file of the session part, in a fixed order: every file of the session folder as `<session id>/<path inside the folder>`, then the
    id log and the audit log as `<session id>/<their own file name>` when they exist. A log whose name is already a file of the folder is not added a second time."""
    folder = Path(folder)
    members: list[tuple[Path, str]] = []
    taken: set[str] = set()
    for here, folders, _files in os.walk(folder):      # `files_below` does not enter a linked folder, so it would be left out without a word
        for linked in [Path(here) / name for name in folders if is_any_link(Path(here) / name)]:
            if not linked.resolve().is_relative_to(folder.resolve()):
                raise SessionFileRefused(f"{linked.relative_to(folder).as_posix()} in the session folder is a link to a folder outside the session folder, so no zip was made: the app does "
                                 "not copy a file from outside a session. Put the folder itself in place of the link.")      # PROVISIONAL words
            folders.remove(Path(linked).name)
    for path in files_below(folder):
        if is_any_link(path) and not path.resolve().is_relative_to(folder.resolve()):
            raise SessionFileRefused(f"{path.relative_to(folder).as_posix()} in the session folder is a link to a file outside the session folder, so no zip was made: the app does not copy "
                             "a file from outside a session. Put the file itself in place of the link.")      # PROVISIONAL words
        name = f"{session_id}/{path.relative_to(folder).as_posix()}"
        members.append((path, name))
        taken.add(name)
    for log in (id_log, audit_log):
        if log is not None and Path(log).is_file():
            name = f"{session_id}/{Path(log).name}"
            if name not in taken:
                members.append((Path(log), name))
                taken.add(name)
    return members


def write_session_part(zf: zipfile.ZipFile, folder: Path, session_id: str, *, id_log: Path | None = None, audit_log: Path | None = None, prefix: str = "") -> dict[str, str]:
    """THE writer of the session part of a zip (the export bundle: `prefix` = `<bundle>/session/`; the session zip: no prefix). Returns `{member name: sha256 of its bytes}`
    for every member written, so that the caller can record the fingerprints."""
    written: dict[str, str] = {}
    for path, name in session_part_members(folder, session_id, id_log=id_log, audit_log=audit_log):
        data = path.read_bytes()
        zf.writestr(f"{prefix}{name}", data)
        written[f"{prefix}{name}"] = hashlib.sha256(data).hexdigest()
    return written


def run_record_of_session(register: Mapping[str, Any]) -> dict:
    """The two values of a register that the run record of an export holds and an import compares with its session part: the recipe copy and the main data. One function for the saved
    session and for the session built at export, so that the record cannot name other values than the register in the bundle holds."""
    return {"recipe_sha256": register.get("data_analysis_recipe_sha256"), "main_data_hash": (register.get("main_data") or {}).get("data_hash")}


def _steps_of_save(save: Mapping[str, Any]) -> str:
    return audit_steps_hash(save.get("audit_pipeline") or [], save.get("plot_overrides") or {})


def steps_check(session_manager, session_id: str, view_steps: list, view_overrides: Mapping[str, Any] | None) -> tuple[str, str]:
    """C4 (D-1324): is the session the view is on a session the export can copy as it is?

    `view_steps` and `view_overrides` are the audit steps and the Reshuffle pins the view shows (the steps as `normalise_audit_steps` gives them, the hash is D-1330's).
    Returns `("real", "")` when the session's newest save holds exactly these steps (or the session holds no save and the view has none): the bundle copies the session folder;
    `("temporary", "")` when there is no session, or the session holds no save while the view has steps (nothing was saved, D-1321): the bundle gets a session built at export;
    `("refused", text)` when the session has a save and its newest save differs from what the view shows: nothing is exported (text for EXPORT_NOT_CREATED.txt)."""
    view_hash = audit_steps_hash(view_steps or [], dict(view_overrides or {}))
    empty_hash = audit_steps_hash([], {})
    if session_manager is None or not session_id:
        return "temporary", ""
    try:
        register = session_manager.read_register(session_id)
    except Exception:      # an unreadable register is no session to copy; the export builds one and goes on
        return "temporary", ""
    if register is None:
        return "temporary", ""
    saves = session_manager.list_t3_ghosts(session_id)
    if not saves:
        return ("real", "") if view_hash == empty_hash else ("temporary", "")
    newest = saves[0]
    if _steps_of_save(newest) == view_hash:
        return "real", ""
    when = str(newest.get("saved_at") or "")[:16].replace("T", " ") or "an unknown time"
    text = notice(
        f"The audit steps shown in this view are not the ones saved in the session (its newest save is of {when}), so nothing was exported: an export holds the session as it was saved, "
        "and a bundle made now would not give the figures on the screen again when it is imported",
        f"add or remove an audit step (each of them saves the session) or restore the session from the Session panel {WHERE_NO_SESSION_PANEL}, then export again")
    return "refused", text


def build_temporary_session(scratch: Path, orchestrator, recipe_id: str, steps: list, overrides: Mapping[str, Any] | None, recipe_sha256: str = "") -> tuple[Any, str]:
    """D-1321: a session folder made at export time inside the folder `scratch` (the caller removes `scratch` afterwards) for a view that has no saved session: the register, the copy of the
    original recipe, the copies of the data files and, when the view has audit steps, one save of them. Returns `(session manager of the scratch folder, session id)`."""
    from pathlib import Path as _P
    from app.modules import recipe_copy
    from app.modules.session_data import session_intake
    from app.modules.session_register import portable_path
    from app.modules.session_manager import SessionManager, data_source_of, files_now, normalise_audit_steps

    manager = SessionManager(_P(scratch))
    if not manager.writable:
        raise OSError(f"The temporary folder {scratch} cannot be written, so the session part of the export cannot be built.")
    files = files_now(orchestrator, recipe_id)
    source = data_source_of(orchestrator, recipe_id)
    intake = session_intake(orchestrator.session_files(recipe_id))
    for table, entry in files.items():      # a table read at its usual place has no intake entry: the copy is taken from the file read now
        if table not in intake:
            intake[table] = {"sha256": entry["sha256"], "original_name": _P(entry["path"]).name, "source": source, "original_path": portable_path(entry["path"]), "path": entry["path"]}
    run = orchestrator.recipe_run(recipe_id)
    copy = run if run is not None else recipe_copy.import_template(_P(orchestrator.recipe_file(recipe_id)), recipe_id)
    register = manager.ensure_register(recipe_id, files, copy=copy, source=source, intake=intake)
    if register is None:
        raise OSError("The temporary session could not be recorded, so the session part of the export cannot be built.")
    session_id = register["session_id"]
    if steps or overrides:
        manager.write_t3_ghost(session_id, normalise_audit_steps(list(steps or [])), dict(overrides or {}), recipe_sha256=recipe_sha256 or register.get("data_analysis_recipe_sha256", ""))
    return manager, session_id
