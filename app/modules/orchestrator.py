# engine: python-polars (runs the tiers through the shared parts and the engine entry, types tables as LazyFrame and catches Polars errors)
# @deps
# provides: method:ids_as_read (S7: the ids of every table that takes part, as this view reads them), method:id_report (the three checks of the ids, D-0581, D-0590), method:_source_file + method:locator (HOME's half of every read and build: the file of a table in this view and its shown name, handed to app/shared/build.py, BP-S8a, BP-S8b), attribute:read_memo, pipeline:materialize_tier1, pipeline:materialize_tier2, pipeline:materialize_tier3 (HOME's keys, cache and audit copies around the shared parts and store of app/shared/build.py; stores the table of a named T3 with steps by its key, D-0343, D-1473), pipeline:materialize_plot_table (the table a plot reads: the place its `from:` names), function:plot_read_error_text, method:prepare_ingredient, method:read_source, method:locate_dataset_file (with the per-session mapping, S5), method:session_files, method:set_session_files, method:forget_copies_in (W4a: the copies of a deleted session folder), method:copy_paths_read (W4a: what the intake folder must keep), exception:StoredFileMissing, method:reads_only_session + method:example_offer + method:example_data_of + method:decline_example + exception:NoSessionFile (W4b: the example data of a template, read only from the session), exception:NoDataFile + method:no_file_reason (W5: a table with no file where there are no sessions; the recipe names no data file, D-0967, D-0968), method:get_source_files, function:compute_data_analysis_recipe_keys, method:_place_key_now (the key of a named place now, reading only the data files its table reads: the last check of a Tier 3 store)
# mirrors: libs/transformer/tests/debug_assembler.py
# consumes: app/shared/build.py (read_plain, table_ids_as_read, id_report, duplicate_ids_of, SourceFile, ReadMemo: the read of a source table, BP-S8a; ingredient_parts, join_parts, tier2_parts, tier3_parts, tier3_frames, schemas_of: the parts of tier 1, tier 2 and tier 3; store_table, tier1_path_for, tier2_path_for, named_place_path_for, TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META: the store; explain_table_failure, explain_join_failure, explain_tier2_failure, explain_tier3_failure: the plain error of a failed build, BP-S8b, BP-S8c), app/modules/session_data.py (SessionFile: a table of the per-session mapping; user_file_name), libs/utils/src/utils/example_data.py (the example-data file of a template, W4b), libs/utils/src/utils/id_completion.py (participants), app/shared/engines.py (data_entry: the engine that runs a tier 3, D-0219), libs/utils/src/utils/recipe_tiers.py (plot_entry), libs/transformer/src/transformer/anchor.py, libs/utils/src/utils/table_keys.py (place_keys: the keys of the places (D-1473); DataAnalysisRecipeKeys.tier1_key_of: the key of each stored table, ADR-101; dataset_file_hashes)
# consumed_by: app/shared/plan_composer.py (locator, read_memo: the plan of every place composed from the build's own functions, LBFB step 0b), app/shared/opening_build.py (materialize_tier1/2/3: the opening of a recipe), app/tests/test_read_source.py (read_source: one source table as the ingestion reads it, for the Source view of HOME, D-0310), app/src/server.py, app/handlers/home_theater.py (materialize_tier3: the plot and T3 table base; plot_read_error_text: the plot name on a read failure), app/handlers/export_handlers.py (materialize_tier3), app/modules/gallery_examples.py, assets/scripts/golden_baseline.py, assets/scripts/recipe_pictures.py, app/modules/session_import.py, app/modules/data_analysis_recipe_validator.py, app/tests/test_tier3_store.py, app/tests/test_build_failure_names.py, app/modules/audit_run.py (materialize_tier1/2/3 with a handed recipe: the audit copy)
# doc: .claude/knowledge/dependency_index.md
# @end_deps
import copy
import glob
import os
import polars as pl
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable
from utils.place_names import place_name
from utils.recipe_fault import copy_advice_for
from utils.errors import DataAnalysisRecipeError, IngestionError, RecipeLoadError, TransformationError
from utils.recipe_place import RecipeLines, add_place
from utils.id_completion import IdReport, Participant, TableIds, participants
from transformer.anchor import read_anchor_if_key
from app.shared.build import (refuse_an_unsound_audit_form, TIER1_KEY_META, TIER2_KEY_META, TIER3_KEY_META, ReadMemo, SourceFile, duplicate_ids_of, repeated_lines_of, empty_cells_of, broken_table_of_join, explain_join_failure, explain_table_failure,
                              explain_tier2_failure, explain_tier3_failure, id_report, ingredient_parts, join_parts, named_place_path_for, read_plain, schemas_of, store_table,
                              table_ids_as_read, tier1_path_for, tier2_parts, tier2_path_for, tier3_frames, tier3_parts)
from app.modules.import_switch import DATA_UPLOAD_OFF, Uploads
from app.modules.session_data import SessionFile, user_file_name
from utils.example_data import example_data_file_of, read_example_data
from utils import recipe_tiers
from utils.recipe_tiers import PLOT_STEPS, join_from, named_place_index, place_kind, place_steps, plot_entry, plot_from, schema_bodies
from utils.table_keys import (DataAnalysisRecipeKeys, LoadedDataAnalysisRecipe, data_analysis_recipe_keys, dataset_file_hashes, load_data_analysis_recipe,
                              place_data_engine, place_key)


class StoredFileMissing(IngestionError):
    """A table of the per-session mapping whose copy (in the session's folder, or in the view's intake folder before the session exists) is gone (deleted outside the app). Told plainly
    wherever the table is read; the recipe's own file is never read in its place (that would change the data of the session in silence). PROVISIONAL wording."""

    def __init__(self, ds_id: str, stored: SessionFile, *, import_offered: bool):
        self.ds_id, self.stored = ds_id, stored
        super().__init__(
            f"The data of the table '{ds_id}' in this session is the copy the session holds of the uploaded file '{stored.original_name or stored.rel}' "
            f"({stored.path}), and that copy is no longer there: it was deleted outside the app.",
            tip="Upload the same file again in the Data Import panel, or restore another session; reloading the page opens the template's own data."
            if import_offered else DATA_UPLOAD_OFF)


class NoSessionFile(IngestionError):
    """W4b (D-0966, D-0968, D-0970, D-0764): a table of a template that this view reads ONLY from the session (a template with an example-data file, in HOME) has no file in the
    session yet. Never replaced in silence by the recipe's own path: the table waits for its file and is named. PROVISIONAL wording."""

    def __init__(self, ds_id: str, *, import_offered: bool):
        self.ds_id = ds_id
        super().__init__(
            f"The table '{ds_id}' has no data file in this session yet.",
            tip=("Upload a file for it in the Data Import panel; or choose the template again and continue on its example data." if import_offered
                 else f"{DATA_UPLOAD_OFF} Or choose the template again and continue on its example data."))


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
    """The text a consumer shows when reading the table of a plot failed: the error, and for a plot that reads a place of tier 3 with steps (a named T3, or its own steps) a line that names the plot and the
    place and says the table carries those steps. A failure that depends on values (a cast of a value that does not fit) shows only when the table is read, so
    `materialize_tier3` cannot name it; the engine's own message does not name the plot, and it does not name the step. A plot that reads a table or a named T2 (or
    a named T3 with no steps): the error as it is."""
    source = plot_from(plot_entry(raw_recipe, plot_id))
    held = named_place_index(raw_recipe).get(source) if isinstance(source, str) else None
    if held is None or held[0] != "tier3" or not place_steps(raw_recipe, source):
        return str(error)
    if place_kind(raw_recipe, source) == PLOT_STEPS:
        return f"{error}\nThe plot '{plot_id}' has audit steps of its own ({place_name(raw_recipe, f"{PLOT_STEPS}:{source}")}), applied after {place_name(raw_recipe, f"T3:{held[2]['from']}")}; if this error is about a value, check them."
    return (f"{error}\nThe plot '{plot_id}' reads {place_name(raw_recipe, f"T3:{source}")}, which has steps in the data analysis recipe, applied to the table it reads; "
            f"if this error is about a value, check them.")


class DataOrchestrator:
    """
    Handles the ingestion and assembly logic (Tier 1 Materialization).
    Ensures the UI remains 'Thin' by delegating heavy processing to libraries.
    """

    def __init__(self, data_analysis_recipes_dir: Path, *, copy_opener=None, intake_dir: Path | None = None,
                 pipeline_data: Path | None = None, example_base: Path | None = None, allowed_data_folders=None, uploads: Uploads = Uploads(),
                 session_panel: bool = True):
        self.data_analysis_recipes_dir = data_analysis_recipes_dir
        # D-1596: the folders a data file named by an example-data list or the pipeline's file may lie in (the app builds them once, `Bootloader.allowed_data_folders`). None: the
        # project folder (a script, a test of the engine). The folder of the recipes this view reads is always one of them: in the app it is `locations.data_analysis_recipes`
        # already; for a script that names a recipe folder, the recipes are the user's own place.
        self.allowed_data_folders = tuple(allowed_data_folders) if allowed_data_folders is not None else None
        self.uploads = uploads      # what Data Import accepts here: a refusal points to it only for a table that can be uploaded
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
        # the data check of a session's copy is made by an orchestrator of its own (`home_data_check`), which is told here that the recipe it reads is a copy
        self.reads_a_copy = False
        # the setup shows the Session panel (`session_management_enabled`): what an advice to change a copied recipe may name (`copy_advice`)
        self.session_panel = session_panel
        # What the shared read keeps between reads (`app.shared.build.ReadMemo`): the files read in full without an error, and the ids of a table as read, both kept
        # by the content of the file and the declarations that shape the read. In memory only, one per view.
        self.read_memo = ReadMemo()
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
        # Item 633: two sessions may hold one template on one data, so the data do not say WHICH session the view is on. {recipe id: session id}, set by HOME's sync and by a Restore
        # (`use_session`); and the templates whose next session must be a NEW one (`want_new_session`). In memory only: a new page is on no session.
        self._on_session: dict[str, str] = {}
        self._wants_new: set[str] = set()
        # D-1148, D-1225: the paths of a template's example-data file start at the recipe's own folder, may go up with `..`, may be absolute or start with `~`, and are not checked
        # against any folder. `example_base` is ONLY the folder the paths of a pipeline's data file (W6; D-1148 does not name it) start at: the deployment's `project_root` (D-1048; None, a
        # deployment without one: the folder the app is started from). The origin path of a copy (session, export) is counted from the same folder.
        self.example_base = Path(example_base) if example_base is not None else Path(".")
        # W5 (D-0967, D-1022): where there are no sessions, the files a recipe is read from are those its example-data file lists, read again when the file changes
        # ({recipe id: (the stat of the file, {table: ExampleEntry})}). In memory only.
        self._example_memo: dict[str, tuple] = {}
        # THE RUN ON THE SESSION'S COPY OF A TEMPLATE (W2, `app/modules/recipe_copy.py`; D-0954, D-0975): {recipe id: RecipeRun}, the flat copy this view runs for a recipe. Set by the
        # opener at the first read, by HOME's sync when the view moves to another session, and by a Restore. One orchestrator per browser session: two tabs do not disturb each other.
        self._recipe_runs: dict = {}
        self._awaiting_choice: dict[str, tuple] = {}      # {recipe: (the line of the several sessions, the template content)}: see `awaiting_choice`
        # D-1252: the recipes this view runs ONLY on a session's own copy because the deployment has no template of that id (an imported bundle whose template is absent). Per view.
        self._copy_only: set[str] = set()

    def add_copy_only(self, data_analysis_recipe_id: str) -> None:
        """This view runs the recipe on the session's own copy and the deployment has no template of that id (D-1252)."""
        self._copy_only.add(data_analysis_recipe_id)

    def remove_copy_only(self, data_analysis_recipe_id: str) -> None:
        """The view leaves such a recipe: it is not listed any more and its run is forgotten (there is no template to import it from)."""
        self._copy_only.discard(data_analysis_recipe_id)
        self._recipe_runs.pop(data_analysis_recipe_id, None)

    @property
    def copy_only(self) -> frozenset:
        """The recipes this view runs only on a session's own copy (D-1252)."""
        return frozenset(self._copy_only)

    def is_copy_only(self, data_analysis_recipe_id: str | None) -> bool:
        return bool(data_analysis_recipe_id) and data_analysis_recipe_id in self._copy_only

    def listed_recipes(self, available: dict) -> dict:
        """The recipes this view may show: the deployment's usable templates and the recipes of this view that run only on a session's copy (D-1252)."""
        return {**dict(available), **{rid: "" for rid in sorted(self._copy_only) if rid not in available}}

    def recipe_file(self, data_analysis_recipe_id: str) -> Path:
        """THE ONE function that says which recipe file this view runs: the run file of the session's flat copy of the template (W2). Every reader of the recipe (the tables, the keys,
        the plots, the audit run and trial, the export, the opening, the id check, the data check) asks it; none builds the path itself (`app/tests/test_recipe_file_authority.py`
        fails when one does). With no run yet the opener imports the template into the session (or finds the session's copy) first; it raises `recipe_copy.CopyError` when the
        session's copy cannot be used (D-0960: never replaced by the template). Without an opener (no sessions in this context) the recipe file on disk."""
        run = self._recipe_runs.get(data_analysis_recipe_id or "")
        if run is None and self.copy_opener is not None and data_analysis_recipe_id:
            from app.modules.recipe_copy import SeveralSessions
            waiting = self.awaiting_choice(data_analysis_recipe_id)
            if waiting is not None:      # nothing is copied or opened while the user has not chosen (D-1058, D-1339)
                raise SeveralSessions(waiting, self._awaiting_choice[data_analysis_recipe_id][1])
            try:
                run = self.copy_opener(self, data_analysis_recipe_id)
            except SeveralSessions as exc:
                self._awaiting_choice[data_analysis_recipe_id] = (str(exc), exc.identical, self._template_state(data_analysis_recipe_id))
                raise
            self._recipe_runs[data_analysis_recipe_id] = run
        if run is not None:
            return run.ensure()
        return self.data_analysis_recipes_dir / f"{data_analysis_recipe_id}.yaml"

    def _template_state(self, data_analysis_recipe_id: str):
        """The content of the template's files now, or None when it cannot be read."""
        from app.modules.recipe_copy import template_state
        return template_state(self.recipe_disk_file(data_analysis_recipe_id))

    def awaiting_choice(self, data_analysis_recipe_id: str | None) -> str | None:
        """THE state "waiting for the choice of a session": the line that names the stored sessions when the data this view reads are held by more than one of them and the view is on none
        (the app opens none by itself, D-1058, D-1339); None otherwise. It ends by what this view is told (`end_choice_wait`, a run set, other data, a session used or asked for, a deletion,
        another recipe) and by a change of the template's content. Other windows are not watched."""
        held = self._awaiting_choice.get(data_analysis_recipe_id or "")
        if held is None:
            return None
        message, _identical, template = held
        if self._template_state(data_analysis_recipe_id) != template:
            del self._awaiting_choice[data_analysis_recipe_id]
            return None
        return message

    def end_choice_wait(self, data_analysis_recipe_id: str | None = None) -> list[str]:
        """End the wait for one recipe, or for every recipe (None); the next read asks the stored sessions again. Returns the recipes that were waiting."""
        ended = list(self._awaiting_choice) if data_analysis_recipe_id is None else [r for r in (data_analysis_recipe_id,) if r in self._awaiting_choice]
        for recipe_id in ended:
            del self._awaiting_choice[recipe_id]
        return ended

    def _placed(self, error: Exception, data_analysis_recipe_id: str, raw: dict, table: str | None = None, tier: int = 1) -> Exception:
        """`error` with the file and line of its failed step, in the file the user can correct (D-0342): the template when the view runs a copy of it, and then only
        where the two hold the same step. Unchanged when no line is found."""
        try:
            path = (self.recipe_disk_file if self.runs_a_copy else self.recipe_file)(data_analysis_recipe_id)
        except Exception:      # noqa: BLE001 - the place is an addition to the error that is being told
            return error
        return add_place(error, RecipeLines(path), raw, table, tier)

    def recipe_disk_file(self, data_analysis_recipe_id: str) -> Path:
        """The TEMPLATE on disk, whatever the view runs: only for its import into a session (`recipe_copy.CopyOpener`)."""
        return self.data_analysis_recipes_dir / f"{data_analysis_recipe_id}.yaml"

    def recipe_run(self, data_analysis_recipe_id: str | None):
        """The `RecipeRun` of this view for a recipe (opened now when there is none yet and the view has an opener), or None in a context with no sessions. Raises
        `recipe_copy.CopyError` when the session's copy cannot be used."""
        if data_analysis_recipe_id and self.copy_opener is not None:
            self.recipe_file(data_analysis_recipe_id)
        return self._recipe_runs.get(data_analysis_recipe_id or "")

    def held_run(self, data_analysis_recipe_id: str):
        """The `RecipeRun` this view holds for a recipe, or None; it never opens one (`recipe_run` does, and so imports a template). For a reading that must put back what was there."""
        return self._recipe_runs.get(data_analysis_recipe_id)

    def run_path(self, data_analysis_recipe_id: str | None) -> str | None:
        """The run file this view runs for a recipe as a string (what `Bootloader.data_status(recipe_path=)` takes), or None in a context with no sessions. Raises what `recipe_run` raises."""
        run = self.recipe_run(data_analysis_recipe_id)
        return str(run.ensure()) if run is not None else None

    def set_recipe_run(self, data_analysis_recipe_id: str, run) -> None:
        """Run the recipe on the flat copy `run`; None forgets the run (the next read opens the session's copy again)."""
        self.end_choice_wait(data_analysis_recipe_id)
        if run is None:
            self._recipe_runs.pop(data_analysis_recipe_id, None)
        else:
            self._recipe_runs[data_analysis_recipe_id] = run

    def forget_runs_of(self, session_ids: set) -> list[str]:
        """Forget the runs on the copies of these sessions (deleted, or left by "Start a new session on the new template", `template_notice`, which keeps the old session stored): the next
        read of such a recipe imports the template again. Returns the recipes whose run was forgotten, and those that waited for the choice of a session (these sessions may have been why).
        Where the view was on one of them, "Start a new session" is over too, so the sessions of the template are listed again (D-1058)."""
        left = {rid for rid, sid in self._on_session.items() if sid in session_ids}
        self._new_session_chosen -= left
        self._wants_new -= left
        self._on_session = {rid: sid for rid, sid in self._on_session.items() if sid not in session_ids}
        gone = [rid for rid, run in self._recipe_runs.items() if getattr(run, "session_id", "") in session_ids]
        for rid in gone:
            self._recipe_runs.pop(rid, None)
        return gone + [r for r in self.end_choice_wait() if r not in gone]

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
            self.end_choice_wait(data_analysis_recipe_id)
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

    def _allowed(self):
        """The allowed folders of a data file named by a list (D-1596): what the app handed in plus the folder of the recipes of this view; None (the project folder) when the app handed nothing."""
        pipeline = (self.pipeline_data.parent,) if self.pipeline_data else ()      # the folder of the pipeline data file, named by the operator (D-1596)
        if self.example_base != Path("."):
            pipeline += (self.example_base,)      # the project root the caller named (the app, a script or a test); the default "." is only where relative pipeline paths start, never an allowed folder
        if self.allowed_data_folders is None:
            return (Path(os.getcwd()), self.data_analysis_recipes_dir, *pipeline)
        return (*self.allowed_data_folders, self.data_analysis_recipes_dir, *pipeline)

    def example_data_of(self, data_analysis_recipe_id: str, recipe: dict | None = None):
        """What the example-data file of the template says (`utils.example_data.ExampleData`), read now; the tables of `recipe` (the template as imported, else the run of this view)
        name the tables the file lists no file for and the ones the template does not have. Paths are relative to the recipe's own folder (D-1148)."""
        if recipe is None:
            try:
                recipe = load_data_analysis_recipe(self.recipe_file(data_analysis_recipe_id)).raw
            except Exception:      # noqa: BLE001 - without the template's tables every listed table is taken; its reading tells its own problems
                recipe = None
        tables = list(schemas_of(recipe)) if isinstance(recipe, dict) else None
        return read_example_data(self.example_data_file(data_analysis_recipe_id), data_analysis_recipe_id, tables, allowed=self._allowed(), import_offered=self.uploads.data,
                                 project=self.example_base)

    def reads_only_session(self, data_analysis_recipe_id: str | None) -> bool:
        """True when this view reads the data of the recipe ONLY from the session (W4b, W5; D-0966, D-0968): every recipe in a view with sessions (HOME: it has a copy opener),
        and a recipe named in `session_only` (the data check of a chosen recipe). A table not in the per-session mapping then has NO file (`locate_dataset_file` gives None, the
        read raises `NoSessionFile`): no path is read in its place."""
        if not data_analysis_recipe_id:
            return False
        if data_analysis_recipe_id in self.session_only:
            return True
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
        self.want_new_session(data_analysis_recipe_id)

    def want_new_session(self, data_analysis_recipe_id: str) -> None:
        """Item 633: the session of the data this view reads next is a NEW one, whatever sessions already hold these data. The view leaves the session it was on."""
        self.end_choice_wait(data_analysis_recipe_id)
        self._wants_new.add(data_analysis_recipe_id)
        self._on_session.pop(data_analysis_recipe_id, None)
        self._recipe_runs.pop(data_analysis_recipe_id, None)

    def wants_new_session(self, data_analysis_recipe_id: str | None) -> bool:
        return bool(data_analysis_recipe_id) and data_analysis_recipe_id in self._wants_new

    def new_session_complete(self, data_analysis_recipe_id: str) -> None:
        """The new session holds a file for every table of the recipe: from now on the data decide as usual."""
        self._wants_new.discard(data_analysis_recipe_id)

    def use_session(self, data_analysis_recipe_id: str, session_id: str) -> None:
        """The view is on this session from now on (item 633): where several sessions hold the same data, this one is meant."""
        self.end_choice_wait(data_analysis_recipe_id)
        self._on_session[data_analysis_recipe_id] = session_id

    def session_of(self, data_analysis_recipe_id: str | None) -> str | None:
        """The session this view is on for the recipe, or None."""
        return self._on_session.get(data_analysis_recipe_id or "")

    def new_session_chosen(self, data_analysis_recipe_id: str | None) -> bool:
        return bool(data_analysis_recipe_id) and data_analysis_recipe_id in self._new_session_chosen

    def forget_chosen(self, keep: str | None = None) -> None:
        """The choice "start a new session" holds only while its template stays chosen (D-1059): every template but `keep` is asked again. The view is on no session of a template it left
        (item 633): files loaded there later are not quietly taken for the session of before."""
        for recipe_id in [r for r in self._awaiting_choice if r != keep]:
            self.end_choice_wait(recipe_id)
        self._new_session_chosen = {r for r in self._new_session_chosen if r == keep}
        self._wants_new = {r for r in self._wants_new if r == keep}
        self._on_session = {r: s for r, s in self._on_session.items() if r == keep}

    def forget_declined(self, keep: str | None = None) -> None:
        """Offer the example data again for every template but `keep` (the one now chosen): an answer "Replace it" holds while its template stays chosen."""
        self._example_declined = {r for r in self._example_declined if r == keep}

    # ------------------------------------------------------------------
    # W6: the data a pipeline hands to the app (D-0974, D-0976, D-1007, D-1022)
    # ------------------------------------------------------------------

    def pipeline_data_of(self, data_analysis_recipe_id: str):
        """What the pipeline's data file says for `data_analysis_recipe_id` (`utils.example_data.ExampleData`), read now, with the tables of the recipe this view runs (the session's
        copy of the template). The same reader as the example data (D-0976: the same kind of file); paths relative to the project root (PROVISIONAL: D-1148 names only a template's
        example-data file). Only in a pipeline deployment (`pipeline_data` set)."""
        try:
            recipe = load_data_analysis_recipe(self.recipe_file(data_analysis_recipe_id)).raw
        except Exception:      # noqa: BLE001 - without the template's tables every listed table is taken; HOME tells the template's own problem
            recipe = None
        tables = list(schemas_of(recipe)) if isinstance(recipe, dict) else None
        return read_example_data(self.pipeline_data, data_analysis_recipe_id, tables, base=self.example_base, allowed=self._allowed(), import_offered=self.uploads.data, what="pipeline data file",
                                 none_offered="nothing is imported", project=self.example_base)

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

    def locate_dataset_file(self, data_analysis_recipe_id: str | None, ds_id: str, ds_schema: dict) -> Path | None:
        """The ONE place that decides which file holds a dataset; reading and hashing both use the answer. The recipe names no file (D-0967) and nothing looks for a
        file by a path of the recipe or by the table id in a data folder (D-0968):

        - a table of the per-session mapping (S5): the copy the session holds (W4a: in its own folder); a copy that is gone raises `StoredFileMissing`, it is never
          replaced in silence;
        - a recipe this view reads only from the session (`reads_only_session`: every recipe of HOME): a table not in the mapping has no file (None);
        - where there are no sessions (a script, a test of the engine, a Gallery example, BLUEPRINT's check): the file the example-data file of the recipe lists for the
          table (`<recipe id>.data.yaml`, D-1022; W5, PROVISIONAL reading of D-0967: the example data is the data a template is tried on), else None.
        `ds_schema` is not read for a place: it is kept so that every caller says which table of which recipe it means."""
        stored = self._session_files.get(data_analysis_recipe_id or "", {}).get(ds_id)
        if stored is not None:
            if not stored.path.is_file():
                raise StoredFileMissing(ds_id, stored, import_offered=self.uploads.of(ds_id))
            return stored.path
        if self.reads_only_session(data_analysis_recipe_id):
            return None      # W4b, W5 (D-0968): no hidden fallback on a path; the table waits for its file (D-0764, D-0970)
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
            signature = (stat.st_size, stat.st_mtime_ns)
        except OSError:
            return {}
        held = self._example_memo.get(data_analysis_recipe_id)
        if held is not None and held[0] == signature:
            return held[1]
        entries = read_example_data(file, data_analysis_recipe_id, None, allowed=self._allowed(), import_offered=self.uploads.data).entries
        self._example_memo[data_analysis_recipe_id] = (signature, entries)
        return entries

    def no_file_reason(self, data_analysis_recipe_id: str | None, ds_id: str) -> str:
        """Why a table of a recipe read where there are no sessions has no file (the sentence of `NoDataFile`)."""
        file = self.example_data_file(data_analysis_recipe_id) if data_analysis_recipe_id else None
        if file is None or not file.is_file():
            return f"there is no example-data file {file.name if file else '(no recipe id)'} next to the recipe, and the recipe names no data file"
        read = read_example_data(file, data_analysis_recipe_id, None, allowed=self._allowed(), import_offered=self.uploads.data)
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

    def _place_key_now(self, data_analysis_recipe_id: str, place_id: str) -> str:
        """The key of one named place, as the recipe and the data are now, reading only the data files the table it is written in depends on (as `_plot_key_now`).

        The last check of a Tier 3 store (`materialize_tier3`) asks this once per stored table. Raises what `compute_data_analysis_recipe_keys` raises (the recipe
        cannot be read, the file is gone) and `KeyError` when the recipe has no such place."""
        path = self.recipe_file(data_analysis_recipe_id)
        if not path.exists():
            raise FileNotFoundError(f"Data analysis recipe not found: {path}")
        loaded = load_data_analysis_recipe(path)
        held = named_place_index(loaded.raw).get(place_id)
        parts = loaded.table_parts.get(held[1]) if held else None
        files = self.get_source_files(data_analysis_recipe_id)
        if parts is not None and not parts.coarse:
            files = {ds: files[ds] for ds in parts.datasets if ds in files}
        return data_analysis_recipe_keys(loaded, dataset_file_hashes(files)).place_key_of(place_id)

    def _source_file(self, recipe_id: str | None, ds_id: str, ds_schema: dict) -> SourceFile:
        """The file a table of a recipe is read from in this view and its name as the user knows it (`app.shared.build.SourceFile`): the file
        `locate_dataset_file` names, and the name it had when it came in (never the hash name of a session copy, `user_file_name`). HOME's half of every
        read: the shared read (`app.shared.build`) is handed the answer. A table with no file raises the plain error of the place it waits in."""
        located = self.locate_dataset_file(recipe_id, ds_id, ds_schema)
        if located is None:
            if self.reads_only_session(recipe_id):
                raise NoSessionFile(ds_id, import_offered=self.uploads.of(ds_id))      # W4b, W5 (D-0968): no path is read in place of a session's file
            raise NoDataFile(ds_id, self.no_file_reason(recipe_id, ds_id))
        return SourceFile(located, user_file_name(self._session_files.get(recipe_id or ""), ds_id, located), copy_advice=self.copy_advice)

    @property
    def runs_a_copy(self) -> bool:
        """True when the recipes this view reads are its own copies (HOME: `recipe_file`), which the user cannot change."""
        return self.reads_a_copy or self.copy_opener is not None

    @property
    def copy_advice(self) -> str:
        """The sentence every advice to change the recipe carries in this view: "" when it reads the recipe file itself (`utils.recipe_fault.copy_advice_for`)."""
        return copy_advice_for(self.session_panel) if self.runs_a_copy else ""

    def locator(self, recipe_id: str | None):
        """The `locate(table, schema)` of this view: `_source_file`. HOME's half of every read and build: the shared build (`app.shared.build`: `read_table`,
        `ingredient_parts`, the failure explanations) asks it for the file of a table, and for the file of any other table that takes part in the completion of the ids."""
        return lambda ds_id, ds_schema: self._source_file(recipe_id, ds_id, ds_schema)

    def _read_plain(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> tuple[pl.LazyFrame, dict]:
        """A source table as the ingestion reads it from its file (`app.shared.build.read_plain`): the file of this view, with the declared types, `strip`
        and `null_values` the ingestion applies, read in full once (ADR-034), and nothing else (no completion, no recipe step)."""
        return read_plain(self._source_file(recipe_id, ds_id, ds_schema), ds_id, ds_schema, self.read_memo), ds_schema

    def duplicate_ids_of(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> list:
        """The entity ids that appear on more than one line of a table as it is read from the file of this view (`app.shared.build.duplicate_ids_of`); empty
        when the table declares no entity id. The metadata data check refuses a file with such an id (D-0775, D-0828). Raises what the read raises."""
        return duplicate_ids_of(ds_id, ds_schema, self.locator(recipe_id), self.read_memo)

    def repeated_lines_of(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> str | None:
        """The warning for a table whose file, as this view reads it, holds lines more than once, the same in every column (`app.shared.build.repeated_lines_of`,
        D-0747), or None. Raises what the read raises."""
        return repeated_lines_of(ds_id, ds_schema, self.locator(recipe_id), self.read_memo)

    def empty_cells_of(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None) -> str | None:
        """The warning for the empty cells the recipe does not call "no value", of the file of this view (`app.shared.build.empty_cells_of`), or None.
        Raises what the read raises."""
        return empty_cells_of(ds_id, ds_schema, self.locator(recipe_id), self.read_memo)

    def ids_as_read(self, recipe_id: str, skip: tuple[str, ...] = ()) -> tuple[list[Participant], dict[str, TableIds]]:
        """(the tables that take part in the completion of the ids, {table: its ids as read from the file this view reads now}) of a recipe: the set of ids of the session is read
        from it (S7, D-0985: the ids of the main tables and of the metadata). ([], {}) when no table takes part. `skip`: tables not read (a metadata the view has no file for, D-1019).
        Raises what the read raises (it names the table)."""
        recipe = load_data_analysis_recipe(self.recipe_file(recipe_id)).raw
        parts = participants(recipe)
        if not parts:
            return [], {}
        read = table_ids_as_read(recipe, [p for p in parts if p.table not in skip], self.locator(recipe_id), self.read_memo)
        return parts, {t.table: t for t in read}

    def id_report(self, recipe_id: str | None, recipe: dict) -> IdReport | None:
        """The three checks of the ids of a recipe (D-0581, D-0590; `app.shared.build.id_report`) on the files of this view. None when no table takes part.
        Warnings only: nothing here refuses a recipe."""
        return id_report(recipe, self.locator(recipe_id), self.read_memo)

    def prepare_ingredient(self, ds_id: str, ds_schema: dict, recipe_id: str | None = None, recipe: dict | None = None,
                           held: dict | None = None) -> pl.LazyFrame:
        """Read one dataset of a data analysis recipe and apply its input contract and tier-1 wrangling (its T1).

        The named places of the schema are not run here: each named T2 is run by `materialize_tier2`; a join reads the T1 of the tables of its `from:`.

        Raises when the file cannot be read, a declared input column is missing, or a value does
        not fit its declared type. Shared by materialize_tier1 and the data analysis recipe data check, so
        both see the dataset the same way. `recipe_id` selects the data folder of an imported recipe; `recipe` is the recipe's
        mapping, for the default `data_engine` of a table whose tier 1 names none (D-0219). `held`: what the reads of one build have read so far of the ids of
        the other tables (`app.shared.build.table_ids_as_read`).

        The parts are `app.shared.build.ingredient_parts` (the read, the engine and the steps of the tier 1, BP-S8b); the file read is the one
        `locate_dataset_file` names (`locator`), the same one `get_source_files` hashes.
        """
        lf, engine, rules = ingredient_parts(ds_id, ds_schema, recipe, self.locator(recipe_id), self.read_memo, held)
        return engine.wrangler().run(lf, rules)

    # PROVISIONAL name (the coordinator's, owner's question P-B7): read_source
    def read_source(self, data_analysis_recipe_id: str, dataset_id: str, loaded: LoadedDataAnalysisRecipe | None = None) -> pl.LazyFrame:
        """One source table of a recipe as the ingestion reads it, with its declared types, before any tier-1 step (the Source view of HOME,
        D-0310). The same file read as the tier-1 build (`_read_plain`), WITHOUT the completion of the ids: the Source view shows the file as read, and the
        lines the completion adds are seen from tier 1 on (PROVISIONAL: her words D-0602 and D-0603 do not say what the Source view shows).

        What is true: the CALL reads the file in full once (kept for the same bytes and declarations, `app.shared.build.read_plain`), as the tier-1 build does (a missing file, an empty file, a
        missing declared column, a row too long, a quote never closed, a byte that is not UTF-8 or a value that does not fit its type raise here as IngestionError, not as a raw Polars error at `.collect()`); the returned frame is a lazy scan of the file, so the
        rows are read again when it is collected. Nothing is written to disk and no key is touched. It is not free: it costs one read of the file.
        `loaded` is a pinned recipe (an audit copy), as in `materialize_tier1`: the table is then the one of the pinned text, and the recipe
        file need not exist. It goes through the same guard as the builds (`refuse_an_unsound_audit_form`): an audit copy that is not the original
        plus sound audit steps is refused with the same plain error, and so is a recipe (a copy or not) that holds the removed `audit_steps` key.

        Raises FileNotFoundError for a recipe that has no file (and none handed in), DataAnalysisRecipeError for a table id the recipe does not
        name, and IngestionError ("Source table 'X' could not be read: ...") when the file cannot be read; it is the kind of error the tier-1 build
        gives. IngestionError has no subclass today, so the re-raise loses none; the ingestion's PipelineError is carried over."""
        path = self.recipe_file(data_analysis_recipe_id)
        if loaded is None and not path.exists():
            raise FileNotFoundError(f"Data analysis recipe not found: {path}")
        loaded = loaded or load_data_analysis_recipe(path)
        # the same guard as every build: a source table read through an audit copy that is not sound, or through a recipe that holds the removed
        # `audit_steps` key, is refused (the Source view shows what a build would read, so it is held to the same form)
        refuse_an_unsound_audit_form(loaded, data_analysis_recipe_id)
        schemas = schemas_of(loaded.raw)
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
        refuse_an_unsound_audit_form(loaded, data_analysis_recipe_id)
        data_analysis_recipe = loaded.raw
        built_from = None
        if keys is None:
            keys = built_from = self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)

        # A named T2 with no steps is T1 itself, so a Tier 2 file left from an earlier data analysis recipe would be a
        # false T2. It could never be served (its key would not match), but it must not stay.
        for place_id, (tier, table, _place) in named_place_index(data_analysis_recipe).items():
            if tier == "tier2" and table == collection_id and not place_steps(data_analysis_recipe, place_id):
                tier2_path_for(output_path, place_id).unlink(missing_ok=True)

        self._remove_orphan_place_files(data_analysis_recipe, data_analysis_recipe_id, collection_id, output_path)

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
        for place_id, (_tier, table, _place) in named_place_index(data_analysis_recipe).items():
            if table == collection_id:       # a named place of this table: built on the Tier 1 that is removed, never served again, removed now
                self._stored_place_path(data_analysis_recipe, data_analysis_recipe_id, place_id, output_path).unlink(missing_ok=True)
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
        all_schemas = schemas_of(data_analysis_recipe)

        # 3. Resolve target — may be an assembly OR a bare data_schema
        collection_spec = data_analysis_recipe.get("joins", {}).get(collection_id)

        needed = join_from(collection_spec) if collection_spec is not None else [collection_id]     # `from: [A, B]` in the written order (D-1454)

        # Only the tables this collection reads are read and run: a build used to read every source table of the recipe, for every table it built
        # (SPEED-TABLE-BUILD-READS-ALL-SOURCES, measured on the demo recipe: 17 tables, 12 sources read each time). A table the collection does not
        # read cannot change it, and the load gate checks every table of the recipe at the start.
        failures: dict[str, Exception] = {}
        held: dict = {}      # the ids read for one ingredient serve the next one of this build; dropped with it
        for ds_id in dict.fromkeys(ds for ds in needed if ds in all_schemas):
            try:
                ingredients[ds_id] = self.prepare_ingredient(ds_id, all_schemas[ds_id], recipe_id=data_analysis_recipe_id, recipe=data_analysis_recipe, held=held)
            except Exception as e:
                # Kept, not dropped: the collection reads this table, so the build fails below (issue #18).
                failures[ds_id] = e
                print(f"⚠️ Ingestion Error in '{ds_id}': {str(e)}")

        broken = [(ds, failures[ds]) for ds in needed if ds in failures]
        if broken:
            for table, failure in broken:
                self._placed(failure, data_analysis_recipe_id, data_analysis_recipe, table)
            ds, error = broken[0]
            others = f" (and {len(broken) - 1} more: {', '.join(d for d, _ in broken[1:])})" if len(broken) > 1 else ""
            refusal = IngestionError(
                f"Dataset '{ds}' could not be loaded{'' if ds == collection_id else f' for {collection_id!r}'}{others}: {error}",
                tip=getattr(error, "tip", None) or "Check the file and the input_fields of this dataset in the data analysis recipe.",
            )
            refusal.failed_sources = broken      # every source that failed, each with its own error: the opening tells each once (opening_build.run_opening)
            raise refusal
        built_key = built_from.tier1_key_of(collection_id)      # after the reads: a table with no file has no key, and the read above named why

        # Path A: bare data_schema / additional_dataset / metadata_schema
        # (e.g. a plot's target_dataset points directly to a source schema). Its T1 is stored here; its own tier-2
        # list is its T2, built by materialize_tier2 (issue #77).
        if collection_spec is None and collection_id in ingredients:
            print(f"      └── 💾 Materializing data_schema '{collection_id}' to: {output_path}")
            lf = ingredients[collection_id]
            try:
                stored = store_table(lf, output_path, TIER1_KEY_META, built_key, still_valid=unchanged)
            except pl.exceptions.PolarsError as exc:
                raise self._placed(explain_table_failure(exc, data_analysis_recipe_id, data_analysis_recipe, collection_id, all_schemas[collection_id],
                                                         self.locator(data_analysis_recipe_id), self.read_memo), data_analysis_recipe_id, data_analysis_recipe) from exc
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
        parts = join_parts(data_analysis_recipe_id, data_analysis_recipe, collection_id, collection_spec, ingredients, all_schemas)
        try:
            lf = parts.assembler.assemble(parts.steps)
        except Exception as exc:
            # a table of the join whose own step is wrong is told only here, where its columns are first read: the message names that table and its step
            told = broken_table_of_join(exc, data_analysis_recipe_id, data_analysis_recipe, collection_id, parts, ingredients, all_schemas,
                                        self.locator(data_analysis_recipe_id), self.read_memo)
            if told is None:
                self._placed(exc, data_analysis_recipe_id, data_analysis_recipe, collection_id)
                raise
            raise self._placed(told, data_analysis_recipe_id, data_analysis_recipe) from exc

        # ADR-101: the Tier 1 key of THIS table (its definition and that of what it reads, the data files it reads, the engine and
        # its version) is written into the anchor, so a change in any of them rebuilds it and a change elsewhere does not.
        try:
            lf = store_table(lf, output_path, TIER1_KEY_META, built_key, join_checks=parts.assembler.join_checks, still_valid=unchanged)
        except TransformationError as exc:          # a refused `validate`, already in plain words: it names its join and step
            raise self._placed(exc, data_analysis_recipe_id, data_analysis_recipe)
        except pl.exceptions.PolarsError as exc:
            raise self._placed(explain_join_failure(exc, data_analysis_recipe_id, data_analysis_recipe, collection_id, parts, ingredients, all_schemas,
                                                    self.locator(data_analysis_recipe_id), self.read_memo), data_analysis_recipe_id, data_analysis_recipe) from exc

        print(f"[Orchestrator] ✅ materialize_tier1 DONE — assembly '{collection_id}' in {time.perf_counter()-_t_start:.2f}s → {output_path}")
        return lf, built_key, built_from, (verdict[0] if verdict else None)

    @staticmethod
    def _stored_place_path(recipe: dict, recipe_id: str, place_id: str, tier1_path: Path) -> Path:
        """Where the stored table of a named place is when the Tier 1 of its table is at `tier1_path`. A named T2 is named after THAT file (the caller may give it a name of its own), every other
        named place by the recipe, in the same folder."""
        if place_kind(recipe, place_id) == "T2":
            return tier2_path_for(tier1_path, place_id)
        return named_place_path_for(recipe, Path(tier1_path).parent, recipe_id, place_id)

    @staticmethod
    def _remove_orphan_place_files(recipe: dict, recipe_id: str, table: str, tier1_path: Path) -> None:
        """Removes the stored tables of a named place (a named T2, a named T3, the steps for one plot) of `table` that the recipe no longer has (a place renamed or removed): nothing could serve them, but a leftover that
        cannot be served today can be served by a later bug (rules_verification_testing.md section 9). A file that is the Tier 1 table of another table of the recipe (a table id
        that holds `__T2_`) is never removed, and neither is the file of a place the recipe still has."""
        folder = Path(tier1_path).parent
        keep = {tier1_path_for(folder, recipe_id, other) for other in list(schema_bodies(recipe)) + list(recipe.get("joins") or {})}
        for place_id, (_tier, owner, _place) in named_place_index(recipe).items():
            if owner == table:
                keep.add(DataOrchestrator._stored_place_path(recipe, recipe_id, place_id, tier1_path))
        for kinds in ("T[23]", PLOT_STEPS):
            for found in folder.glob(f"{glob.escape(Path(tier1_path).stem)}__{kinds}_*{Path(tier1_path).suffix}"):
                if found not in keep:
                    found.unlink(missing_ok=True)

    def materialize_tier2(self, data_analysis_recipe_id: str, place_id: str, tier1_path: Path,
                          keys: DataAnalysisRecipeKeys | None = None,
                          on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                          loaded: LoadedDataAnalysisRecipe | None = None, tier2_path: Path | None = None) -> pl.LazyFrame:
        """The data of one named T2, read from its stored parquet (ADR-089 point 6, issue #10; the `from:` form, D-1452, D-1473).

        A named T2 is written inside its table and reads the Tier 1 of that table (D-1455); `tier1_path` is where that Tier 1 table is stored. Its steps are
        `place_steps` (one reading, `utils.recipe_tiers`); a table may hold several named T2s, each stored and keyed on its own.

        - no steps (a place the audit made and left empty): the named T2 equals T1, nothing is stored, the Tier 1 frame is returned;
        - stored file whose key matches: read, nothing is recomputed;
        - missing or mismatched file: recomputed from the (valid) Tier 1 and stored with its key.

        The key starts with the Tier 1 key of the table, so a change in a Tier 1 part invalidates the named T2 as well,
        while a change in the steps of the named T2 recomputes only it (the Tier 1 file is only checked) and a sibling named T2 keeps its stored file.

        A table built while its inputs changed is returned, not stored, and `on_inputs_changed` is called with what
        changed (see `materialize_tier1`).

        `loaded`: the recipe of the build when the caller hands one in (an audit copy, see `materialize_tier1`). `tier2_path`: where the table of this named T2
        is stored when it is not next to the Tier 1 table (an audit copy reads a Tier 1 table that its original stored, and stores its own named T2
        in its own folder); without it the table is `tier2_path_for(tier1_path, place_id)`, as always.
        """
        lf, _, change = self._materialize_tier2(data_analysis_recipe_id, place_id, tier1_path, keys, loaded, tier2_path)
        if change is not None:
            self.tell_inputs_changed(change, on_inputs_changed)
        return lf

    def _materialize_tier2(self, data_analysis_recipe_id: str, place_id: str, tier1_path: Path,
                           keys: DataAnalysisRecipeKeys | None, loaded: LoadedDataAnalysisRecipe | None, tier2_path: Path | None
                           ) -> tuple[pl.LazyFrame, str, InputsChanged | None]:
        """(the table, the key that table carries, what changed while it was built or None). The key is that of the files the table was built
        from, which can differ from `keys` (STALE-KEY-STORE-1): a named T3 that reads it is keyed from it."""
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        pinned = loaded is not None
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        refuse_an_unsound_audit_form(loaded, data_analysis_recipe_id)
        keys = keys or self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)
        engine, steps = tier2_parts(loaded.raw, place_id)
        table = named_place_index(loaded.raw)[place_id][1]
        t2_path = Path(tier2_path) if tier2_path is not None else tier2_path_for(tier1_path, place_id)

        if not steps:
            # materialize_tier1 also removes a Tier 2 file left from an earlier data analysis recipe.
            lf, t1_key, _, change = self._materialize_tier1(data_analysis_recipe_id, table, tier1_path, keys, loaded=loaded, pinned=pinned)
            return lf, place_key(loaded.raw, place_id, t1_key), change

        key = place_key(loaded.raw, place_id, keys.tier1_key_of(table))
        stored = read_anchor_if_key(t2_path, TIER2_KEY_META, key)
        if stored is not None:
            print(f"[Orchestrator] ✅ Tier 2 '{place_id}' is valid (key match) → {t2_path}")
            return stored, key, None
        t2_path.unlink(missing_ok=True)   # not the table of this key: removed when found, as Tier 1 (see `_materialize_tier1`)

        lf_t1, t1_key, t1_built_from, t1_change = self._materialize_tier1(
            data_analysis_recipe_id, table, tier1_path, keys, loaded=loaded, pinned=pinned)
        verdict: list[InputsChanged] = [t1_change] if t1_change is not None else []
        # The chain is that of the Tier 1 table this one is computed from: a Tier 1 built just now carries the key of the
        # files it was built from, which can differ from `keys` (STALE-KEY-STORE-1).
        key = place_key(loaded.raw, place_id, t1_key)
        engine_now = place_data_engine(loaded.raw, place_id)

        def unchanged() -> bool:
            # A Tier 1 that was itself built from changed inputs makes this table a mix too: nothing to store.
            if t1_change is not None:
                return False
            if t1_built_from is not None:
                change = self.inputs_changed(data_analysis_recipe_id, t1_built_from, table, pinned=loaded if pinned else None)
                if change is not None:
                    verdict.append(change)
                    return False
            try:
                raw_now = loaded.raw if pinned else load_data_analysis_recipe(data_analysis_recipe_path).raw
                steps_now = place_steps(raw_now, place_id)
                engine_then = place_data_engine(raw_now, place_id)
            except RecipeLoadError as exc:
                verdict.append(InputsChanged(f"the data analysis recipe can no longer be read ({str(exc).strip()[:200]})"))
                return False
            except FileNotFoundError:
                verdict.append(InputsChanged("the data analysis recipe file is gone"))
                return False
            if steps_now != steps or engine_then != engine_now:
                verdict.append(InputsChanged(f"the steps of {place_name(loaded.raw, f'T2:{place_id}')} changed"))
                return False
            return True

        # A copy: the dicts belong to the data analysis recipe kept in memory and the key of the next read must match.
        try:
            lf_t2 = engine.wrangler().run(lf_t1, copy.deepcopy(steps))
        except Exception as exc:
            self._placed(exc, data_analysis_recipe_id, loaded.raw, place_id, 2)
            raise
        print(f"[Orchestrator] ▶ Tier 2 '{place_id}' recomputed from Tier 1 → {t2_path}")
        try:
            stored_table = store_table(lf_t2, t2_path, TIER2_KEY_META, key, still_valid=unchanged)
        except pl.exceptions.PolarsError as exc:
            raise self._placed(explain_tier2_failure(exc, data_analysis_recipe_id, place_id, engine, steps, lf_t1, raw=loaded.raw, copy_advice=self.copy_advice),
                               data_analysis_recipe_id, loaded.raw) from exc
        return stored_table, key, (verdict[0] if verdict else None)

    def materialize_tier3(self, data_analysis_recipe_id: str, place_id: str, anchors_dir: Path,
                          keys: DataAnalysisRecipeKeys | None = None,
                          on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                          loaded: LoadedDataAnalysisRecipe | None = None, tier2_path: Path | None = None) -> pl.LazyFrame:
        """The data of one named T3: the table of the named T2 its `from:` names with the steps of the named T3 applied (DEC17, ADR-101, D-1470, D-1473).

        The place "steps for this plot" of an audit copy (D-1612) is served here too: it reads the table of the named T3 its `from:` names (that table is built or read first, by this same
        code), and everything below holds for it with "the named T3 it reads" in the place of "the named T2".

        - no steps (a place the audit made and left empty): the named T3 equals the named T2 it reads, the frame of `materialize_tier2` is returned (same key,
          nothing built or stored twice, D-1470: a level with no steps equals the level before it);
        - steps: the table is stored by its key next to the table of the named T2 (`named_place_path_for`) and read from there while
          the key matches; else the steps are applied, in order, by the data engine of the place (its own `data_engine`, else the
          recipe's) through the same step runner as the other tiers, on a LAZY frame over the stored named T2, and the result is
          stored. A table built while its inputs changed is returned and not stored, as for the other tiers. Every step is checked as
          it is added (the column names and types it needs): a step that cannot be applied raises, naming the place and the step. A
          failure that depends on the values (a cast of a value that does not fit) shows when the table is stored; it is then named
          by the step, as for the Tier 2 (`build_failure`).

        The reader of the data of a PLOT is `materialize_plot_table`: a plot has no table of its own, it reads the place its `from:` names.

        `anchors_dir` is the folder of the stored tables: the table is stored as `<anchors_dir>/<recipe id>@<table>.parquet` (`tier1_path_for`).

        `loaded` and `tier2_path` are for an audit copy: the recipe of the build when the caller hands one in, and where the table of the named T2 it reads is
        when it is not next to its Tier 1 table (see `materialize_tier2`). A recipe that is handed in has its Tier 3 table computed and stored nowhere (PROVISIONAL, see
        the comment in `_materialize_tier3`); without them the table is stored.
        """
        lf, _, change = self._materialize_tier3(data_analysis_recipe_id, place_id, anchors_dir, keys, loaded, tier2_path)
        if change is not None:
            self.tell_inputs_changed(change, on_inputs_changed)
        return lf

    def _materialize_tier3(self, data_analysis_recipe_id: str, place_id: str, anchors_dir: Path, keys: DataAnalysisRecipeKeys | None,
                           loaded: LoadedDataAnalysisRecipe | None, tier2_path: Path | None) -> tuple[pl.LazyFrame, str, InputsChanged | None]:
        """(the table of a place of tier 3, its key, what changed while it was built or None): `materialize_tier3`, which tells the change. The steps for one plot ask it for the named T3 they
        read, so a place is always built from the table of its parent and keyed from the key of THAT table (never an older one)."""
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        handed = loaded
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        refuse_an_unsound_audit_form(loaded, data_analysis_recipe_id)
        _place, source, engine, steps = tier3_parts(data_analysis_recipe_id, loaded.raw, place_id)
        table = named_place_index(loaded.raw)[place_id][1]
        keys = keys or self.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=loaded)
        if place_kind(loaded.raw, place_id) == PLOT_STEPS:
            lf, parent_key, change = self._materialize_tier3(data_analysis_recipe_id, source, anchors_dir, keys, handed, tier2_path)
        else:
            lf, parent_key, change = self._materialize_tier2(data_analysis_recipe_id, source, tier1_path_for(anchors_dir, data_analysis_recipe_id, table), keys, handed, tier2_path)
        t3_path = named_place_path_for(loaded.raw, Path(tier2_path).parent if tier2_path is not None else Path(anchors_dir), data_analysis_recipe_id, place_id)
        if not steps:
            if handed is None:
                t3_path.unlink(missing_ok=True)   # the place lost its steps: the table it stored is not its table any more, removed when found
            return lf, parent_key, change
        t3_key = place_key(loaded.raw, place_id, parent_key)
        before = lf
        # PROVISIONAL (the audit copy keeps its own folder protocol, `audit_run`: it reads and removes the files it knows; a Tier 3 file is not one of
        # them and storing the Tier 3 of a copy is not decided): the Tier 3 table of a recipe that was handed in is computed lazily and stored nowhere.
        store = handed is None
        if store and change is None:
            stored = read_anchor_if_key(t3_path, TIER3_KEY_META, t3_key)
            if stored is not None:
                print(f"[Orchestrator] ✅ Tier 3 '{place_id}' is valid (key match) → {t3_path}")
                return stored, t3_key, None
        if store:
            t3_path.unlink(missing_ok=True)   # not the table of this key (or its inputs changed): removed when found, as the other tiers
        runner = engine.wrangler()
        try:
            for _, lf in tier3_frames(runner, lf, steps, data_analysis_recipe_id, place_id, raw=loaded.raw, copy_advice=self.copy_advice):
                pass
        except TransformationError as exc:
            self._placed(exc, data_analysis_recipe_id, loaded.raw)
            raise
        if not store or change is not None:
            return lf, t3_key, change

        verdict: list[InputsChanged] = []

        def unchanged() -> bool:
            # The place it reads was stored under its key; what can change while this one is computed is the data, the recipe and its own steps.
            try:
                same = self._place_key_now(data_analysis_recipe_id, place_id) == t3_key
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

        its_parent = f"the Tier 3 '{source}'" if place_kind(loaded.raw, place_id) == PLOT_STEPS else "its Tier 2"
        print(f"[Orchestrator] ▶ Tier 3 '{place_id}' computed from {its_parent} → {t3_path}")
        try:
            table_out = store_table(lf, t3_path, TIER3_KEY_META, t3_key, still_valid=unchanged)
        except pl.exceptions.PolarsError as exc:
            raise self._placed(explain_tier3_failure(exc, data_analysis_recipe_id, place_id, runner, steps, before, raw=loaded.raw, copy_advice=self.copy_advice),
                               data_analysis_recipe_id, loaded.raw) from exc
        return table_out, t3_key, (verdict[0] if verdict else None)

    def materialize_plot_table(self, data_analysis_recipe_id: str, plot_id: str, anchors_dir: Path,
                               keys: DataAnalysisRecipeKeys | None = None,
                               on_inputs_changed: Callable[[InputsChanged], None] | None = None,
                               loaded: LoadedDataAnalysisRecipe | None = None, tier2_path: Path | None = None) -> pl.LazyFrame:
        """The table one plot reads: the table of the place its `from:` names (D-1425, D-1426).

        The one reader of a plot's data: HOME's plot and its data, the export, the pictures and the baselines read this table, so a plot equals its table. A plot holds no
        steps and stores no table (D-1426): it reads a table (its Tier 1: `materialize_tier1`), a named T2 (`materialize_tier2`), a named T3 or its own
        audit steps after one (`materialize_tier3`), each under its own key (`DataAnalysisRecipeKeys.plot_key_of`). A table or a place the recipe does not name raises the recipe error.

        `anchors_dir`, `loaded` and `tier2_path` are as for `materialize_tier3`: the folder of the stored tables, the recipe an audit copy hands in, and where the named
        T2 is stored when it is not next to its Tier 1 table (an audit copy)."""
        data_analysis_recipe_path = self.recipe_file(data_analysis_recipe_id)
        handed = loaded
        loaded = loaded or load_data_analysis_recipe(data_analysis_recipe_path)
        entry = plot_entry(loaded.raw, plot_id)
        if entry is None:
            raise DataAnalysisRecipeError(f"The data analysis recipe '{data_analysis_recipe_id}' has no plot '{plot_id}'.")
        source = plot_from(entry)
        if not isinstance(source, str) or not source:
            raise DataAnalysisRecipeError(f"The plot '{plot_id}' of '{data_analysis_recipe_id}' names no `from:`, so it has no table.")
        held = named_place_index(loaded.raw).get(source)
        if held is not None and held[0] == "tier3":
            return self.materialize_tier3(data_analysis_recipe_id, source, anchors_dir, keys=keys, on_inputs_changed=on_inputs_changed, loaded=handed, tier2_path=tier2_path)
        if held is not None:
            return self.materialize_tier2(data_analysis_recipe_id, source, tier1_path_for(anchors_dir, data_analysis_recipe_id, held[1]), keys=keys, on_inputs_changed=on_inputs_changed, loaded=handed, tier2_path=tier2_path)
        if source not in schema_bodies(loaded.raw) and source not in (loaded.raw.get("joins") or {}):
            raise DataAnalysisRecipeError(f"The plot '{plot_id}' of '{data_analysis_recipe_id}' reads '{source}', which is no table and no named place of the recipe.")
        return self.materialize_tier1(data_analysis_recipe_id, source, tier1_path_for(anchors_dir, data_analysis_recipe_id, source), keys=keys, on_inputs_changed=on_inputs_changed, loaded=handed)

    def source_files_of_raw(self, data_analysis_recipe_id: str, recipe: dict) -> dict[str, Path]:
        """`get_source_files` for a recipe dictionary given (the template being imported into a session, `recipe_copy.CopyOpener`): the same lookup (`locate_dataset_file`, the
        per-session mapping included), without asking `recipe_file`."""
        result: dict[str, Path] = {}
        for ds_id, ds_schema in schemas_of(recipe).items():
            located = self.locate_dataset_file(data_analysis_recipe_id, ds_id, ds_schema)
            if located is not None:
                result[ds_id] = located
        return result

    def dataset_schemas(self, data_analysis_recipe_id: str) -> dict[str, Any]:
        """{dataset_id: schema} of every dataset a recipe names (data schemas, metadata, additional datasets)."""
        path = self.recipe_file(data_analysis_recipe_id)
        if not path.exists():
            return {}
        return schemas_of(load_data_analysis_recipe(path).raw)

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
