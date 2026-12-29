"""HOME's reader of the tables for the check of the data of a recipe (slice BP-S9).

The check itself is `app.shared.gate.check_data`. What is HOME's is how a table is read: through `DataOrchestrator` (the session's copies, the example data
file of the recipe, the folder of an import, D-0968, D-0970) and how a table that could not be read is told apart as a missing or a wrong file (D-0763, D-0764).
`HomeTableReader` is that reader; `check_data_analysis_recipe_data` and `validate_data_analysis_recipe_data` make it for a recipe path and run the shared check
with it, and `data_paths_of` lists the files the bootloader watches for a change.

Consumed by: `app/src/bootloader.py` (`data_status`, `data_paths_of`: HOME's data check when a recipe is chosen), `assets/scripts/recipe_pictures.py`,
the tests of the data check. If deleted: HOME cannot tell whether the data of a chosen recipe is usable.

# @deps
# provides: class:HomeTableReader, function:check_data_analysis_recipe_data, function:validate_data_analysis_recipe_data, function:data_paths_of
# consumes: app/shared/gate.py (check_data, DataCheck, DataAnalysisRecipeProblem), app/modules/orchestrator.py (DataOrchestrator, StoredFileMissing: imported inside the functions, as the validator did), app/modules/session_data.py (user_file_name)
# consumed_by: app/src/bootloader.py, assets/scripts/recipe_pictures.py, app/tests/test_gate_equality.py, app/tests/test_data_analysis_recipe_data_check.py
# doc: .claude/rules/rules_data_analysis_recipe_structure.md#11, .claude/knowledge/decision_ledger.md (D-1137, D-0763, D-0764, D-0968, D-0970)
# @end_deps
"""
from pathlib import Path
from typing import Optional, Union

from app.modules.import_switch import Uploads
from app.modules.session_data import user_file_name
from app.shared.build import explain_table_failure
from app.shared.gate import DataCheck, check_data


class HomeTableReader:
    """The tables of a recipe as HOME's `DataOrchestrator` reads them, for `app.shared.gate.check_data`."""

    def __init__(self, orchestrator) -> None:
        self.orchestrator = orchestrator

    @property
    def copy_advice(self) -> str:
        """The sentence an advice to change the recipe carries when the view runs its own copy (`DataOrchestrator.copy_advice`)."""
        return self.orchestrator.copy_advice

    def prepare_ingredient(self, table_id: str, schema: dict, recipe_id: str, recipe: dict):
        return self.orchestrator.prepare_ingredient(table_id, schema, recipe_id=recipe_id, recipe=recipe)

    def duplicate_ids_of(self, table_id: str, schema: dict, recipe_id: str) -> list:
        return self.orchestrator.duplicate_ids_of(table_id, schema, recipe_id)

    def repeated_lines_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        return self.orchestrator.repeated_lines_of(table_id, schema, recipe_id)

    def empty_cells_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        return self.orchestrator.empty_cells_of(table_id, schema, recipe_id)

    def id_report(self, recipe_id: str, recipe: dict):
        return self.orchestrator.id_report(recipe_id, recipe)

    def reads_only_session(self, recipe_id: str) -> bool:
        return self.orchestrator.reads_only_session(recipe_id)

    def explain_failure(self, exc, table_id: str, schema: dict, recipe_id: str, recipe: dict):
        return explain_table_failure(exc, recipe_id, recipe, table_id, schema, self.orchestrator.locator(recipe_id), self.orchestrator.read_memo)

    def file_problem_kind(self, recipe_id: str, table_id: str, schema: dict) -> tuple[str, Optional[str]]:
        """("missing_file" | "wrong_file", the file) for a table that could not be read: the file the orchestrator reads for it is not there, or it is there and does not fit.

        Decided by looking at the place, not by the type of the error (D-0763, D-0764): a missing file is normal and waits for an upload, a file that is there and
        refused is reported with what is wrong with it."""
        from app.modules.orchestrator import StoredFileMissing
        orchestrator = self.orchestrator
        try:
            located = orchestrator.locate_dataset_file(recipe_id, table_id, schema)
        except StoredFileMissing as gone:
            return "missing_file", str(gone.stored.path)      # S5: the copy the app kept is gone (deleted outside the app)
        except Exception:
            return "wrong_file", None
        if located is not None:
            return "wrong_file", user_file_name(orchestrator.session_files(recipe_id), table_id, located, str(located))      # the user's own file name, never the hash name of the copy
        if orchestrator.reads_only_session(recipe_id):
            return "missing_file", None      # W4b, W5: the table has no file in the session; no path is where it is expected (D-0968)
        entry = orchestrator._example_entries(recipe_id).get(table_id)
        return "missing_file", (str(entry.path) if entry is not None and entry.path is not None else None)


def data_paths_of(path: Union[str, Path], allowed_data_folders=None) -> list[Path]:
    """The files the data of a recipe is read from where there are no sessions (the files its example-data file lists, `DataOrchestrator.locate_dataset_file`), and the example-data file itself, for the bootloader to tell whether they changed since the last data check of a chosen recipe (D-0768:
    no periodic check). The recipe names no data file (D-0967). Empty when the recipe cannot be read."""
    from app.modules.orchestrator import DataOrchestrator
    path = Path(path)
    try:
        orchestrator = DataOrchestrator(path.parent, allowed_data_folders=allowed_data_folders)
        found = [Path(p) for p in orchestrator.get_source_files(path.stem).values()]
        # the files the example-data file lists that are not there yet: their appearance must be seen too (D-0764: a missing file waits)
        found += [e.path for e in orchestrator._example_entries(path.stem).values() if e.path is not None and e.path not in found]
        listing = orchestrator.example_data_file(path.stem)
        return found + ([listing] if listing.is_file() else [])
    except (Exception, SystemExit):
        return []


def validate_data_analysis_recipe_data(path: Union[str, Path], allowed_data_folders=None) -> list:
    """The problems of `check_data_analysis_recipe_data`, alone: the problems of the data of a recipe, read as HOME reads (HOME's gate checks the structure, and the data when the recipe is chosen, `Bootloader.data_status`; BLUEPRINT's Validate does not call this: it checks the data of a draft through `app/blueprint/check_service.py`, D-1136). The checks of the ids are
    not made here: they are warnings, and the opening of a recipe in HOME makes them once (`app/modules/id_check_run.py`)."""
    return check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=allowed_data_folders, correctable=Path(path)).problems


def check_data_analysis_recipe_data(path: Union[str, Path], with_ids: bool = True,
                                    session_files: Optional[dict] = None, session_only: bool = False, allowed_data_folders=None, uploads: Uploads = Uploads(),
                                    session_copy: bool = False, session_panel: bool = True, correctable: Optional[Path] = None) -> DataCheck:
    """`app.shared.gate.check_data` with HOME's reader: every table read as the view that asks reads it.

    `session_files` (S5): the per-session mapping of a view (`{table: session_data.SessionFile}`): the tables of an upload are checked in the copy the app kept,
    exactly as that view reads them; without it (and without `session_only`) every table is read from the file the example-data file of the recipe lists (W5: the
    recipe names no data file, D-0967). `session_only` (W4b): the view reads this recipe ONLY from the session (`DataOrchestrator.reads_only_session`): a table not
    in `session_files` has no file and is named as such (D-0968, D-0970). `allowed_data_folders` (D-1596): the folders a listed data file may lie in, built by the app from the deployment (None: the project folder). `uploads`: what Data Import accepts here (a refusal line may point to it).
    `session_panel`: the setup shows the Session panel (what the advice of a copy may name). `correctable`: the recipe file the user can correct (the template when
    `path` is a session's copy), where a failed step is located."""
    from app.modules.orchestrator import DataOrchestrator
    path = Path(path)
    orchestrator = DataOrchestrator(path.parent, allowed_data_folders=allowed_data_folders, uploads=uploads, session_panel=session_panel)
    orchestrator.reads_a_copy = session_copy      # `path` is a session's copy: the advices say that it cannot be changed
    if session_files:
        orchestrator.set_session_files(path.stem, session_files)
    if session_only:
        orchestrator.session_only.add(path.stem)
    return check_data(path, HomeTableReader(orchestrator), with_ids, correctable=correctable)
