"""The data files a session holds in its OWN folder (slice W4a of `.claude/design/session_workspace.md`, SESSION-SANDBOX; D-1034, D-1036, D-0720, D-0744, D-0729).

What the HOME user needs: a session is a sandbox. Its folder `SPARMVET-VIZ_APP/sessions/<session id>/` holds its register, the saves of its audit, its own copy of its template (one
file named by the template id, `recipe_copy`) and its own copy of every data file it was given (today: the uploads of Data Import and every metadata version; the example data and the
pipeline data follow in W4b and W6). The user's own files are never replaced or deleted (D-0720). Deleting the session deletes its folder and nothing else: there is no shared store and
no reference count any more (D-1034 replaces D-0722 and D-0931). The same file used by two sessions is kept once in each session (D-1034); a file read by two tables of one session is
kept once in it (D-1036 point 3: a copy is named by the first 12 hex characters of the hash of its content inside the folder, `data/<12 hex><suffix>`, D-1115; the register keeps the whole hash).

A copy is hashed ONCE, when it is copied in (D-0744, D-1036 point 5): no reader checks it again; a Restore checks it once (D-0744 allows a check at Restore) and refuses a copy that is
gone or changed outside the app, naming the file. The register records every copy by a path RELATIVE to the session folder (`copy_path`, D-1036 point 2), so a folder that was moved, or
unpacked from a session zip on another machine, is still the same session.

Before a session exists, its files wait in the INTAKE folder of the view (`SPARMVET-VIZ_APP/session_intake/<view>/`, PROVISIONAL name, the builder's): an upload is checked and kept there
at once (Data Import, all or none), and so is the flat copy of a template chosen on data that has no session yet; HOME's sync then makes the register and every file the session reads is
copied into the session's own folder (`take_into_session`), after which the view reads the session's copies (`SessionManager.follow_session_data`) and the intake copies it no longer
reads are removed (`prune_intake`). The intake is scratch: a folder is named by the process that made it (`p<pid>-<start time>-<token>`), and at the start of the app `clean_intake` removes only the folders whose process is gone, so a second app on the same user folder never deletes a running view's copy.

PROVISIONAL (the builder's, the owner has not seen them): the names `data/`, `copy_path`, `session_intake`, the layout `data/<12 hex><suffix>`, every sentence.

Pure: no Shiny. Consumed by: app/modules/data_import_check.py (put), app/modules/orchestrator.py (SessionFile), app/modules/session_manager.py (take_into_session, the contents of a
session for the confirmation of a deletion, the check of a zip), app/modules/recipe_copy.py (path_in, write_once, sha256_of), app/handlers/session_handlers.py (Restore), app/src/server.py (remove_intake),
app/handlers/home_theater.py (session_intake), app/src/bootloader.py (clean_intake), app/modules/app_root.py (SESSIONS_README_TEXT). If deleted: an upload cannot be kept and no session can read its data again.
"""
from __future__ import annotations

# @deps
# provides: class:SessionFile, constant:DATA_FOLDER, constant:INTAKE_FOLDER_KEY, function:sha256_of, function:copy_rel, function:path_in, function:write_once, function:put, function:take_into_session, function:session_intake, function:session_files_of_register, function:stored_data_problem, function:copies_of_register, function:data_copies, function:prune_intake, function:remove_intake, function:clean_intake, function:process_start, function:intake_owner_prefix, function:intake_owner_alive, constant:SESSIONS_README_TEXT
# consumes: app/modules/session_register.py (current_metadata, file_words), libs/utils/src/utils/error_notice.py (notice)
# consumed_by: app/modules/orchestrator.py, app/modules/data_import_check.py, app/modules/data_import_session.py, app/modules/session_manager.py, app/modules/recipe_copy.py, app/handlers/session_handlers.py, app/handlers/home_theater.py, app/src/bootloader.py, app/tests/test_session_sandbox.py
# doc: .claude/design/session_register.md#5, .claude/design/session_workspace.md (W4a), .claude/knowledge/decision_ledger.md (D-1034, D-1036, D-0720, D-0744)
# @end_deps

import hashlib
import os
import re
import shutil
import sys
import uuid
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable, Mapping

from app.modules.import_switch import ASK_FOR_UPLOAD, WHERE_NO_SESSION_PANEL, Uploads, upload_way

DATA_FOLDER = "data"                     # inside a session folder (and an intake folder): the copies of the data files, `data/<12 hex><suffix>`
INTAKE_FOLDER_KEY = "session_intake"     # the key of the intake folder in `app_root.FOLDERS`: the files of a view that has no session yet; scratch, removed at start

_CHUNK = 1 << 20
_OWNER_NAME = re.compile(r"^p([0-9a-z]+)-([0-9a-z?]+)-")      # the owner of an intake folder, see `intake_owner_prefix`

# D-1115: a copy is named by the FIRST `SHORT_HASH_LENGTH` hex characters of the hash of its content, so that the paths the app writes stay under the limit of Windows (260 characters). The full
# hash is kept where the content is checked (the register's `sha256`, D-0744); the name only has to tell the files of ONE folder apart. Why 12: a session folder holds a handful of files
# (tens at most); 12 hex characters are 48 bits, so two different files of one folder share a name with a probability of about k*k/2^49 (k = 1000 files: 2e-9). The rare case is still
# handled, never ignored: `place_for` compares the CONTENT of a file that is already at the place and takes a longer name when it is another file. A session made before D-1115 names its copies by the
# whole hash (64 characters): the register records each copy's place (`copy_path`), so such a session is read as it is, and a file of the same content found under the old name is reused.
SHORT_HASH_LENGTH = 12
TEMPORARY_HEX = 8          # the random part of the name of a file being written: `.<8 hex>.tmp` (D-1115)

# PROVISIONAL wording (the owner reads it). Written by `app_root.build_app_root` at start when it is missing; never overwritten.
SESSIONS_README_TEXT = (
    "SPARMVET-VIZ: your sessions\n"
    "===========================\n\n"
    "Each folder here is ONE session, complete in itself: its record (session.json), the saves of its audit steps (audits/), its own copy of its data analysis\n"
    "template (one file named by the template, <template>.yaml) and its own copy of every data file you gave it (data/, each file named by the start of the hash of its content;\n"
    "session.json says which original file each copy is). An edit of the template, or of your own files, does not change a session.\n"
    "Your own files are never replaced, moved or deleted by the app. The same file used by two sessions is kept in each of them.\n\n"
    "Please do not edit, rename or delete these files by hand: a session whose copy is gone or changed cannot be restored, and the app says which file.\n"
    f"Delete a session in the Session panel {WHERE_NO_SESSION_PANEL}: its folder is deleted, with its copies. A session zip is this folder.\n"
    "index.json is a summary the app makes again from the folders.\n"
)


@dataclass(frozen=True)
class SessionFile:
    """One table read from a copy the app holds: where the copy is (`path`), its place inside its folder (`rel`, the register's `copy_path`), the hash taken when it was copied in and
    the name the user uploaded it under. The per-session mapping of the orchestrator holds one per table (`{table: SessionFile}`).

    W4b: `origin` is where the file came from (`session_register.SOURCES`: "uploaded" for Data Import, "example" for the example data of a template, D-1022) and `original_path` the
    path of the file it is a copy of, as it was named (the example-data file's path; empty for an upload: the browser gives only the file name)."""
    path: Path
    rel: str
    sha256: str
    original_name: str
    origin: str = "uploaded"
    original_path: str = ""


def _portable(text):
    """The path as it may be written (D-1460): never a machine path. The one rule is `session_register.portable_path`."""
    from app.modules.session_register import portable_path
    return portable_path(text)


def user_file_name(files: Mapping[str, SessionFile] | None, table: str | None, path, otherwise: str | None = None) -> str:
    """The name of a data file as the USER knows it, for a message: the name the file had when it came in (`original_name`) when `path` is the copy the session holds for
    `table`, else the plain name of `path`. A copy is named by the start of its hash (`data/<12 hex><suffix>`), a name nobody saw; the one helper every message about a data file uses
    (the data check, the read, the Data Import check). PROVISIONAL (the builder's)."""
    stored = (files or {}).get(table or "")
    if stored is not None and stored.original_name and Path(str(stored.path)) == Path(str(path)):
        return stored.original_name
    return Path(str(path)).name if otherwise is None else otherwise      # `otherwise`: what a caller gave for a path that is not a session copy, kept as it was


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_rel(sha256: str, suffix: str, length: int = SHORT_HASH_LENGTH) -> str:
    """The place of a data copy inside its folder: `data/<first `length` hex characters of the hash><suffix>` (a slash, whatever the system). PROVISIONAL layout (D-1115)."""
    return f"{DATA_FOLDER}/{sha256[:length]}{suffix}"


def place_for(folder: Path, sha256: str, suffix: str) -> str:
    """The place (relative to `folder`) a copy of the content with hash `sha256` goes to: the shortest name `data/<hash prefix><suffix>` that is free or that already holds THIS content.

    A file with the whole hash as its name (a session made before D-1115) is reused when it is there. A file at a shorter name is taken only when its content has this hash (read and hashed:
    it is the rare case, a file that is already in the folder), otherwise the next longer name is tried, up to the whole hash."""
    legacy = copy_rel(sha256, suffix, len(sha256))
    if path_in(folder, legacy).is_file():
        return legacy
    length = SHORT_HASH_LENGTH
    while True:
        rel = copy_rel(sha256, suffix, length)
        target = path_in(folder, rel)
        if not target.is_file() or sha256_of(target) == sha256:
            return rel
        if length >= len(sha256):
            raise OSError(f"Two different files have the same hash {sha256}: the copy cannot be placed.")        # unreachable in practice: a whole SHA-256
        length = min(len(sha256), length + 8)


def path_in(folder: Path, rel) -> Path:
    """The file `rel` inside `folder`. Refuses a place that would leave the folder (a register edited by hand, a hostile zip): ValueError."""
    if not isinstance(rel, str) or not rel or ".." in rel.split("/") or "\\" in rel or Path(rel).is_absolute():
        raise ValueError(f"'{rel}' is not a place inside the session folder.")
    return Path(folder).joinpath(*rel.split("/"))


def write_once(target: Path, write) -> bool:
    """Put a file at `target` in one step: `write(temporary_path)` makes it, then it replaces `target`. False when `target` is already there (nothing is written). A write that fails
    leaves no partial file."""
    if target.is_file():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{uuid.uuid4().hex[:TEMPORARY_HEX]}.tmp")      # short (D-1115): the name of the file being written is not repeated
    try:
        write(temporary)
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def put(folder: Path, source: Path, original_name: str, suffix: str, *, origin: str = "uploaded", original_path: str = "") -> tuple[SessionFile, bool]:
    """Copy `source` into `folder` (a session folder or an intake folder) as `data/<12 hex><suffix>`; returns `(the copy, whether a new file was made)`.

    The hash is taken ONCE, here (D-0744). A copy of the same bytes already in this folder is not written again (D-1036 point 3: a file read by two tables is kept once). `suffix` is the
    format of the file the table is read from (".tsv" or ".parquet"). `origin` and `original_path` say where the file came from (W4b; see `SessionFile`). The source file is only
    read: it is never moved, changed or touched (D-0720)."""
    sha = sha256_of(Path(source))
    rel = place_for(folder, sha, suffix)
    target = path_in(folder, rel)
    made = write_once(target, lambda temporary: shutil.copyfile(source, temporary))
    return SessionFile(path=target, rel=rel, sha256=sha, original_name=original_name, origin=origin, original_path=original_path), made


def session_intake(files: Mapping[str, SessionFile]) -> dict[str, dict]:
    """The per-session mapping of a view in the form the register takes it (`session_register.describe_files`, `intake`): `{table: {"sha256", "original_name", "source",
    "original_path", "path"}}`, `path` the copy the view reads now (an intake copy, or a copy in a session folder), `source` where the file came from ("uploaded", "example", W4b).
    The register uses an entry only while the file read still has that hash."""
    from app.modules.session_register import SOURCE_UPLOADED
    return {table: {"sha256": f.sha256, "original_name": f.original_name, "source": f.origin or SOURCE_UPLOADED, "original_path": _portable(f.original_path), "path": str(f.path)}
            for table, f in files.items()}


def take_into_session(session_dir: Path, intake: Mapping | None, files: Mapping) -> dict:
    """Copy into the session folder every file of `intake` that names a copy the view reads (`path`) and that the session reads (its hash is the hash of the file read now, `files`),
    and return the intake with each such entry's `copy_path` (relative to the session folder, D-1036 point 2). An entry with no `path` (a name and a source only) is passed on as it is;
    an entry whose hash is not the hash of the file read now is passed on too (the register ignores it, `describe_files`). A copy of the same bytes that the folder already holds is
    not copied again. Raises OSError when a copy cannot be made: the caller writes no register then (a session never points to a file it does not hold)."""
    out: dict = {}
    for table, noted in (intake or {}).items():
        out[table] = dict(noted or {})
        entry = files.get(table) if isinstance(files, Mapping) else None
        sha = str((entry or {}).get("sha256") or "") if isinstance(entry, Mapping) else str(entry or "")
        if not noted or not noted.get("path") or not sha or noted.get("sha256") != sha:
            continue
        source = Path(noted["path"])
        rel = place_for(session_dir, sha, source.suffix)
        target = path_in(session_dir, rel)
        if not target.is_file():
            write_once(target, lambda temporary, s=source: shutil.copyfile(s, temporary))
        out[table]["copy_path"] = rel
    return out


def _copy_records(register: Mapping) -> list[tuple[str, dict]]:
    """`(what, record)` for every record of a register that names a copy in its folder: the main data files, every metadata version (an earlier version stays: the session recorded it)
    and the session's copy of its template (W2)."""
    out = []
    for rec in ((register.get("main_data") or {}).get("files") or {}).values():
        if isinstance(rec, Mapping) and rec.get("stored") and rec.get("copy_path"):
            out.append(("data", dict(rec)))
    for rec in register.get("metadata_versions") or []:
        if isinstance(rec, Mapping) and rec.get("stored") and rec.get("copy_path"):
            out.append(("metadata", dict(rec)))
    rec = register.get("recipe_copy")
    if isinstance(rec, Mapping) and rec.get("copy_path"):
        out.append(("recipe", dict(rec)))
    return out


def copies_of_register(register: Mapping) -> list[dict]:
    """Every copy the register names in its folder: `{"what": "data"|"metadata"|"recipe", "name", "sha256" (of the content), "copy_path"}`. The zip import checks each one (it must be in
    the zip, with that content)."""
    from app.modules.session_register import file_words
    out: list[dict] = []
    for what, rec in _copy_records(register):
        if what == "recipe":
            name = f"the session's copy of the template {register.get('data_analysis_recipe_id')}, taken on {str(rec.get('taken_at') or '')[:10]}"
            out.append({"what": what, "name": name, "sha256": str(rec.get("file_sha256") or rec.get("content_sha256") or ""), "copy_path": rec["copy_path"]})
        else:
            out.append({"what": what, "name": f"{rec.get('id') + ' ' if what == 'metadata' else ''}{file_words(rec)}", "sha256": str(rec.get("sha256") or ""), "copy_path": rec["copy_path"]})
    return out


@dataclass(frozen=True)
class DataCopies:
    """What a deletion of a session deletes besides its register and its saves (D-1036 point 6): the number of data files its folder holds (each distinct file once), their size, and
    whether it holds its own copy of its template."""
    files: int
    size: int
    template: bool


def data_copies(session_dirs: Iterable[Path]) -> DataCopies:
    """The data files the folders hold (`data/`), counted as they are on disk (the same file in two sessions is two files, D-1036 point 7), and whether one holds a template copy."""
    files, size, template = 0, 0, False
    for folder in session_dirs:
        folder = Path(folder)
        data = folder / DATA_FOLDER
        if data.is_dir():
            for path in data.iterdir():
                if path.is_file() and not path.name.startswith("."):
                    files += 1
                    size += path.stat().st_size
        if folder.is_dir() and any(p.suffix == ".yaml" for p in folder.iterdir() if p.is_file()):
            template = True
    return DataCopies(files=files, size=size, template=template)


def session_files_of_register(register: Mapping, session_dir: Path, metadata_version: str | None = None) -> dict[str, SessionFile]:
    """The per-session mapping of a register: `{table: SessionFile}` for every main table and the metadata version the session holds a copy of, in ITS folder. A table the session read
    at its usual place (the recipe's path, the pipeline's folder, a bundle: not yet copied in before W4b and W6) is not in it: it is read there again.

    `metadata_version` (S7): the version a Restore reads, the one its save was made on; None, or a version the register does not have: the CURRENT version."""
    from app.modules import session_register as sr
    from utils.id_completion import METADATA_ID
    out: dict[str, SessionFile] = {}
    for table, rec in ((register.get("main_data") or {}).get("files") or {}).items():
        if isinstance(rec, Mapping) and rec.get("stored") and rec.get("copy_path"):
            out[table] = SessionFile(path=path_in(session_dir, rec["copy_path"]), rel=rec["copy_path"], sha256=str(rec.get("sha256") or ""),
                                     original_name=rec.get("original_name") or "", origin=rec.get("source") or "uploaded", original_path=rec.get("original_path") or "")
    wanted = next((v for v in register.get("metadata_versions") or [] if metadata_version and v.get("id") == metadata_version), None)
    meta = wanted if wanted is not None else sr.current_metadata(dict(register))
    if meta and meta.get("stored") and meta.get("copy_path"):
        copy = SessionFile(path=path_in(session_dir, meta["copy_path"]), rel=meta["copy_path"], sha256=str(meta.get("sha256") or ""),
                           original_name=meta.get("original_name") or "", origin=meta.get("source") or "uploaded", original_path=meta.get("original_path") or "")
        out[METADATA_ID] = copy
        own = meta.get("table_files") or {}
        for table in meta.get("tables") or []:      # D-1018: the tables that read the metadata file read the same copy (the demo's QA tables)
            noted = own.get(table) or {}      # D-1056: each keeps the name and path its own file was listed under (a register made before has none: the metadata's)
            out.setdefault(table, replace(copy, original_name=noted.get("original_name") or copy.original_name, origin=noted.get("source") or copy.origin,
                                          original_path=noted.get("original_path") or copy.original_path) if noted else copy)
    return out


def stored_data_problem(register: Mapping, session_dir: Path, metadata_version: str | None = None, *, uploads: Uploads) -> str | None:
    """The plain refusal of a Restore whose data copies are not usable, or None. The check is made here, at Restore (D-0744 allows a check at the choice of a session, at upload and at
    Restore; never at every read): a copy that is gone (deleted by hand) or whose content is no longer the hash recorded when it was copied in. The file is named by its original name and
    date first, the short hash after (D-0724). PROVISIONAL wording."""
    from app.modules import session_register as sr
    from utils.error_notice import notice
    try:
        mapping = session_files_of_register(register, session_dir, metadata_version)
    except ValueError as exc:
        return notice(f"Session {register.get('label') or register.get('session_id')} was not restored: its record names a place outside its own folder ({exc})",
                      "delete the session and start a new one")
    gone, changed, lost = [], [], []
    for table, held in sorted(mapping.items()):
        rec = _record_of(register, table, metadata_version)
        if not held.path.is_file():
            gone.append(f"{table} ({sr.file_words(rec)})")
            lost.append(table)
        elif sha256_of(held.path) != held.sha256:
            changed.append(f"{table} ({sr.file_words(rec)})")
            lost.append(table)
    if not gone and not changed:
        return None
    name = register.get("label") or register.get("session_id")
    parts = []
    if gone:
        parts.append("the copy the session holds of " + "; ".join(gone) + " is no longer in the session's folder (it was deleted outside the app)")
    if changed:
        parts.append("the copy the session holds of " + "; ".join(changed) + " was changed outside the app and is no longer the file that was uploaded")
    return notice(f"Session {name} was not restored: " + ", and ".join(parts) + ". No audit step and nothing else of it was put into this view",
                  [upload_way(lost, uploads, every="upload the same file again in the Data Import panel: a new session is made on it", none=ASK_FOR_UPLOAD,
                              some=f"upload the same file again in the Data Import panel for {{offered}}, and for {{others}} {ASK_FOR_UPLOAD}"),
                   f"or delete this session in the Session panel {WHERE_NO_SESSION_PANEL}"])


def _record_of(register: Mapping, table: str, metadata_version: str | None = None) -> dict:
    from app.modules import session_register as sr
    from utils.id_completion import METADATA_ID
    wanted = next((v for v in register.get("metadata_versions") or [] if metadata_version and v.get("id") == metadata_version), None)
    meta = dict(wanted or sr.current_metadata(dict(register)) or {})
    if table == METADATA_ID or table in (meta.get("tables") or []):
        return meta
    return dict(((register.get("main_data") or {}).get("files") or {}).get(table) or {})


def prune_intake(intake_dir: Path | None, used: Iterable[Path]) -> list[str]:
    """Remove the data copies of a view's intake folder that the view no longer reads (`used`: the paths its mappings name): they were copied into a session folder. Returns the names
    removed. Scratch only: an error is never raised."""
    from utils.links import is_any_link
    if intake_dir is None:
        return []
    data = Path(intake_dir) / DATA_FOLDER
    if not data.is_dir() or is_any_link(data):      # never through a link: the files behind it are not this view's copies
        return []
    keep = {Path(p).resolve() for p in used}
    removed = []
    for path in data.iterdir():
        try:
            if path.is_file() and path.resolve() not in keep:
                path.unlink()
                removed.append(path.name)
        except OSError:
            pass
    return removed


def remove_intake(intake_dir: Path | None) -> None:
    """Remove ONE view's intake folder (the browser page ended). Scratch only: never raises."""
    if intake_dir is not None:
        shutil.rmtree(intake_dir, ignore_errors=True)


UNKNOWN_START = "?"      # the process exists (or cannot be told apart) and its start time cannot be read: only the pid is compared, and the folder is kept


def _base36(number: int) -> str:
    digits = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while True:
        number, rest = divmod(number, 36)
        out = digits[rest] + out
        if not number:
            return out


def _windows_start(pid: int) -> str | None:
    """Windows: the creation time of the process in whole seconds (base 36), None when there is no such process, "?" for anything else (access denied, an unexpected error).
    Never calls `os.kill`: on Windows it terminates the process."""
    import ctypes
    from ctypes import wintypes
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        kernel.GetProcessTimes.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.CloseHandle.restype = wintypes.BOOL
        handle = kernel.OpenProcess(0x1000, False, pid)           # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return None if ctypes.get_last_error() == 87 else UNKNOWN_START    # 87: invalid parameter = no such pid; 5 (access denied) and the rest: cannot tell
        try:
            times = [wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(handle, *[ctypes.byref(t) for t in times]):
                return UNKNOWN_START
            return _base36(((times[0].dwHighDateTime << 32) | times[0].dwLowDateTime) // 10_000_000)
        finally:
            kernel.CloseHandle(handle)
    except Exception:
        return UNKNOWN_START


def _posix_exists(pid: int) -> bool | None:
    """Signal 0 on a posix system only checks: True it exists, False it does not, None cannot tell (no permission is still a process)."""
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return None


def process_start(pid: int) -> str | None:
    """A short text that identifies the running process `pid` (its start time), None when there is no such process, `UNKNOWN_START` when it cannot be told (the caller then keeps
    the folder: the safe side is that a running view never loses its copy). Portable without a dependency: Linux reads `/proc`, Windows asks `GetProcessTimes`, any other system
    asks `ps` (with LC_ALL=C: the text must not depend on the language)."""
    if pid <= 0:
        return None
    try:
        if sys.platform == "win32":
            return _windows_start(pid)
        if sys.platform.startswith("linux"):
            try:
                # WHY replace is safe: only the numeric fields after the last ")" are used; the process name before it is the only text that can hold odd bytes
                stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
                return _base36(int(stat.rsplit(")", 1)[1].split()[19]))      # field 22 (starttime), counted after the "(name)" field
            except FileNotFoundError:
                exists = _posix_exists(pid)      # /proc may hide other users' processes (hidepid): only "no such process" means gone
                return None if exists is False else UNKNOWN_START
        import re as _re
        import subprocess
        env = dict(os.environ, LC_ALL="C", LANG="C")
        out = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, encoding="utf-8", timeout=5, env=env)
        text = _re.sub(r"[^0-9a-z]+", "", out.stdout.lower())
        if out.returncode == 0 and text:
            return text
        return None if _posix_exists(pid) is False else UNKNOWN_START
    except Exception:
        return UNKNOWN_START


def intake_owner_prefix(pid: int | None = None, start: str | None = None) -> str:
    """The start of the name of an intake folder made by THIS process (or by `pid` with `start`, for a test): `p<pid base 36>-<start time>-` (the owner is in the name, so no marker
    file and no race between making the folder and marking it; short, because Windows paths are limited, D-1115)."""
    pid = os.getpid() if pid is None else pid
    return f"p{_base36(pid)}-{start or process_start(pid) or UNKNOWN_START}-"


def intake_owner_alive(folder_name: str) -> bool:
    """Whether the process named in an intake folder's name may still run (same pid AND same start time, so a reused pid is not mistaken for the owner). When it cannot be told the
    answer is True (the folder is kept). A name with no owner (a folder of an older version) has none alive: a still running OLDER version of the app loses its intake files."""
    match = _OWNER_NAME.match(folder_name)
    if not match:
        return False
    now = process_start(int(match.group(1), 36))
    return now is not None and (UNKNOWN_START in (now, match.group(2)) or now == match.group(2))


def clean_intake(intake_root: Path) -> list[str]:
    """Remove the intake folders that no running process owns (scratch of views of an earlier run, or of a crashed process: a file there was never part of a session); returns the names
    removed. A folder of a process that still runs (a second app on the same user folder, SESSION-INTAKE-SECOND-PROCESS) is left alone. When the intake folder itself is a link or a junction,
    nothing is removed: what a link points to is not the app's own (the start of the app says so)."""
    from utils.links import is_any_link
    root = Path(intake_root)
    removed: list[str] = []
    if is_any_link(root) or not root.is_dir():
        return removed
    for child in sorted(root.iterdir()):
        if intake_owner_alive(child.name):
            continue
        if child.is_dir():
            shutil.rmtree(child, ignore_errors=True)
            removed.append(child.name)
        elif child.is_file():
            child.unlink(missing_ok=True)
            removed.append(child.name)
    return removed
