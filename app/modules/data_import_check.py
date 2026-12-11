"""Data Import check (HOME, Data Import panel): what a file must be to become the data of a dataset in this session, and where it is kept.

What the HOME user needs: the panel must not accept a file that the next build cannot read, and must not refuse a file the engine
reads (the file with the recipe's own headers). A file is accepted when BOTH hold: (1) its name has the format of the file the dataset
is read from (`.tsv` for a tab-separated dataset, `.parquet` for a Parquet one; this is a rule of the panel, by name, so a tab-separated
file named `.txt` or `.csv` is refused though the engine could read its content), and (2) the ingestion reads ALL of it for that
dataset (`ingestion.ingestor.ingest_file`: one full read with the engine's own code: exact `original_name` headers, declared types,
`strip`, `null_values`, every row, every declared column). The check is not a second copy of the content rule: it runs the ingestion's
own read on the candidate, BEFORE anything is kept. When the dataset's file is also the file of other tables of the recipe, every one of
those tables must read it too, and all of them read the upload. All files of one Apply are checked first and none is kept unless every one passes.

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
# provides: constant:TEST_LAB_WAY_OUT (TL3), function:table_kind (W5: the format of a table, from source.type), function:apply_import, function:check_candidates, function:keep_all, function:refresh_replaced, class:Candidate, class:Verdict, class:ImportOutcome, class:DataImportWriteError
# consumes: libs/utils/src/utils/errors.py (NotUtf8Error: the refusal of a file that is not UTF-8, found by its type; TL3), app/modules/metadata_update.py (check_id_set, id_set_refusal, not_complete_words: S7, the ids of a metadata update), app/modules/orchestrator.py (ids_as_read, get_source_files: S7), libs/ingestion/src/ingestion/ingestor.py (ingest_file), app/modules/orchestrator.py (dataset_schemas, get_source_files, session_files, set_session_files), app/modules/session_data.py (put, SessionFile), app/shared/build.py (tier1_path_for)
# consumed_by: app/handlers/data_import_handlers.py, app/tests/test_data_import_check.py, app/tests/test_session_sandbox.py
# doc: .claude/rules/ui_implementation_contract.md#9, .claude/design/session_register.md#5, .claude/design/recipe_format_spec.md (DEC24, DEC25), D-0034, D-0050, D-0720, D-0744, D-0746, D-1034
# @end_deps

import contextlib
import io
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable

from app.modules import session_data
from app.shared.build import tier1_path_for
from ingestion.ingestor import ingest_file
from utils.errors import NotUtf8Error, SPARMVET_Error
from utils.id_completion import DATA, METADATA_ID, declared_id_columns, duplicate_ids, duplicate_ids_refusal, read_ids
from app.modules import metadata_update
from app.modules import session_register
from utils.table_keys import dataset_file_hashes

# The reason and the way out are joined by " — "; the panel shows them on two lines (`import_error_block`).
SEPARATOR = " — "

# PROVISIONAL wording: the refusal of a file whose headers are not the ones the recipe reads. The reason is the ingestion's own first sentence;
# the way out is written for the person who uploads (the ingestion's own text is written for the author of the recipe).
HEADERS_WAY_OUT = ("Correct the column headers of the file so that they are spelled exactly as the expected file headers above "
                   "(upper and lower case count), then upload it again.")

# PROVISIONAL wording (TL3, D-1190; Eve reads it in TL-W): where the deployment offers TEST_LAB, the way out of a file that is not UTF-8 says that TEST_LAB converts it. The panel
# is told by its caller whether TEST_LAB is offered (the flag `test_lab_enabled`): this module and the libraries it calls do not know the flags.
TEST_LAB_WAY_OUT = "Test Lab converts it to UTF-8: use it, then upload the copy. Or save the file as UTF-8 text (tab-separated) and upload it again."

_COMMA = {".csv": "a comma-separated file"}
_EXCEL = {".xlsx": "an Excel file", ".xls": "an Excel file"}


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
    warnings: tuple[str, ...] = ()    # S7: what the user must know about an accepted file (a metadata update that does not describe every id of the session, D-0714)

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


def _say(message: str, way_out: str) -> str:
    return f"{message}{SEPARATOR}{way_out}"


_KINDS = {"local_tsv": "tsv", "local_parquet": "parquet"}


def table_kind(schema: Any) -> str:
    """The format a table is read from: "tsv" or "parquet", the `source.type` of its schema (D-1000: the format stays in the recipe when the path leaves it, D-0967);
    "" when the schema names no such type."""
    source = schema.get("source") if isinstance(schema, dict) else None
    return _KINDS.get(source.get("type"), "") if isinstance(source, dict) else ""


def _format_refusal(name: str, kind: str) -> str | None:
    """The refusal of a file whose format is not the format the table is read from (`table_kind`), or None when it is.
    Converting a file for the user is not decided, so none is done: the user converts it and uploads it again."""
    suffix = Path(name).suffix.lower()
    if suffix == ".tsv" and kind == "tsv":
        return None
    if suffix == ".parquet" and kind == "parquet":
        return None
    if kind == "parquet":
        return _say(f"This dataset is read from a Parquet file; '{name}' is not, and Data Import does not convert files.",
                    "Upload a Parquet file for this dataset.")
    kinds = {**_COMMA, **_EXCEL}
    if suffix in kinds:
        return _say(f"'{name}' is {kinds[suffix]}. This dataset is read from a tab-separated file (.tsv), and Data Import does not convert files.",
                    "Convert it to a tab-separated file (.tsv) first, then upload it again.")
    if suffix == ".parquet":
        return _say(f"'{name}' is a Parquet file. This dataset is read from a tab-separated file (.tsv), and Data Import does not convert files.",
                    "Convert it to a tab-separated file (.tsv) first, then upload it again.")
    return _say(f"'{name}' is not a file type this dataset can be read from. It is read from a tab-separated file (.tsv).",
                "Upload a tab-separated file (.tsv).")


def _reason(exc: BaseException, test_lab_offered: bool = False) -> str:
    """The plain reason of the ingestion (its message and its way out), in the form the panel shows on two lines.
    For headers the file lacks the message is the ingestion's own, the way out is the one for the person who uploads (`HEADERS_WAY_OUT`).
    A file that is not UTF-8 (`NotUtf8Error`, by its type, never by its words) gets the way out `TEST_LAB_WAY_OUT` where TEST_LAB is offered, the ingestion's own where it is not."""
    if test_lab_offered and isinstance(exc, NotUtf8Error):
        return str(exc) + SEPARATOR + TEST_LAB_WAY_OUT
    evidence = getattr(getattr(exc, "pipeline_error", None), "evidence", None)
    if isinstance(evidence, dict) and "missing" in evidence:
        return str(exc) + SEPARATOR + HEADERS_WAY_OUT
    tip = getattr(exc, "tip", "") if isinstance(exc, SPARMVET_Error) else ""
    return str(exc) + (SEPARATOR + tip if tip else "")


def _split(reason: str) -> tuple[str, str]:
    message, _, way_out = reason.partition(SEPARATOR)
    return message, way_out


def same_file_tables(orchestrator: Any, recipe_id: str) -> dict[str, tuple[str, ...]]:
    """{table: the OTHER tables of the recipe whose file, as this view reads it now, has the same content} (D-0969: identity by the content of the files the
    session reads, never a path). A table with no file now shares nothing. Raises what reading the files raises."""
    hashes = dataset_file_hashes(orchestrator.get_source_files(recipe_id))
    return {table: tuple(sorted(other for other, h in hashes.items() if other != table and h == sha)) for table, sha in hashes.items()}


def _repeated_metadata_ids(ds_id: str, schema: dict, read: Any, path: Path | None = None) -> str | None:
    """The refusal of a metadata file in which an entity id appears more than once, or None (D-0775, D-0828): the ids as the ingestion reads them, each repeated id
    with its lines, and whether its rows are identical or in which columns they differ. Only the metadata table is judged; the file is not changed."""
    columns = declared_id_columns(schema)
    if ds_id != METADATA_ID or not columns:
        return None
    found = duplicate_ids(read, columns[0], path)
    if not found:
        return None
    problem, way_out = duplicate_ids_refusal(columns[0], found)
    way_out = way_out.removeprefix("Suggestion: ")
    return _say(problem, way_out[:1].upper() + way_out[1:])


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
        return [Verdict(c.name, c.ds_id, c.tmp_path, None, _reason(exc)) for c in candidates]
    assigned = Counter(c.ds_id for c in candidates if c.ds_id)
    try:
        sharing = same_file_tables(orchestrator, recipe_id)
    except SPARMVET_Error as exc:
        return [Verdict(c.name, c.ds_id, c.tmp_path, "", _reason(exc)) for c in candidates]
    update = _metadata_update_context(orchestrator, recipe_id, candidates, schemas, sharing)
    return [_check_one(orchestrator, recipe_id, c, schemas, assigned, sharing, update, test_lab_offered) for c in candidates]


@dataclass(frozen=True)
class _UpdateContext:
    """What the rule of the ids of a metadata update reads (S7): the metadata participant, the ids of the main tables and of the metadata the view reads now; `problem` when they
    cannot be read (the file is then refused: the rule cannot be checked, and a decided rule is never skipped in silence)."""
    participant: Any = None
    main_ids: frozenset = frozenset()
    previous_ids: frozenset = frozenset()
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
        return _say(f"This identical metadata is already uploaded and in use: '{c.name}' has exactly the same content as the metadata the session reads now.",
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
    except SPARMVET_Error:
        return None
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
        return _UpdateContext(problem=_say(f"The ids of the data this session reads now cannot be read, so the metadata update cannot be checked against them: {exc}",
                                           "Check the data files of the session, then upload the metadata again."))
    meta = next((p for p in parts if p.table == METADATA_ID), None)
    if meta is None:
        return None
    main_ids = frozenset(i for t in read.values() if t.kind == DATA and t.table not in metadata_like for i in t.ids)
    return _UpdateContext(meta, main_ids, frozenset(read[METADATA_ID].ids) if METADATA_ID in read else frozenset())


def _check_one(orchestrator: Any, recipe_id: str, c: Candidate, schemas: dict, assigned: Counter, sharing: dict[str, tuple[str, ...]],
               update: _UpdateContext | None = None, test_lab_offered: bool = False) -> Verdict:
    def refused(error: str, kind: str = "") -> Verdict:
        return Verdict(c.name, c.ds_id, c.tmp_path, kind, error)

    if not c.ds_id:
        return refused(_say("No dataset selected.", "Choose the dataset this file replaces."))
    if c.ds_id not in schemas:
        return refused(_say(f"The data analysis recipe '{recipe_id}' has no dataset '{c.ds_id}'.", "Choose one of the datasets of the recipe."))
    if assigned[c.ds_id] > 1:
        return refused(_say(f"More than one of the files is assigned to the dataset '{c.ds_id}'.", "Assign each dataset one file."))
    schema = schemas[c.ds_id]
    identical = identical_metadata_refusal(orchestrator, recipe_id, c)
    if identical:
        return refused(identical)
    kind = table_kind(schema)
    if not kind:
        return refused(_say(f"The data analysis recipe does not say the format of the dataset '{c.ds_id}' (its source.type).",
                            "Write source: {type: local_tsv} (or local_parquet) for this dataset in the data analysis recipe."))
    wrong_format = _format_refusal(c.name, kind)
    if wrong_format:
        return refused(wrong_format, kind)
    together = sorted({c.ds_id, *sharing.get(c.ds_id, ())})
    if len(together) > 1 and sum(assigned[d] for d in together) > 1:
        return refused(_say(f"The datasets {', '.join(repr(d) for d in together)} read the same data file now (files of the same content), "
                            "and more than one of the files of this Apply is assigned to them.",
                            "Upload one file for them: they share one data file."), kind)
    try:
        read = ingest_file(c.tmp_path, c.ds_id, schema, kind=kind, file_name=c.name)
    except Exception as exc:  # noqa: BLE001 - the ingestion's own reason, whatever its type, goes to the user
        return refused(_reason(exc, test_lab_offered), kind)
    repeated = _repeated_metadata_ids(c.ds_id, schema, read, c.tmp_path)
    if repeated:
        return refused(repeated, kind)
    warnings: tuple[str, ...] = ()
    if c.ds_id == METADATA_ID and update is not None:
        # S7: a metadata update keeps the set of ids of the session (D-0985, D-0986): a file that would change it is refused as a FILE, the ids named (D-0763); one that leaves
        # ids of the data undescribed is accepted and told that it is not complete (D-0714)
        if update.problem:
            return refused(update.problem, kind)
        check = metadata_update.check_id_set(update.main_ids, update.previous_ids, read_ids(read, update.participant).ids)
        refusal = metadata_update.id_set_refusal(c.name, update.participant.id_column, check)
        if refusal:
            return refused(refusal, kind)
        incomplete = metadata_update.not_complete_words(c.name, check)
        warnings = (incomplete,) if incomplete else ()
    shared = tuple(other for other in sharing.get(c.ds_id, ()) if other in schemas)
    for other in shared:
        try:
            read = ingest_file(c.tmp_path, other, schemas[other], kind=kind, file_name=c.name)
        except Exception as exc:  # noqa: BLE001
            message, way_out = _split(_reason(exc))
            return refused(_say(f"This file is also the data file of the table '{other}', and '{other}' cannot read it: {message}", way_out), kind)
        repeated = _repeated_metadata_ids(other, schemas[other], read, c.tmp_path)
        if repeated:
            return refused(repeated, kind)
    return Verdict(c.name, c.ds_id, c.tmp_path, kind, "", shared, warnings)


def keep_all(verdicts: Iterable[Verdict], intake_dir: Path) -> list:
    """Keep a copy of every accepted file in the view's intake folder (W4a), only when every verdict is accepted; returns the copies (`session_data.SessionFile`), in the
    order of the verdicts.

    All or none: when a copy cannot be made (disk, permission), the copies made before it in this Apply are removed again (a copy that was already there before, the same
    bytes uploaded earlier in this view, is left as it was) and `DataImportWriteError` says that nothing was imported. Nothing is ever written at the
    dataset's usual place. The format of a copy is the format the table is read from (`.tsv` or `.parquet`, `table_kind`): the check made sure the upload has it."""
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


def refresh_replaced(outcome: ImportOutcome, recipe_id: str, anchor_dir: Path, set_cached_asset: Callable[..., Any]) -> bool:
    """Drop what the app kept of every table that now reads a new copy (its stored anchor, its cached table). Returns True when anything was kept, i.e. when the
    plots must be refreshed."""
    for ds_id in outcome.tables_written:
        stored = tier1_path_for(anchor_dir, recipe_id, ds_id)
        if stored.exists():
            stored.unlink()
        set_cached_asset(recipe_id, ds_id, "anchor", "lf", None)
    return bool(outcome.written)
