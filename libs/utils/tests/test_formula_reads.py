"""Which columns a formula reads (`utils.formula_check.formula_reads`) and the types of a plan read back from their text (`utils.polars_types.dtype_of_text`): the rule of a column drop asks both (D-0927).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_formula_reads.py -q

# @deps
# provides: —
# consumes: libs/utils/src/utils/formula_check.py (formula_reads), libs/utils/src/utils/polars_types.py (dtype_of_text)
# consumed_by: —
# doc: .claude/knowledge/decision_ledger.md (D-0927)
# @end_deps
"""
# engine: python-polars (the types of a plan)
import polars as pl
import pytest

from utils.formula_check import formula_reads
from utils.polars_types import dtype_of_text

COLUMNS = (("id", "String"), ("a", "Int64"), ("b b", "Int64"), ("c.d", "Float64"), ("day", "Datetime(time_unit='us', time_zone=None)"), ("l", "List(Int64)"))


@pytest.mark.parametrize("text, column, reads", [
    ("pl.col('a') + 1", "a", True), ("pl.col('a') + 1", "id", False),
    ("pl.col('b b') * 2", "b b", True), ("pl.col('c.d').round(1)", "c.d", True), ("pl.col('c.d')", "c", False),
    ("pl.col(['a', 'b b']).sum()", "b b", True), ("pl.col('a', 'b b').sum()", "b b", True),
    ("pl.sum_horizontal('a', 'b b')", "a", True), ("pl.len().over('id')", "id", True), ("pl.col('a').sort_by('day')", "day", True),
    ("pl.when(pl.col('a') > 1).then(pl.lit('id')).otherwise(pl.lit('x'))", "a", True), ("pl.when(pl.col('a') > 1).then(pl.lit('id')).otherwise(pl.lit('x'))", "id", False),
    ("pl.len()", "a", False), ("pl.lit('a')", "a", False),
])
def test_a_column_named_in_a_formula_is_read_and_a_text_that_is_no_column_is_not(text, column, reads):
    assert formula_reads(text, column) is reads, "no table is needed for a name"
    assert formula_reads(text, column, COLUMNS) is reads


@pytest.mark.parametrize("text, read, not_read", [
    ("pl.sum_horizontal(pl.col('^(a|b b)$'))", "a", "c.d"), ("pl.sum_horizontal(pl.exclude('id', 'day', 'l'))", "a", "day"), ("pl.sum_horizontal(pl.col(pl.Int64))", "b b", "c.d"),
    ("pl.concat_str(pl.all())", "l", None),
])
def test_a_choice_of_columns_is_worked_out_on_the_table_and_unknown_without_one(text, read, not_read):
    assert formula_reads(text, read, COLUMNS) is True
    assert not_read is None or formula_reads(text, not_read, COLUMNS) is False
    assert formula_reads(text, read) is None, "without the table nothing is guessed"
    assert formula_reads(text, read, COLUMNS + (("odd", "a type nobody knows"),)) is None, "one type that cannot be read back: nothing is guessed"


def test_a_list_of_names_does_not_read_another_column_once_the_table_is_known():
    assert formula_reads("pl.col(['a', 'b b']).sum()", "id", COLUMNS) is False


def test_a_column_that_only_moved_to_the_end_is_read_by_a_formula_that_depends_on_the_order_of_the_columns():
    assert formula_reads("pl.concat_str(pl.col('^(a|b b)$'))", "a", COLUMNS, moved=True) is True
    assert formula_reads("pl.col('a') + 1", "a", COLUMNS, moved=True) is False


@pytest.mark.parametrize("text", ["pl.read_csv('x')", "pl.col('a'", "", 3, None])
def test_a_formula_the_app_refuses_gives_no_answer(text):
    assert formula_reads(text, "a", COLUMNS) is None


@pytest.mark.parametrize("dtype", [pl.String(), pl.Int64(), pl.Float64(), pl.Boolean(), pl.Date(), pl.Datetime("us"), pl.Datetime("ms", "UTC"), pl.Duration("us"), pl.List(pl.Int64), pl.List(pl.List(pl.String)),
                                   pl.Struct({"p": pl.Int64, "q": pl.List(pl.String)}), pl.Categorical(), pl.Enum(["x", "y z"]), pl.Null()])
def test_a_type_written_in_a_plan_is_read_back_as_the_same_type(dtype):
    assert dtype_of_text(str(dtype)) == dtype


@pytest.mark.parametrize("text", ["", "nothing", "DataFrame", "Int64; x", "__import__('os')", "List(", "col('a')"])
def test_a_text_that_is_no_type_is_none_and_nothing_is_run(text):
    assert dtype_of_text(text) is None
