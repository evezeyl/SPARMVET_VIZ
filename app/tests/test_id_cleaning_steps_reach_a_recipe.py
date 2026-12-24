"""The ID cleaning steps that the ID reconciliation library writes for a recipe are real steps (task ID-RECON-STEPS-1).

The ID reconciliation library has its own small step language (`lowercase`, `regex_replace`, ...), run by its own
`apply_recode_step`. Those names are not registered actions. Wherever such a step becomes a step of a recipe it must be
a format 1 step: a registered action, with exactly the parameters of that action, that gives the same IDs.

Two levels are checked here, because they need the action registry and the library together:
  1. every step of the library's language, translated, passes the action's own check and gives the same IDs;
  2. every step the library suggests after a reconciliation does the same.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_id_cleaning_steps_reach_a_recipe.py -q
"""

import polars as pl
import pytest

import transformer  # noqa: F401  (registers the actions)
from id_reconciliation import IDReconciliationEngine, IdTransformation, apply_recode_step, recipe_steps
from transformer.actions.base import ACTION_SCHEMAS, AVAILABLE_WRANGLING_ACTIONS
from utils.ui_schema import step_problems

COLUMN = "sample_id"

# One valid step of every action that `apply_recode_step` runs, with IDs on which the step changes something.
INTERNAL_STEPS = {
    "strip_whitespace": ({"action": "strip_whitespace"}, ["  a1 ", "b2\t", "c3"]),
    "cast_string": ({"action": "cast_string"}, [1, 2, 3]),
    "regex_replace": ({"action": "regex_replace", "pattern": "^.{2}", "replacement": ""}, ["x_a1", "x_b2", "x"]),
    "lowercase": ({"action": "lowercase"}, ["A1", "b2", "C3"]),
    "mutate": ({"action": "mutate", "expression": f"pl.col('{COLUMN}').str.slice(0, 2)"}, ["a1_r", "b2_r", "c"]),
    "drop_duplicates": ({"action": "drop_duplicates"}, ["a1", "b2", "a1", "c3", "b2"]),
    "null_if": ({"action": "null_if", "value": "NA"}, ["a1", "NA", "c3"]),
    "drop_nulls": ({"action": "drop_nulls"}, ["a1", None, "c3"]),
}

# IDs for which the reconciliation suggests one cleaning pattern: name -> (IDs to clean, IDs to reach).
SUGGESTIONS = {
    "remove a prefix": ([f"sample_{i:03d}" for i in range(1, 6)], [f"{i:03d}" for i in range(1, 6)]),
    "remove a suffix": ([f"{i:03d}_R1" for i in range(1, 6)], [f"{i:03d}" for i in range(1, 6)]),
    "lower case": ([f"ABC{i}" for i in range(1, 6)], [f"abc{i}" for i in range(1, 6)]),
    "underscore to hyphen": ([f"a_{i}" for i in range(1, 6)], [f"a-{i}" for i in range(1, 6)]),
}


def _problems(step: dict) -> list:
    action = step["action"]
    assert action in AVAILABLE_WRANGLING_ACTIONS, f"{action} is not a registered action"
    return [p.text() for p in step_problems(action, step, ACTION_SCHEMAS[action])]


def _run(steps: list, frame: pl.DataFrame) -> pl.DataFrame:
    """Run recipe steps the way the engine does: each registered action on the table the previous step left."""
    lf = frame.lazy()
    for step in steps:
        lf = AVAILABLE_WRANGLING_ACTIONS[step["action"]](lf, step)
    return lf.collect()


def _suggested(refs, targets) -> IdTransformation:
    engine = IDReconciliationEngine()
    return engine.generate_transformation(engine.reconcile(refs, targets), COLUMN, "ID")


# ---- 1. every step of the library's language ---------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(INTERNAL_STEPS))
def test_the_step_is_not_a_registered_action_before_it_is_translated(name):
    """Why the translation exists: written as it is into a recipe, the step would be an unknown action."""
    assert INTERNAL_STEPS[name][0]["action"] not in AVAILABLE_WRANGLING_ACTIONS


@pytest.mark.parametrize("name", sorted(INTERNAL_STEPS))
def test_a_translated_step_passes_the_check_of_its_action(name):
    step, _ = INTERNAL_STEPS[name]
    translated = recipe_steps(IdTransformation(COLUMN, "ID", [step]), COLUMN)
    assert translated, "the step was dropped"
    for recipe_step in translated:
        assert _problems(recipe_step) == []


@pytest.mark.parametrize("name", sorted(INTERNAL_STEPS))
def test_a_translated_step_gives_the_same_ids_as_the_library(name):
    step, ids = INTERNAL_STEPS[name]
    transformation = IdTransformation(COLUMN, "ID", [step])
    frame = pl.DataFrame({COLUMN: ids, "other": list(range(len(ids)))})
    expected = apply_recode_step(frame, COLUMN, transformation)
    got = _run(recipe_steps(transformation, COLUMN), frame)
    assert expected[COLUMN].to_list() != ids or name == "cast_string", "the example must change something"
    # apply_recode_step promises no row order after drop_duplicates; the recipe step keeps the order of the file
    if name == "drop_duplicates":
        assert got[COLUMN].to_list() == ["a1", "b2", "c3"]
        assert sorted(expected[COLUMN].to_list()) == sorted(got[COLUMN].to_list())
    else:
        assert got.equals(expected), f"\nlibrary: {expected}\nrecipe: {got}"
    assert got.schema == expected.schema
    assert got["other"].to_list() == expected.sort("other")["other"].to_list(), "no other column is touched"


def test_all_steps_in_one_list_give_the_same_ids_as_the_library():
    steps = [INTERNAL_STEPS[n][0] for n in ("strip_whitespace", "lowercase", "regex_replace", "null_if", "drop_nulls")]
    transformation = IdTransformation(COLUMN, "ID", steps)
    frame = pl.DataFrame({COLUMN: ["  X_A1 ", "x_b2", "x_NA", None, "X_NA"]})
    got = _run(recipe_steps(transformation, COLUMN), frame)
    assert got.equals(apply_recode_step(frame, COLUMN, transformation))
    assert got[COLUMN].to_list() == ["a1", "b2", "na", "na"], "lower case runs before null_if, as the list says"


# ---- 2. every step the library suggests ------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(SUGGESTIONS))
def test_a_suggested_step_reaches_the_recipe_as_a_sound_step_that_gives_the_matched_ids(name):
    refs, targets = SUGGESTIONS[name]
    transformation = _suggested(refs, targets)
    assert transformation.steps, "the reconciliation matched by a pattern but suggested no step"
    translated = recipe_steps(transformation, COLUMN)
    assert len(translated) == len(transformation.steps)
    for recipe_step in translated:
        assert _problems(recipe_step) == []
    frame = pl.DataFrame({COLUMN: refs})
    assert _run(translated, frame)[COLUMN].to_list() == targets
    assert apply_recode_step(frame, COLUMN, transformation)[COLUMN].to_list() == targets


def test_ids_that_already_match_suggest_no_step():
    ids = [f"{i:03d}" for i in range(1, 6)]
    assert recipe_steps(_suggested(ids, ids), COLUMN) == []
