"""Data Import and the session (S8): what an Apply of other MAIN data does to the session, told BEFORE anything is kept.

A session is the recipe on ONE main dataset (M727). Main data is every table except the metadata. An upload of files that change the main data therefore does not
change the session the view is on: HOME's sync (S1) finds or makes the register of the recipe on the new main data, and the audit steps of the earlier data stay in
the earlier session (set aside in memory under its id, not applied to the new data). S8 adds only the informing step: before Apply the user is told this, in plain words,
and confirms or cancels (design `session_register.md` section 4, state table row "Upload other MAIN data"; M722, M723, M727). Cancel writes nothing.

This module is pure (no Shiny, nothing written): it works out, from the files the view reads now and the files the Apply would make it read, whether the main data
change, which register of the recipe is already on the new data (the same data uploaded twice reopens that session, D-0723), and the words of the dialog.

What is NOT this case: an upload of the metadata only (the metadata is the one part with versions inside a session: slice S7, not built; Apply is as it was) and an
upload whose main data are the bytes the view already reads (no change: no dialog).

Consumed by: app/handlers/data_import_handlers.py. If deleted: an upload of other main data moves the view to another session without a word before Apply.
"""
from __future__ import annotations

# @deps
# provides: function:import_impact, function:hashes_of_uploads, class:ImportImpact, function:dialog_title, function:dialog_lines, function:partial_lines, constant:PARTIAL_TITLE, constant:PARTIAL_CONFIRM_LABEL, constant:CONFIRM_LABEL, constant:CONFIRM_LABEL_REOPEN, constant:CANCEL_LABEL
# consumes: app/modules/session_data.py (sha256_of), app/modules/session_register.py (main_data_hash_of, main_tables, find_registers, file_words, METADATA_ID)
# consumed_by: app/handlers/data_import_handlers.py, app/tests/test_data_import_session.py
# doc: .claude/design/session_register.md#4, .claude/design/spaces/HOME.md section 16, D-0720, D-0723
# @end_deps

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

from app.modules import session_data
from app.modules import session_register as sr

# PROVISIONAL words (S8): the buttons of the dialog
CONFIRM_LABEL = "Apply: start a new session"
CONFIRM_LABEL_REOPEN = "Apply: go to that session"
CONFIRM_LABEL_SEVERAL = "Apply: then choose a session"
CANCEL_LABEL = "Cancel: change nothing"
# PROVISIONAL words: the question about a metadata file that holds only some values of the data (D-1912)
PARTIAL_TITLE = "The metadata file matches only part of the data"
PARTIAL_CONFIRM_LABEL = "Apply: take the file"


@dataclass(frozen=True)
class ImportImpact:
    """What one Apply would do to the session.

    `new_session`: the main data the view would read after the Apply differ from the main data it reads now (another session on the same recipe). `changed`: the main tables
    whose file changes, each with the name it was uploaded under (`(table, uploaded name)`, sorted by table). `metadata_too`: the same Apply also carries the metadata (it
    goes into the session of the new data; the metadata update rules are slice S7, not built). `reopens`: the register already made on exactly that recipe and main data (the
    same other data uploaded twice reopens it, D-0723), or None when the Apply makes a new session. `earlier_label`: the name of the session the view is on, when it is known.
    `unknown_now`: the files the view reads now could not be read, so nothing can be said about what changes (the dialog then says so and is shown).
    """
    new_session: bool
    changed: tuple[tuple[str, str], ...] = ()
    metadata_too: bool = False
    reopens: dict | None = None
    earlier_label: str = ""
    unknown_now: bool = False
    new_main_hash: str = ""
    skipped: tuple[str, ...] = field(default_factory=tuple)
    several: int = 0      # item 633: how many sessions already hold exactly this data, when more than one: the Apply opens none of them

    @property
    def asks(self) -> bool:
        """True when the user is asked before the Apply."""
        return self.new_session


def hashes_of_uploads(verdicts: Iterable) -> dict[Path, str]:
    """The sha256 of the temporary file of each accepted candidate (the hash `session_data.put` will take at keeping, the same bytes). Reads the files; writes nothing."""
    return {v.tmp_path: session_data.sha256_of(v.tmp_path) for v in verdicts if v.ok}


def import_impact(current_files: Mapping | None, verdicts: Iterable, upload_hashes: Mapping[Path, str], *, recipe_id: str,
                  sessions_root: Path | None = None, earlier_label: str = "", content_sha256: str | None = None) -> ImportImpact:
    """What the Apply of these (accepted) verdicts does to the session.

    `current_files` is `{table: {"sha256": ...}}` of the files the view reads now (`session_manager.files_now`), or None when they could not be read. The files after the Apply are the
    current ones with every table of each verdict (the assigned table and the tables that share its usual file) replaced by the upload. The main data change when the hash of the main
    files after differs from the one before (`session_register.main_data_hash_of`, the very function the register is looked up with), so a file of the same bytes changes nothing.
    `content_sha256` (D-1062) is the content of the template the view runs: the session the dialog says it reopens is the one of THIS template content on the new data (None: not asked).
    A view that reads no main file yet (a recipe that waited for its data) has no earlier session: nothing is asked.
    """
    verdicts = [v for v in verdicts if v.ok]
    uploaded = {table: (v.tmp_path, v.name) for v in verdicts for table in v.tables}
    metadata_too = sr.METADATA_ID in uploaded
    meta_tmp = uploaded[sr.METADATA_ID][0] if metadata_too else None
    if current_files is None:
        # D-1018: a table that gets the same file as the metadata reads the metadata file: it is metadata for the identity of the session
        main = tuple(sorted((t, uploaded[t][1]) for t in uploaded if t != sr.METADATA_ID and uploaded[t][0] != meta_tmp))
        return ImportImpact(new_session=bool(main), changed=main, metadata_too=metadata_too, earlier_label=earlier_label, unknown_now=True)
    if not sr.main_tables(current_files):
        return ImportImpact(new_session=False, metadata_too=metadata_too)
    after = {table: {"sha256": str((current_files.get(table) or {}).get("sha256") or "")} for table in current_files}
    before = {table: dict(rec) for table, rec in after.items()}
    for table, (tmp, _name) in uploaded.items():
        after[table] = {"sha256": upload_hashes[tmp]}
    # D-1018: the main data are the tables that are main AFTER the Apply (a table that reads the metadata file is metadata for the identity, `session_register.main_tables`)
    main_after = set(sr.main_tables(after))
    changed = [(table, name) for table, (tmp, name) in uploaded.items()
               if table in main_after and upload_hashes[tmp] != before.get(table, {}).get("sha256")]
    if not changed:
        return ImportImpact(new_session=False, metadata_too=metadata_too)
    new_hash = sr.main_data_hash_of(after)
    reopened, several = None, 0
    skipped: list = []
    if sessions_root is not None:
        found = sr.find_registers(Path(sessions_root), recipe_id, new_hash, skipped, content_sha256=content_sha256)
        reopened = found[0] if len(found) == 1 else None
        several = len(found) if len(found) > 1 else 0
    return ImportImpact(new_session=True, changed=tuple(sorted(changed)), metadata_too=metadata_too, reopens=reopened, several=several, earlier_label=earlier_label,
                        new_main_hash=new_hash, skipped=tuple(s.get("session_id", "") for s in skipped))


def dialog_title(impact: ImportImpact) -> str:
    """PROVISIONAL words."""
    if impact.several:
        return "Several sessions already hold this data"
    return "This opens the session of this data" if impact.reopens else "This starts a new session"


def partial_lines(compared: Iterable[str]) -> list[str]:
    """The plain lines of the question about a metadata file that holds only some values of the data (PROVISIONAL words): the numbers, then what a yes and a no do."""
    return [*compared, "Nothing has been kept yet. Take the file if these values are meant to be without metadata; else cancel and correct the file."]


def dialog_lines(impact: ImportImpact, compared: Iterable[str] = ()) -> list[str]:
    """The plain lines of the dialog before Apply, in reading order (PROVISIONAL words): what the files are, what happens to the session, what stays, what to do to come back."""
    tables = ", ".join(f"{name} (for {table})" for table, name in impact.changed)
    earlier = f"the session '{impact.earlier_label}'" if impact.earlier_label else "the session of the earlier data"
    lines = [f"These files are other main data than the session you are on reads: {tables}."]
    if impact.reopens:
        label = impact.reopens.get("label") or impact.reopens.get("session_id") or "that session"
        lines.append(f"This template already has a session on exactly this data: '{label}'. Apply opens it; the audit steps it saved are not applied until you restore them in the Session panel.")
    elif impact.several:
        lines.append(f"This template already has {impact.several} sessions on exactly this data. Apply reads the files and opens none of them: you then continue one, or start a new one, in the list of sessions.")
    else:
        lines.append("This starts a new session from the template in the list.")
    lines.append(f"Your audit stays in {earlier}: its steps are not applied to the new data and nothing in it is changed.")
    if impact.metadata_too:
        lines.append("The metadata file of this Apply is used by the new session too.")
    if impact.unknown_now:
        lines.append("The app could not read the files the session reads now, so it cannot tell whether these files differ from them.")
    lines.extend(compared)      # what the metadata holds of the data's values: the user decides on this dialog, there is no second one
    lines.append("The app keeps a copy of each file; your own files are not changed. You can come back to any session in the Session panel.")
    return lines
