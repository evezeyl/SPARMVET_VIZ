"""Every action has a one-line summary, every wrapped Polars function has help, and the parameter help of the shipped recipes' actions is written (BP-S11b, D-1154)."""
import pytest

import transformer.actions  # noqa: F401  (registers every action and writes the texts)
from transformer.actions.base import ACTION_SCHEMAS, AVAILABLE_WRANGLING_ACTIONS
from transformer.actions.texts import PARAMETER_HELP, SUMMARIES, engine_help_of_action

# The 19 actions that the recipes under testing/recipes use (every `action:` value found there), with all their parameters.
SHIPPED_ACTIONS = ("modif_filter polars_cast polars_drop polars_drop_nulls polars_explode polars_fill_null polars_group_by polars_join "
                   "polars_rename polars_select polars_sort polars_str_splitn polars_str_strip_chars polars_unique polars_unnest "
                   "polars_unpivot polars_with_columns polars_with_row_index step_top_n_other").split()


def test_every_registered_action_has_a_one_line_summary():
    for name in AVAILABLE_WRANGLING_ACTIONS:
        summary = ACTION_SCHEMAS[name].get("summary", "")
        assert summary.strip(), f"{name} has no summary"
        assert "\n" not in summary and len(summary) <= 140, f"{name}: a summary is one short line"


def test_no_summary_is_written_for_an_action_that_does_not_exist():
    assert set(SUMMARIES) == set(AVAILABLE_WRANGLING_ACTIONS)


@pytest.mark.parametrize("name", sorted(AVAILABLE_WRANGLING_ACTIONS))
def test_the_engine_help_of_every_wrapped_action_resolves(name):
    help_of = engine_help_of_action(name)
    if ACTION_SCHEMAS[name].get("wraps"):
        assert help_of["engine_help"].strip(), f"{name} wraps a Polars function but its help is empty"
    assert help_of["summary"] and help_of["description"]


def test_the_parameters_of_the_shipped_actions_all_have_help():
    count = 0
    for action in SHIPPED_ACTIONS:
        for parameter, definition in ACTION_SCHEMAS[action]["params"].items():
            assert definition.get("help", "").strip(), f"{action}.{parameter} has no help"
            count += 1
    assert count == 69


def test_no_help_is_written_for_a_parameter_that_does_not_exist():
    for action, helps in PARAMETER_HELP.items():
        assert set(helps) <= set(ACTION_SCHEMAS[action]["params"]), action


def test_no_help_says_todo():
    for action, helps in PARAMETER_HELP.items():
        for parameter, text in helps.items():
            assert "TODO" not in text, f"{action}.{parameter}"


def test_the_help_says_what_changes_a_value_without_saying_so():
    cast = PARAMETER_HELP["polars_cast"]
    for words in ("loses the time", "every number but 0", "16777217 becomes 16777216"):
        assert words in cast["dtype"]
    assert "Off is not allowed" in cast["strict"] and "null_values" in cast["strict"]
    assert "NaN, not a number, counts as the largest" in SUMMARIES["polars_rank"]
    assert "halfway goes to the even one" in SUMMARIES["polars_round"]
