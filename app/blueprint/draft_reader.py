# engine: python-polars (hands the shared data check a Polars LazyFrame of a draft recipe table, read by app/shared/build.py)
"""The tables of a draft recipe, read from its own example data, for the shared data check (slice BP-S14; D-1136, D-1137, D-0968).

`app.shared.gate.check_data` asks a reader for each table of a recipe. HOME's reader goes through HOME's `DataOrchestrator` (the session's copies); BLUEPRINT has no
HOME session, so its reader reads the files that the example-data file of the draft lists (`<recipe id>.data.yaml` next to the recipe, paths relative to the recipe's
folder, D-1022, D-1148) with the same shared parts HOME builds with (`app.shared.build`: the ingestion with the declared types, the full read check, the completion
of the ids, the steps of tier 1). A table with no usable file has none: nothing looks for a file by the table id (D-0968) and the check says so in plain words.

Consumed by: `app/blueprint/check_service.py`. If deleted: BLUEPRINT cannot check the data of a draft without importing HOME's reader.

# @deps
# provides: class:DraftTableReader, class:NoTableFile
# consumes: app/shared/build.py (SourceFile, ReadMemo, ingredient_parts, id_report, duplicate_ids_of), app/shared/gate.py (TableReader, the protocol it implements), libs/utils/src/utils/example_data.py (read_example_data, example_data_file_of)
# consumed_by: app/blueprint/check_service.py, app/blueprint/preview_service.py, app/tests/test_blueprint_check_service.py, app/tests/test_blueprint_preview_service.py, app/blueprint/helper_request.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (sections 4, 5), .claude/knowledge/decision_ledger.md (D-1136, D-1137, D-0968)
# @end_deps
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional, Sequence, Union

import polars as pl

from app.shared.build import ReadMemo, SourceFile, duplicate_ids_of, empty_cells_of, explain_table_failure, id_report, ingredient_parts, repeated_lines_of
from utils.data_folders import default_data_folders
from utils.errors import IngestionError
from utils.example_data import ExampleEntry, example_data_file_of, read_example_data


class NoTableFile(IngestionError):
    """A table of the draft has no usable data file (PROVISIONAL words; design section 4, D-0968)."""

    def __init__(self, table: str, why: str):
        self.table = table
        super().__init__(f"The table '{table}' has no data file in this session: {why}.",
                         tip="Upload a file for it, or name it in the example data of the recipe (<recipe id>.data.yaml, next to the recipe).")


class DraftTableReader:
    """The tables of the draft recipe `recipe_file` as the build reads them, from the files its example-data file lists. Implements `app.shared.gate.TableReader`."""

    def __init__(self, recipe_file: Union[str, Path], data_folders: Sequence[Path] = ()) -> None:
        self.recipe_file = Path(recipe_file)
        # D-1596: where a data file of the draft's example data may lie: the project folder, the draft's own folder (its copies) and what the deployment allows (handed in)
        self.allowed = (self.recipe_file.parent, *(data_folders or default_data_folders()))
        self.recipe_id = self.recipe_file.stem
        self.memo = ReadMemo()
        self._look_depth = 0
        self._look_entries: Optional[dict[str, ExampleEntry]] = None

    # -- what the plan of every place asks (`app.shared.plan_composer.TableSource`) ------------------------------------------------------------------------------
    @property
    def read_memo(self) -> ReadMemo:
        return self.memo

    def locator(self, recipe_id: Optional[str]):
        return self.locate

    # -- where a table's file is -------------------------------------------------------------------------------------------------------------------------------
    def listing_file(self) -> Path:
        return example_data_file_of(self.recipe_file)

    @contextmanager
    def look(self) -> Iterator[None]:
        """One use of the reader (one check, one look at a place): the example-data file is read once inside it, not once per table asked. Nothing is kept after
        the outermost `look` ends, so a changed file (or a data file that appeared) is read again at the next use; it nests."""
        self._look_depth += 1
        try:
            yield
        finally:
            self._look_depth -= 1
            if self._look_depth == 0:
                self._look_entries = None

    def entries(self) -> dict[str, ExampleEntry]:
        """{table: entry} of the example-data file (every listed table); empty when there is no usable file. Read at each call outside a `look` (a draft changes at each edit),
        once inside it."""
        if self._look_depth and self._look_entries is not None:
            return self._look_entries
        read = read_example_data(self.listing_file(), self.recipe_id, None, allowed=self.allowed).entries
        if self._look_depth:
            self._look_entries = read
        return read

    def _why_no_file(self, table: str) -> str:
        listing = self.listing_file()
        if not listing.is_file():
            return f"there is no example-data file {listing.name} next to the recipe, and the recipe names no data file"
        read = read_example_data(listing, self.recipe_id, None, allowed=self.allowed)
        if read.problems and not read.entries:
            return read.problems[0]
        entry = read.entries.get(table)
        if entry is None:
            return f"the example-data file {listing.name} lists no file for it"
        return f"in the example-data file {listing.name}, {entry.problem}"

    def locate(self, table: str, schema: dict) -> SourceFile:
        """The file a table is read from; raises `NoTableFile` when the example data gives none. `schema` is kept so that every caller says which table it means."""
        entry = self.entries().get(table)
        if entry is None or not entry.usable:
            raise NoTableFile(table, self._why_no_file(table))
        return SourceFile(entry.path, Path(entry.path).name)

    # -- app.shared.gate.TableReader ---------------------------------------------------------------------------------------------------------------------------
    def prepare_ingredient(self, table_id: str, schema: dict, recipe_id: str, recipe: dict) -> pl.LazyFrame:
        lf, engine, rules = ingredient_parts(table_id, schema, recipe, self.locate, self.memo)
        return engine.wrangler().run(lf, rules)

    def duplicate_ids_of(self, table_id: str, schema: dict, recipe_id: str) -> list:
        return duplicate_ids_of(table_id, schema, self.locate, self.memo)

    def repeated_lines_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        return repeated_lines_of(table_id, schema, self.locate, self.memo)

    def empty_cells_of(self, table_id: str, schema: dict, recipe_id: str) -> Optional[str]:
        return empty_cells_of(table_id, schema, self.locate, self.memo)

    def id_report(self, recipe_id: str, recipe: dict):
        return id_report(recipe, self.locate, self.memo)

    def reads_only_session(self, recipe_id: str) -> bool:
        """A draft is a session of its own: a table the example data lists no file for has none (D-0968), and the problem says "in this session"."""
        return True

    def explain_failure(self, exc: BaseException, table_id: str, schema: dict, recipe_id: str, recipe: dict) -> Exception:
        return explain_table_failure(exc, recipe_id, recipe, table_id, schema, self.locate, self.memo)

    def file_problem_kind(self, recipe_id: str, table_id: str, schema: dict) -> tuple[str, Optional[str]]:
        """("missing_file" | "wrong_file", the file) for a table that could not be read: decided by looking at the place, not by the type of the error (D-0763, D-0764)."""
        entry = self.entries().get(table_id)
        if entry is None:
            return "missing_file", None
        if not entry.usable:
            return "missing_file", str(entry.path) if entry.path is not None else None
        return "wrong_file", str(entry.path)      # the file as HOME names it in this problem (the place it is read from)
