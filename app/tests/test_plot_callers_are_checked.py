"""Every place of the app that draws a factory plot draws it through a checked call (VIZ-STANDARD-1, V7).

# @deps
# consumes: app/shared/build.py (draw_plot), app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/gallery_examples.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/plot_size.py
# @end_deps

`VizFactory.render` returns a plot that plotnine draws later; a draw error then names no layer and, on a screen, escapes
the handler's `try`. A screen shows the error in the plot's place (`show_draw_errors`); a file is saved through
`plot.save`, which a factory plot already checks. A new caller of `render` that does neither fails here.
"""
import re
from pathlib import Path

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from app.modules.gallery_examples import render_example
from app.shared.build import draw_plot
from app.shared.engines import PlotEngines
from utils.errors import VisualizationError
from utils.plot_render_recipe import plot_render_recipe
from viz_factory.plot_size import KINDS, Kind
from viz_factory.viz_factory import show_draw_errors

ROOT = Path(__file__).resolve().parents[2]
CALL = re.compile(r"(viz_factory|VizFactory\(\)|PlotEngines\([^)]*\))\.render\(")
SCREENS = ["app/handlers/home_theater.py"]
FILES = ["app/handlers/export_handlers.py", "app/modules/gallery_examples.py"]


def _calls(path: str):
    lines = (ROOT / path).read_text().splitlines()
    return [(i, lines) for i, line in enumerate(lines) if CALL.search(line) and not line.lstrip().startswith("#")]


@pytest.mark.parametrize("path", SCREENS)
def test_a_screen_shows_a_draw_error_in_the_plots_place(path):
    calls = _calls(path)
    assert calls, f"{path} no longer draws a factory plot: update this test"
    source = (ROOT / path).read_text()
    for i, lines in calls:
        if "show_draw_errors(" in " ".join(lines[max(0, i - 2): i + 1]):
            continue
        # WHY: HOME keeps the plot built (`_Built`) and one function hands it to the screen; the property is that this one goes through show_draw_errors
        assert "return _Built(plot=plot" in " ".join(lines[i: i + 8]) and "show_draw_errors(built.plot" in source, \
            f"{path}:{i + 1} draws a plot without show_draw_errors"


@pytest.mark.parametrize("path", FILES)
def test_a_file_is_saved_from_the_checked_plot(path):
    calls = _calls(path)
    assert calls, f"{path} no longer draws a factory plot: update this test"
    for i, lines in calls:
        assigned = re.match(r"\s*(\w+)\s*=\s*" + CALL.pattern, lines[i])
        assert assigned, f"{path}:{i + 1} does not keep the rendered plot in a variable"
        name = assigned.group(1)
        # WHY: other steps (the warnings of D-0269, the line about rows) may stand between render and save, so the window is 45 lines and the
        # property is that the SAME plot is saved: `<name>.save(`, or the copy of it that carries the sentence of an empty figure
        window = " ".join(lines[i: i + 45])
        saved = [name] + re.findall(rf"(\w+) = (?:{name}\b|with_sentence_below\({name},)", window)
        assert any(f"{other}.save(" in window for other in saved), f"{path}:{i + 1} renders a plot and does not save it"


def test_a_gallery_example_that_cannot_be_drawn_fails_in_the_one_form_and_leaves_no_picture(tmp_path, monkeypatch):
    import shutil

    work = tmp_path / "project"
    (work / "assets").mkdir(parents=True)
    shutil.copytree(ROOT / "assets" / "gallery_data" / "bar_simple", work / "assets" / "gallery_data" / "bar_simple")
    for folder in ("config", "libs"):
        (work / folder).symlink_to(ROOT / folder)
    recipe = work / "assets" / "gallery_data" / "bar_simple" / "data_analysis_recipe.yaml"
    text = recipe.read_text()
    assert "{name: plotnine_geom_bar, params: {}}" in text
    recipe.write_text(text.replace("{name: plotnine_geom_bar, params: {}}", "{name: plotnine_geom_bar, params: {size: big}}"))
    monkeypatch.chdir(work)
    with pytest.raises(VisualizationError) as error:
        render_example(Path("assets/gallery_data/bar_simple"), tmp_path / "work", tmp_path / "out.png")
    assert "layer 1 (plotnine_geom_bar)" in str(error.value) and "size" in str(error.value) and "Fix:" in str(error.value)      # the error names the layer by the component name the recipe writes, and the parameter
    assert not (tmp_path / "out.png").exists()


def test_a_raster_that_would_fill_the_memory_gives_the_same_line_on_every_path(tmp_path, monkeypatch):
    """HOME shows it in the place of the plot, the export's `save` raises it, and `draw_plot` (HOME's opening and BLUEPRINT's preview) raises it."""
    monkeypatch.setitem(KINDS, "raster cells", Kind(100, added_up=True))   # so that the test itself is harmless without the guard
    table = pl.DataFrame({"lon": [0.0, 1, 10], "lat": [0.0, 1, 9], "z": [1.0, 2, 3]}).lazy()
    raw = {"plot_engine": "python-plotnine", "analysis_groups": {"g": {"ui_label": "G", "plots": {"rain": {
        "ui_label": "Rain", "mapping": {"x": "lon", "y": "lat", "fill": "z"}, "layers": [{"name": "plotnine_geom_raster", "params": {}}]}}}}}
    engines = PlotEngines()
    said = []
    with pytest.raises(VisualizationError) as shared:
        draw_plot(engines, raw, "rain", table)
    plot = engines.render(table, plot_render_recipe(raw, "rain", raw["analysis_groups"]["g"]["plots"]["rain"]), "rain")
    show_draw_errors(plot, on_error=lambda error: said.append(str(error))).draw()
    with pytest.raises(VisualizationError) as saved:
        plot.save(tmp_path / "never.png", verbose=False)
    assert said == [str(shared.value)] == [str(saved.value)]
    assert said[0].startswith("Plot 'rain', layer 1 (plotnine_geom_raster): the raster needs 110 cells, and the app draws at most 100")


def test_a_width_that_makes_too_many_bins_gives_the_same_line_on_every_path(tmp_path, monkeypatch):
    """The same three paths for a plot that is refused while it is built, not after."""
    monkeypatch.setitem(KINDS, "bins", Kind(100, added_up=True))
    table = pl.DataFrame({"age": [0.0, 1, 10]}).lazy()
    raw = {"plot_engine": "python-plotnine", "analysis_groups": {"g": {"ui_label": "G", "plots": {"ages": {
        "ui_label": "Ages", "mapping": {"x": "age"}, "layers": [{"name": "plotnine_geom_histogram", "params": {"binwidth": 0.01}}]}}}}}
    engines, said = PlotEngines(), []
    with pytest.raises(VisualizationError) as shared:
        draw_plot(engines, raw, "ages", table)
    plot = engines.render(table, plot_render_recipe(raw, "ages", raw["analysis_groups"]["g"]["plots"]["ages"]), "ages")
    show_draw_errors(plot, on_error=lambda error: said.append(str(error))).draw()
    with pytest.raises(VisualizationError) as saved:
        plot.save(tmp_path / "never.png", verbose=False)
    assert said == [str(shared.value)] == [str(saved.value)]
    assert said[0].startswith("Plot 'ages', layer 1 (plotnine_geom_histogram): it needs 1,003 bins, and the app draws at most 100: ")
