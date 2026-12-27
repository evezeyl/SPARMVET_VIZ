"""plotnine cannot draw a legend of keys for geom_raster (its legend key needs `size`, which the geom has not): the message says what to do.

The component stays exactly plotnine's (D-0210). Run: ./.venv/bin/python -m pytest libs/viz_factory/tests/test_raster_legend.py -q

# @deps
# consumes: libs/viz_factory/src/viz_factory/checked_plot.py
# @end_deps
"""
import matplotlib
import pandas as pd
import plotnine as p9
import polars as pl
import pytest
from viz_factory import checked_plot
from viz_factory.checked_plot import draw_checked
from viz_factory.errors import VisualizationError
from viz_factory.plot_size import TooBig
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

from matplotlib import pyplot as plt

GRID = pl.DataFrame({"x": [1, 2, 1, 2], "y": [1, 1, 2, 2], "g": list("abab")})


def drawn(name, **params):
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "fill": "g"}, "layers": [{"name": name, "params": params}]}}}
    plt.close(draw_checked(VizFactory().render(GRID.lazy(), recipe, "p"), "p"))


def test_plotnine_alone_cannot_draw_it():
    """The reason for the message. When an upgrade of plotnine draws it, this test fails: remove the message then."""
    with pytest.raises(KeyError, match="size"):
        (p9.ggplot(GRID.to_pandas(), p9.aes("x", "y", fill="g")) + p9.geom_raster()).draw(show=False)


def test_the_message_says_what_to_do():
    with pytest.raises(VisualizationError) as refused:
        drawn("plotnine_geom_raster")
    text = f"{refused.value.message} {refused.value.tip}"
    assert "cannot draw the legend of geom_raster" in text and "plotnine_geom_tile" in text and "show_legend: false" in text
    assert "plotnine refused it" not in text


def test_both_ways_it_names_draw():
    drawn("plotnine_geom_raster", show_legend=False)
    drawn("plotnine_geom_tile")


def test_the_tiles_are_the_tiles_of_the_raster_on_an_even_grid():
    def boxes(geom):
        built = p9.ggplot(GRID.to_pandas(), p9.aes("x", "y", fill="g")) + geom(show_legend=False)
        built._build()
        data = built.layers[0].data
        return data[["x", "y", "fill"]], data[["x", "y"]]

    pd.testing.assert_frame_equal(boxes(p9.geom_raster)[0], boxes(p9.geom_tile)[0])


def test_another_missing_key_is_not_called_the_raster_legend(monkeypatch):
    """A KeyError 'size' that hiding the raster's legend does not cure is told as it is."""
    def build(self, count, skip=None):
        raise KeyError("size")

    monkeypatch.setattr(checked_plot.PlotContext, "build", build)
    with pytest.raises(VisualizationError) as refused:
        drawn("plotnine_geom_raster")
    assert "cannot draw the legend" not in refused.value.message


@pytest.mark.parametrize("refusal", [TooBig("too many cells", "keep fewer rows"), VisualizationError("an app refusal. Suggestion: x.", tip="x")])
def test_a_refusal_of_the_app_in_the_proof_draw_passes_through(monkeypatch, refusal):
    """The plot drawn without the legend is refused by the app: that refusal is what is told, not the library's missing key."""
    real = checked_plot.PlotContext.build

    def build(self, count, skip=None):
        if any(step.params.get("show_legend") is False for step in self.steps):
            raise refusal
        return real(self, count, skip)

    monkeypatch.setattr(checked_plot.PlotContext, "build", build)
    with pytest.raises(VisualizationError) as told:
        drawn("plotnine_geom_raster")
    assert told.value.tip == refusal.tip
    assert ("too many cells" if refusal.tip == "keep fewer rows" else "an app refusal") in told.value.message
    assert "size" not in told.value.message


def test_two_raster_layers_in_the_legend_are_both_named():
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "fill": "g"}, "layers": [{"name": "plotnine_geom_raster"}, {"name": "plotnine_geom_raster"}]}}}
    with pytest.raises(VisualizationError) as refused:
        plt.close(draw_checked(VizFactory().render(GRID.lazy(), recipe, "p"), "p"))
    message = refused.value.message
    assert "cannot draw the legend of geom_raster" in message and "layer 1 (" in message and "layer 2 (" in message
    assert "these layers" in refused.value.tip


@pytest.mark.parametrize("hidden", [0, 1])
def test_of_two_raster_layers_only_the_one_in_the_legend_is_named(hidden):
    layers = [{"name": "plotnine_geom_raster", "params": {"show_legend": False} if i == hidden else {}} for i in range(2)]
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", "fill": "g"}, "layers": layers}}}
    with pytest.raises(VisualizationError) as refused:
        plt.close(draw_checked(VizFactory().render(GRID.lazy(), recipe, "p"), "p"))
    message = refused.value.message
    assert f"layer {2 - hidden} (" in message and f"layer {hidden + 1} (" not in message and "this layer" in refused.value.tip
