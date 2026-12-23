"""Boundaries of step_top_n_other that the existing tests do not pin (found by hand mutation of composite.py).

Promises pinned here (description of the action and ADR-090):
  - `n` is a number; true/false is refused (by the shared parameter check, before the own check of the action: the own
    `isinstance(n, bool)` test is shadowed, an equivalent mutant);
  - `count_distinct` counts different values of the other column; a missing value is not a value;
  - rows keep their order, also on a table large enough that a changed join would show;
  - values that differ only in capital letters are different values (nothing is lower-cased).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_composite_boundaries.py -q
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError

TOP = AVAILABLE_WRANGLING_ACTIONS["step_top_n_other"]


def run(frame, **spec):
    return TOP(frame.lazy(), {"column": "v", "other_label": "Other", "new_column": "t", **spec}).collect()


@pytest.mark.parametrize("n", [True, False])
def test_a_true_or_false_n_is_refused_because_it_is_not_a_number(n):
    with pytest.raises(TransformationError, match="step_top_n_other: n "):
        run(pl.DataFrame({"v": ["a", "b"]}), n=n)


def test_count_distinct_does_not_count_a_missing_value_as_a_sample():
    # a: one real sample and one missing; b: two real samples. b has more different samples, so n=1 keeps b
    frame = pl.DataFrame({"v": ["a", "a", "b", "b"], "s": ["s1", None, "s2", "s3"]})
    assert run(frame, n=1, count_distinct="s")["t"].to_list() == ["Other", "Other", "b", "b"]


def test_the_rows_keep_their_order_on_a_large_table():
    count = 60000
    values = [f"v{(i * 7919) % 97}" for i in range(count)]
    out = run(pl.DataFrame({"v": values, "row": list(range(count))}), n=5)
    assert out["row"].to_list() == list(range(count))
    assert out["v"].to_list() == values


def test_values_that_differ_only_in_capital_letters_stay_different_and_keep_their_spelling():
    out = run(pl.DataFrame({"v": ["A", "A", "a"]}), n=1)
    assert out["t"].to_list() == ["A", "A", "Other"]


def test_an_empty_table_gives_an_empty_text_column():
    out = run(pl.DataFrame({"v": []}, schema={"v": pl.String}), n=3)
    assert out.height == 0 and out.columns == ["v", "t"] and out.schema["t"] == pl.String


def test_a_column_of_only_missing_values_stays_missing():
    out = run(pl.DataFrame({"v": [None, None]}, schema={"v": pl.String}), n=2)
    assert out["t"].to_list() == [None, None]
