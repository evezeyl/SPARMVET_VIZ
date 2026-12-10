# engine: python-polars (reads a source table into a Polars LazyFrame and completes its ids with Polars)
"""The read of a source table, shared by HOME and BLUEPRINT (D-1137; design round 2, section 1.2; slice BP-S8a).

A source table is read the one way the build reads it: the ingestion with the declared types, `strip` and `null_values` (`ingestion.ingest`), the
read of the whole file once (ADR-034, `ingestion.validate_read`: a damaged file, a byte that is not UTF-8 (D-1190), a value that does not fit its type
is refused here, naming the table and the file), then, when the table takes part, the completion of the ids (D-0572 to D-0599, D-0613,
`utils.id_completion`): a line for every entity id of the union that the table lacks, with its marker column, before any recipe step.

What is HOME's stays in HOME: which file a table is read from (the session's copies, D-1034; no path is read in place of a session's file,
D-0968) and the name of that file the user knows. The caller hands both in as a `SourceFile`, and, for the completion, a `locate(table, schema)`
that gives the `SourceFile` of any other table that takes part (and raises its own plain error when a table has no file). HOME's
`DataOrchestrator` resolves them from its session files; BLUEPRINT resolves them from its example-data file.

What is kept between reads is a `ReadMemo` the caller owns: the files read in full without an error and the ids of a table as read, both keyed by
the content of the file and the declarations that shape the read, so the same bytes never give another answer and a changed file is read again.

Rule (`app/tests/test_import_boundary.py`, rule 2): nothing here imports `app.modules`, `app.handlers` or `app.src`.

Consumed by: `app/modules/orchestrator.py` (every read of a source table of HOME). If deleted: no source table is read.

# @deps
# provides: class:SourceFile, class:ReadMemo, constant:IDS_MEMO_LIMIT, function:read_plain, function:read_table, function:table_ids_as_read, function:id_report, function:duplicate_ids_of
# consumes: libs/ingestion/src/ingestion/ingestor.py (ingest, validate_read, file_kind), libs/utils/src/utils/id_completion.py (participants, participant_of, candidate_tables, plan_material, read_ids, union_of, complete_table, build_report, duplicate_ids, declared_id_columns), libs/utils/src/utils/table_keys.py (canonical_hash), libs/utils/src/utils/errors.py
# consumed_by: app/modules/orchestrator.py (_read_plain, _read_source, ids_as_read, id_report, duplicate_ids_of), app/tests/test_shared_read_table.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0613, D-1190, D-1034, D-0968)
# @end_deps
"""
import contextlib
import hashlib
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import polars as pl

from ingestion.ingestor import file_kind, ingest, validate_read
from utils.errors import IngestionError
from utils.id_completion import (IdReport, Participant, TableIds, build_report, candidate_tables, complete_table, declared_id_columns, duplicate_ids,
                                 participant_of, participants, plan_material, read_ids, union_of)
from utils.table_keys import canonical_hash

# How many sets of ids a `ReadMemo` keeps (the oldest goes first). PROVISIONAL.
IDS_MEMO_LIMIT = 512


@dataclass(frozen=True)
class SourceFile:
    """The file a source table is read from (`path`) and its name as the user knows it, for a message (`shown`): a copy the app holds is named by its
    hash, a name nobody saw, so the caller hands in the name the file had when it came in."""
    path: Path
    shown: str


# The file of another table that takes part in the completion of the ids. Raises its own plain error when the table has no file.
Locate = Callable[[str, dict], SourceFile]


@dataclass
class ReadMemo:
    """What a reader keeps between reads, in memory only: the files (by content and declarations) that were read in full without an error, and the ids of a
    table as read (by the content of its file and the declarations that decide them). One per owner: HOME keeps one per orchestrator."""
    read_ok: set = field(default_factory=set)
    ids: dict = field(default_factory=dict)


def read_plain(file: SourceFile, table_id: str, schema: dict, memo: ReadMemo) -> pl.LazyFrame:
    """A source table as the ingestion reads it from `file`: the declared types, `strip` and `null_values`, and nothing else (no completion, no recipe step).
    The file is read in full once (ADR-034): a damaged file raises IngestionError here, naming the table and the file, not a raw Polars error later."""
    try:
        lf = ingest(file.path, table_id, schema)
    except IngestionError as error:
        # a rule of the recipe (a header, a type) names the table; the file it was read from is added so that the person knows which file to correct
        if file.shown in error.message or Path(file.path).name in error.message:
            raise
        raise IngestionError(f"{error.message} (file: {file.shown})", tip=error.tip, pipeline_error=error.pipeline_error) from error
    _validate_content(lf, table_id, schema, file, memo)
    return lf


def _validate_content(lf: pl.LazyFrame, table_id: str, schema: dict, file: SourceFile, memo: ReadMemo) -> None:
    """Read the file once in full, so that a damaged file raises IngestionError (naming the table and the file, with a tip) HERE, at the read, and not as a raw
    Polars error at the first `.collect()` of the lazy frame (ADR-034). The result is kept for the same bytes and the same declarations, so a file is read in full
    once, not once per reader. A file that changes after this check and before a later collect is outside what this can promise; the later collect then fails
    with the engine's own error, which the build turns into a plain one."""
    path = Path(file.path)
    try:
        key = (str(path), hashlib.sha256(path.read_bytes()).hexdigest(),
               canonical_hash({k: v for k, v in schema.items() if k not in ("tier1", "tier2", "tier3", "completion")}))
    except (OSError, TypeError, ValueError):
        key = None      # nothing to key on: the file is read in full every time
    if key is not None and key in memo.read_ok:
        return
    validate_read(lf, table_id, file.shown or path.name, path=path)
    if key is not None:
        memo.read_ok.add(key)


def read_table(file: SourceFile, table_id: str, schema: dict, recipe: Optional[dict], locate: Locate, memo: ReadMemo) -> pl.LazyFrame:
    """THE read of a source table: `read_plain` and, when `recipe` is handed in and the table takes part in the completion of the ids
    (`utils.id_completion`), the table with a line for every entity id of the union it lacks and its marker column, before any recipe step. The union is that
    of every table that takes part, each read from the file `locate` gives. Without `recipe` the table is as read from its file (the Source view of HOME)."""
    lf = read_plain(file, table_id, schema, memo)
    mine = participant_of(recipe, table_id) if recipe is not None else None
    if mine is not None:
        read = table_ids_as_read(recipe, participants(recipe), locate, memo, own=(mine.table, file, lf))
        own_ids = next(t.ids for t in read if t.table == mine.table)
        lf = complete_table(lf, mine, union_of(read), own_ids)
    return lf


def _ids_memo_key(recipe: dict, p: Participant, file: SourceFile) -> Optional[tuple]:
    """What decides the ids of a table as read: the bytes of its file and the declarations that shape the read (`utils.id_completion.plan_material`: the id column
    and its type, `strip`, `null_values`, the source). None when there is no file to hash (then nothing is kept: the table is read every time)."""
    path = Path(file.path)
    if not path.is_file():
        return None
    material = plan_material(recipe).get(p.table)
    if material is None:
        return None
    return (p.table, p.kind, p.id_column, hashlib.sha256(path.read_bytes()).hexdigest(), canonical_hash(material))


def _ids_of(recipe: dict, p: Participant, schema: dict, file: SourceFile, memo: ReadMemo, lf: Optional[pl.LazyFrame] = None) -> TableIds:
    """The ids of one table as read from its file. WHY a memo: an opening builds every table, and the completion of each one reads the ids of ALL the tables that
    take part, so without it the same files are read and checked again and again (the demo recipe: about four times slower to open). The key is the content of the
    file and the declarations that shape the read, so a changed file or a changed declaration is read again and the same bytes never give another set of ids; a
    read that fails is never kept. `lf` is a table already read, so that it is not read twice."""
    key = _ids_memo_key(recipe, p, file)
    if key is not None and key in memo.ids:
        return memo.ids[key]
    if lf is None:
        # WHY: the ingestion prints a line for every file column the recipe does not declare. A table read here for its ids has already told it (or tells it
        # when it is built); printing it again for every table that is built would bury the console in repeats.
        with contextlib.redirect_stdout(io.StringIO()):
            lf = read_plain(file, p.table, schema, memo)
    found = read_ids(lf, p)
    if key is not None:
        if len(memo.ids) >= IDS_MEMO_LIMIT:
            memo.ids.pop(next(iter(memo.ids)))   # the oldest goes first
        memo.ids[key] = found
    return found


def table_ids_as_read(recipe: dict, parts: list[Participant], locate: Locate, memo: ReadMemo,
                      own: Optional[tuple[str, SourceFile, pl.LazyFrame]] = None) -> list[TableIds]:
    """The ids of every table of `parts`, each table as read from its file (before any completion). `own` is a table already read (its id, its file, the table),
    so that it is not read twice. A table that cannot be read stops the completion of the others with the plain reason, which names it."""
    schemas = {table: schema for table, _kind, schema in candidate_tables(recipe)}
    read = []
    for p in parts:
        try:
            if own is not None and own[0] == p.table:
                read.append(_ids_of(recipe, p, schemas[p.table], own[1], memo, own[2]))
            else:
                read.append(_ids_of(recipe, p, schemas[p.table], locate(p.table, schemas[p.table]), memo))
        except Exception as exc:
            raise IngestionError(
                f"The ids of the table '{p.table}' could not be read, so the ids of the tables cannot be made equal: {exc}",
                tip=getattr(exc, "tip", None) or f"Check the file and the input_fields of '{p.table}' in the data analysis recipe.") from exc
    return read


def id_report(recipe: dict, locate: Locate, memo: ReadMemo) -> Optional[IdReport]:
    """The three checks of the ids of a recipe (D-0581, D-0590): the tables as read, then the same tables as the build reads them (after the completion).
    None when no table takes part. Warnings only: nothing here refuses a recipe. Reads every table that takes part, twice."""
    parts = participants(recipe)
    if not parts:
        return None
    schemas = {table: schema for table, _kind, schema in candidate_tables(recipe)}
    read = table_ids_as_read(recipe, parts, locate, memo)
    completed = []
    for p in parts:
        file = locate(p.table, schemas[p.table])
        completed.append(read_ids(read_table(file, p.table, schemas[p.table], recipe, locate, memo), p))
    return build_report(parts, read, completed)


def duplicate_ids_of(table_id: str, schema: dict, locate: Locate, memo: ReadMemo) -> list:
    """The entity ids that appear on more than one line of a table as it is read from its file (`utils.id_completion.duplicate_ids`: strip, missing-value
    words and declared type applied, no completion, no step); empty when the table declares no entity id (its file is then not asked for). The metadata data
    check refuses a file with such an id (D-0775, D-0828). Raises what the read raises."""
    columns = declared_id_columns(schema)
    if not columns:
        return []
    file = locate(table_id, schema)
    with contextlib.redirect_stdout(io.StringIO()):   # the ingestion's line for undeclared columns was printed when the table was read for the check
        lf = read_plain(file, table_id, schema, memo)
    return duplicate_ids(lf, columns[0], file.path if file_kind(file.path) == "tsv" else None)
