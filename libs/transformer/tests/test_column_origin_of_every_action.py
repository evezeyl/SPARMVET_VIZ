"""What is said of a column must hold for every action (D-2016, D-2017): each registered action has an answer to "which values does it change", and on its 1:1:1 pair what the app says of the
columns (changed, made, gone) agrees with what the engine does.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_column_origin_of_every_action.py -q
"""
import pytest

from test_action_recipe_pairs import JOINS, ROOT, _recipe, _run
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.recipe_uses import RecipeUses
from utils.step_effects import ARGUMENT_COLUMNS, CHANGES, EVERY_COLUMN, NO_VALUES, OTHER_MEANING, SAME_MEANING

ACTIONS = sorted(AVAILABLE_WRANGLING_ACTIONS)


def test_every_action_says_which_values_it_changes_and_none_that_is_gone():
    assert sorted(CHANGES) == ACTIONS


def test_every_action_is_judged_whether_an_old_name_still_means_the_same():
    assert sorted(OTHER_MEANING + SAME_MEANING) == ACTIONS, "a new action: say in utils.step_effects whether a column under an old name still means the same after it"


def _values_differ(action, before, after) -> bool:
    if action == "polars_rolling":                              # it gathers the rows of each group: the same values in another order are no change
        return sorted(map(repr, before.to_list())) != sorted(map(repr, after.to_list()))
    return not after.equals(before)


@pytest.mark.parametrize("action", sorted(a for a in ACTIONS if CHANGES[a] == ARGUMENT_COLUMNS))
def test_every_column_an_action_is_given_is_told_as_changed(action):
    recipe = _recipe(action)
    step = next(s for s in recipe["tier1"]["steps"] if s["action"] == action)
    uses, node = _told(action)
    for name in [step["target_column"]] if step.get("target_column") else step["columns"]:
        assert {e.kind for e in uses.origin(node, name).events} & {"changed", "made", "replaced"}, f"{name} is not told as changed or made"


def _told(action):
    recipe = _recipe(action)
    raw = recipe if action in JOINS else {"data_schemas": {action: recipe}}
    if action in JOINS:                                        # a join pair names its join like its left table, which the graph refuses
        raw["joins"] = {"joined": next(iter(raw["joins"].values()))}
    node = "T1:joined" if action in JOINS else f"T1:{action}"
    bodies = [*raw["data_schemas"].values(), *(raw.get("joins") or {}).values(), *(raw.get("additional_datasets_schemas") or {}).values()]
    for body in bodies:                                        # a pair writes `tier2: {steps: []}`, which is no named place
        body.pop("tier2", None)
    uses = RecipeUses(raw, ())
    assert not uses.problem, uses.problem
    return uses, node


@pytest.mark.parametrize("action", ACTIONS)
def test_what_is_said_of_the_columns_agrees_with_what_the_step_does(action, monkeypatch):
    monkeypatch.chdir(ROOT)
    before, after, _ = _run(action)
    uses, node = _told(action)
    listed = uses.columns_at(node)
    kinds = {name: {e.kind for e in uses.origin(node, name).events} for name in after.columns}
    for name in after.columns:
        if name not in before.columns:
            assert kinds[name] & {"made", "source", "changed"} or uses.origin(node, name).from_data or action in JOINS and name not in listed, f"nothing is said of the new column {name}"
        elif CHANGES[action] == NO_VALUES:
            assert "changed" not in kinds[name], f"{name} is told as changed by a step that changes no value"
        elif CHANGES[action] == EVERY_COLUMN:
            assert kinds[name] & {"changed", "replaced"}, f"{name} is not told as changed"
        elif action not in JOINS and before.height == after.height and _values_differ(action, before[name], after[name]):
            assert kinds[name] & {"changed", "made", "replaced"}, f"the step changes {name} and nothing says so"
    gone = [name for name in before.columns if name not in after.columns]
    assert not [name for name in gone if name in listed and action not in JOINS], "a column that is gone is still listed"
