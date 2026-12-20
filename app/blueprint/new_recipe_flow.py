"""The headless part of "New recipe from data files" on the screen (slice BP-S18; design BLUEPRINT.md section 14.2, words of 8.2 "New recipe").

The screen holds the uploaded files in a scratch folder (`UploadedFiles`), reads them as text (`scaffold.read_tables`: the proposed type of every column, whether a column can be an
id), asks the user for the id column of each table, the join keys and the kind of each join, and then `create_session` writes the draft with the scaffold (`scaffold.scaffold`)
into a scratch folder and imports it as a NEW BLUEPRINT session (`DraftStore.import_recipe`): the session holds its own copy of the recipe, of the example-data file and of
every data file. Nothing is written in HOME's folders or next to the user's files. Nothing is assumed: the scaffold refuses a missing id choice, join key or kind of join.

# @deps
# provides: class:UploadedFiles, function:create_session, class:Created
# consumes: app/blueprint/scaffold.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_new_recipe_flow.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from app.shared.file_check import name_refusal
from app.blueprint.scaffold import JoinChoice, ScaffoldRefused, TableChoice, TableInfo, read_tables, scaffold
from blueprint_arch.draft_session import DraftSession, DraftStore, SessionRefused


class UploadedFiles:
    """The data files the user gave for a new recipe, kept in a scratch folder of their own until the session is made (or the screen is left). A file of a name already
    there is replaced (the user chose it again)."""

    def __init__(self, parent: Optional[Path] = None) -> None:
        self.folder = Path(tempfile.mkdtemp(prefix="bp_new_", dir=str(parent) if parent else None))
        self.names: List[str] = []

    def add(self, name: str, data: bytes) -> Path:
        name = Path(name).name
        if not name or name.startswith("."):
            raise ScaffoldRefused("A file has no usable name.")
        wrong_name = name_refusal(name)        # the rule of HOME, by the name: a refused file adds nothing and leaves the chosen files as they are
        if wrong_name:
            raise ScaffoldRefused(wrong_name)
        target = self.folder / name
        target.write_bytes(data)
        if name not in self.names:
            self.names.append(name)
        return target

    def remove(self, name: str) -> None:
        (self.folder / name).unlink(missing_ok=True)
        if name in self.names:
            self.names.remove(name)

    def paths(self) -> List[Path]:
        return [self.folder / n for n in self.names]

    def read(self, table_ids: Optional[Dict[str, str]] = None) -> List[TableInfo]:
        """Each file read as text (all rows): the columns, the proposed types, the facts about each column. `table_ids` maps a file name to the id the user gave its table."""
        ids = {str(self.folder / n): v for n, v in (table_ids or {}).items() if v}
        return read_tables(self.paths(), table_ids=ids)

    def close(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)


@dataclass(frozen=True)
class Created:
    session: DraftSession
    notes: Tuple[str, ...]


def create_session(store: DraftStore, recipe_id: str, label: Optional[str], tables: Sequence[TableChoice], joins: Sequence[JoinChoice], *,
                   metadata: Optional[str] = None, name: Optional[str] = None) -> Created:
    """Make the draft from the user's choices and open it as a new session. Raises `ScaffoldRefused` (a choice is missing or wrong) or `SessionRefused`; nothing is left behind."""
    out = Path(tempfile.mkdtemp(prefix="bp_scaffold_"))
    try:
        result = scaffold(recipe_id, tables, joins, out, label=label, metadata=metadata)
        # the data files are the user's uploads, kept by the app in its own scratch folder (`UploadedFiles`): the app names that folder, the draft's list does not
        imported = store.import_recipe(result.recipe_file, name=name or label or recipe_id, data_folders=tuple({Path(t.file).parent for t in tables}))
        return Created(imported.session, tuple(result.notes) + tuple(imported.notes))
    finally:
        shutil.rmtree(out, ignore_errors=True)


__all__ = ["UploadedFiles", "Created", "create_session", "ScaffoldRefused", "SessionRefused", "os"]
