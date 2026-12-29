# engine: python-polars (counts the key values of two Polars tables)
"""How many ids match while a join is designed (BLUEPRINT-JOIN-ID-COUNT, D-1791): the values of the key of the left table (the table before the step) that the right table holds, and the
reverse, counted on the example data of the draft as the join sees them. Pure: two lazy tables and the key columns in, numbers and plain lines (at most four) out. It chooses no key and no
kind of join.

Rules of the count: each value (with several columns, each combination) is counted once; a row with a missing value in a key column matches nothing and is counted apart, unless the step
has `nulls_equal`, where a missing value is a value like the others; keys of different types are not counted (the build refuses such a join, J09). A value that a table holds only on lines
that the completion of the ids added (`markers`: its yes/no columns) is said, because the value is not in the original table. When a step before the join removed, renamed or retyped such a column
(`markers` None) the lines say that this cannot be told; an overwrite of the column's values (same name, still yes/no) is not seen. All words are PROVISIONAL.

# @deps
# provides: function:count_keys, function:count_lines, function:too_large_line, class:KeyCounts
# consumes: libs/utils/src/utils/join_keys.py (join_key_problem), libs/utils/src/utils/entity_words.py
# consumed_by: app/blueprint/screen_model.py, app/tests/test_blueprint_join_ids.py
# doc: .claude/design/spaces/BLUEPRINT.md, .claude/knowledge/decision_ledger.md (D-1791)
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence

import polars as pl

from utils import join_keys
from utils.entity_words import EntityWords

_ADDED = "__added__"
ENGINE_ERROR = pl.exceptions.PolarsError      # what a count over a table that fails when computed raises


@dataclass(frozen=True)
class Side:
    """One table of the join: `values` distinct key values, `found` of them in the other table, `added` of the found ones that the OTHER table holds only on added lines (None:
    cannot be told, the column that marks them is gone from the other table), `missing` rows with a missing value in a key column."""
    values: int
    found: int
    added: Optional[int]
    missing: int


@dataclass(frozen=True)
class KeyCounts:
    left: Side
    right: Side


def key_problem(left: pl.LazyFrame, right: pl.LazyFrame, left_keys: Sequence[str], right_keys: Sequence[str], right_name: str) -> str:
    """Why the two tables cannot be counted on these keys, as one line; "" when they can."""
    left_schema, right_schema = dict(left.collect_schema()), dict(right.collect_schema())
    problem = join_keys.join_key_problem(left_schema, right_schema, left_keys, right_keys, empty_is_problem=True)
    if problem is None:
        return ""
    if problem["kind"] == "length":
        return "Not counted: the two lists of key columns differ in length."
    if problem["kind"] == "missing":
        gone = [f"{c!r} is not a column of this table" for c in problem["missing_left"]]
        gone += [f"{c!r} is not a column of {right_name}" for c in problem["missing_right"]]
        return "Not counted: " + "; ".join(gone) + "."
    pairs = [f"{p['left_column']} is {p['left_type']} in this table and {p['right_column']} is {p['right_type']} in {right_name}" for p in problem["differing"]]
    return "Not counted: the key types differ (J09): " + "; ".join(pairs) + "."


def _values(lf: pl.LazyFrame, keys: Sequence[str], markers: Sequence[str], nulls_equal: bool):
    """(one row for each key value, with `_ADDED` True when every line of it is an added line; the rows with a missing key)."""
    names = [f"__k{i}" for i in range(len(keys))]
    schema = lf.collect_schema()
    flags = [pl.col(m).fill_null(False) for m in markers if schema.get(m) == pl.Boolean]
    frame = lf.select([pl.col(k).alias(n) for k, n in zip(keys, names)] + [(pl.any_horizontal(flags) if flags else pl.lit(False)).alias(_ADDED)]).collect()
    missing = 0
    if not nulls_equal:
        lacking = pl.any_horizontal([pl.col(n).is_null() for n in names])
        missing = frame.filter(lacking).height
        frame = frame.filter(~lacking)
    return frame.group_by(names, maintain_order=True).agg(pl.col(_ADDED).all()), missing


def count_keys(left: pl.LazyFrame, right: pl.LazyFrame, left_keys: Sequence[str], right_keys: Sequence[str], *, nulls_equal: bool = False,
               left_markers: Optional[Sequence[str]] = (), right_markers: Optional[Sequence[str]] = ()) -> KeyCounts:
    """The counts of a join on these keys (`key_problem` must be "" first)."""
    lv, l_missing = _values(left, left_keys, left_markers or (), nulls_equal)
    rv, r_missing = _values(right, right_keys, right_markers or (), nulls_equal)
    names = [c for c in lv.columns if c != _ADDED]

    def side(mine: pl.DataFrame, other: pl.DataFrame, missing: int, known: bool) -> Side:
        found = mine.select(names).join(other, on=names, how="inner", nulls_equal=nulls_equal)
        added = int(found[_ADDED].sum()) if known else None
        return Side(mine.height, found.height, 0 if not found.height else added, missing)

    return KeyCounts(side(lv, rv, l_missing, right_markers is not None), side(rv, lv, r_missing, left_markers is not None))


def count_lines(counts: KeyCounts, left_keys: Sequence[str], right_name: str, entity: EntityWords, is_entity_key: bool, *, nulls_equal: bool = False) -> list[str]:
    """The plain lines of the form. `is_entity_key`: the key is the entity id, so the recipe's entity word names the values."""
    if is_entity_key:
        what = entity.plural[:1].upper() + entity.plural[1:]
    else:
        what = f"Different values of {left_keys[0]}" if len(left_keys) == 1 else f"Different combinations of {', '.join(left_keys)}"
    here = "this table"
    pairs = ((counts.left, here, right_name), (counts.right, right_name, here))
    lines = [f"{what} in {mine}, also found in {other}: {side.found} of {side.values}." for side, mine, other in pairs]
    lines[0] += " (Example data, each value once.)"
    only = [f"{side.added} in {other}" for side, _mine, other in pairs if side.added]
    unknown = [other for side, _mine, other in pairs if side.added is None]
    said = []
    if only:
        said.append(f"Of those found, only on lines the app added for {entity.plural} missing in an original table: {', '.join(only)}.")
    if unknown:
        said.append(f"The app cannot tell how many of those found in {' and in '.join(unknown)} are only on lines it added for {entity.plural} missing in an original table: "
                    "a step before the join removed or changed the column that marks those lines.")
    if said:
        lines.append(" ".join(said))
    if nulls_equal:
        lines.append("This step lets a missing value match a missing value (nulls_equal), so a missing value is counted as a value.")
    elif counts.left.missing or counts.right.missing:
        lines.append(f"Lines with no value in the key, which match nothing: {counts.left.missing} in {here}, {counts.right.missing} in {right_name}.")
    return lines


def too_large_line(rows: int, limit: int) -> str:
    """The one line in place of the counts when the data files of the tables hold more than `limit` rows."""
    return f"The ids are not counted for tables of this size: the data files of the tables of this step hold {rows:,} rows (counted up to {limit:,})."
