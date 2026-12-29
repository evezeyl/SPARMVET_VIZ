# engine: python-polars (catches Polars errors of a computed table and cuts the query plan from their text)
"""
@deps
provides: function:short_engine_text, function:engine_text_without_plan, function:computed_failure, function:first_failing_step, function:narrowing, function:without_step_words, function:with_tip, function:step_failure_error, function:table_failure_error, constant:NO_STEP, function:whole_column_failure, function:without_counts, function:text_without_counts, function:machine_cause, constant:MACHINE_ERRNOS
consumes: libs/utils/src/utils/errors.py (TransformationError, SPARMVET_Error), libs/utils/src/utils/action_names.py (the actions that aggregate), libs/utils/src/utils/polars_types.py (columns_named), polars
consumed_by: app/modules/orchestrator.py, app/shared/plan_composer.py, app/modules/audit_run.py, app/modules/plot_error_figure.py, app/shared/opening_build.py, app/shared/failure_kind.py (failure_kind), app/tests/test_build_failure_names.py, app/tests/test_opening_failures.py
doc: .claude/rules/rules_verification_testing.md, .claude/knowledge/decision_ledger.md (D-0176: a step that names a column that does not exist gives a plain message naming the step, the column and a fix; D-1136), .claude/design/studies/blueprint_2026-12/round2/design.md (section 1.5)
@end_deps

A build that failed, said in plain words: which table, which tier, which step (opening-build, D-0326, D-0327).

Polars raises its own error when a stored table is computed (a column that is not there, a value that does not fit a cast). That
error names the column and the values but neither the table nor the step, and it carries the plan of the whole query. The app knows
the table, the tier and the steps; so after such a failure it runs the steps again, a prefix at a time, to find the step to
correct, and says it when it can be sure of it; else it names the table and the tier only. This runs only after a failure: a build that works is not run twice.

No Shiny and no other library of the repository (BP-S3, D-1136: moved from app/modules/build_failure.py; the part that needs the checkers' error types, `failure_kind`, is in `app/shared/failure_kind.py`, BP-S7, D-1137). Pure functions; the orchestrator gives them the way to build a prefix of the steps.
"""
from __future__ import annotations

import copy
import difflib
import errno
import re
from typing import Any, Callable, Optional, Sequence

import polars as pl

from utils.action_names import COLUMNWISE, GROUP_BY, GROUP_BY_DYNAMIC, ROLLING
from utils.errors import SPARMVET_Error, TransformationError
from utils.polars_types import columns_named

# What Polars appends after the sentence that names the problem: the plan of the query. It is long and says nothing a recipe maker can read.
_PLAN_MARKERS = ("Resolved plan until failure", "Error originated just after this operation", "This error occurred with the following context")


# Polars' own words for a column that is not there: `unable to find column "x"; valid columns: ["a", "b"]`
_NO_COLUMN = re.compile(r'unable to find column "(?P<name>(?:[^"\\]|\\.)*)"(?:; valid columns: \[(?P<columns>[^\n]*?)\](?=\s*(?:$|\n|\.|Resolved|Error originated|This error)))?', re.DOTALL)
_LISTED = 10


def _plain_missing_column(found: "re.Match") -> str:
    name = found["name"]
    text = f'the column "{name}" is not in the table at this step'
    columns = re.findall(r'"((?:[^"\\]|\\.)*)"', found["columns"] or "")
    if not columns:
        return text
    ranked = sorted(columns, key=lambda c: -difflib.SequenceMatcher(None, name.lower(), c.lower()).ratio())      # the closest names first, ties as written
    shown = ", ".join(f'"{c}"' for c in ranked[:_LISTED])
    more = f" and {len(ranked) - _LISTED} more" if len(ranked) > _LISTED else ""
    return f"{text}; the columns there are, the closest names first: {shown}{more}"


def engine_text_without_plan(text: str, limit: int = 400) -> str:
    """The engine's own sentence in a text, without its plan, one line, at most `limit` characters. A missing column is told in plain words with the columns that
    are there, at most ten."""
    for marker in _PLAN_MARKERS:
        at = text.find(marker)
        if at >= 0:
            text = text[:at]
    text = " ".join(_NO_COLUMN.sub(_plain_missing_column, text).split())
    return text if len(text) <= limit else text[:limit].rstrip() + " ..."


def short_engine_text(error: BaseException, limit: int = 400) -> str:
    """The engine's own sentence without its plan, one line, at most `limit` characters; an error marked `whole_text` (a sentence of the app that ends with
    what to do) is not cut."""
    text = str(error)
    return engine_text_without_plan(text, len(text) if getattr(error, "whole_text", False) else limit)


def computed_failure(lf: pl.LazyFrame) -> Optional[BaseException]:
    """The error this plan gives when it is computed in full, or None. The names are checked first (cheap), then the rows."""
    try:
        lf.collect_schema()
        lf.collect()
    except (pl.exceptions.PolarsError, SPARMVET_Error) as exc:
        return exc
    return None


# The errors that say a column or a type is wrong, whatever the values are.
_NAME_ERRORS = tuple(getattr(pl.exceptions, name) for name in ("ColumnNotFoundError", "SchemaError", "DuplicateError", "SchemaFieldNotFoundError",
                                                               "StructFieldNotFoundError"))
_BUILD_FAILURES = (Exception, pl.exceptions.PanicException)


def _causes(error: BaseException) -> list:
    """The error and what it was raised from. Not what was being handled at the time (`__context__`): the search runs while the first failure is handled, so
    every error it meets would hold that one."""
    found = []
    while error is not None and error not in found:
        found.append(error)
        error = error.__cause__
    return found


def _of_names(error: BaseException) -> bool:
    """True when `error`, raised while a step was built, does not depend on the values: a missing column or a wrong type, or a refusal of the app's own (no error
    of the engine under it). False when the engine computed values and failed on them."""
    links = _causes(error)
    return any(isinstance(link, _NAME_ERRORS) for link in links) or not any(isinstance(link, pl.exceptions.PolarsError) for link in links)


def _what_it_says(error: BaseException) -> tuple:
    """The engine's error under `error` as (class, sentence), without the plan and without the counts and values of a piece, which change from run to run."""
    root = ([link for link in _causes(error) if isinstance(link, pl.exceptions.PolarsError)] or [error])[-1]
    text = str(root)
    return type(root).__name__, text_without_counts(engine_text_without_plan(text, len(text)))


# the column Polars names in the sentence of a value that does not fit
_NAMED_COLUMN = re.compile(r"failed in column '(?P<name>.*?)' for ")


def _narrowed_steps(steps: Sequence[Any], column: str) -> Optional[list]:
    """`steps` with every column-by-column step that takes `column` (and more) run on `column` alone, or None when there is no such step."""
    found, narrowed = False, []
    for step in steps:
        if isinstance(step, dict) and step.get("action") in COLUMNWISE and not step.get("target_column"):
            listed = step.get("columns")
            listed = [listed] if isinstance(listed, str) else listed
            if isinstance(listed, list) and listed != [column] and column in columns_named(listed, [column]):
                step, found = {**step, "columns": [column]}, True
        narrowed.append(step)
    return narrowed if found else None


def narrowing(run: Callable[[list], pl.LazyFrame], steps: Sequence[Any]) -> Callable[[int, str], Optional[pl.LazyFrame]]:
    """The `narrowed` argument of `first_failing_step`: `run(some steps)` is the table after them."""
    def narrowed(k: int, column: str) -> Optional[pl.LazyFrame]:
        found = _narrowed_steps(steps[:k], column)
        return None if found is None else run(copy.deepcopy(found))

    return narrowed


def first_failing_step(build_prefix: Callable[[int], pl.LazyFrame], count: int,
                       narrowed: Optional[Callable[[int, str], Optional[pl.LazyFrame]]] = None) -> Optional[tuple[Optional[int], BaseException]]:
    """(the number of the step to correct, its error), or None when the table after all `count` steps computes. The number is None when the app cannot be sure
    which step it is; the error is then that of the whole list. One known case gets a wrong number: a column with bad values is renamed, another column with bad
    values takes its old name and is converted by a later step, and the renamed column is then dropped. The two errors read the same, so the first conversion
    can be named although the later one is at fault.

    `build_prefix(k)` is the table after the first k steps; `build_prefix(0)` is the table the steps start from. Only runs after a failure.

    - A missing column or a wrong type does not depend on the values: the step is the first one whose start has such an error (nothing is computed to find it).
    - A value that does not fit shows only when computed, and a lazy table never computes a column that a later step drops. So the starts are computed one by
      one from the longest down, and a step is named only when the start before it computes and every start from that step on gives the error of the whole
      list. A shorter start with another error may hide or show a second fault: no number.
    - A step over several columns with such values in more than one: the engine names another column from run to run. So a start with another error is run again
      with those steps on the column of the whole list's error alone (`narrowed(k, column)`, see `narrowing`); the same error then counts as the same. Only a `columns` list
      is narrowed: a step with several `named_exprs` with such values in more than one gets a number on some runs and none on others.
    """
    def build(k: int) -> tuple:
        """(the table or None, the error or None, whether the error is one of names and types)."""
        try:
            lf = build_prefix(k)
        except _BUILD_FAILURES as exc:
            return None, exc, _of_names(exc)
        try:
            lf.collect_schema()
        except (pl.exceptions.PolarsError, SPARMVET_Error) as exc:
            return None, exc, True
        return lf, None, False

    def attempt(k: int) -> tuple:
        lf, error, of_names = build(k)
        if error is None:
            try:
                lf.collect()
            except (pl.exceptions.PolarsError, SPARMVET_Error) as exc:
                error = exc
        return error, of_names

    if count < 1:
        return None
    whole, of_names = attempt(count)
    if whole is None:
        return None
    if of_names:
        for k in range(count):
            _, error, found = build(k)
            if found:
                return (k or None), error      # k 0: the table the steps start from has the error
        return count, whole
    said = _what_it_says(whole)
    column = _NAMED_COLUMN.search(said[1])

    def error_on_that_column(k: int) -> Optional[BaseException]:
        """The error of the first k steps narrowed to the column of `said`, when it is `said`; else None."""
        if narrowed is None or column is None:
            return None
        try:
            lf = narrowed(k, column["name"])
            found = None if lf is None else computed_failure(lf)
        except _BUILD_FAILURES as exc:
            found = exc
        return found if found is not None and _what_it_says(found) == said else None

    number, error = count, whole
    while number >= 1:
        shorter, _ = attempt(number - 1)
        if shorter is None:
            return number, error
        if _what_it_says(shorter) != said:
            shorter = error_on_that_column(number - 1)
            if shorter is None:
                break
        number, error = number - 1, shorter
    return None, whole


# Polars computes a table in pieces and, when a value does not fit, reports the count and the values of the FIRST piece that fails only, which changes with the number
# of threads and from run to run. A failed step is therefore run once more on its input collected into one piece (only after a failure), and that error is worded. A count
# is quoted only when Polars counted as many values as the table has rows. A step that aggregates by group or by window never has one: Polars counts one part of the
# groups there, which changes with the size of the table and the number of threads, so the sentence of such a step gives no number on any machine.
# The forms in which Polars (1.40.1) gives a count of failing values: "for N out of M values" and "for N value(s)". The count and all that follows it (the values) go.
_COUNTED = re.compile(r" for \d+ (?:out of (?P<rows>\d+) values?\b|value\(s\)).*", re.DOTALL)
_AGGREGATING = frozenset({GROUP_BY, GROUP_BY_DYNAMIC, ROLLING})
NO_NUMBER = " for some values (the app could not count them in the whole column, so no number and no value is given)"


def without_counts(error: BaseException) -> BaseException:
    """`error`, or when it quotes a count of failing values (which may be that of one piece only) the same sentence without the count and the values."""
    if not isinstance(error, pl.exceptions.PolarsError) or not _COUNTED.search(str(error)):
        return error
    return type(error)(text_without_counts(engine_text_without_plan(str(error), len(str(error)))))


def text_without_counts(text: str) -> str:
    """`text` without a count of failing values and what follows it: for a sentence made where the table is not computed in one piece."""
    return _COUNTED.sub(NO_NUMBER, text)


def _of_the_whole_column(error: BaseException, rows: int) -> BaseException:
    """`error` as it is when the count it quotes is over `rows` values, else without the count and the values. A count that gives no total ("N value(s)") cannot
    be checked so: it is kept, as the table of the run that gave it is in one piece."""
    counted = _COUNTED.search(str(error))
    return error if counted is None or counted.group("rows") is None or int(counted.group("rows")) == rows else without_counts(error)


def _one_column_at_a_time(step: Any, names: Sequence[str]) -> list:
    """The step once per column or formula it writes, in the order written, or [] when it writes one. Polars computes several at once, and the one it names in its
    error changes from run to run; run one at a time, the first that fails is always the same."""
    if not isinstance(step, dict):
        return []
    formulas = step.get("named_exprs")
    if isinstance(formulas, dict) and len(formulas) > 1:
        return [{**step, "named_exprs": {name: formula}} for name, formula in formulas.items()]
    listed = step.get("columns")
    if isinstance(listed, str):
        listed = [listed]
    if isinstance(listed, list) and not step.get("target_column"):
        columns = columns_named(listed, names)
        if len(columns) > 1:
            return [{**step, "columns": [column]} for column in columns]
    return []


def whole_column_failure(before: pl.LazyFrame, step: Any, apply: Callable[[pl.LazyFrame, Any], pl.LazyFrame]) -> Optional[BaseException]:
    """The Polars error of `step` run on the whole table before it, in one piece, so that its count and values are those of the whole column; None when that run
    gives no Polars error (or the table before the step cannot be computed). Where Polars still did not count over every row of that table, the error returned has no
    number and no value. The table is held in memory once: this runs only after a failure."""
    try:
        table = before.collect().rechunk()
    except (pl.exceptions.PolarsError, SPARMVET_Error):
        return None

    def attempt(one: Any) -> Optional[BaseException]:
        try:
            found = computed_failure(apply(table.lazy(), copy.deepcopy(one)))
        except (pl.exceptions.PolarsError, SPARMVET_Error) as exc:
            found = exc
        if not isinstance(found, pl.exceptions.PolarsError):
            return None
        if isinstance(one, dict) and one.get("action") in _AGGREGATING:
            return without_counts(found)
        return _of_the_whole_column(found, table.height)

    for one in _one_column_at_a_time(step, table.columns):
        found = attempt(one)
        if found is not None:
            return found
    return attempt(step)


def without_step_words(said: str, action: Any) -> str:
    """`said` without the words of a step run that name the step `action` and say it failed: the caller names the step, by its number in the recipe (the run of
    one step alone calls it step 1)."""
    if not action:
        return said
    name = re.escape(str(action))
    said = re.sub(rf"^step \d+ \('{name}'\) failed: ", "", said)
    return re.sub(rf"^step \d+ \('{name}'\) failed with an unexpected error", "unexpected error", said)


def with_tip(text: str, error: Any) -> str:
    """`text`, then the way out of `error` (its `tip`) in brackets, when the error has one that `text` does not say already."""
    tip = getattr(error, "tip", None)
    return f"{text} ({tip})" if tip and str(tip) not in text else text


def step_failure_error(where: str, steps: Sequence[Any], number: int, error: BaseException, tip: str) -> TransformationError:
    """The plain error for step `number` (1-based) of `steps`: `where` ("The tier 2 of the table 'C'"), the step, the engine's sentence, a fix."""
    step = steps[number - 1] if 0 < number <= len(steps) else None
    action = step.get("action") if isinstance(step, dict) else None
    named = f"step {number} ('{action}')" if action else f"step {number}"
    why = with_tip(without_step_words(short_engine_text(error), action), error)
    return TransformationError(f"{where} cannot be built: {named} failed: {why}", tip=tip)


NO_STEP = " (the app cannot tell which step is at fault)"      # PROVISIONAL words


def table_failure_error(where: str, error: BaseException, tip: str, note: str = "") -> TransformationError:
    """The plain error when no single step could be named: `where`, `note` (NO_STEP when the steps were searched) and the engine's sentence."""
    return TransformationError(f"{where} cannot be built{note}: {short_engine_text(error)}", tip=tip)


# ---------------------------------------------------------------------------------------------------------------------
# The machine's failures (opening-build fixes, finding 4)
# ---------------------------------------------------------------------------------------------------------------------

# PROVISIONAL: the operating-system errors that say the machine or the store failed, never the recipe: no space, quota, no right to write or read, read-only
# folder, input/output error, too many open files, no memory. "No such file" is NOT here: a data file the recipe names that is missing is the data's fault
# (the engine says it as an ingestion error); the store folder is made and tested before the opening builds anything (`opening_build.check_store`).
MACHINE_ERRNOS = frozenset({errno.ENOSPC, errno.EDQUOT, errno.EACCES, errno.EPERM, errno.EROFS, errno.EIO, errno.EMFILE, errno.ENFILE, errno.ENOMEM})

_OS_ERROR_TEXT = re.compile(r"\(os error (\d+)\)")   # how Polars (Rust) writes an operating-system error inside its own error text


def _chain(error: BaseException, limit: int = 10):
    """The error and what it was raised from or while handling, nearest first, each once, at most `limit`."""
    seen, queue = [], [error]
    while queue and len(seen) < limit:
        current = queue.pop(0)
        if current is None or any(current is other for other in seen):
            continue
        seen.append(current)
        queue += [current.__cause__, current.__context__]
    return seen


def machine_cause(error: BaseException) -> Optional[BaseException]:
    """The link of the chain that is a failure of the machine (no memory, a disk or rights error), or None. The engine wraps what Polars raised when it wrote a
    table into its own error, so the chain is read and not only the error on top."""
    for link in _chain(error):
        if isinstance(link, MemoryError):
            return link
        if isinstance(link, OSError) and link.errno in MACHINE_ERRNOS:
            return link
        if isinstance(link, pl.exceptions.PolarsError):
            found = _OS_ERROR_TEXT.search(str(link))
            if found and int(found.group(1)) in MACHINE_ERRNOS:
                return link
    return None
