# @deps
# provides: function:readers_notice, function:computes_over_rows, function:text_over_rows, function:row_by_row, function:worked_out_over_rows, const:AGGREGATING_ACTIONS, const:OVER_ROWS_ACTIONS, const:KEEPS_SOME_ROWS_ACTIONS, const:OVER_ROWS_SENTENCE, const:AFTER_KEEP_SENTENCE, const:AFTER_COMPLETE_SENTENCE
# consumes: libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/action_names.py (UNIQUE, GROUP_BY, FILTER, COMPLETE)
# consumed_by: app/modules/audit_try.py (panel_model: the lines "who reads this place" of the trial panel), app/modules/incomplete_removal.py (worked_out_over_rows)
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (sections 8.2, 9.3), D-1456, D-1469, D-1475, D-1520, D-1521
# @end_deps
"""Who reads a place, said before a step is added there (DESIGN 9.3; D-1456, D-1469, D-1475, D-1520, D-1521). Pure: no Shiny, no table is read; it asks the recipe graph and the steps it holds.

The screen informs and refuses nothing. For each place a step would be written at, the lines say (all words PROVISIONAL):
  - the plots that read the place directly and the plots built from tables below it (a step at a place reaches every descendant, D-1475);
  - when the place is a named T2 or T3 of a table that joined tables are built from: joins read the tier 1 of a table, never its named places (A.1, D-0344);
  - when the place already removes duplicate rows (P3; only a `polars_unique` after the last join on the way counts, because a join builds new rows): a later filter on a column that differs between the rows of one sample acts on the row that was kept;
  - D-0820, D-0821: a value computed over rows before the place still includes the removed rows; a removal after head, sample or unique brings no other row in (row filters only);
  - when the place comes after an aggregation and the step is a row filter (P1, D-1520, D-1521): the numbers already computed are not computed again;
  - when the place comes after `step_complete` and the step is a row filter: the lines it added were made before, so they are not made again from what is left.
"""
from __future__ import annotations

import ast
import re
from typing import Callable, Iterable, List, Tuple

from utils.entity_words import EntityWords
from utils import action_names
from utils.recipe_graph import RecipeGraph
from utils.recipe_tiers import NAMED_KINDS

# The actions after which a row filter does not change the numbers the aggregation made (D-1520). PROVISIONAL list; widen here.
AGGREGATING_ACTIONS = frozenset({action_names.GROUP_BY, action_names.GROUP_BY_DYNAMIC, action_names.ROLLING, action_names.TOP_N_OTHER})

# D-0820 (PROVISIONAL list; widen here): steps that write a value computed over the rows of the table. An action that does it by its name, and the expressions of `polars_with_columns` and
# `polars_select` that do it by a call (a z-score, a mean, a rank). The aggregations (`AGGREGATING_ACTIONS`) are told by the line of D-1520 and are not repeated here.
OVER_ROWS_ACTIONS = frozenset({action_names.CUM_SUM, action_names.CUM_COUNT, action_names.RANK})
# A call that reads other rows of the column. `.list.sum()` and `.arr.*` work inside one row and are not matched (lookbehind). Text heuristic, PROVISIONAL: `.claude/design/current_limits.md`.
_OVER_ROWS_CALL = re.compile(r"(?<!\.list)(?<!\.arr)\.(mean|median|std|var|sum|min|max|quantile|rank|count|len|n_unique|skew|kurtosis|mode|diff|first|last|arg_max|arg_min"
                             r"|is_duplicated|is_unique|is_first_distinct|is_last_distinct|cum_\w+|rolling_\w+|ewm_\w+|over)\(")
_FILL_STRATEGY = re.compile(r"fill_null\([^)]*strategy\s*=\s*['\"](mean|median|forward|backward|min|max)['\"]")
_FILL_STRATEGIES = frozenset({"mean", "median", "forward", "backward", "min", "max"})
# D-0821 (PROVISIONAL list): steps that keep some rows by position, by chance or by first match; a removal after them does not bring other rows in.
KEEPS_SOME_ROWS_ACTIONS = (action_names.POSITION_ACTIONS - {action_names.WITH_ROW_INDEX}) | {action_names.SAMPLE, action_names.UNIQUE, action_names.TOP_K, action_names.BOTTOM_K}

OVER_ROWS_SENTENCE = ("A value computed from all the rows before this place (a mean, a z-score, a rank) still includes the rows you remove here. "
                      "The value is not computed again.")                                   # D-0820, PROVISIONAL
AFTER_KEEP_SENTENCE = ("This place comes after a step that keeps only some of the rows (head, sample or unique). Removing rows here does not bring other rows in "
                       "in their place.")                                                    # D-0821, PROVISIONAL
AFTER_COMPLETE_SENTENCE = ("A recipe step before this place added a line for each missing combination. After your removal these lines are not made again: "
                           "a combination that you remove here gets no line, and your condition also acts on the added lines (their other columns are empty).")   # PROVISIONAL

_JOIN_ACTIONS = frozenset({action_names.JOIN, action_names.JOIN_ASOF, action_names.JOIN_WHERE})

NO_PLOT = "No plot reads this place or a table built from it: no figure changes."


def _names(items: Iterable[str], name_of: Callable[[str], str]) -> str:
    return ", ".join(name_of(i) for i in items)


def _steps_up_to(graph: RecipeGraph, place: str) -> List[dict]:
    """The steps the place runs: its own and those of every place it is built from (the order of the graph), as dictionaries."""
    out: List[dict] = []
    for node_id in [*graph.lineage_back(place), place]:
        out.extend(s for s in graph.node(node_id).steps if isinstance(s, dict))
    return out


def _steps_after_last_join(steps: List[dict]) -> List[dict]:
    """The steps that decide what the ROWS of the place are: those after the last join on the way (a join builds new rows, so a `polars_unique` of an ingredient says nothing about them; Review S5, finding A)."""
    last = -1
    for i, s in enumerate(steps):
        if s.get("action") in _JOIN_ACTIONS:
            last = i
    return steps[last + 1:]


def computes_over_rows(step: dict) -> bool:
    """True when the step writes a value computed over rows: an action of `OVER_ROWS_ACTIONS`, or an expression of `polars_with_columns` or `polars_select` that calls a mean, std, rank, a cumulative
    function or `over` (D-0820). A heuristic on the text of the expression (PROVISIONAL); it informs only."""
    action = step.get("action")
    if action in OVER_ROWS_ACTIONS:
        return True
    if action == action_names.FILL_NULL and step.get("strategy") in _FILL_STRATEGIES:
        return True
    if action == action_names.WITH_COLUMNS and isinstance(step.get("named_exprs"), dict):
        texts = list(step["named_exprs"].values())
    elif action == action_names.SELECT and isinstance(step.get("exprs"), (list, tuple)):
        texts = list(step["exprs"])
    else:
        return False
    return any(isinstance(t, str) and text_over_rows(t) for t in texts)


def text_over_rows(text: str) -> bool:
    """True when a formula reads other rows of a column (the calls and fill strategies above; the same heuristic, PROVISIONAL)."""
    return bool(_OVER_ROWS_CALL.search(text) or _FILL_STRATEGY.search(text))


# The proof that a step works ROW BY ROW: each row it gives comes from one row it reads, and what it writes there is worked out from that row alone. Everything not listed here is taken to
# be worked out over rows or to choose rows by looking at others, so that "does not count the removed rows" is never said on a guess (question 609). PROVISIONAL lists.
_ROW_ACTIONS = frozenset({action_names.SELECT, action_names.DROP, action_names.WITH_COLUMNS, action_names.CAST, action_names.RENAME, action_names.SORT, action_names.FILTER, action_names.REMOVE,
                          action_names.DROP_NULLS, action_names.DROP_NANS, action_names.FILL_NULL, action_names.UNPIVOT, action_names.UNNEST, action_names.EXPLODE, action_names.STR_STRIP_CHARS,
                          action_names.STR_REPLACE_ALL, action_names.STR_SPLIT, action_names.STR_SPLITN, action_names.STR_EXTRACT, action_names.ROUND, action_names.COALESCE, action_names.JOIN})
_ROW_JOINS = frozenset({"inner", "left", "cross"})          # a semi, anti, right or full join keeps or adds rows by what the other table holds
# The functions of `pl` and the methods of an expression that read one row. A column given to a function of `pl` or to a method that PAIRS it row with row (_PAIRS_COLUMNS) is read row by row;
# any other method reads the values written in the formula only, since a column given to it may be read as a whole (`is_in`, `replace`, `str.replace_many`, `str.contains_any`).
# Inside `.str`, `.list`, `.arr`, `.dt` and `.struct` a method reads one value of one row, but `.str.join` and `.str.concat`.
_ROW_FUNCTIONS = frozenset({"col", "lit", "when", "all", "exclude", "format", "concat_str", "concat_list", "coalesce", "struct", "date", "datetime",
                            "all_horizontal", "any_horizontal", "sum_horizontal", "min_horizontal", "max_horizontal", "mean_horizontal"})
_ROW_METHODS = frozenset({"when", "then", "otherwise", "alias", "cast", "round", "floor", "ceil", "abs", "clip", "log", "log10", "log1p", "exp", "sqrt", "pow", "is_null", "is_not_null",
                          "is_nan", "is_not_nan", "is_finite", "is_in", "is_between", "fill_null", "fill_nan", "replace", "replace_strict", "and_", "or_", "not_", "eq", "ne", "lt", "gt",
                          "le", "ge", "add", "sub", "mul", "truediv", "floordiv", "mod"})
_WITHIN_A_VALUE = frozenset({"str", "list", "arr", "dt", "struct", "cat", "bin", "name"})
_PAIRS_COLUMNS = frozenset({"when", "then", "otherwise", "and_", "or_", "eq", "ne", "lt", "gt", "le", "ge", "add", "sub", "mul", "truediv", "floordiv", "mod", "pow", "fill_null",
                            "fill_nan", "clip", "is_between"})
_TAKES_A_COLLECTION = frozenset({"is_in", "replace_many", "contains_any", "extract_many", "find_many"})    # a single string given to one of these NAMES a column
_GUESS_FROM_THE_COLUMN = {"to_date": "format", "to_datetime": "format", "to_time": "format", "strptime": "format", "json_decode": "dtype"}    # guessed from the whole column when not written
_NOT_FORMULAS = frozenset({"comment", "description", "why", "ui_label"})


def _written(node) -> bool:
    """True when an argument is a value written in the formula: no column is named and nothing is computed (`pl.lit` of a written value and a data type of `pl` are written values)."""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
        return all(_written(e) for e in node.elts)
    if isinstance(node, ast.Dict):
        return all(k is not None and _written(k) for k in node.keys) and all(_written(v) for v in node.values)
    if isinstance(node, ast.UnaryOp):
        return _written(node.operand)
    if isinstance(node, ast.Attribute):
        return isinstance(node.value, ast.Name) and node.value.id == "pl"
    if isinstance(node, ast.Call):
        return (isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "pl" and node.func.attr == "lit"
                and all(_written(a) for a in node.args))
    return False


def _arguments_stay_in_the_row(method: str, call: ast.Call, within_a_value: bool) -> bool:
    values = [*call.args, *(k.value for k in call.keywords)]
    if method in _GUESS_FROM_THE_COLUMN and not call.args and _GUESS_FROM_THE_COLUMN[method] not in {k.arg for k in call.keywords}:
        return False
    if method == "get_categories":
        return False
    if not within_a_value and method in _PAIRS_COLUMNS:
        return True
    if method in _TAKES_A_COLLECTION and any(isinstance(v, ast.Constant) and isinstance(v.value, str) for v in call.args[:1]):
        return False
    return all(_written(v) for v in values)


def _formula_row_by_row(text: str) -> bool:
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except (SyntaxError, ValueError, RecursionError):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        chain, part = [], node.func
        while isinstance(part, (ast.Attribute, ast.Call)):
            if isinstance(part, ast.Attribute):
                chain.append(part.attr)
                part = part.value
            else:
                part = part.func
        if not chain or not isinstance(part, ast.Name):
            return False
        if part.id == "pl" and len(chain) == 1:
            if chain[0] not in _ROW_FUNCTIONS:
                return False
        else:
            within = any(name in _WITHIN_A_VALUE for name in chain[1:])
            if within and "str" in chain[1:] and chain[0] in ("join", "concat"):
                return False
            if not within and chain[0] not in _ROW_METHODS:
                return False
            if not _arguments_stay_in_the_row(chain[0], node, within):
                return False
        if chain[0] == "fill_null" and any(k.arg == "strategy" for k in node.keywords):
            return False
    return True


def _texts_of(value) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            if key not in _NOT_FORMULAS:
                yield from _texts_of(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _texts_of(item)


def row_by_row(step: dict) -> bool:
    """True only when the step is one of those that work row by row (above): its action is listed, a join keeps rows by one side, a fill takes a written value and every formula calls only
    functions that read one row."""
    action = step.get("action")
    if action not in _ROW_ACTIONS:
        return False
    if action == action_names.JOIN and str(step.get("how") or "inner") not in _ROW_JOINS:
        return False
    if action == action_names.FILL_NULL and step.get("strategy") is not None:
        return False
    return all(_formula_row_by_row(t) for t in _texts_of(step) if "pl." in t or "cs." in t)


def worked_out_over_rows(graph: RecipeGraph, place: str) -> bool:
    """True when a step that the place runs, or a place it is built from runs, is not proved to work row by row: a value or a choice of rows may have been made there before a removal
    at this place."""
    return not all(row_by_row(s) for s in _steps_up_to(graph, place))


def readers_notice(graph: RecipeGraph, places: Iterable[str], name_of: Callable[[str], str], kind_is_filter: bool = True, entity: EntityWords = EntityWords()) -> Tuple[str, ...]:
    """One block of plain lines for each place: who reads it (plots), what joins do not read, and the two pitfalls of a place that is already deduplicated or aggregated. A place the graph
    does not have is skipped (the engine's own error says so). `name_of(node id)` writes a place or a plot (`P:<id>`) as the lineage panel does."""
    lines: List[str] = []
    for place in dict.fromkeys(places):
        if not graph.has_node(place):
            continue
        shown = name_of(place)
        plots = graph.plots_reading(place)
        direct = [p for p in plots if graph.plot_from(p) == place]
        below = [p for p in plots if p not in direct]
        if not plots:
            lines.append(f"{shown}: {NO_PLOT}")
        else:
            parts = []
            if direct:
                parts.append(f"read it directly: {_names((f'P:{p}' for p in direct), name_of)}")
            if below:
                parts.append(f"are built from tables below it: {_names((f'P:{p}' for p in below), name_of)}")
            lines.append(f"{shown}: a step here changes every plot that reads it or is built from it. Plots that " + "; plots that ".join(parts) + ".")
        node = graph.node(place)
        if node.kind in NAMED_KINDS:
            t1 = f"T1:{node.table}"
            joined = [c for c in graph.children(t1) if graph.node(c).kind == "T1" and graph.node(c).table != node.table]
            if joined:
                lines.append(f"{shown}: joins read the tier 1 of a table, not this place. {_names(joined, name_of)} are built from {name_of(t1)} and do not change with a step here; "
                             f"to change every table built from it, add the step at {name_of(t1)}.")
        steps = _steps_up_to(graph, place)
        if any(s.get("action") == action_names.UNIQUE for s in _steps_after_last_join(steps)):
            lines.append(f"{shown}: this place already keeps one row for each combination the earlier step named (it removes duplicate rows). A filter on a column that differs between the rows "
                         "that were removed acts only on the row that was kept.")
        if kind_is_filter and any(s.get("action") in AGGREGATING_ACTIONS for s in steps):
            lines.append(f"{shown}: this place comes after an aggregation. Numbers already computed (counts, intervals, labels) are not computed again by a step here. To remove {entity.plural}, use an earlier place; "
                         "to remove a whole group from the figure, a place just before the plot is right.")
        if kind_is_filter and any(computes_over_rows(s) for s in steps):
            lines.append(f"{shown}: {OVER_ROWS_SENTENCE}")
        if kind_is_filter and any(s.get("action") in KEEPS_SOME_ROWS_ACTIONS for s in steps):
            lines.append(f"{shown}: {AFTER_KEEP_SENTENCE}")
        if kind_is_filter and any(s.get("action") == action_names.COMPLETE for s in steps):
            lines.append(f"{shown}: {AFTER_COMPLETE_SENTENCE}")
    return tuple(lines)
