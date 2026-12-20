"""A `modif_filter` value on a Decimal column may be TEXT (Eve, 2026-12-20, N6 = a): a YAML number keeps about 16 digits, a text keeps every one.

What is proved (check ST12 and the shared rule `utils.filter_values`):
- every operator (eq, ne, gt, ge, lt, le, in, not_in, between, and the lists of eq and ne) takes a 25-digit text on a Decimal column, also in an audit step;
- what is not a number as text is refused in one line that says what to write: "abc", "1,5", "", "nan", "inf", "0x10", "1_000", "--1" (a space round the number and "1e3" are
  read as the HOME form reads them);
- Int, Float, Float32 and other number columns still refuse the text, and their line does not mention quotes;
- a list that mixes numbers and text, a negative value, zero and "0.10" against 0.1 are read right;
- the column type unknown (no declaration): nothing is judged, as before.

Mutation index (each seen failing): M1 `_decimal_of` takes no text; M2 the Decimal fix line is the plain number line; M3 `check_filter_value` lets text pass for every number column.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_decimal_text_value.py -q
"""
import copy

import pytest

from test_recipe_check import CATALOGS, check, valid
from utils.recipe_check import check_recipe

LONG = "0.1000000000000000000000001"   # 25 decimals: no float holds it


def step(op, value, **extra):
    return {"action": "modif_filter", "column": "n", "op": op, "value": value, "na": "remove", **extra}


def recipe(column_type, one):
    raw = valid()
    raw["data_schemas"]["A"]["input_fields"]["n"] = column_type
    raw["data_schemas"]["A"]["tier1"]["steps"] = [one]
    return raw


DECIMAL = {"type": "Decimal", "precision": 38, "scale": 25}


def st12(raw, profile="run"):
    return [p for p in check_recipe(raw, profile, catalogs=CATALOGS).problems if p.code == "ST12"]


@pytest.mark.parametrize("op, value", [
    ("eq", LONG), ("ne", LONG), ("gt", LONG), ("ge", LONG), ("lt", LONG), ("le", LONG),
    ("in", [LONG, "0.2"]), ("not_in", [LONG, 0.5]), ("between", [LONG, "0.2"]), ("between", ["-0.5", LONG]),
    ("eq", [LONG, "0.2"]), ("ne", [LONG, "0.2"]),
    ("eq", "-0.5"), ("eq", "0"), ("eq", "0.10"), ("in", [0.1, LONG, "0.10", 3, "-2"]),
])
def test_a_text_that_is_a_number_is_accepted_on_a_decimal_column(op, value):
    assert st12(recipe(DECIMAL, step(op, value))) == []


@pytest.mark.parametrize("value", ["abc", "1,5", "", "nan", "inf", "-inf", "0x10", "1_000", "--1", "0.1.1"])
def test_a_text_that_is_no_number_is_refused_in_one_line_that_says_what_to_write(value):
    for op, v in (("eq", value), ("in", [LONG, value]), ("between", [value, 1])):
        found = st12(recipe(DECIMAL, step(op, v)))
        assert len(found) == 1, (op, v)
        p = found[0]
        assert p.severity == "E" and "decimal numbers" in p.message and "'n'" in p.message
        assert "in quotes" in p.fix and "number" in p.fix and "\n" not in p.fix


@pytest.mark.parametrize("value", [" 1", "1 ", "1e3"])
def test_a_space_round_the_number_and_a_power_of_ten_are_read_as_the_form_reads_them(value):
    assert st12(recipe(DECIMAL, step("eq", value))) == []


@pytest.mark.parametrize("column_type", [{"type": "Float64"}, {"type": "Float32"}, {"type": "Int64"}, {"type": "Int32"}, {"type": "UInt8"}])
@pytest.mark.parametrize("op, value", [("eq", LONG), ("gt", "5"), ("in", ["1", "2"]), ("between", ["1", 5])])
def test_text_stays_refused_on_every_other_number_column(column_type, op, value):
    found = st12(recipe(column_type, step(op, value)))
    assert len(found) == 1 and "text" in found[0].message
    assert "in quotes" not in found[0].fix   # only a Decimal column takes a number as text


def test_a_power_of_ten_no_column_can_hold_is_refused_with_its_own_line():
    found = st12(recipe(DECIMAL, step("eq", "1e5000")))
    assert len(found) == 1 and "power of ten" in found[0].message


def test_true_or_false_is_still_refused_on_a_decimal_column():
    assert len(st12(recipe(DECIMAL, step("eq", True)))) == 1
    assert len(st12(recipe(DECIMAL, step("in", [True])))) == 1


def test_an_audit_step_with_a_long_text_is_accepted_and_with_a_word_refused_with_its_place():
    def audit(value):
        raw = recipe(DECIMAL, step("eq", value, id="audit_0a1b2c3d_1", comment="why"))
        raw["info"]["audit_of"] = "r_original"
        return st12(raw, "audit")
    assert audit(LONG) == []
    found = audit("abc")
    assert len(found) == 1 and "audit step audit_0a1b2c3d_1" in found[0].message and "in quotes" in found[0].fix


def test_no_declaration_means_nothing_is_judged():
    raw = recipe(DECIMAL, step("eq", "abc"))
    raw["data_schemas"]["A"]["tier1"]["steps"] = [{"action": "polars_with_columns", "named_exprs": {"n": "pl.col('v')"}}, step("eq", "abc")]
    assert st12(raw) == []   # a step before the filter may make or cast the column


def test_the_check_does_not_change_the_recipe_it_reads():
    raw = recipe(DECIMAL, step("in", [LONG, "x"]))
    before = copy.deepcopy(raw)
    st12(raw)
    assert raw == before
