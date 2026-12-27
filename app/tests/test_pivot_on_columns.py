"""`on_columns` of polars_pivot is a list of the values that become columns, in the check, the build and the BLUEPRINT form; left out, every value becomes a column.

# @deps
# provides: —
# consumes: libs/transformer/src/transformer/actions/polars_calls.py, libs/utils/src/utils/ui_schema.py, app/blueprint/form_text.py
# consumed_by: —
# doc: .claude/design/recipe_format_spec.md
# @end_deps
"""
import polars as pl
import pytest
import yaml

from app.blueprint.form_text import param_control, param_value
from app.shared.catalogues import checker_catalogs
from transformer.actions.base import ACTION_SCHEMAS, AVAILABLE_WRANGLING_ACTIONS
from utils.ui_schema import step_problems

STEP = {"action": "polars_pivot", "on": ["kind"], "index": ["sample_id"], "values": ["value"], "aggregate_function": "first"}
LONG = pl.DataFrame({"sample_id": [1, 1, 2], "kind": ["a", "b", "a"], "value": [10, 20, 30]})


@pytest.fixture(scope="module")
def schema():
    return checker_catalogs()["actions"]["polars_pivot"]


def build(**extra):
    return AVAILABLE_WRANGLING_ACTIONS["polars_pivot"](LONG.lazy(), dict(STEP, **extra)).collect()


def problems(schema, **extra):
    return [p for p in step_problems("polars_pivot", dict(STEP, **extra), schema) if p.param == "on_columns"]


def test_without_on_columns_every_value_becomes_a_column(schema):
    assert not problems(schema)
    assert build().to_dicts() == [{"sample_id": 1, "a": 10, "b": 20}, {"sample_id": 2, "a": 30, "b": None}]


def test_a_list_of_values_is_accepted_and_names_the_columns(schema):
    assert not problems(schema, on_columns=["b", "zz"])
    assert build(on_columns=["b", "zz"]).to_dicts() == [{"sample_id": 1, "b": 20, "zz": None}, {"sample_id": 2, "b": None, "zz": None}]


@pytest.mark.parametrize("value", ["a", 7, True, {"a": 1}, []], ids=repr)
def test_anything_but_a_list_of_at_least_one_value_is_refused_by_the_check(schema, value):
    found = problems(schema, on_columns=value)
    assert found and found[0].code in ("ST07", "ST10"), found


def test_the_form_writes_a_list_and_reads_it_back(schema):
    widget = schema["params"]["on_columns"]["widget"]
    assert widget == "list"
    typed = param_control(widget, False, None)
    assert param_value(typed, widget, False, "[a, b]") == ["a", "b"]
    assert param_value(typed, widget, False, "") is None
    shown = param_control(widget, False, ["a", "b"])
    assert param_value(shown, widget, False, shown.shown) == ["a", "b"]


def test_the_commented_line_of_the_example_builds_when_it_is_uncommented(schema):
    example = ACTION_SCHEMAS["polars_pivot"]["yaml_example"]
    assert "# on_columns:" in example
    step = yaml.safe_load(example.replace("# on_columns:", "on_columns:"))[0]
    assert not step_problems("polars_pivot", step, schema)
    AVAILABLE_WRANGLING_ACTIONS["polars_pivot"](LONG.lazy(), step).collect()


def test_the_help_says_that_rows_of_other_values_are_left_out(schema):
    assert "left out" in schema["params"]["on_columns"]["help"]


def test_a_value_written_twice_is_refused_by_the_check(schema):
    found = problems(schema, on_columns=["a", "a"])
    assert [p.code for p in found] == ["ST10"], found


def test_on_columns_with_two_on_columns_is_refused_by_the_check_and_without_it_they_build(schema):
    assert [p.code for p in problems(schema, on=["kind", "value"], values=["sample_id"], on_columns=["a"])] == ["ST11"]
    assert not problems(schema, on=["kind"], on_columns=["a"])
    assert not step_problems("polars_pivot", dict(STEP, on=["kind", "value"], values=["sample_id"], index=["sample_id"]), schema)
