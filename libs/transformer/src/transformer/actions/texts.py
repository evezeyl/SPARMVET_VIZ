"""The plain-language texts of the action registry: one `summary` for every action and the optional `help` of the parameters.

Why here and not in each decorator: the schemas of most actions are read from the Polars signature, so a text for a parameter has no
natural place beside the code; one module keeps all of them in one place that a person can read from top to bottom (D-1154, D-1140 i).
The words are for a scientist who does not program; they are PROVISIONAL until Eve has read them (BLUEPRINT slice S17).

This module is imported last by `transformer.actions`, after every action has registered its schema (like `min_items`).
`summary` is one sentence; `help` of a parameter says what the setting does to the table.

# @deps
# provides: registry-field:summary, registry-field:params.help, function:engine_help_of_action
# consumes: libs/transformer/src/transformer/actions/base.py (ACTION_SCHEMAS), libs/utils/src/utils/engine_help.py (wrapped_doc)
# consumed_by: libs/transformer/src/transformer/actions/__init__.py, app/modules/help_registry.py
# doc: .claude/knowledge/decision_ledger.md (D-1154, D-1198), .claude/design/studies/blueprint_2026-12/round2/design.md (8.3)
# @end_deps
"""
from typing import Any, Dict

from transformer.actions.base import ACTION_SCHEMAS
from utils.engine_help import wrapped_doc

SUMMARIES: Dict[str, str] = {
    "polars_select": "Keep only the columns you list, in the order you list them.",
    "polars_drop": "Remove the columns you list.",
    "polars_rename": "Give columns a new name.",
    "polars_unique": "Keep one row out of each set of rows that are equal in the columns you choose.",
    "polars_sort": "Put the rows in order of the values of one or more columns.",
    "polars_drop_nulls": "Remove the rows that have a missing value in the columns you choose.",
    "polars_drop_nans": "Remove the rows that have a failed calculation (NaN, not a number) in the columns you choose.",
    "polars_explode": "Turn a column that holds lists into one row for each item of the list.",
    "polars_unnest": "Spread a column that holds several named fields into one column per field.",
    "polars_unpivot": "Turn a wide table into a long one: several columns become rows of name and value.",
    "polars_with_columns": "Add a new column, or replace one, from a formula.",
    "polars_join": "Add the columns of a second table to this one, matching rows on a key column.",
    "polars_group_by": "Group the rows by one or more columns and compute a summary for each group.",
    "polars_pivot": "Turn a long table into a wide one: the values of one column become new columns.",
    "polars_sample": "Keep a random sample of the rows; the seed makes it the same sample every time.",
    "polars_describe": "Replace the table by its summary statistics (count, mean, spread, smallest and largest) for each column.",
    "polars_cast": "Change the type of the values of the columns you choose (for example text to number).",
    "polars_fill_null": "Replace the missing values by a value you give or by the neighbouring value.",
    "polars_fill_nan": "Replace the failed calculations (NaN, not a number) by a value you give.",
    "polars_shift": "Move the values of a column down by a number of rows.",
    "polars_cum_sum": "Compute the running total of a column, row after row.",
    "polars_cum_count": "Count the values that are present, row after row.",
    "polars_interpolate": "Fill the missing values between two known values with values on a straight line between them.",
    "polars_round": "Round numbers to a number of decimals; a number exactly halfway goes to the even one (2.5 to 2).",
    "polars_str_replace_all": "Replace every piece of text that matches a pattern by another text.",
    "polars_str_extract": "Pull out the part of a text that matches a group of a pattern.",
    "polars_str_split": "Cut a text at a separator into a list of parts.",
    "polars_str_splitn": "Cut a text at a separator into at most a given number of parts.",
    "polars_str_strip_chars": "Remove characters (spaces unless you say others) from both ends of a text.",
    "polars_list_join": "Glue the items of a list into one text.",
    "polars_list_slice": "Keep part of each list: some items from a start position.",
    "polars_dt_truncate": "Round dates down to the start of a period, such as the month or the year.",
    "polars_coalesce": "For each row take the first value that is present among several columns.",
    "polars_sum_horizontal": "Add up the values of several columns, row by row.",
    "polars_mean_horizontal": "Average the values of several columns, row by row.",
    "polars_min_horizontal": "Take the smallest value among several columns, row by row.",
    "polars_max_horizontal": "Take the largest value among several columns, row by row.",
    "polars_all_horizontal": "True for a row when every listed true/false column is true.",
    "polars_any_horizontal": "True for a row when at least one listed true/false column is true.",
    "polars_sum": "Replace the table by one row holding the sum of each column.",
    "polars_min": "Replace the table by one row holding the smallest value of each column.",
    "polars_max": "Replace the table by one row holding the largest value of each column.",
    "polars_mean": "Replace the table by one row holding the average of each column.",
    "polars_median": "Replace the table by one row holding the median of each column.",
    "polars_std": "Replace the table by one row holding the standard deviation of each column.",
    "polars_var": "Replace the table by one row holding the variance of each column.",
    "polars_quantile": "Replace the table by one row holding a chosen quantile (for example 0.9) of each column.",
    "polars_count": "Replace the table by one row holding how many values are present in each column.",
    "polars_null_count": "Replace the table by one row holding how many values are missing in each column.",
    "polars_first": "Keep only the first row of the table.",
    "polars_last": "Keep only the last row of the table.",
    "polars_head": "Keep the first rows of the table, as many as you say.",
    "polars_tail": "Keep the last rows of the table, as many as you say.",
    "polars_limit": "Keep the first rows of the table, as many as you say (the same as head).",
    "polars_slice": "Keep a block of consecutive rows, from a start row.",
    "polars_gather_every": "Keep every n-th row.",
    "polars_top_k": "Keep the rows with the largest values of a column.",
    "polars_bottom_k": "Keep the rows with the smallest values of a column.",
    "polars_reverse": "Turn the order of the rows around.",
    "polars_with_row_index": "Add a column that numbers the rows.",
    "polars_remove": "Remove the rows where every condition you give is true.",
    "polars_rank": "Replace the values of a column by their rank (1 for the smallest; NaN, not a number, counts as the largest).",
    "polars_join_asof": "Join to the nearest earlier row of a second table, for example the closest earlier date.",
    "modif_join_where": "Join each row to every row of a second table that meets conditions you write.",
    "polars_group_by_dynamic": "Cut a sorted date or number column into windows of equal length and summarise each window.",
    "polars_rolling": "For each row, summarise the rows in a window that reaches back from it.",
    "modif_filter": "Keep the rows where a column meets a condition (equal, larger, in a list, between two values ...).",
    "step_top_n_other": "Keep the most frequent values of a column and label all the other values with one name.",
    "step_complete": "Add a line for every combination of the chosen columns that the table lacks; the other columns are empty.",
}

# `help` of the parameters: the 69 parameters of the 19 actions the shipped recipes use (BLUEPRINT slice S11b), and those of `step_complete`.
# A parameter whose meaning is not clear from the code and the Polars documentation says "TODO for Eve" (found: none).
_TARGET = "Name of a new column to hold the result; the column you chose stays as it was. Works with one column only. Left empty, the result replaces the column."
PARAMETER_HELP: Dict[str, Dict[str, str]] = {
    "modif_filter": {
        "column": "The column the condition looks at.",
        "op": "The kind of condition: equal, not equal, larger, smaller, in a list, not in a list, or between two values.",
        "value": "The value to compare with, of the same kind as the column (a number for a number column, text for a text column). A list for in and not in; two values, low and high, for between.",
        "na": "What happens to the rows where the column has no value: remove them or keep them. This is your choice because it changes how many rows stay.",
        "closed": "For between only: which ends are inside: both, only the lower one, only the upper one, or neither.",
    },
    "polars_cast": {
        "columns": "The columns whose values change type.",
        "dtype": "The type the values get, for example text, whole number, decimal number, true/false or date. A column of text is not turned into a date or a time here: declare the column as a date with its format, or add a column with str.to_date and a format. Some changes lose something even with strict on: a date and time turned into a date loses the time; a whole number turned into true/false is true for every number but 0; a large whole number turned into a decimal number can lose its last digits (16777217 becomes 16777216 as Float32).",
        "strict": "Leave it out. A value that cannot be converted then stops the step with an error that names it. Off is not allowed: such a value would become empty and nothing would say so. A word that means an empty value (such as n/a) is added to null_values of its column in input_fields, together with the other words that mean empty there (the list of a column takes the place of the list of the table); another known value is rewritten in a step before this one.",
        "wrap_numerical": "On: a number outside the range of the new type, too large or negative, wraps round: for example 300 as a type that holds 0 to 255 becomes 44, and -1 becomes 255. Off: such a number is invalid, which stops the step with an error. Turning it on changes values, so use with care.",
        "target_column": _TARGET,
    },
    "polars_drop": {
        "columns": "The columns to remove.",
        "strict": "On: the step stops if a listed column is not in the table. Off: such a column is ignored.",
    },
    "polars_drop_nulls": {
        "subset": "Remove a row when it is missing a value in one of these columns. Left empty, a missing value in any column removes the row.",
    },
    "polars_explode": {
        "columns": "The list columns to turn into rows: each item of the list gets its own row, the other columns are repeated.",
        "empty_as_null": "On: a row with an empty list stays, with a missing value. Off: it is removed.",
        "keep_nulls": "On: a row whose list is missing stays, with a missing value. Off: it is removed.",
    },
    "polars_fill_null": {
        "columns": "The columns whose missing values are filled.",
        "value": "The value that replaces a missing value. Give a value or a strategy, not both.",
        "strategy": "How to choose the replacement instead of a value: the value before or after, the smallest, the largest, the mean, zero or one. Give a strategy or a value, not both.",
        "limit": "With the strategy before or after: at most this many missing values in a row are filled.",
        "target_column": _TARGET,
    },
    "polars_group_by": {
        "by": "The columns that define the groups: rows with the same values in these columns form one group. Left empty, the whole table is one group.",
        "maintain_order": "On: the groups come out in the order they first appear in the table, so the result is the same every time.",
        "named_aggs": "One line for each result column: its name, and the formula that summarises the group (for example its mean). Left empty, you get the list of groups only.",
    },
    "polars_join": {
        "right_ingredient": "The name of the second table to join to this one, as written in the recipe.",
        "on": "The key column, when it has the same name in both tables. Rows match when their keys are equal.",
        "how": "Which rows stay: left keeps every row of this table, inner only the rows found in both tables, and so on. This changes how many rows you get.",
        "left_on": "The key column of this table, when the key has different names in the two tables.",
        "right_on": "The key column of the second table, when the key has different names in the two tables.",
        "suffix": "Added to the name of a column of the second table when this table already has a column with that name.",
        "validate": "A check on the keys: whether each key may repeat in the left table, the right table, both or neither. The step stops when the data break the rule you chose.",
        "nulls_equal": "On: rows with a missing key match each other. Off: a missing key matches nothing.",
        "coalesce": "Whether the key columns of the two tables are merged into one column. Left out, the usual choice of the join kind applies; true always merges them, false never does.",
        "maintain_order": "Which table decides the order of the rows of the result, so that the result is the same every time.",
        "allow_parallel": "Lets the two tables be prepared at the same time. This changes the speed only, not the result.",
        "force_parallel": "Forces the two tables to be prepared at the same time. This changes the speed only, not the result.",
    },
    "polars_rename": {
        "mapping": "One line for each column to rename: the old name, then the new name.",
        "strict": "On: the step stops if an old name is not in the table. Off: such a name is ignored.",
    },
    "polars_select": {
        "exprs": "The columns to keep, in the order you want them. Columns you do not list are removed.",
    },
    "polars_sort": {
        "by": "The columns to sort by; the first is the main one, the next ones decide between equal values.",
        "descending": "Sort from the largest to the smallest: true or false for all columns, or one value for each column.",
        "nulls_last": "Put the rows with a missing value at the end: true or false for all columns, or one value for each column.",
        "maintain_order": "On: rows that are equal in the sort columns keep the order they had, so the result is the same every time.",
        "multithreaded": "Lets the sort use several processor cores. This changes the speed only, not the result.",
    },
    "polars_str_splitn": {
        "columns": "The text columns to cut.",
        "by": "The text to cut at, for example a comma or an underscore.",
        "n": "The most parts to make; the last part keeps all that is left after the cuts.",
        "target_column": _TARGET + " The result is a column of fields: unnest it, then rename the fields.",
    },
    "polars_str_strip_chars": {
        "columns": "The text columns to clean.",
        "characters": "The characters to remove from both ends, in any order. Left empty, spaces and other white space are removed.",
        "target_column": _TARGET,
    },
    "polars_unique": {
        "subset": "Rows are equal when they have the same values in these columns. Left empty, all columns count.",
        "keep": "Which row of a set of equal rows stays: the first, the last, any, or none (all of them are removed).",
        "maintain_order": "On: the rows that stay keep the order they had, so the result is the same every time.",
    },
    "polars_unnest": {
        "columns": "The columns that hold several fields: each field becomes a column of its own.",
        "separator": "If given, the new column names are the old column name, this separator and the field name. Left out, the field names are used as they are.",
    },
    "polars_unpivot": {
        "on": "The columns to turn into rows. Left out, every column that is not an id column is turned.",
        "index": "The columns that stay as columns and are repeated for each new row, usually the id column.",
        "variable_name": "The name of the new column that holds the old column names.",
        "value_name": "The name of the new column that holds the values.",
        "streamable": "No effect: Polars has deprecated this setting and ignores it. Leave it out.",
    },
    "polars_with_columns": {
        "named_exprs": "One line for each column to add or replace: its name, and the formula that computes it. The formulas all see the table as it was before the step.",
    },
    "polars_with_row_index": {
        "name": "The name of the new column; the table must not have a column with this name.",
        "offset": "The number the first row gets (0 if left out).",
    },
    "step_complete": {
        "columns": "The columns whose combinations must all have a line, for example the sample and the gene. The values are those present in the table; an empty value is not one of them, NaN (not a number) in a number column is.",
        "new_column": "The name of a new column that is true on the lines this step adds and false on the others. Left out, no column is added.",
    },
    "step_top_n_other": {
        "column": "The column whose values are counted.",
        "n": "How many of the most frequent values keep their own name.",
        "other_label": "The name given to every other value.",
        "new_column": "The name of the new column that holds the result; the original column is kept.",
        "count_distinct": "Count the different values of this other column (for example the number of samples) instead of counting rows. Left out, rows are counted.",
    },
}


def apply() -> None:
    """Write `summary` on every action and `help` on the listed parameters; a listed name the registry does not hold is an error."""
    for name, text in SUMMARIES.items():
        if name not in ACTION_SCHEMAS:
            raise KeyError(f"summary for an action that is not registered: {name}")
        ACTION_SCHEMAS[name]["summary"] = text
    for action, helps in PARAMETER_HELP.items():
        params = ACTION_SCHEMAS[action]["params"]
        for parameter, text in helps.items():
            if parameter not in params:
                raise KeyError(f"help for a parameter that {action} does not have: {parameter}")
            params[parameter]["help"] = text


def engine_help_of_action(name: str) -> Dict[str, Any]:
    """The help of one action, built from the registry: our `summary` and `description`, the function it wraps and its Polars help (D-1154).

    `engine_help` is the documentation of the Polars function from `wraps` (None when the action wraps nothing, as the composite actions).
    """
    schema = ACTION_SCHEMAS[name]
    wraps = schema.get("wraps") or []
    return {"name": name, "summary": schema.get("summary", ""), "description": schema.get("description", ""),
            "wraps": wraps, "engine_help": wrapped_doc(wraps), "not_exposed": dict(schema.get("not_exposed") or {})}


apply()
