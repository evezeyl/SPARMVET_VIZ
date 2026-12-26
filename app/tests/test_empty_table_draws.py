"""An empty table is valid (a filter or an audit removal may take every row): the figure of every Gallery example is drawn, with a colour or a fill mapped too."""
import contextlib
import copy
import io
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

from app.modules.audit_run import run_audit  # noqa: E402
from app.modules.gallery_examples import _build, stage_example  # noqa: E402
from app.modules.orchestrator import DataOrchestrator  # noqa: E402
from app.shared.engines import PlotEngines  # noqa: E402
from assets.scripts import recipe_pictures  # noqa: E402
from utils.audit_copy import add_step, start_audit  # noqa: E402
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "assets" / "gallery_data"
EXAMPLES = sorted(p.name for p in GALLERY.iterdir() if (p / "data_analysis_recipe.yaml").is_file())

# plotnine itself refuses these with no row (a facet, a log axis, a statistic that needs a value), with or without a colour
REFUSED_BY_PLOTNINE_WITH_NO_ROW = {
    "beeswarm_sina", "boxplot_faceted", "boxplot_simple", "ecdf", "freqpoly", "point_faceted", "qq_plot", "ridgeline_advanced",
    "violin_boxplot", "violin_faceted", "violin_simple",
}


def _draw(table, raw, plot_id):
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            PlotEngines().render(table.lazy(), raw, plot_id).draw()
        finally:
            matplotlib.pyplot.close("all")


def _with_mapped(raw, plot_id, role, column):
    changed = copy.deepcopy(raw)
    group = next(g for g in changed["analysis_groups"].values() if plot_id in g["plots"])
    group["plots"][plot_id].setdefault("mapping", {}).setdefault(role, column)
    return changed


@pytest.mark.parametrize("example", EXAMPLES)
def test_a_gallery_figure_of_an_empty_table_is_drawn(example, tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        raw, plot_id, table = _build(GALLERY / example, tmp_path)
        empty = table.collect().head(0)
    cases = [raw] + [_with_mapped(raw, plot_id, role, empty.columns[0]) for role in ("fill", "color")]
    for case in cases:
        if example in REFUSED_BY_PLOTNINE_WITH_NO_ROW:   # an entry that starts to draw fails here and leaves the set
            with pytest.raises(Exception, match="plotnine"):
                _draw(empty, case, plot_id)
        else:
            _draw(empty, case, plot_id)


@pytest.mark.parametrize("example, role", [("bar_simple", "fill"), ("stacked_bar", "fill"), ("point_simple", "color")])
def test_an_audit_removal_that_takes_every_row_leaves_a_figure(example, role, tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        recipe_path = stage_example(GALLERY / example, tmp_path / "work")
        clear_data_analysis_recipe_cache()
        orchestrator = DataOrchestrator(recipe_path.parent)
        loaded = load_data_analysis_recipe(recipe_path)
        raw, plot_id, table = _build(GALLERY / example, tmp_path / "read")
        column = table.collect().columns[0]
        mapped = _with_mapped(raw, plot_id, role, column)
        audit = start_audit(loaded.raw, "1a2b3c4d")
        entry = next(g for g in raw["analysis_groups"].values() if plot_id in g["plots"])["plots"][plot_id]
        place = f"T1:{entry['from']}"
        values = table.collect()[column].unique().to_list()
        add_step(audit, place, {"action": "modif_filter", "column": column, "op": "not_in", "value": values, "na": "remove"}, "no row left")
        clear_data_analysis_recipe_cache()
        run = run_audit(orchestrator, example, audit.recipe, tmp_path / "anchors", tmp_path / "audit")
        removed = run.plot_table(plot_id).collect()
    assert removed.height == 0, "a removal that takes every row (a test of nothing otherwise)"
    _draw(removed, mapped, plot_id)
    clear_data_analysis_recipe_cache()


# the shipped plots that split into panels by a column: plotnine has no panel to make from no row
FACETED_SHIPPED_PLOTS = {
    "assembly_quality_dotplot", "plasmid_by_country", "phenotype_genome_length_fragmentation", "virulence_by_sequence_type", "miaou", "qa_facet_by_mapping",
}


def test_every_shipped_figure_of_an_empty_table_is_drawn(tmp_path, monkeypatch):
    original = PlotEngines.render

    def render_no_row(self, df, recipe, plot_id, **arguments):
        return original(self, df.head(0), recipe, plot_id, **arguments)

    monkeypatch.setattr(PlotEngines, "render", render_no_row)
    recipes, _ = recipe_pictures.discover([ROOT / folder for folder in recipe_pictures.DEFAULT_RECIPE_DIRS])
    palettes = recipe_pictures.load_palettes(ROOT / recipe_pictures.DEFAULT_PALETTES)
    drawn, failed = [], {}
    for recipe_id, path in recipes:
        for record in recipe_pictures.draw_recipe(recipe_id, path, palettes, tmp_path, recipe_pictures.DEFAULT_SIZE, 1):
            if record["status"] == "drawn":
                drawn.append(record["key"])
            elif record["status"] == "error":   # "rejected" is HOME's gate on the recipe itself, not the drawing
                failed[record["plot"]] = record["error"]
    assert drawn, "no shipped figure was drawn (a test of nothing otherwise)"
    assert set(failed) == FACETED_SHIPPED_PLOTS, failed
    assert all("Faceting var" in error or "facet" in error for error in failed.values()), failed
