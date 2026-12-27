# engine: python-polars (counts, per id, the lines of a counting table before and after a removal)
"""What a removal takes away from a figure (items 615, 628, 632, 643, 651, 652; words PROVISIONAL).

The problem: a condition such as "plasmid name equals IncX1" removes every line of the samples without that plasmid, the figure then reads 100 % and nothing under it says why. What this module
protects: the reader of the figure. It only informs; it blocks nothing and asks nothing.

For ONE figure the counting table is found: the table the figure reads when it holds the sample id, else the nearest table above it that does (a figure of counts has no id). The steps the recipe runs
on that table before it first groups the lines are run on it too, so that a sample the recipe itself leaves out is never told as lost. Before and after the removal that table gives:
`gone` (ids with no line left), `fewer` (ids that stay but lose lines). When it cannot be told (no table with the id, a step written between that table and the figure, a recipe step that cannot be
run on it) the figure says so and no number is made up. The plot's own `filters` are applied to the counting table when it is the table the figure reads. When a step that can take rows out
comes after the counting table (the recipe groups the lines and then keeps some groups, an audit step is applied at the grouped table, or the plot filters the grouped table), which ids the figure
shows cannot be told exactly, and it says so: never "no longer counted" for an id the figure did not show. A sentence is said only when it is true.

Pure: no Shiny, no file. The tables are handed in by the caller.

# @deps
# provides: class:FigureFacts, function:figure_facts, function:facts_of_tables, function:no_value_count, function:plot_filtered, function:added_lines_removed, function:trial_lines, function:figure_records, function:heading_warning, class:Line
# consumes: app/modules/audit_readers.py (AGGREGATING_ACTIONS), libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/action_names.py (the action names), libs/utils/src/utils/entity_words.py (EntityWords), libs/utils/src/utils/missing_values.py (na_choice_texts, keep_missing), libs/utils/src/utils/filter_values.py (filter_condition)
# consumed_by: app/modules/steps_effect.py, app/modules/audit_try.py, app/handlers/audit_stack.py, app/tests/test_removal_facts.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Collection, List, Mapping, Optional, Sequence, Tuple

import polars as pl

from app.modules.audit_readers import AGGREGATING_ACTIONS
from utils import action_names as A
from utils.entity_words import EntityWords
from utils.filter_values import HAS_VALUE, FilterValueError, filter_condition
from utils.missing_values import keep_missing, na_choice_texts
from utils.na_choice import na_of
from utils.recipe_graph import RecipeGraph

NO_ID = "no_id"                  # no table of the figure's path holds a sample id
STEP_BETWEEN = "step_between"    # an audit step is written between the counting table and the figure
NOT_RUN = "not_run"              # a step of the recipe could not be run on the counting table, or a table could not be read
ROWS_AFTER = "rows_after"        # something after the counting table can take rows out, so which ids the figure shows is not known

# The actions after which every group of the lines is still there (lines may be added, renamed or re-valued, never taken out). A step not named here may take rows out: "cannot tell". A join keeps
# them only as a left join.
_KEEPS_EVERY_LINE = frozenset({
    A.GROUP_BY, A.GROUP_BY_DYNAMIC, A.COMPLETE, A.TOP_N_OTHER, A.SORT, A.REVERSE, A.RENAME, A.CAST, A.DROP, A.WITH_COLUMNS,
    A.WITH_ROW_INDEX, A.FILL_NULL, A.FILL_NAN, A.INTERPOLATE, A.SHIFT, A.RANK, A.ROUND, A.CUM_SUM, A.CUM_COUNT, A.COALESCE,
    A.ALL_HORIZONTAL, A.ANY_HORIZONTAL, A.MAX_HORIZONTAL, A.MEAN_HORIZONTAL, A.MIN_HORIZONTAL, A.SUM_HORIZONTAL, A.UNNEST, A.EXPLODE,
    A.UNPIVOT, A.DT_TRUNCATE, A.LIST_JOIN, A.LIST_SLICE, A.STR_EXTRACT, A.STR_REPLACE_ALL, A.STR_SPLIT, A.STR_SPLITN,
    A.STR_STRIP_CHARS,
})


@dataclass(frozen=True)
class FigureFacts:
    """`column`: the id column counted; `before`/`after`: the numbers of different ids; `gone`: the ids with no line left; `fewer`: the ids that stay with fewer lines (all of them, sorted).
    `why` is set instead (one of the words above) when nothing can be told."""
    plot: str
    column: str = ""
    before: int = 0
    after: int = 0
    gone: Tuple[str, ...] = ()
    fewer: Tuple[str, ...] = ()
    why: str = ""


def facts_of_tables(plot: str, before: Any, after: Any, column: str, held: Sequence[str]) -> FigureFacts:
    """The facts of one counting table before and after. `held`: the columns of the table before any step of the recipe was run on it; a LINE is told by its values in those, so that a value the
    recipe computes afterwards (the number of samples of a country) does not make every line another one. A line that the recipe replaces by another one (a placeholder for "nothing reported")
    is a lost line, although the id keeps as many lines as before."""
    try:
        shared = [c for c in held if c in before.collect_schema().names() and c in after.collect_schema().names()]

        def lines(lazy: Any) -> Any:
            return lazy.with_columns(pl.col(column).cast(pl.String).alias("_id")).drop_nulls("_id").group_by(["_id", *[c for c in shared if c != column]]).len("_n")

        keys = ["_id", *[c for c in shared if c != column]]
        first, last = lines(before).collect(), lines(after).collect()
        ids = set(first["_id"].to_list())
        kept = set(last["_id"].to_list())
        lost = first.join(last, on=keys, how="left", nulls_equal=True, suffix="_after").filter(pl.col("_n_after").is_null() | (pl.col("_n_after") < pl.col("_n")))
    except pl.exceptions.PolarsError:
        return FigureFacts(plot, column, why=NOT_RUN)
    gone = tuple(sorted(ids - kept))
    fewer = tuple(sorted(set(lost["_id"].to_list()) & kept))
    return FigureFacts(plot, column, before=len(ids), after=len(ids) - len(gone), gone=gone, fewer=fewer)


def _leading(steps: Sequence[Any]) -> List[dict]:
    """The steps of a place before the first one that groups the lines."""
    out: List[dict] = []
    for step in steps:
        if not isinstance(step, dict):
            continue
        if step.get("action") in AGGREGATING_ACTIONS:
            break
        out.append(step)
    return out


def _may_take_rows(step: Any) -> bool:
    action = step.get("action") if isinstance(step, dict) else None
    if action == A.JOIN:
        return step.get("how") != "left"
    return action not in _KEEPS_EVERY_LINE


def plot_filtered(lazy: Any, filters: Sequence[dict]) -> Any:
    """The plot's `filters` as the plot engine applies them (`viz_factory`: typed values, the rows with no value as `na` says)."""
    schema = lazy.collect_schema()
    for f in filters:
        column = f.get("column")
        if column is None:
            continue
        condition = filter_condition(column, f.get("op", "eq"), f.get("value"), schema.get(column) or f.get("dtype"), f.get("closed", "both"))
        lazy = lazy.filter(keep_missing(condition, column, na_of(f)))
    return lazy


def figure_facts(graph: RecipeGraph, plot: str, pair: Callable[[str], Tuple[Any, Any]], run_steps: Callable[[str, Any, List[dict]], Any], id_columns: Sequence[str],
                 written_at: Collection[str], filters: Sequence[dict] = ()) -> FigureFacts:
    """The facts of the figure `plot`. `pair(node)`: the table of a node before and after the removal; `run_steps(node, table, steps)`: the steps of the place `node` run on a table;
    `written_at`: the places the removal is written at; `filters`: the plot's own `filters`."""
    if not id_columns:
        return FigureFacts(plot, why=NO_ID)
    child = f"P:{plot}"
    places = set(graph.places())
    passed: List[str] = []           # the places between the counting table and the figure, the nearest to the table last
    try:
        queue = [(child, p) for p in graph.parents(child)]
        seen: set = set()
        while queue:
            below, node = queue.pop(0)
            if node in seen:
                continue
            seen.add(node)
            before, after = pair(node)
            names = before.collect_schema().names()
            column = next((c for c in id_columns if c in names and c in after.collect_schema().names()), None)
            if column is None:
                passed.append(node)
                queue.extend((node, p) for p in graph.parents(node) if p in places)
                continue
            if any(p in written_at for p in passed):
                return FigureFacts(plot, column, why=STEP_BETWEEN)
            held = before.collect_schema().names()
            every = list(graph.node(below).steps) if below in places else []
            steps = _leading(every)
            after_counting = every[len(steps):] + [s for p in passed if p != below for s in graph.node(p).steps]
            if any(_may_take_rows(s) for s in after_counting) or (filters and passed):
                return FigureFacts(plot, column, why=ROWS_AFTER)
            if steps:
                before, after = run_steps(below, before, steps), run_steps(below, after, steps)
            if filters:
                before, after = plot_filtered(before, filters), plot_filtered(after, filters)
            return facts_of_tables(plot, before, after, column, held)
    except Exception:
        return FigureFacts(plot, why=NOT_RUN)
    return FigureFacts(plot, why=NO_ID)


def no_value_count(before: Any, conditions: Sequence[dict]) -> dict:
    """For each condition of one place whose box is off (`na` is "remove"): how many lines of `before` it alone removes for having no value, that is lines with no value in its column that every other
    condition keeps (ticking the box of this condition would keep them). {column: number}; nothing when it cannot be counted. `conditions`: the row steps as the recipe writes them (`column`, `op`,
    `value`, `na`, `closed`)."""
    counts: dict = {}
    try:
        schema = before.collect_schema()
        kept = [keep_missing(filter_condition(c["column"], c.get("op", "eq"), c.get("value"), schema.get(c["column"]), c.get("closed", "both")), c["column"], na_of(c)) for c in conditions]
        for index, condition in enumerate(conditions):
            column = condition["column"]
            if condition.get("op") == HAS_VALUE or na_of(condition) != "remove" or column not in schema.names():      # `has a value` has no box to tick
                continue
            only = pl.col(column).is_null()
            for other, keeps in enumerate(kept):
                if other != index:
                    only = only & keeps
            number = int(before.filter(only).select(pl.len()).collect().item())
            counts[column] = counts.get(column, 0) + number
    except (pl.exceptions.PolarsError, FilterValueError, KeyError, ValueError):
        return {}
    return counts


def added_lines_removed(before: Any, after: Any, markers: Mapping[str, str]) -> Tuple[Tuple[str, int], ...]:
    """For each table with a completion marker: how many of the rows of `before` that are gone in `after` carry it (the table has no line for them; a line was added there to
    complete the ids). `markers`: {table: its marker column}. (table, number) in the order of `markers`, only numbers above 0. A table whose marker column is not held before and after is not told."""
    def held(table: Any) -> set:
        return {name for name, dtype in table.lazy().collect_schema().items() if dtype == pl.Boolean}

    def marked(table: Any, columns: List[str]) -> tuple:
        return table.lazy().select([pl.col(c).fill_null(False).sum().alias(c) for c in columns]).collect().row(0)

    both = held(before) & held(after)
    told = [(table, column) for table, column in markers.items() if column in both]
    if not told:
        return ()
    columns = [column for _table, column in told]
    return tuple((table, first - last) for (table, _column), first, last in zip(told, marked(before, columns), marked(after, columns)) if first > last)


@dataclass(frozen=True)
class Line:
    """One sentence of the trial box, with the ids it speaks of (the user opens them) and the title of that fold ("" when there are none)."""
    text: str
    ids: Tuple[str, ...] = ()
    ids_title: str = ""


def figure_records(facts: Sequence[FigureFacts], name_of: Callable[[str], str], entity: EntityWords) -> List[dict]:
    """The facts as the audit log keeps them (item 577): every id (D-0688), the figure by the name it has now and the recipe's word for what is counted."""
    out: List[dict] = []
    for f in facts:
        head = {"plot": f.plot, "name": name_of(f"P:{f.plot}"), "entity": entity.plural}
        if f.why:
            out.append({**head, "why": f.why})
        else:
            out.append({**head, "column": f.column, "before": f.before, "after": f.after, "gone": list(f.gone), "fewer": list(f.fewer)})
    return out


def _ids_title(ids: Sequence[str], entity: EntityWords) -> str:
    return f"{len(ids)} {entity.noun} {'id' if len(ids) == 1 else 'ids'}"


def trial_lines(facts: Sequence[FigureFacts], no_value: Sequence[Tuple[str, int]], entity: EntityWords, name_of: Callable[[str], str], done: bool = False) -> Tuple[Line, ...]:
    """The sentences of the trial box, and with `done` of the "Samples" box after the steps were added (the same lines without "would"). `facts`: of the figures the steps change; `no_value`:
    (column, lines removed that had no value in it) for each condition."""
    out: List[Line] = []
    gone: dict = {}
    fewer: dict = {}
    unknown: List[str] = []
    for f in facts:
        if f.why:
            unknown.append(f.plot)
            continue
        if f.gone:
            gone.setdefault((f.gone, f.before), []).append(f.plot)
        if f.fewer:
            fewer.setdefault(f.fewer, []).append(f.plot)
    for (ids, before), plots in gone.items():
        verb = ("is" if len(ids) == 1 else "are") if done else "would"
        out.append(Line(f"{len(ids)} of {before} {entity.word(before)} {verb} no longer {'' if done else 'be '}counted in: {', '.join(name_of(f'P:{p}') for p in plots)}.", ids, _ids_title(ids, entity)))
    several = len(fewer) > 1
    for ids, plots in fewer.items():
        where = f" (in: {', '.join(name_of(f'P:{p}') for p in plots)})" if several else ""
        have = "stays, with some lines removed. In the figure," if len(ids) == 1 else "stay, with some lines removed. In the figure,"
        out.append(Line(f"{entity.counted(len(ids))} {have} those lines look as if they had never been there{where}.", ids, _ids_title(ids, entity)))
    if unknown:
        out.append(Line(f"The app cannot tell how many {entity.plural} {', '.join(name_of(f'P:{p}') for p in unknown)} {'still counts' if done else 'would still count'}."))
    label = na_choice_texts("")[0]
    for column, number in no_value:
        if number > 0:
            what = "line has" if number == 1 else "lines have"
            them = "it" if number == 1 else "them"
            out.append(Line(f"{number} removed {what} no value in {column}. To keep {them}, tick \"{label}\" and try again."))
    return tuple(out)


def heading_warning(facts: Sequence[FigureFacts], entity: EntityWords) -> Optional[str]:
    """The warning on the closed "Samples" box: how many ids the figures no longer count, in how many figures (no number of ids when the figures lose different ones), and for how many figures that
    cannot be told. None only when every figure was read and none lost an id."""
    def figures(number: int) -> str:
        return f"{number} figure{'' if number == 1 else 's'}"
    lost = [f for f in facts if f.gone]
    unknown = sum(1 for f in facts if f.why)
    parts = []
    if lost:
        what = entity.plural if len({f.gone for f in lost}) > 1 else entity.counted(len(lost[0].gone))
        parts.append(f"{what} no longer counted in {figures(len(lost))}")
    if unknown:
        parts.append(f"cannot tell for {figures(unknown)}")
    return "; ".join(parts) or None
