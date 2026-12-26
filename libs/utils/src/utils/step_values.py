# engine: python-polars (the dtypes a written value of a step is judged against)
"""The values that a step writes into cells, or looks for in them: what is refused, and in which words (item 660, question 111).

Two cases, both refused by the recipe check and again when the step runs; the library underneath does not say a word about either:
1. a formula written as text where a value belongs (`value: "pl.col('b')"`): the words themselves would be used;
2. a value of another type than the column (the text '0' in a column of numbers): the column would get another type, or the cells would stay empty.

A filter is not one of these: its value is chosen by the user and only compared, never run (`modif_filter`). A filter value that reads as a formula is an advice of the check
and stops nothing.

The check of the value is made BEFORE the Polars call; the call itself is unchanged (D-0036).

| column holds            | a value that fits                                              |
|-------------------------|----------------------------------------------------------------|
| text (String)           | text; a number, true/false or a date is written as its text    |
| Categorical             | text                                                           |
| Enum                    | text that is one of its categories                             |
| whole numbers           | a whole number that fits the type                              |
| numbers with decimals   | a whole number or a number with decimals (NaN and inf too)     |
| exact decimals          | a whole number                                                 |
| true/false              | true or false                                                  |
| date                    | a date                                                         |
| date and time           | a date and time, or a date (midnight)                          |
| time of day, duration   | none (a recipe cannot write one): use a formula                |
| only empty values       | every value                                                    |
| lists and other types   | not judged here (Polars refuses what it cannot do)             |

Consumed by: the recipe check (`utils.recipe_check`) and the actions of the transformer.
If deleted: these values change a column without a word.
"""
import ast
import datetime
import math
from typing import Any, Dict, List, Optional, Tuple

import polars as pl

from utils import action_names
from utils.filter_values import type_words
from utils.polars_types import columns_named

# @deps
# provides: function:is_formula_text, function:formula_text_problems, function:filter_formula_text, function:float_text, function:value_type_problem, function:column_value_problems, constant:TYPED_VALUES
# consumes: libs/utils/src/utils/action_names.py, libs/utils/src/utils/filter_values.py (type_words)
# consumed_by: app/blueprint/form_text.py (float_text), libs/utils/src/utils/recipe_check.py, libs/transformer/src/transformer/actions/polars_calls.py, libs/transformer/src/transformer/actions/modified.py, libs/transformer/src/transformer/actions/composite.py
# @end_deps

# The arguments that hold a value or a piece of text, never a formula: a formula written there is used as words.
VALUE_ARGUMENTS: Dict[str, Tuple[str, ...]] = {
    action_names.FILL_NULL: ("value",), action_names.FILL_NAN: ("value",), action_names.SHIFT: ("fill_value",),
    action_names.STR_REPLACE_ALL: ("pattern", "value"), action_names.STR_STRIP_CHARS: ("characters",), action_names.LIST_JOIN: ("separator",),
    action_names.STR_SPLIT: ("by",), action_names.STR_SPLITN: ("by",), action_names.TOP_N_OTHER: ("other_label",),
}
# The steps that write one value into the cells of a column: the value must fit the type of the column.
TYPED_VALUES: Dict[str, str] = {action_names.FILL_NULL: "value", action_names.FILL_NAN: "value", action_names.SHIFT: "fill_value"}

_LONGEST_FORMULA = 20_000
_FORMULA_FIX = ("Suggestion: write the value itself. To use another column or a calculation, use the step polars_with_columns with a formula.")
_OTHER_WAYS = "To use another column, use the step polars_with_columns with a formula. If the column is meant to become text, add the step polars_cast to String before this one."


def is_formula_text(value: Any) -> bool:
    """True when a text reads as a formula: Python code that calls something of `pl`. A sentence that only mentions `pl.` does not."""
    if not isinstance(value, str) or "pl." not in value or len(value) > _LONGEST_FORMULA:
        return False
    try:
        tree = ast.parse(value.strip(), mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return False
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        root = node.func
        while isinstance(root, (ast.Attribute, ast.Call, ast.Subscript)):
            root = root.func if isinstance(root, ast.Call) else root.value
        if isinstance(root, ast.Name) and root.id == "pl":
            return True
    return False


def formula_text_problems(step: Any) -> List[Tuple[str, str, str]]:
    """(argument, what is wrong, what to write) for each value argument of a step that holds a formula as text."""
    if not isinstance(step, dict) or not isinstance(step.get("action"), str):
        return []
    found = []
    for name in VALUE_ARGUMENTS.get(step["action"], ()):
        value = step.get(name)
        for item in (value if isinstance(value, list) else [value]):
            if is_formula_text(item):
                found.append((name, f"{name} is {item!r}: a formula written as text. The step does not calculate it; it would use these words as they are", _FORMULA_FIX))
                break
    return found


def filter_formula_text(step: Any) -> Optional[str]:
    """What to say when the value of a filter step reads as a formula (an advice: the filter compares with these letters); None when it does not."""
    if not isinstance(step, dict) or step.get("action") != action_names.FILTER:
        return None
    value = step.get("value")
    for item in (value if isinstance(value, list) else [value]):
        if is_formula_text(item):
            return f"value is {item!r}: it reads as a formula, and a filter does not calculate it; it compares with these letters"
    return None


def float_text(value: float) -> str:
    """A number with decimals as it is written so that a step box and a YAML file both read it back as that number (YAML needs the point of `1.0e+20`)."""
    text = repr(value)
    return text.replace("e", ".0e") if "e" in text and "." not in text else text


def _integer_fits(value: int, dtype: Any) -> bool:
    try:
        return pl.Series([value], dtype=dtype, strict=True)[0] == value
    except Exception:  # noqa: BLE001 - Polars raises several types for a number outside the type
        return False


def _number_fix(text: str, dtype: Any) -> Optional[str]:
    """What to write when a text stands where a column of numbers needs the number: the form of that number (`0.50` is written `0.5`). None when the text reads as no
    number, or as one the column cannot take."""
    try:
        value: Any = int(text)
    except ValueError:
        try:
            value = float(text)
        except ValueError:
            return None
        if not math.isfinite(value):
            return None
        if value.is_integer() and not dtype.is_float():
            value = int(value)
    if value_type_problem(value, dtype) is not None:
        return None
    form = str(value) if isinstance(value, int) else float_text(value)
    return "write the number without quotation marks" if form == text else f"write {form}"


def _value_words(value: Any) -> str:
    if isinstance(value, str):
        return f"the text {value!r}"
    if isinstance(value, bool):
        return f"the value {str(value).lower()}"
    if isinstance(value, datetime.datetime):
        return f"the date and time {value}"
    if isinstance(value, datetime.date):
        return f"the date {value}"
    return f"the number {value}"


def value_type_problem(value: Any, dtype: Any) -> Optional[Tuple[str, str]]:
    """(why the value does not fit, what to write) for a column of `dtype`, None when it fits (the table of the module docstring)."""
    if not isinstance(value, (str, bool, int, float, datetime.date)) or dtype in (pl.String, pl.Null, pl.Unknown):
        return None
    text, boolean = isinstance(value, str), isinstance(value, bool)
    whole = isinstance(value, int) and not boolean
    number = whole or isinstance(value, float)
    number_fix = _number_fix(value, dtype) if text and dtype.is_numeric() else None
    if dtype == pl.Categorical:
        fits, fix = text, "write a text, in quotation marks"
    elif dtype == pl.Enum:
        categories = dtype.categories.to_list() if isinstance(dtype, pl.Enum) else []
        fits = text and (not categories or value in categories)
        fix = "write one of its categories: " + ", ".join(categories[:8]) + (", ..." if len(categories) > 8 else "")
        if not fits and text:
            return f"{_value_words(value)} is not one of the categories of the column: the cells would stay empty", f"Suggestion: {fix}."
    elif dtype.is_integer():
        fits = whole and _integer_fits(value, dtype)
        fix = number_fix or "write a whole number that fits the column"
    elif dtype.is_float():
        fits, fix = number, number_fix or "write a number"
    elif dtype.is_decimal():
        fits, fix = whole, number_fix or "write a whole number, or first change the column with polars_cast to Float64"
    elif dtype == pl.Boolean:
        fits, fix = boolean, "write true or false, without quotation marks"
    elif dtype == pl.Date:
        fits = isinstance(value, datetime.date) and not isinstance(value, datetime.datetime)
        fix = "write the date without quotation marks, as 2020-01-31"
    elif dtype == pl.Datetime:
        fits = isinstance(value, datetime.date)
        fix = "write the date and time without quotation marks, as 2020-01-31 13:00:00"
    elif dtype in (pl.Time, pl.Duration):
        fits, fix = False, "a recipe cannot write such a value here"
    else:
        return None
    if fits:
        return None
    return f"{_value_words(value)} is not of the type of the column: the column would get another type or other values", f"Suggestion: {fix}. {_OTHER_WAYS}"


def column_value_problems(step: Any, types: Dict[str, Any], names: list) -> List[Tuple[str, str, str]]:
    """(argument, what is wrong, what to write) for a step that writes a value into a column of another type. `types`: the known column types; `names`: the known columns."""
    if not isinstance(step, dict) or not isinstance(step.get("action"), str) or step["action"] not in TYPED_VALUES:
        return []
    param = TYPED_VALUES[step["action"]]
    value, columns = step.get(param), step.get("columns")
    if value is None or is_formula_text(value) or not isinstance(columns, list) or not all(isinstance(c, str) for c in columns):
        return []                                        # a formula as text is told once, as such
    for column in columns_named(columns, list(names)):
        dtype = types.get(column)
        problem = value_type_problem(value, dtype) if dtype is not None else None
        if problem:
            return [(param, f"{param}: {problem[0]} (column {column!r}, which holds {type_words(dtype)})", problem[1])]
    return []
