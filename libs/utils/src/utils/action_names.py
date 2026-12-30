# engine: python-polars (the names of the Polars actions that code outside the registry spells)
"""The names of registered actions that code outside the registry has to spell (spec R4, decision DEC31).

An action name written as a string in a consumer (the audit translator, the assembler, the checker) goes
stale when the action is renamed. Consumers read the name from here instead; a test in `libs/transformer` fails when a
constant names no registered action, and when a registered name of the new vocabulary is spelled as a string outside
the registry. The constants live in `libs/utils` (Tier 1) so that libraries that may not import `transformer`
(`test_lab`) can read them.

Only names that a consumer needs are listed; add one with its first consumer.

# @deps
# provides: constant:JOIN, constant:SELECT, constant:DROP, constant:WITH_COLUMNS, constant:FILTER, constant:CAST,
#           constant:STR_STRIP_CHARS, constant:STR_REPLACE_ALL, constant:UNIQUE, constant:DROP_NULLS, constant:SORT, constant:SAMPLE, constant:JOIN_ASOF, constant:JOIN_WHERE, constant:GROUP_BY, constant:GROUP_BY_DYNAMIC, constant:ROLLING, constant:TOP_N_OTHER, constant:LIST_JOIN, constant:COMPLETE, constant:REVERSE, constant:INTERPOLATE, constant:ALL_HORIZONTAL, constant:ANY_HORIZONTAL, constant:MAX_HORIZONTAL, constant:MEAN_HORIZONTAL, constant:MIN_HORIZONTAL, constant:SUM_HORIZONTAL, constant:DT_TRUNCATE, constant:LIST_SLICE, constant:COLUMNWISE, constant:HEAD, constant:TAIL, constant:SLICE,
#           constant:REMOVE, constant:RENAME, constant:LIMIT, constant:GATHER_EVERY, constant:WITH_ROW_INDEX, constant:SUM, constant:CUM_SUM, constant:CUM_COUNT, constant:RANK, constant:FILL_NULL, constant:TOP_K, constant:BOTTOM_K, constant:DROP_NANS, constant:PIVOT, constant:UNPIVOT, constant:UNNEST, constant:DESCRIBE, constant:QUANTILE, constant:SHIFT, constant:FILL_NAN, constant:POSITION_ACTIONS, constant:REMOVED_ACTIONS, constant:TIER1_ONLY
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/contract_migration.py, libs/utils/src/utils/key_drop.py, libs/transformer/tests/test_action_names.py,
#              libs/utils/src/utils/t3_translator.py, libs/utils/src/utils/build_failure.py, libs/transformer/src/transformer/data_assembler.py,
#              libs/transformer/src/transformer/data_wrangler.py
# doc: .claude/design/recipe_format_spec.md (R4)
# @end_deps
"""
JOIN = "polars_join"
SELECT = "polars_select"
DROP = "polars_drop"
WITH_COLUMNS = "polars_with_columns"
CAST = "polars_cast"
STR_STRIP_CHARS = "polars_str_strip_chars"
STR_REPLACE_ALL = "polars_str_replace_all"
UNIQUE = "polars_unique"
DROP_NULLS = "polars_drop_nulls"
FILTER = "modif_filter"
SORT = "polars_sort"
SAMPLE = "polars_sample"
JOIN_ASOF = "polars_join_asof"
REMOVE = "polars_remove"
RENAME = "polars_rename"
JOIN_WHERE = "modif_join_where"
GROUP_BY = "polars_group_by"
GROUP_BY_DYNAMIC = "polars_group_by_dynamic"
ROLLING = "polars_rolling"
TOP_N_OTHER = "step_top_n_other"
COMPLETE = "step_complete"
HEAD = "polars_head"
TAIL = "polars_tail"
SLICE = "polars_slice"
LIMIT = "polars_limit"
GATHER_EVERY = "polars_gather_every"
WITH_ROW_INDEX = "polars_with_row_index"
TOP_K = "polars_top_k"
SUM = "polars_sum"
CUM_SUM = "polars_cum_sum"
CUM_COUNT = "polars_cum_count"
RANK = "polars_rank"
FILL_NULL = "polars_fill_null"
BOTTOM_K = "polars_bottom_k"
DROP_NANS = "polars_drop_nans"
PIVOT = "polars_pivot"
UNPIVOT = "polars_unpivot"
UNNEST = "polars_unnest"
EXPLODE = "polars_explode"
LIST_JOIN = "polars_list_join"
STR_SPLIT = "polars_str_split"
STR_SPLITN = "polars_str_splitn"
STR_EXTRACT = "polars_str_extract"
ROUND = "polars_round"
COALESCE = "polars_coalesce"
DESCRIBE = "polars_describe"
QUANTILE = "polars_quantile"
SHIFT = "polars_shift"
FILL_NAN = "polars_fill_nan"
REVERSE = "polars_reverse"
INTERPOLATE = "polars_interpolate"
ALL_HORIZONTAL = "polars_all_horizontal"
ANY_HORIZONTAL = "polars_any_horizontal"
MAX_HORIZONTAL = "polars_max_horizontal"
MEAN_HORIZONTAL = "polars_mean_horizontal"
MIN_HORIZONTAL = "polars_min_horizontal"
SUM_HORIZONTAL = "polars_sum_horizontal"
DT_TRUNCATE = "polars_dt_truncate"
LIST_SLICE = "polars_list_slice"
# The casts, fills, text steps and rounding: one call on each column of `columns` on its own, so that the step run on one of its columns does to that column
# exactly what the whole step does (the search for a failing step, `utils.build_failure`).
COLUMNWISE = (CAST, FILL_NULL, FILL_NAN, ROUND, STR_STRIP_CHARS, STR_REPLACE_ALL, STR_EXTRACT, STR_SPLIT, STR_SPLITN)

# Removed action names and what replaces them: refused, with the replacement and the reason (never run, no alias).
REMOVED_ACTIONS = {
    "polars_join_where": {"use": JOIN_WHERE, "why": "the action fixes the order of the rows of its result, which Polars does not, so it is not exactly Polars"},
}

# Actions whose result depends on the position of a row (the checker advice ST13 looks for a stated order before them).
POSITION_ACTIONS = frozenset({HEAD, TAIL, SLICE, LIMIT, GATHER_EVERY, WITH_ROW_INDEX})

# The actions an AUDIT step may be (D-0322, "a filter, a column drop or a removal by key", PROVISIONAL list: the ONE place to widen it). A removal by key is
# not an action of its own: it is `modif_filter` on the entity-key column with `ne` or `not_in` (what the HOME audit writes for an `exclusion_row`,
# `utils/t3_translator.py`).
AUDIT_ACTIONS = (FILTER, DROP, DROP_NULLS, DROP_NANS)

# Actions that are allowed only in tier 1 (spec ST05).
TIER1_ONLY = frozenset({JOIN, JOIN_ASOF, JOIN_WHERE})

ALL = {name: value for name, value in globals().items() if name.isupper() and isinstance(value, str)}
