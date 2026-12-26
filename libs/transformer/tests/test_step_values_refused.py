"""Item 660: the step itself refuses, when it runs, a formula written as text and a value of another type than the column; a right value gives the Polars result."""
import datetime as dt

import polars as pl
import pytest
from polars.testing import assert_frame_equal

from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError

TABLE = pl.DataFrame({"n": [1, None], "f": [0.5, None], "s": ["a", None], "d": [dt.date(2020, 1, 1), None]})


def run(spec, table=TABLE):
    return AVAILABLE_WRANGLING_ACTIONS[spec["action"]](table.lazy(), spec).collect()


@pytest.mark.parametrize("spec", [
    {"action": "polars_fill_null", "columns": ["s"], "value": "pl.col('n')"},
    {"action": "polars_fill_null", "columns": ["n"], "value": "0"},
    {"action": "polars_fill_null", "columns": ["n"], "value": 0.5},
    {"action": "polars_fill_null", "columns": ["d"], "value": "2020-01-01"},
    {"action": "polars_fill_nan", "columns": ["f"], "value": "0"},
    {"action": "polars_fill_nan", "columns": ["n"], "value": 0.5},
    {"action": "polars_shift", "columns": ["n"], "n": 1, "fill_value": "0"},
    {"action": "polars_shift", "columns": ["d"], "n": 1, "fill_value": 0},
    {"action": "polars_str_replace_all", "columns": ["s"], "pattern": "a", "value": "pl.col('n')"},
    {"action": "polars_str_strip_chars", "columns": ["s"], "characters": "pl.col('n')"},
    {"action": "step_top_n_other", "column": "s", "n": 1, "other_label": "pl.col('n')", "new_column": "t"},
])
def test_the_step_refuses(spec):
    with pytest.raises(TransformationError, match=f"step {spec['action']}"):
        run(spec)


@pytest.mark.parametrize("spec,expression", [
    ({"action": "polars_fill_null", "columns": ["n"], "value": 0}, pl.col("n").fill_null(0)),
    ({"action": "polars_fill_null", "columns": ["f"], "value": 2}, pl.col("f").fill_null(2)),
    ({"action": "polars_fill_null", "columns": ["s"], "value": "see pl. 3"}, pl.col("s").fill_null("see pl. 3")),
    ({"action": "polars_fill_null", "columns": ["d"], "value": dt.date(2021, 1, 1)}, pl.col("d").fill_null(dt.date(2021, 1, 1))),
    ({"action": "polars_fill_null", "columns": ["n"], "strategy": "zero"}, pl.col("n").fill_null(strategy="zero")),
    ({"action": "polars_shift", "columns": ["n"], "n": 1, "fill_value": 7}, pl.col("n").shift(1, fill_value=7)),
])
def test_a_right_value_gives_the_polars_result(spec, expression):
    assert_frame_equal(run(spec), TABLE.with_columns(expression))


def test_a_filter_compares_with_a_value_that_reads_as_a_formula():
    table = pl.DataFrame({"s": ["pl.col('n')", "a", None]})
    spec = {"action": "modif_filter", "column": "s", "op": "eq", "value": "pl.col('n')", "na": "remove"}
    assert run(spec, table)["s"].to_list() == ["pl.col('n')"]
    assert run({**spec, "op": "not_in", "value": ["pl.col('n')"]}, table)["s"].to_list() == ["a"]
