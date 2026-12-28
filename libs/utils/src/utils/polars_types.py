# engine: python-polars (the Polars dtype names a text file can hold, read from the installed Polars)
"""The Polars dtypes that a text file can hold, read from the installed Polars by trying each one on the CSV reader.

A recipe declares the type of a column with a Polars dtype name, and the declared dtype is handed to the CSV reader (spec
decision DEC27). The list is not kept by hand: each dtype is tried on sample text with the real reader, so a Polars upgrade
that adds or removes a readable dtype shows in `test_polars_types.py`, which pins the result.

# @deps
# provides: function:text_dtype_names, function:is_dtype_name, function:is_cast_type, function:dtype_with_parameters, function:format_problem, function:decimal_problem, constant:FORMAT_EXAMPLES, function:columns_taken, constant:PARAMETER_KEYS
# consumed_by: libs/utils/src/utils/recipe_check.py, libs/ingestion/src/ingestion/declared.py, libs/utils/src/utils/step_effects.py (columns_taken), libs/utils/tests/test_polars_types.py
# doc: .claude/design/recipe_format_spec.md (7.4; check FD02; R9)
# @end_deps
"""
import datetime
import io
import re
from functools import lru_cache
from typing import Any, Dict, Optional, Sequence, Tuple

import polars as pl

# Field keys that carry the parameters a dtype needs, and the dtypes that use them.
PARAMETER_KEYS: Dict[str, Tuple[str, ...]] = {
    "categories": ("Enum",),
    "precision": ("Decimal",),
    "scale": ("Decimal",),
    "format": ("Date", "Datetime", "Time"),
    "time_unit": ("Datetime",),
    "time_zone": ("Datetime",),
}

# The types whose text is read with a `format` the recipe must state (Eve, 2026-12-23, item 409: nothing is guessed), and two examples for each.
FORMAT_EXAMPLES: Dict[str, Tuple[str, str]] = {
    "Date": ("%Y-%m-%d", "%d/%m/%Y"),
    "Datetime": ("%Y-%m-%d %H:%M:%S", "%d/%m/%Y %H:%M"),
    "Time": ("%H:%M:%S", "%H:%M"),
}
# Two moments that differ in year, month, day, hour and minute: what a format writes of them must be read back.
_FORMAT_PROBES = (datetime.datetime(2003, 11, 29, 17, 48, 59), datetime.datetime(1999, 1, 5, 6, 7, 8))

_SAMPLES = {"Boolean": "true", "Date": "2024-01-02", "Datetime": "2024-01-02 03:04:05", "Time": "03:04:05", "Decimal": "1.5"}


def _probe_dtype(name: str):
    cls = getattr(pl, name)
    if name == "Enum":
        return pl.Enum(["a"]), "a"
    if name == "Decimal":
        return pl.Decimal(10, 2), _SAMPLES[name]
    sample = _SAMPLES.get(name, "1" if ("Int" in name or "Float" in name) else "a")
    return cls(), sample


@lru_cache(maxsize=1)
def text_dtype_names() -> Tuple[str, ...]:
    """The canonical names of the dtypes the installed Polars can read from text, sorted."""
    found = []
    for name in dir(pl):
        cls = getattr(pl, name)
        if not (isinstance(cls, type) and issubclass(cls, pl.DataType)) or cls is pl.DataType or cls.__name__ != name:
            continue
        try:
            dtype, sample = _probe_dtype(name)
            pl.read_csv(io.BytesIO(f"a\n{sample}\n".encode()), schema_overrides={"a": dtype})
        except Exception:  # a dtype that cannot be built without arguments or cannot be read from text
            continue
        found.append(name)
    return tuple(sorted(found))


def is_dtype_name(name: Any) -> bool:
    """True when `name` is the name of a Polars dtype, the words the step polars_cast can be given (the action and the check ST28 ask here).

    Wider than `text_dtype_names`: a column can be cast to a type that a text file cannot hold (Duration)."""
    cls = getattr(pl, name, None) if isinstance(name, str) else None
    return isinstance(cls, type) and issubclass(cls, pl.DataType) and cls is not pl.DataType


# One column of each ordinary kind: what a step can meet. A type that none of them can be turned into is a type polars_cast cannot give.
_CAST_SOURCES = (pl.Series(["1"]), pl.Series(["a"]), pl.Series([1]), pl.Series([1.0]), pl.Series([True]), pl.Series([datetime.date(2020, 1, 1)]))


@lru_cache(maxsize=None)
def is_cast_type(name: str) -> bool:
    """True when the step polars_cast can give the type `name`: a Polars dtype (`is_dtype_name`) that needs nothing beside its name (tried on the engine).

    The one source of the check ST28, of the action and of the types BLUEPRINT offers. Enum (categories), Array, Struct, Decimal (ST19), Object and Null are not."""
    if not is_dtype_name(name):
        return False
    for column in _CAST_SOURCES:
        try:
            column.cast(getattr(pl, name))
            return True
        except Exception:  # this kind of column cannot be turned into the type: the next one is tried
            continue
    return False


def dtype_with_parameters(name: str, field: dict):
    """The Polars dtype for a field: its name and the parameter keys of the field (categories, precision, scale, ...)."""
    cls = getattr(pl, name)
    if name == "Enum":
        return pl.Enum(field["categories"])
    if name == "Decimal":
        return pl.Decimal(field.get("precision"), field.get("scale", 0))
    if name == "Datetime":
        return pl.Datetime(field.get("time_unit", "us"), field.get("time_zone"))
    return cls()


def decimal_problem(field: dict) -> Optional[str]:
    """Why a Decimal field does not say how many digits to keep, in a few words; None when it does (Eve, 2026-12-23, item 417: never rounded silently).

    `scale` (digits after the point) is required; `precision` (digits in all, 1 to 38, the default) is not."""
    def whole(value) -> bool:
        return isinstance(value, int) and not isinstance(value, bool)

    scale, precision = field.get("scale"), field.get("precision")
    if scale is None:
        return "no number of decimals (scale) is written"
    if not whole(scale) or scale < 0:
        return f"scale is {scale!r}, not a whole number from 0"
    if precision is not None and not (whole(precision) and 1 <= precision <= 38):
        return f"precision is {precision!r}, not a whole number from 1 to 38"
    if scale > (precision if precision is not None else 38):
        return f"scale is {scale}, more than the {precision if precision is not None else 38} digits the number can hold"
    return None


def times_finer_than_microseconds(df: pl.DataFrame) -> Tuple[str, ...]:
    """The Time columns that hold digits below one microsecond: Python and pandas keep no such digit (TIME-NANOSECONDS-DRAW-1), so what shows or draws them
    must keep the digits as text or say what is cut."""
    return tuple(name for name, dtype in df.schema.items()
                 if dtype == pl.Time and bool((df[name].cast(pl.Int64) % 1000 != 0).any()))


def exact_times_as_text(df: pl.DataFrame) -> pl.DataFrame:
    """`df` for a table on the screen: a time, a duration or a date and time (also inside a list) with digits below one microsecond is shown as text, so that every
    digit is shown (Python, and with it the grid, keeps none below a microsecond)."""
    shown = []
    for name, dtype in df.schema.items():
        inner = dtype.inner if isinstance(dtype, pl.List) else dtype
        column = df[name].explode() if isinstance(dtype, pl.List) else df[name]
        if not _holds_nanoseconds(column, inner):
            continue
        if inner == pl.Time:
            text = lambda expr: expr.dt.to_string("%H:%M:%S%.f")
        elif inner == pl.Duration:
            text = lambda expr: expr.dt.to_string("polars")
        else:
            form = "%Y-%m-%dT%H:%M:%S%.f" + ("%:z" if inner.time_zone else "")
            text = lambda expr, form=form: expr.dt.to_string(form)
        shown.append(pl.col(name).list.eval(text(pl.element())) if isinstance(dtype, pl.List) else text(pl.col(name)))
    return df.with_columns(shown) if shown else df


def _holds_nanoseconds(column: pl.Series, dtype) -> bool:
    """True when a value of the column has digits below one microsecond. A Time counts nanoseconds always; a duration and a date and time only in the unit `ns`."""
    if not (dtype == pl.Time or (dtype in (pl.Duration, pl.Datetime) and dtype.time_unit == "ns")):
        return False
    return bool((column.to_physical() % 1000 != 0).any())


def columns_taken(pattern: str, names: Sequence[str]) -> Tuple[str, ...]:
    """The names of a table that a text such as `*` or `^n.*$`, written where a step lists its columns, takes: the engine's own answer, in the order of the table; none when the engine refuses the text."""
    try:
        return tuple(pl.LazyFrame(schema={name: pl.Null for name in names}).select(pl.col(pattern)).collect_schema().names())
    except Exception:  # noqa: BLE001 - not a pattern the engine knows: the step itself fails on it, with or without the column
        return ()


def columns_named(listed: Sequence[str], names: Sequence[str]) -> Tuple[str, ...]:
    """The columns a step really takes from its list: each entry that is a pattern (`*`, `^a.*$`) replaced by the names it matches among `names`; any other
    entry, and a pattern that matches none of them, stays as written."""
    found: list = []
    for entry in listed:
        found.extend(columns_taken(entry, names) or (entry,))
    return tuple(dict.fromkeys(found))


def _reads_back(type_name: str, form: str, moment: datetime.datetime) -> bool:
    """True when the engine writes `moment` with `form` and reads the same date (for a Time: hour and minute) back from that text."""
    series = pl.Series([moment])
    written = form.replace("%#z", "%z")      # `%#z` can be read but not written
    try:
        if type_name == "Datetime" and any(code in written for code in ("%z", "%:z", "%::z", "%Z", "%+", "%s")):
            series = series.dt.replace_time_zone("UTC")
        text = series.dt.strftime(written)
        if type_name == "Time":
            read = text.str.to_time(format=form, strict=False)[0]
            return read is not None and (read.hour, read.minute) == (moment.hour, moment.minute)
        reader = text.str.to_date if type_name == "Date" else text.str.to_datetime
        read = reader(format=form, strict=False)[0]
        return read is not None and (read.year, read.month, read.day) == (moment.year, moment.month, moment.day)
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException:  # noqa: BLE001 - an unknown code: the engine raises, or panics (not an Exception); both mean the format cannot be used
        return False


def _clock_problem(type_name: str, form: str) -> Optional[str]:
    """What is wrong with the clock part of a format the engine cannot read, when that is what is wrong: a 12-hour hour without AM or PM, or an hour without
    minutes. The date part being complete or not is not judged here."""
    codes = set(re.findall(r"%[-_0#:.]*([A-Za-z+%])", form)) - {"%"}
    if type_name == "Date" or codes & {"R", "T", "X", "r", "c", "s"} or "+" in codes:
        return None
    if codes & {"I", "l"} and not codes & {"p", "P"}:
        return f"the format {form!r} has an hour on the 12-hour clock (%I) without %p (AM or PM)"
    if codes & {"H", "k", "I", "l"} and "M" not in codes:
        return f"the format {form!r} has an hour without the minutes (%M)"
    return None


def format_problem(type_name: str, form: Any) -> Optional[str]:
    """Why `form` cannot be the `format` of a column of the type `type_name` (Date, Datetime or Time), in a few words; None when it can.

    Refused is only what can never give a right value: no format, not a text, an empty text, or a format from which the
    engine cannot read back the year, month and day (for a Time: the hour and minute). A two-digit year (`%y`) is allowed:
    the recipe says so."""
    if form is None:
        return "no format is written"
    if not isinstance(form, str) or not form.strip():
        return "the format is empty or is not a text"
    if all(_reads_back(type_name, form, moment) for moment in _FORMAT_PROBES):
        return None
    clock = _clock_problem(type_name, form)
    if clock is not None:
        return clock
    needs = "the hour and the minute" if type_name == "Time" else "the year, the month and the day"
    return f"the format {form!r} cannot give {needs}"


def decimal_cast_refusal(columns: Any) -> tuple:
    """(what is wrong, what to write) for a type step to Decimal (ST19 and the run): the step has no place to write how many decimals to keep, and the app does
    not choose it (items 417, 418)."""
    named = ", ".join(repr(column) for column in columns) if isinstance(columns, list) else repr(columns)
    return (f"polars_cast cannot turn the column {named} into Decimal: the step has no place to write the number of decimals, and the app does not choose it",
            "declare the column as Decimal with precision and scale in input_fields (a value with more decimals is then refused), or write a polars_with_columns "
            "step such as pl.col('x').cast(pl.Decimal(10, 2)), which rounds the decimals beyond the number you write")
