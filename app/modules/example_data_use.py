"""The example data of a template, taken into a session (slice W4b of `.claude/design/session_workspace.md`; D-1022, D-0966, D-0967, D-0968, D-0970, D-0764, D-1034).

What a HOME user needs: a template names no data of its own in the session; its example data is listed in `<template id>.data.yaml` next to it (`utils.example_data`).
Before the first run on that example data HOME says it is example data, not the user's own, and asks "Replace it" or "Continue" (D-0967). "Continue" COPIES every listed
file that is there into the view's intake folder with the copy function of the uploads (`session_data.put`, origin "example", the listed path recorded), and the view reads
those copies; HOME's sync then makes the session and copies them into the session's own folder (`take_into_session`, W4a), so the session reads only its copies (D-1034).
The listed files are only read: never moved, changed or touched (D-0720). A listed file that is not there is named and nothing is imported for that table (D-0764); a table
the file lists no file for waits for an upload, named. A header-only file is a valid table with no rows (D-0970, D-0745).

When a session of this template on exactly these example files already exists (the same template and the same set of files, D-0999, D-0723), the view reads that session's
copies at once and is not asked again: the first run on this example data has happened (PROVISIONAL reading, the builder's; the owner has not seen it).

Pure: no Shiny. Consumed by: app/handlers/example_data_handlers.py (the question and its answers), app/tests/test_example_data_session.py.

PROVISIONAL (the builder's): every sentence; the reading of "first run" above; "Replace it" holds for the template while it stays chosen in the view.

# @deps
# provides: class:ExampleTaken, function:take_example_data, function:copy_listed, function:session_on_listing, function:example_session, function:follow_example_session, function:notice_lines, constant:QUESTION, constant:QUESTION_CONTINUE_ONLY, function:can_replace, function:has_example_data, function:made_on_earlier_example
# consumes: app/modules/session_data.py (put, session_files_of_register), libs/utils/src/utils/id_completion.py (METADATA_ID), app/modules/orchestrator.py (example_data_of, intake_dir, set_session_files), app/modules/session_register.py (SOURCE_EXAMPLE), libs/utils/src/utils/table_keys.py (dataset_file_hashes)
# consumed_by: app/handlers/example_data_handlers.py, app/handlers/recipe_gate_handlers.py, app/handlers/session_list_handlers.py, app/modules/pipeline_data.py, app/tests/test_example_data_session.py
# doc: .claude/design/session_workspace.md (W4), .claude/design/session_register.md (section 9o), .claude/knowledge/decision_ledger.md (D-1022, D-0966, D-0967)
# @end_deps
"""
from __future__ import annotations

import functools
from dataclasses import dataclass, field
from pathlib import Path

from app.modules import session_data
from app.modules.session_register import SOURCE_EXAMPLE, current_metadata
from utils.id_completion import METADATA_ID
from utils.table_keys import dataset_file_hashes

# PROPOSED words of the design page (`session_workspace.md` section 1), PROVISIONAL
QUESTION = "This session uses example data from the template. It is not your own data. Replace it or continue."
# where "Replace it" is not offered (PROVISIONAL)
QUESTION_CONTINUE_ONLY = "This session uses example data from the template. It is not your own data. Choose Continue to use it."


def can_replace(is_enabled) -> bool:
    """True when the user can put their own files in the place of the example data: data files AND metadata can be uploaded. With the metadata upload alone the tables of
    data would wait for a file that no one can give."""
    return bool(is_enabled("data_ingestion_enabled") and is_enabled("metadata_ingestion_enabled"))


@dataclass
class ExampleTaken:
    """What "Continue" took: the copies per table (`imported`), and per table the reason nothing was imported for it (`not_imported`: a listed file that is not there or is
    refused, a table the file lists no file for), and the problems of the example-data file itself."""
    imported: dict = field(default_factory=dict)
    not_imported: dict = field(default_factory=dict)
    problems: tuple = ()


def _example(orchestrator, recipe_id: str):
    return orchestrator.example_data_of(recipe_id)


def has_example_data(orchestrator, recipe_id: str) -> bool:
    """True when the template has example data a session can take: its example-data file lists at least one file that can be used."""
    return orchestrator.example_data_file(recipe_id).is_file() and bool(_example(orchestrator, recipe_id).usable_entries)


@functools.lru_cache(maxsize=256)
def _hash_of(path: str, size: int, mtime_ns: int, ctime_ns: int, inode: int) -> str:
    """The content hash of a file, read once while the file is untouched: the other arguments are its stamp and only key the memory."""
    return dataset_file_hashes({"file": path})["file"]


def _content_now(path) -> str:
    """The content hash of a listed file as it is now, "" when it cannot be read."""
    try:
        stat = Path(path).stat()
        return _hash_of(str(path), stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino)
    except OSError:
        return ""


def made_on_earlier_example(register: dict, example) -> bool:
    """True when a file the session copied from the example data differs, by content, from the file the example data (`utils.example_data.ExampleData`, read now) lists for that
    table: changed, no longer there or no longer listed. The hash of the session's copy is the one its register holds. A file the user uploaded is never compared. An
    example-data file that cannot be read says nothing, so nothing is marked."""
    if example.found and example.problems and not example.entries:
        return False
    records = dict((register.get("main_data") or {}).get("files") or {})
    metadata = current_metadata(register)
    if metadata is not None:
        records[METADATA_ID] = metadata
    for table, record in records.items():
        if record.get("source") != SOURCE_EXAMPLE:
            continue
        entry = example.entries.get(table)
        if entry is None or not entry.usable or _content_now(entry.path) != record.get("sha256"):
            return True
    return False


def take_example_data(orchestrator, recipe_id: str) -> ExampleTaken:
    """"Continue": copy every usable listed file of the template's example data into the view's intake folder (one copy per distinct file, D-1036 point 3) and make the view
    read those copies (the per-session mapping). Raises OSError when a copy cannot be made: nothing of the mapping changes then. The listed files are only read (D-0720)."""
    example = _example(orchestrator, recipe_id)
    taken = ExampleTaken(problems=tuple(example.problems))
    for table, entry in example.entries.items():
        if not entry.usable:
            taken.not_imported[table] = entry.problem
    for table in example.unlisted:
        taken.not_imported.setdefault(table, "the example-data file lists no file for it")
    taken.imported = copy_listed(orchestrator, recipe_id, example.usable_entries, SOURCE_EXAMPLE)
    return taken


def copy_listed(orchestrator, recipe_id: str, entries: dict, origin: str) -> dict:
    """THE copy of listed data files into a session, shared by the example data (origin "example", W4b) and a pipeline's handoff (origin "pipeline", W6): every file of
    `entries` ({table: usable `utils.example_data.ExampleEntry`}) is copied into the view's intake folder with the copy function of the uploads (one copy per distinct file,
    D-1036 point 3; the origin kind and the listed path recorded on each copy), and the view reads those copies (the per-session mapping). Returns {table: SessionFile}. Raises
    OSError when a copy cannot be made: nothing of the mapping changes then. The listed files are only read (D-0720)."""
    intake = getattr(orchestrator, "intake_dir", None)
    if intake is None:
        raise OSError("this view has no intake folder, so the listed data cannot be copied")
    made: dict[Path, session_data.SessionFile] = {}
    imported: dict = {}
    for table, entry in entries.items():
        source = Path(entry.path)
        if source.resolve() not in made:
            made[source.resolve()], _ = session_data.put(intake, source, source.name, source.suffix or ".tsv", origin=origin, original_path=entry.from_project or entry.text)
        imported[table] = made[source.resolve()]
    if imported:
        orchestrator.set_session_files(recipe_id, {**orchestrator.session_files(recipe_id), **imported})
    return imported


def example_session(orchestrator, session_manager, recipe_id: str):
    """The register of the session of this template on exactly its example files as they are now (read only; D-0999), or None: no session yet, a listed file not usable
    (then no session can be on all of them), no sessions folder. Raises `DuplicateSessions` (an error state, told plainly)."""
    from app.modules import recipe_copy as rc
    return session_on_listing(session_manager, recipe_id, _example(orchestrator, recipe_id), rc.template_content_sha256(orchestrator, recipe_id))


def session_on_listing(session_manager, recipe_id: str, example, content_sha256: str | None = None):
    """The register of the session of `recipe_id` on exactly the files `example` lists (an `utils.example_data.ExampleData`: the example data of the template, or a pipeline's
    handoff, W6), as they are now (read only; D-0999), or None: no session yet, a listed file not usable, no sessions folder. Raises `DuplicateSessions`."""
    if session_manager is None or not getattr(session_manager, "writable", False):
        return None
    if not example.found or example.problems or example.unlisted or not example.entries or any(not e.usable for e in example.entries.values()):
        return None
    hashes = dataset_file_hashes({t: e.path for t, e in example.entries.items()})
    register = session_manager.find_session(recipe_id, {t: {"path": str(e.path), "sha256": hashes[t]} for t, e in example.entries.items()}, content_sha256)
    if register is None or not holds_all_copies(register):
        return None      # a session that read the files at their place (made before W4b) is not followed: "Continue" copies them in, the same session (`note_stored`)
    return register


def holds_all_copies(register: dict) -> bool:
    """True when the session holds its own copy of every main data file and of its current metadata (W4a, `copy_path`)."""
    from app.modules.session_register import current_metadata
    files = ((register.get("main_data") or {}).get("files") or {}).values()
    meta = current_metadata(register)
    return all(r.get("stored") and r.get("copy_path") for r in files) and (meta is None or bool(meta.get("stored") and meta.get("copy_path")))


def follow_example_session(orchestrator, session_manager, recipe_id: str, register: dict) -> dict:
    """The view reads the copies the session holds of its example data (its own folder, W4a). Returns the mapping set."""
    own = session_data.session_files_of_register(register, session_manager.folder_of(register["session_id"]))
    orchestrator.set_session_files(recipe_id, own)
    return own


def notice_lines(example) -> list[str]:
    """The lines of the question under its first sentence: each table with the file the example data names for it (and its comment), or why nothing would be imported for it;
    then the problems of the example-data file (PROVISIONAL words)."""
    lines = []
    for table, entry in example.entries.items():
        comment = f" ({entry.comment})" if entry.comment else ""
        lines.append(f"{table}: {entry.text}{comment}" if entry.usable else f"{table}: nothing would be imported: {entry.problem}")
    lines += [f"{table}: the example data lists no file for this table; it waits for your upload" for table in example.unlisted]
    return lines + list(example.problems)


def taken_words(taken: ExampleTaken, session_opens: bool = True) -> str:
    """The one plain notice after "Continue" (PROVISIONAL words): how many tables were imported, and each table for which nothing was imported, with why. `session_opens` False
    (`session_choice.opens_no_session`): nothing is said to be in a session; "" when there is then nothing to say (HOME's own line says why no session is opened)."""
    said = [f"The example data was copied into this session for {len(taken.imported)} table(s); your own files and the template's files were not changed."] if session_opens else []
    if taken.not_imported:
        said.append("Nothing was imported for: " + "; ".join(f"{t} ({why})" for t, why in taken.not_imported.items()) + ". Each of these tables waits for its file.")
    return " ".join(said + list(taken.problems))
