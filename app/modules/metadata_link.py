# engine: python-polars (the values at the join as a LazyFrame; Polars errors caught)
"""Does an uploaded metadata file match the data it is joined to, where the data tables name no id column? (D-1912, D-1911)

What the HOME user needs: where a data table names its id column, a metadata update is judged by the set of ids (`app/modules/metadata_update.py`). Where it names none,
a metadata file of another study would be joined without a word and show up later as empty groups. So the file is compared on the LINKING column: the key of the join that
brings the metadata in (`on`, or `left_on` and `right_on`; several columns: all together). The data values are those AT THE JOIN: the table after its own tier 1 and the steps
of the join written before the metadata join, built by the same parts as the app's build (`app/shared/build.py`). The metadata values are those of the file after its own
tier 1, without the lines the completion of the ids adds. Both are compared as the id check compares ids (`utils.id_completion.key_values`: as text, a missing or blank value
is not a value). Each data table has its own result. When it cannot be made (no data file yet, a step that fails, a join without a key) the reason is given instead: the
caller refuses nothing for it. Nothing is written.

Cost: the tables at the join are built only for a recipe that has such a table; a recipe whose data tables name their ids reads nothing here.

# @deps
# provides: class:LinkCheck, function:link_checks, function:words, function:refusal
# consumes: app/shared/build.py (read_plain, ingredient_parts, join_parts, schemas_of, SourceFile), app/shared/engines.py (data_entry), app/modules/orchestrator.py (locator, recipe_file, read_memo, NoDataFile, NoSessionFile), libs/utils/src/utils/id_completion.py (key_values, declared_id_columns, shown_ids, METADATA_ID), libs/utils/src/utils/join_keys.py (key_columns, join_key_problem), libs/utils/src/utils/recipe_tiers.py (join_from), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe)
# consumed_by: app/modules/data_import_check.py, app/tests/test_metadata_link.py
# doc: .claude/knowledge/decision_ledger.md (D-1877, D-1878, D-1911, D-1912)
# @end_deps
"""
from __future__ import annotations

import contextlib
import io
from dataclasses import dataclass
from typing import Any, Mapping

import polars as pl

from app.modules.orchestrator import NoDataFile, NoSessionFile
from app.shared.build import SourceFile, ingredient_parts, join_parts, read_plain, schemas_of
from app.shared.engines import data_entry
from utils import action_names, join_keys, recipe_tiers
from utils.errors import SPARMVET_Error
from utils.id_completion import METADATA_ID, declared_id_columns, key_values, shown_ids
from utils.table_keys import load_data_analysis_recipe

_NO_FILE = (NoDataFile, NoSessionFile)


@dataclass(frozen=True)
class LinkCheck:
    """One data table against the metadata: `columns` of the table at the join, `metadata_columns` they are joined on. `total` distinct values of the data, `found` of them
    are in the metadata, `missing` the others. `why` is not empty when the comparison could not be made (the numbers then mean nothing)."""
    table: str
    columns: tuple = ()
    metadata_columns: tuple = ()
    total: int = 0
    found: int = 0
    missing: tuple = ()
    why: str = ""

    @property
    def made(self) -> bool:
        return not self.why and self.total > 0


def _spell(value: tuple) -> str:
    return value[0] if len(value) == 1 else "(" + ", ".join(value) + ")"


def _what(check: LinkCheck) -> str:
    names = ", ".join(f"'{c}'" for c in check.columns)
    return f"values of {names}" if len(check.columns) == 1 else f"combinations of values of {names}"


def words(check: LinkCheck) -> str:
    """The one line of a comparison (PROVISIONAL words)."""
    if check.why:
        return f"The values of the table '{check.table}' could not be compared with the metadata: {check.why}"
    if not check.total:
        return f"The values of the table '{check.table}' could not be compared with the metadata: it holds no value in the linking column."
    line = f"{check.found} of {check.total} {_what(check)} in '{check.table}' are in the metadata."
    return line if not check.missing else f"{line} Not in the metadata: {shown_ids(check.missing)}."


def refusal(name: str, checks: list) -> tuple[str, str]:
    """(the problem, the way out) of a metadata file that no value of the data matches (PROVISIONAL words)."""
    parts = [f"none of the {c.total} {_what(c)} in '{c.table}' is in its column(s) {', '.join(repr(m) for m in c.metadata_columns)} "
             f"(for example {shown_ids(c.missing, 3)})" for c in checks]
    columns = sorted({m for c in checks for m in c.metadata_columns})
    return (f"The metadata file '{name}' matches nothing in the data: " + "; ".join(parts) + ".",
            f"Upload the metadata of this data: its column(s) {', '.join(repr(c) for c in columns)} must hold the values of the data, spelled the same way. "
            "The metadata in use stays.")


def _metadata_join(steps: list) -> int | None:
    """The position of the first step that joins the metadata in, or None."""
    return next((n for n, step in enumerate(steps) if isinstance(step, dict) and step.get("right_ingredient") == METADATA_ID
                 and step.get("action") in join_keys.JOIN_ACTIONS), None)


def link_checks(orchestrator: Any, recipe_id: str, uploads: Mapping[str, SourceFile]) -> list[LinkCheck]:
    """The comparisons an upload calls for. `uploads` ({table: file}) are the files of this Apply: they are read in place of the files the view reads now, so that files
    accepted together are judged together. A comparison is made for every joined table whose base data table names no id column and joins the metadata, when the metadata or
    a table it needs is among the uploads. Empty when there is none, or when there is no metadata file at all (and none is uploaded)."""
    recipe = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id)).raw
    schemas = schemas_of(recipe)
    if METADATA_ID not in schemas:
        return []
    data = recipe.get("data_schemas") or {}
    view = orchestrator.locator(recipe_id)

    def locate(table: str, schema: dict) -> SourceFile:
        return uploads.get(table) or view(table, schema)

    found: list[LinkCheck] = []
    for join_id, spec in (recipe.get("joins") or {}).items():
        names = recipe_tiers.join_from(spec)
        if not names or names[0] not in data or declared_id_columns(data[names[0]]) or METADATA_ID not in names:
            continue
        base = names[0]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                check = _compare(orchestrator, recipe_id, recipe, schemas, join_id, spec, names, uploads, locate)
        except (SPARMVET_Error, pl.exceptions.PolarsError, OSError, ValueError) as exc:      # a read or a step that fails: the plain reason, and nothing is refused for it
            check = LinkCheck(base, why=str(exc).strip())
        if check is not None and check not in found:
            found.append(check)
    return found


def _compare(orchestrator, recipe_id, recipe, schemas, join_id, spec, names, uploads, locate) -> LinkCheck | None:
    base, memo = names[0], orchestrator.read_memo
    engine = data_entry(recipe, spec, "tier1", where=f"the joined table '{join_id}'")
    steps = engine.wrangler.tier_steps(spec, "tier1")
    position = _metadata_join(steps)
    if position is None:
        return LinkCheck(base, why=f"the joined table '{join_id}' has no join with the metadata.")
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
    return LinkCheck(base, tuple(left_keys), tuple(right_keys), len(values), len(values) - len(missing), missing)
