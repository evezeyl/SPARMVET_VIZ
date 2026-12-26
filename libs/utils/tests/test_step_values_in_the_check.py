"""Item 660 in the recipe check: ST21 (a formula as text, no data needed) and ST22 (a value of another type, where the recipe tells the type)."""
import pytest
import yaml

from utils.recipe_check import check_recipe

FIELDS = {"sample_id": {"type": "String", "is_entity_id": True}, "n": {"type": "Int64"}, "s": {"type": "String"}}


def _codes(*steps, fields=None):
    recipe = {"id": "r", "format_version": 1, "data_schemas": {"a": {"input_fields": fields or FIELDS, "tier1": {"steps": list(steps)}}}}
    return [(p.code, p.path) for p in check_recipe(recipe).problems if p.code in ("ST21", "ST22")]


def test_a_formula_as_text_is_an_error_at_its_argument():
    assert _codes({"action": "polars_fill_null", "columns": ["s"], "value": "pl.col('n')"}) == [("ST21", "data_schemas.a.tier1.steps[1].value")]


@pytest.mark.parametrize("before", [
    [], [{"action": "polars_fill_null", "columns": ["n"], "value": 1}], [{"action": "polars_fill_nan", "columns": ["n"], "value": 1}],
    [{"action": "polars_shift", "columns": ["n"], "n": 1}],
])
def test_a_value_of_another_type_is_an_error_where_the_type_is_known(before):
    found = _codes(*before, {"action": "polars_fill_null", "columns": ["n"], "value": "0"})
    assert found == [("ST22", f"data_schemas.a.tier1.steps[{len(before) + 1}].value")]


def test_the_type_is_followed_through_a_cast_and_a_target_column():
    cast = {"action": "polars_cast", "columns": ["n"], "dtype": "String"}
    fill = {"action": "polars_fill_null", "columns": ["n"], "value": "none"}
    assert _codes(cast, fill) == []
    copy = {"action": "polars_shift", "columns": ["n"], "n": 1, "target_column": "m"}
    assert _codes(copy, {"action": "polars_fill_null", "columns": ["m"], "value": "x"}) == [("ST22", "data_schemas.a.tier1.steps[2].value")]


def test_right_values_and_unknown_columns_are_not_refused():
    assert _codes({"action": "polars_fill_null", "columns": ["s"], "value": "pl. as written"}, {"action": "polars_fill_null", "columns": ["n"], "value": 3},
                  {"action": "polars_with_columns", "named_exprs": {"z": "pl.col('n')"}}, {"action": "polars_fill_null", "columns": ["z"], "value": "x"}) == []


@pytest.mark.parametrize("value,said", [("0.5", True), (True, True), (0.5, False), (1, False)])
def test_a_number_argument_of_a_layer_that_holds_text_is_an_advice(value, said):
    catalogs = {"components": {"plotnine_geom_point"}, "component_schemas": {"plotnine_geom_point": {"params": {"alpha": {"widget": "number"}}}}}
    recipe = {"id": "r", "format_version": 1, "data_schemas": {"a": {"input_fields": FIELDS, "tier1": {"steps": []}}},
              "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "a", "layers": [{"name": "plotnine_geom_point", "params": {"alpha": value}}]}}}}}
    found = [(p.code, p.severity, p.path) for p in check_recipe(recipe, catalogs=catalogs).problems if p.code == "PS14"]
    assert found == ([("PS14", "A", "analysis_groups.g.plots.p.layers[1].params.alpha")] if said else [])


@pytest.mark.parametrize("op,value", [("eq", "pl.col('n')"), ("in", ["x", "pl.col('n')"])])
def test_a_filter_value_that_reads_as_a_formula_is_an_advice_and_not_an_error(op, value):
    step = {"action": "modif_filter", "column": "s", "op": op, "value": value, "na": "remove"}
    recipe = {"id": "r", "format_version": 1, "data_schemas": {"a": {"input_fields": FIELDS, "tier1": {"steps": [step]}}}}
    found = [(p.code, p.severity, p.path) for p in check_recipe(recipe).problems if p.code in ("ST21", "ST23")]
    assert found == [("ST23", "A", "data_schemas.a.tier1.steps[1].value")]


def test_a_number_written_as_yaml_text_is_told_in_the_form_to_write():
    recipe = {"id": "r", "format_version": 1, "data_schemas": {"a": {"input_fields": {**FIELDS, "f": {"type": "Float64"}}, "tier1": {"steps": [
        yaml.safe_load("{action: polars_fill_null, columns: [f], value: 1e5}")]}}}}
    fixes = [p.fix for p in check_recipe(recipe).problems if p.code == "ST22"]
    assert len(fixes) == 1 and "write 100000.0." in fixes[0], fixes
