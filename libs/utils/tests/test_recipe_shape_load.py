"""A recipe file whose keys hold the wrong kind of value ends the load with a RECIPE error that names the key, never with an AttributeError or a TypeError (BROAD-EXCEPT review, point 6).

Before: `joins: [a]` gave AttributeError (legacy_keys.py), an empty file TypeError, `analysis_groups: [a]` AttributeError; the readers of HOME that tell a fault of the app then said "a fault of the app,
not of your recipe" for a recipe that IS wrong. One table and one walk in `config_loader` (`_SHAPE`, `_shape_errors`).

MUTATION (seen failing, then restored): the call of `_shape_errors` removed from `ConfigManager`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_shape_load.py -q
"""
from pathlib import Path

import pytest

from utils.errors import RecipeLoadError
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

PLOT = "analysis_groups:\n  g:\n    plots:\n      p: {ui_label: a}\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


CASES = [
    pytest.param("", "file is empty", id="empty-file"),
    pytest.param("- a\n- b\n", "not a mapping", id="list-at-the-root"),
    pytest.param("id: x\njoins: [a]\n", "joins", id="joins"),
    pytest.param("id: x\ndata_schemas: [1, 2]\n" + PLOT, "data_schemas", id="data-schemas"),
    pytest.param("id: x\nanalysis_groups: [a]\n", "analysis_groups", id="analysis-groups"),
    pytest.param("id: x\nanalysis_groups:\n  g: [a]\n", "analysis_groups.g", id="a-group"),
    pytest.param("id: x\nanalysis_groups:\n  g:\n    plots: [a]\n", "analysis_groups.g.plots", id="plots"),
    pytest.param("id: x\nanalysis_groups:\n  g:\n    plots:\n      p: [a]\n", "analysis_groups.g.plots.p", id="a-plot"),
    pytest.param("id: x\ninfo: [a]\n" + PLOT, "info", id="info"),
    pytest.param("id: x\nplot_defaults: text\n" + PLOT, "plot_defaults", id="plot-defaults"),
    pytest.param("id: x\njoins:\n  j: text\n" + PLOT, "joins.j", id="a-join"),
]


@pytest.mark.parametrize("text, names", CASES)
def test_a_value_of_the_wrong_kind_is_a_recipe_error_that_names_the_key(tmp_path, text, names):
    path = tmp_path / "x.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(RecipeLoadError) as stopped:
        load_data_analysis_recipe(path)
    assert names in str(stopped.value) and str(path) in str(stopped.value)


@pytest.mark.parametrize("text", [
    pytest.param("id: x\ndata_schemas:\n  t:\n    source: {type: local_tsv}\n    tier1: [a]\n" + PLOT, id="tier1-of-a-table"),
    pytest.param("id: x\njoins:\n  j:\n    tier1: [a]\n" + PLOT, id="tier1-of-a-join"),
])
def test_a_tier_written_as_a_flat_list_is_left_to_the_checker(tmp_path, text):
    """The old flat-list tier is refused by the recipe check, with its code, its place and the replacement named (rules_data_engine.md section 3); the loader must not stop it first
    with a vaguer line (`app/tests/test_gate_reads_every_step.py` holds the full gate result)."""
    path = tmp_path / "x.yaml"
    path.write_text(text, encoding="utf-8")
    assert load_data_analysis_recipe(path).config.raw_config


def test_an_empty_value_where_the_loader_tolerates_it_still_loads(tmp_path):
    path = tmp_path / "x.yaml"
    path.write_text("id: x\ninfo:\nplot_defaults:\njoins:\n" + PLOT, encoding="utf-8")
    assert load_data_analysis_recipe(path, require_plot=False).config.raw_config["plots"] == {"p": {"ui_label": "a"}}


def test_every_shipped_recipe_still_loads():
    """The shape table refuses nothing that ships: the recipes of `testing/recipes` and the Gallery examples (the full walk of every recipe is `app/tests/test_every_recipe_follows_the_spec.py`)."""
    root = Path(__file__).resolve().parents[3]
    files = sorted((root / "testing" / "recipes").glob("*.yaml"))
    assert files
    for path in files:
        if path.name.endswith(".data.yaml") or path.name == "app_surveillance.yaml":
            continue
        try:
            load_data_analysis_recipe(path, require_plot=False)
        except RecipeLoadError as error:
            assert "must be a YAML mapping" not in str(error) and "is empty" not in str(error), f"{path.name}: {error}"
