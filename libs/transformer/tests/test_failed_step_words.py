"""A step that fails is told in plain words: which step and action, what is wrong; never "raised TransformationError" (FROM-ONE-PLOT, item 5; words PROVISIONAL).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_failed_step_words.py -q
MUTATION: put `type(exc).__name__` back into `_failed_step_words` for our own errors -> the first test fails.
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.data_wrangler import DataWrangler, _failed_step_words
from utils.errors import TransformationError


def run(rules):
    return DataWrangler().run(pl.DataFrame({"n": [1, 2]}).lazy(), rules).collect()


def test_an_error_of_our_own_is_told_by_step_and_action_with_what_is_wrong_and_no_error_class():
    with pytest.raises(TransformationError) as caught:
        run([{"action": "polars_head", "n": 1}, {"action": "modif_filter", "column": "no_such", "op": "eq", "value": 1, "na": "remove"}])
    said = str(caught.value)
    assert "raised" not in said and "TransformationError" not in said
    assert "step 2 ('modif_filter') failed:" in said and "no_such" in said and "step modif_filter:" not in said


def test_any_other_error_is_told_as_unexpected_with_its_kind_so_that_it_can_be_traced():
    said = _failed_step_words(3, "polars_cast", ValueError("bad value"))
    assert said == "step 3 ('polars_cast') failed with an unexpected error (ValueError): bad value"
    assert "raised" not in said
