# engine: python-plotnine+python-polars (reads a source table into a Polars LazyFrame, completes its ids, chooses the engine entry that runs a tier and stores a built table; closes the matplotlib figure of a drawing proof)
"""The build of tables and plots shared by HOME and BLUEPRINT (D-1137; design round 2, section 1.2; slices BP-S8a, BP-S8b and BP-S8c): the read of a source
table, the parts of tier 1 (a table, a join), of tier 2 and of tier 3, the store of a built table in a folder the caller names, the plain error of a build that
failed, and the draw of a plot.

THE READ (BP-S8a). A source table is read the one way the build reads it: the ingestion with the declared types, `strip` and `null_values`
(`ingestion.ingest`), the read of the whole file once (ADR-034, `ingestion.validate_read`: a damaged file, a byte that is not UTF-8 (D-1190), a value that
does not fit its type is refused here, naming the table and the file), then, when the table takes part, the completion of the ids (D-0572 to D-0599, D-0613,
`utils.id_completion`): a line for every entity id of the union that the table lacks, with its marker column, before any recipe step.

THE PARTS (BP-S8b). `ingredient_parts` (a source table as read, the engine of its tier 1, its steps), `join_parts` (the engine, the steps and the assembler of
the tier 1 of a join, with the check of its ingredients), `tier2_parts` (the engine and the steps of a named T2), `tier3_parts` (a place of tier 3, the place it reads, the engine and its steps; a named T3 reads a named T2, the place "steps for this plot" of an audit copy a named T3, D-1612):
the one place that chooses what runs a tier (D-0219), read by HOME's build and by the plan of every place (D-0325), so the plan and the build cannot
differ. Nothing is run there. `tier3_frames` runs the steps of a tier 3 one at a time and checks each (BP-S8c): the table after step 1, after step 2, and so on.

THE STORE (BP-S8b). `tier1_path_for`, `tier2_path_for`, `tier3_path_for`, `plot_steps_path_for` (and `named_place_path_for`, which picks the one of a named place) name a stored table in a folder the CALLER names (`<recipe id>@<table>`, D-0771; a named T2 or T3 adds `__T2_<id>` or `__T3_<id>`, the place "steps for this plot" `__PS_<id>`: the name is made from the place, never from a plot, D-1473);
`store_table` writes it with its key in the footer (ADR-089, ADR-101), and the key and cache are the caller's (HOME's keys of its session; BLUEPRINT's own).

THE FAILURE EXPLANATIONS (BP-S8b, BP-S8c). `explain_table_failure`, `explain_join_failure`, `explain_tier2_failure`, `explain_tier3_failure`: a build that failed when its table was computed
says which table, which tier and which step (D-0176, D-0326), found by running a prefix of the steps at a time (`utils.build_failure`), only after a failure. The plain error carries the same place as data,
`failed_at` (`FailedAt`: name, tier, step), for BLUEPRINT's preview (BP-S13); the sentence is unchanged.
`inputs_changed_during_build_notice`: the words for a table built while its inputs changed (STALE-KEY-STORE-1).

THE DRAW (BP-S8c). `draw_plot` draws a plot from its table by the one path: the recipe the plot engine draws from (`utils.plot_render_recipe`, with the
`plot_defaults` of the recipe) and the checked draw (`viz_factory.checked_plot.draw_checked`: every failure of a plot is the one error form that names the
plot and the layer), and returns the figure; `draw_plot_proof` draws once and closes the figure (the proof that a plot draws, D-0335: HOME's opening).

What is HOME's stays in HOME: which file a table is read from (the session's copies, D-1034; no path is read in place of a session's file,
D-0968) and the name of that file the user knows; the keys and the cache of its view; the audit copies. The caller hands the file in as a `SourceFile`,
and a `locate(table, schema)` that gives the `SourceFile` of any table (and raises its own plain error when a table has no file). HOME's
`DataOrchestrator` resolves them from its session files (`DataOrchestrator.locator`); BLUEPRINT resolves them from its example-data file.

What is kept between reads is a `ReadMemo` the caller owns: the files read in full without an error and the ids of a table as read, both keyed by
the content of the file and the declarations that shape the read, so the same bytes never give another answer and a changed file is read again.

Rule (`app/tests/test_import_boundary.py`, rule 2): nothing here imports `app.modules`, `app.handlers` or `app.src`.

Consumed by: `app/modules/orchestrator.py` (every read of a source table and every build of HOME), `app/shared/plan_composer.py` (the plan of every place).
If deleted: no source table is read and no table is built.

# @deps
# provides: function:refuse_an_unsound_audit_form (the engine's own refusal before any build or plan: the removed two-list key, an unsound audit copy), class:SourceFile, constant:SESSION_COPY_ADVICE, function:tip_of, class:ReadMemo, constant:IDS_MEMO_LIMIT, function:read_plain, function:read_table, function:table_ids_as_read, constant:Held, function:id_report, function:duplicate_ids_of, function:repeated_lines_of, function:empty_cells_of, constant:TIER1_KEY_META, constant:TIER2_KEY_META, constant:TIER3_KEY_META, constant:STORED_SEPARATOR, function:stored_stem, function:tier1_path_for, function:tier2_path_for, function:tier3_path_for, function:plot_steps_path_for, function:named_place_path_for, function:store_table, function:schemas_of, function:ingredient_parts, class:JoinParts, function:join_parts, function:tier2_parts, function:tier3_parts, function:tier3_frames, function:explain_table_failure, function:explain_join_failure, function:broken_table_of_join, function:explain_tier2_failure, function:explain_tier3_failure, function:inputs_changed_during_build_notice, function:draw_plot, function:draw_plot_proof, function:rows_of
# consumes: libs/utils/src/utils/portable_names.py (nfc: the stored name is written in NFC, D-1283), libs/ingestion/src/ingestion/ingestor.py (ingest, validate_read, file_kind), libs/ingestion/src/ingestion/repeated_lines.py (of_parquet, RepeatedLines), libs/ingestion/src/ingestion/declared.py (unsaid_empty_cells, empty_cell_lists), libs/transformer/src/transformer/anchor.py (write_anchor), app/shared/engines.py (data_entry: the engine that runs a tier, D-0219), libs/utils/src/utils/build_failure.py (first_failing_step, without_step_words, with_tip, step_failure_error, table_failure_error, computed_failure, whole_column_failure, without_counts), libs/utils/src/utils/id_completion.py (participants, participant_of, candidate_tables, plan_material, read_ids, union_of, complete_table, build_report, duplicate_ids, declared_id_columns), libs/utils/src/utils/place_names.py (place_name: the name of a place, D-1766), libs/utils/src/utils/recipe_tiers.py (join_from, named_place_index, place_kind, PLOT_STEPS, plot_entries), libs/utils/src/utils/table_keys.py (canonical_hash, CACHE_VERSION_META, ENGINE_CACHE_VERSION), libs/utils/src/utils/plot_render_recipe.py (plot_render_recipe: the recipe the plot engine draws from), libs/viz_factory/src/viz_factory/checked_plot.py (draw_checked: the checked draw), libs/utils/src/utils/errors.py
# consumed_by: app/modules/orchestrator.py, app/shared/plan_composer.py, app/shared/opening_build.py, app/modules/audit_run.py, app/modules/audit_trial.py, app/modules/steps_effect.py, app/modules/t3_audit_engine.py, app/modules/name_budget.py, app/modules/data_import_check.py, app/modules/gallery_examples.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/handlers/opening_handlers.py, app/src/bootloader.py, assets/scripts/golden_baseline.py, assets/scripts/recipe_pictures.py, assets/scripts/retest_walkthrough.py, app/tests/test_shared_read_table.py, app/tests/test_shared_build_parts.py, app/blueprint/preview_service.py, app/tests/test_blueprint_preview_service.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0613, D-1190, D-1034, D-0968, D-0771, D-0219, D-0176, D-0326, D-0343), .claude/rules/rules_data_engine.md
# @end_deps
"""
import contextlib
import copy
import gc
import hashlib
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

import polars as pl

from ingestion.ingestor import file_kind, ingest, validate_read
from ingestion.declared import empty_cell_lists, unsaid_empty_cells
from ingestion.repeated_lines import RepeatedLines, of_parquet
from transformer.anchor import write_anchor
from app.shared.plot_rows_line import has_no_row, no_row_line
from app.shared.engines import data_entry
from utils.recipe_fault import SESSION_COPY_ADVICE      # noqa: F401 - the one sentence, offered to the readers of the build
from utils.place_names import place_name
from utils.build_failure import (NO_STEP, computed_failure, first_failing_step, narrowing, short_engine_text, step_failure_error, table_failure_error, whole_column_failure, without_counts,
                                 with_tip, without_step_words)
from utils.errors import DataAnalysisRecipeError, FailedAt, IngestionError, SPARMVET_Error, TransformationError
from utils.formula_check import NOT_GUESSED, YEAR_NOT_WRITTEN
from utils.id_completion import (IdReport, Participant, TableIds, build_report, candidate_tables, complete_table, declared_id_columns, duplicate_ids,
                                 participant_of, participants, plan_material, read_ids, union_of)
from utils import portable_names
from utils.plot_render_recipe import plot_render_recipe
from utils import recipe_tiers
from utils.recipe_tiers import PLOT_STEPS, join_from, named_place_index, place_kind, plot_entries
from utils.table_keys import CACHE_VERSION_META, ENGINE_CACHE_VERSION, LoadedDataAnalysisRecipe, canonical_hash

# How many sets of ids a `ReadMemo` keeps (the oldest goes first). PROVISIONAL.
IDS_MEMO_LIMIT = 512


@dataclass(frozen=True)
class SourceFile:
    """The file a source table is read from (`path`) and its name as the user knows it, for a message (`shown`): a copy the app holds is named by its
    hash, a name nobody saw, so the caller hands in the name the file had when it came in."""
    path: Path
    shown: str
    copy_advice: str = ""      # the recipe that reads this file is the view's own copy, which the user cannot change: the sentence that says what to do (`copy_advice_for`)


def _with_advice(tip: str, copy_advice: str) -> str:
    """An advice to change the recipe, with what to do when the recipe read is the view's own copy (`utils.recipe_fault.copy_advice_for`)."""
    return f"{tip} {copy_advice}" if copy_advice else tip


def _advice(tip: str, locate: Callable, table_id: str, schema: dict) -> str:
    """`_with_advice` for the table `table_id`. A table whose file cannot be found adds nothing: the explanation of a failure never fails."""
    try:
        copy_advice = locate(table_id, schema).copy_advice
    except Exception:      # noqa: BLE001 - the advice is added to the explanation of another failure, which is what the user must read
        copy_advice = ""
    return _with_advice(tip, copy_advice)


def tip_of(error: IngestionError, copy_advice: str) -> str:
    """The way out of a refused read, with what to do when the recipe read is the view's own copy and the advice is to change it (empty cells)."""
    return _with_advice(error.tip, copy_advice) if getattr(error, "holds_empty_cell", False) else error.tip


# The file of another table that takes part in the completion of the ids. Raises its own plain error when the table has no file.
Locate = Callable[[str, dict], SourceFile]


@dataclass
class ReadMemo:
    """What a reader keeps between reads, in memory only: the files (by content and declarations) that were read in full without an error, what that read found of
    lines that are there more than once, and the ids of a table as read (by the content of its file and the declarations that decide them). One per owner: HOME
    keeps one per orchestrator."""
    read_ok: set = field(default_factory=set)
    repeats: dict = field(default_factory=dict)
    ids: dict = field(default_factory=dict)


def read_plain(file: SourceFile, table_id: str, schema: dict, memo: ReadMemo) -> pl.LazyFrame:
    """A source table as the ingestion reads it from `file`: the declared types, `strip` and `null_values`, and nothing else (no completion, no recipe step).
    The file is read in full once (ADR-034): a damaged file raises IngestionError here, naming the table and the file, not a raw Polars error later."""
    try:
        lf = ingest(file.path, table_id, schema)
    except IngestionError as error:
        # a rule of the recipe (a header, a type) names the table; the file it was read from is added so that the person knows which file to correct
        tip = tip_of(error, file.copy_advice)
        named = file.shown in error.message or Path(file.path).name in error.message
        if named and tip == error.tip:
            raise
        raise IngestionError(error.message if named else f"{error.message} (file: {file.shown})", tip=tip, pipeline_error=error.pipeline_error) from error
    _validate_content(lf, table_id, schema, file, memo)
    return lf


def _validate_content(lf: pl.LazyFrame, table_id: str, schema: dict, file: SourceFile, memo: ReadMemo) -> Optional[RepeatedLines]:
    """Read the file once in full, so that a damaged file raises IngestionError (naming the table and the file, with a tip) HERE, at the read, and not as a raw
    Polars error at the first `.collect()` of the lazy frame (ADR-034). The result is kept for the same bytes and the same declarations, so a file is read in full
    once, not once per reader. A file that changes after this check and before a later collect is outside what this can promise; the later collect then fails
    with the engine's own error, which the build turns into a plain one. Returns the lines of the file that are there more than once (D-0747), or None."""
    path = Path(file.path)
    try:
        key = (str(path), hashlib.sha256(path.read_bytes()).hexdigest(),
               canonical_hash({k: v for k, v in schema.items() if k not in ("tier1", "tier2", "tier3", "completion")}))
    except (OSError, TypeError, ValueError):
        key = None      # nothing to key on: the file is read in full every time
    if key is not None and key in memo.read_ok:
        return memo.repeats.get(key)
    found: list = []
    validate_read(lf, table_id, file.shown or path.name, path=path, repeats_to=found)
    if file_kind(path) == "parquet":
        found += [repeated for repeated in [of_parquet(path)] if repeated]
    repeated = found[0] if found else None
    if key is not None:
        memo.read_ok.add(key)
        memo.repeats[key] = repeated
    return repeated


def repeated_lines_of(table_id: str, schema: dict, locate: Locate, memo: ReadMemo) -> Optional[str]:
    """The warning for a table whose file holds lines more than once, the same in every column (D-0747), or None. The file is found as for every read; a file that
    was already read is not read again (`memo`). The one sentence of every screen, log and export. Raises what the read raises."""
    file = locate(table_id, schema)
    with contextlib.redirect_stdout(io.StringIO()):   # the ingestion's line for undeclared columns was printed when the table was read
        lf = ingest(file.path, table_id, schema)
    repeated = _validate_content(lf, table_id, schema, file, memo)
    return repeated.words(table_id) if repeated else None


def empty_cells_of(table_id: str, schema: dict, locate: Locate, memo: ReadMemo) -> Optional[str]:
    """The warning for a table that holds empty cells in columns whose list of missing-value texts does not name the empty text (D-1855), or None. The cells are
    empty texts in the table, which the recipe maker may not mean. The one sentence of every screen; it informs and refuses nothing. Raises what the read raises."""
    file = locate(table_id, schema)
    with contextlib.redirect_stdout(io.StringIO()):   # the ingestion's line for undeclared columns was printed when the table was read
        lf = read_plain(file, table_id, schema, memo)
    fields = schema.get("input_fields") or {}
    found = unsaid_empty_cells(lf, schema, fields)
    if not found:
        return None
    columns = ", ".join(f"{column} ({count} {'cell' if count == 1 else 'cells'})" for column, count in found.items())
    said = (f"The table '{table_id}' has empty cells that are kept as empty text, not as \"no value\": {columns}. "
            f"If an empty cell means no value there, add \"\" to {empty_cell_lists(list(found), fields)} in the recipe.")
    return _with_advice(said, file.copy_advice)


# The ids one action has already read of the OTHER tables, {table id: (the path of its file, its ids)}: see `table_ids_as_read`.
Held = dict


def read_table(file: SourceFile, table_id: str, schema: dict, recipe: Optional[dict], locate: Locate, memo: ReadMemo,
               held: Optional[Held] = None) -> pl.LazyFrame:
    """THE read of a source table: `read_plain` and, when `recipe` is handed in and the table takes part in the completion of the ids
    (`utils.id_completion`), the table with a line for every entity id of the union it lacks and its marker column, before any recipe step. The union is that
    of every table that takes part, each read from the file `locate` gives. Without `recipe` the table is as read from its file (the Source view of HOME).
    `held`: as in `table_ids_as_read`."""
    lf = read_plain(file, table_id, schema, memo)
    mine = participant_of(recipe, table_id) if recipe is not None else None
    if mine is not None:
        read = table_ids_as_read(recipe, participants(recipe), locate, memo, own=(mine.table, file, lf), held=held)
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
                      own: Optional[tuple[str, SourceFile, pl.LazyFrame]] = None, held: Optional[Held] = None) -> list[TableIds]:
    """The ids of every table of `parts`, each table as read from its file (before any completion). `own` is a table already read (its id, its file, the table),
    so that it is not read twice. A table that cannot be read stops the completion of the others with the plain reason, which names it.

    `held` is what ONE action (one build of one table, one report of the ids) has read so far; the caller makes it empty, hands it to each read of that action
    and drops it at the end. Without it every table that is read hashes the files of all tables that take part, once more for each table of the action. A table
    that is not `own` and was read earlier in the action from the same file, which is still there, is not read or hashed again. `own` is always hashed, so the
    ids of the table being completed are those of its file as it is now. `held` never outlives the action: a file that changes is read again by the next one,
    and the check that a stored table still belongs to its files (the keys) does not use it."""
    schemas = {table: schema for table, _kind, schema in candidate_tables(recipe)}
    read = []
    for p in parts:
        try:
            if own is not None and own[0] == p.table:
                file = own[1]
                ids = _ids_of(recipe, p, schemas[p.table], file, memo, own[2])
            else:
                file = locate(p.table, schemas[p.table])
                earlier = held.get(p.table) if held is not None else None
                if earlier is not None and earlier[0] == str(file.path) and Path(file.path).is_file():
                    ids = earlier[1]
                else:
                    ids = _ids_of(recipe, p, schemas[p.table], file, memo)
            read.append(ids)
            if held is not None:
                held[p.table] = (str(file.path), ids)
        except Exception as exc:
            refusal = IngestionError(
                f"The ids of the table '{p.table}' could not be read, so the ids of the tables cannot be made equal: {exc}",
                tip=getattr(exc, "tip", None) or _advice(f"Check the file and the input_fields of '{p.table}' in the data analysis recipe.", locate, p.table, schemas[p.table]))
            refusal.cause_table = p.table      # the table that could not be read: a table that only fails because of it is told under it (opening_build.run_opening)
            raise refusal from exc
    return read


def id_report(recipe: dict, locate: Locate, memo: ReadMemo) -> Optional[IdReport]:
    """The three checks of the ids of a recipe (D-0581, D-0590): the tables as read, then the same tables as the build reads them (after the completion).
    None when no table takes part. Warnings only: nothing here refuses a recipe. Reads every table that takes part, twice; the ids of the others that a completion needs
    are those the report has read already (`held`), not read again for each table."""
    parts = participants(recipe)
    if not parts:
        return None
    schemas = {table: schema for table, _kind, schema in candidate_tables(recipe)}
    held: Held = {}
    read = table_ids_as_read(recipe, parts, locate, memo, held=held)
    completed = []
    for p in parts:
        file = locate(p.table, schemas[p.table])
        completed.append(read_ids(read_table(file, p.table, schemas[p.table], recipe, locate, memo, held), p))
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


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# The store: the stored tables of a recipe, in a folder the caller names (D-0771; ADR-089, ADR-101; slice BP-S8b)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

# The key of the table a stored file holds, in the footer of the file: the Tier 1 key (ADR-089, ADR-101: a key per table), the Tier 2 key (ADR-089 point 6), the Tier 3
# key of a plot with tier-3 steps of its own (D-0343). A stored table is served only while its key is the key wanted now (`transformer.anchor.read_anchor_if_key`).
TIER1_KEY_META = "sparmvet_tier1_key"
TIER2_KEY_META = "sparmvet_tier2_key"
TIER3_KEY_META = "sparmvet_tier3_key"

# The one naming of the stored tables of every recipe in ONE folder (D-0771; the form `<recipe id>@<table>` is PROVISIONAL, ledger H-10 option a): every writer and
# every reader of a stored Tier 1, Tier 2 or Tier 3 file asks `tier1_path_for`, `tier2_path_for`, `tier3_path_for`, `plot_steps_path_for` or `named_place_path_for`; no other code spells the name of
# a stored table.
STORED_SEPARATOR = "@"


def stored_stem(recipe_id: str, table: str) -> str:
    """`<recipe id>@<table>`. Neither part may be empty or hold the separator (two different pairs could then give one name, and a file of one recipe
    could be taken for the file of another): such an id is refused in plain words, never changed."""
    for what, text in (("data analysis recipe", recipe_id), ("table", table)):
        if STORED_SEPARATOR in text or not text:
            raise ValueError(f"The {what} id '{text}' cannot be used to name a stored table: an id is not empty and does not hold '{STORED_SEPARATOR}'. Rename it.")
    # the stored name is written in NFC (D-1283): an id that arrived in the other Unicode form names the same file as the one-piece letter (ids are compared after NFC, D-1286)
    return f"{portable_names.nfc(recipe_id)}{STORED_SEPARATOR}{portable_names.nfc(table)}"


def tier1_path_for(folder: Path, recipe_id: str, table: str) -> Path:
    """Where the Tier 1 parquet of a table of a recipe lives: `<recipe id>@<table>.parquet` in the folder of the stored tables. Two recipes that use the
    same table id store in the same folder without sharing a file (D-0771)."""
    return Path(folder) / f"{stored_stem(recipe_id, table)}.parquet"


def _place_part(kind: str, place_id: str) -> str:
    """`__T2_<id>`, `__T3_<id>` or `__PS_<id>`, the part of a stored name that a named place adds. An id that is empty or holds the separator, a path separator or a dot is refused in
    plain words, as `stored_stem` refuses a table id (a name is never changed; D-1463: the id of a place follows the portable form of table ids)."""
    if not isinstance(place_id, str) or not place_id or STORED_SEPARATOR in place_id or "/" in place_id or "\\" in place_id or "." in place_id:
        raise ValueError(f"The place id '{place_id}' cannot be used to name a stored table: an id is not empty and holds none of '{STORED_SEPARATOR}', '/', a backslash or a dot. Rename it.")
    return f"__{kind}_{portable_names.nfc(place_id)}"


def tier2_path_for(tier1_path: Path, place_id: str) -> Path:
    """Where the Tier 2 parquet of a named T2 lives: next to the Tier 1 parquet of its table, `<recipe id>@<table>__T2_<named T2 id>.parquet`. A table may hold several
    named T2s, each in its own file."""
    tier1_path = Path(tier1_path)
    return tier1_path.with_name(f"{tier1_path.stem}{_place_part('T2', place_id)}{tier1_path.suffix}")


def tier3_path_for(folder: Path, recipe_id: str, table: str, place_id: str) -> Path:
    """Where the Tier 3 parquet of a named T3 lives: `<recipe id>@<table>__T3_<named T3 id>.parquet` in the folder of the stored tables, `table` being the table it is
    written in. Only a named T3 with steps has one; a table with no named T3 has a T3 equal to its T2 and stores nothing (D-1470)."""
    return Path(folder) / f"{stored_stem(recipe_id, table)}{_place_part('T3', place_id)}.parquet"


def plot_steps_path_for(folder: Path, recipe_id: str, table: str, place_id: str) -> Path:
    """Where the parquet of the place "steps for this plot" lives (D-1612): `<recipe id>@<table>__PS_<place id>.parquet`. Its own name, next to the one of the named T3 it reads, so a step for one
    plot never touches the stored table the other plots read."""
    return Path(folder) / f"{stored_stem(recipe_id, table)}{_place_part(PLOT_STEPS, place_id)}.parquet"


def named_place_path_for(raw: dict, folder: Path, recipe_id: str, place_id: str) -> Path:
    """Where the stored table of a named place of the recipe `raw` lives in `folder`, whatever its kind (`recipe_tiers.place_kind`). KeyError when the recipe has no such place."""
    held = named_place_index(raw).get(place_id)
    if held is None:
        raise KeyError(f"The recipe has no named place '{place_id}'.")
    kind, table = place_kind(raw, place_id), held[1]
    if kind == "T2":
        return tier2_path_for(tier1_path_for(folder, recipe_id, table), place_id)
    return (plot_steps_path_for if kind == PLOT_STEPS else tier3_path_for)(folder, recipe_id, table, place_id)


def store_table(lf: pl.LazyFrame, path: Path, key_meta: str, key: str, *, join_checks: Optional[list] = None,
                still_valid: Optional[Callable[[], bool]] = None) -> pl.LazyFrame:
    """Store a built table at `path` (a name `tier1_path_for`, `tier2_path_for` or `tier3_path_for` gives in the folder the caller names) and return a lazy scan
    of the stored file. The file carries `key` under `key_meta` and the cache version of the engine (`utils.table_keys.ENGINE_CACHE_VERSION`) in its footer, so
    it is served again only under the same key. `still_valid` is asked once the file is complete: False means the inputs of the key changed while the table was
    built, and the table is returned in memory and NOT stored (STALE-KEY-STORE-1). `join_checks` lets a refused `validate` of a join be told in plain words.
    Raises the engine's own error (a Polars error) when the table cannot be computed: the caller explains it (`explain_table_failure` and the others)."""
    return write_anchor(lf, str(path), key=key, metadata={key_meta: key, CACHE_VERSION_META: ENGINE_CACHE_VERSION},
                        join_checks=join_checks, still_valid=still_valid)


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# The parts of a tier: what runs it, chosen in one place for the build and the plan of every place (BP-S8b)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

def schemas_of(recipe: dict) -> dict:
    """{dataset_id: schema} of a recipe mapping: data schemas, metadata, additional datasets. The one reading, shared by the build and the plan of every place."""
    schemas: dict = {}
    schemas.update(recipe.get("data_schemas", {}))
    if "metadata_schema" in recipe:
        schemas["metadata_schema"] = recipe["metadata_schema"]
    schemas.update(recipe.get("additional_datasets_schemas", {}))
    return schemas


def _place_shown(raw: Any, ident: str, tier: int = 1, table: bool = True) -> str:
    """The name of a place as HOME says it (D-1766), for a sentence the user reads: "T1: <table>", "T2: <label>", "T3: <label>". Without a recipe a table is named by its id."""
    if tier == 1:
        return place_name(raw, f"T1:{ident}") if raw else f"T1: {ident}"
    kind = "T2" if tier == 2 else (PLOT_STEPS if place_kind(raw, ident) == PLOT_STEPS else "T3")
    return place_name(raw, f"{kind}:{ident}", table=table)


def _in_recipe(raw: Any, ident: str, tier: int = 1) -> str:
    """`_place_shown`, with the id the recipe writes the place under when the shown name is another: for a tip that says where to correct the recipe."""
    name = _place_shown(raw, ident, tier)
    plain = _place_shown(raw, ident, tier, table=False)
    return name if plain.partition(": ")[2] == ident else f"{name} (its id there is '{ident}')"


def refuse_an_unsound_audit_form(loaded: LoadedDataAnalysisRecipe, recipe_id: str) -> None:
    """The engine's own refusal, asked before any table or plot is built from `loaded` (D-0332 as changed by D-1280).

    1. A recipe, an audit copy or not, that holds the key of the removed two-list form (`audit_steps` in a tier) is refused with the new form named (D-1280), whatever way it came:
       nothing is read from it, never silently ignored.
    2. An audit copy is run only when it is the original plus sound audit steps: `utils.audit_copy.integrity_errors` against the recipe it was made from
       (`ResolvedRecipe.original_raw`, set by `loaded_from_resolved`), so a caller that builds a copy by hand and goes to `materialize_*` directly meets the same
       refusals as `run_audit` (an action that is not allowed, a missing reason, a dropped key column). A copy built without its original is refused.
    A recipe that is not an audit copy is run as it is written: an audit step in a recipe read from a file is judged by the recipe check (ST08) when the file is loaded."""
    old_form = recipe_tiers.old_form_places(loaded.raw)
    if old_form:
        raise DataAnalysisRecipeError(f"The recipe '{recipe_id}' holds {recipe_tiers.OLD_AUDIT_LIST} at {', '.join(old_form)}. {recipe_tiers.TWO_LIST_REMOVED}",
                                      tip="Rewrite the steps in the new form, or run the recipe the app wrote with its audit.")
    if not loaded.is_audit_copy:
        return
    problems = loaded.config.integrity_problems()
    if problems:
        raise DataAnalysisRecipeError(
            f"The audit copy of '{recipe_id}' is not the original plus sound audit steps, so it is not run: " + " ".join(problems),
            tip="Add the audit steps only through the audit (add_step), never by hand.")


def ingredient_parts(table_id: str, schema: dict, recipe: Optional[dict], locate: Locate, memo: ReadMemo,
                     held: Optional[Held] = None) -> tuple[pl.LazyFrame, Any, list]:
    """(the source table as read, the data engine of its tier 1, the steps of its tier 1): the tier 1 of a source table, before it runs.

    The one place that reads a source table and chooses what runs on it: the table is read by `read_table` from the file `locate(table_id, schema)` gives (the
    completion of the ids included when `recipe` is handed in), the engine is the tier's own `data_engine`, else the recipe's (D-0219), and the steps are the
    engine's validated reading of the tier (its `steps` as written, an audit step of an audit copy included, D-1280). The build runs the steps on the table; the plan of
    every place (`app/shared/plan_composer.py`, D-0325) reads the columns after each step of the same lists, so the plan and the build cannot differ in what
    they read or run. Nothing is run here."""
    lf = read_table(locate(table_id, schema), table_id, schema, recipe, locate, memo, held)
    engine = data_entry(recipe, schema, "tier1", where=_place_shown(recipe, table_id))
    rules = engine.wrangler.tier_steps(schema, "tier1")
    return lf, engine, rules


@dataclass(frozen=True)
class JoinParts:
    """What `join_parts` chose for the tier 1 of a join: the data engine, its steps (as written, an audit step included), the ingredient ids in the order
    written (the first is the base), the assembler the build assembles with, and `new_assembler`, a fresh one over the same ingredients (the assembler keeps
    what it checked; a reader that assembles several prefixes asks for one each time). `new_assembler(so_far)` starts from `so_far`, the table an earlier
    stretch of the steps gave, in the place of the base; the right tables stay the ingredients."""
    engine: Any
    steps: list
    ingredient_ids: list
    assembler: Any
    new_assembler: Callable[..., Any]


def join_parts(recipe_id: str, recipe: dict, collection_id: str, collection_spec: dict, ingredients: dict, all_schemas: dict) -> JoinParts:
    """The engine, the steps and the assembler of the tier 1 of one join, from the tier-1 tables of its ingredients (`ingredients`: dataset id -> table).

    The one place that chooses what assembles a join and checks that it can: an ingredient that is not a data schema of the recipe, or a join with no
    ingredient, raises the recipe error. The build assembles with it; the plan of every place (`app/shared/plan_composer.py`) reads the columns after each
    prefix of the same steps. Nothing is assembled here."""
    engine = data_entry(recipe, collection_spec, "tier1", where=_place_shown(recipe, collection_id))
    steps = engine.wrangler.tier_steps(collection_spec, "tier1")

    ingredient_ids = join_from(collection_spec)        # `from: [A, B]`, the first is the base (D-1454); the written order is kept
    unknown = [ds_id for ds_id in ingredient_ids if ds_id not in ingredients]
    if unknown or not ingredient_ids:
        what = f"names {', '.join(repr(u) for u in unknown)}, which is not a data schema of this recipe" if unknown else "has no tables in its from:"
        raise DataAnalysisRecipeError(
            f"The join '{collection_id}' of data analysis recipe '{recipe_id}' {what}. "
            f"Data schemas: {', '.join(sorted(all_schemas)) or 'none'}.")
    assembly_ingredients = {ds_id: ingredients[ds_id] for ds_id in ingredient_ids}

    # A step that names an ingredient the join does not hold fails in the assembler; no step is skipped.
    assembler = engine.assembler(assembly_ingredients, recipe_id=recipe_id, join_id=collection_id)

    def new_assembler(so_far=None):
        tables = assembly_ingredients if so_far is None else {"the steps before": so_far, **assembly_ingredients}
        return engine.assembler(tables, recipe_id=recipe_id, join_id=collection_id)

    return JoinParts(engine, steps, ingredient_ids, assembler, new_assembler)


def _place_body(raw: dict, place_id: str, tier: str, what: str) -> tuple[str, dict]:
    """(the table a named place is written in, the place), or the recipe error when the recipe has no named place `place_id` of tier `tier` (`what`: 'T2' or 'T3')."""
    held = named_place_index(raw).get(place_id)
    if held is None or held[0] != tier:
        raise DataAnalysisRecipeError(f"The data analysis recipe has no named {what} '{place_id}'.",
                                      tip=f"A named {what} is written inside its table, under `{tier}:`; a plot reads a place with its `from:`.")
    return held[1], held[2]


def _engine_input(place: dict, tier: str) -> dict:
    """The place as the engine's reader of a tier takes it: `{tier: {data_engine?, steps}}`. The `ui_label`, `why` and `description` of a place are the author's words, not
    the engine's; the engine reads the engine and the steps only (and refuses what else a tier holds)."""
    return {tier: {key: place[key] for key in ("data_engine", "steps") if key in place}}


def tier2_parts(raw: dict, place_id: str) -> tuple[Any, list]:
    """(the data engine of a named T2, its steps, an audit step included).

    The one place that chooses what runs a named T2. The engine of the place is chosen also when it has no steps: a place that names an engine this app has no
    library for is refused, never skipped (D-0050). The build and the plan of every place (`app/shared/plan_composer.py`) read it here. The steps are the engine's
    validated reading of the place (`tier_steps`), so a place is refused the way a tier was."""
    _, place = _place_body(raw, place_id, "tier2", "T2")
    held = _engine_input(place, "tier2")
    engine = data_entry(raw, held, "tier2", where=_place_shown(raw, place_id, 2))
    return engine, engine.wrangler.tier_steps(held, "tier2")


def tier3_parts(recipe_id: str, raw: dict, place_id: str) -> tuple[dict, str, Any, list]:
    """(the place of tier 3, the id of the place it reads, its data engine, its steps), or the recipe error when the recipe has no such place or it reads no place it may read: a named T3 reads a
    named T2, the place "steps for this plot" that the audit made reads a named T3 (D-1612, `recipe_tiers.place_kind`).

    The one place that chooses what runs a place of tier 3 (the build `materialize_tier3` and `app/shared/plan_composer.py` read it here)."""
    _, place = _place_body(raw, place_id, "tier3", "T3")
    source = place.get("from")
    held = named_place_index(raw).get(source) if isinstance(source, str) else None
    if place_kind(raw, place_id) != PLOT_STEPS and (held is None or held[0] != "tier2"):
        raise DataAnalysisRecipeError(f"{_place_shown(raw, place_id, 3)} (recipe '{recipe_id}') reads {source!r}, which is not a named T2, so it has no table.",
                                      tip="A named T3 reads a named T2 of its own table (`from:`).")
    # The engine of the tier is chosen before anything is built, also when it has no steps: an engine this app has no library for
    # is refused, never skipped (D-0050), as for the other tiers.
    inner = _engine_input(place, "tier3")
    engine = data_entry(raw, inner, "tier3", where=_place_shown(raw, place_id, 3))
    return place, source, engine, engine.wrangler.tier_steps(inner, "tier3")


def tier3_frames(runner: Any, lf: pl.LazyFrame, steps: list, recipe_id: str, place_id: str, *, raw: Any, copy_advice: str = ""):
    """The table after step 1, after step 2, ... of a place of tier 3 (a named T3, or the steps for one plot): (number, lazy table), one step at a time through the same runner.

    A copy of each step is run (the dicts belong to the recipe kept in memory). The schema is read after each step so that a missing column or a wrong type
    shows here and not at the first read of the table; a step that cannot be applied raises the plain error that names the place and the step. The build
    takes the last table; the plan of every place reads the schema of each (`app/shared/plan_composer.py`): one code, so they cannot differ."""
    for number, step in enumerate(steps, start=1):
        action = step.get("action") if isinstance(step, dict) else None
        try:
            lf = runner.run(lf, [copy.deepcopy(step)])
            lf.collect_schema()
        except Exception as exc:
            said = str(exc) if isinstance(exc, SPARMVET_Error) else short_engine_text(exc)
            said = without_step_words(said, action)           # the step runner already names the step: said once, here
            why = (with_tip(said, exc) if isinstance(exc, SPARMVET_Error) else said).strip()
            failure = TransformationError(
                f"{_place_shown(raw, place_id, 3)} cannot be applied: step {number} ('{action}') failed: {why}",
                tip=_with_advice(f"Correct or remove step {number} of {_in_recipe(raw, place_id, 3)} in the data analysis recipe '{recipe_id}'.", copy_advice))
            failure.failed_at = FailedAt(place_id, 3, number)
            raise failure from exc
        yield number, lf


def date_from_text_refusals(recipe_id: str, recipe: dict, tables: dict) -> list:
    """(place, error) for every join and every named place whose steps would read a date from text without a written format (item 418), found by planning the
    steps on the tier-1 tables (`tables`): nothing is collected by the plan. Where the types of a recipe are not declared, only running the step can tell, so
    the data check plans them. Any other failure of a plan is left to the build, which explains it."""
    all_schemas = schemas_of(recipe)
    built: dict = dict(tables)
    told: list = []

    def run(where: str, make: Callable[[], pl.LazyFrame]) -> Optional[pl.LazyFrame]:
        try:
            lf = make()
            lf.collect_schema()
            return lf
        except Exception as exc:  # noqa: BLE001 - only the refusal of this rule is told here
            if any(phrase in f"{exc} {getattr(exc, 'tip', '')}" for phrase in (NOT_GUESSED, YEAR_NOT_WRITTEN)):
                told.append((where, exc))
            return None

    for join_id, spec in (recipe.get("joins") or {}).items():
        def assemble(join_id=join_id, spec=spec):
            parts = join_parts(recipe_id, recipe, join_id, spec, built, all_schemas)
            return parts.assembler.assemble(copy.deepcopy(parts.steps))
        lf = run(f"joins.{join_id}", assemble)
        if lf is not None:
            built[join_id] = lf

    places = named_place_index(recipe)
    done: dict = {}

    def place(place_id: str) -> Optional[pl.LazyFrame]:
        if place_id in done:
            return done[place_id]
        done[place_id] = None       # also what a place that reads itself gets
        tier, owner, _body = places[place_id]

        def make() -> pl.LazyFrame:
            if tier == "tier2":
                engine, steps = tier2_parts(recipe, place_id)
                return engine.wrangler().run(built[owner], copy.deepcopy(steps))
            _entry, source, engine, steps = tier3_parts(recipe_id, recipe, place_id)
            lf = place(source)
            if lf is None:
                raise KeyError(source)
            for _number, lf in tier3_frames(engine.wrangler(), lf, steps, recipe_id, place_id, raw=recipe):
                pass
            return lf

        if owner in built:
            done[place_id] = run(place_id, make)
        return done[place_id]

    for place_id in places:
        place(place_id)
    return told


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# The failure explanations: a build that failed says which table, which tier and which step (D-0176, D-0326; `utils.build_failure`)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

_TIP_STEP = "Correct the step the message names, or the values of the column it reads in the data"
_TIP_NO_STEP = "Check the steps that read the column the message names, and the values of that column in the data"      # PROVISIONAL words


def _explained(exc: BaseException, where: str, tip: str, steps: list, run: Optional[Callable[[list], Any]], name: str, tier: int,
               apply: Optional[Callable[[Any, Any], Any]] = None) -> Exception:
    """The plain error: the step to correct (`first_failing_step`, a prefix of the steps at a time) named with `where`; without one (no prefix to run, the
    search itself failed, or it cannot be sure of the step) the place and the engine's sentence. A count of failing values is that of the whole column: the failing step is run again with
    `apply(table, step)` on the whole table before it, and where that cannot be done the sentence gives no number. The error carries `failed_at` (`FailedAt`)."""
    def prefix(k: int) -> Any:
        return run(copy.deepcopy(steps[:k]))

    try:
        found = first_failing_step(prefix, len(steps), narrowing(run, steps)) if run is not None else None
    except Exception:
        found = None
    if found is None:
        error = table_failure_error(where, without_counts(exc), tip)
    elif found[0] is None:
        error = table_failure_error(where, without_counts(exc), tip.replace(_TIP_STEP, _TIP_NO_STEP), NO_STEP)
    else:
        number, failure = found
        if isinstance(failure, pl.exceptions.PolarsError):
            whole = None
            if apply is not None:
                try:
                    whole = whole_column_failure(prefix(number - 1), steps[number - 1], apply)
                except Exception:       # noqa: BLE001 - the explanation of a failure never replaces it by another one
                    whole = None
            failure = whole if whole is not None else without_counts(failure)
        error = step_failure_error(where, steps, number, failure, tip)
    error.failed_at = FailedAt(name, tier, found[0] if found is not None else None)
    return error


def explain_table_failure(exc: BaseException, recipe_id: str, recipe: dict, table_id: str, schema: dict, locate: Locate, memo: ReadMemo) -> Exception:
    """The plain error for a source table (or a bare table a plot reads) whose tier-1 steps failed when the table was computed: the table, the tier and the
    first step that fails, found by running the steps again a prefix at a time. Without a step: the table and the engine's sentence. Only runs after a failure."""
    where = _place_shown(recipe, table_id)
    tip = f"{_TIP_STEP}, in {_in_recipe(recipe, table_id)} of the data analysis recipe '{recipe_id}'."
    tip = _advice(tip, locate, table_id, schema)
    try:
        source, engine, steps = ingredient_parts(table_id, schema, recipe, locate, memo)
    except Exception:
        return _explained(exc, where, tip, [], None, table_id, 1)
    return _explained(exc, where, tip, steps, lambda some: engine.wrangler().run(source, some), table_id, 1,
                      lambda lf, step: engine.wrangler().run(lf, [step]))


def explain_join_failure(exc: BaseException, recipe_id: str, recipe: dict, join_id: str, parts: JoinParts, ingredients: dict, all_schemas: dict,
                         locate: Locate, memo: ReadMemo) -> Exception:
    """The plain error for a join whose tier 1 failed when the table was computed. A source table that fails on its own is named first (its table and step);
    else the first step of the join that fails. Only runs after a failure."""
    for ds_id in parts.ingredient_ids:
        if computed_failure(ingredients[ds_id]) is not None:
            return explain_table_failure(exc, recipe_id, recipe, ds_id, all_schemas[ds_id], locate, memo)
    where = _place_shown(recipe, join_id)
    tip = f"{_TIP_STEP}, in {_in_recipe(recipe, join_id)} of the data analysis recipe '{recipe_id}'."
    tip = _advice(tip, locate, parts.ingredient_ids[0], all_schemas[parts.ingredient_ids[0]])
    steps = parts.steps
    def run(some: list) -> pl.LazyFrame:
        return parts.new_assembler().assemble(some) if some else ingredients[parts.ingredient_ids[0]]

    def apply(lf: pl.LazyFrame, step: Any) -> pl.LazyFrame:
        if step.get("right_ingredient"):
            raise DataAnalysisRecipeError("A join step is not run again on its own.")
        return parts.engine.wrangler().run(lf, [step])

    return _explained(exc, where, tip, steps, run, join_id, 1, apply)


def broken_table_of_join(exc: BaseException, recipe_id: str, recipe: dict, join_id: str, parts: JoinParts, ingredients: dict, all_schemas: dict,
                         locate: Locate, memo: ReadMemo) -> Optional[Exception]:
    """For a join whose steps could not be put together: the plain error that names the table it reads and its step, when such a table cannot be computed
    (a wrong step of a table is told only where its columns are first read); else None, and the caller keeps the error of the join step. Only runs after a failure."""
    if all(computed_failure(ingredients[ds_id]) is None for ds_id in parts.ingredient_ids):
        return None
    return explain_join_failure(exc, recipe_id, recipe, join_id, parts, ingredients, all_schemas, locate, memo)


def explain_tier2_failure(exc: BaseException, recipe_id: str, place_id: str, engine: Any, steps: list, lf_t1: pl.LazyFrame, *, raw: Any, copy_advice: str = "") -> Exception:
    """The plain error for a named T2 that failed when the table was computed: the place and the first step that fails, run again on the tier 1 of its table a prefix at a
    time. Only runs after a failure."""
    where = _place_shown(raw, place_id, 2)
    tip = f"{_TIP_STEP}, in {_in_recipe(raw, place_id, 2)} of the data analysis recipe '{recipe_id}'."
    tip = _with_advice(tip, copy_advice)
    return _explained(exc, where, tip, steps, lambda some: engine.wrangler().run(lf_t1, some), place_id, 2,
                      lambda lf, step: engine.wrangler().run(lf, [step]))


def explain_tier3_failure(exc: BaseException, recipe_id: str, place_id: str, runner: Any, steps: list, lf_before: pl.LazyFrame, *, raw: Any, copy_advice: str = "") -> Exception:
    """The plain error for a place of tier 3 (a named T3, or the steps for one plot) that failed when the table was computed (a failure that depends on the values, a cast of a value that does not fit: a step
    that cannot be applied to the columns is told by `tier3_frames`): the place and the first step that fails, run again on the table it reads (`lf_before`) a prefix at a
    time through the same `runner`. Only runs after a failure."""
    where = _place_shown(raw, place_id, 3)
    tip = f"{_TIP_STEP}, in {_in_recipe(raw, place_id, 3)} of the data analysis recipe '{recipe_id}'."
    tip = _with_advice(tip, copy_advice)

    def run(some: list) -> pl.LazyFrame:
        frame = lf_before
        for step in some:
            frame = runner.run(frame, [step])
        return frame

    return _explained(exc, where, tip, steps, run, place_id, 3, lambda lf, step: runner.run(lf, [step]))


def inputs_changed_during_build_notice(what_changed: str, suggestion: str = "reload the page (F5) to read the current files") -> str:
    """The sentence for a table that was built while its inputs changed (STALE-KEY-STORE-1): what happened, then a Suggestion.

    `what_changed` is the clause the build gives (`InputsChanged.text` of HOME's orchestrator), for example "the data files changed" or "the data analysis
    recipe can no longer be read (...)". The table was returned but not stored (`store_table`, `still_valid`): it can mix the files from before and after the
    change. Nothing is re-read by itself and nothing is blocked. `suggestion` is for a caller that is not a page (the gallery previews are drawn by a command)."""
    return (f"While a table was being built, {what_changed}, so what is shown may not match the files on disk. "
            f"Suggestion: {suggestion}.")


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------
# The draw of a plot (BP-S8c)
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------

def draw_plot(viz_factory: Any, raw: dict, plot_id: str, lf: pl.LazyFrame, *, warnings_to: Optional[list] = None, lines_to: Optional[list] = None,
              name_advices_to: Optional[list] = None, before_draw: Optional[Callable] = None):
    """Draw the plot `plot_id` of the recipe `raw` from its table `lf` and return the figure; the plot engine's own error when it cannot be drawn.

    The one path of a draw: the recipe the plot engine draws from is `utils.plot_render_recipe` (the plot entry with the `plot_defaults` of the recipe), the
    plot is made by `viz_factory.render` (the plot engine the recipe names, `app.shared.engines.PlotEngines`), and the checked draw (`draw_checked`) turns every
    failure of a plot into the one error form that names the plot and the layer. The caller owns the figure and closes it. `warnings_to`: a list that gets
    the warnings of this draw (`plot_warnings`), for a screen that shows them. `lines_to`: a list that gets the sentences to write under the figure.
    `name_advices_to`: the same for the comparison of the names of labels and colours with the data (`plot_name_advices`), which only the recipe maker's screen asks.
    `before_draw(plot)`: called once between building the plot and drawing it, for a screen that says what is about to be drawn."""
    from viz_factory.checked_plot import draw_checked, plot_name_advices, plot_warnings
    plot = viz_factory.render(lf, plot_render_recipe(raw, plot_id, plot_entries(raw)[plot_id]), plot_id)
    if before_draw is not None:
        before_draw(plot)
    figure = draw_checked(plot, plot_id)
    if lines_to is not None and has_no_row(plot):
        lines_to.append(no_row_line().text)
    if warnings_to is not None:
        warnings_to.extend(plot_warnings(plot))
    if name_advices_to is not None:
        name_advices_to.extend(plot_name_advices(plot))
    return figure


def draw_plot_proof(viz_factory: Any, raw: dict, plot_id: str, lf: pl.LazyFrame) -> None:
    """Draw the plot once from its table and discard the picture (D-0335): raises the plot engine's own error when it cannot be drawn.

    The same draw as HOME's plot (`draw_plot`). The figure is closed at once: nothing is stored and memory is given back before the next plot."""
    figure = draw_plot(viz_factory, raw, plot_id, lf)
    try:
        import matplotlib.pyplot as plt
        plt.close(figure)
    finally:
        del figure
        gc.collect()


def rows_of(figure):
    """The number of rows of the table a plot was built from, or None for a figure that has no table (an error figure)."""
    data = getattr(figure, "data", None)
    return len(data) if hasattr(data, "columns") else None
