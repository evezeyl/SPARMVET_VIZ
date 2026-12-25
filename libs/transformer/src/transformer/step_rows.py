# engine: python-polars (counts the lines a step would make before it makes them)
"""A step that would make far too many lines is refused before it makes them.

A join of a key that is repeated in both tables, a join on conditions, the completion of the combinations, an explode, an unpivot or a sample with replacement
can make far more lines than the tables that go in: the memory fills, the system stops the app for everybody and no message can be given afterwards. So the number
of lines is counted first, and a step above `size_limits.max_step_rows` (`utils.size_limits`) is refused with a sentence that says what makes the lines and what to
do. A table that does not grow is never refused, however long it is: the step did not make its lines. Nothing is dropped or changed.

The steps are lazy, so a count runs the plan up to the step once more. When the plan cannot be run the count says nothing: the step itself then fails with its own
words, at its own place.

# @deps
# provides: function:check_join, function:check_join_where, function:check_combinations, function:check_explode, function:check_unpivot, function:check_sample
# consumes: libs/utils/src/utils/size_limits.py (current, who_changes), libs/utils/src/utils/errors.py (TransformationError)
# consumed_by: libs/transformer/src/transformer/actions/polars_calls.py, libs/transformer/src/transformer/actions/polars_time_joins.py, libs/transformer/src/transformer/actions/composite.py
# doc: .claude/design/current_limits.md, docs/deployment/deployment_guide.qmd
# @end_deps
"""
from __future__ import annotations

import functools
import math
from typing import Callable, Optional

import polars as pl
from polars.exceptions import PanicException

from utils.errors import TransformationError
from utils.size_limits import BLOCK, current, who_changes


def _counted(check: Callable) -> Callable:
    """A count that cannot be made (the plan fails) is left to the step, which fails on the same plan and says so."""
    @functools.wraps(check)
    def guarded(*args, **kwargs):
        try:
            check(*args, **kwargs)
        except (pl.exceptions.PolarsError, PanicException):
            return
    return guarded


def _refuse(action: str, made: str, rows: int, way_out: str) -> None:
    """PROVISIONAL words. `made`: what would make the lines, `rows`: how many (or "more than ...")."""
    most = current().max_step_rows
    way_out = f"{way_out} {who_changes(f'{BLOCK}.max_step_rows')}"
    raise TransformationError(f"step {action}: {made} would make {rows} lines, and the app makes at most {most:,} lines in one step. {way_out}", tip=way_out)


def _too_many(rows: int, rows_in: int) -> bool:
    return rows > current().max_step_rows and rows > rows_in


def _height(lf: pl.LazyFrame) -> int:
    return lf.select(pl.len()).collect().item()


def _list(names) -> list:
    return [names] if isinstance(names, str) else list(names)


def _the_tables(left_name: Optional[str], right_name: Optional[str]) -> str:
    left = f"the table '{left_name}' (as it is at this step)" if left_name else "the table at this step"
    return f"{left} with the table '{right_name}'" if right_name else f"{left} with a second table"


@_counted
def check_join(lf: pl.LazyFrame, right: pl.LazyFrame, spec: dict, left_name: Optional[str], right_name: Optional[str]) -> None:
    """`polars_join`: the lines are the sum over the key values of the lines of one table times the lines of the other, plus the lines without a partner that
    this `how` keeps."""
    how = spec.get("how", "inner")
    if how in ("semi", "anti"):
        return   # at most the lines of the first table
    if how == "cross":
        n_left, n_right = _height(lf), _height(right)
        if _too_many(n_left * n_right, max(n_left, n_right)):
            _refuse("polars_join", f"joining every line of {_the_tables(left_name, right_name)}", f"{n_left * n_right:,}", "Join on a key instead of `cross`.")
        return
    keys_left = _list(spec.get("on") or spec.get("left_on") or [])
    keys_right = _list(spec.get("on") or spec.get("right_on") or [])
    if not keys_left or len(keys_left) != len(keys_right):
        return   # Polars says what is wrong with the keys
    names = [f"__key_{i}__" for i in range(len(keys_left))]

    def per_key(frame: pl.LazyFrame, keys: list, count: str) -> pl.LazyFrame:
        return frame.group_by([pl.col(key).alias(name) for key, name in zip(keys, names)]).agg(pl.len().cast(pl.Int64).alias(count))

    second = per_key(right, keys_right, "__right__").collect()
    most_repeated = second["__right__"].max() or 0
    if how in ("left", "inner") and most_repeated <= 1:
        return   # one partner at most for each line of the first table: the usual join, and the first table is not run a second time for it
    first = per_key(lf, keys_left, "__left__").collect()
    both = first.join(second, on=names, how="inner", nulls_equal=bool(spec.get("nulls_equal")))
    matched = (both["__left__"] * both["__right__"]).sum()
    n_left, n_right = first["__left__"].sum(), second["__right__"].sum()
    rows = matched
    if how in ("left", "full"):
        rows += n_left - both["__left__"].sum()
    if how in ("right", "full"):
        rows += n_right - both["__right__"].sum()
    if not _too_many(rows, max(n_left, n_right)):
        return
    key = ", ".join(repr(k) for k in keys_left) if keys_left == keys_right else f"{', '.join(map(repr, keys_left))} = {', '.join(map(repr, keys_right))}"
    _refuse("polars_join", f"joining {_the_tables(left_name, right_name)} on the key {key}", f"{rows:,}",
            "A key value that is on many lines of both tables makes a line for every pair: keep one line for each key value in one of the tables "
            "before the join, or join on more columns.")


@_counted
def check_join_where(lf: pl.LazyFrame, right: pl.LazyFrame, expressions: list, options: dict, left_name: Optional[str], right_name: Optional[str]) -> None:
    """`modif_join_where`: at most every line with every line. Above the limit the pairs that meet the conditions are counted, a part of the first table at a
    time, so that no part can hold more than the limit, and the count stops as soon as it is above the limit."""
    n_left, n_right = _height(lf), _height(right)
    most = current().max_step_rows
    if not _too_many(n_left * n_right, max(n_left, n_right)):
        return
    first, second = lf.collect(), right.collect().lazy()
    part = max(1, most // n_right)
    rows = 0
    for start in range(0, n_left, part):
        rows += first.slice(start, part).lazy().join_where(second, *expressions, **options).select(pl.len()).collect().item()
        if _too_many(rows, max(n_left, n_right)):
            _refuse("modif_join_where", f"joining {_the_tables(left_name, right_name)} on these conditions", f"more than {most:,}",
                    "Too many pairs of lines meet the conditions: add a condition that narrows them, or keep fewer lines before the join.")


@_counted
def check_combinations(lf: pl.LazyFrame, columns: list) -> None:
    """`step_complete`: one line for every combination of the values, so the numbers of values multiplied."""
    counted = lf.select(pl.len().alias("__rows__"), *[pl.col(c).drop_nulls().n_unique().alias(f"__{i}__") for i, c in enumerate(columns)]).collect().row(0)
    rows_in, values = counted[0], counted[1:]
    rows = math.prod(values)
    if _too_many(rows, rows_in):
        each = " x ".join(f"{n:,} values of '{c}'" for c, n in zip(columns, values))
        _refuse("step_complete", f"completing the combinations ({each})", f"{rows:,}",
                "Keep fewer values first (a filter), or complete fewer columns.")


@_counted
def check_explode(lf: pl.LazyFrame, columns) -> None:
    """`polars_explode`: a line for every element; an empty or missing list keeps one line."""
    columns = _list(columns)
    schema = lf.collect_schema()
    dtype = schema.get(columns[0]) if columns and isinstance(columns[0], str) else None
    if isinstance(dtype, pl.Array):
        elements = pl.len() * max(dtype.shape[0], 1)
    elif isinstance(dtype, pl.List):
        elements = pl.col(columns[0]).list.len().fill_null(1).clip(lower_bound=1).cast(pl.Int64).sum()
    else:
        return
    rows_in, rows = lf.select(pl.len().alias("__rows__"), elements.alias("__elements__")).collect().row(0)
    if _too_many(rows, rows_in):
        _refuse("polars_explode", f"one line for each element of the column {', '.join(map(repr, columns))}", f"{rows:,}",
                "Keep fewer lines before this step.")


@_counted
def check_unpivot(lf: pl.LazyFrame, on, index) -> None:
    """`polars_unpivot`: every line once for every column that is turned into lines."""
    turned = _list(on) if on else [c for c in lf.collect_schema().names() if c not in _list(index or [])]
    if len(turned) <= 1:
        return
    rows_in = _height(lf)
    if _too_many(rows_in * len(turned), rows_in):
        _refuse("polars_unpivot", f"turning {len(turned):,} columns of {rows_in:,} lines into lines", f"{rows_in * len(turned):,}",
                "Turn fewer columns (`on`), or keep fewer lines before this step.")


@_counted
def check_sample(lf: pl.LazyFrame, n: Optional[int], fraction: Optional[float]) -> None:
    """`polars_sample` with replacement can ask for more lines than the table has."""
    wanted = n if n is not None else fraction
    if wanted is None:
        return
    rows_in = _height(lf)
    rows = n if n is not None else int(fraction * rows_in)
    if _too_many(rows, rows_in):
        _refuse("polars_sample", "this sample", f"{rows:,}", "Write a smaller `n` or `fraction`.")
