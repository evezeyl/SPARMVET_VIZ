"""An old plot-component name is refused with the new name, by the recipe check and by the build (D-0091).

Before the rename a component was written as plotnine writes it (`geom_point`); now it starts with `plotnine_`, `modif_` or
`step_`. `OLD_COMPONENT_NAMES` is generated from the registry (the `renamed_from` of each decorator) and must cover the 191 names
of the table `libs/viz_factory/tests/test_data/old_component_names.json` (made from the impact list before the rename;
`guide_label`, which never worked, is removed: it is refused without a new name).

# @deps
# consumes: libs/viz_factory/src/viz_factory/old_names.py, app/shared/catalogues.py, libs/utils/src/utils/recipe_check.py
# @end_deps
"""
import json
from pathlib import Path

import polars as pl
import pytest

import viz_factory  # noqa: F401  (registers the components)
from app.shared.catalogues import checker_catalogs
from utils.errors import VisualizationError
from utils.recipe_check import check_recipe
from viz_factory.old_names import OLD_COMPONENT_NAMES, old_name_refusal
from viz_factory.registry import PLOT_COMPONENTS, get_component
from viz_factory.viz_factory import VizFactory

TABLE_OF_NAMES = json.loads((Path(__file__).parents[2] / "libs/viz_factory/tests/test_data/old_component_names.json").read_text())
CATALOGS = checker_catalogs()


def recipe_with(layer_name):
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "What it answers", "contact": "me"},
        "data_schemas": {"A": {
            "ui_label": "A", "description": "One row per sample.", "source": {"type": "local_tsv"}, "null_values": [], "strip": True,
            "completion": {"marker": "not_in_original_data", "meaning": "no result for this entity"},
            "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Float64"}}, "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "description": "Question.", "plots": {
            "p": {"ui_label": "P", "description": "Drawn.", "from": "A", "mapping": {"x": "id", "y": "v"}, "layers": [{"name": layer_name}]}}}},
    }


def test_the_generated_table_equals_the_table_made_before_the_rename():
    assert len(TABLE_OF_NAMES) == 191
    assert OLD_COMPONENT_NAMES == TABLE_OF_NAMES
    assert not set(OLD_COMPONENT_NAMES) & set(PLOT_COMPONENTS), "an old name is still registered next to the new one"
    assert set(OLD_COMPONENT_NAMES.values()) <= set(PLOT_COMPONENTS)


@pytest.mark.parametrize("old", sorted(TABLE_OF_NAMES))
def test_the_recipe_check_refuses_the_old_name_and_names_the_new_one(old):
    result = check_recipe(recipe_with(old), "run", catalogs=CATALOGS, file_stem="r")
    found = [p for p in result.problems if p.code == "PS04" and old in p.message]
    assert found, old
    assert TABLE_OF_NAMES[old] in found[0].message and TABLE_OF_NAMES[old] in found[0].fix


@pytest.mark.parametrize("old", sorted(TABLE_OF_NAMES))
def test_the_build_refuses_the_old_name_and_names_the_new_one(old):
    table = pl.DataFrame({"x": [1.0, 2.0], "y": [1.0, 2.0]})
    spec = {"plots": {"p": {"from": "d", "mapping": {"x": "x", "y": "y"}, "layers": [{"name": old}]}}}
    with pytest.raises(VisualizationError) as raised:
        VizFactory().render(table, spec, "p")
    assert TABLE_OF_NAMES[old] in str(raised.value)


def test_the_registry_lookup_refuses_an_old_name_with_the_new_one():
    with pytest.raises(ValueError, match="plotnine_geom_point"):
        get_component("geom_point")
    with pytest.raises(ValueError, match="not found"):
        get_component("geom_nothing_like_it")


def test_a_name_that_is_not_an_old_name_has_no_refusal_and_a_missing_entry_shows():
    assert old_name_refusal("geom_nothing_like_it") is None
    assert old_name_refusal("geom_point", {}) is None
    assert old_name_refusal("geom_point", {"geom_point": "plotnine_geom_point"})[1].endswith("plotnine_geom_point.")
