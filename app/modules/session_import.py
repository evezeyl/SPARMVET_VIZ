"""The ONE reader of every import (EXPORT-AS-SESSION, slice ES-3): the export bundle and the session zip of Session panel.

What the HOME user gets: each of the two import buttons (the bundle's and the session's) accepts only its own kind of zip (D-1342). The reader finds the session part of the zip (`<id>/` of a session zip,
`<bundle>/session/<id>/` of an export bundle), checks it, and stores it as a session in the app folder. It reads ONLY the session part (C6): the results of a bundle (plots, tables, report) are
outputs, they are not read; they are only cross-checked through the fingerprints that `effective_run.yaml` records. The import never opens the session: the user presses Restore (D-0950).

Every check of `.claude/design/studies/export_as_session_2026-12/DESIGN.md` section 3 (rows 1 to 12b) runs BEFORE anything is written; the first refusal stops the import, writes nothing and
is one plain line. Then it writes all or nothing: the session is unpacked into a scratch folder, the event `imported` is added to its register, the id log copy is restored (D-0983), the
audit log copy is restored under the stored key and continued with ONE record `imported` (ES-4, D-1318; its chain is checked first, row 13), the folder is moved into `sessions/`;
a failure removes everything it made. The copies of the two logs that the zip holds beside the session files are not stored in the folder.

PROVISIONAL (the builder's words): every sentence of a refusal, the fields of the event `imported`, the line the user sees after an import.

Pure of Shiny.

# @deps
# provides: function:import_zip, function:session_zip_layout, function:imported_line, class:ZipLayout
# consumes: app/modules/data_analysis_recipe_validator.py (load_config_or_problems), libs/utils/src/utils/zip_check.py (names_problem), app/modules/audit_log.py (check_chain_bytes, AuditLog, EVENT_IMPORTED: ES-4), app/modules/session_manager.py (SessionManager, the refusals and checks that Restore shares: steps_hash_refusal, session_version_refusal, save_data_refusal, check_zip_limits, SessionImportRefused), app/modules/session_part.py (SESSION_PART_DIR), libs/utils/src/utils/recipe_guide.py (guide_name, old_name_of, old_name_line), app/modules/session_register.py (REGISTER_FILE, EVENT_IMPORTED, find_registers, add_event), app/modules/session_data.py (copies_of_register, path_in), app/modules/recipe_copy.py (FlatCopy, copy_check_refusal: D-1313, copy_file_name), app/shared/gate.py (checker_problems: check 10, engine_load_problems: check 11), app/modules/name_budget.py (name_problem), app/shared/write_failure.py (WriteFailure, is_write_cause), app/modules/renamed_keys.py (legacy_session_problem, refused_audit_step_in_ghost), libs/utils/src/utils/table_keys.py (audit_steps_hash)
# consumed_by: app/modules/session_manager.py (SessionManager.import_session_zip), app/handlers/session_handlers.py, app/tests/test_session_import_one_reader.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-108, .claude/design/studies/export_as_session_2026-12/DESIGN.md (section 3), .claude/knowledge/decision_ledger.md (D-0950, D-0961, D-0971 to D-0973, D-0983, D-1290, D-1296, D-1298, D-1313, D-1317, D-1324, D-1325, D-1330)
# @end_deps
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from app.modules import app_versions as _app_versions
from app.modules import session_data
from app.modules import session_register as sr
from app.modules.app_root import app_folder
from app.modules.import_switch import NO_SESSION_PANEL, WHERE_NO_SESSION_PANEL
from app.modules.temp_folder import temporary_folder
from app.shared.write_failure import WriteFailure, is_write_cause
from app.modules.data_analysis_recipe_validator import load_config_or_problems
from app.modules.session_part import SESSION_PART_DIR
from app.modules.recipe_copy import CopyError, FlatCopy, copy_check_refusal, copy_file_name, read_kept
from app.modules.session_manager import (
    LegacySessionError, SessionIdExists, SessionsNotWritable, SessionImportLimits, SessionImportRefused, SessionManager, SessionSameRegister,
    check_zip_limits, save_data_refusal, session_input_id_part, session_version_refusal, steps_hash_refusal, steps_hash_of_save, KEY_CHARS, mark_as_imported_copy,
    shown_name, now_timestamp, not_a_mapping_line, certain_key_drop_refusals,
)
from utils import zip_check
from utils.recipe_guide import guide_name, old_name_line, old_name_not_read_line, old_name_of
from utils.links import is_any_link
from utils.strict_yaml import ShortcutError, load_no_shortcuts
from utils.id_log import log_path as id_log_path
from app.modules.audit_log import EVENT_IMPORTED, AuditLog, AuditLogError, check_chain_bytes, log_path as audit_log_path

RUN_FILE = "effective_run.yaml"
AUDIT_STEPS_FILE = "audit_steps.yaml"
_OLD_BUNDLE_FOLDER = "data_analysis_recipes_reproducibility/"      # what an export bundle of the older layout held (D-1298)
_REFUSED = "The zip was refused and nothing was written"


@dataclass(frozen=True)
class ZipLayout:
    """Where the session part of a zip is: `kind` is "session" (a session zip, the part is the zip's one folder) or "bundle" (an export bundle: `<bundle>/session/<id>/`)."""
    kind: str
    top: str            # the one top folder of the zip
    session_id: str
    prefix: str         # the member-name start of the session part: `<id>/` or `<bundle>/session/<id>/`


def session_zip_layout(names: list[str]) -> ZipLayout | None:
    """The layout of the zip from its member names, or None when it holds no session folder (rows 2 and 2b are told by the caller). Raises SessionImportRefused for a bundle that holds two."""
    bundle = re.compile(r"([^/]+)/" + SESSION_PART_DIR + r"/([^/]+)/" + re.escape(sr.REGISTER_FILE))
    found = [m for m in (bundle.fullmatch(n) for n in names) if m]
    if len(found) > 1:
        raise SessionImportRefused(f"{_REFUSED}: this zip holds {len(found)} sessions; an export or a session zip holds one.")
    if found:
        top, sid = found[0].group(1), found[0].group(2)
        return ZipLayout("bundle", top, sid, f"{top}/{SESSION_PART_DIR}/{sid}/")
    plain = re.compile(r"([^/]+)/" + re.escape(sr.REGISTER_FILE))
    found = [m for m in (plain.fullmatch(n) for n in names) if m]
    if found:      # several folders are refused by `_top_folder` (a path outside the session folder)
        return ZipLayout("session", found[0].group(1), found[0].group(1), f"{found[0].group(1)}/")
    return None


# what is wrong with a member name, in HOME's words (the check itself: `utils.zip_check`)
_NAME_WORDS = {
    zip_check.EMPTY_NAME: "an empty name",
    zip_check.ABSOLUTE: "an absolute path or a drive",
    zip_check.PARENT_PART: "a path with a '..' part that goes up",
    zip_check.BACKSLASH: "a name with a backslash",
    zip_check.TOO_LONG: "a name that is too long",
    zip_check.SAME_NAME: "a name that appears twice in the zip",
    zip_check.NULL_CHARACTER: "a name with a null character",
    zip_check.SPECIAL_FILE: "a link or a special file",
}


def _safe_names(infos: list[zipfile.ZipInfo]) -> None:
    """Row 1: every member name is safe. Nothing has been written when this runs."""
    found = zip_check.names_problem(infos)
    if found:
        info, code = found
        raise SessionImportRefused(f"{_REFUSED}: the member '{shown_name(info.filename)}' is {_NAME_WORDS[code]}. A session zip holds only plain files inside one session folder; a bundle only plain files inside one folder.")


def _top_folder(infos: list[zipfile.ZipInfo], layout: ZipLayout) -> None:
    """Row 1: the members lie inside ONE top folder (a session zip: the session folder, named with letters, digits, `_` and `:` only; a bundle: the folder of the export)."""
    bundle = layout.kind == "bundle"
    what = "A bundle" if bundle else "A session zip"
    top = None
    for info in infos:
        parts = info.filename.replace("\\", "/").split("/")
        problem = None
        if len(parts) < 2 and not info.is_dir():
            problem = "a file outside the folder of the export" if bundle else "a file outside a session folder"
        else:
            first = parts[0]
            if not first or first.startswith("."):
                problem = "a folder name that is empty or starts with a dot" if bundle else "a session folder name that is empty or starts with a dot"
            elif not bundle and not KEY_CHARS.fullmatch(first):
                problem = f"in a session folder named '{shown_name(first)}'; a session folder name may hold only letters, digits, '_' and ':'"
            elif top is None:
                top = first
            elif first != top:
                problem = f"a path outside the folder {top}" if bundle else f"a path outside the session folder {top}"
        if problem:
            holds = "only plain files inside one folder" if bundle else "only plain files inside one session folder"
            raise SessionImportRefused(f"{_REFUSED}: the member '{shown_name(info.filename)}' is {problem}. {what} holds {holds}.")


def _json_of(zf: zipfile.ZipFile, name: str) -> dict:
    try:
        data = json.loads(zf.read(name))
    except ValueError as exc:
        raise SessionImportRefused(f"{_REFUSED}: the file {shown_name(name)} is not readable JSON ({exc}).") from exc
    if not isinstance(data, dict):
        raise SessionImportRefused(f"{_REFUSED}: " + not_a_mapping_line(f"the file {shown_name(name)}", data))
    return data


def _newest(register: dict, documents: dict[str, dict], prefix: str) -> dict | None:
    """The save Restore will read: of the current audit of the register, in the register's order (`session_register.save_order`), never by the time written in the file (D-2112: a clock set
    back must neither refuse a genuine export nor hide a duplicate). None when the current audit has no save in the zip."""
    audit = sr.current_audit(register)
    if audit is None:
        return None
    folder = f"{prefix}{sr.AUDITS_DIR}/{audit.get('id')}/"
    order = sr.save_order(audit)
    names = [n for n in documents if n.startswith(folder) and n[len(folder):].startswith("audit_") and "/" not in n[len(folder):]]
    return documents[max(names, key=lambda n: order(n[len(folder):]))] if names else None


def old_bundle_refusal(reason: str, commit: str | None = None) -> str:
    """The ONE message that refuses an export bundle made by an older version of the app (D-1459, N6 point 4, IMPORT-OLD-BUNDLE-MESSAGE-1; PROVISIONAL words): the reason in one line,
    then two lines that start with "Suggestion:". The app converts nothing. `commit` is the git commit of the app that made the bundle, when its run record names one."""
    version = f" (the commit {commit})" if commit else " (its git commit is in effective_run.yaml of the bundle)"
    return (f"{_REFUSED}: {reason}\n"
            "Suggestion: ask the person responsible for the recipe (the contact in the bundle) for the updated recipe, and redo the audit steps in the app (they are in the bundle, audit_steps.yaml).\n"
            f"Suggestion: or use the version of the app that made the bundle{version}.")


def _bundle_commit(zf: zipfile.ZipFile, top: str | None) -> str | None:
    """The git commit the run record of an old bundle names, or None (the record is missing, unreadable or has none): read only to say it, never to accept the bundle."""
    if not top:
        return None
    try:
        record = load_no_shortcuts(zf.read(f"{top}/{RUN_FILE}").decode("utf-8"))
    except (KeyError, UnicodeDecodeError, yaml.YAMLError, ShortcutError):
        return None
    value = record.get("git_commit") if isinstance(record, dict) else None
    return str(value) if value and str(value) not in (_app_versions.UNKNOWN, _app_versions.NO_GIT_HISTORY) else None


def _run_record(zf: zipfile.ZipFile, layout: ZipLayout) -> tuple[dict | None, bytes]:
    """`(effective_run.yaml parsed, its bytes)` of an export bundle; `(None, b"")` for a session zip."""
    if layout.kind != "bundle":
        return None, b""
    name = f"{layout.top}/{RUN_FILE}"
    try:
        raw = zf.read(name)
    except KeyError:
        return None, b""
    try:
        record = load_no_shortcuts(raw.decode("utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError) as exc:
        raise SessionImportRefused(f"{_REFUSED}: {RUN_FILE} of this export is not readable ({exc}).") from exc
    if not isinstance(record, dict):
        raise SessionImportRefused(f"{_REFUSED}: {RUN_FILE} of this export is not a record.")
    for key in ("session_part", "session"):
        if record.get(key) is not None and not isinstance(record[key], dict):
            raise SessionImportRefused(f"{_REFUSED}: {RUN_FILE} of this export is not a record ('{key}').")
    return record, raw


def _run_mismatch_refusal(run: dict, copy_sha: str, register: dict, newest: dict | None) -> str | None:
    """Row 9 (C8, D-1324): the session folder is the one the results of the export were made from: the recipe copy, the data and the audit steps equal the run record."""
    differing = []
    part = run.get("session_part") or {}
    recorded = part if part.get("built_at_export") else (run.get("session") or {})      # a session built at export: its values are the record of the session part
    if str(recorded.get("recipe_sha256") or "") != copy_sha:
        differing.append("recipe")
    # the data leg: `data_batch_hash` of the run record is the key of the tables of the view (it needs the engine to recompute); the hash of the session's own data files is
    # `main_data_hash`, which the register holds too, so that one is compared (reported to the coordinator: the design page names "data batch hash")
    if str(recorded.get("main_data_hash") or "") != str((register.get("main_data") or {}).get("data_hash") or ""):
        differing.append("data")
    if str(run.get("audit_steps_sha256") or "") != steps_hash_of_save(newest):
        differing.append("audit steps")
    if not differing:
        return None
    return (f"{_REFUSED}: the session in this zip is not the one its results were made from ({', '.join(differing)} differs from {RUN_FILE}). "
            "Files of an export must not be edited by hand.")


def _fingerprint_refusal(zf: zipfile.ZipFile, layout: ZipLayout, run: dict) -> str | None:
    """Output fingerprints (question 223, OPEN; the recommendation (A) is built, PROVISIONAL): the fingerprints that `effective_run.yaml` recorded for `audit_steps.yaml`, for every output file
    and for every file of the session part are checked, and any mismatch refuses the import with a line that names the file. A run record with no fingerprints is refused too (D-1296: no
    exception for a file that carries none)."""
    prints = run.get("fingerprints")
    if not isinstance(prints, dict):
        return f"{_REFUSED}: {RUN_FILE} of this export records no fingerprints of its files, so the files cannot be checked. Files of an export must not be edited by hand."
    recorded = _recorded_files(prints)
    members = set(zf.namelist())
    for name in sorted(recorded):
        member = f"{layout.top}/{name}"
        if member not in members:
            return f"{_REFUSED}: the file {shown_name(name)} of this export is missing, and {RUN_FILE} records it. Files of an export must not be changed by hand."
        if hashlib.sha256(zf.read(member)).hexdigest() != recorded[name]:
            return f"{_REFUSED}: the file {shown_name(name)} of this export does not match its fingerprint in {RUN_FILE} (it was changed after the export was made). Files of an export must not be edited by hand."
    return None


def _recorded_files(prints: dict) -> dict[str, str]:
    """{file of the export, by its path below the export's folder: the fingerprint the run record holds}."""
    recorded: dict[str, str] = {}
    if prints.get("audit_steps_yaml"):
        recorded[AUDIT_STEPS_FILE] = str(prints["audit_steps_yaml"])
    for block in ("output_files", "session_files"):
        entries = prints.get(block)
        if isinstance(entries, dict):
            recorded.update({str(n): str(d) for n, d in entries.items()})
    return recorded


_NAMES_SHOWN = 3


def _file_words(names: list[str]) -> str:
    """At most three of the file names, as one line of text: a name in a zip comes from somebody else, so it is shown without its folders, with "?" for a character that is not printable, and cut."""
    bases = sorted("".join(c if c.isprintable() else "?" for c in name.rsplit("/", 1)[-1]) for name in names)
    words = ", ".join(shown_name(base) for base in bases[:_NAMES_SHOWN])
    return words if len(bases) <= _NAMES_SHOWN else f"{words} and {len(bases) - _NAMES_SHOWN} more"


def _unrecorded(layout: ZipLayout, names: list[str], run: dict | None) -> list[str]:
    """The files of a bundle that the run record holds no fingerprint of: they are not part of what was exported, so they are not read and not brought in. The register of the session is
    never left out: without it there is no session to import."""
    prints = (run or {}).get("fingerprints")
    if layout.kind != "bundle" or not isinstance(prints, dict):      # no record to judge by: a bundle without one is refused below
        return []
    recorded = {f"{layout.top}/{name}" for name in _recorded_files(prints)} | {f"{layout.top}/{RUN_FILE}", layout.prefix + sr.REGISTER_FILE}
    return [name for name in names if name not in recorded]


def _shown_findings(layout: ZipLayout, names: list[str], left_out: list[str], saves: list[dict], register: dict) -> list[str]:
    """What the import found that neither breaks the result nor changes it: one sentence each, shown after the import, never asked about (D-2112). PROVISIONAL words."""
    shown: list[str] = []
    recipe_id = str(register.get("data_analysis_recipe_id") or "")
    if recipe_id and layout.prefix + old_name_of(recipe_id) in names:      # D-1763: told, not read, not converted
        both = layout.prefix + guide_name(recipe_id) in names
        shown.append(old_name_not_read_line(recipe_id) if both else old_name_line(recipe_id))
    if layout.kind == "session" and f"{layout.prefix}{layout.session_id}.audit_log.jsonl" not in names:
        # said only when there was a history: a save holds audit steps, or the register names a save that the zip does not hold
        named = [layout.prefix + str(rel) for audit in register.get("audits") or [] for rel in audit.get("saves") or []]
        if any(save.get("audit_pipeline") for save in saves) or any(name not in names for name in named):
            shown.append("The zip holds no audit log, so the history of who did what before is not there.")
    if left_out:
        one = len(left_out) == 1
        shown.append(f"{len(left_out)} {'file' if one else 'files'} in the zip {'was' if one else 'were'} not recorded by the export and "
                     f"{'was' if one else 'were'} not brought in: {_file_words(left_out)}.")
    return shown


def _original_refusal(copy_file: Path) -> str | None:
    """Row 10 (D-1290): the recipe copy of a session is an ORIGINAL: it holds no audit id and no `info.audit_of` (an audit step lives in the saves, never in the recipe)."""
    from app.shared.gate import checker_problems
    for problem in checker_problems(copy_file, "run"):
        if "[AU05]" in problem.problem:
            return (f"{_REFUSED}: the recipe copy of this session holds audit steps written into it. A session keeps the original recipe; its audit steps are kept apart, in audits/. "
                    f"First problem: {problem.problem}")
    return None


def _gate_refusal(copy_file: Path) -> str | None:
    """Row 11: the recipe copy passes HOME's gate, the same engine load as HOME with the rule of the stored names."""
    from app.modules.name_budget import name_problem
    from app.shared.gate import engine_load_problems
    problems = engine_load_problems(copy_file, name_check=name_problem)
    if problems:
        return f"{_REFUSED}: the recipe of this session could not be loaded: " + "; ".join(str(p) for p in problems)
    return None


def _stored_duplicate(manager: SessionManager, zipped: dict, zip_steps: str) -> dict | None:
    """Rows 12 and 12b (D-1325, which refines D-0743 and D-1062): the stored register with the same recipe, the same main data (and the same copy of the template) AND the same audit steps, or None.
    A stored session that differs in its audit steps is no duplicate: both can be kept."""
    found = manager.registers_equal_to(zipped)
    for register in found:
        if manager.steps_hash_of_session(register) == zip_steps:
            return register
    return None


def imported_line(manager: SessionManager, session_id: str, *, sessions_offered: bool) -> str:
    """The line the user sees after an import (PROVISIONAL, DESIGN.md section 3): the import never opens the session."""
    register = manager.read_register(session_id) or {}
    label = register.get("label") or session_id
    recipe = register.get("recipe_name") or register.get("data_analysis_recipe_id") or "the recipe"
    way = "Find it in the Session panel and press Restore." if sessions_offered else f"It cannot be restored here. {NO_SESSION_PANEL}"
    events = [e for e in register.get("events") or [] if e.get("kind") == sr.EVENT_IMPORTED]
    shown = (events[-1].get("shown") if events else None) or []      # what this import found and only shows (D-2112)
    return " ".join([f"Imported as a session of '{recipe}' ({label}). {way}", *shown])


KIND_REFUSALS = {
    # D-1342 (PROVISIONAL words): what is said when a button gets the other kind of zip; keyed by the kind that was expected
    "bundle": f"this is a session zip, not a reproducibility bundle. Import it in the Session panel with Import session {WHERE_NO_SESSION_PANEL}.",
    "session": "this is a reproducibility bundle, not a session zip. Import it in the Reproducibility bundle panel with Import bundle.",
}


def import_zip(manager: SessionManager, zip_bytes: bytes, *, limits: SessionImportLimits | None = None, on_exists: str | None = None, expect: str | None = None) -> str:
    """Store the session of a zip (a bundle or a session zip) in `sessions/`. Returns the key it is stored under.

    A key that already exists is never written over silently: with `on_exists=None` this raises `SessionIdExists` and writes nothing; the caller asks the user and calls again with "replace"
    (the stored session is replaced) or "keep_both" (stored under `<key>_imported_<time>`, PROVISIONAL naming). A zip that is refused, or an import that fails, leaves no file behind.

    `expect` is the kind the button wants, "bundle" (Import bundle) or "session" (Import session); a zip of the other kind is refused with a line that names the right button (D-1342), before anything is
    written. The buttons of the app always pass it; None (tests, scripts) reads either kind."""
    from app.modules.renamed_keys import legacy_session_problem, refused_audit_step_in_ghost
    if not manager.writable:
        raise SessionsNotWritable(manager.not_writable_text())
    limits = limits or SessionImportLimits.default()
    if on_exists not in (None, "replace", "keep_both"):
        raise ValueError(f"on_exists must be None, 'replace' or 'keep_both', not {on_exists!r}")
    if expect not in (None, "bundle", "session"):
        raise ValueError(f"expect must be None, 'bundle' or 'session', not {expect!r}")
    # row 1: the file, then the names, then the declared unpacked size
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes), "r")
    except zipfile.BadZipFile as exc:
        check_zip_limits(zip_bytes, None, limits, "session")
        raise SessionImportRefused(f"The file is not a readable zip ({exc}).") from exc
    with zf:
        infos = zf.infolist()
        names = [i.filename for i in infos if not i.is_dir()]
        is_bundle = any(re.fullmatch(r"[^/]+/" + SESSION_PART_DIR + r"/[^/]+/" + re.escape(sr.REGISTER_FILE), n) for n in names)
        what = "bundle" if is_bundle else "session"
        check_zip_limits(zip_bytes, None, limits, what)
        _safe_names(infos)
        check_zip_limits(zip_bytes, infos, limits, what)
        # rows 2 and 2b: one session folder; an old bundle is recognised and refused, not read (D-1298)
        layout = session_zip_layout(names)
        if layout is None:
            if any(_OLD_BUNDLE_FOLDER in n for n in names):
                top = next((n.split("/")[0] for n in names if _OLD_BUNDLE_FOLDER in n), None)
                raise SessionImportRefused(old_bundle_refusal("this zip was made by an older version of the app (it holds a reproducibility recipe, not a session). It cannot be imported.", _bundle_commit(zf, top)))
            if any(n.endswith("/assembly.json") for n in names):
                raise LegacySessionError("The zip holds a session saved by an older version of the app and cannot be opened. Nothing was written.")
            if any("/audit_" in n and n.endswith(".json") for n in names):
                # A session is its register (D-0716): saves with no session.json would be stored as a folder that the list does not show, so it is refused here.
                raise SessionImportRefused(f"{_REFUSED}: it holds saves of audit steps but no session.json, the register that makes it a session.")
            raise SessionImportRefused(f"{_REFUSED}: this zip holds no session, so it cannot be imported.")
        if expect is not None and layout.kind != expect:
            raise SessionImportRefused(f"{_REFUSED}: {KIND_REFUSALS[expect]}")
        _top_folder(infos, layout)
        prefix, session_id = layout.prefix, layout.session_id
        if layout.kind == "bundle" and not KEY_CHARS.fullmatch(session_id):
            raise SessionImportRefused(f"{_REFUSED}: the session folder is named '{shown_name(session_id)}'; a session folder name may hold only letters, digits, '_' and ':'.")
        run, run_bytes = _run_record(zf, layout)
        left_out = _unrecorded(layout, names, run)
        names = [n for n in names if n not in left_out]      # nothing below reads them
        in_part = [n for n in names if n.startswith(prefix)]
        register_name = prefix + sr.REGISTER_FILE
        save_names = sorted(n for n in in_part if "/audit_" in n[len(prefix) - 1:] and n.endswith(".json"))
        # row 3: the format number of the register and of every save
        documents = {n: _json_of(zf, n) for n in [register_name] + save_names}
        origin = "bundle" if layout.kind == "bundle" else "zip"
        for name, data in documents.items():
            from app.modules.session_register import session_format_problem
            problem = (session_format_problem(data, f"Imported session file {name}")
                       or legacy_session_problem(data, f"Imported session file {name}", origin=origin)
                       or refused_audit_step_in_ghost(data, f"Imported session file {name}", origin=origin))
            if problem:
                if layout.kind == "bundle" and "older version" in problem:
                    raise LegacySessionError(old_bundle_refusal("this export was saved by an older version of the app and cannot be opened.", _bundle_commit(zf, layout.top)))
                raise LegacySessionError(problem)
        zipped = documents[register_name]
        saves = [documents[n] for n in save_names]
        newest = _newest(zipped, documents, prefix)
        # row 4 (W8, D-0961): app, polars and plotnine versions
        refusal = session_version_refusal(zipped, newest, "imported")
        if refusal:
            raise SessionImportRefused(refusal)
        # row 5: the folder is the session id in the register and in every save; no screen-id clash
        for name, data in documents.items():
            inner = data.get("session_id")
            if inner is not None and inner != session_id:
                raise SessionImportRefused(
                    f"{_REFUSED}: the session folder is named '{shown_name(session_id)}' but the session id inside {shown_name(name)} is '{shown_name(str(inner))}'. The two must be the same.")
        if manager.root.exists():
            for other in manager.root.iterdir():
                if other.name != session_id and not other.name.startswith(".") and session_input_id_part(other.name) == session_input_id_part(session_id):
                    raise SessionImportRefused(
                        f"{_REFUSED}: the session folder '{shown_name(session_id)}' would look the same on the screen as the stored session '{shown_name(other.name)}'. Rename the folder inside the zip.")
        # row 7 (D-1296): every save matches the checksum of its audit steps; a save with none is refused too
        for name, save in zip([n for n in save_names], saves):
            hash_refusal = steps_hash_refusal({"session_id": session_id}, save, "imported")
            if hash_refusal:
                raise SessionImportRefused(f"{_REFUSED} ({shown_name(name)}). {hash_refusal}")
        # row 6 (W4a, D-1034, D-0981): every copy the register names is inside the folder, present, with its recorded content
        members = set(names)
        copy_text = None
        copy_raw: dict = {}
        for copy in session_data.copies_of_register(zipped):
            try:
                session_data.path_in(Path("."), copy["copy_path"])
            except ValueError as exc:
                raise SessionImportRefused(f"{_REFUSED}: the register {shown_name(register_name)} names a copy ({copy['name']}) at a place outside the session folder ({exc}).") from exc
            member = prefix + copy["copy_path"]
            if member not in members:
                raise SessionImportRefused(
                    f"{_REFUSED}: it does not hold {copy['name']}, which the session holds in its folder. A session zip made by the app holds every file of the session folder; "
                    "make the zip again with the app that made it.")
            if hashlib.sha256(zf.read(member)).hexdigest() != copy["sha256"]:
                raise SessionImportRefused(f"{_REFUSED}: its copy of {copy['name']} is not the file the session recorded (its content changed after the zip was made).")
            if copy["what"] == "recipe":
                copy_text = zf.read(member).decode("utf-8", "replace")
                with temporary_folder() as scratch:
                    judged = Path(scratch) / copy_file_name(str(zipped.get("data_analysis_recipe_id") or session_id))
                    judged.write_bytes(zf.read(member))
                    # row 10 (D-1290), then D-1313 (the recipe check with the profile `audit`), then row 11 (HOME's gate)
                    for refusal in (_original_refusal(judged), _audit_profile_refusal(judged), _gate_refusal(judged)):
                        if refusal:
                            raise SessionImportRefused(refusal)
                    _restore_would_read(zipped, Path(scratch), copy["copy_path"], zf.read(member))
                    loaded, problems = load_config_or_problems(judged)      # never ConfigManager itself: it ends the program, and the user's session with it
                    if loaded is None:
                        raise SessionImportRefused(f"{_REFUSED}: the recipe of this session could not be loaded: " + "; ".join(problems))
                    copy_raw = loaded.raw_config
        if copy_text is None:      # a register that names no copy of its template: nothing to read, so Restore would refuse it
            _restore_would_read(zipped, Path("."), "", b"")
        # the record of the main data agrees with itself (D-2112): Restore refuses one that is missing or does not, whatever data is loaded
        data = sr.data_problem(zipped, (zipped.get("main_data") or {}).get("files"))
        if data is not None and data["reason"] in ("missing", "record"):
            raise SessionImportRefused(f"{_REFUSED}: the record of its data in {shown_name(register_name)} is missing or does not agree with itself, so the session could never be restored. "
                                       "Make the zip again with the app that made it.")
        # row 8: every save was made on this recipe copy and on the data of the register
        copy_sha = FlatCopy(str(zipped.get("data_analysis_recipe_id") or ""), copy_text).sha256 if copy_text is not None else ""
        for name, save in zip(save_names, saves):
            saved = str(save.get("data_analysis_recipe_sha256") or "")
            if saved and copy_text is not None and saved != copy_sha:
                raise SessionImportRefused(f"{_REFUSED}: the audit steps in {shown_name(name)} were made on another recipe copy than the one in this session.")
            data_refusal = save_data_refusal(zipped, save)
            if data_refusal:
                raise SessionImportRefused(f"{_REFUSED}: the audit steps in {shown_name(name)} were made on other data than the one in this session. {data_refusal}")
        # the save Restore reads holds no step that Restore would take away (D-2112): the result would differ from the recorded steps
        if copy_raw:
            refused = certain_key_drop_refusals((newest or {}).get("audit_pipeline") or [], copy_raw)
            if refused:
                raise SessionImportRefused(f"{_REFUSED}: its audit steps hold a step that Restore would not apply, so the result would differ from the recorded steps. {' '.join(refused)}")
        # row 9 (C8) and the output fingerprints (question 223): when the zip is an export
        if layout.kind == "bundle":
            if run is None:
                raise SessionImportRefused(f"{_REFUSED}: this export holds no {RUN_FILE}, the record of the run its results were made from.")
            for refusal in (_run_mismatch_refusal(run, copy_sha, zipped, newest), _fingerprint_refusal(zf, layout, run)):
                if refusal:
                    raise SessionImportRefused(refusal)
        # row 13 (ES-4, D-1318): the audit log copy the session part carries has an unbroken chain; a broken one refuses the whole import like a changed file
        log_member = f"{prefix}{session_id}.audit_log.jsonl"
        if log_member in members:
            with temporary_folder() as scratch:
                try:
                    check_chain_bytes(zf.read(log_member), Path(scratch))
                except AuditLogError as exc:
                    raise SessionImportRefused(f"{_REFUSED} ({shown_name(log_member)}). {exc}") from exc
        # rows 12 and 12b: the same recipe, data AND audit steps is a duplicate (refused); the same id with other content asks the user
        same = _stored_duplicate(manager, zipped, steps_hash_of_save(newest))
        if same is not None:
            raise SessionSameRegister(same, zipped)
        target = manager.root / session_id
        if is_any_link(target) and on_exists != "keep_both":      # a link is not replaced and not written over: it would be left beside the new folder
            raise SessionImportRefused(f"{_REFUSED}: the stored session folder {target} is a link to another folder, and the app does not replace a link. "
                                       "Put the session folder itself in place of the link and import again.")      # PROVISIONAL words
        if target.exists() and on_exists is None:
            raise SessionIdExists(session_id)
        if layout.kind == "bundle":      # only the recorded files (and no folder entry of the zip: a file's folders are made with it)
            infos = [i for i in infos if not i.is_dir() and i.filename not in left_out]
        return _write(manager, zf, infos, layout, zipped, run, run_bytes, on_exists, _shown_findings(layout, names, left_out, saves, zipped))


def _restore_would_read(register: dict, scratch: Path, copy_path: str, content: bytes) -> None:
    """The check Restore makes of the session's copy of its template (`recipe_copy.read_kept`: the record is there and the copy is the recipe it names), made here on the copy of the zip
    (written below `scratch`), so that no session is stored that could never be restored (D-2112)."""
    if copy_path:
        kept = session_data.path_in(scratch, copy_path)
        try:
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(content)
        except (FileExistsError, NotADirectoryError, IsADirectoryError) as exc:      # the path goes through a file, or names a folder
            raise SessionImportRefused(f"{_REFUSED}: its copy of the template is at a place the app cannot read ('{shown_name(copy_path)}'), "
                                       "so the session could never be restored.") from exc
    try:
        read_kept(scratch, sr.copy_record(register))
    except CopyError as exc:
        raise SessionImportRefused(f"{_REFUSED}: the session could never be restored: {exc}.") from exc


def _audit_profile_refusal(copy_file: Path) -> str | None:
    refusal = copy_check_refusal(copy_file, "imported")
    return f"{_REFUSED}. {refusal}" if refusal else None


def _write(manager: SessionManager, zf: zipfile.ZipFile, infos: list[zipfile.ZipInfo], layout: ZipLayout, zipped: dict, run: dict | None, run_bytes: bytes, on_exists: str | None, shown: list[str]) -> str:
    """All or nothing: unpack the session part to scratch, add the event, restore the id log copy, move the folder in. Anything it made is removed when a step fails."""
    session_id, prefix = layout.session_id, layout.prefix
    root = manager.root
    target = root / session_id
    stamp = now_timestamp()
    work = root / f".i{uuid.uuid4().hex[:8]}"      # short (D-1115): the unpacked session sits below it
    made: list[Path] = []
    backup: Path | None = None
    old_audit: bytes | None = None
    old_audit_path: Path | None = None
    try:
        staged = work / session_id
        for info in infos:
            if not info.filename.startswith(prefix):
                continue      # C6: only the session part is read
            dest = staged / info.filename[len(prefix):]
            if info.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(dest, "wb") as out:
                shutil.copyfileobj(src, out)
        id_log_copy = staged / id_log_path(Path("."), session_id).name
        id_log_bytes = id_log_copy.read_bytes() if id_log_copy.is_file() else None
        id_log_copy.unlink(missing_ok=True)      # the id log lives in the app folder (D-0894); the copy in the zip is restored there below
        audit_copy = staged / f"{session_id}.audit_log.jsonl"
        audit_bytes = audit_copy.read_bytes() if audit_copy.is_file() else None
        audit_copy.unlink(missing_ok=True)      # the audit log lives in the app folder (D-0748); the copy is restored there below and continued (ES-4, D-1318)
        stored_key = session_id
        keep_both = on_exists == "keep_both" and target.exists()
        if keep_both:
            stored_key = f"{session_id}_imported_{stamp}"
            mark_as_imported_copy(staged, stored_key, session_id)
        _make_label_unique(staged, root, None if keep_both else (session_id if target.exists() else None))
        _note_import(staged, session_id, layout, run, run_bytes, shown)
        if keep_both:
            staged.rename(root / stored_key)
            made.append(root / stored_key)
        elif target.exists():
            backup = root / f".r{uuid.uuid4().hex[:8]}"
            target.rename(backup)
            staged.rename(target)
            made.append(target)
        else:
            staged.rename(target)
            made.append(target)
        if id_log_bytes is not None:      # D-0983: the id log of a session is restored under its stored key
            log = id_log_path(app_folder(manager.location_4, "id_logs"), stored_key)
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_bytes(id_log_bytes)
            made.append(log)
        audit_target = audit_log_path(app_folder(manager.location_4, "audit_logs"), stored_key)
        if audit_target.exists():      # the stored session this import replaces: its log is set aside (restored if the import fails)
            old_audit, old_audit_path = audit_target.read_bytes(), audit_target
            if audit_bytes is None:      # the zip holds no log: the old session's log must not continue under the new content (D-1318)
                audit_target.unlink()
        if audit_bytes is not None:      # ES-4, D-1318: the carried log is restored under the stored key and goes on with ONE record "imported"
            alog = AuditLog(audit_target)
            alog.path.parent.mkdir(parents=True, exist_ok=True)
            alog.path.write_bytes(audit_bytes)
            made.append(alog.path)
            carried = alog.read()
            fields: dict[str, Any] = {"from_session_id": session_id, "carried_records": len(carried), "carried_last_hash": carried[-1]["hash"] if carried else ""}
            if layout.kind == "bundle" and run is not None:
                fields["from_export"] = layout.top
                fields["export_run"] = {"effective_run_sha256": hashlib.sha256(run_bytes).hexdigest(), "recipe_sha256": run.get("data_analysis_recipe_sha256"),
                                        "data_batch_hash": run.get("data_batch_hash"), "audit_steps_sha256": run.get("audit_steps_sha256")}
            alog.append(EVENT_IMPORTED, fields)
        if backup is not None:
            shutil.rmtree(backup, ignore_errors=True)
            backup = None
        return stored_key
    except BaseException as error:
        for path in reversed(made):
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        if old_audit is not None and old_audit_path is not None:      # a replaced session keeps its own audit log when the import fails
            old_audit_path.parent.mkdir(parents=True, exist_ok=True)
            old_audit_path.write_bytes(old_audit)
        if backup is not None and backup.exists():
            backup.rename(target)
        if isinstance(error, OSError) and not isinstance(error, WriteFailure) and is_write_cause(error):
            raise WriteFailure("The imported session", root, error) from error      # D-1553: the plain line with the place and the real cause
        raise
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _make_label_unique(staged: Path, root: Path, replaced: str | None) -> None:
    """D-1708, D-1709: the label of the imported session is kept as it is unless it equals the label of a session already stored; then it gets " (2)", " (3)". `replaced` is the folder this import
    replaces: its label is not taken (the session goes). The label is written before the session is moved into place."""
    register = json.loads((staged / sr.REGISTER_FILE).read_text(encoding="utf-8"))
    label = register.get("label") or ""
    fresh = sr.unique_label(label, sr.labels_under(root, skip=replaced))
    if fresh != label:
        register["label"] = fresh
        sr.write_register(staged, register)


def _note_import(staged: Path, zip_session_id: str, layout: ZipLayout, run: dict | None, run_bytes: bytes, shown: list[str]) -> None:
    """Add the event `imported` to the register of the unpacked session (before it is moved into place): from which session id, and for an export from which export name with the hashes of its
    run record (PROVISIONAL field names). The register is otherwise as it was in the zip (events are append only)."""
    register = json.loads((staged / sr.REGISTER_FILE).read_text(encoding="utf-8"))
    fields: dict[str, Any] = {"from_session_id": zip_session_id}
    if layout.kind == "bundle" and run is not None:
        fields["from_export"] = layout.top
        fields["export_run"] = {"effective_run_sha256": hashlib.sha256(run_bytes).hexdigest(), "recipe_sha256": run.get("data_analysis_recipe_sha256"),
                                "data_batch_hash": run.get("data_batch_hash"), "audit_steps_sha256": run.get("audit_steps_sha256")}
        detail = f"imported from the export {layout.top}, which holds the session part: the register, the copy of the template, the data files and every save of the audit steps"
    else:
        detail = "imported from a session zip, which holds the whole session folder: the register, the saves, the copy of the template and the data files"
    if shown:
        fields["shown"] = shown
    sr.add_event(register, sr.EVENT_IMPORTED, detail=detail, **fields)
    sr.write_register(staged, register)
