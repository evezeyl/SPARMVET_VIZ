# engine: python-polars (suggests the input fields of a table from the whole text of its data file)
"""The suggestion of the `input_fields` of a table from its data file: one field per column, a type, the original name.

This is the one place of the suggestion. It is in `utils` so that a user space can use it without importing another one (D-1153, D-1163; BP-S11c). Nothing here decides for the
recipe maker: it is a proposal, shown before it is applied, and every field can be corrected or deleted (D-1153, D-1188).

The rule of the type (BP-S12d; D-1188, D-1181; the exact rule is PROVISIONAL, `spaces/TEST_LAB.md` section 13): EVERY row of a column is read as text, no
sample of the first rows. A value is missing when it is empty (an empty field is read as nothing), or, after the table's `strip` when it is on, is one of the table's
missing-value words; missing values do not vote. Then, in this order:
1. `String` when any value would not be written back the same by a number type: a value that matches `^[+-]?0[0-9]` ("001", "007", "-01", "+05"; "0", "0.5",
   "-0.25" do not), a value that starts with a plus sign ("+47"), or a whole-number part of more than 15 digits (an 18-digit id; the digits after a decimal point are not counted). One such value makes the whole column `String`,
   and the reason says which value and why;
2. `Int64` when every value is a whole number written the plain way (at most 15 digits, so it always fits);
3. `Float64` when every value is a decimal number written the plain way (and is finite);
4. `Boolean` when every value is `true` or `false`; `Date`, with `format: '%Y-%m-%d'`, when every value is `YYYY-MM-DD` and a real date and at least one value
   proves the order (item 409: a format is required, and nothing is picked silently). When every value could also be year-day-month (all the last parts are 12 or
   less, and not every value has the same two numbers) the column is `String` and the reason says so;
5. otherwise `String`; when the column holds plain numbers and something else ("NaN", "n/a"), the reason names the first such value. A column with no value at all is `String` (nothing to vote), and says so.
No column is marked as an id by its name and no join key is assumed (D-1181): which column is the id is the recipe maker's choice. The type stays editable
(`utils.recipe_edit.set_field_type`).

Not decided (told in the report of BP-S12d, not built): "-0" reads as `Int64` (a number writes it back as "0"); the Polars Boolean words are read in upper case too, this rule only
the lower-case `true` and `false`.

# @deps
# provides: function:sanitize_name, function:read_text_table, function:suggest_type, function:suggest_columns, function:infer_fields, function:suggest_input_fields, function:columns_not_imported, function:not_imported_sentence, class:TypeSuggestion, class:ColumnSuggestion
# consumes: polars (the engine)
# consumed_by: libs/utils/src/utils/recipe_edit.py, app/blueprint/scaffold.py, libs/utils/tests/test_field_suggest.py
# doc: .claude/design/spaces/TEST_LAB.md (section 13, the rule of the type suggestion), .claude/design/spaces/BLUEPRINT.md (sections 2.5, 14.2), .claude/knowledge/decision_ledger.md (D-1153, D-1163, D-1181, D-1188)
# @end_deps
"""
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import polars as pl

# A value that a number would not write back the same (rule 1): a leading zero before a digit, a plus sign, a whole-number part of more than 15 digits.
_LEADING_ZERO = r"^[+-]?0[0-9]"
_PLUS_SIGN = r"^\+"
_LONG_DIGITS = r"^[+-]?[0-9]{16,}"      # the whole-number part: a long run after the decimal point is a measured decimal, not an id
_WHOLE = r"^-?(0|[1-9][0-9]*)$"
_DECIMAL = r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$"
_ISO_DATE = r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
_ISO_FORMAT = "%Y-%m-%d"


@dataclass(frozen=True)
class TypeSuggestion:
    """The type proposed for a column and, for a text type that the rule chose because a number would change a value, the reason in one sentence
    (PROVISIONAL words; empty when there is nothing to say)."""
    type: str
    reason: str = ""
    format: str = ""        # how the text of a date is written; empty for every other type


@dataclass(frozen=True)
class ColumnSuggestion:
    """One column of a data file as the suggestion sees it: the exact header, the key of its input field, the proposed type with its reason, the number of
    values that vote and of values that are missing, and whether every row has a different value (a candidate key). A row with no value cannot be told by a key, so a
    column with a missing value is never `all_different`; `different_where_present` says that the values that are there are all different and only a missing one stops it."""
    header: str
    key: str
    type: str
    reason: str
    values: int
    missing: int
    all_different: bool
    format: str = ""
    different_where_present: bool = False

    def field(self) -> Dict[str, Any]:
        """The input field this column gets: type and the exact file header."""
        field = {"type": self.type, "original_name": self.header}
        if self.format:
            field["format"] = self.format
        return field


def sanitize_name(name: str) -> str:
    """The key an input field gets for a file column: lower case, every character that is not a letter, digit or underscore becomes `_`."""
    return re.sub(r"[^\w]", "_", name.lower()).strip("_")


def read_text_table(data_file: Union[str, Path]) -> pl.DataFrame:
    """A tab-separated file, every column as text, ALL rows (no sample: a value after row 100 counts as much as the first). An empty field is nothing (null).

    The one reader of the suggestion: TEST_LAB and BLUEPRINT call it, none reads the file itself."""
    return pl.read_csv(data_file, separator="\t", infer_schema_length=0)


def _voting(values: pl.Series, null_values: Iterable[str], strip: bool) -> pl.Series:
    """The values of a text column that vote: not null, not empty, and not a missing-value word (all after the strip when the table strips)."""
    text = values.str.strip_chars() if strip else values
    words = list(null_values)
    keep = text.is_not_null() & (text != "")
    if words:
        keep = keep & ~text.is_in(words)
    return text.filter(keep)


def suggest_type(values: pl.Series, null_values: Iterable[str] = (), strip: bool = False) -> TypeSuggestion:
    """The rule of the module docstring on one column of text (a Polars String series, every row). `null_values` and `strip` are the table's own."""
    if values.dtype != pl.String:
        raise TypeError(f"the type is suggested from the text of a column, not from {values.dtype}: read the file with read_text_table")
    vote = _voting(values, null_values, strip)
    if vote.len() == 0:
        return TypeSuggestion("String", "the column has no value to read, so nothing says what it holds")
    for pattern, why in ((_LEADING_ZERO, "keeps its leading zero only as text"), (_PLUS_SIGN, "starts with a plus sign that a number would drop")):
        hit = vote.filter(vote.str.contains(pattern))
        if hit.len():
            return TypeSuggestion("String", f"'{hit[0]}' {why}; as a number it would be written back differently")
    hit = vote.filter(vote.str.contains(_LONG_DIGITS))
    if hit.len():
        return TypeSuggestion("String", f"'{hit[0]}' has more than 15 digits before any decimal point, which a number does not keep exactly")
    if vote.str.contains(_WHOLE).all():
        return TypeSuggestion("Int64")
    if vote.str.contains(_DECIMAL).all() and vote.cast(pl.Float64, strict=False).is_finite().all():
        return TypeSuggestion("Float64")
    if vote.is_in(["true", "false"]).all():
        return TypeSuggestion("Boolean")
    if vote.str.contains(_ISO_DATE).all() and vote.str.to_date("%Y-%m-%d", strict=False).is_not_null().all():
        month, day = vote.str.slice(5, 2), vote.str.slice(8, 2)
        if (day.cast(pl.Int8) <= 12).all() and (month != day).any():
            return TypeSuggestion("String", f"the dates fit both %Y-%m-%d and %Y-%d-%m (no value has a number above 12 to tell the month from the day, for example "
                                            f"'{vote.filter(month != day)[0]}'): if the file is year-month-day, set the type Date and the format %Y-%m-%d")
        return TypeSuggestion("Date", format=_ISO_FORMAT)
    plain = vote.str.contains(_DECIMAL)
    if plain.any() and not plain.all():
        # numbers and something else: the column is text, and the screen says which value stopped it (a word such as NaN or n/a is the usual one)
        other = vote.filter(~plain)
        return TypeSuggestion("String", f"{other.len()} of {vote.len()} values are not plain numbers (for example '{other[0]}'), so the column is text")
    return TypeSuggestion("String")


def _as_the_app_reads(picked: TypeSuggestion, values: pl.Series, null_values: Sequence[str], strip: bool) -> TypeSuggestion:
    """A number, a date or a Boolean is proposed only when the app can read the column as one: with a list that does not name the empty text, an empty cell is an
    empty text (D-1855), and such a column is refused. `read_text_table` reads an empty field as nothing, so both forms are looked for."""
    if picked.type == "String" or "" in null_values:
        return picked
    text = values.str.strip_chars() if strip else values
    empty = int((text.is_null() | (text == "")).sum())
    if not empty:
        return picked
    return TypeSuggestion("String", f"{empty} {'cell is' if empty == 1 else 'cells are'} empty and null_values does not name the empty text, so the app would refuse "
                                    f"the column as {picked.type}; add \"\" to null_values if an empty cell means no value")


def suggest_columns(df: pl.DataFrame, *, null_values: Iterable[str] = (), strip: bool = False) -> List[ColumnSuggestion]:
    """One `ColumnSuggestion` per column of a table read as text, in the order of the file. Two headers that give the same key are refused (one field would
    silently replace the other)."""
    words = list(null_values)
    out: List[ColumnSuggestion] = []
    seen: Dict[str, str] = {}
    for header in df.columns:
        key = sanitize_name(header)
        if key in seen:
            raise ValueError(f"the columns '{seen[key]}' and '{header}' would both be the input field '{key}': rename one of them in the file")
        seen[key] = header
        column = df[header]
        picked = _as_the_app_reads(suggest_type(column, words, strip), column, words, strip)
        voting = _voting(column, words, strip)
        filled = voting.filter(voting.str.strip_chars() != "")      # a cell of only spaces holds nothing, also in a table that does not strip (as HOME counts an id)
        missing = column.len() - filled.len()
        different = filled.n_unique() == filled.len()      # after the table's strip and missing-value words, as the recipe will read them
        out.append(ColumnSuggestion(header, key, picked.type, picked.reason, filled.len(), missing, different and not missing, picked.format,
                                    different and bool(missing) and filled.len() > 0))
    return out


def infer_fields(df: pl.DataFrame, *, null_values: Iterable[str] = (), strip: bool = False) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """`(input_fields, candidate keys)` for a table read as text: one field per column in the order of the file (type, label, exact file header), and the keys of
    the columns where every row has a value and all values are different. No field is marked as an id: that is the recipe maker's choice."""
    columns = suggest_columns(df, null_values=null_values, strip=strip)
    return {c.key: c.field() for c in columns}, [c.key for c in columns if c.all_different]


def suggest_input_fields(data_file: Union[str, Path], *, null_values: Iterable[str] = (), strip: bool = False) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """The suggestion for a tab-separated data file: `infer_fields` on all its rows read as text. Nothing is written."""
    return infer_fields(read_text_table(data_file), null_values=null_values, strip=strip)


def columns_not_imported(file_columns: Iterable[str], input_fields: Optional[Mapping[str, Any]]) -> List[str]:
    """The columns of the file that no input field names, in the order of the file: the ingestion does not import them (it reads a
    declared field by the exact `original_name`, the key when there is none) and says so in a warning. The same rule, one line."""
    wanted = {((props or {}).get("original_name") or key) for key, props in (input_fields or {}).items()}
    return [c for c in file_columns if c not in wanted]


def not_imported_sentence(columns: Iterable[str]) -> str:
    """The line the preview shows for the columns that are not imported ('' when every column is)."""
    left = list(columns)
    if not left:
        return ""
    noun = "column of the file is" if len(left) == 1 else "columns of the file are"
    return f"{len(left)} {noun} not imported: {', '.join(left)}."
