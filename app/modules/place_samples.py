# engine: python-polars (counts the different values of an id column of the tables handed in)
"""The samples line of the right panel of HOME in Audit mode: "samples: 42 before, 40 after" for the table shown (D-1650; refines D-0097 and D-1277; words PROVISIONAL).

Pure: no Shiny, no file. A SAMPLE is a different value of the entity id column of the table (the same count `audit_run.removed_ids` makes for the audit log and the export, D-0688, D-1335), never a
row count. `before` is the table of the place as the recipe builds it, `after` the table with the committed audit steps (None when no step changes the place: after equals before). A place whose table
has no entity id column of the recipe (for example an aggregated T2 that left it out) gets NO line: no number is made up. The line informs and blocks nothing.

Consumed by: app/handlers/audit_stack.py (the line), app/handlers/home_theater.py (the two tables). If deleted: the right panel loses the line.

# @deps
# provides: function:distinct_count, function:sample_counts, function:samples_line, function:samples_title, class:SampleCounts
# consumes: app/modules/audit_log_use.py (entity_id_columns), polars
# consumed_by: app/handlers/audit_stack.py, app/handlers/home_theater.py, app/modules/step_counts.py, app/tests/test_place_samples.py
# doc: .claude/design/spaces/HOME.md section 13
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence

import polars as pl

from utils.entity_words import EntityWords


@dataclass(frozen=True)
class SampleCounts:
    """`column`: the entity id column counted; `before`, `after`: the numbers of different samples."""
    column: str
    before: int
    after: int


def distinct_count(lazy: Any, column: str) -> int:
    """The different values of a column of a lazy table, empty values left out."""
    return int(lazy.select(pl.col(column).cast(pl.String).drop_nulls().n_unique()).collect().item())


def sample_counts(before: Any, after: Optional[Any], id_columns: Sequence[str]) -> Optional[SampleCounts]:
    """The samples before and after at a place, or None when there is nothing to count: the table before has none of the recipe's entity id columns, or the table after has lost the column
    (then the number after cannot be given and none is invented). `after` None means no step changes the place."""
    names = before.collect_schema().names()
    usable = [c for c in id_columns if c in names]
    if not usable:
        return None
    column = usable[0]
    count_before = distinct_count(before, column)
    if after is None:
        return SampleCounts(column, count_before, count_before)
    if column not in after.collect_schema().names():
        return None
    return SampleCounts(column, count_before, distinct_count(after, column))


def samples_line(counts: SampleCounts, entity: EntityWords) -> str:
    """The one line of the panel, in the recipe's word for what is counted (PROVISIONAL words)."""
    return f"{entity.plural}: {counts.before} before, {counts.after} after"


def samples_title(counts: SampleCounts, entity: EntityWords) -> str:
    """The tooltip of the line: which column is counted (PROVISIONAL words)."""
    return f"different values of {counts.column}, the first {entity.noun} id column of this table"
