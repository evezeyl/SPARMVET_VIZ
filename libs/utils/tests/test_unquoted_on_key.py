"""Protects the rule that an unquoted `on:` in a recipe (read by YAML as True) is renamed to "on" and warned about.

Run: source tmpAI/env.sh && "$PY" assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M -- "$PY" -m pytest libs/utils/tests/test_unquoted_on_key.py -q
"""

import copy

import yaml

from utils.config_loader import _normalise_yaml_boolean_keys

RECIPE_PATH = "config/data_analysis_recipes/some_recipe.yaml"


def test_unquoted_on_in_steps_is_renamed_and_warned(capsys):
    data = yaml.safe_load(
        "steps:\n  - action: polars_join\n    on: [sample_id]\n    how: left\n"
    )
    assert True in data["steps"][0]  # the trap is really there before the call

    _normalise_yaml_boolean_keys(data, RECIPE_PATH)

    step = data["steps"][0]
    assert True not in step
    assert step["on"] == ["sample_id"]
    assert step["action"] == "polars_join"
    assert step["how"] == "left"
    out = capsys.readouterr().out
    assert "Unquoted 'on:'" in out
    assert RECIPE_PATH in out


def test_quoted_on_is_left_alone(capsys):
    data = yaml.safe_load(
        "steps:\n  - action: polars_join\n    'on': [sample_id]\n    how: left\n"
    )
    before = copy.deepcopy(data)

    _normalise_yaml_boolean_keys(data, RECIPE_PATH)

    assert data == before
    assert list(data["steps"][0]) == ["action", "on", "how"]
    assert capsys.readouterr().out == ""


def test_true_keys_at_two_depths_are_all_renamed(capsys):
    data = {
        "outer": [
            {"name": "a", True: ["x"]},
            {"inner": {True: ["y"], "k": 1}},
        ],
    }

    _normalise_yaml_boolean_keys(data, RECIPE_PATH)

    assert data["outer"][0]["on"] == ["x"]
    assert data["outer"][1]["inner"]["on"] == ["y"]
    assert True not in data["outer"][0]
    assert True not in data["outer"][1]["inner"]
    assert data["outer"][1]["inner"]["k"] == 1
    # one warning per dict that held a True key
    assert capsys.readouterr().out.count("Unquoted 'on:'") == 2


def test_document_without_true_key_is_unchanged(capsys):
    data = {"a": 1, "steps": [{"action": "x", "how": "left"}], "b": {"c": [1, 2]}}
    before = copy.deepcopy(data)

    _normalise_yaml_boolean_keys(data, RECIPE_PATH)

    assert data == before
    assert capsys.readouterr().out == ""


def test_empty_and_scalar_values_do_not_fail(capsys):
    empty_dict: dict = {}
    empty_list: list = []

    _normalise_yaml_boolean_keys(empty_dict, RECIPE_PATH)
    _normalise_yaml_boolean_keys(empty_list, RECIPE_PATH)
    assert _normalise_yaml_boolean_keys("a plain string", RECIPE_PATH) is None
    assert _normalise_yaml_boolean_keys(42, RECIPE_PATH) is None

    assert empty_dict == {}
    assert empty_list == []
    assert capsys.readouterr().out == ""


def test_dict_with_both_true_and_on_keeps_the_true_value(capsys):
    data = {"on": ["from_quoted"], True: ["from_unquoted"]}

    _normalise_yaml_boolean_keys(data, RECIPE_PATH)

    # Observed behaviour, not an opinion: the value of the True key overwrites
    # the value of "on"; the value ["from_quoted"] is lost without a message.
    assert data == {"on": ["from_unquoted"]}
    assert capsys.readouterr().out.count("Unquoted 'on:'") == 1
