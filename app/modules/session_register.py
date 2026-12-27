"""The session register: the file that IS a session (S1 of `.claude/design/session_register.md`; Eve 2026-11-28, channel blocks M721 to M727).

A session was a key made of the first 12 characters of the recipe hash and of the data hash. It is a register now: a file `session.json` in a folder named by a STABLE id that is
made once and never derived from content. The register holds the recipe it belongs to, ONE main dataset (M727: other main data is another register), the versions of the metadata,
the audits (each linked to its original session and to the data it was made on) and the events. The saves of the audit steps are files beside it, `audits/<audit id>/t3_<time>.json`.

This module is pure: no Shiny, no session manager. It builds, reads and writes registers and answers questions about them (which register holds this recipe on this data; do the
files on disk equal the data of the register). `SessionManager` does the folder work around it.

PROVISIONAL (the builder's, the owner has not seen them): the field names, the form of the id, every sentence of a refusal.

# @deps
# provides: function:default_label (one builder of the label: recipe name and session day, unique), function:labels_under, function:unique_label, function:label_tooltip, function:recipe_file_words (D-1460: the recipe file named without its absolute path), constant:EVENT_TEMPLATE_KEPT (W7), constant:EVENT_STEPS_REAPPLIED (S7), function:copy_record, constant:EVENT_RECIPE_COPY (W2: the session's flat copy of its template), function:note_stored (S5: the same bytes uploaded again are kept; W4a: in the session's own folder), constant:SOURCES, constant:EVENT_RESTORE, constant:EVENT_EXPORT, constant:EVENT_DATA_KEPT, constant:EVENT_FOUND_ON_DISK, function:source_words, function:file_words, function:registers_of_recipe, function:found_on_disk, constant:SESSION_FORMAT_VERSION, constant:REGISTER_FILE, exception:LegacySessionError, exception:RegisterFolderMismatch, exception:StaleRegister, function:session_format_problem (D-0312), function:new_session_id, function:new_register, function:read_register, function:write_register, function:update_register, function:find_registers, function:main_data_hash_of, function:describe_files, function:data_problem, function:start_audit, function:add_event, function:change_token, function:save_lock, constant:SAVE_LOCK_FILE, exception:SessionChangedElsewhere (item 665)
# consumes: libs/utils/src/utils/table_keys.py (batch_hash_of: the hash of the data files, ADR-101), libs/utils/src/utils/id_completion.py (METADATA_ID: the table that is the metadata)
# consumed_by: app/modules/session_manager.py, app/modules/audit_session_save.py, app/handlers/home_theater.py, app/handlers/session_handlers.py, app/modules/session_import.py, app/tests/test_session_data_records.py, app/tests/test_session_register.py
# doc: .claude/design/session_register.md, .claude/knowledge/decision_ledger.md (D-0312)
# @end_deps
"""
from __future__ import annotations

import errno
import json
import logging
import os
import re
import secrets
import stat
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Mapping

from app.modules import app_versions as av
from app.shared.write_failure import reason_words
from utils.error_notice import notice
from utils.table_keys import batch_hash_of
from utils.timestamps import now_iso, sort_key
from utils.id_completion import METADATA_ID

try:
    import fcntl
except ImportError:                     # pragma: no cover - Windows
    fcntl = None                        # type: ignore[assignment]
    import msvcrt

SAVE_LOCK_FILE = ".save.lock"           # in the sessions folder (a file, so no walk of the sessions takes it for one)
SAVE_LOCK_WAIT_SECONDS = 10.0           # PROVISIONAL

# The format number of a session file (the register and the saves). Every writer writes it and every reader compares it (D-0312): a file with no number, a lower or a higher one is
# refused as a whole and nothing is converted; a refused session is deleted by the user (D-0962). Number 11 (the `from:` change, slice S6): the recipe is written in the `from:` form (a plot reads a place through `from:`; named T2 and T3 places stand in `tier2:` and `tier3:`), the seed pin of a plot is `plot_overrides`, an audit step sits at a place (`T1:<table>`, `T2:<id>`, `T3:<id>`) and no machine path is written any more (D-1460); a session or a bundle of number 10 is refused with one plain line (D-1459). Number 10 (D-1024, slice W4a): a session is a sandbox, its folder holds its own
# copy of its template as one file named by the template id and its own copy of every data file it was given; the register names each copy by a path relative to the folder (`copy_path`,
# D-1036); the shared store `data_hashed/` and its `store_path` are gone (D-1034). Number 9 (D-0978, slice W2): the session works on ONE flat copy of its template, made
# once when the template is imported (`recipe_copy`, D-0975); the multi-file snapshots of S6 (`recipe_snapshots`) and the record of a recipe that changed under a session are gone. Number 8: the save of the audit steps is `audits/<id>/audit_<time>.json` (D-0823; a save named `t3_<time>.json` is of an older format and is refused), each step written at a place records its mark, its initials and the places its decision was tried at; number 7: a session is a register with a stable id (S1); number 6 kept the steps in one flat list `audit_pipeline`.
SESSION_FORMAT_VERSION = 11
REGISTER_FILE = "session.json"
AUDITS_DIR = "audits"
_ID_RE = re.compile(r"[A-Za-z0-9_]+")
SOURCE_RECIPE_PATH = "recipe_path"      # S4: the file was found at the place the recipe reads; W5: a recipe names no data file any more (D-0967), so only a register written before W5 holds it
SOURCE_UPLOADED = "uploaded"            # S4: the file was written by Data Import (Apply, after the check)
SOURCE_PIPELINE = "pipeline"            # S4: the file is delivered by a pipeline (a deployment that finds data by table name)
SOURCE_BUNDLE = "bundle"                # S4: the file was carried by an imported bundle
SOURCE_EXAMPLE = "example"              # W4b: the file is the example data of the template (its example-data file `<id>.data.yaml`, D-1022), copied into the session at "Continue"
SOURCES = (SOURCE_RECIPE_PATH, SOURCE_UPLOADED, SOURCE_PIPELINE, SOURCE_BUNDLE, SOURCE_EXAMPLE)
_SOURCE_WORDS = {SOURCE_RECIPE_PATH: "found at the place the recipe reads", SOURCE_UPLOADED: "uploaded in Data Import",
                 SOURCE_PIPELINE: "delivered by the pipeline", SOURCE_BUNDLE: "carried by an imported bundle",
                 SOURCE_EXAMPLE: "example data of the template"}
EVENT_RESTORE, EVENT_EXPORT, EVENT_DATA_KEPT, EVENT_FOUND_ON_DISK = "restore", "export", "data_kept", "found_on_disk"
EVENT_IMPORTED = "imported"      # S10: the session came in with a session zip (W4a: the zip is the folder and carries every copy, D-1034)
EVENT_STEPS_REAPPLIED = "steps_reapplied"      # S7: after a metadata update the audit steps were applied again, re-measured, set aside or back (D-0715)
EVENT_RECIPE_COPY = "recipe_copy"      # W2: the template was imported into the session as one flat file, the session's own copy (D-0975)
EVENT_TEMPLATE_KEPT = "template_kept"      # W7: the user chose "Keep my copy" for a changed template; the event names what the template was (D-0954, D-0979; PROVISIONAL)
WHO_NOT_RECORDED = "not recorded"      # the value of `who` on an event and on an audit while the app has no input for initials (small point 3)


class LegacySessionError(ValueError):
    """A stored session file is refused: written by another version of the app (D-0312) or with keys from before the rename (ADR-091)."""


class SessionFileRefused(ValueError):
    """A file of a session that is not one: the message is plain words for the reader."""


class SessionChangedElsewhere(RuntimeError):
    """The session on disk holds other steps or other metadata than the ones this page loaded (another tab, another copy of the app): nothing is written over it (item 665)."""


class RegisterFolderMismatch(LegacySessionError):
    """The id a register records is not the name of its folder (the folder was copied or renamed by hand). It is refused as a whole and never converted: every address of the session is
    its folder name, so an id that points at no folder must never be handed out. PROVISIONAL (refuse, or adopt the folder name: an open choice for the owner)."""


class StaleRegister(RuntimeError):
    """A write was made on a register that changed on disk after it was read (another tab or another process wrote it)."""


def portable_path(text) -> str | None:
    """The path as it may be WRITTEN into a register, a bundle or a report (D-1460): a path from the project root or from a session folder stays; an absolute path (a machine path),
    a web address or an empty value is never written: None."""
    value = str(text or "").strip()
    if not value or value.startswith(("/", "\\", "~")) or re.match(r"^[A-Za-z]:[\\/]", value) or "://" in value:
        return None
    return value


def recipe_file_words(path, project_root=None) -> str:
    """The recipe file as the bundle's README and report may NAME it (D-1460, FROM-EXPORT-FIX point 5): its path from the project root when the file lies in the project, else its file name only.
    The absolute path of a file on this computer is never written. An empty value gives `n/a`."""
    text = str(path or "").strip()
    if not text:
        return "n/a"
    candidate = Path(text)
    if project_root:
        try:
            return candidate.resolve().relative_to(Path(project_root).resolve()).as_posix()
        except (ValueError, OSError):
            pass
    return candidate.name or "n/a"


def session_format_problem(data, where: str) -> str | None:
    """The plain line that refuses a session file of another format number, or None when the number is the current one.

    `where` names the file, e.g. "Session <id> (session.json)". PROVISIONAL wording (D-0312 gives the sense, a text the owner reads).
    """
    if not isinstance(data, dict):
        return None   # not a session file at all: the reader's own error says so (an unreadable file, not an old one)
    version = data.get("schema_version")
    if isinstance(version, int) and not isinstance(version, bool) and version == SESSION_FORMAT_VERSION:
        return None
    if isinstance(version, int) and not isinstance(version, bool) and version > SESSION_FORMAT_VERSION:
        return f"{where} was saved by a newer version of the app and cannot be opened. Delete it and start a new session."
    return f"{where} was saved by an older version of the app and cannot be opened. Delete it and start a new session."


def new_session_id(now: datetime | None = None) -> str:
    """A stable id for a new session: the creation time and 6 random hex characters. Never derived from content, so a change of data or of metadata can never rename a session,
    and no recomputed key can point at one by accident. Only letters, digits and underscore (it is a folder name and part of a Shiny input id)."""
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S")
    return f"s_{stamp}_{secrets.token_hex(3)}"


def valid_session_id(session_id) -> bool:
    return isinstance(session_id, str) and bool(_ID_RE.fullmatch(session_id))


# ----------------------------------------------------------------------------------------------------------------------
# What the data files are
# ----------------------------------------------------------------------------------------------------------------------

def metadata_tables(files: Mapping) -> list[str]:
    """The tables other than `METADATA_ID` that read the metadata FILE (D-1018): their file has the bytes of the metadata's file (identity by file, not by path, D-0969). In the demo recipe
    `QA_year_types` and `QA_aggregated_no_key`. They count as metadata for the identity of a session, so a metadata upload is an update of the same session. Sorted; empty when the
    metadata has no file."""
    meta = _sha_of(files[METADATA_ID]) if METADATA_ID in files else ""
    return sorted(t for t in files if t != METADATA_ID and meta and _sha_of(files[t]) == meta)


def main_tables(files: Mapping) -> list[str]:
    """The main data of a session: every table except the metadata (`METADATA_ID`) and the tables that read the metadata file (`metadata_tables`, D-1018), sorted. One definition, used by the
    register and by the guards."""
    meta = set(metadata_tables(files))
    return sorted(t for t in files if t != METADATA_ID and t not in meta)


def main_data_hash_of(files: Mapping) -> str:
    """The hash of the MAIN data files only, from `{table: {"sha256": ...}}` (the form HOME keeps, `data_files`) or `{table: sha256}`: a metadata update does not change it."""
    return batch_hash_of({t: _sha_of(files[t]) for t in main_tables(files)})


def _sha_of(entry) -> str:
    if isinstance(entry, Mapping):
        return str(entry.get("sha256") or "")
    return str(entry or "")


def source_words(source: str | None) -> str:
    """The plain words for a recorded source ("not recorded" for a record written before S4)."""
    return _SOURCE_WORDS.get(source or "", "source not recorded")


def describe_files(files: Mapping, *, source: str | None = None, intake: Mapping | None = None, now: str | None = None) -> dict:
    """`{table: {"path"?, "sha256"}}` (what HOME keeps) to the register's record of each file.

    Recorded per file: `original_name` (the name of the file on disk, or the name the user uploaded when `intake` says so), `original_path` (W4b: the path of the file it came from, as
    named: the path the app read, or the path the example-data file lists; None for an upload, whose path the browser does not give), `date` (the day the file was LAST MODIFIED on disk,
    as found: for an uploaded file it is the day the app wrote it), `size`, `sha256`, `source` (see `SOURCES`; None when not known) and `recorded_at` (the MOMENT this record was made, UTC: not the file's date).

    `intake` is what this view reads from a copy the app holds (the per-session mapping after `session_data.take_into_session`: `{table: {"sha256", "original_name", "source",
    "copy_path"}}`). It is used for a table only when the file read still has that sha256 (a copy changed by hand is not labelled as an upload); then the record also carries `copy_path`, the
    place of the copy RELATIVE TO THE SESSION FOLDER (W4a, D-1036 point 2). A path that is not there gives no date and no size.
    """
    now = now or now_iso()
    out = {}
    for table in sorted(files):
        entry = files[table] if isinstance(files[table], Mapping) else {"sha256": files[table]}
        sha = _sha_of(entry)
        noted = (intake or {}).get(table) or {}
        taken = bool(noted) and bool(sha) and noted.get("sha256") == sha
        rec: dict = {"original_name": (noted.get("original_name") if taken else None) or Path(str(entry.get("path") or "")).name,
                     "original_path": portable_path(noted.get("original_path") if taken else entry.get("path")),
                     "date": None, "size": None, "sha256": sha, "source": (noted.get("source") if taken else None) or source, "recorded_at": now}
        if taken and noted.get("copy_path"):
            rec["copy_path"] = noted["copy_path"]
        path = entry.get("path")
        if path and Path(path).exists():
            stat = Path(path).stat()
            rec["date"] = datetime.fromtimestamp(stat.st_mtime, timezone.utc).strftime("%Y-%m-%d")
            rec["size"] = stat.st_size
        out[table] = rec
    return out


def file_words(rec: Mapping | None) -> str:
    """How a recorded file is named to the user: the name and the date first, the short hash after ("amr.tsv, 2026-11-28, hash 285eec6e"). Hashes never identify data alone (D-0724)."""
    if not rec:
        return "no such file"
    return f"{rec.get('original_name') or '?'}, {rec.get('date') or 'no date'}, hash {str(rec.get('sha256') or '?')[:8]}"


# ----------------------------------------------------------------------------------------------------------------------
# The register
# ----------------------------------------------------------------------------------------------------------------------

def add_event(register: dict, kind: str, now: str | None = None, **fields) -> dict:
    """Append one event (append only). `who` is reserved: "not recorded" until initials are typed once per session (then "typed in the app, not checked"; the audit log is D-0677). Returns the event."""
    events = register.setdefault("events", [])
    event = {"id": f"e{len(events) + 1}", "at": now or now_iso(), "who": WHO_NOT_RECORDED, "kind": kind, **fields}
    events.append(event)
    return event


def by_words(who) -> str:
    """Who did it, as every place that shows a change says it (the session list, the session panel, the audit log view; PROVISIONAL words): " by AB", or " (who: not recorded)"."""
    who = str(who or "").strip()
    return f" by {who}" if who and who != WHO_NOT_RECORDED else f" (who: {WHO_NOT_RECORDED})"


def last_change(register: dict, latest_save_at: str = "") -> tuple[str, str]:
    """`(when, who)` of the last change of a session (D-1325; words PROVISIONAL): the newer of the last write of its register (`last_used`) and its newest audit save, and the `who` of the newest
    event of the register. `who` is `WHO_NOT_RECORDED` while the app has no identity of a user (initials are not typed anywhere yet): the list says so and invents nothing.
    `(\"\", WHO_NOT_RECORDED)` when nothing is recorded."""
    stamps = [t for t in (register.get("last_used"), latest_save_at) if t]
    when = max(stamps, key=sort_key) if stamps else ""
    events = register.get("events") or []
    who = (events[-1].get("who") if events else None) or WHO_NOT_RECORDED
    return when, who


def _metadata_record(version_id: str, record: dict, now: str, tables: list[str] | None = None, table_files: Mapping | None = None) -> dict:
    out = {"id": version_id, "added": now, **{k: (portable_path(record.get(k)) if k == "original_path" else record.get(k)) for k in ("original_name", "original_path", "date", "size", "sha256", "source")}, "stored": bool(record.get("copy_path")),
           "tables": list(tables or [])}      # D-1018: the other tables that read this metadata file (a Restore reads them from the same copy)
    if table_files:      # D-1056: each of those tables keeps the path (and name) its own file was listed under, though they share one copy
        out["table_files"] = {t: {k: (portable_path((table_files[t] or {}).get(k)) if k == "original_path" else (table_files[t] or {}).get(k)) for k in ("original_name", "original_path", "source")} for t in (tables or []) if t in table_files}
    if record.get("copy_path"):
        out["copy_path"] = record["copy_path"]      # W4a: the copy the session holds of this version, relative to its folder (`session_data`, D-1036 points 1 and 2)
    return out


LABEL_MAX = 120      # PROVISIONAL: the longest default label (the hard cap of every form)


def _cut(text: str, room: int) -> str:
    return text if len(text) <= room else text[:max(room - 3, 0)] + "..."


def default_label(recipe_name: str, day: str, taken: Iterable[str] = ()) -> str:
    """The default label of a new session: "recipe name (session date)" (D-1707, D-1708, Eve 2026-12-23; words PROVISIONAL). THE one builder of the label.

    `day` is the day the session was made (`YYYY-MM-DD`, the first ten characters of its `created_at`), never the date of a data file. No file name is in the label: the files, their dates and
    hashes are in the register, on the session card and in the tooltip (`label_tooltip`). Unique (D-1709, PROVISIONAL): when the label is in `taken` (the labels of the sessions that already exist), the
    second and later get " (2)", " (3)" and so on, the first number that is free. A label over `LABEL_MAX` is cut in the recipe name, never in its date or its number. The user edits it afterwards."""
    name = str(recipe_name)

    def build(number: int) -> str:
        tail = f" ({day})" + ("" if number == 1 else f" ({number})")
        return _cut(name, LABEL_MAX - len(tail)) + tail
    return _numbered(build, taken)


def _numbered(build: Callable[[int], str], taken: Iterable[str]) -> str:
    """THE one numbering (D-1709): `build(n)` is the label with number n (1 = no number); the first one that is not in `taken` wins."""
    taken_set = {str(t).strip() for t in taken}
    number = 1
    while True:
        label = build(number)
        if label not in taken_set:
            return label
        number += 1


def unique_label(label: str, taken: Iterable[str]) -> str:
    """A label that is kept as it is (typed, or an imported session's own text) made different from `taken` only when it equals one (D-1708, D-1764): " (2)", " (3)", the first free number. An empty label stays empty.

    The number at the end of a label is our counter only when it continues a row that exists: "X (2)" when "X" is taken, "X (n)" when "X (n-1)" is taken. Then the name "X" is numbered on from 2
    (taken "X" and "X (2)", typed "X (2)": "X (3)"). In every other case the typed label is kept whole and gets its own number: a taken "Trial (2019)" becomes "Trial (2019) (2)", also when "Trial" exists."""
    if not (label or "").strip():
        return label
    taken_set = {str(t).strip() for t in taken}
    if label not in taken_set:
        return label
    base = label
    found = re.fullmatch(r"(.*\S) \(([2-9]|[1-9][0-9]+)\)", label)
    if found:
        stem, number = found.group(1), int(found.group(2))
        if (stem if number == 2 else f"{stem} ({number - 1})") in taken_set:
            base = stem
    return _numbered(lambda n: base if n == 1 else f"{base} ({n})", taken_set | {base})      # never the bare name: a typed clash gets a number


def labels_under(root: Path, skip: str | None = None) -> list[str]:
    """The labels of every session register under `root` (all recipes), except the folder named `skip` (a session an import is about to replace). A folder that cannot be read is not counted here: the session list tells the user about it."""
    out = []
    root = Path(root)
    if not root.exists():
        return out
    for path in root.glob(f"*/{REGISTER_FILE}"):
        if skip is not None and path.parent.name == skip:
            continue
        try:
            register = read_register(path.parent)
        except Exception:      # noqa: BLE001 - an unreadable register is told by the list, it has no label to compare with
            continue
        if register and (register.get("label") or "").strip():
            out.append(register["label"])
    return out


def label_tooltip(data_names) -> str:
    """The tooltip of a session label: every main data file with its date, one per line (the label holds no file name)."""
    return "\n".join(str(n) for n in data_names)


def audit_display_name(register: dict, audit: dict) -> str:
    """The name of an audit on screen: its own `name` when the user gave one, else "Audit of <session label>" (small point 4). Derived at display, never stored twice."""
    return audit.get("name") or f"Audit of {register.get('label') or register.get('session_id')}"


def new_register(recipe_id: str, recipe_sha256: str, files: Mapping, *, label: str | None = None, session_id: str | None = None, now: str | None = None,
                 recipe_name: str | None = None, source: str | None = None, intake: Mapping | None = None, recipe_copy: Mapping | None = None, taken_labels: Iterable[str] = ()) -> dict:
    """A new register for `recipe_id` on the data files `files` (`{table: {"path", "sha256"}}`). Revision 0: the first write makes it 1.

    `recipe_copy` (W2, D-0975): the record of the session's flat copy of its template (`recipe_copy.keep`); the session's recipe hash is then the copy's. A session's copy is made ONCE and
    never changes (no "update to the current template", D-0958).

    `label` None: the default label (`default_label` of `recipe_name`, else the recipe id, and the day `now`, made different from `taken_labels`, the labels of the existing sessions); "" is a label the user chose to leave empty."""
    now = now or now_iso()
    described = describe_files(files, source=source, intake=intake, now=now)
    main = {t: {**described[t], "stored": bool(described[t].get("copy_path"))} for t in main_tables(described)}      # `stored`: the session reads a copy in its own folder (W4a, `copy_path`)
    register: dict = {
        "schema_version": SESSION_FORMAT_VERSION,
        "session_id": session_id or new_session_id(),
        "revision": 0,
        "created_at": now,
        "last_used": now,
        "versions": av.current_versions(),      # W1: the app, polars and plotnine versions and the git commit the session was made with (D-0961); a save records its own
        "label": "",
        "data_analysis_recipe_id": recipe_id,
        "data_analysis_recipe_sha256": (recipe_copy or {}).get("sha256") or recipe_sha256,
        "recipe_copy": dict(recipe_copy) if recipe_copy else None,      # W2: the session's flat copy of its template (`recipe_copy.keep`); W4a: one file in the session folder, named by the template id
        "main_data": {"data_hash": main_data_hash_of(files), "files": main},
        "metadata_versions": [],
        "current_metadata_version": None,
        "audits": [],
        "current_audit": None,
        "events": [],
    }
    if METADATA_ID in described:
        register["metadata_versions"].append(_metadata_record("m1", described[METADATA_ID], now, metadata_tables(files), described))
        register["current_metadata_version"] = "m1"
    register["label"] = default_label(recipe_name or recipe_id, str(now)[:10], taken_labels) if label is None else label
    add_event(register, "created", now, metadata_version=register["current_metadata_version"])
    if recipe_copy:
        add_event(register, EVENT_RECIPE_COPY, now, recipe_sha256=recipe_copy.get("sha256"), kept=bool(recipe_copy.get("stored")),
                  detail=f"the template {recipe_id} was imported into this session as one flat file, the session's own copy (taken {str(recipe_copy.get('taken_at') or now)[:10]})")
    kept = [t for t, rec in main.items() if rec.get("stored")] + ([METADATA_ID] if (current_metadata(register) or {}).get("stored") else [])
    if kept:
        _event_data_kept(register, kept, now)
    return register


def _event_data_kept(register: dict, tables: list[str], now: str | None = None) -> None:
    """The event `data_kept` (S4 named it; S5 writes it for an upload): which tables the session reads from a copy the app kept, by name and date first."""
    words = []
    for table in tables:
        rec = current_metadata(register) if table == METADATA_ID else ((register.get("main_data") or {}).get("files") or {}).get(table)
        words.append(f"{table}: {file_words(rec)}")
    add_event(register, EVENT_DATA_KEPT, now, tables=list(tables), detail="kept by the app: " + "; ".join(words))


def note_stored(register: dict, intake: Mapping | None, now: str | None = None) -> list[str]:
    """Record that the session now reads a copy the app kept of a file it already recorded with the SAME hash (the same bytes uploaded again: the session is
    the same, M727, and from now on its data is kept). Returns the tables recorded; writes the event `data_kept` for them. A file of another hash is not this
    session's data and is never recorded here."""
    marked = []
    for table, rec in ((register.get("main_data") or {}).get("files") or {}).items():
        noted = (intake or {}).get(table) or {}
        if not rec.get("stored") and noted.get("copy_path") and noted.get("sha256") == rec.get("sha256"):
            rec["stored"], rec["copy_path"] = True, noted["copy_path"]
            marked.append(table)
    meta = current_metadata(register)
    noted = (intake or {}).get(METADATA_ID) or {}
    if meta is not None and not meta.get("stored") and noted.get("copy_path") and noted.get("sha256") == meta.get("sha256"):
        meta["stored"], meta["copy_path"] = True, noted["copy_path"]
        marked.append(METADATA_ID)
    if marked:
        _event_data_kept(register, marked, now)
    return marked


def current_metadata(register: dict) -> dict | None:
    """The record of the current metadata version, or None when the session has no metadata file."""
    want = register.get("current_metadata_version")
    return next((v for v in register.get("metadata_versions") or [] if v.get("id") == want), None)


def note_metadata(register: dict, files: Mapping, now: str | None = None, *, source: str | None = None, intake: Mapping | None = None) -> bool:
    """Record a change of the metadata file: when the metadata of `files` differs from the current version a new version and a `metadata_update` event are added (the session, its audits
    and its steps stay: the metadata is the part that is updated, M723 to M726). Returns True when something was recorded. A metadata of the same bytes as a version the session already has
    makes that version current again (S7). The rules of the update itself (the ids checked, the steps applied again, re-measured or set aside) are `app/modules/metadata_update.py` (S7)."""
    now = now or now_iso()
    cur = current_metadata(register)
    sharing = metadata_tables(files)
    if METADATA_ID not in files:
        if cur is None or cur.get("sha256") is None:
            return False
        new = {"original_name": None, "date": None, "size": None, "sha256": None, "source": None}      # the file is gone: recorded as a version with no file, never silently
    else:
        new = describe_files({METADATA_ID: files[METADATA_ID]}, source=source, intake=intake, now=now)[METADATA_ID]
    if cur is not None and cur.get("sha256") == new["sha256"]:
        return False
    sharing_files = describe_files({t: files[t] for t in sharing}, source=source, intake=intake, now=now) if sharing else {}      # D-1056
    versions = register.setdefault("metadata_versions", [])
    # S7: the same bytes are the same version. A view that reads a metadata the session already had (a reload reads the recipe's own file again, a Restore reads the copy of the
    # version its save was made on) makes that version current again, with an event, instead of a new version of the same file (PROVISIONAL, the builder's).
    known = next((v for v in versions if new["sha256"] and v.get("sha256") == new["sha256"]), None)
    if known is not None:
        if new.get("copy_path") and not known.get("copy_path"):
            known["stored"], known["copy_path"] = True, new["copy_path"]
        known["tables"] = sharing
        known["table_files"] = _metadata_record(known["id"], new, now, sharing, sharing_files).get("table_files", {})
        version_id = known["id"]
    else:
        version_id = f"m{len(versions) + 1}"
        versions.append(_metadata_record(version_id, new, now, sharing, sharing_files))
    register["current_metadata_version"] = version_id
    # D-1017: never silent: which version, why, and what it changes (the tables that read the metadata are built again; the steps are applied again by HOME, event `steps_reapplied`)
    where = source_words(new.get("source")) if new["sha256"] else "the metadata file is gone"
    file_now = f"{new.get('original_name') or 'no file'} ({new.get('date') or 'no date'})"
    why = (f"the metadata read now has the same bytes as version {version_id} ({file_now}), so {version_id} is the metadata of the session again; it was {where}"
           if known is not None else f"a new metadata file, {file_now}, {where}")
    add_event(register, "metadata_update", now, **{"from": cur.get("id") if cur else None, "to": version_id,
                                                  "old_sha256": cur.get("sha256") if cur else None, "new_sha256": new["sha256"],
                                                  "same_bytes_as": version_id if known is not None else None, "why": why,
                                                  "tables_rebuilt": [METADATA_ID] + sharing})
    return True


def copy_record(register: Mapping) -> dict | None:
    """The record of the session's flat copy of its template (W2), or None when the register has none."""
    rec = register.get("recipe_copy")
    return dict(rec) if isinstance(rec, Mapping) else None


def start_audit(register: dict, now: str | None = None, name: str | None = None) -> dict:
    """Start an audit in the register and make it the current one. It carries the explicit link to its original session (`audit_of`, M727) and the data it is made on
    (the main data hash and the metadata version at the time). Several audits per session are not decided: `audits` is a list, one is current."""
    now = now or now_iso()
    audits = register.setdefault("audits", [])
    audit = {
        "id": f"a{len(audits) + 1}",
        "name": name,      # None: shown as "Audit of <session label>" (`audit_display_name`)
        "audit_of": register["session_id"],
        "main_data_hash": register["main_data"]["data_hash"],
        "metadata_version": register.get("current_metadata_version"),
        "started": now,
        "who": WHO_NOT_RECORDED,
        "closed": None,
        "saves": [],
        "set_aside": [],
    }
    audits.append(audit)
    register["current_audit"] = audit["id"]
    add_event(register, "audit_started", now, audit=audit["id"])
    return audit


def current_audit(register: dict) -> dict | None:
    want = register.get("current_audit")
    return next((a for a in register.get("audits") or [] if a.get("id") == want), None)


def save_order(audit: Mapping):
    """The sort key of the save files of an audit, oldest first: the newest save is the last one the register names, whatever the clock said; a save the register does not name sorts before
    every named one, by its name. Restore and the import both read the newest save through this."""
    order = {Path(rel).name: n for n, rel in enumerate(audit.get("saves") or [])}
    return lambda name: (order.get(name, -1), name)


def audit_by_id(register: dict, audit_id: str) -> dict | None:
    return next((a for a in register.get("audits") or [] if a.get("id") == audit_id), None)


def data_problem(register: dict, current_files: Mapping | None) -> dict | None:
    """How the files on disk (`current_files`, `{table: {"path", "sha256"}}`) differ from the MAIN data of the register, or None when they are the same data.

    Compared: the hash of the main data of `current_files` with the hash recorded in the register, AND the recorded hash with the one recomputed from the recorded per-file
    hashes (a record that was edited, or that is not consistent, is not trusted). The metadata is not compared: it is updatable. Returns `{"reason": ..., "tables": [...]}`:
    `reason` is "missing" (no files to compare), "record" (the record is not consistent) or "differs"; `tables` are the main tables whose file differs, added or missing.
    """
    main = (register.get("main_data") or {})
    recorded = main.get("files") or {}
    recorded_hash = main.get("data_hash") or ""
    if not current_files or not recorded_hash:
        return {"reason": "missing", "tables": []}
    if batch_hash_of({t: _sha_of(recorded[t]) for t in sorted(recorded)}) != recorded_hash:
        return {"reason": "record", "tables": sorted(recorded)}
    if main_data_hash_of(current_files) == recorded_hash:
        return None
    now_tables = main_tables(current_files)
    differing = [t for t in sorted(set(recorded) | set(now_tables))
                 if _sha_of(recorded.get(t) or {}) != (_sha_of(current_files[t]) if t in current_files else "")]
    return {"reason": "differs", "tables": differing}


# ----------------------------------------------------------------------------------------------------------------------
# Reading and writing
# ----------------------------------------------------------------------------------------------------------------------

def register_path(session_dir: Path) -> Path:
    return Path(session_dir) / REGISTER_FILE


def change_token(register: dict) -> tuple:
    """What a page holds of a session: the current audit, its newest save and the metadata version. Read from the record itself, never from a clock; a label, an event or a
    record of use does not change it."""
    audit = current_audit(register) or {}
    saves = audit.get("saves") or []
    return (audit.get("id"), saves[-1] if saves else None, register.get("current_metadata_version"))


_HELD_ERRNOS = (errno.EAGAIN, errno.EACCES, errno.EWOULDBLOCK, errno.EDEADLK)      # what a lock held by somebody else raises (POSIX flock, Windows msvcrt)


def _lock_file(path: Path):
    """The lock file, opened so that a lock can be taken on it. The file another user of the computer made may give no right to write: a lock needs none, so it is then opened for reading."""
    try:
        return open(path, "a+b")
    except PermissionError:
        return open(path, "rb")


@contextmanager
def save_lock(root: Path):
    """Yields True when the lock is held, False when the file system gives none (then nothing waits and the save goes on).

    One save at a time in the sessions folder `root`, over all processes of this computer, so that "did somebody else write?" and the write are one action. An operating system
    lock: on a network folder shared by several computers it holds only where the file system passes locks on."""
    with _lock_file(Path(root) / SAVE_LOCK_FILE) as handle:
        locked = False
        end = time.monotonic() + SAVE_LOCK_WAIT_SECONDS
        while True:
            try:
                if fcntl is not None:
                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                else:                   # pragma: no cover - Windows
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                locked = True
                break
            except OSError as exc:
                if exc.errno not in _HELD_ERRNOS:
                    break                # this file system gives no lock: the caller still checks that the session is the newest, and says that no lock was taken
                if time.monotonic() >= end:
                    raise TimeoutError(f"another copy of the app has held the sessions folder for {SAVE_LOCK_WAIT_SECONDS:g} seconds") from None
                time.sleep(0.05)
        try:
            yield locked
        finally:
            if fcntl is None and locked:           # pragma: no cover - Windows (POSIX lets go when the file is closed)
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def read_register(session_dir: Path, label: str = "") -> dict | None:
    """The register of a session folder, or None when there is none. A register of another format number is refused as a whole (`LegacySessionError`, D-0312); a file that is not a mapping
    raises ValueError. `label` names the session in the refusal."""
    path = register_path(session_dir)
    if not path.exists():
        return None
    where = f"{label or 'Session ' + Path(session_dir).name} ({REGISTER_FILE})"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise SessionFileRefused(f"a file of the session is damaged: {where} cannot be read") from exc      # PROVISIONAL words
    if not isinstance(data, dict):
        raise SessionFileRefused(f"{where} is not a session file: it holds {type(data).__name__}, not the record of a session.")
    from app.modules.renamed_keys import legacy_session_problem      # a file with the current number and keys from before the rename names its fix (ADR-091)
    problem = session_format_problem(data, where) or legacy_session_problem(data, where)
    if problem:
        raise LegacySessionError(problem)
    recorded = data.get("session_id")
    if recorded != Path(session_dir).name:
        raise RegisterFolderMismatch(
            f"{where}: this session folder was copied or renamed by hand (the session inside is called {str(recorded)[:60]!r}), so it cannot be opened. "
            "Delete it here, and keep the original folder under its own name.")      # PROVISIONAL wording
    return data


class SessionsFolderAway(Exception):
    """The sessions folder itself cannot be reached (a drive or network folder away): nothing is written. Its text is the line for the user."""


def folder_away_words(sessions_root: Path) -> str | None:
    """The line for the user when the sessions folder itself cannot be reached, else None. The app makes that folder when it starts, so a folder that is not there is away, and
    says nothing about the sessions in it (PROVISIONAL words). The line names the folder by its role: its path says nothing to the user of a server, and it goes to the app's own log."""
    root = Path(sessions_root)
    try:
        if stat.S_ISDIR(root.stat().st_mode):
            return None
        error: OSError = NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), str(root))
    except OSError as exc:
        error = exc
    logging.getLogger(__name__).warning("The folder of the sessions cannot be reached: %s (%s)", root, error)
    reason, remedy = reason_words(error)
    return notice(f"The folder of the sessions cannot be reached: {reason}. Nothing was saved or written", remedy)


def is_deleted(sessions_root: Path, session_id: str) -> bool:
    """True when the sessions folder is there and the session has no record: it was deleted (another tab, another copy of the app, or by hand), and nothing of it is written again (D-0683, D-0982). False when
    the record cannot be looked at (no right to the folder): that is not a deletion, and the write that follows says what is wrong. False too for a name that is not one folder
    name: the writer refuses the name itself."""
    name = str(session_id)
    if name in ("", ".", "..") or Path(name).name != name or folder_away_words(sessions_root):
        return False
    try:
        register_path(Path(sessions_root) / str(session_id)).stat()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def write_register(session_dir: Path, register: dict) -> dict:
    """Write the register atomically (a temporary file in the same folder, then a replace) and add 1 to its revision.

    The revision of `register` is the one it was READ at (0 for a new register). When the file on disk holds another revision, someone else wrote it in between and `StaleRegister` is
    raised: nothing is written. Returns the register as written. (The check and the replace are two steps: two processes that write in the same instant are not covered, which is the
    one-user-place assumption of the deployment.)
    """
    session_dir = Path(session_dir)
    path = register_path(session_dir)
    expected = int(register.get("revision") or 0)
    if expected == 0:
        session_dir.mkdir(parents=True, exist_ok=True)      # only for a new register: a session that was deleted is not made again
    if path.exists():
        try:
            on_disk = int(json.loads(path.read_text(encoding="utf-8")).get("revision") or 0)
        except Exception:
            on_disk = None
        if on_disk is not None and on_disk != expected:
            raise StaleRegister(f"The session {session_dir.name} changed on disk (revision {on_disk}, this write was made on revision {expected}).")
    elif expected != 0:
        raise StaleRegister(f"The session {session_dir.name} is no longer on disk (this write was made on revision {expected}).")
    out = {**register, "revision": expected + 1, "last_used": now_iso()}      # `last_used`: when the register was last written (the panel of later slices sorts and warns by it)
    tmp = session_dir / f".{uuid.uuid4().hex[:8]}.tmp"      # short (D-1115)
    try:
        tmp.write_text(json.dumps(out, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return out


def update_register(session_dir: Path, change: Callable[[dict], object], *, create: dict | None = None, tries: int = 3) -> tuple[dict, object]:
    """Read the register, apply `change(register)` (it edits the dict and may return a value) and write it; on a stale write read again and apply the change again (up to `tries`).

    `create`: the register to write when the folder has none yet (the change is applied to it too). Returns `(register as written, what change returned)`.
    """
    last = None
    for _ in range(max(1, tries)):
        register = read_register(session_dir)
        if register is None:
            if create is None:
                raise FileNotFoundError(f"The session {Path(session_dir).name} has no record ({REGISTER_FILE}).")
            register = json.loads(json.dumps(create))
        result = change(register)
        try:
            return write_register(session_dir, register), result
        except StaleRegister as exc:
            last = exc
    raise last


def registers_of_recipe(root: Path, recipe_id: str, skipped: list | None = None) -> list[dict]:
    """The registers under `root` of this recipe, whatever their data, the one touched last first. `skipped` collects what was not used, as in `find_registers`."""
    found = []
    root = Path(root)
    if not root.exists():
        return found
    for path in root.glob(f"*/{REGISTER_FILE}"):
        try:
            register = read_register(path.parent)
        except Exception as exc:
            if skipped is not None:
                skipped.append({"session_id": path.parent.name, "reason": str(exc) or type(exc).__name__})
            continue
        if register is None or register.get("data_analysis_recipe_id") != recipe_id:
            continue
        found.append(register)
    found.sort(key=lambda r: sort_key((r.get("events") or [{}])[-1].get("at", "") or r.get("created_at", "")), reverse=True)
    return found


def copy_content_of(register: Mapping) -> str | None:
    """The content hash of the register's own copy of its template (`recipe_copy.content_sha256`, comments ignored: D-0979), or None when the register records none."""
    return ((register.get("recipe_copy") or {}).get("content_sha256")) or None


def find_registers(root: Path, recipe_id: str, main_data_hash: str, skipped: list | None = None, content_sha256: str | None = None) -> list[dict]:
    """The registers under `root` (the sessions folder) of this recipe on this main data, the one touched last first.

    D-1062: a session is ONE template content plus ONE set of main data. With `content_sha256` only the registers whose copy of the template has that content are handed out (a register that
    records no content is not: it is never taken for the template as it is now). Without it the content is not asked (the session list, the callers that have no template at hand).

    A folder that cannot be read, that holds a file of another format or whose recorded id is not its folder name is never handed out. It is not skipped in silence: when `skipped` is a
    list, each one is added to it as `{"session_id": folder name, "reason": plain line}` so that the caller can tell the user (the session panel lists them too).
    """
    return [r for r in registers_of_recipe(root, recipe_id, skipped) if (r.get("main_data") or {}).get("data_hash") == main_data_hash
            and (content_sha256 is None or copy_content_of(r) == content_sha256)]


def found_on_disk(earlier: dict, now_files: Mapping) -> list[dict]:
    """What the files found at the recipe's place are, against the register `earlier` of the same recipe: the main tables whose file there is NOT the one the register recorded.

    `now_files` is `describe_files` of the files now on disk (it carries the source). A table counts when the register recorded it, the file now has another sha256, and the file now
    was not written by an upload (an upload is a change the user made in the app; this is for a file changed outside it). Returns `[{"table", "recorded": record, "found": record}]`,
    sorted by table; empty when nothing differs. The metadata is not compared (it is updatable, M723). One detector for "the file there is not the one of the session": it uses the
    same per-file hashes as `data_problem`.
    """
    problem = data_problem(earlier, now_files)      # the S1 detector: the hash of the main data and the per-file hashes
    if problem is None or problem["reason"] != "differs":
        return []
    recorded = ((earlier.get("main_data") or {}).get("files") or {})
    out = []
    for table in problem["tables"]:
        found = now_files.get(table)
        if table not in recorded or not found or not found.get("sha256") or found.get("source") == SOURCE_UPLOADED:
            continue
        out.append({"table": table, "recorded": dict(recorded[table]), "found": dict(found)})
    return out


# ----------------------------------------------------------------------------------------------------------------------
# The index of the sessions (S3). NEVER THE TRUTH: the registers are. A missing, corrupt, older or stale index is rebuilt from them.
# ----------------------------------------------------------------------------------------------------------------------

INDEX_FILE = "index.json"
INDEX_FORMAT = 1      # PROVISIONAL


def index_path(root: Path) -> Path:
    return Path(root) / INDEX_FILE


def folder_size(folder: Path) -> int:
    """The bytes of every file under `folder` (a file that vanishes while it is counted counts 0)."""
    total = 0
    for path in Path(folder).rglob("*"):
        try:
            if path.is_file():
                total += path.stat().st_size
        except OSError:
            continue
    return total


def _index_entry(register: Mapping, folder: Path, size: int) -> dict:
    main = register.get("main_data") or {}
    return {"revision": int(register.get("revision") or 0), "recipe_id": register.get("data_analysis_recipe_id", ""),
            "main_data_hash": main.get("data_hash", ""), "label": register.get("label", ""), "last_used": register.get("last_used", ""),
            "created_at": register.get("created_at", ""), "metadata_version": register.get("current_metadata_version"), "size": size}


def read_index(root: Path) -> dict | None:
    """The index on disk, or None when it is missing, unreadable, not a mapping, of another format number or without its `sessions` mapping. No error: the caller rebuilds it."""
    try:
        data = json.loads(index_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("format") != INDEX_FORMAT or not isinstance(data.get("sessions"), dict):
        return None
    return data


def build_index(root: Path, previous: dict | None = None, skipped: list | None = None) -> dict:
    """The index of the registers under `root`, made by reading them. An entry of `previous` is reused only when its revision equals the register's AND it holds a size (the size is the
    slow part: a walk of the folder). A folder with no register, with a refused or unreadable one, is not in the index; with `skipped` a list it is added as in `find_registers`."""
    old = (previous or {}).get("sessions") or {}
    sessions: dict = {}
    root = Path(root)
    if root.exists():
        for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
            try:
                register = read_register(folder)
            except Exception as exc:
                if skipped is not None:
                    skipped.append({"session_id": folder.name, "reason": str(exc) or type(exc).__name__})
                continue
            if register is None:
                continue
            kept = old.get(folder.name)
            if isinstance(kept, dict) and kept.get("revision") == int(register.get("revision") or 0) and isinstance(kept.get("size"), int):
                size = kept["size"]
            else:
                size = folder_size(folder)
            sessions[folder.name] = _index_entry(register, folder, size)
    return {"format": INDEX_FORMAT, "sessions": sessions}


def refresh_index(root: Path, skipped: list | None = None, *, write: bool = True) -> dict:
    """The index made right now from the registers; written to `index.json` when it differs from the one on disk (atomic). Never raises for a file that cannot be written: the index is
    for speed and for the maintenance views; the in-memory result is the answer and `index_write_problem` is None or one plain line.

    Returns the index; the key `index_write_problem` is added to it (not stored) so that the caller can tell the user (D-0050)."""
    previous = read_index(root)
    index = build_index(root, previous, skipped)
    problem = None
    if write and previous != index:
        tmp = Path(root) / f".{uuid.uuid4().hex[:8]}.tmp"      # short (D-1115)
        try:
            tmp.write_text(json.dumps(index, indent=2), encoding="utf-8")
            os.replace(tmp, index_path(root))
        except OSError as exc:
            problem = f"The index of the sessions could not be written ({exc.strerror or exc}); it is rebuilt from the sessions each time."
        finally:
            tmp.unlink(missing_ok=True)
    return {**index, "index_write_problem": problem}


def sessions_of(index: Mapping, recipe_id: str, main_data_hash: str) -> list[str]:
    """The session ids the index lists for this recipe on this main data. The index can be stale: the register is read before it is used."""
    return sorted(sid for sid, e in (index.get("sessions") or {}).items() if e.get("recipe_id") == recipe_id and e.get("main_data_hash") == main_data_hash)
