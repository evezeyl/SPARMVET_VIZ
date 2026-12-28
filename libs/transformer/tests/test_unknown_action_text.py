"""A step with an action the app does not have says what to correct, in both step runs.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_unknown_action_text.py -q
"""
import polars as pl
import pytest

from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler
from utils.errors import TransformationError

TABLE = pl.LazyFrame({"a": [1]})
FIX = "Check the spelling of the action in this step of the recipe: write the name of an action the app has."


def run(kind: str, action: str):
    steps = [{"action": action}]
    with pytest.raises(TransformationError) as error:
        if kind == "table":
            DataWrangler().run(TABLE, steps)
        else:
            DataAssembler({"A": TABLE}, recipe_id="R", join_id="J").assemble(steps)
    return error.value


@pytest.mark.parametrize("kind", ["table", "join"])
def test_a_misspelt_action_says_the_closest_name(kind):
    assert run(kind, "polars_sorts").tip == f"{FIX} The closest name is 'polars_sort'."


@pytest.mark.parametrize("kind", ["table", "join"])
def test_a_name_close_to_none_says_to_check_the_spelling_only(kind):
    assert run(kind, "zzzzzz").tip == FIX
