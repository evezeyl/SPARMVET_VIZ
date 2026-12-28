"""The build refuses `how: cross` by saying that the app cannot do it, with and without a key (words PROVISIONAL).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_cross_join_refusal.py -q
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.data_assembler import DataAssembler
from utils.errors import TransformationError


@pytest.mark.parametrize("right", ["R", "metadata_schema"])
@pytest.mark.parametrize("keys", [{}, {"on": "id"}], ids=["no_key", "with_on"])
def test_a_cross_join_is_refused_in_words_about_cross(right, keys):
    tables = {"L": pl.LazyFrame({"id": [1]}), right: pl.LazyFrame({"id": [1], "w": [2]})}
    assembler = DataAssembler(tables, recipe_id="r", join_id="J")
    with pytest.raises(TransformationError) as refused:
        assembler.assemble([{"action": "polars_join", "right_ingredient": right, "how": "cross", **keys}]).collect()
    assert "cannot do a join of every line with every line (how: cross)" in str(refused.value)
    assert "Join on a key instead" in refused.value.tip
    assert "Join key missing" not in str(refused.value) + refused.value.tip


def test_a_join_with_no_key_and_another_how_still_says_the_key_is_missing():
    assembler = DataAssembler({"L": pl.LazyFrame({"id": [1]}), "R": pl.LazyFrame({"id": [1]})}, recipe_id="r", join_id="J")
    with pytest.raises(TransformationError, match="Join key missing"):
        assembler.assemble([{"action": "polars_join", "right_ingredient": "R", "how": "left"}])
