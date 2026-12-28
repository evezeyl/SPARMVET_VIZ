"""The sentence of a failed step names it once, with its number in the recipe, however the step was run: a prefix of the steps (the
failed build of HOME and BLUEPRINT), one step alone (the plan of the audit try, the whole-column run), or one step at a time (tier 3).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_step_words_once.py -q
"""
import polars as pl
import pytest

from app.shared.build import tier3_frames
from transformer.data_wrangler import DataWrangler
from utils.build_failure import step_failure_error
from utils.errors import TransformationError

SORT = {"action": "polars_sort", "by": ["a"], "maintain_order": True}
CAST = {"action": "polars_cast", "columns": ["a"], "dtype": "Decimal"}       # the action refuses it when the step is set up
STEPS = [SORT, CAST]
TABLE = pl.LazyFrame({"a": ["x", "y"]})


def said(steps_run: list) -> str:
    with pytest.raises(TransformationError) as error:
        DataWrangler().run(TABLE, steps_run)
    return str(step_failure_error("The table 'A'", STEPS, 2, error.value, "Correct the step."))


@pytest.mark.parametrize("steps_run", [STEPS, [CAST]], ids=["a-prefix-of-the-steps", "the-step-alone"])
def test_the_step_is_named_once_with_its_number_in_the_recipe(steps_run):
    sentence = said(steps_run)
    assert sentence.count("failed:") == 1 and sentence.count("step 2 ('polars_cast')") == 1, sentence
    assert "step 1" not in sentence
    assert "cannot turn the column 'a' into Decimal" in sentence


def test_an_unexpected_error_keeps_its_kind_and_is_named_once(monkeypatch):
    import transformer.data_wrangler as wrangler

    def broken(lf, rule):
        raise RuntimeError("boom")

    monkeypatch.setattr(wrangler, "get_action_function", lambda name: broken)
    sentence = said([CAST])
    assert sentence.count("failed") == 1 and "unexpected error (RuntimeError): boom" in sentence, sentence


def test_the_words_of_the_join_runner_are_not_said_twice():
    failure = TransformationError("Assembly step 'polars_cast' failed with an unexpected error (RuntimeError)")
    sentence = str(step_failure_error("The join 'J'", STEPS, 2, failure, "Correct the step."))
    assert sentence.startswith("The join 'J' cannot be built: step 2 ('polars_cast') failed: unexpected error (RuntimeError)"), sentence
    assert sentence.count("failed") == 1


def test_the_words_of_another_action_are_left_as_they_are():
    failure = TransformationError("step 1 ('polars_sort') failed: something")
    sentence = str(step_failure_error("The table 'A'", STEPS, 2, failure, "Correct the step."))
    assert "step 1 ('polars_sort') failed: something" in sentence


def test_a_step_of_tier3_is_named_once_with_its_number_in_the_recipe():
    with pytest.raises(TransformationError) as error:
        list(tier3_frames(DataWrangler(), TABLE, STEPS, "R", "P", raw={}))
    sentence = str(error.value)
    assert sentence.count("failed:") == 1 and sentence.count("step 2 ('polars_cast')") == 1, sentence
    assert "step 1" not in sentence
