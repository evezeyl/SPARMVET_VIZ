"""Data Import check (HOME, Data Import panel): what a file must be to become the data of a dataset in this session, and where it is kept.

What the HOME user needs: the panel must not accept a file that the next build cannot read, and must not refuse a file the engine
reads (the file with the recipe's own headers). A file is accepted when BOTH hold: (1) its name has the format of the file the dataset
is read from (`.tsv` for a tab-separated dataset, `.parquet` for a Parquet one; this is a rule of the panel, by name, so a tab-separated
file named `.txt` or `.csv` is refused though the engine could read its content), and (2) the ingestion reads ALL of it for that
dataset (`ingestion.ingestor.ingest_file`: one full read with the engine's own code: exact `original_name` headers, declared types,
`strip`, `null_values`, every row, every declared column). The check is not a second copy of the content rule: it runs the ingestion's
own read on the candidate, BEFORE anything is kept. When the dataset's file is also the file of other tables of the recipe, every one of
those tables must read it too, and all of them read the upload. All files of one Apply are checked first and none is kept unless every one passes.

TL6 (D-1137, D-1162): the part of this check that depends on no session (the format by name, the ingestion's read of the whole file, the repeated id of the metadata,
the same for every table that reads the file) is `app/shared/file_check.py` (`check_file`), the one definition of "this file can be the data of this table" that TEST_LAB
shares. What stays here depends on the session: the identical-metadata refusal (D-1020), the refusal of two files for tables that read one file, the rule of the ids of a
metadata update (S7), the count of files of an Apply, and the copy of an accepted file. They are handed to `check_file` as its two hooks, so the order of the checks is as it was.

Where an accepted file goes (S5, W4a; D-0720, D-0744, D-0746, D-1034): it is COPIED into the view's intake folder (`app/modules/session_data.py`),
its hash taken once at that moment, and this view reads it from there (the orchestrator's per-session mapping); HOME's sync then copies it into
the session's own folder and the view reads the session's copy. The recipe's own data file,
the pipeline's folder and the folder of an imported bundle are NEVER written: the user's files are never replaced. So the two refusals of
before are lifted (D-0746): a deployment whose data a pipeline delivers and a recipe imported from a bundle take an upload like any other recipe.

W5 (D-0967, D-0969, D-1000): the recipe names no data file. The format a table is read from is the `source.type` of its schema (`local_tsv` or
`local_parquet`), and the tables that read ONE file are those whose files, as this view reads them now, have the same content (SHA-256), never a path.
A table that has no file yet shares nothing: an upload for it is its file only (PROVISIONAL reading, the builder's).

Two-Category Law (ADR-045): pure logic, no Shiny; the handler `app/handlers/data_import_handlers.py` only wires it.
Consumed by: app/handlers/data_import_handlers.py. If deleted: the panel has no check and keeps nothing.
"""
from __future__ import annotations

# @deps
# provides: function:missing_copies (the copies of the session that are gone), function:same_file_tables, function:identical_metadata_refusal, function:apply_import, function:check_candidates, function:keep_all, function:refresh_replaced, function:left_over_words, class:Candidate, class:Verdict, class:ImportOutcome, class:DataImportWriteError
# consumes: app/modules/orchestrator.py (StoredFileMissing: the reason while a copy is gone), app/shared/file_check.py (check_file, reason, say: the check of one file as the data of a table, shared with TEST_LAB; TL6), libs/utils/src/utils/errors.py (SPARMVET_Error), app/modules/metadata_update.py (check_id_set, id_set_refusal, not_complete_words: S7, the ids of a metadata update), app/modules/metadata_link.py (link_checks, words, refusal: the linking column where no data table names an id), libs/utils/src/utils/recipe_guide.py (find_guide), app/modules/orchestrator.py (ids_as_read, get_source_files: S7), app/modules/orchestrator.py (dataset_schemas, get_source_files, session_files, set_session_files), app/modules/session_data.py (put, SessionFile), app/shared/build.py (tier1_path_for)
# consumed_by: app/handlers/data_import_handlers.py, app/tests/test_data_import_check.py, app/tests/test_session_sandbox.py
# doc: .claude/design/spaces/HOME.md section 16, .claude/design/session_register.md#5, .claude/design/recipe_format_spec.md (DEC24, DEC25), D-0034, D-0050, D-0720, D-0744, D-0746, D-1034
# @end_deps

import contextlib
import csv
import io
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from app.modules import metadata_link, session_data
from app.modules.orchestrator import StoredFileMissing
from app.shared.build import SourceFile, tier1_path_for
from app.shared.file_check import SEPARATOR, check_file, reason, say, size_refusal, table_kind
from utils.errors import SPARMVET_Error
from utils.recipe_guide import find_guide
from utils.id_completion import DATA, METADATA_ID, read_ids
from app.modules import metadata_update
from app.modules import session_register
from utils.table_keys import dataset_file_hashes

@dataclass(frozen=True)
class Candidate:
    """One uploaded file and the dataset the user assigned it to: its name as uploaded, where its temporary copy is, the dataset id ("" when none)."""
    name: str
    tmp_path: Path
    ds_id: str


@dataclass(frozen=True)
class Verdict:
    """The check of one candidate: `kind`, the format the table is read from ("tsv" or "parquet", the `source.type` of its schema, D-1000; "" when it cannot be
    told), and `error` ("" when the file is accepted)."""
    name: str
    ds_id: str
    tmp_path: Path
    kind: str
    error: str
    shared: tuple[str, ...] = ()      # the other tables of the recipe that read the same file (each of them reads the candidate too)
    warnings: tuple[str, ...] = ()    # what the user must know about an accepted file: lines that are there more than once (D-0747); a metadata update that does not describe every id of the session (S7, D-0714)
    notes: tuple[str, ...] = ()       # information about an accepted file that is no warning: the comparison of the linking column when every value matched (D-1912)
    compared: tuple[str, ...] = ()    # every line of the comparison of the linking column, as the dialog before the Apply shows it
    ask: bool = False                 # an uploaded metadata file holds only some values of the data: nothing is kept until the user says to take it (D-1912)

    @property
    def ok(self) -> bool:
        return not self.error

    @property
    def tables(self) -> tuple[str, ...]:
        """Every table of the recipe whose data this file replaces: the assigned dataset first, then the ones that share its file."""
        return (self.ds_id, *self.shared)


@dataclass(frozen=True)
class ImportOutcome:
    """The result of one Apply: a verdict per file, the copies kept in the view's intake folder (`kept`, one per accepted file in the order of the verdicts; empty when any file
    was refused or a copy could not be made: nothing is kept then), the tables that now read a kept copy (what the caller must refresh) and `write_error`, the
    plain message when a copy could not be made ("" otherwise; nothing was kept then)."""
    verdicts: list[Verdict]
    kept: list = field(default_factory=list)
    tables_written: list[str] = field(default_factory=list)
    write_error: str = ""

    @property
    def ok(self) -> bool:
        return all(v.ok for v in self.verdicts)

    @property
    def written(self) -> list[Path]:
        """The files of the copies kept (in the view's intake folder, never at the recipe's place)."""
        return [k.path for k in self.kept]


class DataImportWriteError(OSError):
    """A copy could not be made in the intake folder; nothing was kept (the copies made before it in the same Apply are removed again)."""


def missing_copies(orchestrator: Any, recipe_id: str) -> dict:
    """{table: SessionFile} of the tables this view reads from a copy that is gone (deleted outside the app)."""
    return {table: stored for table, stored in orchestrator.session_files(recipe_id).items() if not stored.path.is_file()}


def same_file_tables(orchestrator: Any, recipe_id: str) -> dict[str, tuple[str, ...]]:
    """{table: the OTHER tables of the recipe whose file, as this view reads it now, has the same content} (D-0969: identity by the content of the files the
    session reads, never a path). A table with no file now shares nothing. Raises what reading the files raises."""
    missing = missing_copies(orchestrator, recipe_id)
    if missing:
        # a copy of the session that is gone is known by the hash taken when it was copied in (`SessionFile.sha256`): the file that writes it back can be uploaded
        files = {table: orchestrator.locate_dataset_file(recipe_id, table, schema) for table, schema in orchestrator.dataset_schemas(recipe_id).items() if table not in missing}
        hashes = {**dataset_file_hashes({t: path for t, path in files.items() if path is not None}), **{t: f.sha256 for t, f in missing.items()}}
    else:
        hashes = dataset_file_hashes(orchestrator.get_source_files(recipe_id))
    return {table: tuple(sorted(other for other, h in hashes.items() if other != table and h == sha)) for table, sha in hashes.items()}


def offered_tables(schemas: Mapping[str, Any], *, data_on: bool, meta_on: bool) -> list[str]:
    """The tables a file can be uploaded for: the data tables with data upload on, the metadata with metadata upload on (the two switches of the app features)."""
    return sorted(d for d in schemas if (meta_on if d == METADATA_ID else data_on))


def picker_accept(schemas: Mapping[str, Any], ds_ids: Iterable[str]) -> list[str]:
    """The suffixes the file picker of Data Import offers: the formats of the tables `ds_ids` it can upload for. With nothing known, the two formats a table can be read from.
    A file of another format that is chosen anyway is refused by `check_file` with what to do."""
    kinds = {table_kind(schemas[d]) for d in ds_ids if d in schemas}
    return [f".{k}" for k in ("tsv", "parquet") if k in kinds] or [".tsv", ".parquet"]


def check_candidates(orchestrator: Any, recipe_id: str, candidates: Iterable[Candidate], test_lab_offered: bool = False) -> list[Verdict]:
    """Check every candidate before anything is written; one Verdict per candidate, in the same order.

    A candidate is accepted when (1) it is assigned to a dataset of the recipe, (2) it has the format of the file the dataset is usually read from, (3) no
    other candidate of the same Apply is assigned to that dataset or to another table that reads the same file, (4) the ingestion reads all of it for that
    dataset (`ingest_file`: the exact `original_name` headers, the declared types, every row), and (5) every other table of the recipe that reads the same
    file reads it too. Any recipe and any deployment: a recipe imported from a bundle and a deployment that finds its data by table name take an upload
    too (D-0746), because nothing of theirs is written. `test_lab_offered` (the flag `test_lab_enabled` of the deployment, read by the caller) only adds TEST_LAB to the
    way out of a file that is not UTF-8 (TL3, D-1190)."""
    candidates = list(candidates)
    try:
        schemas = orchestrator.dataset_schemas(recipe_id)
    except SPARMVET_Error as exc:
        # the recipe itself cannot be read: no file can be checked against it, and none is written
        return [Verdict(c.name, c.ds_id, c.tmp_path, None, reason(exc)) for c in candidates]
    assigned = Counter(c.ds_id for c in candidates if c.ds_id)
    try:
        sharing = same_file_tables(orchestrator, recipe_id)
    except SPARMVET_Error as exc:
        return [Verdict(c.name, c.ds_id, c.tmp_path, "", reason(exc)) for c in candidates]
    missing = missing_copies(orchestrator, recipe_id)
    # a file that is too large is refused before any byte of it is read: not for its hash either (`_check_one`, `_metadata_update_context`)
    too_large = {c: refusal for c in candidates if (refusal := size_refusal(c.tmp_path, c.name))}
    readable = [c for c in candidates if c not in too_large]
    # with a copy gone only the bytes it was made from are accepted (`_check_one`): nothing of the data changes, so there is no metadata update to check
    update = None if missing else _metadata_update_context(orchestrator, recipe_id, readable, schemas, sharing)
    verdicts = [Verdict(c.name, c.ds_id, c.tmp_path, "", too_large[c]) if c in too_large
                else _check_one(orchestrator, recipe_id, c, schemas, assigned, sharing, update, test_lab_offered, missing) for c in candidates]
    # the comparison of the linking column needs every file of the Apply readable; with a copy gone nothing of the data changes (only its own bytes are accepted)
    compare = METADATA_ID in schemas and not missing and all(v.ok for v in verdicts)
    return _compare_links(orchestrator, recipe_id, verdicts) if compare else verdicts


def _compare_links(orchestrator: Any, recipe_id: str, verdicts: list[Verdict]) -> list[Verdict]:
    """The comparison of the linking column (`app/modules/metadata_link.py`, D-1912), on the files of this Apply judged together. A metadata file that no value of the data
    matches (no table of those compared, the ones that name ids included) is refused; where it holds only some values the user is asked (`ask`); otherwise the lines are said.
    A data file uploaded after the metadata is never refused or asked about for it: the lines are said with it (PROVISIONAL, the builder's)."""
    uploads = {table: SourceFile(v.tmp_path, v.name) for v in verdicts for table in v.tables}
    checks = metadata_link.link_checks(orchestrator, recipe_id, uploads)
    if not checks:
        return verdicts
    metadata = next((n for n, v in enumerate(verdicts) if METADATA_ID in v.tables), None)
    target = metadata if metadata is not None else 0
    verdict = verdicts[target]
    made = [c for c in checks if c.made]
    if metadata is not None and made and not any(c.found for c in made):
        problem, way_out = metadata_link.refusal(verdict.name, checks)
        verdicts[target] = replace(verdict, error=say(problem + _guide_pointer(orchestrator, recipe_id), way_out))
        return verdicts
    # a table that names ids and misses some of them is told by the rule of the ids; its line here is only information
    short = [c for c in made if c.missing and not c.has_ids]
    warnings = tuple(metadata_link.words(c) for c in short)
    notes = tuple(metadata_link.words(c) for c in checks if c not in short)
    verdicts[target] = replace(verdict, warnings=(*verdict.warnings, *warnings), notes=(*verdict.notes, *notes),
                               compared=tuple(metadata_link.words(c) for c in checks), ask=bool(short) and metadata is not None)
    return verdicts


def _guide_pointer(orchestrator: Any, recipe_id: str) -> str:
    """The sentence that points to the guide of the recipe, or "" when it has none (PROVISIONAL words)."""
    if find_guide(orchestrator.recipe_file(recipe_id)) is None:
        return ""
    return ' The guide of this recipe says what the metadata must hold (button "?Recipe guide").'


def _repeated_headers(path: Path, schema: dict) -> list[str]:
    """The declared columns whose header the text file holds more than once: only the first is read (the reader renames the others and ignores them)."""
    if Path(path).suffix.lower() != ".tsv":
        return []
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as handle:
        headers = next(csv.reader(handle, delimiter="\t", quotechar='"'), [])
    fields = schema.get("input_fields") or {}
    wanted = {(f.get("original_name") if isinstance(f, dict) else None) or name for name, f in fields.items()}
    return sorted(h for h, count in Counter(headers).items() if count > 1 and h in wanted)


@dataclass(frozen=True)
class _UpdateContext:
    """What the rule of the ids of a metadata update reads (S7): the metadata participant, the ids of the main tables and of the metadata the view reads now; `problem` when they
    cannot be read (the file is then refused: the rule cannot be checked, and a decided rule is never skipped in silence)."""
    participant: Any = None
    main_ids: frozenset = frozenset()
    previous_ids: frozenset = frozenset()
    data_names_ids: bool = False      # a main table names an id column, whether or not a line of it holds one
    problem: str = ""


def _sha_of_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identical_metadata_refusal(orchestrator: Any, recipe_id: str, c: Candidate) -> str:
    """The refusal of an upload whose WHOLE file (SHA-256 of every byte, never a comparison of ids) equals the metadata the view reads NOW (D-1020), or "".
    An upload equal to an EARLIER version is not refused: it is a change back (D-1021). A table that reads the metadata's own file (D-1018) is judged the same way: its bytes ARE the
    metadata in use (PROVISIONAL reading of D-1020, the builder's). PROVISIONAL words."""
    try:
        now = dataset_file_hashes(orchestrator.get_source_files(recipe_id))
    except SPARMVET_Error:
        return ""
    if c.ds_id != METADATA_ID and c.ds_id not in session_register.metadata_tables({t: {"sha256": h} for t, h in now.items()}):
        return ""
    if now.get(METADATA_ID) and now[METADATA_ID] == _sha_of_file(c.tmp_path):
        return say(f"This identical metadata is already uploaded and in use: '{c.name}' has exactly the same content as the metadata the session reads now.",
                    "Nothing was changed. Upload a metadata file whose content differs to update it.")
    return ""


def _metadata_update_context(orchestrator: Any, recipe_id: str, candidates: list[Candidate], schemas: dict, sharing: dict) -> _UpdateContext | None:
    """The context of the rule of the ids when this Apply is a metadata UPDATE of the session the view is on (S7, D-0713, D-0985, D-0986), else None.

    It is an update when a candidate is assigned to the metadata, the view reads a metadata file now, the metadata declares an entity id, and the Apply changes no MAIN table: a
    main table of another content (assigned, or reading the same file as an uploaded one: the shared tables) is other main data, a new session (S8), whose first metadata is not
    an update of this one (PROVISIONAL: no decision says how the first metadata of a new session is checked; it is checked as before, without the rule of the ids)."""
    if not any(c.ds_id == METADATA_ID for c in candidates) or METADATA_ID not in schemas:
        return None
    try:
        now = orchestrator.get_source_files(recipe_id)
    except SPARMVET_Error as exc:
        return _UpdateContext(problem=say(f"The data files of this session cannot be listed, so the metadata update cannot be checked: {reason(exc)}",
                                           "Check the data files of the session, then upload the metadata again."))
    now_hashes = dataset_file_hashes(now)
    # D-1018: a table that reads the metadata file is metadata for the identity of the session (identity by file, D-0969): its file has the bytes of the metadata's file
    metadata_like = set(session_register.metadata_tables({t: {"sha256": h} for t, h in now_hashes.items()}))
    meta_candidate = next(c for c in candidates if c.ds_id == METADATA_ID)
    for c in candidates:
        if not c.ds_id or c.ds_id not in schemas:
            continue
        tables = {c.ds_id} | set(sharing.get(c.ds_id, ()))
        main = [t for t in tables if t != METADATA_ID and t not in metadata_like and not (c is meta_candidate and METADATA_ID not in now)]
        if main and any(_sha_of_file(c.tmp_path) != now_hashes.get(t) for t in main):
            return None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            # D-1019: the first metadata of a session that had none is checked by the same rule (the earlier metadata ids are then none)
            parts, read = orchestrator.ids_as_read(recipe_id, skip=(METADATA_ID,) if METADATA_ID not in now else ())
    except Exception as exc:  # noqa: BLE001 - the plain reason of the read, whatever its type
        return _UpdateContext(problem=say(f"The ids of the data this session reads now cannot be read, so the metadata update cannot be checked against them: {exc}",
                                           "Check the data files of the session, then upload the metadata again."))
    meta = next((p for p in parts if p.table == METADATA_ID), None)
    if meta is None:      # the recipe check refuses such a recipe (S13); a recipe that gets here anyway is not let in unchecked (D-1877)
        return _UpdateContext(problem=say("The recipe does not say which column of the metadata holds the ids (is_entity_id), so the metadata update cannot be checked.",
                                           "Ask the person who maintains the recipe to mark that column (is_entity_id: true) in metadata_schema."))
    main = [t for t in read.values() if t.kind == DATA and t.table not in metadata_like]
    return _UpdateContext(meta, frozenset(i for t in main for i in t.ids), frozenset(read[METADATA_ID].ids) if METADATA_ID in read else frozenset(), bool(main))


def _check_one(orchestrator: Any, recipe_id: str, c: Candidate, schemas: dict, assigned: Counter, sharing: dict[str, tuple[str, ...]],
               update: _UpdateContext | None = None, test_lab_offered: bool = False, missing: Mapping[str, Any] | None = None) -> Verdict:
    def refused(error: str, kind: str = "") -> Verdict:
        return Verdict(c.name, c.ds_id, c.tmp_path, kind, error)

    if not c.ds_id:
        return refused(say("No dataset selected.", "Choose the dataset this file replaces."))
    if c.ds_id not in schemas:
        return refused(say(f"The data analysis recipe '{recipe_id}' has no dataset '{c.ds_id}'.", "Choose one of the datasets of the recipe."))
    if assigned[c.ds_id] > 1:
        return refused(say(f"More than one of the files is assigned to the dataset '{c.ds_id}'.", "Assign each dataset one file."))
    schema = schemas[c.ds_id]
    if missing:
        # while a copy of the session is gone, only the very file it was copied from is accepted (the same bytes write it back); any other is refused with the reason
        sha = _sha_of_file(c.tmp_path)
        if not any(t in missing and missing[t].sha256 == sha for t in (c.ds_id, *sharing.get(c.ds_id, ()))):
            table = c.ds_id if c.ds_id in missing else min(missing)
            return refused(reason(StoredFileMissing(table, missing[table], import_offered=True)) + " Other files can be imported only after that file is back.")
    identical = identical_metadata_refusal(orchestrator, recipe_id, c)
    if identical:
        return refused(identical)
    together = sorted({c.ds_id, *sharing.get(c.ds_id, ())})
    warnings: list[str] = []

    def before_read(kind: str) -> str | None:
        if len(together) > 1 and sum(assigned[d] for d in together) > 1:
            return say(f"The datasets {', '.join(repr(d) for d in together)} read the same data file now (files of the same content), "
                       "and more than one of the files of this Apply is assigned to them.",
                       "Upload one file for them: they share one data file.")
        return None

    def after_read(read: Any) -> str | None:
        if c.ds_id != METADATA_ID or update is None:
            return None
        # S7: a metadata update keeps the set of ids of the session (D-0985, D-0986): a file that would change it is refused as a FILE, the ids named (D-0763); one that leaves
        # ids of the data undescribed is accepted and told that it is not complete (D-0714)
        if update.problem:
            return update.problem
        if not update.data_names_ids and not update.previous_ids:
            return None      # no data table names an id and no metadata is in use: there is no set of ids yet; the linking column is compared instead (`_compare_links`)
        check = metadata_update.check_id_set(update.main_ids, update.previous_ids, read_ids(read, update.participant).ids)
        refusal = metadata_update.id_set_refusal(c.name, update.participant.id_column, check)
        if refusal:
            return refusal
        incomplete = metadata_update.not_complete_words(c.name, check)
        if incomplete:
            warnings.append(incomplete)
        return None

    shared = tuple(other for other in sharing.get(c.ds_id, ()) if other in schemas)
    # the check of the file as the data of the table and of every table that reads the same file is the one HOME and TEST_LAB share (`app/shared/file_check.py`); the rules
    # that depend on this session are handed in at the places of the order where they always ran
    result = check_file(c.tmp_path, c.name, {c.ds_id: schema, **{other: schemas[other] for other in shared}}, test_lab_offered=test_lab_offered,
                        before_read=before_read, after_read=after_read, copy_advice=orchestrator.copy_advice)
    if not result.ok:
        return refused(_about_the_metadata(orchestrator, recipe_id, c, result.error) if c.ds_id == METADATA_ID else result.error, result.kind)
    if c.ds_id == METADATA_ID and (twice := _repeated_headers(c.tmp_path, schema)):
        warnings.append(f"'{c.name}' has the column(s) {', '.join(repr(t) for t in twice)} more than once: only the first is read.")      # PROVISIONAL words
    return Verdict(c.name, c.ds_id, c.tmp_path, result.kind, "", shared, (*result.warnings, *warnings))


def _about_the_metadata(orchestrator: Any, recipe_id: str, c: Candidate, error: str) -> str:
    """A refusal of a metadata file that names the file and points to the guide of the recipe (D-1911), the reason and the way out kept."""
    message, separator, way_out = error.partition(SEPARATOR)
    if c.name not in message:
        subject = "The metadata file "
        # a reason that already speaks of the metadata file gets the name, not a second "The metadata file"
        message = (f"{subject}'{c.name}' {message[len(subject):]}" if message.startswith(subject) else f"{subject}'{c.name}' was refused: {message}")
    return message + _guide_pointer(orchestrator, recipe_id) + separator + way_out


def keep_all(verdicts: Iterable[Verdict], intake_dir: Path) -> list:
    """Keep a copy of every accepted file in the view's intake folder (W4a), only when every verdict is accepted; returns the copies (`session_data.SessionFile`), in the
    order of the verdicts.

    All or none: when a copy cannot be made (disk, permission), the copies made before it in this Apply are removed again (a copy that was already there before, the same
    bytes uploaded earlier in this view, is left as it was) and `DataImportWriteError` says that nothing was imported. Nothing is ever written at the
    dataset's usual place. The format of a copy is the format the table is read from (`.tsv` or `.parquet`, `file_check.table_kind`): the check made sure the upload has it."""
    verdicts = list(verdicts)
    if not verdicts:
        return []
    bad = [v.name for v in verdicts if not v.ok or not v.kind]
    if bad:
        raise ValueError(f"keep_all is only called when every file is accepted; not accepted: {bad}")
    if intake_dir is None:
        raise DataImportWriteError("Nothing was imported: this view has no folder where the app can keep a copy of the files (the user folder cannot be written).")
    kept, made = [], []
    current = verdicts[0]
    try:
        for v in verdicts:
            current = v
            stored, new = session_data.put(intake_dir, v.tmp_path, v.name, ".parquet" if v.kind == "parquet" else ".tsv")
            kept.append(stored)
            if new:
                made.append(stored)
    except OSError as exc:
        for stored in made:
            stored.path.unlink(missing_ok=True)
        raise DataImportWriteError(f"Nothing was imported: the app could not keep a copy of '{current.name}' in its folder ({intake_dir}): {exc}") from exc
    return kept


def apply_import(orchestrator: Any, recipe_id: str, candidates: Iterable[Candidate], intake_dir: Path, verdicts: list[Verdict] | None = None,
                 test_lab_offered: bool = False) -> ImportOutcome:
    """One Apply of the Data Import panel: check every file, keep them all in the view's intake folder only if every one is accepted, and make this view read them (W4a:
    HOME's sync then copies them into the session's own folder, `SessionManager.ensure_register`, and the view reads the session's copies).

    The per-session mapping of the recipe gets, for every table of each kept file (the assigned table and the tables that read the same file now), the copy
    kept; the other tables of the mapping stay as they were. A copy that cannot be made does not raise: the outcome carries `write_error` and nothing is kept
    or mapped.

    `verdicts` (S8): the verdicts of a check the caller already made on these very candidates (the handler checks first, to tell the user what an Apply of other main data
    does before anything is kept); without it the check is made here. Either way nothing is kept unless every file passed."""
    if verdicts is None:
        verdicts = check_candidates(orchestrator, recipe_id, candidates, test_lab_offered)
    if not all(v.ok for v in verdicts):
        return ImportOutcome(verdicts)
    try:
        kept = keep_all(verdicts, intake_dir)
    except DataImportWriteError as exc:
        return ImportOutcome(verdicts, [], [], str(exc))
    mapping = orchestrator.session_files(recipe_id)
    tables: list[str] = []
    for v, stored in zip(verdicts, kept):
        for table in v.tables:
            mapping[table] = stored
            tables.append(table)
    orchestrator.set_session_files(recipe_id, mapping)
    return ImportOutcome(verdicts, kept, tables, "")


def refresh_replaced(outcome: ImportOutcome, recipe_id: str, anchor_dir: Path, set_cached_asset: Callable[..., Any]) -> tuple[bool, list[tuple[str, Path, str]]]:
    """Drop what the app kept of every table that now reads a new copy (its stored anchor, its cached table). Returns (True when anything was kept, i.e. when the
    plots must be refreshed; the stored files that could not be removed, as (table, file, reason)).

    A file that cannot be removed (in use, no right to write) does not stop the Apply and never reaches the page's connection: the new copy is kept already. The old table is
    not served for the new data, a stored table is read only under the key of the data and recipe it was built from (ADR-089)."""
    left: list[tuple[str, Path, str]] = []
    for ds_id in outcome.tables_written:
        stored = tier1_path_for(anchor_dir, recipe_id, ds_id)
        try:
            stored.unlink(missing_ok=True)
        except OSError as exc:
            left.append((ds_id, stored, exc.strerror or str(exc)))
        set_cached_asset(recipe_id, ds_id, "anchor", "lf", None)
    return bool(outcome.written), left


def left_over_words(left: list[tuple[str, Path, str]]) -> str:
    """PROVISIONAL words: the part of the result line for the stored tables that could not be removed."""
    files = "; ".join(f"'{ds_id}' ({path}: {why})" for ds_id, path, why in left)
    return (f"The app could not remove the old stored table of {files}. It does not use that table for the new data, but what reads it may show an error until the file "
            "can be replaced. Suggestion: close any program that uses the file, check that its folder can be written, then reload the page.")
