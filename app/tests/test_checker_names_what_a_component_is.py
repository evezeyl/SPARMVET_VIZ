"""The checker's catalogues carry what each plot component is to plotnine, and a wrong argument says it (ADR-106 V1).

# @deps
# consumes: app/shared/catalogues.py (checker_catalogs), libs/utils/src/utils/recipe_check.py
# @end_deps
"""
from app.shared.catalogues import checker_catalogs
from utils.recipe_check import check_recipe


def _recipe(layer):
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "d", "contact": "c"},
        "data_schemas": {"A": {"ui_label": "A", "description": "d", "source": {"type": "local_tsv", "path": "assets/test_data/a.tsv"},
                               "null_values": [], "strip": True,
                               "input_fields": {"v": {"type": "Float64"}}, "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "description": "d", "plots": {"p": {
            "ui_label": "P", "description": "d",
            "target_dataset": "A", "mapping": {"x": "v"}, "layers": [{"name": "plotnine_geom_point"}, layer]}}}},
    }


def test_the_catalogues_carry_the_kind_of_every_component():
    catalogs = checker_catalogs()
    assert set(catalogs["component_kinds"]) == catalogs["components"]
    assert set(catalogs["component_kinds"].values()) == {"exact", "modified", "own"}


def test_a_wrong_argument_of_an_exact_and_of_a_modified_component_says_what_it_is():
    catalogs = checker_catalogs()
    for layer, expected in [({"name": "plotnine_geom_point", "params": {"colr": "red"}}, "exactly plotnine's geom_point"),
                            ({"name": "modif_theme_bw", "params": {"colr": "red"}}, "changes plotnine's theme_bw")]:
        problems = [p for p in check_recipe(_recipe(layer), "run", catalogs=catalogs, file_stem="r").problems
                    if p.code == "PS04" and "colr" in p.message]
        assert problems and expected in problems[0].message, problems


def test_a_component_of_this_library_that_reads_its_parameters_itself_refuses_a_name_it_does_not_read():
    catalogs = checker_catalogs()
    for layer, expected in [({"name": "step_theme_legend_position", "params": {"positon": "bottom"}}, "write position"),
                            ({"name": "modif_stat_identity", "params": {"geom": "point"}}, "remove it")]:
        problems = [p for p in check_recipe(_recipe(layer), "run", catalogs=catalogs, file_stem="r").problems if p.code == "PS04"]
        assert problems and expected in problems[0].fix, problems
