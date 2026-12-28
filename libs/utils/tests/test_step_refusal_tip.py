"""The way out an action gives with its refusal (its `tip`) reaches the person: the step run keeps it, and the sentence of a
failed build shows it once, with no address of a folder.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_step_refusal_tip.py -q
"""
import polars as pl
import pytest

from transformer.data_wrangler import DataWrangler
from utils.build_failure import first_failing_step, step_failure_error
from utils.errors import TransformationError

# a float with decimals cast to a whole number: the action refuses it and says to round first
STEPS = [{"action": "polars_cast", "columns": ["a"], "dtype": "Int64"}]
WAY_OUT = "Round first in a step of its own (polars_round with decimals: 0, or the rule you want), then cast"


def run(k: int = 1) -> pl.LazyFrame:
    return DataWrangler().run(pl.LazyFrame({"a": [1.5]}), STEPS[:k])


def test_the_step_run_keeps_the_tip_of_the_refusal():
    with pytest.raises(TransformationError) as error:
        run()
    assert error.value.tip == WAY_OUT


def test_the_sentence_of_the_failed_build_shows_the_tip_once_and_no_folder():
    number, failure = first_failing_step(run, len(STEPS))
    said = str(step_failure_error("The table 'A'", STEPS, number, failure, "Correct the step."))
    assert said.count(WAY_OUT) == 1
    assert "/" not in said


def test_a_tip_that_is_already_in_the_message_is_not_said_twice():
    failure = TransformationError(f"refused. {WAY_OUT}", tip=WAY_OUT)
    said = str(step_failure_error("The table 'A'", STEPS, 1, failure, "Correct the step."))
    assert said.count(WAY_OUT) == 1


def test_an_unexpected_error_keeps_the_general_advice(monkeypatch):
    import transformer.data_wrangler as wrangler

    def broken(lf, rule):
        raise RuntimeError("boom")

    monkeypatch.setattr(wrangler, "get_action_function", lambda name: broken)
    with pytest.raises(TransformationError) as error:
        run()
    assert error.value.tip == "Review the action parameters and the data state at this step."
