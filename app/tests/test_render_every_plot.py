"""Every plot of the shipped test data analysis recipes must render (issue #13).

Found on 2026-11-05: `amr_heatmap` mapped `fill` to a column that does not exist, and nothing
caught it until someone opened the tab. This test builds the dataset of every plot and renders it,
so a mapping to a missing column fails here.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_render_every_plot.py -q
"""
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

from utils.component_names import plotnine_name_of
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from utils.config_loader import ConfigManager
from viz_factory.viz_factory import VizFactory

ROOT = Path(__file__).resolve().parents[2]
DATA_ANALYSIS_RECIPES_DIR = ROOT / "testing" / "recipes"
# figshare_integration is the large one (about 200000 rows); it builds in under a second.
DATA_ANALYSIS_RECIPE_IDS = ["1_test_data_ST22_dummy", "figshare_integration"]


def _makes_panels(layer) -> bool:
    """True for a layer that splits the plot into panels; the name is judged without its prefix (`plotnine_`, `modif_`, `step_`)."""
    return plotnine_name_of(str(layer.get("name", ""))) in ("facet_wrap", "facet_grid", "facet_rows", "facet_cols")


@pytest.mark.parametrize("name,makes", [("plotnine_facet_wrap", True), ("modif_facet_grid", True), ("step_facet_rows", True),
                                        ("plotnine_facet_null", False), ("step_facet_scales", False), ("plotnine_geom_bar", False)])
def test_a_facet_layer_is_known_by_its_name(name, makes):
    assert _makes_panels({"name": name}) is makes


def test_some_rendered_plot_asks_for_panels_with_a_layer():
    """Without one the panel check of `test_plot_renders` would rest on `facet_by` alone."""
    layers = [layer for folder, ids in ((DATA_ANALYSIS_RECIPES_DIR, DATA_ANALYSIS_RECIPE_IDS),) for data_analysis_recipe in ids
              for group in ConfigManager(str(folder / f"{data_analysis_recipe}.yaml")).raw_config["analysis_groups"].values()
              for plot in group["plots"].values() for layer in plot.get("layers", [])]
    assert any(_makes_panels(layer) for layer in layers)


def _plots():
    for folder, ids in ((DATA_ANALYSIS_RECIPES_DIR, DATA_ANALYSIS_RECIPE_IDS),):
        for data_analysis_recipe in ids:
            raw = ConfigManager(str(folder / f"{data_analysis_recipe}.yaml")).raw_config
            for group in raw.get("analysis_groups", {}).values():
                for plot_id, entry in group.get("plots", {}).items():
                    yield pytest.param(folder, data_analysis_recipe, plot_id, entry["from"], id=f"{data_analysis_recipe}-{plot_id}")


@pytest.fixture(scope="module")
def anchors(tmp_path_factory):
    return tmp_path_factory.mktemp("anchors")


@pytest.mark.parametrize("folder,data_analysis_recipe,plot_id,target", list(_plots()))
def test_plot_renders(anchors, folder, data_analysis_recipe, plot_id, target):
    clear_data_analysis_recipe_cache()
    raw = ConfigManager(str(folder / f"{data_analysis_recipe}.yaml")).raw_config
    orchestrator = DataOrchestrator(folder)
    # The data HOME and the export show: the table the plot reads (its Tier 2 plus the plot's own tier3 steps; equal to Tier 1 without tier2 or tier3 steps).
    # Read twice: the first call writes the file, the second reads it back, so a stored file that
    # cannot be read again fails here (found by the export download test, 2026-11-06).
    # Until 2026-11-29 this read the Tier 2 only: a plot that draws from its own tier3 steps (the plots that count samples) could not be rendered here.
    keys = orchestrator.compute_data_analysis_recipe_keys(data_analysis_recipe)
    anchors_dir = anchors / f"{data_analysis_recipe}_{plot_id}"
    anchors_dir.mkdir(exist_ok=True)
    orchestrator.materialize_plot_table(data_analysis_recipe, plot_id, anchors_dir, keys=keys).collect()
    lf = orchestrator.materialize_plot_table(data_analysis_recipe, plot_id, anchors_dir, keys=keys)
    assert lf.head(1).collect().height == 1, f"{target} has no rows"
    plot = VizFactory().render(lf, raw, plot_id)
    plot.draw()
    # A plot that asks for panels must have them (issue #65: facet_by in mapping used to be ignored without a message).
    spec = next(g["plots"][plot_id] for g in raw["analysis_groups"].values() if plot_id in g["plots"])
    asks_for_panels = (
        spec.get("facet_by")
        or (spec.get("mapping") or {}).get("facet_by")
        or any(_makes_panels(layer) for layer in spec.get("layers", []))
    )
    if asks_for_panels:
        assert type(plot.facet).__name__ != "facet_null", f"{plot_id} asks for panels and has none"
