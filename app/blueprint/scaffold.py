"""BLUEPRINT's scaffold: "New recipe from data files" (slice BP-S12d; D-1163, D-1181, D-1188, D-0225; design `spaces/BLUEPRINT.md` section 14.2, `spaces/TEST_LAB.md` section 13).

The user gives corrected data files (TSV). This module makes a draft recipe from them, headless (the screen is BP-S18):
- `read_tables`: every file is read as TEXT, all rows, and shown column by column: the type the rule proposes (`utils.field_suggest`), why a column is text, whether every row has a
  different value, and, as information only, whether the name is one that often holds an id. Nothing is chosen for the user;
- `scaffold`: the user's choices in (the id column of each table or "none", the join key of each joined table, how to join, the types the user changed, which file is the
  metadata), a draft recipe out, written through `utils.recipe_factory` (the one writer of recipe text, D-1135) with its example-data file (`<id>.data.yaml`, paths relative to
  the recipe's folder, D-1148). The draft has no plot yet: BLUEPRINT's build profile accepts it, HOME's gate is met at the export (D-1142, slice BP-S15).

What is never done here (D-1181): no column is taken as the id, no join key is assumed, no column name is written in the code. A table with no id column is a choice
the user states (`id_column=None`); a missing choice is refused. The id column and the join key columns start as text (`String`: an id is a string, never a number, D-0225;
a number loses the zeros of "007"), every other column starts with the type the rule proposes; a type the user changed is kept as written. What the scaffold decided by a
rule of the format and not by the user (the metadata is joined `left`, J16) is told in the notes.

Not here: BLUEPRINT's export (BP-S15); the screen (BP-S18); a reading of `decisions.yaml` (BLUEPRINT does
not read it). Nothing here imports `app.modules`, `app.handlers` or `app.src` (BP-S1 boundary test).

# @deps
# provides: function:read_tables, function:read_file, function:column_note, function:check_readable, function:scaffold, function:scaffold_tables, function:table_schema, constant:TABLE_KINDS, constant:KIND_DATA, constant:KIND_ADDITIONAL, constant:KIND_METADATA, function:often_an_id, class:TableChoice, class:JoinChoice, class:TableInfo, class:ColumnInfo, class:ScaffoldResult, class:ScaffoldRefused
# consumes: app/shared/file_check.py (reason, name_refusal), libs/ingestion/src/ingestion/ingestor.py (check_text_encoding), libs/utils/src/utils/errors.py (IngestionError), libs/utils/src/utils/field_suggest.py (read_text_table, suggest_columns, sanitize_name), libs/utils/src/utils/recipe_factory.py (minimal_recipe, minimal_schema, minimal_join, write_recipe), libs/utils/src/utils/example_data.py (example_data_file_of), libs/utils/src/utils/recipe_tiers.py (METADATA_SCHEMA), libs/utils/src/utils/step_effects.py (FOLLOWED_JOINS, NOT_YET_FOLLOWED_JOINS), libs/utils/src/utils/action_names.py (JOIN), libs/utils/src/utils/polars_types.py (text_dtype_names), libs/utils/src/utils/recipe_check.py (RECIPE_ID_FORM)
# consumed_by: app/tests/test_blueprint_new_recipe_steps.py, app/blueprint/new_recipe_flow.py, app/tests/test_blueprint_scaffold.py, app/blueprint/screen_model.py, app/tests/test_blueprint_add_table.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/design/spaces/TEST_LAB.md (section 13), .claude/knowledge/decision_ledger.md (D-1163, D-1181, D-1188, D-0225, D-1135)
# @end_deps
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple, Union

from app.shared.file_check import name_refusal, reason as file_check_reason
from ingestion.ingestor import check_row_widths, check_text_encoding
from utils import action_names
from utils.errors import IngestionError
from utils.example_data import example_data_file_of
from utils.field_suggest import ColumnSuggestion, read_text_table, sanitize_name, suggest_columns
from utils.polars_types import FORMAT_EXAMPLES, text_dtype_names
from utils.recipe_check import RECIPE_ID_FORM
from utils.recipe_factory import minimal_join, minimal_recipe, minimal_schema, write_recipe
from utils.recipe_tiers import METADATA_SCHEMA
from utils.step_effects import FOLLOWED_JOINS, NOT_YET_FOLLOWED_JOINS

TEXT_TYPE = "String"
# The three kinds of table "Add a table from a data file" offers (D-1404; the recipe's own names, PROVISIONAL words on the screen).
KIND_DATA, KIND_ADDITIONAL, KIND_METADATA = "data", "additional", "metadata"
TABLE_KINDS = (KIND_DATA, KIND_ADDITIONAL, KIND_METADATA)
# The kinds of join that take a key (a cross join has none). The recipe checker says what it makes of each (the app follows left, inner and semi only).
JOIN_KINDS = tuple(FOLLOWED_JOINS) + tuple(k for k in NOT_YET_FOLLOWED_JOINS if k != "cross")
# J16 (D-0586, D-0633): the metadata is joined onto a data table with a left join, nothing else.
METADATA_JOIN = "left"
# ADR-090: the same data and recipe give the same rows in the same order.
MAINTAIN_ORDER = "left_right"
# Words of a column name that often hold ids: information only, never a choice (PROVISIONAL).
_ID_WORDS = {"id", "identifier", "accession"}


class ScaffoldRefused(Exception):
    """The draft cannot be made from these choices; `reason` says why in plain words. Nothing was written."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def often_an_id(header: str) -> bool:
    """True when the name of a column is one that often holds an id (a word of it is `id`, `identifier` or `accession`). Information for the screen only: no code chooses
    a column by it (D-1181). PROVISIONAL rule, PROVISIONAL use."""
    return bool(set(sanitize_name(header).split("_")) & _ID_WORDS)


@dataclass(frozen=True)
class ColumnInfo:
    """One column of a data file as the screen shows it. `type` is the type the rule proposes; `reason` says why when the rule chose text because a number would change a value
    (or because a word stops a column of numbers). `all_different`: every row has its own value (a column that can be an id; it may also not be). `different_where_present`:
    the values that are there are all different, but a missing one means it cannot identify every row. `often_an_id`: the name only."""
    header: str
    key: str
    type: str
    reason: str
    values: int
    missing: int
    all_different: bool
    often_an_id: bool
    different_where_present: bool = False


@dataclass(frozen=True)
class TableInfo:
    """One data file read as text: the table id it would get, its file, its number of rows and its columns."""
    table_id: str
    file: Path
    rows: int
    columns: Tuple[ColumnInfo, ...]

    def column(self, header: str) -> ColumnInfo:
        for c in self.columns:
            if c.header == header:
                return c
        raise ScaffoldRefused(f"the table '{self.table_id}' has no column '{header}' (its columns: {', '.join(c.header for c in self.columns)})")


@dataclass(frozen=True)
class TableChoice:
    """What the user says about one data file. `id_column` has no default: the header of the id column, or None to say the table has none (a missing statement is a refusal,
    the scaffold never assumes). `table_id` is the id of the table in the recipe (default: the file name, as a key). `null_values` and `strip` are the table's own (the format asks
    the author to state them; none by default) and are used to read the data when the type is proposed. `types`: the types the user changed ({header: Polars type name}); they win."""
    file: Union[str, Path]
    id_column: Optional[str]
    table_id: Optional[str] = None
    null_values: Tuple[str, ...] = ("",)      # an empty cell means "no value"; written in the recipe, where the person sees it and can take it away (D-1855)
    strip: bool = False
    types: Mapping[str, str] = field(default_factory=dict)
    kind: str = KIND_DATA      # what kind of table the file is (D-1404): used by `scaffold_tables`; `scaffold` (the older way, with joins) reads every table as it always did


@dataclass(frozen=True)
class JoinChoice:
    """How one table is joined onto the tables before it: `table` is the table joined, `with_table` the earlier table that holds the left key, `left_column` and `right_column`
    the headers of the key in each (the same header is written `on`, two headers `left_on` and `right_on`). `how` has no default: the user states which rows stay
    (it changes how many rows the table has); for the metadata only `left` is allowed and None is read as `left` (J16)."""
    table: str
    with_table: str
    left_column: str
    right_column: str
    how: Optional[str]


@dataclass(frozen=True)
class ScaffoldResult:
    """The draft written: its recipe file and example-data file, the recipe id of each table (the metadata is `metadata_schema` whatever its file is called) and the notes (what
    the scaffold decided by a rule of the format, why a column is text; PROVISIONAL words)."""
    recipe_file: Path
    example_data_file: Path
    recipe_ids: Mapping[str, str]
    notes: Tuple[str, ...]


# -- the read

def _table_id(file: Path, given: Optional[str]) -> str:
    table_id = given if given is not None else sanitize_name(file.stem)
    if not table_id:
        raise ScaffoldRefused(f"the file name {file.name} gives no table id (it holds no letter or digit): give the table an id")
    if table_id == METADATA_SCHEMA:
        raise ScaffoldRefused(f"'{METADATA_SCHEMA}' is the id the recipe gives the metadata table; give the table of {file.name} another id and say which table is the metadata")
    return table_id


def _read(file: Path, table_id: str, null_values: Sequence[str] = ("",), strip: bool = False, test_lab_offered: bool = False) -> Tuple[int, List[ColumnSuggestion]]:
    wrong_name = name_refusal(file.name, test_lab_offered=test_lab_offered)       # by the NAME, as HOME does: only `.tsv`; the content is not guessed
    if wrong_name:
        raise ScaffoldRefused(wrong_name)
    if not file.is_file():
        raise ScaffoldRefused(f"the data file {file} is not there")
    try:
        # a file that is not UTF-8 is told in HOME's own words (the ingestion's check, shown as HOME's Data Import shows it): the text is not copied here (D-1177, D-1190)
        check_text_encoding(file, table_id, file.name, full=True, as_text=True)
    except IngestionError as error:      # not UTF-8, or lines that end with a carriage return only (D-1882)
        raise ScaffoldRefused(file_check_reason(error, test_lab_offered))
    try:
        # a row with more or fewer fields than the header is told in HOME's own words, with its line, by the same check (the reader's own text names no line and pads a short row)
        check_row_widths(file, table_id, file.name)
    except IngestionError as error:
        raise ScaffoldRefused(file_check_reason(error))
    try:
        df = read_text_table(file)
        return df.height, suggest_columns(df, null_values=null_values, strip=strip)
    except ScaffoldRefused:
        raise
    except Exception as error:      # what the file is not: the reader's words, one line
        raise ScaffoldRefused(f"the data file {file.name} cannot be read as a tab-separated table: {str(error).splitlines()[0] if str(error) else type(error).__name__}")


def check_readable(file: Path, table_id: Optional[str] = None, *, test_lab_offered: bool = False) -> None:
    """Raise `ScaffoldRefused` with HOME's own words when `file` cannot be the data of a table (not `.tsv` by name, not UTF-8, a row of another width, not readable as a table);
    return when it can. The one check of `read_tables`, run at once when a file is given, so that a refused file never stays in the list and blocks the files that come after it."""
    _read(file, table_id or sanitize_name(file.stem) or "table", test_lab_offered=test_lab_offered)


def read_tables(files: Sequence[Union[str, Path]], *, table_ids: Optional[Mapping[str, str]] = None, test_lab_offered: bool = False) -> List[TableInfo]:
    """Read each data file as text (all rows) and describe its columns, for the screen that asks the user which column is the id. `table_ids` maps a file path (as given) to a table id
    when the user named one. Two files that give the same table id are refused, never renamed behind the user's back."""
    given = {str(k): v for k, v in (table_ids or {}).items()}
    tables: List[TableInfo] = []
    seen: Dict[str, Path] = {}
    for item in files:
        file = Path(item)
        table_id = _table_id(file, given.get(str(item)))
        if table_id in seen:
            raise ScaffoldRefused(f"the files {seen[table_id].name} and {file.name} both give the table id '{table_id}': give one of them another table id")
        seen[table_id] = file
        tables.append(read_file(file, table_id, test_lab_offered=test_lab_offered))
    return tables


def read_file(file: Union[str, Path], table_id: Optional[str] = None, *, test_lab_offered: bool = False) -> TableInfo:
    """One data file read and described, with NO rule about its table id (`table_id`, else the file name as a key, which may be empty, equal to another file's or
    `metadata_schema`). For the screen: every file the user gave is shown, a problem with the ids is said where she can correct it, and `scaffold_tables` refuses it at Create."""
    file = Path(file)
    table_id = table_id if table_id is not None else sanitize_name(file.stem)
    rows, suggested = _read(file, table_id or "table", test_lab_offered=test_lab_offered)
    columns = tuple(ColumnInfo(c.header, c.key, c.type, c.reason, c.values, c.missing, c.all_different, often_an_id(c.header), c.different_where_present) for c in suggested)
    return TableInfo(table_id, file, rows, columns)


def column_note(column: ColumnInfo, rows: int) -> str:
    """What the screen says about a column beside its proposed type (why it is text, whether every row is different, whether the name often holds an id, how many are missing).
    A file with no row says nothing about its values. PROVISIONAL words."""
    parts = [column.reason, "every row has its own value" if rows and column.all_different else "", "the name often holds an id" if column.often_an_id else ""]
    if not column.different_where_present:
        return " ".join(x for x in (*parts, f"{column.missing} missing" if column.missing else "") if x)
    # this note is read as a reason not to choose the column, so each part is a sentence of its own
    count = "1 value is" if column.missing == 1 else f"{column.missing} values are"
    parts.append(f"{count} missing, so this column cannot identify every row")
    return " ".join(f"{x[0].upper()}{x[1:].rstrip('.')}." for x in parts if x)


# -- the draft

def scaffold(recipe_id: str, tables: Sequence[TableChoice], joins: Sequence[JoinChoice], out_dir: Union[str, Path], *, label: Optional[str] = None,
             metadata: Optional[str] = None, join_id: Optional[str] = None) -> ScaffoldResult:
    """Write the draft recipe `<out_dir>/<recipe_id>.yaml` and its example-data file `<recipe_id>.data.yaml` from the user's choices.

    `tables` in the order the user gives them (the first is the base of the join); `metadata` is the table id of the file that is the metadata, if one is (it is put last and joined
    left); `joins` has exactly one `JoinChoice` for each table but the first. `join_id` names the joined table (default `<recipe_id>_joint`). Everything is checked before the first
    byte is written; a file that is already there is never overwritten. The draft has no plot yet."""
    out = Path(os.path.normpath(Path(out_dir).absolute()))
    if not isinstance(recipe_id, str) or not RECIPE_ID_FORM.match(recipe_id):
        raise ScaffoldRefused(f"{recipe_id!r} is not the form of a recipe id (letters, digits, underscore, hyphen; it is also the file name)")
    recipe_file = out / f"{recipe_id}.yaml"
    listing = example_data_file_of(recipe_file)
    for existing in (recipe_file, listing):
        if existing.exists():
            raise ScaffoldRefused(f"{existing.name} is already in {out}: a draft never replaces a file")
    if not tables:
        raise ScaffoldRefused("no data file was given")

    # the tables: their ids, their data, their columns
    infos: Dict[str, Tuple[TableChoice, Path, List[ColumnSuggestion]]] = {}
    for choice in tables:
        file = Path(os.path.normpath(Path(choice.file).absolute()))
        table_id = _table_id(file, choice.table_id)
        if table_id in infos:
            raise ScaffoldRefused(f"the files {infos[table_id][1].name} and {file.name} both give the table id '{table_id}': give one of them another table id")
        _, columns = _read(file, table_id, choice.null_values, choice.strip)
        infos[table_id] = (choice, file, columns)
    if metadata is not None and metadata not in infos:
        raise ScaffoldRefused(f"the metadata is said to be the table '{metadata}', and no table has that id (the tables: {', '.join(infos)})")
    if metadata is not None and len(infos) < 2:
        raise ScaffoldRefused("a metadata table needs at least one other table: with one file, it is a data table")
    order = [t for t in infos if t != metadata] + ([metadata] if metadata is not None else [])
    recipe_id_of = {t: (METADATA_SCHEMA if t == metadata else t) for t in order}

    def header_in(table: str, header: str) -> ColumnSuggestion:
        for c in infos[table][2]:
            if c.header == header:
                return c
        raise ScaffoldRefused(f"the table '{table}' has no column '{header}' (its columns: {', '.join(c.header for c in infos[table][2])})")

    # the joins: one for each table after the first, in the order of the tables
    by_table: Dict[str, JoinChoice] = {}
    for join in joins:
        if join.table not in infos:
            raise ScaffoldRefused(f"a join names the table '{join.table}', and no table has that id (the tables: {', '.join(infos)})")
        if join.table in by_table:
            raise ScaffoldRefused(f"the table '{join.table}' has two join choices: a table is joined once")
        by_table[join.table] = join
    base = order[0]
    if base in by_table:
        raise ScaffoldRefused(f"the table '{base}' is the first table, the one the others are joined onto: it has no join key")
    missing = [t for t in order[1:] if t not in by_table]
    if missing:
        raise ScaffoldRefused(f"the join key of {', '.join(repr(t) for t in missing)} is not chosen: say which column of an earlier table and which column of the table match (the scaffold never assumes one)")
    keys: Dict[str, set] = {t: set() for t in infos}      # the headers that are a join key: they start as text, like the id
    steps: List[dict] = []
    for position, table in enumerate(order[1:], start=1):
        join = by_table[table]
        if join.with_table not in order[:position]:
            raise ScaffoldRefused(f"the table '{table}' is joined with '{join.with_table}', which is not one of the tables before it ({', '.join(order[:position])})")
        left, right = header_in(join.with_table, join.left_column), header_in(table, join.right_column)
        keys[join.with_table].add(left.header)
        keys[table].add(right.header)
        if table == metadata:
            if join.how not in (None, METADATA_JOIN):
                raise ScaffoldRefused(f"the metadata is joined with a left join (the format allows no other, J16); '{join.how}' was asked")
            how = METADATA_JOIN
        else:
            if join.how not in JOIN_KINDS:
                raise ScaffoldRefused(f"the table '{table}' needs the kind of join chosen: one of {', '.join(JOIN_KINDS)} (it changes how many rows the joined table has); {join.how!r} was given")
            how = join.how
        step: Dict[str, object] = {"action": action_names.JOIN, "right_ingredient": recipe_id_of[table], "how": how, "maintain_order": MAINTAIN_ORDER}
        if left.key == right.key:
            step["on"] = [left.key]
        else:
            step["left_on"], step["right_on"] = [left.key], [right.key]
        steps.append(step)

    # the schemas
    schemas: Dict[str, dict] = {}
    notes: List[str] = []
    for table in order:
        choice, file, columns = infos[table]
        schemas[table] = _build_schema(table, choice, columns, keys[table], label="Metadata" if table == metadata else table.replace("_", " ").capitalize(),
                                       recipe_table_id=recipe_id_of[table], notes=notes)
    if metadata is not None:
        notes.append(f"The table '{metadata}' is the metadata: the recipe calls it '{METADATA_SCHEMA}', and it is joined with a left join (the format asks for that).")

    # the recipe, written by the one writer of recipe text
    data_schemas = {recipe_id_of[t]: schemas[t] for t in order if t != metadata}
    joined = None
    if steps:
        joined = {join_id or f"{recipe_id}_joint": minimal_join([recipe_id_of[t] for t in order], steps)}
    recipe = minimal_recipe(recipe_id, label=label, schemas=data_schemas, joins=joined, plots={})
    if metadata is not None:
        recipe = _with_metadata(recipe, schemas[metadata])
    listed = {recipe_id_of[t]: _listed_path(infos[t][1], out) for t in order}
    write_recipe(recipe_file, recipe, data=listed)
    return ScaffoldResult(recipe_file, listing, recipe_id_of, tuple(notes))


def scaffold_tables(recipe_id: str, tables: Sequence[TableChoice], out_dir: Union[str, Path], *, label: Optional[str] = None) -> ScaffoldResult:
    """Write the draft recipe `<out_dir>/<recipe_id>.yaml` and its example-data file from the tables ONLY, no join (the step by step way, Eve 2026-12-23: the joins are added later in the
    open recipe with "New join"). Each `TableChoice.kind` says where the table goes (D-1404): a data table in `data_schemas`; additional data (a look-up table) in
    `additional_datasets_schemas`, with no id column and no `completion` (E07); the metadata as `metadata_schema` (one at most; its id is `metadata_schema`, whatever the file is
    called). A recipe of source tables alone is valid; a metadata that no join lists is a problem BLUEPRINT shows and HOME's gate refuses (S11) until its join is added. Everything is
    checked before the first byte is written; a file that is already there is never overwritten. The draft has no plot yet."""
    out = Path(os.path.normpath(Path(out_dir).absolute()))
    if not isinstance(recipe_id, str) or not RECIPE_ID_FORM.match(recipe_id):
        raise ScaffoldRefused(f"{recipe_id!r} is not the form of a recipe id (letters, digits, underscore, hyphen; it is also the file name)")
    recipe_file = out / f"{recipe_id}.yaml"
    listing = example_data_file_of(recipe_file)
    for existing in (recipe_file, listing):
        if existing.exists():
            raise ScaffoldRefused(f"{existing.name} is already in {out}: a draft never replaces a file")
    if not tables:
        raise ScaffoldRefused("no data file was given")
    seen: Dict[str, Path] = {}
    parts: List[Tuple[str, str, TableChoice, Path, List[ColumnSuggestion]]] = []      # (kind, table id, choice, file, columns)
    for choice in tables:
        if choice.kind not in TABLE_KINDS:
            raise ScaffoldRefused(f"'{choice.kind}' is not a kind of table (the kinds: {', '.join(TABLE_KINDS)})")
        file = Path(os.path.normpath(Path(choice.file).absolute()))
        table_id = METADATA_SCHEMA if choice.kind == KIND_METADATA else _table_id(file, choice.table_id)
        if table_id in seen:
            what = "two files are the metadata: a recipe has only one metadata table" if table_id == METADATA_SCHEMA else \
                f"the files {seen[table_id].name} and {file.name} both give the table id '{table_id}': give one of them another table id"
            raise ScaffoldRefused(what[0].upper() + what[1:])
        seen[table_id] = file
        if choice.kind == KIND_ADDITIONAL:
            choice = replace(choice, id_column=None)      # a look-up table takes no part in the completion of the ids: no id column (E07)
        _, columns = _read(file, table_id, choice.null_values, choice.strip)
        parts.append((choice.kind, table_id, choice, file, columns))
    notes: List[str] = []
    schemas: Dict[str, Dict[str, dict]] = {KIND_DATA: {}, KIND_ADDITIONAL: {}, KIND_METADATA: {}}
    for kind, table_id, choice, _file, columns in parts:
        label_of = "Metadata" if kind == KIND_METADATA else table_id.replace("_", " ").capitalize()
        table_notes: List[str] = []
        schemas[kind][table_id] = _build_schema(table_id, choice, columns, set(), label=label_of, recipe_table_id=table_id, notes=table_notes)
        if kind == KIND_ADDITIONAL:
            table_notes = [n for n in table_notes if "has no id column" not in n]
            table_notes.append(f"Table '{table_id}' is additional data (a look-up): it takes no part in the completion of the ids, so it declares no id column.")
        if kind == KIND_METADATA:
            table_notes.append(f"The table is the metadata: the recipe calls it '{METADATA_SCHEMA}'. Its join comes next.")
        notes.extend(table_notes)
    recipe = minimal_recipe(recipe_id, label=label, schemas=schemas[KIND_DATA], joins=None, plots={})
    placed: dict = {}
    for key, value in recipe.items():      # the order of the format's sections: data, metadata, additional data (the order "Add a table" keeps)
        placed[key] = value
        if key == "data_schemas":
            if schemas[KIND_METADATA]:
                placed[METADATA_SCHEMA] = next(iter(schemas[KIND_METADATA].values()))
            if schemas[KIND_ADDITIONAL]:
                placed["additional_datasets_schemas"] = schemas[KIND_ADDITIONAL]
    listed = {table_id: _listed_path(file, out) for _kind, table_id, _choice, file, _columns in parts}
    write_recipe(recipe_file, placed, data=listed)
    return ScaffoldResult(recipe_file, listing, {table_id: table_id for _k, table_id, *_ in parts}, tuple(notes))


def _build_schema(table: str, choice: TableChoice, columns: Sequence[ColumnSuggestion], key_headers: set, *, label: str, recipe_table_id: str, notes: List[str]) -> dict:
    """The schema of one table from the user's choices (the one place that makes it: a new recipe and a table added to an open recipe both come here). The id column and the join key
    columns start as text; a type the user changed is kept as written; `notes` get what a rule of the format decided."""
    allowed_types = set(text_dtype_names())
    by_header = {c.header: c for c in columns}
    if choice.id_column is not None and choice.id_column not in by_header:
        raise ScaffoldRefused(f"the id column '{choice.id_column}' is not a column of the table '{table}' (its columns: {', '.join(by_header)})")
    for header, type_name in choice.types.items():
        if header not in by_header:
            raise ScaffoldRefused(f"a type was given for '{header}', which is not a column of the table '{table}'")
        if type_name not in allowed_types:
            raise ScaffoldRefused(f"'{type_name}' is not a type a text file can hold (the types: {', '.join(sorted(allowed_types))})")
    fields: Dict[str, dict] = {}
    for c in columns:
        as_text = c.header == choice.id_column or c.header in key_headers
        type_name = choice.types.get(c.header, TEXT_TYPE if as_text else c.type)
        fields[c.key] = {**c.field(), "type": type_name}      # the label and the exact header are the suggestion's (one place, `utils.field_suggest`)
        if type_name != c.type:
            fields[c.key].pop("format", None)      # the proposed format belongs to the proposed type only
        if type_name in FORMAT_EXAMPLES and "format" not in fields[c.key]:
            first, second = FORMAT_EXAMPLES[type_name]
            notes.append(f"Table '{table}', column '{c.header}': write its format (how the {type_name} is written, for example {first} or {second}); the app does not guess it.")
        if type_name == "Decimal":
            notes.append(f"Table '{table}', column '{c.header}': write its scale (the number of digits after the point, for example 2); the app does not choose it.")
        if c.header in choice.types:
            notes.append(f"Table '{table}', column '{c.header}': the type is {type_name}, as you changed it (the rule proposed {c.type}).")
        elif as_text and c.type != TEXT_TYPE:
            role = "the id" if c.header == choice.id_column else "a join key"
            notes.append(f"Table '{table}', column '{c.header}' is {role}: it starts as text ({TEXT_TYPE}), not {c.type}, so that no zero or sign is lost (an id is text).")
        elif c.reason:
            notes.append(f"Table '{table}', column '{c.header}' is text: {c.reason}.")
    id_key = by_header[choice.id_column].key if choice.id_column is not None else None
    schema = minimal_schema(fields, label=label, entity_key=id_key, null_values=choice.null_values, strip=choice.strip, table_id=recipe_table_id)
    if choice.id_column is None:
        notes.append(f"Table '{table}' has no id column (you said so): it takes no part in the completion of the ids.")
    return schema


def table_schema(choice: TableChoice, kind: str = KIND_DATA) -> Tuple[str, dict, Tuple[str, ...]]:
    """The schema of ONE table from one data file, for a table added to an open recipe: `(table id, schema, notes)`. The file is read as text and checked as for a new recipe
    (UTF-8, the whole file); nothing is written. `kind` (D-1404): a data table; additional data (a look-up: it takes no part in the completion of the ids, so it declares no id
    column and gets no `completion` block, E07); the metadata (its id is `metadata_schema`, whatever the file is called). Raises `ScaffoldRefused`."""
    if kind not in TABLE_KINDS:
        raise ScaffoldRefused(f"'{kind}' is not a kind of table (the kinds: {', '.join(TABLE_KINDS)})")
    file = Path(os.path.normpath(Path(choice.file).absolute()))
    table_id = METADATA_SCHEMA if kind == KIND_METADATA else _table_id(file, choice.table_id)
    _, columns = _read(file, table_id, choice.null_values, choice.strip)
    notes: List[str] = []
    if kind == KIND_ADDITIONAL:
        choice = replace(choice, id_column=None)
    label = "Metadata" if kind == KIND_METADATA else table_id.replace("_", " ").capitalize()
    schema = _build_schema(table_id, choice, columns, set(), label=label, recipe_table_id=table_id, notes=notes)
    if kind == KIND_ADDITIONAL:
        notes = [n for n in notes if "has no id column" not in n]
        notes.append(f"Table '{table_id}' is additional data (a look-up): it takes no part in the completion of the ids, so it declares no id column.")
    if kind == KIND_METADATA:
        notes.append(f"The table is the metadata: the recipe calls it '{METADATA_SCHEMA}'. It must be joined with a left join from a data table in tier 1, and the recipe needs another table.")
    return table_id, schema, tuple(notes)


def _with_metadata(recipe: dict, schema: dict) -> dict:
    """The recipe with the metadata table after the data tables (the order of the format's sections)."""
    out: dict = {}
    for key, value in recipe.items():
        out[key] = value
        if key == "data_schemas":
            out[METADATA_SCHEMA] = schema
    return out


def _listed_path(file: Path, recipe_folder: Path) -> str:
    """The path the example-data file names a data file by: relative to the recipe's own folder (D-1148; it may go up with `..`), the full path when there is no relative one (another drive)."""
    try:
        return os.path.relpath(file, recipe_folder)
    except ValueError:
        return str(file)
