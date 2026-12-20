"""Boundaries of the row actions that the equal-to-Polars tests do not pin (found by hand mutation of polars_rows.py).

Promises pinned here:
  - every one of the ten row actions is listed in the Blueprint picker under the group "rows" (module docstring of polars_rows.py);
  - an empty list of predicates in polars_remove is refused with a plain error and nothing is removed (the step cannot act).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_polars_rows_boundaries.py -q
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from transformer.actions.polars_calls import PICKER
from utils.errors import TransformationError

ROWS = ["head", "tail", "slice", "limit", "top_k", "bottom_k", "reverse", "gather_every", "with_row_index", "remove"]


@pytest.mark.parametrize("name", ROWS)
def test_each_row_action_is_in_the_rows_group_of_the_picker(name):
    assert PICKER[name] == "rows"


def test_the_rows_group_holds_exactly_the_ten_row_actions():
    assert sorted(name for name, group in PICKER.items() if group == "rows") == sorted(ROWS)


def test_remove_with_an_empty_list_of_predicates_is_refused_and_names_the_step():
    lf = pl.DataFrame({"n": [1, 2, 3]}).lazy()
    with pytest.raises(TransformationError, match="polars_remove") as caught:
        AVAILABLE_WRANGLING_ACTIONS["polars_remove"](lf, {"predicates": []})
    assert "predicates" in str(caught.value)


def test_remove_on_an_empty_table_gives_an_empty_table_with_the_same_columns():
    lf = pl.DataFrame({"n": []}, schema={"n": pl.Int64}).lazy()
    out = AVAILABLE_WRANGLING_ACTIONS["polars_remove"](lf, {"predicates": ["pl.col('n') > 1"]}).collect()
    assert out.height == 0 and out.columns == ["n"]
