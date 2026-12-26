"""Item 660: the number that a refusal of the library names ("write 0.5") is read back as that number by a step box of BLUEPRINT, and what stayed text stays text there.

# @deps
# consumes: app/blueprint/form_text.py (literal_of), libs/utils/src/utils/step_values.py
# @end_deps
"""
import polars as pl
import pytest

from app.blueprint.form_text import literal_of
from utils.step_values import value_type_problem


@pytest.mark.parametrize("text,dtype", [
    ("0.50", pl.Float64), ("1.50", pl.Float64), (".5", pl.Float64), ("5.", pl.Float64), ("1e5", pl.Float64), ("1e-3", pl.Float64), ("+1", pl.Float64),
    ("1_000", pl.Float64), ("-0", pl.Float64), ("1e20", pl.Float64), ("1e5", pl.Int64), ("+1", pl.Int64), ("007", pl.Int64), ("1e2", pl.Decimal(10, 2)),
])
def test_the_step_box_reads_what_is_named_as_that_number(text, dtype):
    fix = value_type_problem(text, dtype)[1]
    write = fix.removeprefix("Suggestion: write ").split(". ")[0]
    assert literal_of(write) is not None and value_type_problem(literal_of(write), dtype) is None, fix


@pytest.mark.parametrize("text", ["007", "1e5", "0.50"])
def test_the_step_box_keeps_such_a_text_as_text(text):
    assert literal_of(text) is None
