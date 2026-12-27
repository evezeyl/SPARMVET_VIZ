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
from viz_factory.checked_plot import draw_checked
from viz_factory.errors import VisualizationError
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
    from viz_factory import checked_plot
    monkeypatch.setattr(checked_plot, "_drawable", lambda plot: False)
    with pytest.raises(VisualizationError) as refused:
        drawn("plotnine_geom_raster")
    assert "cannot draw the legend" not in refused.value.message
