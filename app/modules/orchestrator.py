# engine: python-polars (runs the tiers through the engine entry, types tables as LazyFrame and catches Polars errors)
# @deps
# provides: method:ids_as_read (S7: the ids of every table that takes part, as this view reads them), method:_ids_of (the ids of a table as read, kept by the bytes of its file and its declarations), constant:IDS_MEMO_LIMIT, method:id_report (the three checks of the ids, D-0581, D-0590), method:_completed (the completion of the ids at the read, D-0613), function:tier2_parts, function:tier3_parts, function:tier3_frames, class:JoinParts, method:ingredient_parts, method:join_parts (the engine, the steps and the assembler of a tier: read by the build and by the plan of every place), pipeline:materialize_tier1, pipeline:materialize_tier2, pipeline:materialize_tier3 (stores the table of a plot with tier-3 steps by its key, D-0343), function:tier1_path_for, function:tier2_path_for, function:tier3_path_for, function:stored_stem, constant:STORED_SEPARATOR (the one naming of every stored table, `<recipe id>@<table>`, D-0771), constant:TIER3_KEY_META, function:plot_read_error_text, method:prepare_ingredient, method:read_source, method:locate_dataset_file (with the per-session mapping, S5), method:session_files, method:set_session_files, method:forget_copies_in (W4a: the copies of a deleted session folder), method:copy_paths_read (W4a: what the intake folder must keep), exception:StoredFileMissing, method:reads_only_session + method:example_offer + method:example_data_of + method:decline_example + exception:NoSessionFile (W4b: the example data of a template, read only from the session), exception:NoDataFile + method:no_file_reason (W5: a table with no file where there are no sessions; the recipe names no data file, D-0967, D-0968), method:get_source_files, function:compute_data_analysis_recipe_keys, method:_plot_key_now (the key of the table of a plot now, reading only the data files that table reads: the last check of a Tier 3 store)
# mirrors: libs/transformer/tests/debug_assembler.py
# consumes: app/modules/session_data.py (SessionFile: a table of the per-session mapping), libs/utils/src/utils/example_data.py (the example-data file of a template, W4b), libs/utils/src/utils/id_completion.py (participants, complete_table, read_ids, build_report, plan_material), libs/utils/src/utils/table_keys.py (canonical_hash: the key of the ids memo), libs/utils/src/utils/build_failure.py (the plain error of a build that failed: table, tier, step), libs/ingestion/src/ingestion/ingestor.py (validate_read: the read in full of a source file, ADR-034), libs/utils/src/utils/recipe_tiers.py (collection_body, audit_step_places), app/modules/engine_registry.py (data_entry: the engine that runs a tier, D-0219), libs/utils/src/utils/recipe_tiers.py (plot_entry, tier3_steps), libs/transformer/src/transformer/anchor.py, libs/utils/src/utils/table_keys.py (collection_tier2_key: the one place that makes the tier-2 key; ENGINE_CACHE_VERSION: the mark written into each stored table; DataAnalysisRecipeKeys.tier1_key_of: the key of each stored table, ADR-101; dataset_file_hashes)
# consumed_by: app/modules/plan_composer.py (ingredient_parts, join_parts, tier2_parts, tier3_parts, tier3_frames: the plan of every place composed from the build's own functions, LBFB step 0b), app/modules/opening_build.py (materialize_tier1/2/3: the opening of a recipe), app/tests/test_read_source.py (read_source: one source table as the ingestion reads it, for the Source view of HOME, D-0310), app/src/server.py, app/handlers/home_theater.py (materialize_tier3: the plot and T3 table base; plot_read_error_text: the plot name on a read failure), app/handlers/export_handlers.py (materialize_tier3), app/modules/gallery_examples.py, assets/scripts/golden_baseline.py, assets/scripts/recipe_pictures.py, app/handlers/blueprint_handlers.py, app/modules/bundle_importer.py, app/modules/data_analysis_recipe_validator.py, app/tests/test_tier3_store.py, app/tests/test_build_failure_names.py, app/modules/audit_run.py (materialize_tier1/2/3 with a handed recipe: the audit copy)
# doc: .claude/knowledge/dependency_index.md
# @end_deps
import contextlib
import copy
import hashlib
import io
import polars as pl
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from utils.errors import DataAnalysisRecipeError, IngestionError, RecipeLoadError, SPARMVET_Error, TransformationError
from utils.id_completion import (IdReport, Participant, TableIds, build_report, complete_table, declared_id_columns, duplicate_ids, participant_of, participants,
                                 plan_material, read_ids, union_of)
from ingestion.ingestor import file_kind, find_dataset_file, ingest, validate_read
from transformer.anchor import read_anchor_if_key, write_anchor
from app.modules.engine_registry import data_entry
from app.modules.session_data import SessionFile, user_file_name
from utils.example_data import example_data_file_of, read_example_data
from utils.build_failure import computed_failure, first_failing_step, step_failure_error, table_failure_error
from utils.recipe_tiers import audit_step_places, collection_body, plot_entry
from utils.table_keys import (CACHE_VERSION_META, DataAnalysisRecipeKeys, canonical_hash, ENGINE_CACHE_VERSION, LoadedDataAnalysisRecipe, collection_tier2_key,
                                    data_analysis_recipe_keys, dataset_file_hashes, load_data_analysis_recipe, plot_tier3_key, tier2_engine, tier2_steps, tier3_steps)

# Parquet metadata key holding the Tier 1 key of the table (ADR-089, ADR-101: a key per table).
TIER1_KEY_META = "sparmvet_tier1_key"
# Parquet metadata key holding the Tier 2 key of the table (ADR-089 point 6, ADR-101).
TIER2_KEY_META = "sparmvet_tier2_key"
# Parquet metadata key holding the Tier 3 key of the table of a plot that has tier-3 steps of its own (D-0343).
TIER3_KEY_META = "sparmvet_tier3_key"


# The one naming of the stored tables of every recipe in ONE folder (D-0771; the form `<recipe id>@<table>` is PROVISIONAL, ledger H-10 option a): every writer and
# every reader of a stored Tier 1, Tier 2 or Tier 3 file asks `tier1_path_for`, `tier2_path_for` or `tier3_path_for`; no other code spells the name of a stored table.
STORED_SEPARATOR = "@"


def stored_stem(recipe_id: str, table: str) -> str:
    """`<recipe id>@<table>`. Neither part may be empty or hold the separator (two different pairs could then give one name, and a file of one recipe
    could be taken for the file of another): such an id is refused in plain words, never changed."""
    for what, text in (("data analysis recipe", recipe_id), ("table", table)):
        if STORED_SEPARATOR in text or not text:
            raise ValueError(f"The {what} id '{text}' cannot be used to name a stored table: an id is not empty and does not hold '{STORED_SEPARATOR}'. Rename it.")
    return f"{recipe_id}{STORED_SEPARATOR}{table}"


def tier1_path_for(folder: Path, recipe_id: str, table: str) -> Path:
    """Where the Tier 1 parquet of a table of a recipe lives: `<recipe id>@<table>.parquet` in the folder of the stored tables. Two recipes that use the
    same table id store in the same folder without sharing a file (D-0771)."""
    return Path(folder) / f"{stored_stem(recipe_id, table)}.parquet"


def tier2_path_for(tier1_path: Path) -> Path:
    """Where the Tier 2 parquet of a join lives: next to its Tier 1 parquet, `<recipe id>@<table>__T2.parquet`."""
    tier1_path = Path(tier1_path)
    return tier1_path.with_name(f"{tier1_path.stem}__T2{tier1_path.suffix}")


def tier3_path_for(folder: Path, recipe_id: str, target: str, plot_id: str) -> Path:
    """Where the Tier 3 parquet of a plot lives: `<recipe id>@<target>__T3_<plot id>.parquet` in the folder of the stored tables. Only a plot with tier-3
    steps of its own has one; a plot without reads the Tier 2 of its target and stores nothing (T3 = T2, D-0343)."""
    return Path(folder) / f"{stored_stem(recipe_id, target)}__T3_{plot_id}.parquet"


# How many sets of ids `DataOrchestrator._ids_of` keeps in memory (the oldest goes first). PROVISIONAL.
IDS_MEMO_LIMIT = 512

# The sub-folder of one import (<imports_dir>/<recipe id>/) that holds its data files.
IMPORT_DATA_FOLDER = "data"

@dataclass(frozen=True)
class JoinParts:
    """What `DataOrchestrator.join_parts` chose for the tier 1 of a join: the data engine, its steps (the author's, then the audit steps), the ingredient ids in the order
    written (the first is the base), the assembler the build assembles with, and `new_assembler`, a fresh one over the same ingredients (the assembler keeps
    what it checked; a reader that assembles several prefixes asks for one each time)."""
    engine: Any
    steps: list
    ingredient_ids: list
    assembler: Any
    new_assembler: Callable[[], Any]


class StoredFileMissing(IngestionError):
    """A table of the per-session mapping whose copy (in the session's folder, or in the view's intake folder before the session exists) is gone (deleted outside the app). Told plainly
    wherever the table is read; the recipe's own file is never read in its place (that would change the data of the session in silence). PROVISIONAL wording."""

    def __init__(self, ds_id: str, stored: SessionFile):
        self.ds_id, self.stored = ds_id, stored
        super().__init__(
            f"The data of the table '{ds_id}' in this session is the copy the session holds of the uploaded file '{stored.original_name or stored.rel}' "
            f"({stored.path}), and that copy is no longer there: it was deleted outside the app.",
            tip="Upload the same file again in the Data Import panel, or restore another session; reloading the page opens the recipe's own data.")


class NoSessionFile(IngestionError):
    """W4b (D-0966, D-0968, D-0970, D-0764): a table of a template that this view reads ONLY from the session (a template with an example-data file, in HOME) has no file in the
    session yet. Never replaced in silence by the recipe's own path: the table waits for its file and is named. PROVISIONAL wording."""

    def __init__(self, ds_id: str):
        self.ds_id = ds_id
        super().__init__(
            f"The table '{ds_id}' has no data file in this session yet.",
            tip="Upload a file for it in the Data Import panel; or choose the template again and continue on its example data.")


class NoDataFile(IngestionError):
    """W5 (D-0967, D-0968, D-0970): a table read where there is no session (a script, a test of the engine, a Gallery example, BLUEPRINT's check) whose file the
    example-data file of the recipe does not name, or names and cannot be used. The recipe holds no data path, and nothing looks for a file by the table id or a
    path: the table has no file and is named. PROVISIONAL wording."""

    def __init__(self, ds_id: str, why: str):
        self.ds_id = ds_id
        super().__init__(f"The table '{ds_id}' has no data file: {why}.",
                         tip="Name its file in the example-data file of the recipe (<recipe id>.data.yaml, next to the recipe), or provide it in a session.")


@dataclass(frozen=True)
class InputsChanged:
    """What changed while a table was being built (a clause, for example "the data files changed")."""
    text: str


def plot_read_error_text(raw_recipe: dict, plot_id: str, error: BaseException) -> str:
    """The text a consumer shows when reading the table of a plot failed: the error, and for a plot with tier-3 steps in the recipe
    a line that names the plot and says the table carries those steps. A failure that depends on values (a cast of a value that does
    not fit) shows only when the table is read, so `materialize_tier3` cannot name it; the engine's own message does not name the plot,
    and it does not name the step. A plot without tier-3 steps: the error as it is."""
    if not tier3_steps(raw_recipe, plot_id):
        return str(error)
    return (f"{error}\nThe plot '{plot_id}' has tier-3 steps in the data analysis recipe, applied to the table it reads; "
            f"if this error is about a value, check them.")


def refuse_audit_steps_outside_an_audit(loaded: LoadedDataAnalysisRecipe, recipe_id: str) -> None:
    """The engine's own refusal (D-0332), asked before any table or plot is built from `loaded`.

    A recipe that is not an audit copy and holds an `audit_steps` key anywhere (even empty, even where no tier reads it) is not run, with a plain error that says
    where. An audit copy is run only when it is the original plus sound audit steps: `utils.audit_copy.integrity_errors` against the recipe it was made from
    (`ResolvedRecipe.original_raw`, set by `loaded_from_resolved`), so a caller that builds a copy by hand and goes to `materialize_*` directly meets the same
    refusals as `run_audit` (an action that is not allowed, a missing reason, a dropped key column, an `audit_steps` that is not a list at any tier). A copy built
    without its original is refused. The checker refuses an audit key when a recipe is loaded from a file (profile run); this reads what the build holds."""
    places = audit_step_places(loaded.raw)
    if not loaded.is_audit_copy:
        if places:
            raise DataAnalysisRecipeError(
                f"The data analysis recipe '{recipe_id}' has audit steps at {', '.join(places)}, and it is not an audit recipe: only an audit recipe has audit steps.",
                tip="Remove the audit_steps lists; the steps of the author are written under steps.")
        return
    problems = loaded.config.integrity_problems()
    if problems:
        raise DataAnalysisRecipeError(
            f"The audit copy of '{recipe_id}' is not the original plus sound audit steps, so it is not run: " + " ".join(problems),
            tip="Add the audit steps only through the audit (add_step), never by hand.")


def tier2_parts(raw: dict, collection_id: str) -> tuple[Any, list]:
    """(the data engine of the tier 2 of a collection, its tier-2 steps: the author's, then the audit steps).

    The one place that chooses what runs a tier 2. The engine of the tier is chosen also when it has no steps: a tier that names an engine this app has no
    library for is refused, never skipped (D-0050). The build (`_materialize_tier2`) and the plan of every place (`app/modules/plan_composer.py`) read it here."""
    steps = tier2_steps(raw, collection_id)
    engine = data_entry(raw, collection_body(raw, collection_id), "tier2", where=f"The tier2 of '{collection_id}'")
    return engine, steps


def tier3_parts(recipe_id: str, raw: dict, plot_id: str) -> tuple[dict, str, Any, list]:
    """(the plot entry, its target, the data engine of its tier 3, its tier-3 steps), or the recipe error when the plot or its target is not named.

    The one place that chooses what runs a tier 3 (the build `materialize_tier3` and `app/modules/plan_composer.py` read it here)."""
    entry = plot_entry(raw, plot_id)
    if entry is None:
        raise DataAnalysisRecipeError(f"The data analysis recipe '{recipe_id}' has no plot '{plot_id}'.")
    target = entry.get("target_dataset")
    if not target:
        raise DataAnalysisRecipeError(f"The plot '{plot_id}' of '{recipe_id}' names no target_dataset, so it has no table.")
    # The engine of the tier is chosen before anything is built, also when it has no steps: an engine this app has no library for
    # is refused, never skipped (D-0050), as for the other tiers.
    engine = data_entry(raw, entry, "tier3", where=f"The tier3 of the plot '{plot_id}'")
    return entry, target, engine, tier3_steps(raw, plot_id)


def tier3_frames(runner: Any, lf: pl.LazyFrame, steps: list, recipe_id: str, plot_id: str):
    """The table after step 1, after step 2, ... of the tier 3 of a plot: (number, lazy table), one step at a time through the same runner.

    A copy of each step is run (the dicts belong to the recipe kept in memory). The schema is read after each step so that a missing column or a wrong type
    shows here and not at the first read of the table; a step that cannot be applied raises the plain error that names the plot and the step. The build
    takes the last table; the plan of every place reads the schema of each (`app/modules/plan_composer.py`): one code, so they cannot differ."""
    for number, step in enumerate(steps, start=1):
        action = step.get("action") if isinstance(step, dict) else None
        try:
            lf = runner.run(lf, [copy.deepcopy(step)])
            lf.collect_schema()
        except Exception as exc:
            why = (f"{exc}" + (f" ({exc.tip})" if isinstance(exc, SPARMVET_Error) and getattr(exc, 'tip', None) else "")).strip()
            raise TransformationError(
                f"The tier 3 of the plot '{plot_id}' cannot be applied: step {number} ('{action}') failed: {why}",
                tip=f"Correct or remove step {number} of the tier3 of the plot '{plot_id}' in the data analysis recipe '{recipe_id}'.") from exc
        yield number, lf


class DataOrchestrator:
    """
    Handles the ingestion and assembly logic (Tier 1 Materialization).
    Ensures the UI remains 'Thin' by delegating heavy processing to libraries.
    """

    def __init__(self, data_analysis_recipes_dir: Path, *, imports_dir: Path | None = None, copy_opener=None, intake_dir: Path | None = None,
                 pipeline_data: Path | None = None, example_base: Path | None = None):
        self.data_analysis_recipes_dir = data_analysis_recipes_dir
        # W6 (D-0974, D-0976, D-1007): the file a pipeline writes to hand its data to the app (the form of an example-data file, D-1022), named by the deployment (`pipeline_data`;
        # SPARMVET_PIPELINE_DATA overrides it, `app.modules.pipeline_data.resolve_pipeline_data`). None: not a pipeline deployment. With it, HOME reads every recipe ONLY from the
        # session (`reads_only_session`) and the paired recipe gets the listed files copied in with no question (`pipeline_data.take_pipeline_data`). PROVISIONAL (the builder's).
        self.pipeline_data = Path(pipeline_data) if pipeline_data else None
        # W6: per recipe, why the pipeline's handoff was refused in this view (plain sentences; nothing was imported). Read by HOME's data status (`view_data_status`).
        self._pipeline_refused: dict[str, tuple] = {}
        # W4a (D-1034): the INTAKE folder of this view (`session_data`): an upload, and the flat copy of a template chosen on data that has no session yet, wait here until HOME's sync
        # writes the register and copies them into the session's own folder. One per browser session (`server.py`); scratch, removed at the start of the app. None: no uploads here.
        self.intake_dir = Path(intake_dir) if intake_dir is not None else None
        # W2 (D-0954, D-0975): the opener of the session's flat copy of a template (`recipe_copy.CopyOpener`), asked by `recipe_file` when this view has no run for a recipe. HOME's
        # orchestrator always has one (`server.py`), so every reader of HOME reads the session's copy, never the template. None: a context with no sessions (a script, a test of the engine)
        # runs the recipe file it names.
        self.copy_opener = copy_opener
        # The folder that holds one sub-folder per recipe imported from a bundle (bundle_importer.py):
        # <imports_dir>/<recipe id>/data/<dataset id>.tsv. Its existence for a recipe id is the record of the import.
        self.imports_dir = Path(imports_dir) if imports_dir else None
        # The ids of a table as read, kept by what decides them (the bytes of its file and its declarations of the ids): see `_ids_of`. In memory only.
        self._ids_memo: dict[tuple, TableIds] = {}
        self._read_ok: set[tuple] = set()      # the files (by content and declarations) that were read in full without a content error
        # THE PER-SESSION MAPPING (S5; W4a, D-1034): {recipe id: {table: SessionFile}}, the tables this view reads from a copy the app holds (in the session's own folder, or in the
        # view's intake folder until the session exists; `app/modules/session_data.py`) instead of their usual place. Set by an upload (Data Import, after its check), by HOME's sync
        # (the session's own copies) and by a Restore (from the register of the session); a table that is not in it is read as before. One orchestrator is made per browser session (`app/src/server.py`), so each view reads its own
        # session's data: two tabs on one recipe with different uploads do not disturb each other. In memory only: a new page reads the recipe's own data until a
        # session is restored.
        self._session_files: dict[str, dict[str, SessionFile]] = {}
        # W4b (D-0966, D-0967, D-1022): the templates whose data this view reads ONLY from the session, named by hand (`session_only`, the data check of a chosen recipe gets the set
        # of the view that asks), on top of the rule of `reads_only_session` (a template with an example-data file, in a view with sessions). `_example_declined`: the templates whose
        # example data the user answered "Replace it" for in this view (the notice is not shown again until another template is chosen).
        self.session_only: set[str] = set()
        self._example_declined: set[str] = set()
        self._new_session_chosen: set[str] = set()      # D-1058: the templates for which the user chose "Start a new session with data I choose" (see `choose_new_session`)
        # the folder the paths of an example-data file are relative to: the project root (the app runs from it); a test or a script on data elsewhere names its own
        self.example_base = Path(example_base) if example_base is not None else Path(".")
        # W5 (D-0967, D-1022): where there are no sessions, the files a recipe is read from are those its example-data file lists, read again when the file changes
        # ({recipe id: (the stat of the file, {table: ExampleEntry})}). In memory only.
        self._example_memo: dict[str, tuple] = {}
        # THE RUN ON THE SESSION'S COPY OF A TEMPLATE (W2, `app/modules/recipe_copy.py`; D-0954, D-0975): {recipe id: RecipeRun}, the flat copy this view runs for a recipe. Set by the
        # opener at the first read, by HOME's sync when the view moves to another session, and by a Restore. One orchestrator per browser session: two tabs do not disturb each other.
        self._recipe_runs: dict = {}

    def recipe_file(self, data_analysis_recipe_id: str) -> Path:
        """THE ONE function that says which recipe file this view runs: the run file of the session's flat copy of the template (W2). Every reader of the recipe (the tables, the keys,
        the plots, the audit run and trial, the export, the opening, the id check, the data check) asks it; none builds the path itself (`app/tests/test_recipe_file_authority.py`
        fails when one does). With no run yet the opener imports the template into the session (or finds the session's copy) first; it raises `recipe_copy.CopyError` when the
        session's copy cannot be used (D-0960: never replaced by the template). Without an opener (no sessions in this context) the recipe file on disk."""
        run = self._recipe_runs.get(data_analysis_recipe_id or "")
        if run is None and self.copy_opener is not None and data_analysis_recipe_id:
            run = self.copy_opener(self, data_analysis_recipe_id)
            self._recipe_runs[data_analysis_recipe_id] = run
        if run is not None:
            return run.ensure()
        return self.data_analysis_recipes_dir / f"{data_analysis_recipe_id}.yaml"

    def recipe_disk_file(self, data_analysis_recipe_id: str) -> Path:
        """The TEMPLATE on disk, whatever the view runs: only for its import into a session (`recipe_copy.CopyOpener`)."""
        return self.data_analysis_recipes_dir / f"{data_analysis_recipe_id}.yaml"

    def recipe_run(self, data_analysis_recipe_id: str | None):
        """The `RecipeRun` of this view for a recipe (opened now when there is none yet and the view has an opener), or None in a context with no sessions. Raises
        `recipe_copy.CopyError` when the session's copy cannot be used."""
        if data_analysis_recipe_id and self.copy_opener is not None:
            self.recipe_file(data_analysis_recipe_id)
        return self._recipe_runs.get(data_analysis_recipe_id or "")

    def run_path(self, data_analysis_recipe_id: str | None) -> str | None:
        """The run file this view runs for a recipe as a string (what `Bootloader.data_status(recipe_path=)` takes), or None in a context with no sessions. Raises what `recipe_run` raises."""
        run = self.recipe_run(data_analysis_recipe_id)
        return str(run.ensure()) if run is not None else None

    def set_recipe_run(self, data_analysis_recipe_id: str, run) -> None:
        """Run the recipe on the flat copy `run`; None forgets the run (the next read opens the session's copy again)."""
        if run is None:
            self._recipe_runs.pop(data_analysis_recipe_id, None)
        else:
            self._recipe_runs[data_analysis_recipe_id] = run

    def forget_runs_of(self, session_ids: set) -> list[str]:
        """Forget the runs on the copies of these sessions (deleted): the next read of such a recipe imports the template again. Returns the recipes whose run was forgotten."""
        gone = [rid for rid, run in self._recipe_runs.items() if getattr(run, "session_id", "") in session_ids]
        for rid in gone:
            self._recipe_runs.pop(rid, None)
        return gone

    def session_files(self, data_analysis_recipe_id: str | None) -> dict[str, SessionFile]:
        """{table: SessionFile} this view reads from a copy the app holds for a recipe (a copy of the dict: changing it changes nothing)."""
        return dict(self._session_files.get(data_analysis_recipe_id or "", {}))

    def forget_copies_in(self, folders) -> list[str]:
        """Drop from the mapping every table whose copy is inside one of `folders` (session folders that were deleted, W4a); returns the recipes whose mapping changed. Such a table is
        read from its usual place again: the caller tells the user and refreshes the view."""
        roots = [Path(f).resolve() for f in folders]
        changed = []
        for recipe_id, files in list(self._session_files.items()):
            kept = {table: f for table, f in files.items() if not any(Path(f.path).resolve().is_relative_to(r) for r in roots)}
            if kept != files:
                changed.append(recipe_id)
                self.set_session_files(recipe_id, kept)
        return changed

    def copy_paths_read(self) -> list[Path]:
        """Every copy this view's mappings name (all recipes): what its intake folder must keep (`session_data.prune_intake`)."""
        return [f.path for files in self._session_files.values() for f in files.values()]

    def set_session_files(self, data_analysis_recipe_id: str, files: dict[str, SessionFile] | None) -> None:
        """Replace the whole mapping of a recipe (a Restore: the session's own data, nothing of the view before). Empty or None: the recipe is read from its usual places.

        W2: other data files can be another session (D-0999), so a change of the mapping forgets the run of the recipe: the next read opens the copy of the session of the data now read
        (the same copy when only the metadata changed). A caller that sets the run itself (a Restore) sets it after the files. W4a: the same bytes read from another place (the intake copy
        of an upload, then the session's own copy of it) are the same data: the run is kept."""
        before = {t: f.sha256 for t, f in self._session_files.get(data_analysis_recipe_id, {}).items()}
        if {t: f.sha256 for t, f in dict(files or {}).items()} != before:
            self._recipe_runs.pop(data_analysis_recipe_id, None)
        if files:
            self._session_files[data_analysis_recipe_id] = dict(files)
        else:
            self._session_files.pop(data_analysis_recipe_id, None)

    # ------------------------------------------------------------------
    # W4b: the example data of a template (D-1022, D-0966, D-0967, D-0968)
    # ------------------------------------------------------------------

    def example_data_file(self, data_analysis_recipe_id: str) -> Path:
        """The example-data file of a template, found by its id next to the template (`<id>.data.yaml`, D-1022). It may not exist."""
        return example_data_file_of(self.recipe_disk_file(data_analysis_recipe_id))

    def example_data_of(self, data_analysis_recipe_id: str, recipe: dict | None = None):
        """What the example-data file of the template says (`utils.example_data.ExampleData`), read now; the tables of `recipe` (the template as imported, else the run of this view)
        name the tables the file lists no file for and the ones the template does not have. Paths are relative to the project root, as a recipe's `source.path` is."""
        if recipe is None:
            try:
                recipe = load_data_analysis_recipe(self.recipe_file(data_analysis_recipe_id)).raw
            except Exception:      # noqa: BLE001 - without the template's tables every listed table is taken; its reading tells its own problems
                recipe = None
        tables = list(self._schemas_of(recipe)) if isinstance(recipe, dict) else None
        return read_example_data(self.example_data_file(data_analysis_recipe_id), data_analysis_recipe_id, tables, base=self.example_base)

    def reads_only_session(self, data_analysis_recipe_id: str | None) -> bool:
        """True when this view reads the data of the recipe ONLY from the session (W4b, W5; D-0966, D-0968): every recipe in a view with sessions (HOME: it has a copy opener),
        and a recipe named in `session_only` (the data check of a chosen recipe). A table not in the per-session mapping then has NO file (`locate_dataset_file` gives None, the
        read raises `NoSessionFile`): no path is read in its place. A recipe imported from a bundle reads what its bundle carried (`import_data_dir`)."""
        if not data_analysis_recipe_id:
            return False
        if data_analysis_recipe_id in self.session_only:
            return True
        if self.import_data_dir(data_analysis_recipe_id) is not None:
            return False
        return self.copy_opener is not None

    def example_offer(self, data_analysis_recipe_id: str | None) -> bool:
        """True while this view must ASK before the first run on the example data of the template (D-0967): the template has an example-data file, this view reads it only from the
        session, it holds no file of the template yet (an upload, a Restore or "Continue" ends the question) and the user did not answer "Replace it" for it. Reads no data file."""
        # W6: a pipeline deployment never offers the example data: its data is the pipeline's, handed in with no question (PROVISIONAL, the builder's)
        return (bool(data_analysis_recipe_id) and self.pipeline_data is None and data_analysis_recipe_id not in self._example_declined
                and self.reads_only_session(data_analysis_recipe_id)
                and self.copy_opener is not None and self.example_data_file(data_analysis_recipe_id).is_file() and not self._session_files.get(data_analysis_recipe_id))

    def decline_example(self, data_analysis_recipe_id: str) -> None:
        """"Replace it": this view does not offer the example data of the template again until another template is chosen (`forget_declined`). PROVISIONAL (the builder's)."""
        self._example_declined.add(data_analysis_recipe_id)

    def choose_new_session(self, data_analysis_recipe_id: str) -> None:
        """D-1058: the user chose "Start a new session with data I choose" for this template: the list of its sessions is not shown again until another template is chosen (`forget_chosen`).
        PROVISIONAL (the builder's): the choice is not saved."""
        self._new_session_chosen.add(data_analysis_recipe_id)

    def new_session_chosen(self, data_analysis_recipe_id: str | None) -> bool:
        return bool(data_analysis_recipe_id) and data_analysis_recipe_id in self._new_session_chosen

    def forget_chosen(self, keep: str | None = None) -> None:
        """The choice "start a new session" holds only while its template stays chosen (D-1059): every template but `keep` is asked again."""
        self._new_session_chosen = {r for r in self._new_session_chosen if r == keep}

    def forget_declined(self, keep: str | None = None) -> None:
        """Offer the example data again for every template but `keep` (the one now chosen): an answer "Replace it" holds while its template stays chosen."""
        self._example_declined = {r for r in self._example_declined if r == keep}

    # ------------------------------------------------------------------
    # W6: the data a pipeline hands to the app (D-0974, D-0976, D-1007, D-1022)
    # ------------------------------------------------------------------

    def pipeline_data_of(self, data_analysis_recipe_id: str):
        """What the pipeline's data file says for `data_analysis_recipe_id` (`utils.example_data.ExampleData`), read now, with the tables of the recipe this view runs (the session's
        copy of the template). The same reader as the example data (D-0976: the same kind of file); paths relative to the project root (PROVISIONAL). Only in a pipeline
        deployment (`pipeline_data` set)."""
        try:
            recipe = load_data_analysis_recipe(self.recipe_file(data_analysis_recipe_id)).raw
        except Exception:      # noqa: BLE001 - without the template's tables every listed table is taken; HOME tells the template's own problem
            recipe = None
        tables = list(self._schemas_of(recipe)) if isinstance(recipe, dict) else None
        return read_example_data(self.pipeline_data, data_analysis_recipe_id, tables, base=self.example_base, what="pipeline data file", none_offered="nothing is imported")

    def pipeline_refusal(self, data_analysis_recipe_id: str | None) -> tuple:
        """Why the pipeline's handoff of this recipe was refused in this view (plain sentences), or () when it was not (or not tried)."""
        return self._pipeline_refused.get(data_analysis_recipe_id or "", ())

    def set_pipeline_refusal(self, data_analysis_recipe_id: str, problems) -> bool:
        """Record (or clear, with no problems) why the pipeline's handoff was refused; True when what is recorded changed (the caller refreshes the view then)."""
        problems = tuple(problems or ())
        if self._pipeline_refused.get(data_analysis_recipe_id, ()) == problems:
            return False
        if problems:
            self._pipeline_refused[data_analysis_recipe_id] = problems
        else:
            self._pipeline_refused.pop(data_analysis_recipe_id, None)
        return True

    def import_data_dir(self, data_analysis_recipe_id: str | None) -> Path | None:
        """The data folder of a recipe that was imported from a bundle, or None for any other recipe."""
        if not (self.imports_dir and data_analysis_recipe_id):
            return None
        folder = self.imports_dir / data_analysis_recipe_id / IMPORT_DATA_FOLDER
        return folder if folder.is_dir() else None

    def locate_dataset_file(self, data_analysis_recipe_id: str | None, ds_id: str, ds_schema: dict) -> Path | None:
        """The ONE place that decides which file holds a dataset; reading and hashing both use the answer. The recipe names no file (D-0967) and nothing looks for a
        file by a path of the recipe or by the table id in a data folder (D-0968):

        - a table of the per-session mapping (S5): the copy the session holds (W4a: in its own folder); a copy that is gone raises `StoredFileMissing`, it is never
          replaced in silence;
        - a recipe this view reads only from the session (`reads_only_session`: every recipe of HOME): a table not in the mapping has no file (None);
        - a recipe imported from a bundle: `<dataset id>.tsv|.parquet` in the folder of that import (the data of an import is only what the bundle carried);
        - where there are no sessions (a script, a test of the engine, a Gallery example, BLUEPRINT's check): the file the example-data file of the recipe lists for the
          table (`<recipe id>.data.yaml`, D-1022; W5, PROVISIONAL reading of D-0967: the example data is the data a template is tried on), else None.
        `ds_schema` is not read for a place: it is kept so that every caller says which table of which recipe it means. Raises IngestionError when one id has
        both a .tsv and a .parquet in the folder of an import."""
        stored = self._session_files.get(data_analysis_recipe_id or "", {}).get(ds_id)
        if stored is not None:
            if not stored.path.is_file():
                raise StoredFileMissing(ds_id, stored)
            return stored.path
        if self.reads_only_session(data_analysis_recipe_id):
            return None      # W4b, W5 (D-0968): no hidden fallback on a path; the table waits for its file (D-0764, D-0970)
        imported = self.import_data_dir(data_analysis_recipe_id)
        if imported is not None:
            return find_dataset_file(imported, ds_id)
        entry = self._example_entries(data_analysis_recipe_id).get(ds_id)
        return entry.path if entry is not None and entry.usable else None

    def _example_entries(self, data_analysis_recipe_id: str | None) -> dict:
        """{table: ExampleEntry} of the example-data file of a recipe (read with no list of tables: every listed table), kept while the file keeps its size and
        modification time. Empty when there is no such file or it cannot be used."""
        if not data_analysis_recipe_id:
            return {}
        file = self.example_data_file(data_analysis_recipe_id)
        try:
            stat = file.stat()
            signature = (stat.st_size, stat.st_mtime_ns, str(Path(self.example_base).resolve()))
        except OSError:
            return {}
        held = self._example_memo.get(data_analysis_recipe_id)
        if held is not None and held[0] == signature:
            return held[1]
        entries = read_example_data(file, data_analysis_recipe_id, None, base=self.example_base).entries
        self._example_memo[data_analysis_recipe_id] = (signature, entries)
        return entries

    def no_file_reason(self, data_analysis_recipe_id: str | None, ds_id: str) -> str:
        """Why a table of a recipe read where there are no sessions has no file (the sentence of `NoDataFile`)."""
        file = self.example_data_file(data_analysis_recipe_id) if data_analysis_recipe_id else None
        if file is None or not file.is_file():
            return f"there is no example-data file {file.name if file else '(no recipe id)'} next to the recipe, and the recipe names no data file"
        read = read_example_data(file, data_analysis_recipe_id, None, base=self.example_base)
        if read.problems and not read.entries:
            return read.problems[0]
        entry = read.entries.get(ds_id)
        if entry is None:
            return f"the example-data file {file.name} lists no file for it"
        return f"in the example-data file {file.name}, {entry.problem}"

    def compute_data_analysis_recipe_keys(self, data_analysis_recipe_id: str,
                                          loaded: LoadedDataAnalysisRecipe | None = None) -> DataAnalysisRecipeKeys:
        """The keys every stored stage of this project depends on (ADR-089).

        Reads the data files to hash their content, so callers compute it once per session
        and pass it to materialize_tier1(). `loaded` is the recipe a build reads: the key is then made from that very
        object, not from a second reading of the files.
        """
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        if not data_analysis_recipe_path.exists():
            raise FileNotFoundError(f"Data analysis recipe not found: {data_analysis_recipe_path}")
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        # The data files are read once, here: the identity hash of all of them and the data part of the key of each table come
        # from the same content hashes (ADR-101 point 4).
        return data_analysis_recipe_keys(loaded, dataset_file_hashes(self.get_source_files(data_analysis_recipe_id)))

    def _plot_key_now(self, data_analysis_recipe_id: str, plot_id: str) -> str:
        """The key of the table a plot reads, as the recipe and the data are now, reading only the data files that table depends on.

        The last check of a Tier 3 store (`materialize_tier3`) asks this once per stored table. The key of a table is made from the files that table
        reads (`TableKeyParts.datasets`, ADR-101), so a file the table does not read cannot change the key: it is not read. A table whose key is the coarse
        fail-safe form (every file) reads every file. Raises what `compute_data_analysis_recipe_keys` raises (the recipe cannot be read, the file is gone)
        and `KeyError` when the recipe has no such plot."""
        path = self.recipe_file(data_analysis_recipe_id)
        if not path.exists():
            raise FileNotFoundError(f"Data analysis recipe not found: {path}")
        loaded = load_data_analysis_recipe(path)
        entry = plot_entry(loaded.raw, plot_id)
        parts = loaded.table_parts.get(entry.get("target_dataset")) if entry else None
        files = self.get_source_files(data_analysis_recipe_id)
        if parts is not None and not parts.coarse:
            files = {ds: files[ds] for ds in parts.datasets if ds in files}
        return data_analysis_recipe_keys(loaded, dataset_file_hashes(files)).plot_key_of(plot_id)

    def _read_source(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None, recipe: dict | None = None) -> tuple[pl.LazyFrame, dict]:
        """The ONE read of a source table: the file as `_read_plain` reads it and, when `recipe` is handed in and the table takes part in the completion of the
        ids (`utils.id_completion`), the table with a line for every entity id it lacks and its marker column, before any recipe step. Returns the lazy table
        and the schema with the file it was read from, so that `prepare_ingredient` (tier 1), the plan of every place and the data check read exactly the
        same. Without `recipe` the table is as read from its file (the Source view of HOME)."""
        lf, ds_schema = self._read_plain(ds_id, ds_schema, recipe_id)
        mine = participant_of(recipe, ds_id) if recipe is not None else None
        if mine is not None:
            lf = self._completed(lf, mine, recipe_id, recipe)
        return lf, ds_schema

    def _read_plain(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> tuple[pl.LazyFrame, dict]:
        """A source table as the ingestion reads it from its file: the file `locate_dataset_file` names, with the declared types, `strip` and `null_values` the
        ingestion applies, and nothing else (no completion, no recipe step)."""
        located = self.locate_dataset_file(recipe_id, ds_id, ds_schema)
        if located is None:
            if self.reads_only_session(recipe_id):
                raise NoSessionFile(ds_id)      # W4b, W5 (D-0968): no path is read in place of a session's file
            if self.import_data_dir(recipe_id) is not None:
                raise IngestionError(
                    f"Dataset '{ds_id}' has no file in the data folder of the import of '{recipe_id}': "
                    f"{self.import_data_dir(recipe_id)}.",
                    tip=f"Expected {ds_id}.tsv or {ds_id}.parquet there. Import the bundle again; the data of an import is only what its bundle carried.")
            raise NoDataFile(ds_id, self.no_file_reason(recipe_id, ds_id))
        # The declared types, `strip` and `null_values` are applied by the ingestion itself; a value that does not
        # fit its declared type fails there and names the column and the values.
        try:
            lf = ingest(located, ds_id, ds_schema)
        except IngestionError as error:
            # a rule of the recipe (a header, a type) names the table; the file it was read from is added so that the person knows which file to correct
            shown = user_file_name(self._session_files.get(recipe_id or ""), ds_id, located)      # the name the user knows, never the hash name of the copy
            if shown in error.message or located.name in error.message:
                raise
            raise IngestionError(f"{error.message} (file: {shown})", tip=error.tip, pipeline_error=error.pipeline_error) from error
        self._validate_content(lf, ds_id, ds_schema, located, shown_name=user_file_name(self._session_files.get(recipe_id or ""), ds_id, located))
        return lf, ds_schema

    def _validate_content(self, lf: pl.LazyFrame, ds_id: str, ds_schema: dict, file: Path, shown_name: str | None = None) -> None:
        """Read the file once in full, so that a damaged file raises IngestionError (naming the table and the file, with a tip) HERE, at the read, and not as a raw
        Polars error at the first `.collect()` of the lazy frame (ADR-034). The result is kept for the same bytes and the same declarations, so a file is read in full
        once, not once per reader. A file that changes after this check and before a later collect is outside what this can promise; the later collect then fails
        with the engine's own error, which the build turns into a plain one (`_explain_table_failure`)."""
        try:
            key = (str(file), hashlib.sha256(Path(file).read_bytes()).hexdigest(),
                   canonical_hash({k: v for k, v in ds_schema.items() if k not in ("tier1", "tier2", "tier3", "completion")}))
        except (OSError, TypeError, ValueError):
            key = None      # nothing to key on: the file is read in full every time
        if key is not None and key in self._read_ok:
            return
        validate_read(lf, ds_id, shown_name or Path(file).name, path=Path(file))
        if key is not None:
            self._read_ok.add(key)

    def duplicate_ids_of(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> list:
        """The entity ids that appear on more than one line of a table as it is read from its file (`utils.id_completion.duplicate_ids`: strip, missing-value
        words and declared type applied, no completion, no step); empty when the table declares no entity id. The metadata data check refuses a file with such
        an id (D-0775, D-0828). Raises what the read raises."""
        columns = declared_id_columns(ds_schema)
        if not columns:
            return []
        with contextlib.redirect_stdout(io.StringIO()):   # the ingestion's line for undeclared columns was printed when the table was read for the check
            lf = self._read_plain(ds_id, ds_schema, recipe_id)[0]
        located = self.locate_dataset_file(recipe_id, ds_id, ds_schema)
        return duplicate_ids(lf, columns[0], located if located is not None and file_kind(located) == "tsv" else None)

    def _ids_memo_key(self, recipe_id: str | None, recipe: dict, p: Participant, schema: dict) -> tuple | None:
        """What decides the ids of a table as read: the bytes of its file and the declarations that shape the read (`utils.id_completion.plan_material`: the id column
        and its type, `strip`, `null_values`, the source). None when the table has no file to hash (then nothing is kept: the table is read every time)."""
        located = self.locate_dataset_file(recipe_id, p.table, schema)
        if located is None or not located.is_file():
            return None
        material = plan_material(recipe).get(p.table)
        if material is None:
            return None
        return (p.table, p.kind, p.id_column, hashlib.sha256(located.read_bytes()).hexdigest(), canonical_hash(material))

    def _ids_of(self, recipe_id: str | None, recipe: dict, p: Participant, schema: dict, lf: pl.LazyFrame | None = None) -> TableIds:
        """The ids of one table as read from its file. WHY a memo: an opening builds every table, and the completion of each one reads the ids of ALL the tables that
        take part, so without it the same files are read and checked again and again (the demo recipe: about four times slower to open). The key is the content of the
        file and the declarations that shape the read, so a changed file or a changed declaration is read again and the same bytes never give another set of ids; a
        read that fails is never kept. `lf` is a table already read, so that it is not read twice."""
        key = self._ids_memo_key(recipe_id, recipe, p, schema)
        if key is not None and key in self._ids_memo:
            return self._ids_memo[key]
        if lf is None:
            # WHY: the ingestion prints a line for every file column the recipe does not declare. A table read here for its ids has already told it (or tells it
            # when it is built); printing it again for every table that is built would bury the console in repeats.
            with contextlib.redirect_stdout(io.StringIO()):
                lf = self._read_plain(p.table, schema, recipe_id)[0]
        found = read_ids(lf, p)
        if key is not None:
            if len(self._ids_memo) >= IDS_MEMO_LIMIT:
                self._ids_memo.pop(next(iter(self._ids_memo)))   # the oldest goes first
            self._ids_memo[key] = found
        return found

    def _read_ids(self, recipe_id: str | None, recipe: dict, parts: list[Participant], own: tuple[str, pl.LazyFrame] | None = None) -> list[TableIds]:
        """The ids of every table that takes part, each table as read from its file (before any completion). `own` is a table already read, so that it is not
        read twice. A table that cannot be read stops the completion of the others with the plain reason, which names it."""
        schemas = self._schemas_of(recipe)
        read = []
        for p in parts:
            try:
                read.append(self._ids_of(recipe_id, recipe, p, schemas[p.table], own[1] if own is not None and own[0] == p.table else None))
            except Exception as exc:
                raise IngestionError(
                    f"The ids of the table '{p.table}' could not be read, so the ids of the tables cannot be made equal: {exc}",
                    tip=getattr(exc, "tip", None) or f"Check the file and the input_fields of '{p.table}' in the data analysis recipe.") from exc
        return read

    def _completed(self, lf: pl.LazyFrame, mine: Participant, recipe_id: str | None, recipe: dict) -> pl.LazyFrame:
        """The table `mine` with the lines for the ids of the union that it lacks (`utils.id_completion.complete_table`): the union is that of the tables as read."""
        read = self._read_ids(recipe_id, recipe, participants(recipe), own=(mine.table, lf))
        own_ids = next(t.ids for t in read if t.table == mine.table)
        return complete_table(lf, mine, union_of(read), own_ids)

    def ids_as_read(self, recipe_id: str, skip: tuple[str, ...] = ()) -> tuple[list[Participant], dict[str, TableIds]]:
        """(the tables that take part in the completion of the ids, {table: its ids as read from the file this view reads now}) of a recipe: the set of ids of the session is read
        from it (S7, D-0985: the ids of the main tables and of the metadata). ([], {}) when no table takes part. `skip`: tables not read (a metadata the view has no file for, D-1019).
        Raises what the read raises (it names the table)."""
        recipe = load_data_analysis_recipe(self.recipe_file(recipe_id)).raw
        parts = participants(recipe)
        if not parts:
            return [], {}
        return parts, {t.table: t for t in self._read_ids(recipe_id, recipe, [p for p in parts if p.table not in skip])}

    def id_report(self, recipe_id: str | None, recipe: dict) -> IdReport | None:
        """The three checks of the ids of a recipe (D-0581, D-0590): the tables as read, then the same tables as the build reads them (after the completion).
        None when no table takes part. Warnings only: nothing here refuses a recipe. Reads every table that takes part, twice."""
        parts = participants(recipe)
        if not parts:
            return None
        schemas = self._schemas_of(recipe)
        read = self._read_ids(recipe_id, recipe, parts)
        completed = [read_ids(self._read_source(p.table, schemas[p.table], recipe_id, recipe)[0], p) for p in parts]
        return build_report(parts, read, completed)

    def prepare_ingredient(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None, recipe: dict | None = None, audit: bool = False) -> pl.LazyFrame:
        """Read one dataset of a data analysis recipe and apply its input contract and tier-1 wrangling (its T1).

        The schema's own tier-2 list is not run here: it is the T2 of the schema when a plot reads it directly, run by
        `materialize_tier2` like a join's (issue #77); a join reads the T1 of its ingredients.

        Raises when the file cannot be read, a declared input column is missing, or a value does
        not fit its declared type. Shared by materialize_tier1 and the data analysis recipe data check, so
        both see the dataset the same way. `recipe_id` selects the data folder of an imported recipe; `recipe` is the recipe's
        mapping, for the default `data_engine` of a table whose tier 1 names none (D-0219).

        The file read is the file `locate_dataset_file` names, the same one `get_source_files` hashes, through `_read_source`.
        """
        lf, engine, rules = self.ingredient_parts(ds_id, ds_schema, recipe_id, recipe, audit)
        return engine.wrangler().run(lf, rules)

    def ingredient_parts(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None, recipe: dict | None = None,
                         audit: bool = False) -> tuple[pl.LazyFrame, Any, list]:
        """(the source table as read, the data engine of its tier 1, the steps of its tier 1): what `prepare_ingredient` runs, before it runs it.

        The one place that reads a source table and chooses what runs on it. The build (`prepare_ingredient`) runs the steps on the table; the plan of every
        place (`app/modules/plan_composer.py`, LBFB step 0b, D-0325) reads the columns after each step of the same lists, so the plan and the build cannot
        differ in what they read or run. Nothing is run here."""
        lf, ds_schema = self._read_source(ds_id, ds_schema, recipe_id, recipe)
        engine = data_entry(recipe, ds_schema, "tier1", where=f"The tier1 of the table '{ds_id}'")
        rules = engine.wrangler.tier_steps(ds_schema, "tier1", audit=audit)
        return lf, engine, rules

    # PROVISIONAL name (the coordinator's, owner's question P-B7): read_source
    def read_source(self, data_analysis_recipe_id: str, dataset_id: str, loaded: LoadedDataAnalysisRecipe | None = None) -> pl.LazyFrame:
        """One source table of a recipe as the ingestion reads it, with its declared types, before any tier-1 step (the Source view of HOME,
        D-0310). The same file read as the tier-1 build (`_read_plain`), WITHOUT the completion of the ids: the Source view shows the file as read, and the
        lines the completion adds are seen from tier 1 on (PROVISIONAL: her words D-0602 and D-0603 do not say what the Source view shows).

        What is true: the CALL reads the file in full once (kept for the same bytes and declarations, `_validate_content`), as the tier-1 build does (a missing file, an empty file, a
        missing declared column, a row too long, a quote never closed, a byte that is not UTF-8 or a value that does not fit its type raise here as IngestionError, not as a raw Polars error at `.collect()`); the returned frame is a lazy scan of the file, so the
        rows are read again when it is collected. Nothing is written to disk and no key is touched. It is not free: it costs one read of the file.
        `loaded` is a pinned recipe (an audit copy), as in `materialize_tier1`: the table is then the one of the pinned text, and the recipe
        file need not exist. It goes through the same guard as the builds (`refuse_audit_steps_outside_an_audit`): an audit copy that is not the original
        plus sound audit steps is refused with the same plain error, and so is an `audit_steps` list in a recipe that is not an audit copy.

        Raises FileNotFoundError for a recipe that has no file (and none handed in), DataAnalysisRecipeError for a table id the recipe does not
        name, and IngestionError ("Source table 'X' could not be read: ...") when the file cannot be read; it is the kind of error the tier-1 build
        gives. IngestionError has no subclass today, so the re-raise loses none; the ingestion's PipelineError is carried over."""
        path = self.recipe_file(data_analysis_recipe_id)
        if loaded is None and not path.exists():
            raise FileNotFoundError(f"Data analysis recipe not found: {path}")
        loaded = loaded or load_data_analysis_recipe(path)
        # the same guard as every build: a source table read through an audit copy that is not sound, or through a recipe that is not an audit copy but holds
        # `audit_steps`, is refused (the Source view shows what a build would read, so it is held to the same form)
        refuse_audit_steps_outside_an_audit(loaded, data_analysis_recipe_id)
        schemas = self._schemas_of(loaded.raw)
        if dataset_id not in schemas:
            raise DataAnalysisRecipeError(
                f"No source table '{dataset_id}' in data analysis recipe '{data_analysis_recipe_id}'. Known: {', '.join(sorted(schemas)) or 'none'}.")
        try:
            lf, _ = self._read_plain(dataset_id, schemas[dataset_id], data_analysis_recipe_id)
        except IngestionError as error:
            # The same kind of error as the tier-1 build ("Dataset 'X' could not be loaded ..."), naming the table and the reason.
            raise IngestionError(f"Source table '{dataset_id}' could not be read: {error}",
                                 tip=getattr(error, "tip", None) or "Check the file and the input_fields of this table in the data analysis recipe.",
                                 pipeline_error=getattr(error, "pipeline_error", None)) from error
        return lf

    def inputs_changed(self, data_analysis_recipe_id: str, built_from: DataAnalysisRecipeKeys, collection_id: str,
                       pinned: LoadedDataAnalysisRecipe | None = None) -> InputsChanged | None:
        """None when what the table `collection_id` depends on is still what `built_from` was made from, else what changed.

        The last check of a build, before its table is stored (STALE-KEY-STORE-1): a table built while its inputs
        changed holds rows of neither state, so no key could be true for it. The inputs of a table are what its key says
        (ADR-101): a change in another table, or a comment in the recipe, is not a change of this one and does not stop the
        store. A recipe that can no longer be read, or a recipe file that is gone, is a change and is named as such, never turned
        into "nothing changed" or left unsaid.

        `pinned` is a recipe the caller handed the build (an audit copy, `loaded_from_resolved`): it is not a file, so it cannot change on disk; the
        keys now are those of that very recipe over the data files as they are now, and only a change of the data is a change.
        """
        try:
            now = self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=pinned)
        except RecipeLoadError as exc:
            return InputsChanged(f"the data analysis recipe can no longer be read ({str(exc).strip()[:200]})")
        except FileNotFoundError:
            return InputsChanged("the data analysis recipe file is gone")
        if now.tier1_key_of(collection_id) == built_from.tier1_key_of(collection_id):
            return None
        if now.data_analysis_recipe_sha256 != built_from.data_analysis_recipe_sha256:
            return InputsChanged("the data analysis recipe changed")
        if now.data_batch_hash != built_from.data_batch_hash:
            return InputsChanged("the data files changed")
        return InputsChanged("the processing rules changed")

    @staticmethod
    def tell_inputs_changed(change: InputsChanged, callback: Callable[[InputsChanged], None] | None) -> None:
        """The build says that its inputs changed while it ran: on the console, and to the caller that asked to be told."""
        print(f"[Orchestrator] ⚠ {change.text} while a table was being built; the table was returned but not stored")
        if callback is not None:
            callback(change)

    def _explain_table_failure(self, exc: BaseException, recipe_id: str, loaded: LoadedDataAnalysisRecipe, table_id: str, schema: dict):
        """The plain error for a source table (or a bare table a plot reads) whose tier-1 steps failed when the table was computed: the table, the
        tier and the first step that fails, found by running the steps again a prefix at a time (`build_failure`). Without a step: the table and
        the engine's sentence. Only runs after a failure."""
        where = f"The tier 1 of the table '{table_id}'"
        tip = f"Correct the step the message names, or the values of the column it reads in the data, in the table '{table_id}' of the data analysis recipe '{recipe_id}'."
        try:
            engine = data_entry(loaded.raw, schema, "tier1", where=where)
            steps = engine.wrangler.tier_steps(schema, "tier1", audit=loaded.is_audit_copy)
            source, _ = self._read_source(table_id, schema, recipe_id, loaded.raw)
            found = first_failing_step(lambda k: engine.wrangler().run(source, copy.deepcopy(steps[:k])), len(steps))
        except Exception:
            found = None
            steps = []
        if found is None:
            return table_failure_error(where, exc, tip)
        return step_failure_error(where, steps, found[0], found[1], tip)

    def _explain_join_failure(self, exc: BaseException, recipe_id: str, loaded: LoadedDataAnalysisRecipe, join_id: str, spec: dict, engine,
                              steps: list, ingredient_ids: list, ingredients: dict, all_schemas: dict):
        """The plain error for a join whose tier 1 failed when the table was computed. A source table that fails on its own is named first (its
        table and step); else the first step of the join that fails. Only runs after a failure."""
        for ds_id in ingredient_ids:
            if computed_failure(ingredients[ds_id]) is not None:
                return self._explain_table_failure(exc, recipe_id, loaded, ds_id, all_schemas[ds_id])
        where = f"The tier 1 of the join '{join_id}'"
        tip = f"Correct the step the message names, or the values of the column it reads in the data, in the join '{join_id}' of the data analysis recipe '{recipe_id}'."
        try:
            held = {ds_id: ingredients[ds_id] for ds_id in ingredient_ids}
            found = first_failing_step(
                lambda k: engine.assembler(held, recipe_id=recipe_id, join_id=join_id).assemble(copy.deepcopy(steps[:k])), len(steps))
        except Exception:
            found = None
        if found is None:
            return table_failure_error(where, exc, tip)
        return step_failure_error(where, steps, found[0], found[1], tip)

    @staticmethod
    def join_parts(data_analysis_recipe_id: str, recipe: dict, collection_id: str, collection_spec: dict, ingredients: dict[str, pl.LazyFrame],
                   all_schemas: dict, audit: bool = False) -> "JoinParts":
        """The engine, the steps and the assembler of the tier 1 of one join, from the tier-1 tables of its ingredients (`ingredients`: dataset id -> table).

        The one place that chooses what assembles a join and checks that it can: an ingredient that is not a data schema of the recipe, or a join with no
        ingredient, raises the recipe error. The build (`_materialize_tier1`) assembles with it; the plan of every place (`app/modules/plan_composer.py`)
        reads the columns after each prefix of the same steps. Nothing is assembled here."""
        engine = data_entry(recipe, collection_spec, "tier1", where=f"The tier1 of the join '{collection_id}'")
        steps = engine.wrangler.tier_steps(collection_spec, "tier1", audit=audit)

        ingredient_ids = [
            item.get("dataset_id") if isinstance(item, dict) else item
            for item in collection_spec.get("ingredients", [])
            if (item.get("dataset_id") if isinstance(item, dict) else item)
        ]
        unknown = [ds_id for ds_id in ingredient_ids if ds_id not in ingredients]
        if unknown or not ingredient_ids:
            what = f"names {', '.join(repr(u) for u in unknown)}, which is not a data schema of this recipe" if unknown else "has no ingredients"
            raise DataAnalysisRecipeError(
                f"The join '{collection_id}' of data analysis recipe '{data_analysis_recipe_id}' {what}. "
                f"Data schemas: {', '.join(sorted(all_schemas)) or 'none'}.")
        assembly_ingredients = {ds_id: ingredients[ds_id] for ds_id in ingredient_ids}

        # A step that names an ingredient the join does not hold fails in the assembler; no step is skipped.
        assembler = engine.assembler(assembly_ingredients, recipe_id=data_analysis_recipe_id, join_id=collection_id)
        return JoinParts(engine, steps, ingredient_ids, assembler, lambda: engine.assembler(assembly_ingredients, recipe_id=data_analysis_recipe_id, join_id=collection_id))

    def materialize_tier1(self, data_analysis_recipe_id: str, collection_id: str, output_path: Path,
                          keys: DataAnalysisRecipeKeys | None = None,
                          on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                          loaded: LoadedDataAnalysisRecipe | None = None) -> pl.LazyFrame:
        """
        Executes the full ingestion and assembly to create a Tier 1 Anchor.

        The anchor is reused only when the chained key stored in its metadata matches the
        current one (ADR-089); never by file name alone.

        A table that is built is stored under the key of the files it was built from, never under `keys`: a view holds
        its keys while the recipe or the data change on disk, and `keys` then describe files that are no longer there
        (STALE-KEY-STORE-1). The built table is not stored at all when its inputs changed while it was built; it is still
        returned (it may mix the two states), and `on_inputs_changed` is called with what changed so that the caller can
        tell the user. Nothing is re-read or blocked here.

        `loaded` is a recipe the caller hands the build instead of the file (an audit copy, `table_keys.loaded_from_resolved`, with the keys of that
        copy): the build then reads that recipe and is not stopped by the difference between it and the recipe file. The file of the original still
        names the recipe (its id, its data location). Without it nothing changes.
        """
        lf, _, _, change = self._materialize_tier1(data_analysis_recipe_id, collection_id, output_path, keys, loaded=loaded,
                                                   pinned=loaded is not None)
        if change is not None:
            self.tell_inputs_changed(change, on_inputs_changed)
        return lf

    def _materialize_tier1(self, data_analysis_recipe_id: str, collection_id: str, output_path: Path,
                           keys: DataAnalysisRecipeKeys | None, loaded: LoadedDataAnalysisRecipe | None = None, pinned: bool = False
                           ) -> tuple[pl.LazyFrame, str, DataAnalysisRecipeKeys | None, InputsChanged | None]:
        """(table, the Tier 1 key that table carries, the keys of the build or None when a stored table was served,
        what changed while it was built or None). `pinned`: `loaded` was handed in by the caller and is the recipe of the build (see `materialize_tier1`)."""
        import time
        _t_start = time.perf_counter()
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        if not data_analysis_recipe_path.exists():
            raise FileNotFoundError(
                f"Data analysis recipe not found: {data_analysis_recipe_path}")

        # 1. Load Data Analysis Recipe (kept in memory while none of its files changed on disk)
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        refuse_audit_steps_outside_an_audit(loaded, data_analysis_recipe_id)
        data_analysis_recipe = loaded.raw
        built_from = None
        if keys is None:
            keys = built_from = self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)

        # No tier2 steps: T2 equals T1, so a Tier 2 file left from an earlier data analysis recipe would be a
        # false T2. It could never be served (its key would not match), but it must not stay.
        t2_file = tier2_path_for(output_path)
        if not tier2_steps(data_analysis_recipe, collection_id):
            t2_file.unlink(missing_ok=True)

        # Cheap validity check before any ingestion: the stored key must match the current one.
        # The key is read from the very file that is then scanned (a rename between the two would pair a key with the
        # content of another file).
        # W5 (D-0970): a table a source of which has no file yet has no key: nothing can be served, and the read below names the table and why it has no file
        stored = None if collection_id in keys.without_file else read_anchor_if_key(output_path, TIER1_KEY_META, keys.tier1_key_of(collection_id))
        if stored is not None:
            print(f"[Orchestrator] ✅ Tier 1 anchor '{collection_id}' is valid (key match) → {output_path}")
            return stored, keys.tier1_key_of(collection_id), None, None

        # HOME-WALK H: the START line is for a build only; a read of a stored table is one line (the line above). It was printed before the check, so
        # that every look at a stored table (a plot tab, a data choice, a mode) wrote two lines and the log of one session held about 450 of them.
        print(f"[Orchestrator] ▶ materialize_tier1 START — data_analysis_recipe='{data_analysis_recipe_id}', collection='{collection_id}'")

        # Tier 1 is rebuilt, so the Tier 2 stored on top of the old one is invalid by definition. The table that did not match
        # (another key, another cache version, an unreadable file) is removed now, at the moment it is found: a build that
        # then fails must not leave a table that a later change could serve (rules_verification_testing.md section 9).
        t2_file.unlink(missing_ok=True)
        output_path.unlink(missing_ok=True)

        # The key of what this build reads: the recipe object loaded above and the data files as they are now. `keys` may
        # be older than both (a view computes them once).
        built_from = built_from or self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)
        verdict: list[InputsChanged] = []

        def unchanged() -> bool:
            change = self.inputs_changed(data_analysis_recipe_id, built_from, collection_id, pinned=loaded if pinned else None)
            if change is not None:
                verdict.append(change)
            return change is None

        # 2. Ingest and Wrangle Ingredients
        ingredients = {}
        # the schemas of the recipe (data schemas, the optional metadata schema ADR-014, additional datasets): the one reading, shared with the plan of every place
        all_schemas = self._schemas_of(data_analysis_recipe)

        # 3. Resolve target — may be an assembly OR a bare data_schema
        collection_spec = data_analysis_recipe.get("joins", {}).get(collection_id)

        needed = (
            [i.get("dataset_id") if isinstance(i, dict) else i for i in collection_spec.get("ingredients", [])]
            if collection_spec is not None else [collection_id]
        )

        # Only the tables this collection reads are read and run: a build used to read every source table of the recipe, for every table it built
        # (SPEED-TABLE-BUILD-READS-ALL-SOURCES, measured on the demo recipe: 17 tables, 12 sources read each time). A table the collection does not
        # read cannot change it, and the load gate checks every table of the recipe at the start.
        failures: dict[str, Exception] = {}
        for ds_id in dict.fromkeys(ds for ds in needed if ds in all_schemas):
            try:
                ingredients[ds_id] = self.prepare_ingredient(ds_id, all_schemas[ds_id], recipe_id=data_analysis_recipe_id, recipe=data_analysis_recipe,
                                                             audit=loaded.is_audit_copy)
            except Exception as e:
                # Kept, not dropped: the collection reads this table, so the build fails below (issue #18).
                failures[ds_id] = e
                print(f"⚠️ Ingestion Error in '{ds_id}': {str(e)}")

        broken = [(ds, failures[ds]) for ds in needed if ds in failures]
        if broken:
            ds, error = broken[0]
            others = f" (and {len(broken) - 1} more: {', '.join(d for d, _ in broken[1:])})" if len(broken) > 1 else ""
            raise IngestionError(
                f"Dataset '{ds}' could not be loaded for '{collection_id}'{others}: {error}",
                tip=getattr(error, "tip", None) or "Check the file and the input_fields of this dataset in the data analysis recipe.",
            )
        built_key = built_from.tier1_key_of(collection_id)      # after the reads: a table with no file has no key, and the read above named why
        stored_key = {TIER1_KEY_META: built_key, CACHE_VERSION_META: ENGINE_CACHE_VERSION}

        # Path A: bare data_schema / additional_dataset / metadata_schema
        # (e.g. a plot's target_dataset points directly to a source schema). Its T1 is stored here; its own tier-2
        # list is its T2, built by materialize_tier2 (issue #77).
        if collection_spec is None and collection_id in ingredients:
            print(f"      └── 💾 Materializing data_schema '{collection_id}' to: {output_path}")
            lf = ingredients[collection_id]
            try:
                stored = write_anchor(lf, str(output_path), decision_hash=built_key, metadata=stored_key, still_valid=unchanged)
            except pl.exceptions.PolarsError as exc:
                raise self._explain_table_failure(exc, data_analysis_recipe_id, loaded, collection_id, all_schemas[collection_id]) from exc
            print(f"[Orchestrator] ✅ materialize_tier1 DONE — '{collection_id}' (bare schema) in {time.perf_counter()-_t_start:.2f}s → {output_path}")
            return stored, built_key, built_from, (verdict[0] if verdict else None)

        # Path B: the id is neither a join nor a schema of this recipe. It fails: building another collection in its
        # place (the first join, as the code did before) gives a table that looks right and is something else.
        if collection_spec is None:
            known = sorted(list(data_analysis_recipe.get("joins", {}) or {}) + list(all_schemas))
            raise DataAnalysisRecipeError(
                f"No join or data schema '{collection_id}' in data analysis recipe '{data_analysis_recipe_id}'. "
                f"Known: {', '.join(known) or 'none'}.")

        # Path C: assembly — ordered ingredient dict so DataAssembler starts
        # from the correct base (first declared ingredient, not first dict key)
        parts = self.join_parts(data_analysis_recipe_id, data_analysis_recipe, collection_id, collection_spec, ingredients, all_schemas,
                                audit=loaded.is_audit_copy)
        engine, steps, ingredient_ids, assembler = parts.engine, parts.steps, parts.ingredient_ids, parts.assembler
        lf = assembler.assemble(steps)

        # ADR-101: the Tier 1 key of THIS table (its definition and that of what it reads, the data files it reads, the engine and
        # its version) is written into the anchor, so a change in any of them rebuilds it and a change elsewhere does not.
        try:
            lf = write_anchor(lf, str(output_path), decision_hash=built_key, metadata=stored_key,
                              join_checks=assembler.join_checks, still_valid=unchanged)
        except pl.exceptions.PolarsError as exc:
            raise self._explain_join_failure(exc, data_analysis_recipe_id, loaded, collection_id, collection_spec, engine, steps,
                                             ingredient_ids, ingredients, all_schemas) from exc

        print(f"[Orchestrator] ✅ materialize_tier1 DONE — assembly '{collection_id}' in {time.perf_counter()-_t_start:.2f}s → {output_path}")
        return lf, built_key, built_from, (verdict[0] if verdict else None)

    def materialize_tier2(self, data_analysis_recipe_id: str, collection_id: str, tier1_path: Path,
                          keys: DataAnalysisRecipeKeys | None = None,
                          on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                          loaded: LoadedDataAnalysisRecipe | None = None, tier2_path: Path | None = None) -> pl.LazyFrame:
        """The Tier 2 data of one collection, read from its stored parquet (ADR-089 point 6, issue #10).

        A collection is a join or a schema that a plot reads directly; its tier-2 list is `tier2_steps` (one reading,
        `utils.recipe_tiers`, issue #77).

        - no tier2 steps: T2 equals T1, nothing is stored, the Tier 1 frame is returned;
        - stored file whose key matches: read, nothing is recomputed;
        - missing or mismatched file: recomputed from the (valid) Tier 1 and stored with its key.

        The key starts with the Tier 1 key of the table, so a change in a Tier 1 part invalidates Tier 2 as well,
        while a change in a Tier 2 step recomputes only Tier 2 (the Tier 1 file is only checked).

        A table built while its inputs changed is returned, not stored, and `on_inputs_changed` is called with what
        changed (see `materialize_tier1`).

        `loaded`: the recipe of the build when the caller hands one in (an audit copy, see `materialize_tier1`). `tier2_path`: where the Tier 2
        table is stored when it is not next to the Tier 1 table (an audit copy reads a Tier 1 table that its original stored, and stores its own Tier 2
        in its own folder); without it the Tier 2 table is `tier2_path_for(tier1_path)`, as always.
        """
        lf, _, change = self._materialize_tier2(data_analysis_recipe_id, collection_id, tier1_path, keys, loaded, tier2_path)
        if change is not None:
            self.tell_inputs_changed(change, on_inputs_changed)
        return lf

    def _materialize_tier2(self, data_analysis_recipe_id: str, collection_id: str, tier1_path: Path,
                           keys: DataAnalysisRecipeKeys | None, loaded: LoadedDataAnalysisRecipe | None, tier2_path: Path | None
                           ) -> tuple[pl.LazyFrame, str, InputsChanged | None]:
        """(the table, the key that table carries, what changed while it was built or None). The key is that of the files the table was built
        from, which can differ from `keys` (STALE-KEY-STORE-1): the Tier 3 table of a plot is keyed from it."""
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        pinned = loaded is not None
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        refuse_audit_steps_outside_an_audit(loaded, data_analysis_recipe_id)
        keys = keys or self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)
        t2_path = Path(tier2_path) if tier2_path is not None else tier2_path_for(tier1_path)
        engine, steps = tier2_parts(loaded.raw, collection_id)

        if not steps:
            # materialize_tier1 also removes a Tier 2 file left from an earlier data analysis recipe.
            lf, t1_key, _, change = self._materialize_tier1(data_analysis_recipe_id, collection_id, tier1_path, keys, loaded=loaded, pinned=pinned)
            return lf, collection_tier2_key(loaded.raw, collection_id, t1_key), change

        key = collection_tier2_key(loaded.raw, collection_id, keys.tier1_key_of(collection_id))
        stored = read_anchor_if_key(t2_path, TIER2_KEY_META, key)
        if stored is not None:
            print(f"[Orchestrator] ✅ Tier 2 '{collection_id}' is valid (key match) → {t2_path}")
            return stored, key, None
        t2_path.unlink(missing_ok=True)   # not the table of this key: removed when found, as Tier 1 (see `_materialize_tier1`)

        lf_t1, t1_key, t1_built_from, t1_change = self._materialize_tier1(
            data_analysis_recipe_id, collection_id, tier1_path, keys, loaded=loaded, pinned=pinned)
        verdict: list[InputsChanged] = [t1_change] if t1_change is not None else []
        # The chain is that of the Tier 1 table this one is computed from: a Tier 1 built just now carries the key of the
        # files it was built from, which can differ from `keys` (STALE-KEY-STORE-1).
        key = collection_tier2_key(loaded.raw, collection_id, t1_key)
        engine_now = tier2_engine(loaded.raw, collection_id)

        def unchanged() -> bool:
            # A Tier 1 that was itself built from changed inputs makes this table a mix too: nothing to store.
            if t1_change is not None:
                return False
            if t1_built_from is not None:
                change = self.inputs_changed(data_analysis_recipe_id, t1_built_from, collection_id, pinned=loaded if pinned else None)
                if change is not None:
                    verdict.append(change)
                    return False
            try:
                raw_now = loaded.raw if pinned else load_data_analysis_recipe(data_analysis_recipe_path).raw
                steps_now = tier2_steps(raw_now, collection_id)
                engine_then = tier2_engine(raw_now, collection_id)
            except RecipeLoadError as exc:
                verdict.append(InputsChanged(f"the data analysis recipe can no longer be read ({str(exc).strip()[:200]})"))
                return False
            except FileNotFoundError:
                verdict.append(InputsChanged("the data analysis recipe file is gone"))
                return False
            if steps_now != steps or engine_then != engine_now:
                verdict.append(InputsChanged("the tier-2 steps of this table changed"))
                return False
            return True

        # A copy: the dicts belong to the data analysis recipe kept in memory and the key of the next read must match.
        lf_t2 = engine.wrangler().run(lf_t1, copy.deepcopy(steps))
        print(f"[Orchestrator] ▶ Tier 2 '{collection_id}' recomputed from Tier 1 → {t2_path}")
        try:
            table = write_anchor(lf_t2, str(t2_path), decision_hash=key,
                                 metadata={TIER2_KEY_META: key, CACHE_VERSION_META: ENGINE_CACHE_VERSION}, still_valid=unchanged)
        except pl.exceptions.PolarsError as exc:
            where = f"The tier 2 of the table '{collection_id}'"
            tip = f"Correct the step the message names, or the values of the column it reads in the data, in the tier 2 of '{collection_id}' of the data analysis recipe '{data_analysis_recipe_id}'."
            try:
                found = first_failing_step(lambda k: engine.wrangler().run(lf_t1, copy.deepcopy(steps[:k])), len(steps))
            except Exception:
                found = None
            raise (table_failure_error(where, exc, tip) if found is None else step_failure_error(where, steps, found[0], found[1], tip)) from exc
        return table, key, (verdict[0] if verdict else None)

    def materialize_tier3(self, data_analysis_recipe_id: str, plot_id: str, anchors_dir: Path,
                          keys: DataAnalysisRecipeKeys | None = None,
                          on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                          loaded: LoadedDataAnalysisRecipe | None = None, tier2_path: Path | None = None) -> pl.LazyFrame:
        """The table one plot reads: the Tier 2 of its target (Tier 1 when the target has no tier-2 steps) with the plot's own
        `tier3` steps applied (DEC17, ADR-101). PROVISIONAL name: the specification leaves the name and place of the reader open
        (`recipe_format_spec.md`, "Who reads tier3").

        The one reader of a plot's data: HOME's plot and its T3 table, the export, the pictures and the baselines read this table, so
        a plot equals its table. The key of the table is `DataAnalysisRecipeKeys.plot_key_of(plot_id)`.

        - no tier-3 steps: the plot reads its table as it is: the frame of `materialize_tier2` is returned (same key, nothing built or
          stored twice, D-0343: T3 = T2);
        - tier-3 steps: the table is stored by its key next to the Tier 2 table of the target (`tier3_path_for`, D-0343) and read from there while
          the key matches; else the steps are applied, in order, by the data engine of the tier (`data_engine` of the `tier3`, else the
          recipe's) through the same step runner as the other tiers, on a LAZY frame over the stored Tier 2 table, and the result is
          stored. A table built while its inputs changed is returned and not stored, as for the other tiers. Every step is checked as
          it is added (the column names and types it needs): a step that cannot be applied raises, naming the plot and the step. A
          failure that depends on the values (a cast of a value that does not fit) shows when the table is stored; it is then named
          by the step, as for the Tier 2 (`build_failure`). The consumers that read the table and already catch errors (HOME's plot and
          data preview) add the plot's name with `plot_read_error_text`.

        `anchors_dir` is the folder of the stored tables: the target is stored as `<anchors_dir>/<recipe id>@<target>.parquet` (`tier1_path_for`).

        `loaded` and `tier2_path` are for an audit copy: the recipe of the build when the caller hands one in, and where the Tier 2 table of the target is
        when it is not next to its Tier 1 table (see `materialize_tier2`). A recipe that is handed in has its Tier 3 table computed and stored nowhere (PROVISIONAL, see
        the comment below); without them the table is stored.
        """
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        handed = loaded
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        refuse_audit_steps_outside_an_audit(loaded, data_analysis_recipe_id)
        entry, target, engine, steps = tier3_parts(data_analysis_recipe_id, loaded.raw, plot_id)
        keys = keys or self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)
        lf, t2_key, change = self._materialize_tier2(data_analysis_recipe_id, target, tier1_path_for(anchors_dir, data_analysis_recipe_id, target), keys, handed, tier2_path)
        t3_path = tier3_path_for(Path(tier2_path).parent if tier2_path is not None else Path(anchors_dir), data_analysis_recipe_id, target, plot_id)
        if not steps:
            if handed is None:
                t3_path.unlink(missing_ok=True)   # the plot lost its tier-3 steps: the table it stored is not its table any more, removed when found
            if change is not None:
                self.tell_inputs_changed(change, on_inputs_changed)
            return lf
        t3_key = plot_tier3_key(loaded.raw, plot_id, t2_key)
        t2_frame = lf
        # PROVISIONAL (the audit copy keeps its own folder protocol, `audit_run`: it reads and removes the files it knows; a Tier 3 file is not one of
        # them and storing the Tier 3 of a copy is not decided): the Tier 3 table of a recipe that was handed in is computed lazily and stored nowhere.
        store = handed is None
        if store and change is None:
            stored = read_anchor_if_key(t3_path, TIER3_KEY_META, t3_key)
            if stored is not None:
                print(f"[Orchestrator] ✅ Tier 3 of the plot '{plot_id}' is valid (key match) → {t3_path}")
                return stored
        if store:
            t3_path.unlink(missing_ok=True)   # not the table of this key (or its inputs changed): removed when found, as the other tiers
        runner = engine.wrangler()
        for _, lf in tier3_frames(runner, lf, steps, data_analysis_recipe_id, plot_id):
            pass
        if change is not None:
            self.tell_inputs_changed(change, on_inputs_changed)
        if not store or change is not None:
            return lf

        verdict: list[InputsChanged] = []

        def unchanged() -> bool:
            # The Tier 2 table it reads was stored under its key; what can change while this one is computed is the data, the recipe and its own steps.
            try:
                same = self._plot_key_now(data_analysis_recipe_id, plot_id) == t3_key
            except RecipeLoadError as exc:
                verdict.append(InputsChanged(f"the data analysis recipe can no longer be read ({str(exc).strip()[:200]})"))
                return False
            except FileNotFoundError:
                verdict.append(InputsChanged("the data analysis recipe file is gone"))
                return False
            except KeyError:
                same = False
            if not same:
                verdict.append(InputsChanged("the data analysis recipe or the data files changed"))
            return same

        print(f"[Orchestrator] ▶ Tier 3 of the plot '{plot_id}' computed from its Tier 2 → {t3_path}")
        try:
            table = write_anchor(lf, str(t3_path), decision_hash=t3_key,
                                 metadata={TIER3_KEY_META: t3_key, CACHE_VERSION_META: ENGINE_CACHE_VERSION}, still_valid=unchanged)
        except pl.exceptions.PolarsError as exc:
            where = f"The tier 3 of the plot '{plot_id}'"
            tip = f"Correct the step the message names, or the values of the column it reads in the data, in the tier3 of the plot '{plot_id}' of the data analysis recipe '{data_analysis_recipe_id}'."

            def prefix(k: int) -> pl.LazyFrame:
                frame = t2_frame
                for step in steps[:k]:
                    frame = runner.run(frame, [copy.deepcopy(step)])
                return frame

            try:
                found = first_failing_step(prefix, len(steps))
            except Exception:
                found = None
            raise (table_failure_error(where, exc, tip) if found is None else step_failure_error(where, steps, found[0], found[1], tip)) from exc
        if verdict:
            self.tell_inputs_changed(verdict[0], on_inputs_changed)
        return table

    def source_files_of_raw(self, data_analysis_recipe_id: str, recipe: dict) -> dict[str, Path]:
        """`get_source_files` for a recipe dictionary given (the template being imported into a session, `recipe_copy.CopyOpener`): the same lookup (`locate_dataset_file`, the
        per-session mapping included), without asking `recipe_file`."""
        result: dict[str, Path] = {}
        for ds_id, ds_schema in self._schemas_of(recipe).items():
            located = self.locate_dataset_file(data_analysis_recipe_id, ds_id, ds_schema)
            if located is not None:
                result[ds_id] = located
        return result

    def dataset_schemas(self, data_analysis_recipe_id: str) -> dict[str, Any]:
        """{dataset_id: schema} of every dataset a recipe names (data schemas, metadata, additional datasets)."""
        path = self.recipe_file(data_analysis_recipe_id)
        if not path.exists():
            return {}
        return self._schemas_of(load_data_analysis_recipe(path).raw)

    @staticmethod
    def _schemas_of(recipe: dict) -> dict[str, Any]:
        """{dataset_id: schema} of a recipe mapping: data schemas, metadata, additional datasets."""
        schemas: dict[str, Any] = {}
        schemas.update(recipe.get("data_schemas", {}))
        if "metadata_schema" in recipe:
            schemas["metadata_schema"] = recipe["metadata_schema"]
        schemas.update(recipe.get("additional_datasets_schemas", {}))
        return schemas

    def get_source_files(self, data_analysis_recipe_id: str) -> dict[str, Path]:
        """Return {dataset_id: resolved_path} for all source files in a data analysis recipe.

        Used by SessionManager.compute_data_batch_hash to detect input file changes. The paths are the files
        `prepare_ingredient` reads (`locate_dataset_file`), nothing else. A dataset with no file is left out.
        """
        result: dict[str, Path] = {}
        for ds_id, ds_schema in self.dataset_schemas(data_analysis_recipe_id).items():
            located = self.locate_dataset_file(data_analysis_recipe_id, ds_id, ds_schema)
            if located is not None:
                result[ds_id] = located
        return result
