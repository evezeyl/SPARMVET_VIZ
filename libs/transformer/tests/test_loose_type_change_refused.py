"""A change of type may not go on past a bad value: `strict: false` of `polars_cast` and `strict=False` in a formula are refused (FOR_EVE item 558), in the check and in the engine.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_loose_type_change_refused.py -q
"""
import polars as pl
import pytest

from transformer.data_wrangler import DataWrangler
from utils.formula_check import formula_problems


def run(step, frame):
    return DataWrangler().run(frame.lazy(), [step]).collect()


FRAME = pl.DataFrame({"n": ["1", "n/a"]})


@pytest.mark.parametrize("strict", [False, None])
def test_the_engine_refuses_a_cast_that_goes_on_past_a_bad_value(strict):
    with pytest.raises(Exception) as caught:
        run({"action": "polars_cast", "columns": ["n"], "dtype": "Int64", "strict": strict}, FRAME)
    assert "strict" in str(caught.value) and "empty" in str(caught.value)


def test_the_engine_still_stops_a_strict_cast_at_a_bad_value():
    with pytest.raises(Exception, match="n/a"):
        run({"action": "polars_cast", "columns": ["n"], "dtype": "Int64", "strict": True}, FRAME)


@pytest.mark.parametrize("formula", [
    "pl.col('n').cast(pl.Int64, strict=False)",
    "pl.col('n').str.to_integer(strict=False)",
    "pl.col('n').str.to_date('%Y-%m-%d', strict=False)",
    "pl.col('n').str.to_datetime('%Y-%m-%d %H:%M', strict=False)",
    "pl.col('n').str.to_time('%H:%M', strict=False)",
    "pl.col('n').str.strptime(pl.Date, '%Y-%m-%d', strict=False)",
    "pl.col('n').str.decode('hex', strict=False)",
    "pl.col('n').cast(pl.Int64, strict=pl.lit(False))",
    "pl.when(pl.col('n').is_null()).then(0).otherwise(pl.col('n').cast(pl.Int64, strict=False))",
])
def test_a_formula_that_goes_on_past_a_bad_value_is_refused(formula):
    assert any("strict" in problem and "empty" in problem for problem in formula_problems(formula))


@pytest.mark.parametrize("formula", ["pl.col('n').cast(pl.Int64)", "pl.col('n').cast(pl.Int64, strict=True)", "pl.col('n').str.to_date('%Y-%m-%d')"])
def test_a_strict_formula_is_allowed(formula):
    assert formula_problems(formula) == []


def test_the_engine_refuses_the_formula_too():
    with pytest.raises(Exception, match="strict"):
        run({"action": "polars_with_columns", "named_exprs": {"m": "pl.col('n').cast(pl.Int64, strict=False)"}}, FRAME)


def test_the_way_out_that_the_message_names_works():
    out = run({"action": "polars_with_columns", "named_exprs": {"n": "pl.col('n').replace('n/a', None).cast(pl.Int64)"}}, FRAME)
    assert out["n"].to_list() == [1, None]



@pytest.mark.parametrize("strict", ["false", "no", 0])
def test_a_strict_that_is_no_boolean_is_not_told_to_write_true_or_false(strict):
    with pytest.raises(Exception) as refused:
        run({"action": "polars_cast", "columns": ["n"], "dtype": "Int64", "strict": strict}, FRAME)
    assert "true or false" not in str(refused.value) and "strict is not true" in str(refused.value)
