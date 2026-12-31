# engine: python-polars (counts the rows a prepared "has a value" step would remove from the table of a place)
"""Which column of a line about rows not drawn may be offered as a prepared step "has a value" (D-1854, slice D). No Shiny.

A column is offered only when the step removes, from the table of the place, no row that the line does not count. The rows are found with the condition of the step itself (`filter_condition`).
The condition is "has a value" for empty values, and for a figure refused for values an axis has no place for (D-1859) a condition on the values, which keeps the empty ones.
Two empty columns are two offers, one step each. Where nothing is offered it says why.
Offering says nothing about the figure after the step: it is calculated again, and can look different.

# @deps
# provides: function:removable_columns, function:step_condition, function:removed_by
# consumes: libs/utils/src/utils/filter_values.py (filter_condition, HAS_VALUE), app/shared/plot_rows_line.py (Line)
# consumed_by: app/handlers/plot_rows_handlers.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

from typing import Optional

import polars as pl

from utils.filter_values import HAS_VALUE, FilterValueError, filter_condition
from utils.missing_values import keep_missing


def step_condition(line, column: str, drawn_from: pl.DataFrame) -> Optional[tuple]:
    """The condition (operator, value, ends) of the step for `column`, which keeps the rows without a value: "has a value" removes the empty ones; for a figure refused for
    values an axis has no place for (`line.keep`), the first condition that removes exactly the rows of the line. None when none does."""
    if not line.keep:
        return HAS_VALUE, None, "both"
    for op, value, closed in line.keep:
        value = list(value) if isinstance(value, tuple) else value      # a step is written with a list
        removed = drawn_from.select(removed_by(column, op, value, closed, drawn_from.schema[column]).arg_true()).to_series().to_list()
        if set(removed) == set(line.rows):
            return op, value, closed
    return None


def removed_by(column: str, op: str, value, closed: str, dtype) -> pl.Expr:
    """True on the rows the step removes. A condition on values keeps the rows with no value: they have a line and a step of their own."""
    condition = filter_condition(column, op, value, dtype, closed)
    return ~(condition if op == HAS_VALUE else keep_missing(condition, column, "keep")).fill_null(False)


def removable_columns(line, drawn_from: pl.DataFrame, place_table: pl.LazyFrame) -> tuple[tuple[str, ...], str]:
    """(the columns of `line.can_remove` that may be offered, "") or ((), why none: `line.no_removal`, "more" or "unknown"). `drawn_from`: the table the figure was drawn from (`line.rows` are positions in it, after the filters of the plot).
    `place_table`: the table at the place that would hold the step. A column is offered when every row of the figure's table that the step would remove is one of the line's rows,
    and the step removes as many rows from the place's table: none that a filter of the plot keeps out of the figure."""
    if not line.can_remove:
        return (), line.no_removal
    schema = place_table.collect_schema()
    offered, why = [], "unknown"
    for column in line.can_remove:
        if column not in drawn_from.columns or column not in schema.names():
            continue
        try:
            chosen = step_condition(line, column, drawn_from)
        except FilterValueError:      # a column that no filter can compare (a true/false column on an axis)
            why = "axis"
            continue
        if chosen is None:
            why = "more"
            continue
        removed = removed_by(column, *chosen, schema[column])
        positions = drawn_from.select(removed.arg_true()).to_series().to_list()
        at_place = place_table.filter(removed).select(pl.len()).collect().item()
        if not set(positions) <= set(line.rows) or at_place > len(positions):      # rows the line does not count, in the figure's table or outside a filter of the plot
            why = "more"
        elif positions and at_place == len(positions):
            offered.append(column)
    return tuple(offered), "" if offered else why
