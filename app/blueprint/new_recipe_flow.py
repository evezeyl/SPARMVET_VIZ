"""The headless part of "New recipe from data files" on the screen (slice BP-S18; design BLUEPRINT.md section 14.2, words of 8.2 "New recipe").

The screen holds the uploaded files in a scratch folder (`UploadedFiles`), reads them as text (`scaffold.read_file`: the proposed type of every column, whether a column can be an
id), asks the user for the table id, the id column and the kind of each table (data, metadata, look-up), shows a preview of each file on request, and then `create_session` writes the draft with the scaffold (`scaffold.scaffold_tables`: the tables only, no join; the joins are added later with "New join")
into a scratch folder and imports it as a NEW BLUEPRINT session (`DraftStore.import_recipe`): the session holds its own copy of the recipe, of the example-data file and of
every data file. Nothing is written in HOME's folders or next to the user's files. Nothing is assumed: the scaffold refuses a missing id choice.

# @deps
# provides: function:card_key, class:CardChoice, function:id_column_choices, function:id_clashes, function:empty_id_warning, class:UploadedFiles, function:create_session, class:Created, class:Preview, function:preview_of, constant:PREVIEW_ROWS
# consumes: app/blueprint/scaffold.py, app/blueprint/words.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_new_recipe_flow.py, app/tests/test_blueprint_new_recipe_steps.py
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

from app.blueprint import words
from app.shared.file_check import name_refusal, same_name_in_one_pick, size_refusal
from app.blueprint.scaffold import KIND_METADATA, TEXT_TYPE, ScaffoldRefused, TableChoice, TableInfo, check_readable, column_note, read_file, scaffold_tables
from utils.field_suggest import read_text_table
from utils.id_completion import count_without_id
from blueprint_arch.draft_session import SCAFFOLD_PREFIX, DraftSession, DraftStore, SessionRefused


# PROVISIONAL (Eve proposed 20, 2026-12-23): how many rows of a file the preview popup shows. One constant.
PREVIEW_ROWS = 20


class UploadedFiles:
    """The data files the user gave for a new recipe, kept in a scratch folder of their own until the session is made (or the screen is left). A file of a name already
    there is replaced (the user chose it again)."""

    def __init__(self, parent: Optional[Path] = None, test_lab_offered: bool = False) -> None:
        self.test_lab_offered = test_lab_offered      # the deployment offers Test Lab: a refused file then says which tool converts it
        self.folder = Path(tempfile.mkdtemp(prefix="bp_new_", dir=str(parent) if parent else None))
        self.names: List[str] = []

    def add(self, name: str, data: bytes) -> Path:
        name = Path(name).name
        if not name or name.startswith("."):
            raise ScaffoldRefused("A file has no usable name.")
        wrong_name = name_refusal(name, test_lab_offered=self.test_lab_offered)        # the rule of HOME, by the name: a refused file adds nothing and leaves the chosen files as they are
        if wrong_name:
            raise ScaffoldRefused(wrong_name)
        target = self.folder / name
        earlier = target.read_bytes() if target.is_file() else None
        target.write_bytes(data)
        try:
            check_readable(target, test_lab_offered=self.test_lab_offered)      # the content, in HOME's words (not UTF-8, a row of another width): a refused file is not kept
        except ScaffoldRefused:
            if earlier is None:
                target.unlink(missing_ok=True)
            else:
                target.write_bytes(earlier)
            raise
        if name not in self.names:
            self.names.append(name)
        return target

    def add_pick(self, files: Sequence[Tuple[str, str]]) -> Tuple[List[str], List[str]]:
        """The files of ONE pick, each `(name, path to read)`: the names taken and the lines of the refused ones. Two files of one name in one pick are both refused, and a
        file of that name given earlier stays; a file picked later under the same name replaces the earlier one."""
        names = [Path(name).name for name, _path in files]
        twice = sorted({n for n in names if names.count(n) > 1})
        taken: List[str] = []
        refused = [same_name_in_one_pick(n) for n in twice]
        for (name, path), short in zip(files, names):
            if short in twice:
                continue
            too_large = size_refusal(path, short)
            if too_large:
                refused.append(too_large)
                continue
            try:
                with open(path, "rb") as handle:
                    self.add(name, handle.read())
                taken.append(short)
            except (OSError, ScaffoldRefused) as error:
                refused.append(str(error))
        return taken, refused

    def remove(self, name: str) -> None:
        (self.folder / name).unlink(missing_ok=True)
        if name in self.names:
            self.names.remove(name)

    def paths(self) -> List[Path]:
        return [self.folder / n for n in self.names]

    def read(self) -> List[TableInfo]:
        """Each file read as text (all rows): the columns, the proposed types, the facts about each column. Each file is read on its own, so that two files whose names give
        the same table id are both shown (`id_clashes` says it; Create refuses it)."""
        return [read_file(path, test_lab_offered=self.test_lab_offered) for path in self.paths()]

    def close(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)


def card_key(name: str, taken: Sequence[str]) -> str:
    """The part of an input id that stands for a file. Two names must never share one (`a-b.tsv` and `a_b.tsv` would): the second gets a number."""
    base = "".join(c if c.isalnum() else "_" for c in name)
    key, n = base, 2
    while key in taken:
        key, n = f"{base}_{n}", n + 1
    return key


@dataclass(frozen=True)
class CardChoice:
    """What the user has said on the card of one file, kept while other files are given: the table id, the id column ("" not chosen yet) and the kind ("" not chosen yet)."""
    table_id: str
    id_column: str = ""
    kind: str = ""


def id_column_choices(headers: Sequence[str], kind: str) -> Dict[str, str]:
    """What the list "Column that holds the id of each row" offers for a table of `kind` ("" not chosen yet). The metadata names its id column (S13), so "This table has no id
    column" is not offered for it."""
    none = {} if kind == KIND_METADATA else {words.NO_ID_CHOICE: "This table has no id column"}
    return {"": "Choose..."} | none | {h: h for h in headers}


def id_clashes(cards: Sequence[Tuple[str, str, str]]) -> Dict[str, str]:
    """`cards` is (file name, table id as typed, kind). The files whose table ids are equal, each with the sentence shown on its card (PROVISIONAL words). The metadata is left out:
    the recipe names it `metadata_schema` whatever is typed."""
    by_id: Dict[str, List[str]] = {}
    for name, table_id, kind in cards:
        if table_id and kind != KIND_METADATA:
            by_id.setdefault(table_id, []).append(name)
    return {name: f"The table id '{table_id}' is given to {' and '.join(names)}. Give one of them another table id: the recipe is not made while two are equal."
            for table_id, names in by_id.items() if len(names) > 1 for name in names}


def empty_id_warning(info: TableInfo, id_column: str) -> str:
    """The warning shown on the card of one file before Create when the chosen id column has lines with no id, else "". Nothing is refused: such lines stay
    in their table and the app does not count them as ids (D-0572 to D-0599). PROVISIONAL words."""
    if id_column not in {c.header for c in info.columns}:
        return ""
    count = count_without_id(read_text_table(info.file).lazy(), id_column)
    if not count:
        return ""
    lines = "1 line has" if count == 1 else f"{count} lines have"
    them = "it stays" if count == 1 else "they stay"
    return (f"Warning: {lines} no id in the column '{id_column}' (the cell is empty or holds only spaces). The app does not count such a line as an id: "
            f"{them} in this table and no line is added for it to the other tables. You can still create the recipe. To give each line an id, correct the "
            "file and add it again.")


@dataclass(frozen=True)
class Created:
    session: DraftSession
    notes: Tuple[str, ...]


def create_session(store: DraftStore, recipe_id: str, label: Optional[str], tables: Sequence[TableChoice], *, name: Optional[str] = None) -> Created:
    """Make the draft from the tables the user chose (each with its kind) and open it as a new session. NO join is made here: the joins are added later in the open recipe with "New join"
    (Eve 2026-12-23, the step by step way). Raises `ScaffoldRefused` (a choice is missing or wrong) or `SessionRefused`; nothing is left behind."""
    out = Path(tempfile.mkdtemp(prefix=SCAFFOLD_PREFIX))
    try:
        result = scaffold_tables(recipe_id, tables, out, label=label)
        # the data files are the user's uploads, kept by the app in its own scratch folder (`UploadedFiles`): the app names that folder, the draft's list does not
        imported = store.import_recipe(result.recipe_file, name=name or label or recipe_id, data_folders=tuple({Path(t.file).parent for t in tables}), record_origin=False)
        return Created(imported.session, tuple(result.notes) + tuple(imported.notes))
    finally:
        shutil.rmtree(out, ignore_errors=True)


@dataclass(frozen=True)
class Preview:
    """What the preview popup shows of one file: its columns with the type the rule proposes (and the note that goes with it), and the first `PREVIEW_ROWS` rows as the file reads
    (text, nothing converted); `rows` is the number of rows of the whole file."""
    table_id: str
    headers: Tuple[str, ...]
    types: Tuple[str, ...]
    notes: Tuple[str, ...]
    first_rows: Tuple[Tuple[str, ...], ...]
    rows: int


def preview_of(info: TableInfo, limit: int = PREVIEW_ROWS, *, id_column: Optional[str] = None, table_id: Optional[str] = None) -> Preview:
    """The preview of a file already read (`UploadedFiles.read`): the first rows as read plus the type of every column as it would be written: the proposed one, and text for
    `id_column`, the column the user chose as the id. Nothing is written or changed."""
    frame = read_text_table(info.file).head(limit)
    first = tuple(tuple("" if v is None else str(v) for v in row) for row in frame.iter_rows())
    types = tuple(TEXT_TYPE if c.header == id_column else c.type for c in info.columns)
    notes = tuple(" ".join(x for x in ("written as text because you chose it as the id." if c.header == id_column and c.type != TEXT_TYPE else "", column_note(c, info.rows)) if x)
                  for c in info.columns)
    return Preview(table_id or info.table_id, tuple(c.header for c in info.columns), types, notes, first, info.rows)


__all__ = ["card_key", "CardChoice", "id_clashes", "id_column_choices", "empty_id_warning", "UploadedFiles", "Created", "Preview", "preview_of", "PREVIEW_ROWS", "create_session", "ScaffoldRefused", "SessionRefused", "os"]
