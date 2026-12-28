# engine: python-polars (the values at the join as a LazyFrame; Polars errors caught)
"""Does an uploaded metadata file match the data it is joined to, where the data tables name no id column? (D-1912, D-1911)

What the HOME user needs: where a data table names its id column, a metadata update is judged by the set of ids (`app/modules/metadata_update.py`). Where it names none,
a metadata file of another study would be joined without a word and show up later as empty groups. So the file is compared on the LINKING column: the key of the join that
brings the metadata in (`on`, or `left_on` and `right_on`; several columns: all together). EVERY step of every join that brings the metadata in is compared. The data values are those
AT THAT STEP: the table after its own tier 1 and the steps of the join written before it, built by the same parts as the app's build (`app/shared/build.py`), without the
lines the completion of the ids adds to the first table. The metadata values are those of the file after its own tier 1. Both are compared as the id check compares ids
(`utils.id_completion.key_values`: as text, a missing or blank value is not a value). Where a recipe has a table that names no id column, the joins of its tables that do
name one are compared too, so that the caller can tell a file that matches nothing at all from one that matches some table. When a comparison cannot be made (no data file
yet, a step that fails, a join without a key) the plain reason is given instead, with no plan of the engine and no folder of the computer: the caller refuses nothing for
it. Nothing is written.

Cost: the tables at the join are built only for a recipe that has a table with no id column; a recipe whose data tables name their ids reads nothing here.

# @deps
# provides: class:LinkCheck, function:link_checks, function:words, function:refusal
# consumes: app/shared/build.py (read_plain, ingredient_parts, join_parts, schemas_of, SourceFile), app/shared/engines.py (data_entry), app/shared/failure_kind.py (of_the_machine), libs/utils/src/utils/build_failure.py (short_engine_text), app/modules/orchestrator.py (locator, recipe_file, read_memo, NoDataFile, NoSessionFile, StoredFileMissing), libs/utils/src/utils/id_completion.py (key_values, declared_id_columns, participant_of, shown_ids, METADATA_ID), libs/utils/src/utils/join_keys.py (key_columns, join_key_problem), libs/utils/src/utils/recipe_tiers.py (join_from), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe)
# consumed_by: app/modules/data_import_check.py, app/tests/test_metadata_link.py
# doc: .claude/knowledge/decision_ledger.md (D-1877, D-1878, D-1911, D-1912)
# @end_deps
"""
from __future__ import annotations

import contextlib
import io
import re
from dataclasses import dataclass, replace
from typing import Any, Mapping

import polars as pl

from app.modules.orchestrator import NoDataFile, NoSessionFile, StoredFileMissing
from app.shared.build import SourceFile, ingredient_parts, join_parts, read_plain, schemas_of
from app.shared.engines import data_entry
from app.shared.failure_kind import of_the_machine
from utils import action_names, join_keys, recipe_tiers
from utils.build_failure import short_engine_text
from utils.errors import SPARMVET_Error
from utils.id_completion import METADATA_ID, declared_id_columns, key_values, participant_of, shown_ids
from utils.table_keys import load_data_analysis_recipe

_NO_FILE = (NoDataFile, NoSessionFile)
_A_FOLDER = re.compile(r"(?:[A-Za-z]:)?(?:[\\/][^\\/'\"()\[\]\n:]+)+[\\/]")      # an absolute folder in a text: what stands before the file's name


@dataclass(frozen=True)
class LinkCheck:
    """One data table against the metadata, at one step that joins it: `columns` of the table at that step, `metadata_columns` they are joined on. `total` distinct values of the
    data, `found` of them are in the metadata, `missing` the others; `file_values` are those of the metadata file. `why` is not empty when the comparison could not be made
    (the numbers then mean nothing). `join` is the joined table, filled only where the table has more than one comparison. `has_ids` is True for a table that names an id
    column (its ids are judged by the rule of the ids; it is compared here only to know whether the file matches anything)."""
    table: str
    columns: tuple = ()
    metadata_columns: tuple = ()
    total: int = 0
    found: int = 0
    missing: tuple = ()
    why: str = ""
    file_values: tuple = ()
    join: str = ""
    has_ids: bool = False

    @property
    def made(self) -> bool:
        return not self.why and self.total > 0


def _spell(value: tuple) -> str:
    return value[0] if len(value) == 1 else "(" + ", ".join(value) + ")"


def _what(check: LinkCheck, one: bool = False) -> str:
    names = ", ".join(f"'{c}'" for c in check.columns)
    word = "value" if one else "values"
    return f"{word} of {names}" if len(check.columns) == 1 else f"combination{'' if one else 's'} of values of {names}"


def _place(check: LinkCheck) -> str:
    return f"'{check.table}' (joined table '{check.join}')" if check.join else f"'{check.table}'"


def _quoted(values: tuple) -> str:
    """A few values with quotes, so that a space at an end, a capital or a leading zero can be seen."""
    return shown_ids([f"'{v}'" for v in values], 3)


def words(check: LinkCheck) -> str:
    """The one line of a comparison (PROVISIONAL words)."""
    if check.why:
        return f"The values of the table {_place(check)} could not be compared with the metadata: {check.why}"
    if not check.total:
        return f"The values of the table {_place(check)} could not be compared with the metadata: it holds no value in the linking column."
    line = f"{check.found} of {check.total} {_what(check, one=check.total == 1)} in {_place(check)} {'is' if check.total == 1 else 'are'} in the metadata."
    return line if not check.missing else f"{line} Not in the metadata: {shown_ids(check.missing)}."


def refusal(name: str, checks: list) -> tuple[str, str]:
    """(the problem, the way out) of a metadata file that matches no value of the data that could be compared; a table that could not be compared is named with its
    reason (PROVISIONAL words)."""
    parts = []
    for c in [c for c in checks if c.made]:
        columns = ", ".join(repr(m) for m in c.metadata_columns)
        lead = (f"the only {_what(c, one=True)} in {_place(c)} is not in its column(s) {columns}" if c.total == 1
                else f"none of the {c.total} {_what(c)} in {_place(c)} is in its column(s) {columns}")
        theirs = f"in the file: {_quoted(c.file_values)}" if c.file_values else "the file holds no value there"
        parts.append(f"{lead} (in the data: {_quoted(c.missing)}; {theirs})")
    columns = sorted({m for c in checks if c.made for m in c.metadata_columns})
    others = [words(c) for c in checks if not c.made]
    matched = "matches nothing in the data that could be compared" if others else "matches nothing in the data"
    return (" ".join([f"The metadata file '{name}' {matched}: " + "; ".join(parts) + ".", *(o if o.endswith(".") else f"{o}." for o in others)]),
            f"Upload the metadata of this data: its column(s) {', '.join(repr(c) for c in columns)} must hold the values of the data, spelled the same way. "
            "The metadata in use stays.")


def _metadata_joins(steps: list) -> list[int]:
    """The positions of the steps that join the metadata in."""
    return [n for n, step in enumerate(steps) if isinstance(step, dict) and step.get("right_ingredient") == METADATA_ID and step.get("action") in join_keys.JOIN_ACTIONS]


def _plain_reason(exc: BaseException, files: list) -> str:
    """Why a comparison could not be made, in one line: the sentence of the error without the plan of the engine and without any folder of the computer the app runs on."""
    if isinstance(exc, StoredFileMissing):
        return "the copy of a data file of this session is no longer there."
    if of_the_machine(exc):
        return "a file could not be read, or the computer had too little memory or disk space."
    text = short_engine_text(exc)
    for file in files:
        text = text.replace(str(file.path), file.shown)
    return _A_FOLDER.sub("", text).strip()


def link_checks(orchestrator: Any, recipe_id: str, uploads: Mapping[str, SourceFile]) -> list[LinkCheck]:
    """The comparisons an upload calls for. `uploads` ({table: file}) are the files of this Apply: they are read in place of the files the view reads now, so that files
    accepted together are judged together. A comparison is made for every step of a joined table that joins the metadata, when the metadata or a table it needs is among the
    uploads. The joins whose first table names an id column are compared only beside those of a table that names none, and only for an upload of the metadata. Empty when no
    table without an id column is compared, or when there is no metadata file at all (and none is uploaded)."""
    recipe = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id)).raw
    schemas = schemas_of(recipe)
    if METADATA_ID not in schemas:
        return []
    data = recipe.get("data_schemas") or {}
    view = orchestrator.locator(recipe_id)
    used: list[SourceFile] = []

    def locate(table: str, schema: dict) -> SourceFile:
        file = uploads.get(table) or view(table, schema)
        used.append(file)
        return file

    joins = []
    for join_id, spec in (recipe.get("joins") or {}).items():
        names = recipe_tiers.join_from(spec)
        if names and names[0] in data and METADATA_ID in names:
            joins.append((join_id, spec, names, bool(declared_id_columns(data[names[0]]))))
    if all(has_ids for *_, has_ids in joins):
        return []

    found: list[LinkCheck] = []
    for join_id, spec, names, has_ids in sorted(joins, key=lambda j: j[3]):
        if has_ids and (METADATA_ID not in uploads or not found):
            continue
        base = names[0]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                engine = data_entry(recipe, spec, "tier1", where=f"the joined table '{join_id}'")
                steps = engine.wrangler.tier_steps(spec, "tier1")
            positions = _metadata_joins(steps)
        except (SPARMVET_Error, pl.exceptions.PolarsError, OSError, ValueError) as exc:
            found.append(LinkCheck(base, why=_plain_reason(exc, used), join=join_id, has_ids=has_ids))
            continue
        if not positions:
            found.append(LinkCheck(base, why=f"the joined table '{join_id}' has no join with the metadata.", join=join_id, has_ids=has_ids))
        for position in positions:
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    check = _compare(orchestrator, recipe_id, recipe, schemas, join_id, spec, names, steps, position, uploads, locate)
            except (SPARMVET_Error, pl.exceptions.PolarsError, OSError, ValueError) as exc:      # a read or a step that fails: the plain reason, and nothing is refused for it
                check = LinkCheck(base, why=_plain_reason(exc, used))
            if check is not None:
                check = replace(check, join=join_id, has_ids=has_ids)
                if all(replace(check, join=other.join) != other for other in found):
                    found.append(check)
    tables = [c.table for c in found]
    return [c if tables.count(c.table) > 1 else replace(c, join="") for c in found]


def _compare(orchestrator, recipe_id, recipe, schemas, join_id, spec, names, steps, position, uploads, locate) -> LinkCheck | None:
    base, memo = names[0], orchestrator.read_memo
    step = steps[position]
    needed = {base, *(s["right_ingredient"] for s in steps[:position] if isinstance(s, dict) and s.get("right_ingredient") in names)}
    if METADATA_ID not in uploads and not needed & set(uploads):
        return None
    left_keys, right_keys = join_keys.key_columns(step)
    if step.get("action") != action_names.JOIN or not left_keys or len(left_keys) != len(right_keys):
        return LinkCheck(base, why=f"the join of '{join_id}' with the metadata has no key.")
    schema = schemas[METADATA_ID]
    try:
        meta_file = locate(METADATA_ID, schema)
    except _NO_FILE:
        return None      # no metadata at all: there is nothing to compare, and the table waits for it
    meta_engine = data_entry(recipe, schema, "tier1", where="the metadata table")
    metadata = meta_engine.wrangler().run(read_plain(meta_file, METADATA_ID, schema, memo), meta_engine.wrangler.tier_steps(schema, "tier1"))
    ingredients = {}
    for table in [n for n in names if n in needed]:
        try:
            lf, table_engine, rules = ingredient_parts(table, schemas[table], recipe, locate, memo)
        except _NO_FILE:
            return LinkCheck(base, why=f"the table '{table}' has no data file yet. It is compared when the data file is uploaded.")
        completed = participant_of(recipe, table) if table == base else None
        if completed is not None:      # the lines the completion of the ids adds are not values of the data
            lf = lf.filter(~pl.col(completed.marker))
        ingredients[table] = table_engine.wrangler().run(lf, rules)
    left = ingredients[base]
    if position:
        parts = join_parts(recipe_id, recipe, join_id, {**spec, "from": [n for n in names if n in needed]}, ingredients, schemas)
        left = parts.new_assembler().assemble(parts.steps[:position])
    left_types, right_types = dict(left.collect_schema()), dict(metadata.collect_schema())
    if join_keys.join_key_problem(left_types, right_types, left_keys, right_keys):
        return LinkCheck(base, why=f"the key columns of the join of '{join_id}' are not there, or their types differ.")
    values = key_values(left, left_keys)
    other = key_values(metadata, right_keys)
    missing = tuple(sorted(_spell(v) for v in values - other))
    return LinkCheck(base, tuple(left_keys), tuple(right_keys), len(values), len(values) - len(missing), missing,
                     file_values=tuple(sorted(_spell(v) for v in other)))
