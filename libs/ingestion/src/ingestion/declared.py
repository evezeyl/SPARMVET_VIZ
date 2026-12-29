# engine: python-polars (reads the declared types and missing-value texts into Polars)
"""Declared types and explicit missing values: what a data schema says is what is read (W5, DEC27, DEC28).

The file is read as text (nothing is inferred). For every declared field the recipe states, in the schema and optionally
per field: `strip` (strip whitespace of the text first) and `null_values` (the texts that mean "missing"); then the
declared Polars dtype is applied. Nothing is hidden: no list of words, no guessed type (`2022.0` read as an
integer fails and names the value). An empty cell is an empty text and is "no value" only when `""` is in the list of its column (D-1855).

Why a module of its own: the order is part of the meaning (strip, then the words, then the type) and the checker
(`utils.recipe_check`) and the engine must read the same keys.

Consumed by: DataIngestor.ingest_declared (ingestor.py). If deleted: no recipe in format 1 can be read.
"""
import re
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List

import polars as pl

from utils.errors import IngestionError
from utils.polars_types import FORMAT_EXAMPLES, decimal_problem, dtype_with_parameters, format_problem, text_dtype_names
from utils.recipe_check import old_type_word_fix

# @deps
# provides: function:apply_declared, function:unsaid_empty_cells, function:empty_cell_lists
# consumes: libs/utils/src/utils/polars_types.py, libs/utils/src/utils/recipe_check.py
# consumed_by: libs/ingestion/src/ingestion/ingestor.py, app/shared/build.py
# doc: .claude/design/recipe_format_spec.md (7.3, 7.4; DEC27, DEC28)
# @end_deps

EXAMPLES = 3   # offending values named in an error


def _fail(message: str, tip: str) -> IngestionError:
    return IngestionError(message, tip=tip)


def schema_keys(dataset_name: str, schema: Dict[str, Any]) -> None:
    """The two keys a data schema must state (no default): `null_values` (a list of texts) and `strip` (true or false)."""
    nulls, strip = schema.get("null_values"), schema.get("strip")
    if not (isinstance(nulls, list) and all(isinstance(w, str) for w in nulls)):
        raise _fail(f"Data schema '{dataset_name}': null_values is missing or is not a list of texts",
                    "Write null_values on the schema: the texts that mean missing (\"\" is an empty cell), or [] for none. NA is Namibia: list it only if it means missing here.")
    if not isinstance(strip, bool):
        raise _fail(f"Data schema '{dataset_name}': strip is missing or is not true or false",
                    "Write strip: true or false on the schema (whether whitespace around a text is removed before the null words are applied).")


def field_dtype(dataset_name: str, slug: str, field: Dict[str, Any]):
    """The Polars dtype of a field, or an IngestionError that names the field and what to write."""
    name = (field or {}).get("type")
    if name is None:
        raise _fail(f"Data schema '{dataset_name}', field '{slug}': type is missing",
                    f"Write a Polars dtype for '{slug}', for example type: String. Allowed: {', '.join(text_dtype_names())}.")
    if name not in text_dtype_names():
        fix = old_type_word_fix(name)
        hint = "" if fix is None else " " + fix[0].upper() + fix[1:] + ("" if fix.endswith(".") else ".")
        raise _fail(f"Data schema '{dataset_name}', field '{slug}': '{name}' is not a Polars dtype that a text file can hold.{hint}",
                    f"Allowed: {', '.join(text_dtype_names())}.")
    if name in FORMAT_EXAMPLES:
        problem = format_problem(name, field.get("format"))
        if problem is not None:
            first, second = FORMAT_EXAMPLES[name]
            raise _fail(f"Data schema '{dataset_name}', field '{slug}': the type is {name} and {problem}. The app does not guess how it is written.",
                        f"Write format for '{slug}', as the data is written: for example format: '{first}' or format: '{second}'.")
    if name == "Decimal":
        problem = decimal_problem(field)
        if problem is not None:
            raise _fail(f"Data schema '{dataset_name}', field '{slug}': the type is Decimal and {problem}. The app does not choose how many to keep.",
                        f"Write scale for '{slug}', the number of digits after the point: for example scale: 2 or scale: 0.")
    try:
        return name, dtype_with_parameters(name, field)
    except KeyError as exc:
        raise _fail(f"Data schema '{dataset_name}', field '{slug}': type {name} needs the key {exc}",
                    "Enum needs categories (the levels, in order); Decimal needs precision (and scale).")


def _parse(column: pl.Expr, name: str, dtype, field: Dict[str, Any]) -> pl.Expr:
    """The parse of a cleaned text column; a value that does not fit becomes null here and is reported by the caller."""
    text = column
    if name == "String":
        return text
    if name == "Boolean":
        return text.str.to_lowercase().replace_strict({"true": True, "false": False}, default=None, return_dtype=pl.Boolean)
    if name == "Date":
        return text.str.to_date(format=field["format"], strict=False)
    if name == "Datetime":
        return text.str.to_datetime(format=field["format"], time_unit=field.get("time_unit", "us"),
                                    time_zone=field.get("time_zone"), strict=False)
    if name == "Time":
        return text.str.to_time(format=field["format"], strict=False)
    return text.cast(dtype, strict=False)


def _year_not_written(column: pl.Expr, name: str, dtype, field: Dict[str, Any]) -> pl.Expr:
    """True where a year before 1000 was read from a text that does not write it with four digits: '24' read by %Y is the year 24."""
    year = _parse(column, name, dtype, field).dt.year()
    return (year < 1000) & column.str.contains(year.cast(pl.String).str.zfill(4), literal=True).not_()


def _add_short_years(lf: pl.LazyFrame, fields: Dict[str, Any], short_years: Dict[str, pl.Expr], problems: List[str], tips: List[str]) -> None:
    """One sentence and one suggestion for each date column that holds a year the text does not write."""
    if not short_years:
        return
    found = lf.select([pl.struct(text=pl.col(slug), year=_parse(pl.col(slug), fields[slug]["type"], None, fields[slug]).dt.year())
                       .filter(flag).unique(maintain_order=True).head(EXAMPLES).implode().alias(slug)
                       for slug, flag in short_years.items()]).collect()
    for slug in short_years:
        rows = found[slug][0].to_list()
        if not rows:
            continue
        shown = ", ".join(f"{row['text']!r} (read as the year {row['year']})" for row in rows)
        problems.append(f"The column '{slug}' is declared as {fields[slug]['type']} with the format {fields[slug]['format']!r}. "
                        f"The data holds {_what_is_held(shown, len(rows))}: the year is not written with four digits.")
        tips.append(f"Suggestion: write %y in `format` of '{slug}' if the year has two digits, or correct the data. "
                    "A year before 1000 is written with four digits (0024).")


def _may_be_rounded(column: pl.Expr, scale: int) -> pl.Expr:
    """The texts that can hold more digits after the point than the column keeps: more digits written, or a power of ten."""
    return column.str.contains(rf"[eE]|\.\d{{{scale + 1},}}")


def _add_rounded(lf: pl.LazyFrame, fields: Dict[str, Any], decimals: Dict[str, pl.Expr], problems: List[str], tips: List[str]) -> None:
    """One sentence and one suggestion for each Decimal column that holds a value the declared scale would round."""
    for slug, flag in decimals.items():
        field = fields[slug]
        candidates = lf.select(text=pl.col(slug).filter(flag).unique(maintain_order=True)).collect()["text"]
        read = candidates.cast(dtype_with_parameters("Decimal", field), strict=False)
        rounded = [text for text, value in zip(candidates.to_list(), read.to_list()) if Decimal(text) != value][:EXAMPLES]
        if not rounded:
            continue
        shown = ", ".join(repr(v) for v in rounded)
        problems.append(f"The column '{slug}' is declared as Decimal with scale {field['scale']} (digits after the point). "
                        f"The data holds {_what_is_held(shown, len(rounded))}, which {'has' if len(rounded) == 1 else 'have'} more digits than that: "
                        "no value is rounded.")
        tips.append(f"Suggestion: raise `scale` of '{slug}' in the recipe, or declare '{slug}' Float64 (about 15 exact digits) or String; "
                    "or correct the data.")


def _outside_nanoseconds(column: pl.Expr, name: str, dtype, field: Dict[str, Any]) -> pl.Expr:
    """True where nanoseconds give another day than microseconds for the same text: the engine wraps a date outside about 1677 to 2262 to a wrong one."""
    with_ns = _parse(column, name, dtype, field).dt.date()
    with_us = _parse(column, name, pl.Datetime("us", field.get("time_zone")), {**field, "time_unit": "us"}).dt.date()
    return with_ns != with_us


def _add_outside_nanoseconds(lf: pl.LazyFrame, fields: Dict[str, Any], outside: Dict[str, pl.Expr], problems: List[str], tips: List[str]) -> None:
    """One sentence and one suggestion for each column in nanoseconds that holds a date the unit cannot hold."""
    if not outside:
        return
    found = lf.select([pl.col(slug).filter(flag).unique(maintain_order=True).head(EXAMPLES).implode().alias(slug) for slug, flag in outside.items()]).collect()
    for slug in outside:
        values = found[slug][0].to_list()
        if not values:
            continue
        shown = ", ".join(repr(v) for v in values)
        problems.append(f"The column '{slug}' is declared as Datetime with time_unit ns, which holds only the years 1677 to 2262. "
                        f"The data holds {_what_is_held(shown, len(values))}, outside that range: it would be read as another date.")
        tips.append(f"Suggestion: remove `time_unit` of '{slug}' (microseconds hold these dates), or correct the data.")


def _add_too_large(lf: pl.LazyFrame, fields: Dict[str, Any], too_large: Dict[str, pl.Expr], problems: List[str], tips: List[str]) -> None:
    """One sentence and one suggestion for each Float column that holds a number its type would turn into infinity."""
    if not too_large:
        return
    found = lf.select([pl.col(slug).filter(flag).unique(maintain_order=True).head(EXAMPLES).implode().alias(slug) for slug, flag in too_large.items()]).collect()
    for slug in too_large:
        values = found[slug][0].to_list()
        if not values:
            continue
        shown = ", ".join(repr(v) for v in values)
        problems.append(f"The column '{slug}' is declared as {fields[slug]['type']}. The data holds {_what_is_held(shown, len(values))}, "
                        f"which {'is' if len(values) == 1 else 'are'} too large for that type and would become infinite.")
        tips.append(f"Suggestion: declare '{slug}' Float64 (up to about 1.8e308) or String, or correct the data.")


def _refuse_summer_time(lf: pl.LazyFrame, dataset_name: str, fields: Dict[str, Any], slugs: List[str]) -> None:
    """A wall-clock time of a column with a time zone that the clock jumps over, or shows twice, is refused with the column, the value and the way out,
    before the parse that would stop on it with the engine's own words. A format that reads the offset (%z) names each instant and is not looked at."""
    problems: List[str] = []
    for slug in slugs:
        field = fields[slug]
        zone = field.get("time_zone")
        if field.get("type") != "Datetime" or not zone or re.search(r"%[:#]*z|%\+", field["format"]):
            continue
        naive = _parse(pl.col(slug), "Datetime", None, {**field, "time_zone": None})
        jumped = naive.dt.replace_time_zone(zone, ambiguous="earliest", non_existent="null").is_null()
        twice = naive.dt.replace_time_zone(zone, ambiguous="null", non_existent="null").is_null() & jumped.not_()
        found = lf.select([pl.col(slug).filter(naive.is_not_null() & flag).unique(maintain_order=True).head(EXAMPLES).implode().alias(name)
                           for name, flag in (("jumped", jumped), ("twice", twice))]).collect()
        for name, what in (("jumped", "the clock jumps over it at the change to summer time, so it does not exist on that day"),
                           ("twice", "the clock goes back at the change to winter time, so it exists twice on that day and the app does not choose which of the two is meant")):
            values = found[name][0].to_list()
            if values:
                shown = ", ".join(repr(v) for v in values)
                problems.append(f"The column '{slug}' is declared as Datetime with the time zone {zone}. The data holds {_what_is_held(shown, len(values))}: {what}.")
    if problems:
        raise _fail(f"Data schema '{dataset_name}': times that the time zone cannot hold. " + " ".join(problems),
                    "Suggestion: write each time with its offset in the data (for example +01:00 or +02:00) and add %:z to `format`. "
                    "Suggestion: correct the time in the data.")


def _refuse_typed(lf: pl.LazyFrame, dataset_name: str, fields: Dict[str, Any], changed: Dict[str, pl.Expr], other_kind: Dict[str, Any]) -> None:
    """Refuse what a column that already has a type in the file cannot give: another kind of type (String too: the app turns nothing into text), and a value the
    declared type does not keep. A decimal number declared as a smaller Float type is rounded to it, as a written number is (`_changed`)."""
    problems, tips = [], []
    for slug, source in other_kind.items():
        problems.append(f"The column '{slug}' is declared as {fields[slug]['type']}, and the file holds it as {source}. The app does not convert it.")
        if fields[slug].get("is_entity_id"):                     # a number type is no way out: an id is String or Categorical (E03)
            tips.append(f"Suggestion: save the id column '{slug}' as text in the file. An id is declared as String or Categorical, not as a number.")
        else:
            tips.append(f"Suggestion: declare the type that column '{slug}' has in the file, or change the file.")
    if changed:
        found = lf.select([pl.col(slug).filter(flag).unique(maintain_order=True).head(EXAMPLES).cast(pl.String).implode().alias(slug)
                           for slug, flag in changed.items()]).collect()
        for slug in changed:
            values = found[slug][0].to_list()
            if values:
                problems.append(f"The column '{slug}' is declared as {fields[slug]['type']}. The file holds {_what_is_held(', '.join(values), len(values))}, "
                                "which that type cannot keep unchanged.")
                tips.append(f"Suggestion: declare a type for '{slug}' that holds these values, or correct the data.")
    if problems:
        raise _fail(f"Data schema '{dataset_name}': values that do not fit the declared type. " + " ".join(problems), " ".join(dict.fromkeys(tips)))


def _what_is_held(shown: List[str], count: int) -> str:
    """'the value X' for one value, 'the values X, Y' for several."""
    return f"the value {shown}" if count == 1 else f"the values {shown}"


def _held(values: List[str]) -> str:
    """The offending values of a column as a message names them; an empty cell is called so, not shown as ''."""
    written = [v for v in values if v != ""]
    if len(written) == len(values):
        return _what_is_held(", ".join(repr(v) for v in written), len(written))
    if not written:
        return "an empty cell"
    return f"{_what_is_held(', '.join(repr(v) for v in written), len(written))} and an empty cell"


def empty_cell_lists(columns, fields: Dict[str, Any]) -> str:
    """Where the empty text is to be added for `columns`: the list of the table, and the list of each column that has its own (it takes the place of the table's)."""
    own = [c for c in columns if "null_values" in (fields.get(c) or {})]
    named = ", ".join(f"'{c}'" for c in own)
    places = ["`null_values` of the table"] if len(own) < len(columns) else []
    if own:
        places.append(f"`null_values` of the column {named} (it has its own list)" if len(own) == 1 else
                      f"`null_values` of the columns {named} (each has its own list)")
    return " and ".join(places)


def unsaid_empty_cells(lf: pl.LazyFrame, schema: Dict[str, Any], fields: Dict[str, Any]) -> Dict[str, int]:
    """{column: number of empty cells} of a table as read, for the columns whose list of missing-value texts does not name the empty text: these cells stayed
    empty texts. Only a text column can hold one (a number or a date column with such a cell is refused at the read). Only columns that have one are named."""
    present = lf.collect_schema()
    asked = [slug for slug, field in fields.items()
             if slug in present and "" not in (field or {}).get("null_values", schema.get("null_values") or [])
             and present[slug].base_type() in (pl.String, pl.Categorical, pl.Enum)]
    if not asked:
        return {}
    counts = lf.select([(pl.col(slug).cast(pl.String) == "").sum().alias(slug) for slug in asked]).collect()
    return {slug: counts[slug][0] for slug in asked if counts[slug][0]}


def _type_hint(slug: str, type_name: str) -> str:
    """What to try when a column's values do not fit its type: the suggestion that makes sense for that type."""
    base = f"Suggestion: correct the data, or declare the type that column '{slug}' really has"
    if type_name == "Decimal":
        return f"{base} (String if it is text). Suggestion: a number with more digits than `precision` of '{slug}' allows does not fit: raise `precision` (at most 38). "
    if type_name in ("Float64", "Float32", "Float16"):
        return f"{base} (String if it is text). "
    if type_name.startswith(("Int", "UInt")):
        return f"{base} (Float64 for decimals, String if it is text). "
    if type_name in ("Date", "Datetime", "Time"):
        return f"{base} (String if it is text). Suggestion: check that `format` of '{slug}' says how the data is written (for example %Y-%m-%d or %d/%m/%Y). "
    if type_name == "Boolean":
        return f"{base} (String if it is text). Suggestion: a Boolean reads the words true and false (upper or lower case); change the data. "
    return f"{base}. "


# The types of a column that holds text: what a TSV read gives, and a Parquet column of texts, of categories or of no value at all
TEXT_TYPES = (pl.String, pl.Categorical, pl.Enum, pl.Null)


def _fits(source, name: str, dtype, field: Dict[str, Any]):
    """The Polars type a column that already has a type (a Parquet file) is converted to for the declared type, or None when the two are different kinds."""
    if name.startswith(("Int", "UInt", "Float")) or name == "Decimal":
        return dtype if source.is_numeric() else None
    if name == "Datetime":
        same = source.base_type() == pl.Datetime and source.time_zone == field.get("time_zone")
        return pl.Datetime(field.get("time_unit", "us"), field.get("time_zone")) if same else None
    return dtype if name in ("Date", "Time", "Boolean") and source.base_type() == dtype else None


def _changed(column: pl.Expr, source, target) -> pl.Expr:
    """True where the conversion of a typed column would not keep the value: it gives no value, or another one. Between two Float types the precision is what the
    declared type holds (as for a written number), so only a number that becomes infinite counts."""
    converted = column.cast(target, strict=False)
    if source.is_float() and target.is_float():
        lost = converted.is_infinite() & column.is_infinite().not_()
    else:
        lost = converted.is_null() | converted.cast(source, strict=False).ne_missing(column)
    return column.is_not_null() & lost


_TOO_MANY_DIGITS = re.compile(r"\.\d{9}\d*[1-9]")


def _value_of(word: str, source, field: Dict[str, Any]):
    """The value of the type `source` that the text `word` writes, as a Series of one value; None when the column cannot hold what is written ("NA" in a number
    column, 999 in Int8, a finer time than the column keeps). That is no error: such a word names no cell of this column, as in a text file."""
    text = pl.Series("word", [word], dtype=pl.String)
    base = source.base_type()
    try:
        if source.is_integer():
            value = text.cast(source, strict=False)
        elif source.is_float():
            value = text.cast(pl.Float64, strict=False).cast(source, strict=False)         # in the column's own precision: -99.9 of a Float32 column is its Float32 value
            if value[0] is not None and ((value[0] == 0 and Decimal(word) != 0) or (value.is_infinite()[0] and "inf" not in word.lower())):
                return None                                 # too small or too large for the column: it writes no value the column holds
        elif source.is_decimal():
            value = text.cast(source, strict=False)
            if value[0] is not None and value[0] != Decimal(word):     # the reader rounds -99.999 to -100.00: not what is written
                return None
        elif base == pl.Boolean:
            value = text.str.to_lowercase().replace_strict({"true": True, "false": False}, default=None, return_dtype=pl.Boolean)
        elif base in (pl.Date, pl.Time, pl.Datetime) and field.get("type") == base.__name__:
            read = text.to_frame().select(_parse(pl.col("word"), field["type"], None, field))["word"]      # the recipe's format, unit and time zone
            value = read.cast(source, strict=False)         # then the column's own unit
            if value[0] is None or value.cast(read.dtype, strict=False)[0] != read[0] or _cut_by_the_read(text, read, field):
                return None
        else:
            return None
    except (pl.exceptions.PolarsError, InvalidOperation):
        return None
    return value if value[0] is not None else None


def _cut_by_the_read(word: pl.Series, read: pl.Series, field: Dict[str, Any]) -> bool:
    """True when the text writes a finer time than `read`, its value, holds (a fraction below the unit; a time of day in a date): the value is another one then."""
    if _TOO_MANY_DIGITS.search(word[0]):
        return True                                             # below a nanosecond, which every parse cuts
    time = word.str.to_time(format=field["format"], strict=False)       # the time of day that is written, in ns, for any year; None: no time is written
    if time[0] is None:
        return False
    if read.dtype == pl.Date:
        return time.cast(pl.Int64)[0] != 0
    return time.dt.nanosecond()[0] != read.dt.nanosecond()[0]


def _listed_as_missing(column: pl.Expr, source, words: List[str], field: Dict[str, Any]):
    """True where a typed column holds a value that a text of `null_values` writes, compared in the column's own type; None when no text of the list writes one."""
    values = [value for value in (_value_of(word, source, field) for word in words) if value is not None]
    return column.is_in(pl.concat(values).implode()) if values else None


def apply_declared(lf: pl.LazyFrame, dataset_name: str, schema: Dict[str, Any], fields: Dict[str, Any]) -> pl.LazyFrame:
    """Strip, apply the null words, then parse each declared column with its declared dtype (all text on entry)."""
    schema_keys(dataset_name, schema)
    columns = lf.collect_schema()
    present = columns.names()
    cleaned: List[pl.Expr] = []
    parsed: List[pl.Expr] = []
    checks: Dict[str, pl.Expr] = {}
    short_years: Dict[str, pl.Expr] = {}
    decimals: Dict[str, pl.Expr] = {}
    too_large: Dict[str, pl.Expr] = {}
    outside_ns: Dict[str, pl.Expr] = {}
    changed: Dict[str, pl.Expr] = {}
    other_kind: Dict[str, Any] = {}
    for slug, field in fields.items():
        field = field or {}
        name, dtype = field_dtype(dataset_name, slug, field)
        if slug not in present:
            continue
        words = field.get("null_values", schema["null_values"])
        strip = field.get("strip", schema["strip"])
        # WHY: a column that already has a type (a Parquet file) holds no text to strip; a value that `null_values` writes becomes "no value", as in a text file
        if columns[slug].base_type() not in TEXT_TYPES:
            found = _listed_as_missing(pl.col(slug), columns[slug], words, field)
            if found is not None:
                cleaned.append(pl.when(found).then(None).otherwise(pl.col(slug)).alias(slug))
            continue
        text = pl.col(slug).cast(pl.String)
        if strip:
            text = text.str.strip_chars()
        if words:
            text = pl.when(text.is_in(words)).then(None).otherwise(text)
        cleaned.append(text.alias(slug))
    lf = lf.with_columns(cleaned)
    for slug, field in fields.items():
        field = field or {}
        if slug not in present:
            continue
        name, dtype = field_dtype(dataset_name, slug, field)
        source = columns[slug]
        if source.base_type() not in TEXT_TYPES:
            target = _fits(source, name, dtype, field)
            if target is None:
                other_kind[slug] = source
                continue
            parsed.append(pl.col(slug).cast(target, strict=False).alias(slug))
            changed[slug] = _changed(pl.col(slug), source, target)
            continue
        if name == "String":
            continue
        parsed.append(_parse(pl.col(slug), name, dtype, field).alias(slug))
        checks[slug] = pl.col(slug).is_not_null() & _parse(pl.col(slug), name, dtype, field).is_null()
        if name in ("Date", "Datetime"):
            short_years[slug] = _year_not_written(pl.col(slug), name, dtype, field)
        if name == "Datetime" and field.get("time_unit") == "ns":
            outside_ns[slug] = _outside_nanoseconds(pl.col(slug), name, dtype, field)
        if name.startswith("Float"):
            # "inf" and "Infinity" written on purpose hold the letters "inf"; a number that is only too large does not
            too_large[slug] = _parse(pl.col(slug), name, dtype, field).is_infinite() & pl.col(slug).str.to_lowercase().str.contains("inf", literal=True).not_()
        if name == "Decimal":
            decimals[slug] = _may_be_rounded(pl.col(slug), field["scale"]) & _parse(pl.col(slug), name, dtype, field).is_not_null()
    _refuse_typed(lf, dataset_name, fields, changed, other_kind)
    if not parsed:
        return lf
    _refuse_summer_time(lf, dataset_name, fields, list(checks))
    # one pass finds every value that the declared type cannot read, so the error names the column and the values
    bad = lf.select([pl.col(slug).filter(flag).unique(maintain_order=True).head(EXAMPLES).implode().alias(slug) for slug, flag in checks.items()]).collect()
    problems, tips, holds_empty = [], [], []
    refused: Dict[str, List[str]] = {}
    for slug in checks:
        values = bad[slug][0].to_list()
        if not values:
            continue
        refused[slug] = values
        if fields[slug]["type"] == "Enum":
            levels = ", ".join(str(c) for c in fields[slug]["categories"])
            plural = len(values) != 1
            problems.append(f"The column '{slug}' is declared as Enum with the values {levels}. The data holds {_held(values)}, "
                            f"which {'are' if plural else 'is'} not in that list.")
            tips.append(f"Suggestion: add the value to `categories` of '{slug}' in the recipe if it is a real level. "
                        "Suggestion: correct the data if it is a typing error (the values are compared exactly, upper and lower case differ).")
        else:
            problems.append(f"The column '{slug}' is declared as {fields[slug]['type']}. The data holds {_held(values)}, "
                            "which cannot be read as that type.")
            tips.append(_type_hint(slug, fields[slug]["type"]) + "Suggestion: list the word in null_values if it means missing.")
        if "" in values:
            holds_empty.append(slug)
            tips.append(f'Suggestion: if an empty cell means no value here, add "" to {empty_cell_lists([slug], fields)}; or fill the cell in the data.')
    _add_short_years(lf, fields, short_years, problems, tips)
    _add_rounded(lf, fields, decimals, problems, tips)
    _add_too_large(lf, fields, too_large, problems, tips)
    _add_outside_nanoseconds(lf, fields, outside_ns, problems, tips)
    if problems:
        error = _fail(f"Data schema '{dataset_name}': values that do not fit the declared type. " + " ".join(problems), " ".join(dict.fromkeys(tips)))
        error.holds_empty_cell = bool(holds_empty)      # the app adds what it knows and the reader does not: whose copy of the recipe was read
        error.refused_values = refused                   # the reader of the file says on which lines they stand (file_faults.value_places)
        raise error
    return lf.with_columns(parsed)
