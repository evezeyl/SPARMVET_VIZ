"""The recipe check names a missing parameter when the recipe is checked, exactly when the build would refuse it (D-0036, rules_data_engine.md section 5).

Found by re-reading a documentation example: a `polars_unique` or `polars_group_by` step without `maintain_order` was built and then stopped
with "maintain_order is required". The check and the build read ONE rule set (`utils.ui_schema.step_problems`), so they can only disagree where
the code of an action refuses something that its `ui_schema` does not say (a `KeyError`, a Polars error, a refusal written in the action).
This file runs both sides over the whole registry:

  1. `yaml_example` of every action, without each required parameter: the check reports ST04 for that parameter, once;
     the full example has no problem of a step.
  2. the 1:1:1 pair of every action (a recipe and a data file that build), without each key of its step, one at a time: the check reports a
     problem of the step exactly when the build refuses it (both sides run). A new action whose schema and code disagree fails here.
  3. the two actions of the report in tier 1, in a named T2 and in a named T3, and the words of the problem.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_check_agrees_with_the_build.py -q
"""
import copy
from pathlib import Path

import pytest
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from pair_data import pair_tables
from transformer.actions.base import ACTION_ENGINES, ACTION_SCHEMAS
from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler
from utils.recipe_check import check_recipe
from utils.step_migration import removed_action_catalog

ROOT = Path(__file__).resolve().parents[3]
DATA = Path(__file__).resolve().parent / "data"
# the catalogue of the actions, built from the transformer's own registry (the app's `checker_catalogs` is the same registry plus the plot components)
CATALOGS = {"actions": dict(ACTION_SCHEMAS), "action_engines": dict(ACTION_ENGINES), "old_action_names": removed_action_catalog()}
BASE = yaml.safe_load((ROOT / "app/tests/fixtures/simple_recipe.yaml").read_text())
JOINS = ("polars_join", "polars_join_asof", "modif_join_where")
STEP_CODES = {"ST03", "ST04", "ST07", "ST09", "ST10", "ST11"}   # the codes of one step against its schema
SLOT = "joins.main_collection.tier1.steps[2]"                   # the step is appended after the join of the fixture


def _example(action):
    parsed = yaml.safe_load(ACTION_SCHEMAS[action]["yaml_example"])
    return parsed[0] if isinstance(parsed, list) else parsed


def _problems_of(step, where=SLOT, raw=None):
    """The problems of one step, judged inside a whole recipe by `check_recipe` with the real catalogues."""
    if raw is None:
        raw = copy.deepcopy(BASE)
        raw["joins"]["main_collection"]["tier1"]["steps"].append(step)
    result = check_recipe(raw, "run", file_stem="simple_recipe", catalogs=CATALOGS)
    assert "actions" in result.coverage, "the check ran without the catalogue of actions: it would say nothing about a step"
    return [p for p in result.problems if (p.path == where or p.path.startswith(where + ".")) and p.code in STEP_CODES]


def _required(action):
    return [name for name, definition in ACTION_SCHEMAS[action]["params"].items() if definition.get("required")]


ACTIONS = sorted(ACTION_SCHEMAS)
REQUIRED_CASES = [(a, p) for a in ACTIONS for p in _required(a)]


def test_the_probe_sees_the_registry():
    assert len(ACTIONS) >= 60 and len(REQUIRED_CASES) >= 90
    assert ("polars_unique", "maintain_order") in REQUIRED_CASES and ("polars_group_by", "maintain_order") in REQUIRED_CASES


# -- 1. the example of every action, without each required parameter ---------------------------------------------------------

@pytest.mark.parametrize("action", ACTIONS)
def test_the_full_example_has_no_problem_of_a_step(action):
    assert [p.text() for p in _problems_of(_example(action))] == []


@pytest.mark.parametrize("action, name", REQUIRED_CASES)
def test_the_example_without_a_required_parameter_is_reported_once_for_that_parameter(action, name):
    step = {key: value for key, value in _example(action).items() if key != name}
    found = [p for p in _problems_of(step) if p.code == "ST04"]
    assert [p.path for p in found] == [f"{SLOT}.{name}"], f"{action}: the check does not name {name} (it says {[p.text() for p in found]})"
    assert action in found[0].message and name in found[0].message and found[0].fix.startswith(f"add {name}")


# -- 2. the pair of every action: the check reports exactly when the build refuses --------------------------------------------

def _pair(action):
    recipe = yaml.safe_load((DATA / f"{action}_data_analysis_recipe.yaml").read_text())
    joins = action in JOINS
    steps = DataWrangler.tier_steps(next(iter(recipe["joins"].values())) if joins else recipe, "tier1")
    return recipe, steps, joins, next(i for i, step in enumerate(steps) if step["action"] == action)


def _refusal(action, recipe, steps, joins):
    """None when the step list builds, else the text of what refused it (any error of the build counts)."""
    tables = pair_tables(action, recipe)
    try:
        if joins:
            DataAssembler(tables, recipe_id=action, join_id=next(iter(recipe["joins"]))).assemble(steps).collect()
        else:
            DataWrangler().run(tables[action].collect().lazy(), steps).collect()
    except Exception as error:  # noqa: BLE001 - what the build refuses, whatever the kind of error
        return f"{type(error).__name__}: {str(error)[:120]}"
    return None


def _keys():
    found = []
    for action in ACTIONS:
        _, steps, _, index = _pair(action)
        found.extend((action, key) for key in steps[index] if key != "action")
    return found


KEYS = _keys()


@pytest.mark.parametrize("action", ACTIONS)
def test_the_step_of_the_pair_builds_and_the_check_has_nothing_to_say(action):
    recipe, steps, joins, index = _pair(action)
    assert _refusal(action, recipe, steps, joins) is None
    assert [p.text() for p in _problems_of(steps[index])] == []
    assert set(_required(action)) <= set(steps[index]), f"the pair of {action} does not write every required parameter, so the removal below would not test it"


@pytest.mark.parametrize("action, key", KEYS, ids=[f"{a}-{k}" for a, k in KEYS])
def test_without_a_key_the_check_reports_exactly_when_the_build_refuses(action, key):
    recipe, steps, joins, index = _pair(action)
    steps = copy.deepcopy(steps)
    del steps[index][key]
    refused = _refusal(action, recipe, steps, joins)
    reported = _problems_of(steps[index])
    said = "says " + "; ".join(p.text() for p in reported) if reported else "says nothing"
    assert bool(refused) == bool(reported), f"{action} without {key}: the build {'refuses it (' + refused + ')' if refused else 'accepts it'}, the check {said}"


def test_the_sweep_saw_both_kinds_of_key():
    """A sweep that never saw a refusal, or never saw an optional key, proves nothing. It counts for itself (never from what other cases recorded, so it holds under `-n`):
    the keys whose removal the build refuses, over the same list the sweep above runs through."""
    refused = []
    for action, key in KEYS:
        recipe, steps, joins, index = _pair(action)
        steps = copy.deepcopy(steps)
        del steps[index][key]
        refused.append(bool(_refusal(action, recipe, steps, joins)))
    assert sum(refused) >= 80 and not all(refused)


# -- 3. the two actions of the report, and the words of a problem ------------------------------------------------------------------

UNIQUE = {"action": "polars_unique", "subset": ["sample_id"], "keep": "first"}
GROUP_BY = {"action": "polars_group_by", "by": ["group"], "named_aggs": {"n": "pl.len()"}}


def _recipe_with_places():
    raw = copy.deepcopy(BASE)
    body = raw["joins"]["main_collection"]
    body["tier2"] = {"one_row": {"ui_label": "One row", "from": "main_collection", "steps": [UNIQUE]}}
    body["tier3"] = {"counted": {"ui_label": "Counted", "from": "one_row", "steps": [GROUP_BY]}}
    return raw


@pytest.mark.parametrize("where, action", [("joins.main_collection.tier2.one_row.steps[1]", "polars_unique"),
                                           ("joins.main_collection.tier3.counted.steps[1]", "polars_group_by")])
def test_a_named_place_is_judged_like_tier_one(where, action):
    found = _problems_of(None, where, _recipe_with_places())
    assert [(p.code, p.path) for p in found] == [("ST04", f"{where}.maintain_order")]
    assert action in found[0].message


@pytest.mark.parametrize("step", [UNIQUE, GROUP_BY], ids=lambda s: s["action"])
def test_a_missing_maintain_order_is_one_problem_that_names_the_step_the_parameter_and_the_choices(step):
    found = _problems_of(step)
    assert [p.code for p in found] == ["ST04"]
    assert found[0].message == f"maintain_order is required by {step['action']}"
    assert found[0].fix == "add maintain_order: true or false"
    assert _problems_of({**step, "maintain_order": True}) == []


def test_a_join_without_how_names_the_choices():
    step = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "maintain_order": "left_right"}
    found = [p for p in _problems_of(step) if p.code == "ST04"]
    assert [p.path for p in found] == [f"{SLOT}.how"]
    assert "inner" in found[0].fix and "left" in found[0].fix and "cross" in found[0].fix


def test_a_step_without_its_formulas_is_named_and_is_no_key_error():
    found = _problems_of({"action": "polars_with_columns"})
    assert [(p.code, p.path) for p in found] == [("ST04", f"{SLOT}.named_exprs")]


HALF_PAIRS = [
    ({"action": "polars_join", "right_ingredient": "metadata_schema", "left_on": ["sample_id"], "how": "left", "maintain_order": "left_right"}, "left_on and right_on"),
    ({"action": "polars_join_asof", "right_ingredient": "metadata_schema", "on": "t", "by_left": ["g"], "strategy": "backward"}, "by_left and by_right"),
    ({"action": "polars_join_asof", "right_ingredient": "metadata_schema", "left_on": "t", "strategy": "backward"}, "left_on and right_on"),
]


@pytest.mark.parametrize("step, together", HALF_PAIRS, ids=["join-left_on", "asof-by_left", "asof-left_on"])
def test_a_half_pair_of_keys_is_named_by_the_check(step, together):
    found = _problems_of(step)
    assert [p.code for p in found] == ["ST11"] and together in found[0].message and "go together" in found[0].message
    assert found[0].fix.startswith("write ")

