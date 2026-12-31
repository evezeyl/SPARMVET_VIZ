# engine: python-polars (builds Polars conditions for filters; the HOME table, the plot and the recipe action share it)
"""A filter value has the type of its column: one reading and one condition for the HOME table, the plot and the recipe action.

ADR-104 point 7 (Eve, 2026-11-14). The HOME filter panel stores the real value (a number for a number column, true or
false for a true/false column). Two modes read a value against the dtype of the column:

- `read_filter_value` (lenient): a value an older row or audit step holds as text is read as the type of the column, from the
  dtype the step carries or the schema of the table. A value that cannot be read is reported in plain words, never guessed.
- `check_filter_value` (strict): the mode of the recipe action `modif_filter`. No conversion: a value of another type is
  refused with a plain error (what the value is, what the column holds, how to fix it).

`filter_condition` builds the Polars condition for one filter row in either mode, so that the HOME table, the plot and the
recipe action keep the same rows. The choice for missing values (`na`) is applied by the caller (`keep_missing`).

Consumed by: app/modules/t3_audit_engine.py, libs/viz_factory/src/viz_factory/viz_factory.py,
libs/transformer/src/transformer/actions/modified.py, libs/utils/src/utils/t3_translator.py,
libs/utils/src/utils/recipe_check.py, app/handlers/filter_and_audit_handlers.py.
If deleted: the table, the plot and the action do not filter, and the export cannot type an old value.
"""
# @deps
# provides: function:kind_of, function:is_decimal, function:type_words, function:read_filter_value, function:check_filter_value, function:filter_condition, function:check_filter, function:reversed_range, function:unit_and_zone, function:duration_ns, constant:UNIT_NS, class:FilterValueError
# consumes: polars
# consumed_by: app/modules/t3_audit_engine.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/transformer/src/transformer/actions/modified.py, libs/utils/src/utils/t3_translator.py, libs/utils/src/utils/recipe_check.py, app/handlers/filter_and_audit_handlers.py, libs/utils/tests/test_filter_values.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-104
# @end_deps
import datetime
import re
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, localcontext
from typing import Any, Optional

import polars as pl

# A date and time as text: year-month-day, hour:minute, optional seconds with up to nine digits, optional offset (Z or +hh:mm).
_DATETIME_TEXT = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(:\d{2}(\.\d{1,9})?)?(Z|[+-]\d{2}:?\d{2})?$")
def _is_datetime_text(text: str) -> bool:
    """The text is a real date and time (a month 13 or an hour 25 is not)."""
    text = text.strip()
    if not _DATETIME_TEXT.match(text):
        return False
    try:
        datetime.date.fromisoformat(text[:10])
    except ValueError:
        return False
    hour, minute = int(text[11:13]), int(text[14:16])
    second = int(text[17:19]) if len(text) >= 19 and text[16] == ":" else 0
    return hour < 24 and minute < 60 and second < 60


_OFFSET = re.compile(r"(Z|[+-]\d{2}:?\d{2})$")
_DATETIME_FIX = "write the date and time as year-month-day hour:minute:second, for example 2020-01-31 10:30:00"
_WORDS = {"int": "whole numbers", "float": "decimal numbers", "bool": "true or false", "date": "dates", "datetime": "dates and times",
          "time": "times of day", "duration": "durations", "text": "text", "category": "categories"}

# A time of day as text: hour:minute, optional seconds with up to nine digits (a Polars Time keeps nanoseconds).
_TIME_TEXT = re.compile(r"^(\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,9}))?)?$")
_TIME_FIX = "write the time as hour:minute:second, for example 10:30:00 (up to nine digits after the second)"
# A duration as text: a number and a unit, for example "90 min" or "1.5 h" (a Polars Duration keeps one unit: ns, us or ms).
_DURATION_TEXT = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*(ns|us|ms|s|min|h|d|w)\s*$")
_FRACTION = re.compile(r"\.(\d+)")
UNIT_NS = {"ns": 1, "us": 10**3, "ms": 10**6, "s": 10**9, "min": 60 * 10**9, "h": 3600 * 10**9, "d": 86400 * 10**9, "w": 7 * 86400 * 10**9}
_DURATION_FIX = "write the duration as a number and a unit (ns, us, ms, s, min, h, d or w), for example 90 min or 1.5 h"


def _time_ns(text: str) -> int | None:
    """Nanoseconds since midnight of a time written as text, or None when it is not a real time (an hour 25 is not)."""
    m = _TIME_TEXT.match(text.strip())
    if not m:
        return None
    hour, minute, second = int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)
    if hour > 23 or minute > 59 or second > 59:
        return None
    fraction = int((m.group(4) or "").ljust(9, "0")) if m.group(4) else 0
    return ((hour * 60 + minute) * 60 + second) * 10**9 + fraction


def duration_ns(text: str) -> Decimal | None:
    """The nanoseconds of a duration written as text (exact, a Decimal), or None when it is not a number and a unit."""
    m = _DURATION_TEXT.match(text)
    return Decimal(m.group(1)) * UNIT_NS[m.group(2)] if m else None


def _ordering_key(value: Any, text_numbers: bool):
    """(family, key) of one end of a range as a recipe writes it: numbers, dates, dates and times, times of day, durations; None for anything else."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float, Decimal)):
        number = Decimal(repr(value)) if isinstance(value, float) else Decimal(value)
        return None if number.is_nan() else ("number", number)
    if isinstance(value, datetime.datetime):
        return ("datetime" if value.tzinfo is None else "instant"), (value, 0)
    if isinstance(value, datetime.date):
        return "date", value
    if isinstance(value, datetime.time):
        return "time", _time_ns(value.isoformat())
    if isinstance(value, datetime.timedelta):
        return "duration", Decimal(value // datetime.timedelta(microseconds=1)) * UNIT_NS["us"]
    if not isinstance(value, str):
        return None
    text = value.strip()
    if _is_datetime_text(text):
        fraction = _FRACTION.search(text)
        below_us = int(fraction.group(1).ljust(9, "0")[6:9]) if fraction else 0
        read = datetime.datetime.fromisoformat(_FRACTION.sub(lambda m: "." + m.group(1)[:6], text))
        return ("datetime" if read.tzinfo is None else "instant"), (read, below_us)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return "date", datetime.date.fromisoformat(text)
        except ValueError:
            return None
    if _time_ns(text) is not None:
        return "time", _time_ns(text)
    if duration_ns(text) is not None:
        return "duration", duration_ns(text)
    if text_numbers:
        try:
            number = Decimal(text)
        except ArithmeticError:
            return None
        return None if number.is_nan() else ("number", number)
    return None


def reversed_range(low: Any, high: Any, *, text_numbers: bool = True) -> bool:
    """True when both ends of a range are numbers, dates or times of one kind and the first is larger than the second (equal ends are a range).

    `text_numbers` False leaves a number written as text alone (a formula compares a text column as text). Ends that cannot be put in order
    without the column (a time with an offset and one without, two kinds, other values) are False: the check of the types speaks for them.
    """
    first, second = _ordering_key(low, text_numbers), _ordering_key(high, text_numbers)
    return first is not None and second is not None and first[0] == second[0] and first[1] > second[1]


def _duration_text(value: Any) -> str:
    """A duration as the text the panel stores: "<number> <unit>"; a timedelta is written in microseconds."""
    if isinstance(value, datetime.timedelta):
        return f"{(value.days * 86400 + value.seconds) * 10**6 + value.microseconds} us"
    m = _DURATION_TEXT.match(str(value))
    return f"{m.group(1)} {m.group(2)}" if m else str(value)


class FilterValueError(ValueError):
    """A filter value that does not fit its column. `problem` says what is wrong, `fix` what to write; both are plain words."""

    def __init__(self, problem: str, fix: str = "") -> None:
        self.problem, self.fix = problem, fix
        super().__init__(f"{problem}. Suggestion: {fix}" if fix else problem)


# The one operator that takes no value: it keeps the rows that have a value in the column. An empty text is a value.
HAS_VALUE = "has_value"


def kind_of(dtype: Any) -> str:
    """The family of a dtype (a Polars dtype or its name): int, float, bool, date, datetime, text, category (Categorical, Enum),
    time, duration, or other (unknown, binary, lists, ...)."""
    s = str(dtype) if dtype is not None else ""
    # startswith, not "in": a List(Int64) or an Array(Float64, 3) column is not a number column
    if s.startswith(("Int", "UInt")):
        return "int"
    if s.startswith(("Float", "Decimal")):
        return "float"
    if s == "Boolean":
        return "bool"
    if s == "Date":
        return "date"
    if s.startswith("Datetime"):
        return "datetime"
    if s == "Time":
        return "time"
    if s.startswith("Duration"):
        return "duration"
    if s.startswith(("Categorical", "Enum")):
        return "category"
    if s in ("String", "Utf8"):
        return "text"
    return "other"


def type_words(dtype: Any) -> str:
    """What the column holds, in words a HOME user reads: whole numbers, decimal numbers, true or false, dates, text."""
    return _WORDS.get(kind_of(dtype)) or (str(dtype) if dtype is not None else "values of an unknown type")


def _given(value: Any) -> str:
    if value is None:
        return "empty"
    if isinstance(value, bool):
        return "true or false"
    if isinstance(value, (int, float, Decimal)):
        return "a number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, (datetime.date, datetime.datetime)):
        return "a date"
    if isinstance(value, datetime.time):
        return "a time"
    if isinstance(value, datetime.timedelta):
        return "a duration"
    return "a list"


def _wrong(value: Any, dtype: Any, fix: str) -> FilterValueError:
    shown = repr(value) if isinstance(value, str) else str(value)
    return FilterValueError(f"The value {shown} is {_given(value)}, but this column holds {type_words(dtype)} ({dtype})", fix)


# A Decimal column also takes a number written as text: a YAML number loses the digits after about 16, a text keeps every one.
_DECIMAL_FIX = "write the value as a number, for example 90; to keep every digit of a long one, write it as text in quotes, for example \"0.100000000000000001\""


def _number_fix(kind: str) -> str:
    return "write the value as a number without quotes, for example 90" if kind in ("int", "float") else "write a value of that type"


# ---- Decimal columns: the value is compared exactly, as a Decimal, never through a float -------------------------------
# A number as text: sign, digits with an optional point, optional power of ten (no "nan", no "inf", no underscores).
_DECIMAL_NUMBER = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$")
_DECIMAL_POWER_LIMIT = 1000   # a value written with a power of ten beyond this is refused (a Decimal column holds 38 digits at most)


def is_decimal(dtype: Any) -> bool:
    return dtype is not None and str(dtype).startswith("Decimal")


def _decimal_shape(dtype: Any) -> tuple:
    """(precision, scale) of a Decimal dtype read from its name, as Polars writes it: Decimal(precision=20, scale=18)."""
    text = str(dtype)
    precision, scale = re.search(r"precision=(\d+)", text), re.search(r"scale=(\d+)", text)
    return (int(precision.group(1)) if precision else 38), (int(scale.group(1)) if scale else 0)


def _decimal_of(value: Any, dtype: Any) -> Decimal:
    """The exact Decimal of a filter value: a whole number, a decimal number or a number written as text.

    A float (a YAML number such as 0.1) is taken by its shortest written form (`repr`), never by its binary value: the user wrote
    0.1, not 0.1000000000000000055. Text that is no number, true or false, a list and an empty value are refused in the plain words
    of every number column.
    """
    if isinstance(value, bool) or value is None or isinstance(value, (list, tuple, dict)):
        raise _wrong(value, dtype, _DECIMAL_FIX)
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, int):
        number = Decimal(value)
    elif isinstance(value, float):
        number = Decimal(repr(value))
    elif isinstance(value, str) and _DECIMAL_NUMBER.match(value.strip()):
        number = Decimal(value.strip())
    else:
        raise _wrong(value, dtype, _DECIMAL_FIX)
    if not number.is_finite():
        raise _wrong(value, dtype, _DECIMAL_FIX)
    if number != 0 and abs(number.adjusted()) > _DECIMAL_POWER_LIMIT:
        raise FilterValueError(f"The value {str(value)[:40]!r} is written with a power of ten beyond {_DECIMAL_POWER_LIMIT}, but this column holds "
                               f"{type_words(dtype)} ({dtype})", "write a number this column can hold")
    return number


def _decimal_value(value: Any, dtype: Any) -> Any:
    """A value for a Decimal column, read exactly. A number stays as it is; a text (or a Decimal) becomes a float when the float holds
    every digit and the exact text when it does not ("0.100000000000000001" would lose digits as a float). Text, not a Decimal
    object: a session file and a recipe hold text and numbers only, and the comparison reads the text exactly."""
    number = _decimal_of(value, dtype)
    if isinstance(value, (int, float)) and not isinstance(value, Decimal):
        return value
    with localcontext() as ctx:
        ctx.prec = 4 * _DECIMAL_POWER_LIMIT
        as_float = float(number)
        if as_float - as_float == 0 and Decimal(repr(as_float)) == number:
            return as_float
        return format(number, "f")


def _decimal_condition(column: str, op: str, value: Any, dtype: Any, closed: str) -> pl.Expr:
    """The condition on a Decimal column: every operator compares exactly, as Decimals (eq, ne, gt, ge, lt, le, in, not_in, between).

    A value finer than the scale of the column lies between two values the column can hold: it equals no row, and greater than
    and less than stay right. A value beyond the largest value the column can hold is greater (or less, when negative) than
    every row. Nothing is cut, nothing is turned into a float. A row with no value stays without a value (`keep_missing`).
    """
    with localcontext() as ctx:
        ctx.prec = 4 * _DECIMAL_POWER_LIMIT   # Decimal arithmetic rounds to the context: none of the digits may be lost here
        return _decimal_expr(column, op, value, dtype, closed)


def _decimal_expr(column: str, op: str, value: Any, dtype: Any, closed: str) -> pl.Expr:
    col = pl.col(column)
    precision, scale = _decimal_shape(dtype)
    column_dtype = pl.Decimal(precision, scale)
    unit = Decimal(1).scaleb(-scale)
    top = Decimal(10) ** (precision - scale) - unit   # the largest value the column can hold

    def grid(number: Decimal) -> tuple:
        return number.quantize(unit, rounding=ROUND_FLOOR), number.quantize(unit, rounding=ROUND_CEILING)

    def literal(number: Decimal) -> pl.Expr:
        return pl.lit(pl.Series([number], dtype=column_dtype))

    def constant(flag: bool) -> pl.Expr:
        return pl.when(col.is_null()).then(pl.lit(None, dtype=pl.Boolean)).otherwise(pl.lit(flag))

    def compare(operator: str, number: Decimal) -> pl.Expr:
        if number > top:
            return constant(operator in ("ne", "lt", "le"))
        if number < -top:
            return constant(operator in ("ne", "gt", "ge"))
        below, above = grid(number)
        if below == above:
            right = literal(below)
            return {"eq": col == right, "ne": col != right, "gt": col > right, "ge": col >= right, "lt": col < right, "le": col <= right}[operator]
        if operator in ("eq", "ne"):
            return constant(operator == "ne")
        return col >= literal(above) if operator in ("gt", "ge") else col <= literal(below)

    if op == "between":
        if closed not in ("both", "left", "right", "none"):
            raise FilterValueError(f"The ends to include ({closed!r}) are not one of both, left, right, none", "write one of both, left, right, none")
        low, high = (_decimal_of(v, dtype) for v in value)
        return compare("ge" if closed in ("both", "left") else "gt", low) & compare("le" if closed in ("both", "right") else "lt", high)
    if op in ("in", "not_in"):
        raw = list(value) if isinstance(value, (list, tuple)) else [value]
        numbers = [_decimal_of(v, dtype) for v in raw]
        # a value the column cannot hold (finer than its scale, or too large) equals no row: it is left out of the list
        # every kept value is brought to the scale of the column first, as `compare` does: Polars reads the scale of a list from its first
        # item, so "1.0" before a value that uses all the digits would turn that value into a missing one
        holdable = [grid(n)[0] for n in numbers if abs(n) <= top and len(set(grid(n))) == 1]
        expr = col.is_in(pl.Series(holdable, dtype=column_dtype).implode()) if holdable else constant(False)
        return expr if op == "in" else ~expr
    return compare(op, _decimal_of(value, dtype))


def read_filter_value(value: Any, dtype: Any) -> Any:
    """Return `value` in the type of a column of `dtype`; raise FilterValueError when it cannot be read as that type.

    Number columns: a float column gets a float; an integer column gets an int when the value is integer-valued ("90", 90.0),
    else a float ("90.5"), never truncated. True or false columns: True, False, "true", "false" in any case. Date columns:
    a date or "YYYY-MM-DD". Date and time columns: the exact text "YYYY-MM-DD HH:MM:SS[.fraction][offset]" (a datetime gives its text; a date alone is refused). Category columns: text.
    Text and other columns: the value as it is. A Decimal column is read exactly: a number as it is (a float by the digits written),
    a number written as text as a float when the float keeps every digit and as its exact text when it does not.
    """
    kind = kind_of(dtype)
    if kind == "float" and is_decimal(dtype):
        return _decimal_value(value, dtype)
    if kind in ("int", "float"):
        if isinstance(value, bool) or value is None or isinstance(value, (list, tuple, dict)):
            raise _wrong(value, dtype, _number_fix(kind))
        try:
            if kind == "int" and not isinstance(value, float):
                try:
                    return int(str(value).strip())  # exact for integers a float cannot hold
                except ValueError:
                    pass
            number = float(value)
        except (ValueError, TypeError):
            raise _wrong(value, dtype, _number_fix(kind)) from None
        return int(number) if kind == "int" and number.is_integer() else number
    if kind == "bool":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.strip().lower() in ("true", "false"):
            return value.strip().lower() == "true"
        raise _wrong(value, dtype, "write true or false")
    if kind == "date":
        if isinstance(value, datetime.datetime):
            return value.date()
        if isinstance(value, datetime.date):
            return value
        try:
            if isinstance(value, str):
                return datetime.date.fromisoformat(value.strip())
        except ValueError:
            pass
        raise _wrong(value, dtype, "write the date as year-month-day, for example 2020-01-31")
    if kind == "datetime":
        # The exact text: nanoseconds and the offset survive; the column's own unit and zone read it in `filter_condition`.
        if isinstance(value, datetime.datetime):
            return value.isoformat()
        if isinstance(value, str) and _is_datetime_text(value):
            return value.strip()
        raise _wrong(value, dtype, _DATETIME_FIX)
    if kind == "time":
        if isinstance(value, datetime.time):
            return value.isoformat()
        if isinstance(value, str) and _time_ns(value) is not None:
            return value.strip()
        raise _wrong(value, dtype, _TIME_FIX)
    if kind == "duration":
        if isinstance(value, datetime.timedelta) or (isinstance(value, str) and duration_ns(value) is not None):
            return _duration_text(value)
        raise _wrong(value, dtype, _DURATION_FIX)
    if kind == "category" and not isinstance(value, str):
        raise _wrong(value, dtype, "write the value as text")
    return value


def check_filter_value(value: Any, dtype: Any) -> None:
    """Strict mode: raise FilterValueError unless `value` already has the type of a column of `dtype`. Nothing is converted.

    Number columns take a number (not text, not true/false; a Decimal column also takes a number written as text, which keeps every digit); text and category columns take text; true/false columns take True or
    False; date columns take a date, date and time columns a datetime (written without quotes in a recipe, which reads them as
    such). Time, duration and unknown columns are not judged here.
    """
    kind = kind_of(dtype)
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "float" and is_decimal(dtype) and (is_number or isinstance(value, (Decimal, str))):
        # A Decimal column takes a number, a Decimal and a number written as text (the only way to write a digit a float cannot hold);
        # text that is no number, nan and infinity are refused here in the plain words of every number column.
        _decimal_of(value, dtype)
        is_number = True
    if kind in ("int", "float") and not is_number:
        if is_decimal(dtype):
            raise _wrong(value, dtype, _DECIMAL_FIX)
        raise _wrong(value, dtype, _number_fix(kind))
    if kind in ("text", "category") and not isinstance(value, str):
        raise _wrong(value, dtype, "write the value as text, in quotes")
    if kind == "bool" and not isinstance(value, bool):
        raise _wrong(value, dtype, "write true or false without quotes")
    if kind == "date" and not (isinstance(value, datetime.date) and not isinstance(value, datetime.datetime)):
        raise _wrong(value, dtype, "write the date without quotes as year-month-day, for example 2020-01-31")
    if kind == "datetime" and not (isinstance(value, datetime.datetime) or (isinstance(value, str) and _is_datetime_text(value))):
        raise _wrong(value, dtype, _DATETIME_FIX + " (a text keeps every digit, a recipe cannot hold nanoseconds as a date)")
    if kind == "time" and not (isinstance(value, datetime.time) or (isinstance(value, str) and _time_ns(value) is not None)):
        raise _wrong(value, dtype, _TIME_FIX + " (in quotes, because a recipe reads 10:30:00 without quotes as a number)")
    if kind == "duration" and not (isinstance(value, datetime.timedelta) or (isinstance(value, str) and duration_ns(value) is not None)):
        raise _wrong(value, dtype, _DURATION_FIX + " (in quotes)")


def _refuse_operator(op: str, value: Any, dtype: Any) -> None:
    """The operator does not fit the type of the column: said in plain words, never zero rows and never a raw error."""
    kind = kind_of(dtype)
    if dtype is not None and kind == "other":
        raise FilterValueError(f"A filter on a column that holds {dtype} is not offered", "filter another column, or change this column in the recipe")
    if kind == "bool" and op in ("gt", "ge", "lt", "le", "between"):
        shown = value[0] if isinstance(value, (list, tuple)) and value else value
        raise FilterValueError(f"The value {shown} cannot be compared with greater than, less than or between: this column holds "
                               f"{type_words(dtype)} ({dtype})", "use equal, not equal, one of or none of")
    if op == "between" and kind not in ("int", "float", "date", "datetime", "time", "duration"):
        raise FilterValueError(f"between needs a column of numbers, dates or times, and this column holds {type_words(dtype)} ({dtype})",
                               "use a column of numbers, dates or times, or one of the other operators")


def check_filter(op: str, value: Any, dtype: Any) -> None:
    """Strict mode for a whole filter: raise FilterValueError when the operator does not fit the column or a value has the wrong type.

    One rule for the recipe checker and the recipe action. A list given to eq or ne is a list for in or not_in; a list with a
    comparison is a shape error reported elsewhere and is not judged here.
    """
    _refuse_operator(op, value, dtype)
    if op == HAS_VALUE:
        return
    if op in ("in", "not_in", "between"):
        values = list(value) if isinstance(value, (list, tuple)) else []
    else:
        values = list(value) if isinstance(value, (list, tuple)) and op in ("eq", "ne") else ([] if isinstance(value, (list, tuple)) else [value])
    for item in values:
        check_filter_value(item, dtype)


def _operand(value: Any, dtype: Any, strict: bool) -> Any:
    if strict:
        check_filter_value(value, dtype)
        return value
    return read_filter_value(value, dtype)


def unit_and_zone(dtype: Any) -> tuple:
    """The time unit (ms, us, ns) and time zone of a date and time dtype, read from its name; us and no zone when it says nothing."""
    text = str(dtype)
    unit = re.search(r"time_unit='(\w+)'", text)
    zone = re.search(r"time_zone='([^']+)'", text)
    return (unit.group(1) if unit else "us"), (zone.group(1) if zone else None)


def _wall_clock_in_zone(text: str, zone: str) -> pl.Series:
    """A wall-clock text read in `zone`, in microseconds; a time that does not exist there (the clock jumps over it) or exists twice (the clock goes
    back) is refused in plain words, never read as another time and never reported as an unreadable text."""
    naive = pl.Series([text]).str.to_datetime(time_unit="us")
    try:
        return naive.dt.replace_time_zone(zone, ambiguous="raise", non_existent="raise")
    except Exception as exc:
        if naive.dt.replace_time_zone(zone, ambiguous="earliest", non_existent="null").is_null().all():
            raise FilterValueError(
                f"The time {text} does not exist in the time zone of the column ({zone}) on that day: the clock jumps over it at the change to summer time",
                "choose a time before or after the change") from exc
        raise FilterValueError(
            f"The time {text} exists twice in the time zone of the column ({zone}) on that day: the clock goes back at the change to winter time, "
            "and the boxes of the dialog cannot say which of the two",
            "choose a time before or after the change; to pick one of the two, use the list (one of / none of), which holds each time with its offset") from exc


def _datetime_counts(values: list, dtype: Any) -> list:
    """Each value as its exact count in the unit of the column (since 1970, a time of a zone as its instant), a Python whole number: every date that can be typed,
    also one that a nanosecond column cannot hold (before 1677 or after 2262).

    A text without an offset is a wall-clock time in the zone of the column, an offset text is that instant; an offset on a column with no zone, a value finer
    than the column's unit and a text that is no date and time are refused in plain words (nothing is cut, nothing is read as UTC by chance). The date is read
    in microseconds, which hold every year, and the digits below a microsecond are added from the text."""
    unit, zone = unit_and_zone(dtype)
    counts = []
    for value in values:
        # PROVISIONAL (FILTER-PICKERS-1, an agent's choice, waits for Eve), point 7: a value finer than the unit of the column is refused, never cut (below).
        text = value.isoformat() if isinstance(value, datetime.datetime) else str(value).strip()
        if not _is_datetime_text(text):
            raise _wrong(value, dtype, _DATETIME_FIX)
        if zone is None and _OFFSET.search(text):
            raise FilterValueError(f"The value {text!r} has a time zone offset, but this column has no time zone ({dtype})",
                                   "write the date and time without an offset")
        try:
            if zone is not None and not _OFFSET.search(text):
                read = _wall_clock_in_zone(text, zone)
            else:
                read = pl.Series([text]).str.to_datetime(time_unit="us", time_zone=zone)
        except FilterValueError:
            raise
        except Exception:
            raise _wrong(value, dtype, _DATETIME_FIX) from None
        fraction = _FRACTION.search(text)
        below_us = int(fraction.group(1).ljust(9, "0")[6:9]) if fraction else 0
        ns = read.cast(pl.Int64)[0] * 1000 + below_us
        if ns % UNIT_NS[unit] != 0:
            raise FilterValueError(f"The value {text!r} is finer than the unit of this column ({unit}); it would be cut",
                                   f"write at most the digits of the unit ({unit})")
        counts.append(ns // UNIT_NS[unit])
    return counts


def _datetime_values(values: list, dtype: Any) -> pl.Series:
    """The values as one Series of the column's own dtype (unit and zone); every value must be one the column can hold (`_datetime_counts`)."""
    unit, zone = unit_and_zone(dtype)
    return pl.Series(_datetime_counts(values, dtype), dtype=pl.Int64).cast(pl.Datetime(unit, zone))


def _beyond_the_column(column: str, op: str, operands: list, dtype: Any, closed: str) -> Optional[pl.Expr]:
    """The condition on a date and time column when a value is a date the column itself cannot hold (a nanosecond column ends at the year 2262), else None.

    The column and the values are then compared as whole numbers of 128 bits: no date is wrapped round to another one, and every row is judged."""
    counts = _datetime_counts(operands, dtype)
    if all(-(2 ** 63) <= count < 2 ** 63 for count in counts):
        return None
    col = pl.col(column).to_physical().cast(pl.Int128)
    bounds = [pl.lit(count, dtype=pl.Int128) for count in counts]
    if op == "between":
        return col.is_between(bounds[0], bounds[1], closed=closed)
    if op in ("in", "not_in"):
        found = col.is_in(pl.lit(pl.Series(counts, dtype=pl.Int128)).implode())
        return found if op == "in" else ~found
    bound = bounds[0]
    return {"eq": col == bound, "ne": col != bound, "gt": col > bound, "ge": col >= bound, "lt": col < bound, "le": col <= bound}[op]


def _time_values(values: list, dtype: Any) -> pl.Series:
    """The values as one Series of Time (nanoseconds since midnight, exact), parsed from their text."""
    counts = []
    for value in values:
        text = value.isoformat() if isinstance(value, datetime.time) else str(value)
        ns = _time_ns(text)
        if ns is None:
            raise _wrong(value, dtype, _TIME_FIX)
        counts.append(ns)
    return pl.Series(counts, dtype=pl.Int64).cast(pl.Time)


def _duration_values(values: list, dtype: Any) -> pl.Series:
    """The values as one Series of Duration in the unit of the column; a value finer than that unit is refused (nothing is cut)."""
    unit, _zone = unit_and_zone(dtype)
    counts = []
    for value in values:
        text = _duration_text(value)
        ns = duration_ns(text)
        if ns is None:
            raise _wrong(value, dtype, _DURATION_FIX)
        count = ns / UNIT_NS[unit]
        # PROVISIONAL (FILTER-PICKERS-1, an agent's choice, waits for Eve), point 7: a value finer than the unit of the column is refused, never cut.
        if count != count.to_integral_value():
            raise FilterValueError(f"The value {text!r} is finer than the unit of this column ({unit}); it would be cut",
                                   f"write at most the digits of the unit ({unit}), for example a whole number of {unit}")
        counts.append(int(count))
    return pl.Series(counts, dtype=pl.Int64).cast(pl.Duration(unit))


_AS_SERIES = {"datetime": _datetime_values, "time": _time_values, "duration": _duration_values}


def _typed_series(values: list, dtype: Any) -> pl.Series:
    """The values as one Series of the dtype of the column: date and time, time of day and duration are parsed from their exact text."""
    return _AS_SERIES[kind_of(dtype)](values, dtype)


def filter_condition(column: str, op: str, value: Any, dtype: Any, closed: str = "both", *, strict: bool = False) -> pl.Expr:
    """The Polars condition of one filter row: `column` `op` `value`, the value read (or checked, `strict`) against `dtype`.

    A list given to eq or ne means in or not_in. `in` and `not_in` compare typed values, never their text; a date and time is
    parsed from its exact text into the unit and zone of the column. `between` takes [low, high] and `closed` (both, left, right,
    none) names the ends included; it needs a number or a date column. A column that holds a time, a duration or another type
    that is not offered, and true or false with a comparison, are refused in plain words. An unknown type (`dtype` None) compares
    text. The rows with no value are not handled here (`na`, `keep_missing`), except by `has_value`, which takes no value and keeps
    the rows that are not empty (null) and, in a column of decimal numbers (not Decimal), not NaN.
    """
    kind = kind_of(dtype)
    col = pl.col(column)
    if isinstance(value, (list, tuple)) and op in ("eq", "ne"):
        op = "in" if op == "eq" else "not_in"
    _refuse_operator(op, value, dtype)
    if op == HAS_VALUE:
        return col.is_not_null() & col.is_not_nan() if kind == "float" and not is_decimal(dtype) else col.is_not_null()
    if kind == "float" and is_decimal(dtype):
        # exact: a Decimal column is compared as Decimals, never through a float
        if op == "between":
            return _decimal_condition(column, op, [_operand(v, dtype, strict) for v in value], dtype, closed)
        if op in ("in", "not_in"):
            raw = list(value) if isinstance(value, (list, tuple)) else [value]
            return _decimal_condition(column, op, [_operand(v, dtype, strict) for v in raw], dtype, closed)
        return _decimal_condition(column, op, _operand(value, dtype, strict), dtype, closed)
    if kind == "datetime":
        listed = list(value) if isinstance(value, (list, tuple)) else [value]
        beyond = _beyond_the_column(column, op, [_operand(v, dtype, strict) for v in listed], dtype, closed)
        if beyond is not None:
            return beyond
    if op == "between":
        operands = [_operand(v, dtype, strict) for v in value]
        if kind in _AS_SERIES:
            pair = _typed_series(operands, dtype)
            lo, hi = pl.lit(pair.slice(0, 1)), pl.lit(pair.slice(1, 1))   # a Series, not Python objects: no digit is cut
        else:
            lo, hi = _numbers(operands, kind)
        return col.is_between(lo, hi, closed=closed)
    if op in ("in", "not_in"):
        raw = list(value) if isinstance(value, (list, tuple)) else [value]
        operands = [_operand(v, dtype, strict) for v in raw]
        if kind == "text":
            expr = col.is_in([str(v) for v in operands])
        elif kind == "category" or dtype is None:
            expr = col.cast(pl.Utf8).is_in([str(v) for v in operands])
        elif kind in _AS_SERIES:
            expr = col.is_in(_typed_series(operands, dtype).implode())
        else:
            expr = col.is_in(_numbers(operands, kind))
        return expr if op == "in" else ~expr
    operand = _operand(value, dtype, strict)
    if kind in _AS_SERIES:
        operand = pl.lit(_typed_series([operand], dtype))
    return {"eq": col == operand, "ne": col != operand, "gt": col > operand, "ge": col >= operand,
            "lt": col < operand, "le": col <= operand}[op]


def _numbers(values: list, kind: str) -> list:
    """A list of whole numbers and decimals is a list of numbers: when one is a decimal, all are, so Polars takes it as one list."""
    if kind in ("int", "float") and any(isinstance(v, float) for v in values):
        return [float(v) for v in values]
    return values
