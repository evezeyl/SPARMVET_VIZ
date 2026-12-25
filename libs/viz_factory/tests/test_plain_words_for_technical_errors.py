"""The cases that stopped with a technical error stop with words that say what works (item 576).

# @deps
# consumes: libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/registry.py (REFUSED_PARAMETERS)
# @end_deps
"""
import io

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked, show_draw_errors
from viz_factory.plot_size import GuardedPlot
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "b", "c", "a", "b", "c"], "x": [1, 1, 1, 2, 2, 2], "v": [1.0, 2, 3, 4, 5, 6],
                   "lo": [0, 2, 4, 0, 2, 4], "hi": [1, 3, 5, 1, 3, 5]})
BOX = {"xmin": "lo", "xmax": "hi", "ymin": "lo", "ymax": "hi"}
OUTLINE_LESS = [("plotnine_geom_bar", {"x": "g"}), ("plotnine_geom_col", {"x": "g", "y": "v"}), ("plotnine_geom_histogram", {"x": "v"}),
                ("plotnine_stat_count", {"x": "g"}), ("plotnine_stat_bin", {"x": "v"}), ("plotnine_geom_rect", BOX),
                ("plotnine_geom_tile", {"x": "g", "y": "g"}), ("plotnine_geom_polygon", {"x": "x", "y": "v"}),
                ("plotnine_geom_bin_2d", {"x": "x", "y": "v"}), ("plotnine_stat_bin_2d", {"x": "x", "y": "v"})]


def plot(mapping, layer):
    return VizFactory().render(DF, {"plots": {"p": {"mapping": mapping, "layers": [layer]}}}, "p")


def draw(mapping, layer):
    draw_checked(plot(mapping, layer), "p").savefig(io.BytesIO(), format="png")


@pytest.mark.parametrize("name,mapping", OUTLINE_LESS, ids=[name for name, _ in OUTLINE_LESS])
def test_dashes_on_a_shape_without_an_outline_are_refused_in_words_and_the_fix_draws(name, mapping):
    with pytest.raises(VisualizationError, match="no line to draw them on. Fix: write color"):
        draw({**mapping, "linetype": "g"}, {"name": name})
    draw({**mapping, "linetype": "g"}, {"name": name, "params": {"color": "black"}})


def test_a_dashed_line_written_as_a_constant_is_told_the_same():
    with pytest.raises(VisualizationError, match="no line to draw them on"):
        draw({"x": "g", "fill": "g"}, {"name": "plotnine_geom_bar", "params": {"linetype": "dashed"}})


def test_a_screen_shows_the_words_in_the_place_of_the_plot():
    seen = []
    figure = show_draw_errors(plot({"x": "g", "linetype": "g"}, {"name": "plotnine_geom_bar"}), seen.append).draw()
    figure.savefig(io.BytesIO(), format="png")
    assert len(seen) == 1 and "no line to draw them on" in str(seen[0])


@pytest.mark.parametrize("name", ["plotnine_geom_text", "plotnine_geom_label"])
@pytest.mark.parametrize("value", [3, "red", True])
def test_path_effects_cannot_be_written(name, value):
    with pytest.raises(VisualizationError, match="'path_effects' cannot be written .* Fix: remove path_effects"):
        draw({"x": "x", "y": "v", "label": "g"}, {"name": name, "params": {"path_effects": value}})


def test_a_plot_that_names_linetype_is_drawn_once(monkeypatch):
    calls = []
    original = GuardedPlot.draw
    monkeypatch.setattr(GuardedPlot, "draw", lambda self, *a, **k: calls.append(1) or original(self, *a, **k))
    draw({"x": "x", "y": "v", "linetype": "g"}, {"name": "plotnine_geom_line"})
    assert len(calls) == 1
