# engine: python-polars (counts the rows a prepared "has a value" step would remove from the table of a place)
"""Which column of a line about rows not drawn may be offered as a prepared step "has a value" (D-1854, slice D). No Shiny.

A column is offered only when the step removes, from the table of the place, no row that the line does not count. The rows are found with the condition of the step itself (`filter_condition`).
Two empty columns are two offers, one step each. Where nothing is offered it says why.
Offering says nothing about the figure after the step: it is calculated again, and can look different.

# @deps
# provides: function:removable_columns
# consumes: libs/utils/src/utils/filter_values.py (filter_condition, HAS_VALUE), app/shared/plot_rows_line.py (Line)
# consumed_by: app/handlers/plot_rows_handlers.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

import polars as pl

from utils.filter_values import HAS_VALUE, filter_condition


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
        removed = ~filter_condition(column, HAS_VALUE, None, schema[column])
        positions = drawn_from.select(removed.arg_true()).to_series().to_list()
        at_place = place_table.filter(removed).select(pl.len()).collect().item()
        if not set(positions) <= set(line.rows) or at_place > len(positions):      # rows the line does not count, in the figure's table or outside a filter of the plot
            why = "more"
        elif positions and at_place == len(positions):
            offered.append(column)
    return tuple(offered), "" if offered else why
