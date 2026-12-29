"""
Automated tests for transformer ACTION_SCHEMAS (ADR-075).

Verifies that @register_action(ui_schema=...) correctly populates ACTION_SCHEMAS,
and that the 19 annotated actions from BP-SCHEMA-1 have structurally valid schemas
with params that match their actual spec.get() call signatures.

Run from project root:
    PYTHONPATH=. .venv/bin/python -m pytest libs/transformer/tests/test_ui_schemas.py -v
"""
import polars as pl
import pytest

# Importing transformer.actions runs its __init__.py, which triggers all
# @register_action decorators and populates ACTION_SCHEMAS.
import transformer.actions  # noqa: F401

from transformer.actions.base import ACTION_SCHEMAS, AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError
from utils.ui_schema import step_problems

# ── Constants ──────────────────────────────────────────────────────────────────

ANNOTATED_ACTIONS = [
    "polars_fill_null", "polars_drop_nulls", "polars_select", "polars_drop", "polars_str_strip_chars", "modif_filter",
    "polars_rename", "polars_str_extract", "polars_cast", "polars_coalesce", "polars_with_columns", "polars_sort",
    "polars_join", "polars_unpivot", "polars_explode", "polars_group_by", "polars_unique", "step_top_n_other",
]

from utils.ui_schema import WIDGETS as _WIDGETS  # noqa: E402  (one vocabulary for the registries and the form)

VALID_WIDGETS = set(_WIDGETS)



# ── Registration ───────────────────────────────────────────────────────────────

def test_no_registered_action_has_a_context_hint():
    """D-1140 (ii): every entry of the registry, not only the annotated list below, is without `context`; a plot component may keep its hint."""
    assert [name for name, schema in ACTION_SCHEMAS.items() if "context" in schema] == []


class TestRegistration:

    def test_action_schemas_registry_is_populated(self):
        assert isinstance(ACTION_SCHEMAS, dict)
        assert len(ACTION_SCHEMAS) >= 19, \
            f"Expected >= 19 annotated actions, got {len(ACTION_SCHEMAS)}"

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_annotated_action_in_registry(self, action_name):
        assert action_name in ACTION_SCHEMAS, \
            f"'{action_name}' missing from ACTION_SCHEMAS; was ui_schema kwarg omitted?"


# ── Structure ──────────────────────────────────────────────────────────────────

class TestSchemaStructure:

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_has_label(self, action_name):
        schema = ACTION_SCHEMAS[action_name]
        assert "label" in schema and isinstance(schema["label"], str)

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_has_category(self, action_name):
        schema = ACTION_SCHEMAS[action_name]
        assert "category" in schema and isinstance(schema["category"], str)

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_has_no_context_hint(self, action_name):
        """D-1140 (ii): where an action may stand is judged by the recipe checker only; the registry keeps no hint of it."""
        assert "context" not in ACTION_SCHEMAS[action_name]

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_has_params_dict(self, action_name):
        schema = ACTION_SCHEMAS[action_name]
        assert "params" in schema and isinstance(schema["params"], dict)

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_each_param_has_widget(self, action_name):
        for pname, pdef in ACTION_SCHEMAS[action_name]["params"].items():
            assert "widget" in pdef, \
                f"'{action_name}.{pname}' param missing 'widget' key"
            assert pdef["widget"] in VALID_WIDGETS, \
                f"'{action_name}.{pname}' has unrecognised widget '{pdef['widget']}'"

    @pytest.mark.parametrize("action_name", ANNOTATED_ACTIONS)
    def test_each_param_has_label_and_required(self, action_name):
        for pname, pdef in ACTION_SCHEMAS[action_name]["params"].items():
            assert "label" in pdef, f"'{action_name}.{pname}' missing 'label'"
            assert "required" in pdef, f"'{action_name}.{pname}' missing 'required'"
            assert isinstance(pdef["required"], bool), \
                f"'{action_name}.{pname}' 'required' must be bool"


# ── Semantic correctness ───────────────────────────────────────────────────────

class TestParamSignatureAlignment:

    def test_join_has_right_ingredient_and_join_keys(self):
        params = ACTION_SCHEMAS["polars_join"]["params"]
        for name in ("right_ingredient", "on", "left_on", "right_on", "how", "maintain_order"):
            assert name in params
        assert params["how"]["required"] and params["maintain_order"]["required"]

    def test_cast_dtype_picker_options(self):
        dtype_param = ACTION_SCHEMAS["polars_cast"]["params"]["dtype"]
        assert dtype_param["widget"] == "dtype_picker"
        for expected in ("Int64", "Float64", "String", "Boolean", "Date", "Categorical"):
            assert expected in dtype_param["options"], f"cast dtype_picker missing option '{expected}'"

    def test_sort_has_by_and_the_order_rule_and_no_alias(self):
        params = ACTION_SCHEMAS["polars_sort"]["params"]
        assert "by" in params and params["maintain_order"]["required"]
        assert "columns" not in params

    def test_with_columns_has_named_exprs_and_no_column_alias(self):
        params = ACTION_SCHEMAS["polars_with_columns"]["params"]
        assert "named_exprs" in params and "column" not in params and "target_column" not in params
        assert params["named_exprs"]["widget"] == "mapping"

    def test_filter_has_one_vocabulary(self):
        params = ACTION_SCHEMAS["modif_filter"]["params"]
        assert {"column", "op", "value", "na", "closed"} <= set(params) and "columns" not in params
        assert params["na"]["required"] and params["na"]["options"] == ["keep", "remove"]

    def test_coalesce_writes_its_target(self):
        params = ACTION_SCHEMAS["polars_coalesce"]["params"]
        assert "exprs" in params and params["target_column"]["required"]

    def test_coalesce_has_no_eager_and_refuses_it_with_the_reason(self):
        """Polars refuses `eager` on the columns of a table, so the form offers it not and the check says why (it used to fail while the table was built)."""
        schema = ACTION_SCHEMAS["polars_coalesce"]
        assert "eager" not in schema["params"]
        spec = {"exprs": ["a", "b"], "target_column": "c", "eager": True}
        (problem,) = step_problems("polars_coalesce", spec, schema)
        assert problem.code == "ST03" and "leave it out" in problem.text()
        with pytest.raises(TransformationError, match="leave it out"):
            AVAILABLE_WRANGLING_ACTIONS["polars_coalesce"](pl.DataFrame({"a": [1], "b": [2]}).lazy(), dict(spec))

    def test_rename_takes_a_mapping(self):
        assert ACTION_SCHEMAS["polars_rename"]["params"]["mapping"]["widget"] == "mapping"


@pytest.mark.parametrize("action", sorted(AVAILABLE_WRANGLING_ACTIONS))
def test_two_column_boxes_of_one_form_have_different_labels(action):
    params = (ACTION_SCHEMAS.get(action) or {}).get("params", {})
    labels = [definition.get("label", key) for key, definition in params.items() if definition.get("widget") == "column_selector"]
    assert len(labels) == len(set(labels)), labels
