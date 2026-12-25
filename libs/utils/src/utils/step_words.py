# engine: python-polars (the words for each Polars action and its arguments, by action name)
"""One step of a recipe as one plain line of what it does to the data (item 579, slice S1; the words are PROVISIONAL).

The one place for these words: the right panel of Audit mode, the lineage panel and the guide of a recipe all use `step_words`. A line is
never false: where a variant of an action does something else (a semi, anti or cross join, `keep: none`, `reverse`, a column pattern), it has
its own words, and a test runs each variant on a small table and compares. Every registered action has a line (a test fails for a new one).

Pure: a step dictionary and the column names before it in, a text out. No file, no engine, no data.

# @deps
# provides: function:step_words, class:Known, constant:WORDED_ACTIONS
# consumes: libs/utils/src/utils/join_keys.py (key_columns), libs/utils/src/utils/plan_book.py (is_pattern), libs/utils/src/utils/filter_words.py (no_value_words)
# consumed_by: libs/utils/src/utils/recipe_uses.py, libs/utils/src/utils/lineage_data.py, libs/utils/src/utils/recipe_guide.py, app/modules/audit_tiers.py, libs/transformer/tests/test_step_words.py
# doc: .claude/knowledge/decision_ledger.md (item 579, item 635), tmpAI/reports/step_texts_design_579.md
# @end_deps
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from utils import join_keys
from utils.filter_words import no_value_words
from utils.plan_book import is_pattern

_LONGEST_VALUE, _LONGEST_LIST = 60, 4
UNREADABLE = "a step the app cannot read (no action)"


@dataclass(frozen=True)
class Known:
    """The column names the recipe tells before a step. `complete`: there is no other column (else a name not listed may still be there).
    `joined`: the same for the table a join step brings in, when it is a table of the recipe's data."""
    names: Tuple[str, ...]
    complete: bool
    joined: Optional["Known"] = None
    no_nan: frozenset = frozenset()                  # the names that cannot hold NaN (their type is told and is not a decimal number)
    decimal: frozenset = frozenset()                 # the names told to hold decimal numbers


class _Words:
    """What a line needs besides the step: the known names, and whether nothing may be shortened (the page of the guide)."""

    def __init__(self, known: Optional[Known], full: bool) -> None:
        self.known, self.full = known, full

    def value(self, value: Any) -> str:
        if value is None:
            return "no value"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, str):
            text = value if value and value == value.strip() and ", " not in value else repr(value)
        else:
            text = str(value)
        return text if self.full or len(text) <= _LONGEST_VALUE else text[: _LONGEST_VALUE - 3] + "..."

    def quoted(self, value: Any) -> str:
        """A pattern or a separator: always between quotes, so that a blank or a dot is seen."""
        text = repr(value) if isinstance(value, str) else str(value)
        return text if self.full or len(text) <= _LONGEST_VALUE else text[: _LONGEST_VALUE - 3] + "..."

    def listed(self, items: Sequence[str], joiner: str = ", ") -> str:
        items = list(items)
        if not items:
            return "(none named)"
        if not self.full and len(items) > _LONGEST_LIST + 1:
            return joiner.join(items[:_LONGEST_LIST]) + f" and {len(items) - _LONGEST_LIST} more"
        return joiner.join(items)

    def column(self, name: Any) -> str:
        """One name, or what a pattern takes."""
        text = str(name)
        if text == "*":
            return "every column"
        return f"columns matching {text}" if is_pattern(text) else self.value(text) if text else "''"

    def columns(self, value: Any) -> str:
        return self.listed([self.column(v) for v in _as_list(value)])

    def verb(self, name: str) -> str:
        """"makes" a column that is not there, "changes" one that is, both words when the app cannot tell."""
        if self.known is not None and name in self.known.names:
            return "changes"
        return "makes" if self.known is not None and self.known.complete else "makes or changes"


_UNITS = {"ns": "nanosecond", "us": "microsecond", "ms": "millisecond", "s": "second", "m": "minute", "h": "hour", "d": "day", "w": "week",
          "mo": "month", "q": "quarter", "y": "year", "i": "unit"}
_PART = re.compile(r"(\d+)(ns|us|ms|mo|[smhdwqyi])")


def _duration(value: Any, w: "_Words") -> str:
    """A length as the recipe writes it ("1mo", "2i", "1h30m") in words; a text of another form stays as written. `i` counts units of the column itself."""
    text = str(value)
    body = text[1:] if text.startswith("-") else text
    parts = _PART.findall(body)
    if not parts or "".join(n + unit for n, unit in parts) != body:
        return w.value(value)
    words = " ".join(f"{n} {_UNITS[unit]}{'' if n == '1' else 's'}" for n, unit in parts)
    return f"minus {words}" if body != text else words


_TYPES = {"String": "text", "Utf8": "text", "Int64": "whole numbers", "Float64": "decimal numbers", "Boolean": "true or false", "Date": "date",
          "Datetime": "date and time", "Time": "time of day", "Categorical": "categories"}


def _type(dtype: Any, w: "_Words") -> str:
    """A type in words; a smaller number type keeps its name too, because its range differs."""
    name = str(dtype)
    if name in _TYPES:
        return _TYPES[name]
    if re.fullmatch(r"U?Int\d+", name):
        return f"whole numbers ({name})"
    return f"decimal numbers ({name})" if re.fullmatch(r"Float\d+", name) else w.value(dtype)


def _as_list(value: Any) -> list:
    if value is None:
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _first_up(text: str) -> str:
    return text[:1].upper() + text[1:]


def _rows(n: Any) -> str:
    return "row" if n == 1 else "rows"


def _nth(n: int) -> str:
    end = "th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{end}"


# -- the filter and the steps that remove or choose rows --------------------------------------------------------------

_COMPARE = {"eq": "equals", "ne": "is not", "gt": "is above", "ge": "is at least", "lt": "is below", "le": "is at most"}
_ENDS = {"both": "both ends included", "left": "the first end included, the second not", "right": "the second end included, the first not",
         "none": "neither end included"}


def _filter(step: Mapping, w: _Words) -> str:
    op, value = step.get("op"), step.get("value")
    column = w.value(step.get("column", "?"))
    if op in ("in", "not_in"):
        items = [w.value(v) for v in _as_list(value)]
        test = f"{'is one of' if op == 'in' else 'is not one of'} {w.listed(items) if items else 'an empty list'}"
    elif op == "between":
        low, high = _as_list(value)
        test = f"is between {w.value(low)} and {w.value(high)} ({_ENDS[step.get('closed') or 'both']})"
    else:
        test = f"{_COMPARE[op]} {w.value(value)}"
    na = step.get("na")
    empty = f"; {no_value_words(na, column)}" if na in ("keep", "remove") else ""
    # Polars orders NaN above every number and unequal to every value, so these keep it
    nan = op in ("gt", "ge", "ne", "not_in") and not (w.known is not None and step.get("column") in w.known.no_nan)
    told = w.known is not None and step.get("column") in w.known.decimal
    kept = "" if not nan else ("; " if told else "; if the column holds decimal numbers, ") + "values that are not a number (NaN) are kept too"
    return f"Keeps rows where {column} {test}{empty}{kept}"


def _remove(step: Mapping, w: _Words) -> str:
    n = len(_as_list(step.get("predicates")))
    return "Removes the rows that meet the condition" if n == 1 else f"Removes the rows that meet all {n} conditions"


def _drop_nulls(step: Mapping, w: _Words) -> str:
    subset = None if step.get("subset") is None else [str(c) for c in _as_list(step.get("subset"))]
    if subset is None or subset == ["*"]:
        return _first_up(no_value_words("remove"))
    if len(subset) == 1 and not is_pattern(subset[0]):
        return _first_up(no_value_words("remove", w.column(subset[0])))
    plain = not any(is_pattern(c) for c in subset)
    return _first_up(no_value_words("remove", among=f"{'the columns ' if plain else 'the '}{w.listed([w.column(c) for c in subset])}"))


def _drop_nans(step: Mapping, w: _Words) -> str:
    subset = step.get("subset")
    where = "any column of decimal numbers" if subset is None else w.listed([w.column(c) for c in _as_list(subset)], " or ")
    return f"Removes rows with NaN (not a number) in {where}"


def _unique(step: Mapping, w: _Words) -> str:
    subset, keep = step.get("subset"), step.get("keep", "any")
    names = None if subset is None else w.columns(subset)
    if keep == "none":
        if names is None:
            return "Removes every row that appears more than once (equal in every column)"
        of = f"whose {names} appears" if len(_as_list(subset)) == 1 else f"whose combination of {names} appears"
        return f"Removes every row {of} more than once"
    which = {"first": "the first", "last": "the last"}.get(keep, "any one")
    if names is None:
        return f"Removes repeated rows (equal in every column), keeping {which}"
    return f"Keeps one row per {names} ({which})"


def _ordered(step: Mapping, w: _Words, param: str, turned: str, plain: str) -> Tuple[List[str], List[str]]:
    """The columns of a sort or a top_k and, for each, the direction word: `param` true gives `turned`."""
    columns = [w.column(c) for c in _as_list(step.get("by"))]
    flags = step.get(param)
    flags = list(flags) if isinstance(flags, (list, tuple)) else [flags] * len(columns)
    flags += [False] * (len(columns) - len(flags))
    return columns, [turned if f else plain for f in flags]


def _sort(step: Mapping, w: _Words) -> str:
    columns, directions = _ordered(step, w, "descending", "descending", "ascending")
    if len(set(directions)) <= 1:
        return f"Sorts the rows by {w.listed(columns)} ({directions[0] if directions else 'ascending'})"
    return "Sorts the rows by " + w.listed([f"{c} ({d})" for c, d in zip(columns, directions)])


def _best(step: Mapping, w: _Words, first: str, other: str) -> str:
    k = step.get("k")
    columns, directions = _ordered(step, w, "reverse", other, first)
    if len(set(directions)) <= 1:
        direction = directions[0] if directions else first
        return f"Keeps the {w.value(k)} {direction} {_rows(k)} by {w.listed(columns)}"
    return f"Keeps the first {w.value(k)} {_rows(k)} when ordered by " + w.listed([f"{c} ({d} first)" for c, d in zip(columns, directions)])


def _head(word: str) -> Callable[[Mapping, _Words], str]:
    def line(step: Mapping, w: _Words) -> str:
        n = step.get("n")
        return f"Keeps the {word} row" if n == 1 else f"Keeps the {word} {w.value(n)} rows"
    return line


def _slice(step: Mapping, w: _Words) -> str:
    offset, length = step.get("offset"), step.get("length")
    if offset < 0:
        if length is None:
            return f"Keeps the last {-offset} {_rows(-offset)}"
        return f"Keeps up to {length} {_rows(length)}, starting at the {_nth(-offset)} row from the end"
    if length is None:
        return "Keeps every row" if offset == 0 else f"Removes the first {offset} {_rows(offset)}"
    if offset == 0:
        return f"Keeps up to {length} {_rows(length)} from the start"
    return f"Keeps up to {length} {_rows(length)} after the first {offset}"


def _gather(step: Mapping, w: _Words) -> str:
    n, offset = step.get("n"), step.get("offset") or 0
    every = "every row" if n == 1 else f"every {_nth(n)} row"
    return f"Keeps {every}, starting with the {_nth(offset + 1)}"


def _sample(step: Mapping, w: _Words) -> str:
    n, fraction = step.get("n"), step.get("fraction")
    seed = f" (seed {w.value(step.get('seed'))})"
    if step.get("with_replacement"):
        amount = f"{w.value(n)} {_rows(n)}" if n is not None else f"{fraction * 100:g}% as many rows"
        return f"Draws {amount} at random, a row can be drawn more than once{seed}"
    amount = f"{w.value(n)} {_rows(n)}" if n is not None else f"{fraction * 100:g}% of the rows"
    return f"Keeps a random {amount}{seed}"


def _row_index(step: Mapping, w: _Words) -> str:
    offset = step.get("offset") or 0
    return f"Numbers the rows in a new column {w.value(step.get('name', '?'))}, starting at {offset}"


# -- columns ----------------------------------------------------------------------------------------------------------

def _select(step: Mapping, w: _Words) -> str:
    exprs = _as_list(step.get("exprs"))
    if exprs == ["*"]:
        return "Keeps all columns"
    return f"Keeps only {'' if any(is_pattern(str(e)) for e in exprs) else 'columns '}{w.columns(exprs)}"


def _drop(step: Mapping, w: _Words) -> str:
    columns = _as_list(step.get("columns"))
    if columns == ["*"]:
        return "Removes all columns"
    if_there = " (a column that is not there is passed over)" if step.get("strict") is False else ""
    return f"Removes {'' if any(is_pattern(str(c)) for c in columns) else 'columns '}{w.columns(columns)}{if_there}"


def _rename(step: Mapping, w: _Words) -> str:
    pairs = [f"{w.value(old)} to {w.value(new)}" for old, new in step["mapping"].items()]
    if_there = " (a column that is not there is passed over)" if step.get("strict") is False else ""
    return f"Renames {w.listed(pairs)}{if_there}"


def _with_columns(step: Mapping, w: _Words) -> str:
    groups: Dict[str, List[str]] = {}
    for name in step["named_exprs"]:
        groups.setdefault(w.verb(name), []).append(w.value(name))
    return _first_up("; ".join(f"{verb} {w.listed(names)}" for verb, names in groups.items()))


def _cast(step: Mapping, w: _Words) -> str:
    dtype = _type(step.get("dtype", "?"), w)
    lost = "; values that cannot be converted become empty" if step.get("strict") is False else ""
    target = step.get("target_column")
    if target:
        return f"{_first_up(w.verb(target))} {w.value(target)}: {w.columns(step.get('columns'))} changed to {dtype}{lost}"
    return f"Changes the type of {w.columns(step.get('columns'))} to {dtype}{lost}"


def _on_columns(what: Callable[[Mapping, _Words], str]) -> Callable[[Mapping, _Words], str]:
    """An expression action: in place on its columns, or written to `target_column` from one column."""
    def line(step: Mapping, w: _Words) -> str:
        columns, target = w.columns(step.get("columns")), step.get("target_column")
        if target:
            return f"{_first_up(w.verb(target))} {w.value(target)} from {columns}: {what(step, w)}"
        return f"Changes {columns}: {what(step, w)}"
    return line


_STRATEGIES = {"forward": "the value above", "backward": "the next value below", "min": "the smallest value of the column",
               "max": "the largest value of the column", "mean": "the mean of the column", "zero": "0", "one": "1"}


def _fill_null(step: Mapping, w: _Words) -> str:
    strategy, limit = step.get("strategy"), step.get("limit")
    if strategy:
        at_most = f" (at most {limit} in a row)" if limit is not None else ""
        return f"fills empty values with {_STRATEGIES[strategy]}{at_most}"
    return f"fills empty values with {w.value(step.get('value'))}"


def _replace(step: Mapping, w: _Words) -> str:
    pattern = w.quoted(step.get("pattern", "?"))
    what = f"{pattern}" if step.get("literal") else f"the pattern {pattern}"
    value = step.get("value")
    return f"removes {what}" if value == "" else f"replaces {what} by {w.quoted(value)}"


def _split(step: Mapping, w: _Words) -> str:
    what = "the pattern " if step.get("literal") is False else ""
    kept = "; the separator stays at the end of each part" if step.get("inclusive") else ""
    return f"splits the text at {what}{w.quoted(step.get('by', '?'))}{kept}"


def _strip(step: Mapping, w: _Words) -> str:
    characters = step.get("characters")
    return "removes spaces, tabs and line ends at both ends" if characters is None else f"removes the characters of {w.quoted(characters)} at both ends"


def _cum(what: str) -> Callable[[Mapping, _Words], str]:
    return lambda step, w: f"{what}, counted from the last row up" if step.get("reverse") else what


def _shift(step: Mapping, w: _Words) -> str:
    n = 1 if step.get("n") is None else step["n"]
    fill = f"; the emptied places get {w.value(step['fill_value'])}" if step.get("fill_value") is not None else ""
    return f"values moved {abs(n)} {_rows(abs(n))} {'up' if n < 0 else 'down'}{fill}"


def _round(step: Mapping, w: _Words) -> str:
    decimals = step.get("decimals")
    return f"rounds to {w.value(decimals)} {'decimal' if decimals == 1 else 'decimals'}"


def _rank(step: Mapping, w: _Words) -> str:
    direction = "highest first" if step.get("descending") else "lowest first"
    ties = " (tied values in random order)" if step.get("method") == "random" else ""
    return f"replaced by the rank, {direction}{ties}"


def _interpolate(step: Mapping, w: _Words) -> str:
    return "fills gaps between known values with the nearest of them" if step.get("method") == "nearest" else "fills gaps between known values"


def _across(what: str, empties: bool = False) -> Callable[[Mapping, _Words], str]:
    """A function over several columns, row by row, written to `target_column`."""
    def line(step: Mapping, w: _Words) -> str:
        target = step.get("target_column", "?")
        empty = " (empty when one of them is empty)" if empties and step.get("ignore_nulls") is False else ""
        return f"{_first_up(w.verb(target))} {w.value(target)}: {what} {w.columns(step.get('exprs'))}{empty}"
    return line


def _explode(step: Mapping, w: _Words) -> str:
    removed = ""
    if step.get("empty_as_null") is False:
        removed += "; rows with an empty list are removed"
    if step.get("keep_nulls") is False:
        columns = [w.column(c) for c in _as_list(step.get("columns"))]
        removed += "; " + (no_value_words("remove", columns[0]) if len(columns) == 1 else no_value_words("remove", among=f"the columns {w.listed(columns)}"))
    return f"One row for each item of {w.columns(step.get('columns'))}{removed}"


def _unnest(step: Mapping, w: _Words) -> str:
    columns = step.get("columns")
    which = "every column that holds fields" if columns is None else w.columns(columns)
    return f"Spreads the fields of {which} into columns of their own"


# -- the whole table ------------------------------------------------------------------------------------------------

def _one_row(what: str) -> Callable[[Mapping, _Words], str]:
    return lambda step, w: f"Replaces the table by one row: {what} of each column"


def _spread(what: str) -> Callable[[Mapping, _Words], str]:
    def line(step: Mapping, w: _Words) -> str:
        ddof = step.get("ddof")
        note = "" if ddof in (None, 1) else " (divided by the number of values" + ("" if ddof == 0 else f" minus {ddof}") + ", not by that number minus 1)"
        return f"Replaces the table by one row: the {what} of each column{note}"
    return line


def _quantile(step: Mapping, w: _Words) -> str:
    share = step.get("quantile", "?")
    if not isinstance(share, (int, float)):
        return f"Replaces the table by one row: the {w.value(share)} quantile of each column"
    percent = round(share * 100, 10)
    ordinal = _nth(int(percent)) if percent == int(percent) else f"{percent}th"
    return f"Replaces the table by one row: the {ordinal} percentile of each column"


def _computes(aggs: Any, w: _Words) -> str:
    names = [w.value(n) for n in aggs] if isinstance(aggs, Mapping) else []
    return f"; computes {w.listed(names)}" if names else ""


def _group_by(step: Mapping, w: _Words) -> str:
    by = _as_list(step.get("by"))
    if not by:
        return f"Replaces the table by one row{_computes(step.get('named_aggs'), w)}"
    return f"One row per {w.columns(by)}{_computes(step.get('named_aggs'), w)}"


def _dynamic(step: Mapping, w: _Words) -> str:
    every, period = step.get("every", "?"), step.get("period")
    step_length = _duration(every, w)
    window = f"window of {step_length}" if period in (None, every) else f"window of length {_duration(period, w)}, one starting every {step_length},"
    within = f" for each {w.columns(step['group_by'])}" if step.get("group_by") else ""
    return f"One row per {window} on {w.columns(step.get('index_column'))}{within}{_computes(step.get('named_aggs'), w)}"


def _rolling(step: Mapping, w: _Words) -> str:
    period, index = _duration(step.get("period", "?"), w), w.columns(step.get("index_column"))
    closed = step.get("closed")
    if step.get("offset") is not None:
        window = f"a window of {period} on {index} that starts at {_duration(step['offset'], w)} from the row's own"
    else:
        window = {"right": f"the last {period} of {index}, the row's own included",
                  "left": f"the {period} of {index} before the row's own, which is not counted",
                  "both": f"the last {period} of {index}, both ends included",
                  "none": f"the last {period} of {index}, neither end included"}.get(closed, f"the last {period} of {index}")
    within = f", within each {w.columns(step['group_by'])}" if step.get("group_by") else ""
    kept = [w.column(c) for c in _as_list(step.get("index_column")) + _as_list(step.get("group_by"))]
    kept += [w.value(n) for n in (step.get("named_aggs") or {})]
    computed = [w.value(n) for n in (step.get("named_aggs") or {})]
    return f"For each row, computes {w.listed(computed)} over {window}{within}; keeps only {w.listed(kept)}"


def _others(w: _Words, stay: Sequence[str]) -> str:
    """What happens to the columns a reshaping step does not name: they are removed."""
    if w.known is not None and w.known.complete and not any(is_pattern(n) or n == "*" for n in stay):
        gone = [n for n in w.known.names if n not in stay]
        return f"; removes the columns {w.listed(gone)}" if gone else ""
    return "; other columns are removed"


def _pivot(step: Mapping, w: _Words) -> str:
    on, index, values = [str(c) for c in _as_list(step.get("on"))], step.get("index"), step.get("values")
    how = step.get("aggregate_function")
    rows = f"One row per {w.columns(index)}" if index is not None else "One row per combination of the other columns"
    filled = w.columns(values) if values is not None else "the other columns"
    if how == "len":
        filled = f"the number of rows of {filled}"
    combined = f"; several values for one place are combined ({how})" if how and how != "len" else ""
    only = " (only for the values listed in on_columns)" if step.get("on_columns") is not None else ""
    removed = _others(w, on + [str(c) for c in _as_list(index) + _as_list(values)]) if index is not None and values is not None else ""
    return f"{rows}; turns the values of {w.columns(on)} into new columns{only}, filled from {filled}{combined}{removed}"


def _unpivot(step: Mapping, w: _Words) -> str:
    on, index = step.get("on"), step.get("index")
    into = f"into {w.value(step.get('variable_name') or 'variable')} and {w.value(step.get('value_name') or 'value')}"
    if on is None:
        return f"Stacks every column except {w.columns(index)} {into}" if index is not None else f"Stacks every column {into}"
    stacked = f"Stacks {'' if any(is_pattern(str(c)) for c in _as_list(on)) else 'columns '}{w.columns(on)}"
    stay = [str(c) for c in _as_list(on) + _as_list(index)]
    certain = w.known is not None and w.known.complete and not any(is_pattern(c) or c == "*" for c in stay)
    if index is not None and _as_list(index) and not certain:
        return f"{stacked} {into}; keeps {w.columns(index)} beside them"
    return f"{stacked} {into}{_others(w, stay)}"


def _describe(step: Mapping, w: _Words) -> str:
    return "Replaces the table by a summary of each column"


# -- joins ------------------------------------------------------------------------------------------------------------

def _keys(step: Mapping, w: _Words) -> str:
    left, right = join_keys.key_columns(step)
    pairs = [w.value(a) if a == b else f"{w.value(a)} = {w.value(b)}" for a, b in zip(left, right)]
    return w.listed(pairs)


_JOIN_ADDS = {"left": "left join: every row is kept",
              "inner": "inner join: only rows with a match in both are kept",
              "right": "right join: every row of {other} is kept, rows with no match in {other} are removed",
              "full": "full join: every row of both is kept"}


def _join(step: Mapping, w: _Words) -> str:
    other, how = w.value(step.get("right_ingredient", "?")), step.get("how")
    if how == "cross":
        return f"Pairs every row with every row of {other}"
    keys = _keys(step, w)
    if how == "semi":
        return f"Keeps only rows that have a match in {other} on {keys}"
    if how == "anti":
        return f"Keeps only rows with no match in {other} on {keys}"
    kind = _JOIN_ADDS.get(how, "the kind of join is not written").format(other=other)
    return f"Adds {_added(step, w, how)} of {other}, matched on {keys} ({kind})"


def _added(step: Mapping, w: _Words, how: Any) -> str:
    """"no column" only where it is certain: every column of the joined table is a key that Polars merges into the key already there."""
    right = None if w.known is None else w.known.joined
    if right is None or not right.complete or step.get("coalesce") is False:
        return "the other columns"
    left_keys, right_keys = join_keys.key_columns(step)
    same = {b for a, b in zip(left_keys, right_keys) if a == b}
    if how in ("left", "inner"):
        merged = set(right_keys)                      # the joined table's key is dropped, whatever its name
    elif how in ("right", "asof") or (how == "full" and step.get("coalesce") is True):
        merged = same                                 # a key of another name stays as a column of its own
    else:
        return "the other columns"
    return "no column" if set(right.names) <= merged else "the other columns"


def _asof(step: Mapping, w: _Words) -> str:
    other, strategy = w.value(step.get("right_ingredient", "?")), step.get("strategy")
    left, right = join_keys.key_columns(step)
    mine, theirs = w.listed(left), w.listed(right)
    exact = step.get("allow_exact_matches") is not False
    match = {"backward": f"the last {theirs} {'at or ' if exact else ''}before {mine}",
             "forward": f"the first {theirs} {'at or ' if exact else ''}after {mine}",
             "nearest": f"the nearest {theirs} to {mine}{'' if exact else ', not an equal one'}"}.get(strategy, f"the {theirs} next to {mine}")
    by_left, by_right = _as_list(step.get("by_left", step.get("by"))), _as_list(step.get("by_right", step.get("by")))
    same = [w.value(a) if a == b else f"{w.value(a)} = {w.value(b)}" for a, b in zip(by_left, by_right)]
    within = f", within the same {w.listed(same)}" if same else ""
    apart = f", at most {w.value(step['tolerance'])} apart" if step.get("tolerance") is not None else ""
    return f"Adds {_added(step, w, 'asof')} of {other}, matched on {match}{within}{apart}"


def _join_where(step: Mapping, w: _Words) -> str:
    other, n = w.value(step.get("right_ingredient", "?")), len(_as_list(step.get("predicates")))
    meets = "the condition" if n == 1 else f"all {n} conditions"
    return f"Keeps each pair of a row and a row of {other} that meets {meets}; a row with no such partner is left out"


# -- composite steps --------------------------------------------------------------------------------------------------

def _complete(step: Mapping, w: _Words) -> str:
    marked = f" (marked in {w.value(step['new_column'])})" if step.get("new_column") else ""
    return f"Adds the missing combinations of {w.columns(step.get('columns'))}{marked}"


def _top_n(step: Mapping, w: _Words) -> str:
    n, column, target = step.get("n"), w.value(step.get("column", "?")), step.get("new_column", "?")
    most = "the most frequent value" if n == 1 else f"the {w.value(n)} most frequent values"
    counted = f" (frequency counts the different values of {w.value(step['count_distinct'])})" if step.get("count_distinct") else ""
    return f"{_first_up(w.verb(target))} {w.value(target)}: {most} of {column}{counted}, the rest {w.quoted(step.get('other_label', '?'))}"


def _plain(text: str) -> Callable[[Mapping, _Words], str]:
    return lambda step, w: text


_LINES: Dict[str, Callable[[Mapping, _Words], str]] = {
    "modif_filter": _filter,
    "modif_join_where": _join_where,
    "polars_all_horizontal": _across("true when all are true of"),
    "polars_any_horizontal": _across("true when any is true of"),
    "polars_bottom_k": lambda s, w: _best(s, w, "lowest", "highest"),
    "polars_cast": _cast,
    "polars_coalesce": _across("first filled value of"),
    "polars_count": _one_row("the number of filled values"),
    "polars_cum_count": _on_columns(_cum("running count of the filled values")),
    "polars_cum_sum": _on_columns(_cum("running total")),
    "polars_describe": _describe,
    "polars_drop": _drop,
    "polars_drop_nans": _drop_nans,
    "polars_drop_nulls": _drop_nulls,
    "polars_dt_truncate": _on_columns(lambda s, w: f"date cut down to the start of its period of {_duration(s.get('every', '?'), w)}"),
    "polars_explode": _explode,
    "polars_fill_nan": _on_columns(lambda s, w: f"replaces NaN (not a number) by {w.value(s.get('value'))}"),
    "polars_fill_null": _on_columns(_fill_null),
    "polars_first": _plain("Keeps the first row"),
    "polars_gather_every": _gather,
    "polars_group_by": _group_by,
    "polars_group_by_dynamic": _dynamic,
    "polars_head": _head("first"),
    "polars_interpolate": _on_columns(_interpolate),
    "polars_join": _join,
    "polars_join_asof": _asof,
    "polars_last": _plain("Keeps the last row"),
    "polars_limit": _head("first"),
    "polars_list_join": _on_columns(lambda s, w: f"list written as one text, joined by {w.quoted(s.get('separator', '?'))}"),
    "polars_list_slice": _on_columns(lambda s, w: "keeps a part of each list"),
    "polars_max": _one_row("the largest value"),
    "polars_max_horizontal": _across("largest of"),
    "polars_mean": _one_row("the mean"),
    "polars_mean_horizontal": _across("mean of", empties=True),
    "polars_median": _one_row("the median"),
    "polars_min": _one_row("the smallest value"),
    "polars_min_horizontal": _across("smallest of"),
    "polars_null_count": _one_row("the number of empty values"),
    "polars_pivot": _pivot,
    "polars_quantile": _quantile,
    "polars_rank": _on_columns(_rank),
    "polars_remove": _remove,
    "polars_rename": _rename,
    "polars_reverse": _plain("Reverses the order of the rows"),
    "polars_rolling": _rolling,
    "polars_round": _on_columns(_round),
    "polars_sample": _sample,
    "polars_select": _select,
    "polars_shift": _on_columns(_shift),
    "polars_slice": _slice,
    "polars_sort": _sort,
    "polars_std": _spread("standard deviation"),
    "polars_str_extract": _on_columns(lambda s, w: "takes a part of the text by a pattern"),
    "polars_str_replace_all": _on_columns(_replace),
    "polars_str_split": _on_columns(_split),
    "polars_str_splitn": _on_columns(lambda s, w: f"splits the text at {w.quoted(s.get('by', '?'))} into at most {w.value(s.get('n', '?'))} parts"),
    "polars_str_strip_chars": _on_columns(_strip),
    "polars_sum": _one_row("the sum"),
    "polars_sum_horizontal": _across("sum of", empties=True),
    "polars_tail": _head("last"),
    "polars_top_k": lambda s, w: _best(s, w, "highest", "lowest"),
    "polars_unique": _unique,
    "polars_unnest": _unnest,
    "polars_unpivot": _unpivot,
    "polars_var": _spread("variance"),
    "polars_with_columns": _with_columns,
    "polars_with_row_index": _row_index,
    "step_complete": _complete,
    "step_top_n_other": _top_n,
}
WORDED_ACTIONS = frozenset(_LINES)


def step_words(step: Any, names_before: Optional[Known] = None, *, full: bool = False) -> str:
    """One plain line for one step. `names_before`: the columns the recipe tells before the step (None: not known). `full`: no value and no list is
    shortened. A step that cannot be read is said so, never hidden."""
    if not isinstance(step, Mapping) or not isinstance(step.get("action"), str):
        return UNREADABLE
    action = step["action"]
    line = _LINES.get(action)
    if line is None:
        return f"a step the app has no words for ({action})"
    try:
        return line(step, _Words(names_before, full))
    except (AttributeError, KeyError, TypeError, ValueError):        # an argument of another form than the action takes (a draft, a broken recipe)
        return f"a step the app cannot read (the arguments of {action})"
