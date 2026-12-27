# engine: python-polars (what each Polars action writes or keeps, by action name and join kind)
"""What the lineage walk may read from a step itself: the closed list of D-0351, in one place (LBFB step 0c, limited).

The owner decided (D-0351): besides the engine's plan, the walk may read "a short fixed list of what a step itself writes" and check each reading
against the plan: "each reading is checked against the engine's plan; when they disagree the column is shown grey with the reason, never guessed". On
2026-11-20 she added that the walk may read the column NAMES a compute step, a group-by and a cast write, never the formula. The list is EXACTLY:

1. the mapping of a rename (`polars_rename`: `mapping`);
2. the keys, the kind and the suffix of a join (`polars_join`: `right_ingredient`, `on`, `left_on`, `right_on`, `how`, `suffix`);
3. the columns of a drop (`polars_drop`: `columns`);
4. the columns of a select (`polars_select`: `exprs`, plain column names only);
5. the names a compute step writes (`polars_with_columns`: the keys of `named_exprs`, never the formulas);
6. the columns of a cast (`polars_cast`: `columns`; the type it gives is never read: the plan shows it);
7. the group columns and the names of the aggregates of a group-by (`polars_group_by`: `by` and the keys of `named_aggs`, never the aggregations).

`READINGS` is that list; a test fails when it holds anything else. A step outside it is `unread`: the walk knows only what the plan shows across it
(PROVISIONAL, see `lineage_walk`). A column that a read step does NOT name is untouched by it (reading and plan agree): it passes with no note and is
never grey for that step. A column that a step names and that already existed is the same column with its values or type changed (D-0353, D-0337):
the link is marked `recompute`, `cast` or `aggregate`, and a group column `group_key`; the walk follows it and puts the fact on the line as a note (data only).
What the walk can and cannot know there: it knows the step writes that NAME and the types before and after (from the plan); it cannot know whether the new
values come from the same column or from another one, because only names are read, never the formula (D-0356). That is the PROVISIONAL part: the link
says so (the note carries `knows_source_of_values` False).

`READINGS` is the ONE source of what is read: `effect_of` reads an action only when it is a key of `READINGS` (or a row step), and a test proves that
every registered action outside the two is `unread`.

The actions that only remove, reorder or pick rows (`join_keys.ROW_STEPS`) need no reading of their arguments: the name of
the action says that the columns stay. They are imported, never copied.

A join is read only for `how` = left, inner or semi (`FOLLOWED_JOINS`); a semi join copies no column of the second table (`NO_COPY_JOINS`; D-0486: the owner chose to build it, "if build and
correctly tested then should not the test detect mistakes"). The kinds anti, right, full and cross are not followed YET (D-0452: "The app cannot YET follow these joins"; `NOT_YET_FOLLOWED_JOINS`), and any other
kind (a word the engine does not have) is unread too: the walk gives such a line the reason `join_not_yet_followed` and the line cannot be ticked (D-0460: "B; if needed we try to find a solution later";
the sentence with YET in capitals, D-0454: `utils.lineage_sentences`). A join of a table with a table it already holds (a self-join, `join_keys.self_join`) is not followed YET either, whatever its
kind; the walk decides that (it needs the node), not `effect_of`. As-of joins and joins on conditions are other actions: unread, as before.

THE RULE OF A DROP asks one more question: which columns does a step READ (`read_of`; D-0782 b, D-0927, D-0477). Its sources are the tables below and nothing else: the arguments that hold column names
(`NAMED_READS`) and the steps that read every column when an argument is absent (`ALL_COLUMNS_WHEN_ABSENT`). A formula is never read (D-0356, D-0444): a step that holds one (`FORMULA_PARAMS`)
may read the column, and the drop is accepted with a warning that names the step (D-0927).

Pure: step dictionaries and plans in, small records out. No file. The engine is asked one thing: which columns a pattern written as a column name takes (`polars_types.columns_taken`, loaded only then).

Consumed by: libs/utils/src/utils/lineage_walk.py, libs/utils/tests/test_step_effects.py.
If deleted: the walk cannot follow a column across a step.

# @deps
# provides: constant:CHANGES, function:changed_values, function:effect_of, function:not_yet_followed, function:predict, function:agreement_problem, function:unread_pairs, class:Effect, class:PredictedColumn, class:Source, constant:READINGS, constant:NAMED_READS, constant:NO_NAMED_READS, constant:FORMULA_PARAMS, constant:ALL_COLUMNS_WHEN_ABSENT, constant:WRITE_PARAMS, function:names_read, function:named_texts, function:read_of, function:written_names, constant:NAMES_KEPT, constant:JOINING, constant:RESHAPING, constant:VALUE_OR_FORMULA_PARAMS, function:flow_of, class:Flow, constant:FOLLOWED_JOINS, constant:NO_COPY_JOINS, constant:NOT_YET_FOLLOWED_JOINS, constant:VALUE_CHANGES, constant:NOTE_CHANGES
# consumes: libs/utils/src/utils/join_keys.py, libs/utils/src/utils/action_names.py, libs/utils/src/utils/plan_book.py (plain_names, is_pattern), libs/utils/src/utils/polars_types.py (columns_taken)
# consumed_by: libs/utils/src/utils/lineage_walk.py, libs/utils/src/utils/declared_plans.py, libs/utils/src/utils/recipe_uses.py, libs/utils/tests/test_step_effects.py, libs/utils/tests/test_lineage_walk_follow.py, app/tests/test_step_reads_every_action.py, app/tests/test_drop_is_judged_as_it_runs.py
# doc: .claude/knowledge/decision_ledger.md (D-0351, D-0353, D-0356, D-0357, D-0452, D-0454, D-0460, D-0486), .claude/design/home_audit_steps.md
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from utils import action_names, join_keys
from utils.plan_book import Plan, is_pattern, plain_names

# The closed list: action -> the arguments the walk may read from it (D-0351). One place.
READINGS: Dict[str, Tuple[str, ...]] = {
    action_names.RENAME: ("mapping",),
    action_names.JOIN: ("right_ingredient", "on", "left_on", "right_on", "how", "suffix"),
    action_names.DROP: ("columns",),
    action_names.SELECT: ("exprs",),
    action_names.WITH_COLUMNS: ("named_exprs",),
    action_names.CAST: ("columns",),
    action_names.GROUP_BY: ("by", "named_aggs"),
}

# The kinds of join the readings follow: left and inner (the kinds the shipped recipes use) and semi (D-0486). The others are `unread` and red (see the module text).
FOLLOWED_JOINS = ("left", "inner", "semi")
# The kinds whose result holds the first table's columns only: the second table's other columns are not copied and nothing is renamed (proved on the engine in `test_lineage_semi_join.py`).
NO_COPY_JOINS = ("semi",)
# The kinds the app cannot YET follow, named to the user (D-0452; D-0454): every kind the engine's join action accepts that is not in `FOLLOWED_JOINS` (a test reads the kinds from the action's
# form and proves that each is in exactly one of the two lists, so the sentence and the behaviour cannot drift apart). A word outside both lists (a kind the engine does not have) is not followed either.
NOT_YET_FOLLOWED_JOINS = ("anti", "right", "full", "cross")

KEEPS, RENAME, DROP, SELECT, JOIN, WRITES, CAST, GROUP, UNREAD = "keeps", "rename", "drop", "select", "join", "writes", "cast", "group", "unread"

# What a changed name is, for a link that is not the same name (the walk follows these: the hop says which).
CHANGE_RENAME, CHANGE_KEY_OTHER_NAME, CHANGE_SUFFIX = "rename", "key_other_name", "suffix"
# What a step that writes a column of the same name changes: its values (a compute step), its type (a cast), its meaning (an aggregate); a group key keeps
# its values but the rows after the step are the groups.
CHANGE_RECOMPUTE, CHANGE_CAST, CHANGE_AGGREGATE, CHANGE_GROUP_KEY = "recompute", "cast", "aggregate", "group_key"
VALUE_CHANGES = (CHANGE_RECOMPUTE, CHANGE_CAST, CHANGE_AGGREGATE)       # the plan decides the type of the column (its values or type are written by the step)
NOTE_CHANGES = VALUE_CHANGES + (CHANGE_GROUP_KEY,)                      # the changes that are a note under the line


# The column names a step READS, by action: the arguments that hold column names (D-0782 b, D-0927: a drop of a column that a later step names is refused). ONE place, for every registered
# action (a test over the registry in `app/tests/test_step_reads_every_action.py` fails for an action that is in none of the three tables and for a parameter of the form that holds column
# names and is missing here). This is the second use of the readings: the list of D-0351 above says what the walk follows ACROSS a step; this says which names a step needs to find in its table.
NAMED_READS: Dict[str, Tuple[str, ...]] = {
    "modif_filter": ("column",),
    "polars_all_horizontal": ("exprs",),
    "polars_any_horizontal": ("exprs",),
    "polars_bottom_k": ("by",),
    "polars_cast": ("columns",),
    "polars_coalesce": ("exprs",),
    "polars_cum_count": ("columns",),
    "polars_cum_sum": ("columns",),
    "polars_drop": ("columns",),
    "polars_drop_nans": ("subset",),
    "polars_drop_nulls": ("subset",),
    "polars_dt_truncate": ("columns",),
    "polars_explode": ("columns",),
    "polars_fill_nan": ("columns",),
    "polars_fill_null": ("columns",),
    "polars_group_by": ("by",),
    "polars_group_by_dynamic": ("index_column", "group_by"),
    "polars_interpolate": ("columns",),
    "polars_join": ("on", "left_on", "right_on"),
    "polars_join_asof": ("left_on", "right_on", "on", "by_left", "by_right", "by"),
    "polars_list_join": ("columns",),
    "polars_list_slice": ("columns", "offset", "length"),        # a text in `offset` or `length` is a column name for the engine
    "polars_max_horizontal": ("exprs",),
    "polars_mean_horizontal": ("exprs",),
    "polars_min_horizontal": ("exprs",),
    "polars_pivot": ("on", "index", "values"),
    "polars_rank": ("columns",),
    "polars_rename": ("mapping",),
    "polars_rolling": ("index_column", "group_by"),
    "polars_round": ("columns",),
    "polars_select": ("exprs",),
    "polars_shift": ("columns",),
    "polars_sort": ("by",),
    "polars_str_extract": ("columns",),
    "polars_str_replace_all": ("columns",),
    "polars_str_split": ("columns",),
    "polars_str_splitn": ("columns",),
    "polars_str_strip_chars": ("columns",),
    "polars_sum_horizontal": ("exprs",),
    "polars_top_k": ("by",),
    "polars_unique": ("subset",),
    "polars_unnest": ("columns",),
    "polars_unpivot": ("on", "index"),
    "step_complete": ("columns",),
    "step_top_n_other": ("column", "count_distinct"),
}
# The actions that read no column by name: whole-table summaries, row limits, and the actions whose only column use is a formula (see FORMULA_PARAMS).
NO_NAMED_READS: Tuple[str, ...] = (
    "modif_join_where", "polars_count", "polars_describe", "polars_first", "polars_gather_every", "polars_head", "polars_last", "polars_limit", "polars_max", "polars_mean",
    "polars_median", "polars_min", "polars_null_count", "polars_quantile", "polars_remove", "polars_reverse", "polars_sample", "polars_slice", "polars_std", "polars_sum",
    "polars_tail", "polars_var", "polars_with_columns", "polars_with_row_index",
)
# The arguments that hold FORMULAS (text in which a column name may stand). The app never reads the columns of a formula (D-0356, D-0444): a drop that reaches such a step is accepted with a warning.
FORMULA_PARAMS: Dict[str, Tuple[str, ...]] = {
    "modif_join_where": ("predicates",),
    "polars_group_by": ("named_aggs",),
    "polars_group_by_dynamic": ("named_aggs",),
    "polars_remove": ("predicates",),
    "polars_rolling": ("named_aggs",),
    "polars_with_columns": ("named_exprs",),
}


# The steps that read EVERY column of their table (of the types named; every type when none is named) when the argument is absent: removing a column changes the result of the step without an error.
ALL_COLUMNS_WHEN_ABSENT: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "polars_unique": {"subset": ()},                              # the rows that are equal in every column
    "polars_drop_nulls": {"subset": ()},                          # a null in any column
    "polars_drop_nans": {"subset": ("Float",)},                   # a NaN in any column of decimal numbers
    "polars_pivot": {"index": (), "values": ()},                  # every column that is not named is used as the row key, or as a value
    "polars_unpivot": {"on": ()},                                 # every column that is not named is stacked
    "polars_unnest": {"columns": ("Struct",)},                    # every struct column is opened
}
# The arguments that hold the name of a column a step WRITES (beside the names of its formulas): the column is made anew there.
WRITE_PARAMS: Tuple[str, ...] = ("target_column", "new_column")

# How a step reads a column (`read_of`): it names it; it reads every column; it takes columns by a pattern written where it lists its columns, and this one is among them (in these two cases it gives
# another result without the column, and no error); or it holds a formula, and the app does not read formulas (D-0356, D-0444): whether it reads the column is not known.
READS_NAME, READS_ALL, READS_CHOSEN, MAY_READ = "name", "all", "chosen", "formula"


def _named_texts(step: Mapping) -> List[str]:
    """The texts of the arguments of `NAMED_READS` (a string, a list of strings, the old names of a rename), patterns included."""
    found: List[str] = []
    for param in NAMED_READS.get(step.get("action"), ()):
        value = step.get(param, step.get(True) if param == "on" else None)         # an unquoted `on` is the key True (`join_keys`)
        found.extend(v for v in ([value] if isinstance(value, str) else value if isinstance(value, (list, Mapping)) else []) if isinstance(v, str) and v)
    return found


def named_texts(step: Any) -> List[str]:
    """The texts of the arguments of `NAMED_READS` as written, patterns included (`names_read` leaves those out). Nothing for a step that is not a mapping."""
    return _named_texts(step) if isinstance(step, Mapping) else []


def names_read(step: Any) -> Tuple[str, ...]:
    """The plain column names a step names in the arguments of `NAMED_READS`. A pattern (`*`, `^...$`) is not a name and is not returned (`read_of` works it out). Nothing for a step that is not a
    mapping or whose action is not in the table."""
    return tuple(dict.fromkeys(n for n in _named_texts(step) if not is_pattern(n))) if isinstance(step, Mapping) else ()


def written_names(step: Any) -> Tuple[str, ...]:
    """The names of the columns a step writes anew in the arguments of `WRITE_PARAMS`. The names of its formulas are not here: what such a column is made from is not known."""
    return tuple(step[p] for p in WRITE_PARAMS if isinstance(step.get(p), str)) if isinstance(step, Mapping) else ()


def read_of(step: Any, column: str, plan: Plan, moved: bool = False) -> Optional[str]:
    """How `step` reads `column` of its table, whose columns are `plan`: one of the four words above, or None when it does not read it. Only names are read, never a formula: a step that holds one
    and does not name the column gives `MAY_READ`.

    `moved`: the column is still there with its values, as the last column of the table (a step before wrote it anew after a drop): only a step that depends on the order of the columns
    then reads it. For a join, `plan` is the table after the step: the conditions of a join see the columns of both tables."""
    from utils.polars_types import columns_taken                                   # loaded only when a drop is judged
    if not isinstance(step, Mapping):
        return None
    action = step.get("action")
    if not moved and column in names_read(step):
        return READS_NAME
    for param, types in ALL_COLUMNS_WHEN_ABSENT.get(action, {}).items():
        kind = plan.type_of(column) or ""
        if step.get(param) is None and (not types or not kind or kind.startswith(types)) and (not moved or action == "polars_unpivot"):
            return READS_ALL                                                       # `moved`: only the stacked rows of an unpivot come in the order of the columns
    if action not in (action_names.SELECT, action_names.DROP):                     # these two keep or remove what a pattern takes: without the column they take the others, unchanged
        for taken in (columns_taken(text, plan.names) for text in _named_texts(step) if is_pattern(text)):
            if column in taken and not (moved and taken[-1] == column):
                return READS_CHOSEN
    return MAY_READ if any(step.get(param) for param in FORMULA_PARAMS.get(action, ())) else None


# THE SECOND USE OF A STEP'S NAMES (the "used in" list of BLUEPRINT, `utils.recipe_uses`; items 536, 553): which column names a step takes away or brings. The walk of HOME does not read this.
# A list that informs: a step the app cannot tell is `unknown` and the list says so, never a guess that the name is gone.
NAMES_KEPT: Tuple[str, ...] = (                      # no name goes and none comes, besides the one written to `target_column` or `new_column`
    "modif_filter", "polars_all_horizontal", "polars_any_horizontal", "polars_bottom_k", "polars_cast", "polars_coalesce", "polars_count", "polars_cum_count", "polars_cum_sum",
    "polars_drop_nans", "polars_drop_nulls", "polars_dt_truncate", "polars_explode", "polars_fill_nan", "polars_fill_null", "polars_first", "polars_gather_every", "polars_head",
    "polars_interpolate", "polars_last", "polars_limit", "polars_list_join", "polars_list_slice", "polars_max", "polars_max_horizontal", "polars_mean", "polars_mean_horizontal",
    "polars_median", "polars_min", "polars_min_horizontal", "polars_null_count", "polars_quantile", "polars_rank", "polars_remove", "polars_reverse", "polars_round",
    "polars_sample", "polars_shift", "polars_slice", "polars_sort", "polars_std", "polars_str_extract", "polars_str_replace_all", "polars_str_split", "polars_str_splitn",
    "polars_str_strip_chars", "polars_sum", "polars_sum_horizontal", "polars_tail", "polars_top_k", "polars_unique", "polars_var", "step_complete", "step_top_n_other",
)
# The joins (the right table's columns come in); the steps that make a new set of columns have their own reading in `flow_of`.
JOINING: Tuple[str, ...] = (action_names.JOIN, action_names.JOIN_ASOF, action_names.JOIN_WHERE)
RESHAPING: Tuple[str, ...] = (action_names.RENAME, action_names.DROP, action_names.SELECT, action_names.WITH_COLUMNS, action_names.GROUP_BY, action_names.GROUP_BY_DYNAMIC,
                              action_names.ROLLING, action_names.PIVOT, action_names.UNPIVOT, action_names.UNNEST, action_names.DESCRIBE, action_names.WITH_ROW_INDEX)
# Arguments that may hold a formula in place of a value (`column_or_literal`): a `pl.col(...)` in one reads a column.
VALUE_OR_FORMULA_PARAMS: Dict[str, str] = {action_names.FILL_NULL: "value", action_names.FILL_NAN: "value", action_names.SHIFT: "fill_value", action_names.STR_REPLACE_ALL: "value"}


# Which values of columns that are there already a step changes (D-2017: an explanation written before a change must say so). Every registered action has one of these words
# (`libs/transformer/tests/test_column_origin_of_every_action.py` fails for one that has none).
NO_VALUES = "none"            # rows are removed, added or reordered, or columns only come or go: a value that stays is the value that was
ARGUMENT_COLUMNS = "columns"  # the columns of `columns`, in place; with `target_column` that column instead
WRITTEN_COLUMN = "target"     # only the column of `target_column` or `new_column`
EVERY_COLUMN = "every"        # a summary of the whole table: every column
BY_SHAPE = "shape"            # a step that builds the columns anew: what `flow_of` says it makes; for a dynamic group-by also its index column
CHANGES: Dict[str, str] = {
    **dict.fromkeys(("modif_filter", "polars_bottom_k", "polars_drop_nans", "polars_drop_nulls", "polars_first", "polars_gather_every", "polars_head", "polars_last", "polars_limit",
                     "polars_remove", "polars_reverse", "polars_sample", "polars_slice", "polars_sort", "polars_tail", "polars_top_k", "polars_unique", "step_complete"), NO_VALUES),
    **dict.fromkeys(("polars_cast", "polars_cum_count", "polars_cum_sum", "polars_dt_truncate", "polars_explode", "polars_fill_nan", "polars_fill_null", "polars_interpolate",
                     "polars_list_join", "polars_list_slice", "polars_rank", "polars_round", "polars_shift", "polars_str_extract", "polars_str_replace_all", "polars_str_split",
                     "polars_str_splitn", "polars_str_strip_chars"), ARGUMENT_COLUMNS),
    **dict.fromkeys(("polars_all_horizontal", "polars_any_horizontal", "polars_coalesce", "polars_max_horizontal", "polars_mean_horizontal", "polars_min_horizontal",
                     "polars_sum_horizontal", "step_top_n_other"), WRITTEN_COLUMN),
    **dict.fromkeys(("polars_count", "polars_max", "polars_mean", "polars_median", "polars_min", "polars_null_count", "polars_quantile", "polars_std", "polars_sum", "polars_var"),
                    EVERY_COLUMN),
    **dict.fromkeys(("modif_join_where", "polars_describe", "polars_drop", "polars_group_by", "polars_group_by_dynamic", "polars_join", "polars_join_asof", "polars_pivot",
                     "polars_rename", "polars_rolling", "polars_select", "polars_unnest", "polars_unpivot", "polars_with_columns", "polars_with_row_index"), BY_SHAPE),
}


# Whether a column that stands under an old name after the step is still the same quantity (items 645, 649). "Other meaning": a count, a rank, a spread, the statistics of `describe`, the
# names and values of an unpivot; the older explanation and the file are then not said of it. "Same": the quantity stays (also after a change of its values, which is told by the note
# "written before"), or the user's own formula decides what the column holds. Every registered action is in exactly one list; a new one fails
# `libs/transformer/tests/test_column_origin_of_every_action.py` until it is judged.
OTHER_MEANING = ("polars_count", "polars_cum_count", "polars_describe", "polars_null_count", "polars_rank", "polars_std", "polars_unpivot", "polars_var")
SAME_MEANING = (
    "modif_filter", "modif_join_where", "polars_all_horizontal", "polars_any_horizontal", "polars_bottom_k", "polars_cast", "polars_coalesce", "polars_cum_sum", "polars_drop",
    "polars_drop_nans", "polars_drop_nulls", "polars_dt_truncate", "polars_explode", "polars_fill_nan", "polars_fill_null", "polars_first", "polars_gather_every", "polars_group_by",
    "polars_group_by_dynamic", "polars_head", "polars_interpolate", "polars_join", "polars_join_asof", "polars_last", "polars_limit", "polars_list_join", "polars_list_slice", "polars_max",
    "polars_max_horizontal", "polars_mean", "polars_mean_horizontal", "polars_median", "polars_min", "polars_min_horizontal", "polars_pivot", "polars_quantile", "polars_remove",
    "polars_rename", "polars_reverse", "polars_rolling", "polars_round", "polars_sample", "polars_select", "polars_shift", "polars_slice", "polars_sort", "polars_str_extract",
    "polars_str_replace_all", "polars_str_split", "polars_str_splitn", "polars_str_strip_chars", "polars_sum", "polars_sum_horizontal", "polars_tail", "polars_top_k", "polars_unique",
    "polars_unnest", "polars_with_columns", "polars_with_row_index", "step_complete", "step_top_n_other")


def changed_values(step: Any, names: Sequence[str]) -> Tuple[Tuple[str, ...], bool]:
    """(the columns of a table holding `names` whose values the step changes or writes; whether that list can be short when the table has columns the recipe does not name).
    The names a step builds anew (`Flow.made`) are not repeated here."""
    action = step.get("action") if isinstance(step, Mapping) else None
    kind = CHANGES.get(action) if isinstance(action, str) else None
    if kind == EVERY_COLUMN:
        return tuple(names), True
    if kind == BY_SHAPE and action == action_names.GROUP_BY_DYNAMIC:
        return _listed(step.get("index_column")) or (), False
    if kind not in (ARGUMENT_COLUMNS, WRITTEN_COLUMN):
        return (), False
    written = written_names(step)
    if written or kind == WRITTEN_COLUMN:
        return written, False
    value = step.get("columns")
    texts = [value] if isinstance(value, str) else [t for t in value if isinstance(t, str)] if isinstance(value, list) else []
    if not any(is_pattern(t) for t in texts):
        return tuple(texts), False
    from utils.polars_types import columns_taken
    return tuple(dict.fromkeys(n for t in texts for n in (columns_taken(t, tuple(names)) if is_pattern(t) else (t,)))), True


@dataclass(frozen=True)
class Flow:
    """What a step does to the column NAMES of its table. `only`: the names that stay (None: all but `gone`); `gone`: the names taken away; `renamed`: (old, new); `made`: the names it writes
    anew (a name already there keeps being that column, D-0353); `lost`: why the app cannot follow the columns past this step (empty when it can); `join`: a step that brings the columns of
    another table (read by the caller)."""
    only: Optional[Tuple[str, ...]] = None
    gone: Tuple[str, ...] = ()
    renamed: Tuple[Tuple[str, str], ...] = ()
    made: Tuple[str, ...] = ()
    lost: str = ""
    join: bool = False


def _listed(value: Any) -> Optional[Tuple[str, ...]]:
    """Plain column names of an argument (a name or a list of names); None when it is absent, a pattern or something else."""
    if isinstance(value, str):
        value = [value]
    return plain_names(value) or None if value else None


def flow_of(step: Any, names: Sequence[str]) -> Flow:
    """The `Flow` of one step on a table that is known to hold at least `names` (patterns of `drop` and `select` are taken against them)."""
    action = step.get("action") if isinstance(step, Mapping) else None
    if not isinstance(action, str):
        return Flow(lost="a step without an action name")
    if action in JOINING:
        return Flow(join=True)
    if action in NAMES_KEPT:
        return Flow(made=written_names(step))
    if action == action_names.DESCRIBE:
        return Flow(made=("statistic",), lost="the step describe puts statistics in place of the values")
    if action == action_names.WITH_ROW_INDEX:
        return Flow(made=(str(step.get("name") or "index"),))
    if action == action_names.UNNEST:
        return Flow(gone=_listed(step.get("columns")) or (), lost="the step unnest makes columns whose names the recipe does not say")
    if action == action_names.PIVOT:
        return Flow(gone=(_listed(step.get("on")) or ()) + (_listed(step.get("values")) or ()), lost="the step pivot makes columns whose names come from the data")
    if action == action_names.UNPIVOT:
        index, on = _listed(step.get("index")) or (), _listed(step.get("on"))
        made = (str(step.get("variable_name") or "variable"), str(step.get("value_name") or "value"))
        return Flow(gone=on, made=made) if on else Flow(only=index, made=made)
    if action in (action_names.GROUP_BY_DYNAMIC, action_names.ROLLING):
        aggs = step.get("named_aggs")
        kept = (_listed(step.get("index_column")) or ()) + (_listed(step.get("group_by")) or ())
        return Flow(only=kept, made=tuple(aggs) if isinstance(aggs, Mapping) else ())
    effect = effect_of(step)
    if effect.kind == RENAME:
        return Flow(renamed=effect.pairs)
    if effect.kind == DROP:
        return Flow(gone=effect.columns)
    if effect.kind == SELECT:
        return Flow(only=effect.columns)
    if effect.kind == WRITES:
        return Flow(made=effect.written)
    if effect.kind == GROUP:
        return Flow(only=effect.columns, made=tuple(n for n in effect.written if n not in effect.columns))
    if action in (action_names.DROP, action_names.SELECT):                       # written as a pattern (`^...$`, `*`): taken against the known names
        from utils.polars_types import columns_taken
        value = step.get("columns" if action == action_names.DROP else "exprs")
        texts = [value] if isinstance(value, str) else [v for v in value if isinstance(v, str)] if isinstance(value, list) else []
        if texts:
            taken = tuple(dict.fromkeys(n for text in texts for n in (columns_taken(text, tuple(names)) if is_pattern(text) else (text,))))
            return Flow(gone=taken) if action == action_names.DROP else Flow(only=taken, lost="the step select takes columns by a pattern")
    return Flow(lost=f"the app cannot tell which columns the step {action} leaves ({effect.why})")


@dataclass(frozen=True)
class Effect:
    """One step as the walk reads it. `kind` is keeps, rename, drop, select, join or unread; `why` says why a step is unread."""
    kind: str
    action: str
    pairs: Tuple[Tuple[str, str], ...] = ()      # rename: (old name, new name)
    columns: Tuple[str, ...] = ()                # drop, select, cast; the group columns of a group-by
    written: Tuple[str, ...] = ()                # the names a compute step or a group-by writes
    left_keys: Tuple[str, ...] = ()              # join
    right_keys: Tuple[str, ...] = ()
    how: str = ""
    suffix: str = ""
    right: str = ""                              # the table id the join reads (`right_ingredient`)
    coalesce: bool = True                        # join: the right key columns are merged into the left keys (false: kept, side by side)
    why: str = ""


@dataclass(frozen=True)
class Source:
    """Where a predicted column comes from: `left` is the table at this step, `right` the table a join reads."""
    side: str
    name: str


@dataclass(frozen=True)
class PredictedColumn:
    """A column after the step. `sources` is one source, or two for a join key that both sides equate; `change` is None when the name is
    the source's name, else why it differs (rename, key under another name, suffix of a clash)."""
    name: str
    sources: Tuple[Source, ...]                  # empty: the column is made by the step (it has no source column)
    change: Optional[str] = None


def effect_of(step: Any) -> Effect:
    """Read one step. A step the list does not cover, or whose arguments cannot be read, is `unread` with the reason."""
    action = step.get("action") if isinstance(step, Mapping) else None
    if not isinstance(action, str):
        return Effect(UNREAD, "", why="the step has no action name")
    if action in join_keys.ROW_STEPS:
        return Effect(KEEPS, action)
    if action not in READINGS:                                                   # READINGS is the one source of what is read
        return Effect(UNREAD, action, why=f"the walk may not read the action {action} yet")
    if action == action_names.RENAME:
        mapping = step.get("mapping")
        if isinstance(mapping, Mapping) and mapping and all(isinstance(k, str) and isinstance(v, str) for k, v in mapping.items()):
            return Effect(RENAME, action, pairs=tuple((k, v) for k, v in mapping.items()))
        return Effect(UNREAD, action, why="the rename mapping is not a plain mapping of names")
    if action in (action_names.DROP, action_names.SELECT):
        names = plain_names(step.get("columns" if action == action_names.DROP else "exprs")) or None
        if names is None:
            return Effect(UNREAD, action, why="the columns are not a list of plain column names")
        return Effect(DROP if action == action_names.DROP else SELECT, action, columns=names)
    if action == action_names.WITH_COLUMNS:
        named = step.get("named_exprs")
        if isinstance(named, Mapping) and named and all(isinstance(k, str) and k for k in named):
            return Effect(WRITES, action, written=tuple(named))
        return Effect(UNREAD, action, why="named_exprs is not a mapping of column names")
    if action == action_names.CAST:
        names = plain_names(step.get("columns"))
        return Effect(CAST, action, columns=names) if names else Effect(UNREAD, action, why="the columns are not a list of plain column names")
    if action == action_names.GROUP_BY:
        by, aggs = plain_names(step.get("by")) or None, step.get("named_aggs", {})
        if by is None or "named_by" in step or not isinstance(aggs, Mapping) or not all(isinstance(k, str) and k for k in aggs):
            return Effect(UNREAD, action, why="the group columns or the named aggregates cannot be read as names")
        return Effect(GROUP, action, columns=by, written=tuple(aggs))
    if action == action_names.JOIN:
        how, right = step.get("how", "left"), step.get("right_ingredient")
        if how not in FOLLOWED_JOINS:
            return Effect(UNREAD, action, how=str(how), right=right if isinstance(right, str) else "", why=f"a join of kind {how!r} is not followed yet")
        left_keys, right_keys = join_keys.key_columns(step)
        if not isinstance(right, str) or not left_keys or len(left_keys) != len(right_keys):
            return Effect(UNREAD, action, why="the join has no readable key columns or no right table")
        coalesce = step.get("coalesce")
        if coalesce is not None and not isinstance(coalesce, bool):
            return Effect(UNREAD, action, how=str(how), right=right, why="the join option coalesce is not true or false")
        # absent or true: for a left, inner or semi join Polars merges the right keys into the left keys (checked on Polars 1.40.1); false keeps them
        return Effect(JOIN, action, left_keys=tuple(left_keys), right_keys=tuple(right_keys), how=how, suffix=join_keys.suffix_of(step), right=right,
                      coalesce=coalesce is not False)
    raise AssertionError(f"READINGS lists {action} but effect_of has no reading for it")      # a listed action without a reading is a bug of this module, never a silent unread


def not_yet_followed(effect: Effect) -> Optional[str]:
    """The kind of join (`how`) when this effect is a `polars_join` step of a kind the app cannot YET follow (D-0452), else None. A self-join is decided by the walk, not here."""
    if effect.kind == UNREAD and effect.action == action_names.JOIN and effect.how and effect.how not in FOLLOWED_JOINS:
        return effect.how
    return None


def predict(effect: Effect, before: Plan, right: Optional[Plan]) -> Tuple[PredictedColumn, ...]:
    """The columns after a read step, from the columns before (and the right table's, for a join). Polars semantics, stated once:
    a rename is simultaneous; a select keeps the order written; a left, inner or semi join keeps the table's columns and merges each right key into
    its left key; with `coalesce: false` the right keys are kept (with the suffix on a clash) instead of merged; a left or inner join also copies the other right columns, with the suffix when the table at this step already has the name (a semi join copies none)."""
    left = [Source("left", n) for n in before.names]
    if effect.kind == KEEPS:
        return tuple(PredictedColumn(n, (Source("left", n),)) for n in before.names)
    if effect.kind == RENAME:
        mapping = dict(effect.pairs)
        return tuple(PredictedColumn(mapping.get(n, n), (Source("left", n),), CHANGE_RENAME if mapping.get(n, n) != n else None) for n in before.names)
    if effect.kind == DROP:
        gone = set(effect.columns)
        return tuple(PredictedColumn(n, (Source("left", n),)) for n in before.names if n not in gone)
    if effect.kind == SELECT:
        return tuple(PredictedColumn(n, (Source("left", n),)) for n in effect.columns if before.has(n))
    if effect.kind == WRITES:
        written = set(effect.written)
        kept = [PredictedColumn(n, (Source("left", n),), CHANGE_RECOMPUTE if n in written else None) for n in before.names]
        return tuple(kept) + tuple(PredictedColumn(n, ()) for n in effect.written if not before.has(n))
    if effect.kind == CAST:
        cast_names = set(effect.columns)
        return tuple(PredictedColumn(n, (Source("left", n),), CHANGE_CAST if n in cast_names else None) for n in before.names)
    if effect.kind == GROUP:
        grouped = [PredictedColumn(n, (Source("left", n),), CHANGE_GROUP_KEY) for n in effect.columns if before.has(n)]
        aggregated = [PredictedColumn(n, (Source("left", n),), CHANGE_AGGREGATE) if before.has(n) and n not in effect.columns else PredictedColumn(n, ())
                      for n in effect.written if n not in effect.columns]
        return tuple(grouped) + tuple(aggregated)
    assert effect.kind == JOIN and right is not None
    keys = dict(zip(effect.right_keys, effect.left_keys))              # right key -> left key
    merged: Dict[str, str] = {lk: rk for rk, lk in keys.items()}      # left key -> right key
    out: List[PredictedColumn] = []
    for source in left:
        rk = merged.get(source.name)
        if rk is not None and right.has(rk) and effect.coalesce:
            out.append(PredictedColumn(source.name, (source, Source("right", rk)), CHANGE_KEY_OTHER_NAME if rk != source.name else None))
        else:
            out.append(PredictedColumn(source.name, (source,)))
    if effect.how in NO_COPY_JOINS:                                    # semi: the first table's columns only; nothing of the second table is copied, nothing is renamed
        return tuple(out)
    taken = set(before.names)
    for name in right.names:
        if name in keys and effect.coalesce:       # coalesce false: the right key is kept like any other right column (Polars: `k_right` when the left has `k`)
            continue
        renamed = name + effect.suffix if name in taken else name
        out.append(PredictedColumn(renamed, (Source("right", name),), CHANGE_SUFFIX if renamed != name else None))
    return tuple(out)


def agreement_problem(effect: Effect, predicted: Sequence[PredictedColumn], before: Plan, right: Optional[Plan], actual: Plan) -> Optional[str]:
    """None when the prediction equals the engine's plan after the step (the same names, and for every column the type its source has);
    else one plain sentence saying where they differ. A join whose key columns are missing is a problem too."""
    if effect.kind == JOIN:
        assert right is not None
        absent = [k for k in effect.left_keys if not before.has(k)] + [k for k in effect.right_keys if not right.has(k)]
        if absent:
            return f"the join names key columns {absent} that the tables do not have"
    names = [p.name for p in predicted]
    if len(set(names)) != len(names):
        return "the reading gives one name to two columns"
    if set(names) != set(actual.names):
        missing, extra = sorted(set(names) - set(actual.names)), sorted(set(actual.names) - set(names))
        return f"the reading expects the columns {missing} that the plan does not have and the plan has {extra} that the reading does not expect"
    if effect.kind in (CAST, GROUP) and any(not before.has(n) for n in effect.columns):
        return f"the step names columns {[n for n in effect.columns if not before.has(n)]} that the table does not have"
    for p in predicted:
        if not p.sources or p.change in VALUE_CHANGES:               # made by the step, or a column whose values or type the step writes: the plan decides
            continue
        first = p.sources[0]
        expected = (before if first.side == "left" else right).type_of(first.name)  # type: ignore[union-attr]
        if actual.type_of(p.name) != expected:
            return f"the column {p.name!r} has the type {actual.type_of(p.name)} in the plan and the reading expects {expected}"
    return None


def unread_pairs(before: Plan, after: Plan) -> Tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]:
    """What the plan alone shows across a step the walk may not read: (names kept with the same type, names kept with another type,
    names that vanished, names that appeared). Only the plan: nothing is said of what the step did to the values."""
    kept = tuple(n for n in before.names if after.has(n) and after.type_of(n) == before.type_of(n))
    retyped = tuple(n for n in before.names if after.has(n) and after.type_of(n) != before.type_of(n))
    vanished = tuple(n for n in before.names if not after.has(n))
    created = tuple(n for n in after.names if not before.has(n))
    return kept, retyped, vanished, created
