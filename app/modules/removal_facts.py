# engine: python-polars (counts, per id, the lines of a counting table before and after a removal)
"""What a removal takes away from a figure (items 615, 628, 632, 643, 651, 652; words PROVISIONAL).

The problem: a condition such as "plasmid name equals IncX1" removes every line of the samples without that plasmid, the figure then reads 100 % and nothing under it says why. What this module
protects: the reader of the figure. It only informs; it blocks nothing and asks nothing.

For ONE figure the counting table is found: the table the figure reads when it holds the sample id, else the nearest table above it that does (a figure of counts has no id). The steps the recipe runs
on that table before it first groups the lines are run on it too, so that a sample the recipe itself leaves out is never told as lost. Before and after the removal that table gives:
`gone` (ids with no line left), `fewer` (ids that stay but lose lines). When it cannot be told (no table with the id, a step written between that table and the figure, a recipe step that cannot be
run on it) the figure says so and no number is made up. A sentence is said only when it is true.

Pure: no Shiny, no file. The tables are handed in by the caller.

# @deps
# provides: class:FigureFacts, function:figure_facts, function:facts_of_tables, function:no_value_count, function:trial_lines, class:Line
# consumes: app/modules/audit_readers.py (AGGREGATING_ACTIONS), libs/utils/src/utils/recipe_graph.py (RecipeGraph), libs/utils/src/utils/entity_words.py (EntityWords), libs/utils/src/utils/missing_values.py (na_choice_texts)
# consumed_by: app/modules/audit_trial.py, app/modules/audit_try.py, app/tests/test_removal_facts.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Collection, List, Optional, Sequence, Tuple

import polars as pl

from app.modules.audit_readers import AGGREGATING_ACTIONS
from utils.entity_words import EntityWords
from utils.missing_values import na_choice_texts
from utils.recipe_graph import RecipeGraph

NO_ID = "no_id"                  # no table of the figure's path holds a sample id
STEP_BETWEEN = "step_between"    # an audit step is written between the counting table and the figure
NOT_RUN = "not_run"              # a step of the recipe could not be run on the counting table, or a table could not be read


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


def figure_facts(graph: RecipeGraph, plot: str, pair: Callable[[str], Tuple[Any, Any]], run_steps: Callable[[str, Any, List[dict]], Any], id_columns: Sequence[str],
                 written_at: Collection[str]) -> FigureFacts:
    """The facts of the figure `plot`. `pair(node)`: the table of a node before and after the removal; `run_steps(node, table, steps)`: the steps of the place `node` run on a table;
    `written_at`: the places the removal is written at."""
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
            steps = _leading(graph.node(below).steps) if below in places else []
            if steps:
                before, after = run_steps(below, before, steps), run_steps(below, after, steps)
            return facts_of_tables(plot, before, after, column, held)
    except Exception:
        return FigureFacts(plot, why=NOT_RUN)
    return FigureFacts(plot, why=NO_ID)


def no_value_count(before: Any, after: Any, column: str) -> int:
    """How many of the lines removed between `before` and `after` had no value in `column`; 0 when it cannot be counted."""
    try:
        if column not in before.collect_schema().names() or column not in after.collect_schema().names():
            return 0
        empty = pl.col(column).is_null()
        return int(before.filter(empty).select(pl.len()).collect().item()) - int(after.filter(empty).select(pl.len()).collect().item())
    except pl.exceptions.PolarsError:
        return 0


@dataclass(frozen=True)
class Line:
    """One sentence of the trial box, with the ids it speaks of (the user opens them) and the title of that fold ("" when there are none)."""
    text: str
    ids: Tuple[str, ...] = ()
    ids_title: str = ""


def _ids_title(ids: Sequence[str], entity: EntityWords) -> str:
    return f"{len(ids)} {entity.noun} {'id' if len(ids) == 1 else 'ids'}"


def trial_lines(facts: Sequence[FigureFacts], no_value: Sequence[Tuple[str, int]], entity: EntityWords, name_of: Callable[[str], str]) -> Tuple[Line, ...]:
    """The sentences of the trial box. `facts`: of the figures the step changes; `no_value`: (column, lines removed that had no value in it) for each condition."""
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
        out.append(Line(f"{len(ids)} of {before} {entity.word(before)} would no longer be counted in: {', '.join(name_of(f'P:{p}') for p in plots)}.", ids, _ids_title(ids, entity)))
    several = len(fewer) > 1
    for ids, plots in fewer.items():
        where = f" (in: {', '.join(name_of(f'P:{p}') for p in plots)})" if several else ""
        have = "stays, with some lines removed. It counts" if len(ids) == 1 else "stay, with some lines removed. They count"
        out.append(Line(f"{entity.counted(len(ids))} {have} as not having what was removed{where}.", ids, _ids_title(ids, entity)))
    if unknown:
        out.append(Line(f"The app cannot tell how many {entity.plural} {', '.join(name_of(f'P:{p}') for p in unknown)} would still count."))
    label = na_choice_texts("")[0]
    for column, number in no_value:
        if number > 0:
            what = "line has" if number == 1 else "lines have"
            them = "it" if number == 1 else "them"
            out.append(Line(f"{number} removed {what} no value in {column}. To keep {them}, tick \"{label}\" and try again."))
    return tuple(out)
