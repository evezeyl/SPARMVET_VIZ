"""FORMULA-IN-SELECT-EXPRS-LATE: a formula written where a list of column names is taken is refused by the recipe check, with the words the read uses (DEC37).

# @deps
# consumes: libs/utils/src/utils/ui_schema.py (step_problems), libs/transformer/src/transformer/data_wrangler.py
# @end_deps
"""
import polars as pl
import pytest

from transformer.data_wrangler import DataWrangler
from transformer.actions.base import ACTION_SCHEMAS
from utils.ui_schema import step_problems

SELECT = {"params": {"exprs": {"widget": "column_selector", "multi": True, "required": True}}}
FORMULAS = ["pl.col('a')", "pl.col('a').str.to_lowercase()", "pl.col('a').cast(pl.Int64).alias('b')", "  pl.lit(1) "]
NAMES = ["a", "Length (bp)", "gene(s)", "pl.x", "upl.col('a')", "a.b", "", "pl (mm)", "pl (\u00b5L)", "pl (x10^9/L)", "pl (10^9/L)", "pl (%)", "pl(a)"]


@pytest.mark.parametrize("formula", FORMULAS)
def test_a_formula_in_a_list_of_names_is_a_problem(formula):
    problems = step_problems("polars_select", {"action": "polars_select", "exprs": ["a", formula]}, SELECT)
    assert [p.param for p in problems] == ["exprs"] and "is a formula, not a column name" in problems[0].text(), problems


def test_names_that_look_unusual_are_still_names():
    assert step_problems("polars_select", {"action": "polars_select", "exprs": NAMES}, SELECT) == []


def test_the_read_refuses_it_with_the_same_words_as_the_check():
    step = {"action": "polars_select", "exprs": ["pl.col('a')"]}
    with pytest.raises(Exception) as told:
        DataWrangler().run(pl.LazyFrame({"a": [1]}), [step]).collect()
    problem = step_problems("polars_select", step, ACTION_SCHEMAS["polars_select"])[0]
    assert problem.message in str(told.value) and problem.fix in str(told.value), told.value
