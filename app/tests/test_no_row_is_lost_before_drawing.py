"""Every row of the table a plot reads reaches the drawing: the factory drops none on the way, for every plot of the shipped pipeline recipes.

Only the stored category counts saw such a loss, and only for the columns they hold. A row that a recipe wants left out is left out by a step of the recipe,
which is part of the table; nothing after the table may remove one.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_row_is_lost_before_drawing.py -q
"""
import contextlib
import io
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import pytest

from app.modules.orchestrator import DataOrchestrator
from utils.config_loader import ConfigManager
from utils.plot_render_recipe import plot_render_recipe
from utils.recipe_tiers import plot_entries
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.viz_factory import VizFactory

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing" / "recipes"
# The shipped recipes that are meant to draw; the two retest recipes that are broken on purpose are not here (EXPECTED_REFUSALS.yml).
RECIPES = ["1_test_data_ST22_dummy", "3_test_no_joins", "cgmlst_hamming", "figshare_integration", "stress_test_master",
           "retest/retest_tier2", "retest/retest_top_n_other"]


@pytest.mark.parametrize("name", RECIPES)
def test_the_drawing_holds_every_row_of_the_table(name, tmp_path):
    clear_data_analysis_recipe_cache()
    path = PIPELINES / f"{name}.yaml"
    lost = {}
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        raw = ConfigManager(str(path)).raw_config
        orchestrator = DataOrchestrator(path.parent, example_base=ROOT)
        keys = orchestrator.compute_data_analysis_recipe_keys(path.stem)
        entries = plot_entries(raw)
        for plot_id, spec in entries.items():
            table = orchestrator.materialize_plot_table(path.stem, plot_id, tmp_path, keys=keys).collect()
            drawn = VizFactory().render(table.lazy(), plot_render_recipe(raw, plot_id, spec), plot_id).data
            if len(drawn) != table.height or not table.height:
                lost[plot_id] = (table.height, len(drawn))
    assert entries, "the recipe has plots to check"
    assert lost == {}, "{plot: (rows of the table, rows handed to the drawing)}"
