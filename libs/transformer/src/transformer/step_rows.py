# engine: python-polars (counts the lines a step would make before it makes them)
"""A step that would make far too many lines is refused before it makes them.

A join of a key that is repeated in both tables, a join on conditions, the completion of the combinations, an explode, an unpivot or a sample with replacement
can make far more lines than the tables that go in: the memory fills, the system stops the app for everybody and no message can be given afterwards. So the number
of lines is counted first, and a step above `size_limits.max_step_rows` (`utils.size_limits`) is refused with a sentence that says what makes the lines and what to
do. A table that does not grow is never refused, however long it is: the step did not make its lines. Nothing is dropped or changed.

The steps are lazy and stay lazy: the check is a node of the plan in front of the step (`map_batches`), so nothing is read when the plan is only made or asked
for its columns, and the count runs when the table is computed, on the table as it arrives at the step. The table is held whole at that point. A refusal is a
`StepTooLarge`: a `TransformationError`, and also an error of Polars, so that the build finds the step it came from like any other failing step. When the count
itself cannot be made, it says nothing: the step then fails with its own words.

# @deps
# provides: function:guard_join, function:guard_join_where, function:guard_combinations, function:guard_explode, function:guard_unpivot, function:check_sample, class:StepTooLarge
# consumes: libs/utils/src/utils/size_limits.py (current, who_changes), libs/utils/src/utils/errors.py (TransformationError)
# consumed_by: libs/transformer/src/transformer/actions/polars_calls.py, libs/transformer/src/transformer/actions/polars_time_joins.py, libs/transformer/src/transformer/actions/composite.py
# doc: .claude/design/current_limits.md, docs/deployment/deployment_guide.qmd
# @end_deps
"""
from __future__ import annotations

import math
from typing import Callable, Optional

import polars as pl
from polars.exceptions import PanicException

from utils.errors import TransformationError
from utils.size_limits import BLOCK, current, who_changes


class StepTooLarge(TransformationError, pl.exceptions.ComputeError):
    """A step that would make more lines than the limit."""

    whole_text = True      # the build shows the sentence whole, never cut (`utils.build_failure.short_engine_text`): it ends with what to do


def _counted(count: Callable[[], None]) -> None:
    """A count that cannot be made (Polars refuses the step's own parameters) is left to the step, which fails on the same and says so."""
    try:
        count()
    except StepTooLarge:
        raise
    except (pl.exceptions.PolarsError, PanicException):
        return


def _guard(lf: pl.LazyFrame, count: Callable[[pl.DataFrame], None]) -> pl.LazyFrame:
    """The plan with `count` run on the table at this point, when the table is computed; the table goes on unchanged."""
    def run(table: pl.DataFrame) -> pl.DataFrame:
        _counted(lambda: count(table))
        return table
    return lf.map_batches(run, streamable=False)


def _refuse(made: str, rows: str, way_out: str) -> None:
    """PROVISIONAL words. `made`: what would make the lines, `rows`: how many (or "more than ..."). The build names the step in front of the sentence; what to do
    is part of the sentence, so there is no tip of its own that would say it twice."""
    most = current().max_step_rows
    way_out = f"{way_out} {who_changes(f'{BLOCK}.max_step_rows')}"
    raise StepTooLarge(f"{made[0].upper()}{made[1:]} would make {rows} lines, and the app makes at most {most:,} lines in one step. {way_out}", tip="")


def _too_many(rows: int, rows_in: int) -> bool:
    return rows > current().max_step_rows and rows > rows_in


def _list(names) -> list:
    return [names] if isinstance(names, str) else list(names)


def _the_tables(left_name: Optional[str], right_name: Optional[str]) -> str:
    left = f"the table '{left_name}' (as it is at this step)" if left_name else "the table at this step"
    return f"{left} with the table '{right_name}'" if right_name else f"{left} with a second table"


def guard_join(lf: pl.LazyFrame, right: pl.LazyFrame, spec: dict, left_name: Optional[str], right_name: Optional[str]) -> pl.LazyFrame:
    """A join: the lines are the sum over the key values of the lines of one table times the lines of the other, plus the lines without a partner that
    this `how` keeps."""
    how = spec.get("how", "inner")
    if how in ("semi", "anti"):
        return lf   # at most the lines of the first table
    keys_left = _list(spec.get("on") or spec.get("left_on") or [])
    keys_right = _list(spec.get("on") or spec.get("right_on") or [])
    if how != "cross" and (not keys_left or len(keys_left) != len(keys_right)):
        return lf   # Polars says what is wrong with the keys
    names = [f"__key_{i}__" for i in range(len(keys_left))]

    def per_key(frame: pl.LazyFrame, keys: list, count: str) -> pl.DataFrame:
        return frame.group_by([pl.col(key).alias(name) for key, name in zip(keys, names)]).agg(pl.len().cast(pl.Int64).alias(count)).collect()

    def count(table: pl.DataFrame) -> None:
        if how == "cross":
            n_left, n_right = table.height, right.select(pl.len()).collect().item()
            if _too_many(n_left * n_right, max(n_left, n_right)):
                _refuse(f"joining every line of {_the_tables(left_name, right_name)}", f"{n_left * n_right:,}", "Join on a key instead of `cross`.")
            return
        second = per_key(right, keys_right, "__right__")
        most_repeated = second["__right__"].max() or 0
        if how in ("left", "inner") and most_repeated <= 1:
            return   # one partner at most for each line of the first table: the usual join
        first = per_key(table.lazy(), keys_left, "__left__")
        both = first.join(second, on=names, how="inner", nulls_equal=bool(spec.get("nulls_equal")))
        rows = (both["__left__"] * both["__right__"]).sum()
        n_left, n_right = table.height, second["__right__"].sum()
        if how in ("left", "full"):
            rows += n_left - both["__left__"].sum()
        if how in ("right", "full"):
            rows += n_right - both["__right__"].sum()
        if not _too_many(rows, max(n_left, n_right)):
            return
        key = ", ".join(map(repr, keys_left)) if keys_left == keys_right else f"{', '.join(map(repr, keys_left))} = {', '.join(map(repr, keys_right))}"
        _refuse(f"joining {_the_tables(left_name, right_name)} on the key {key}", f"{rows:,}",
                "A key value that is on many lines of both tables makes a line for every pair: keep one line for each key value in one of the tables "
                "before the join, or join on more columns.")
    return _guard(lf, count)


def guard_join_where(lf: pl.LazyFrame, right: pl.LazyFrame, expressions: list, options: dict, left_name: Optional[str],
                     right_name: Optional[str]) -> pl.LazyFrame:
    """A join on conditions: at most every line with every line. Above the limit the pairs that meet the conditions are counted, a part of the first table
    at a time, so that no part can hold more than the limit, and the count stops as soon as it is above the limit."""
    def count(first: pl.DataFrame) -> None:
        second = right.collect()
        n_left, n_right = first.height, second.height
        most = current().max_step_rows
        if not _too_many(n_left * n_right, max(n_left, n_right)):
            return
        part = max(1, most // n_right)
        rows = 0
        for start in range(0, n_left, part):
            rows += first.slice(start, part).lazy().join_where(second.lazy(), *expressions, **options).select(pl.len()).collect().item()
            if _too_many(rows, max(n_left, n_right)):
                _refuse(f"joining {_the_tables(left_name, right_name)} on these conditions", f"more than {most:,}",
                        "Too many pairs of lines meet the conditions: add a condition that narrows them, or keep fewer lines before the join.")
    return _guard(lf, count)


def guard_combinations(lf: pl.LazyFrame, columns: list) -> pl.LazyFrame:
    """The completion of the combinations: one line for every combination of the values, so the numbers of values multiplied."""
    def count(table: pl.DataFrame) -> None:
        values = table.select(pl.col(c).drop_nulls().n_unique().alias(f"__{i}__") for i, c in enumerate(columns)).row(0)
        rows = math.prod(values)
        if _too_many(rows, table.height):
            each = " x ".join(f"{n:,} values of '{c}'" for c, n in zip(columns, values))
            _refuse(f"completing the combinations ({each})", f"{rows:,}", "Keep fewer values first (a filter), or complete fewer columns.")
    return _guard(lf, count)


def guard_explode(lf: pl.LazyFrame, columns) -> pl.LazyFrame:
    """A line for every element; an empty or missing list keeps one line."""
    columns = _list(columns)

    def count(table: pl.DataFrame) -> None:
        dtype = table.schema.get(columns[0]) if columns and isinstance(columns[0], str) else None
        if isinstance(dtype, pl.Array):
            rows = table.height * max(dtype.shape[0], 1)
        elif isinstance(dtype, pl.List):
            rows = table.select(pl.col(columns[0]).list.len().fill_null(1).clip(lower_bound=1).cast(pl.Int64).sum()).item()
        else:
            return
        if _too_many(rows, table.height):
            _refuse(f"one line for each element of the column {', '.join(map(repr, columns))}", f"{rows:,}", "Keep fewer lines before this step.")
    return _guard(lf, count)


def guard_unpivot(lf: pl.LazyFrame, on, index) -> pl.LazyFrame:
    """Every line once for every column that is turned into lines."""
    def count(table: pl.DataFrame) -> None:
        turned = _list(on) if on else [c for c in table.columns if c not in _list(index or [])]
        if len(turned) > 1 and _too_many(table.height * len(turned), table.height):
            _refuse(f"turning {len(turned):,} columns of {table.height:,} lines into lines", f"{table.height * len(turned):,}",
                    "Turn fewer columns (`on`), or keep fewer lines before this step.")
    return _guard(lf, count)


def check_sample(rows_in: int, n: Optional[int], fraction: Optional[float]) -> None:
    """A sample with replacement can ask for more lines than the table has (asked of a table that is already computed)."""
    wanted = n if n is not None else fraction
    if wanted is None:
        return
    rows = n if n is not None else int(fraction * rows_in)
    if _too_many(rows, rows_in):
        _refuse("this sample", f"{rows:,}", "Write a smaller `n` or `fraction`.")
