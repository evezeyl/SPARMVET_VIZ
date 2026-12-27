# engine: python-polars (the step_ actions: several Polars calls kept as one step)
"""The `step_` actions: more than one Polars call, kept because a single step is simpler to read (W6, DEC36, R7).

Two actions are composite. `step_complete` (tidyr's `complete`: a line for every combination that is missing) and one old
one that stays: `step_top_n_other` (about eight Polars calls, the tie rule of ADR-090, a port of the R
function of the APEC study). The others that were composite are Polars steps now (Eve 2026-11-13, "the Polars action and
nothing else, otherwise it is difficult to control"): `summarize` is `polars_group_by`, `split_column` and
`split_column_to_parts` are `polars_str_splitn` then `polars_unnest` (the old split_column_to_parts lost the remainder
silently). Every choice is a parameter and a step that cannot act fails.

Calls in order:
  step_complete             unique + sort per column, cross join, anti join, concat
  step_top_n_other          group_by + agg + sort + head, join back, when/then

Consumed by: the recipe. If deleted: those steps are refused.
"""
from typing import Any, Dict

import polars as pl

from transformer import step_rows
from transformer.actions.base import register_action
from transformer.actions.polars_calls import _checked
from utils.errors import TransformationError
from utils.step_values import formula_text_problems

# @deps
# provides: action:step_complete, action:step_top_n_other
# consumes: libs/transformer/src/transformer/actions/polars_calls.py (_checked)
# consumed_by: libs/transformer/tests/test_top_n_other.py, libs/transformer/tests/test_step_complete.py, app/tests/test_step_complete_audit.py
# doc: .claude/design/recipe_format_spec.md#7.5.1 (DEC36, R7), .claude/design/home_evidence/actions_and_polars_2026-11-13.md section 25
# @end_deps

LIST = {"widget": "column_selector", "multi": True}


def _schema(label, category, description, example, params, rules=None, calls=None):
    schema = {"label": label, "category": category, "tags": ["step", "composite"],
              "polars": "composite", "params": params, "description": description, "yaml_example": example}
    if rules:
        schema["rules"] = rules
    if calls:
        schema["wraps"] = calls
    return schema


@register_action("step_top_n_other", ui_schema=_schema(
    "top n and other", "aggregation",
    "Keep the n most frequent values of a column and label every other value `other_label` (a null stays null). Ties are ranked by the value itself, alphabetically, so the result is the same every time; rows keep their order. Mirrors top_n_other() of the R code of the APEC study.",
    "- action: step_top_n_other\n  column: variant\n  n: 10\n  other_label: Other\n  new_column: variant_top10",
    {"column": {"widget": "column_selector", "multi": False, "label": "Column", "required": True},
     "n": {"widget": "number", "label": "How many values to keep (a whole number of at least 1)", "required": True},
     "other_label": {"widget": "string", "label": "Label of the other values", "required": True, "any_scalar": True},
     "new_column": {"widget": "string", "label": "Column that receives the result", "required": True},
     "count_distinct": {"widget": "column_selector", "multi": False, "label": "Count distinct values of this column instead of rows (off when absent)", "required": False, "off_when_absent": True}}))
def action_step_top_n_other(lf: pl.LazyFrame, spec: Dict[str, Any]) -> pl.LazyFrame:
    clean = _checked("step_top_n_other", spec)
    for _param, what, fix in formula_text_problems({**clean, "action": "step_top_n_other"}):
        raise TransformationError(f"step step_top_n_other: {what}", tip=fix)
    col, n, other_label, new_col = clean["column"], clean["n"], clean["other_label"], clean["new_column"]
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise TransformationError(f"step step_top_n_other: 'n' must be a whole number of at least 1, got {n!r}", tip="Use a positive integer, for example n: 10")
    count_by = clean.get("count_distinct")
    key = pl.col(col).cast(pl.String)          # rank on text so the join never depends on categorical dictionaries
    count = pl.col(count_by).drop_nulls().n_unique() if count_by else pl.len()
    top = (lf.select(key.alias("__key"), *([pl.col(count_by)] if count_by else []))
           .filter(pl.col("__key").is_not_null()).group_by("__key").agg(count.alias("__n"))
           .sort(["__n", "__key"], descending=[True, False]).head(n)
           .select("__key", pl.lit(True).alias("__is_top")))
    return (lf.with_columns(key.alias("__key"))
            .join(top, on="__key", how="left", maintain_order="left_right")
            .with_columns(pl.when(pl.col("__key").is_null()).then(pl.lit(None, dtype=pl.String))
                          .when(pl.col("__is_top").is_not_null()).then(pl.col("__key"))
                          .otherwise(pl.lit(other_label)).alias(new_col))
            .drop("__key", "__is_top"))


# The words of this action are PROVISIONAL.
@register_action("step_complete", ui_schema=_schema(
    "complete combinations", "reshaping",
    "Add a line for every combination of the values of the named columns that the table does not have (like complete() of the R package tidyr). "
    "The values of a column are those present in the table at this step; every other column is empty in an added line. The lines of the table stay "
    "first and unchanged; the added lines follow, ordered by the named columns in the order listed (numbers and dates ascending, text in the order "
    "of its characters with capitals before small letters, an Enum in its own order). An empty value in a named column is not a value: it makes no "
    "combination and its line stays. NaN (not a number) in a number column is a value, not an empty one: it gets lines like any other value. Repeated combinations are kept. The table can grow up to the product of the numbers of values. A count made "
    "after this step counts the added lines too; `new_column` names a true/false column that tells them.",
    "- action: step_complete\n  columns: [sample_id, gene]\n  new_column: added_line",
    {"columns": {"widget": "column_selector", "multi": True, "label": "Columns whose combinations must all have a line", "required": True,
                 "min_items": 2, "min_items_why": "and one column alone has no combination to complete"},
     "new_column": {"widget": "string", "label": "Name of a new column that is true on the added lines (no column when absent)", "required": False,
                "off_when_absent": True}}))
def action_step_complete(lf: pl.LazyFrame, spec: Dict[str, Any]) -> pl.LazyFrame:
    clean = _checked("step_complete", spec)
    columns, marker = clean["columns"], clean.get("new_column")
    names = lf.collect_schema().names()
    _refuse_columns_that_cannot_be_completed(columns, marker, names)
    lf = step_rows.guard_combinations(lf, columns)
    grid = None                                  # every combination of the values present; an empty value is not a value
    for column in columns:
        values = lf.select(column).drop_nulls().unique().sort(column)
        grid = values if grid is None else grid.join(values, how="cross", maintain_order="left_right")
    added = grid.join(lf.select(columns), on=columns, how="anti", maintain_order="left")
    if marker is not None:
        lf, added = lf.with_columns(pl.lit(False).alias(marker)), added.with_columns(pl.lit(True).alias(marker))
        names = [*names, marker]
    return pl.concat([lf, added], how="diagonal").select([pl.col(name) for name in names])


def _refuse_columns_that_cannot_be_completed(columns: list, marker: Any, names: list) -> None:
    def refuse(what: str, tip: str) -> None:
        raise TransformationError(f"step step_complete: {what}", tip=tip)

    repeated = sorted({c for c in columns if columns.count(c) > 1})
    if repeated:
        refuse(f"the column {repeated[0]!r} is listed twice in 'columns'", "Name each column once")
    absent = [c for c in columns if c not in names]
    if absent:
        refuse(f"{absent[0]!r} is not a column of the table at this step", f"The columns are: {', '.join(names)}")
    if marker is None:
        return
    if not isinstance(marker, str) or not marker.strip():
        refuse(f"'new_column' must be the name of the new column, got {marker!r}", "Write a name, for example new_column: added_line, or leave it out")
    if marker in names:
        refuse(f"the table has already a column {marker!r}, so 'new_column' cannot use this name", "Choose another name for new_column")
