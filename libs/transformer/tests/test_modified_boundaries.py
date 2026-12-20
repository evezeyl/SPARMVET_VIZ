"""Boundaries of modif_filter that the existing filter tests do not pin (found by hand mutation of modified.py).

Pinned here: the tip of a refused value says that the filter converts nothing (module docstring and description of
modif_filter: "the action converts nothing and stops with a plain error"). This pins today's key words of the tip, not a full sentence.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_modified_boundaries.py -q
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError

FILTER = AVAILABLE_WRANGLING_ACTIONS["modif_filter"]


@pytest.mark.parametrize("op, value", [("gt", "1998"), ("eq", "2000"), ("in", ["1998"])])
def test_the_tip_of_a_refused_value_is_a_suggestion_and_says_nothing_is_converted(op, value):
    lf = pl.DataFrame({"year": [1998, 2000]}).lazy()
    with pytest.raises(TransformationError) as caught:
        FILTER(lf, {"column": "year", "op": op, "value": value, "na": "remove"})
    tip = caught.value.tip
    assert tip.startswith("Suggestion: ")
    assert tip.endswith("the filter does not convert a value")
    assert len(tip) > len("Suggestion: ; the filter does not convert a value")  # the fix itself is in the tip


def test_a_filter_on_an_empty_table_keeps_the_columns_and_gives_no_rows_for_both_na():
    lf = pl.DataFrame({"n": []}, schema={"n": pl.Int64}).lazy()
    for na in ("keep", "remove"):
        out = FILTER(lf, {"column": "n", "op": "gt", "value": 1, "na": na}).collect()
        assert out.height == 0 and out.columns == ["n"] and out.schema["n"] == pl.Int64
