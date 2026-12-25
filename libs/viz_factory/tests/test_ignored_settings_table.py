"""The smallest recipes of the measurement of ignored settings (item 576), each one refused or seen.

A new version of the plot library can turn a refusal into a figure that silently ignores the setting, or a setting that works into one that
does nothing: this table fails then. `refused`: the recipe check or the draw stops with words. `seen`: the figure differs from the same
figure without the setting. One line per setting or kind of setting; the unit tests of each rule walk its cases.

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/checked_plot.py
# @end_deps
"""
import io

import matplotlib
import numpy as np
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "a", "a", "b", "b", "b"], "h": ["c", "d", "c", "d", "c", "d"], "x": [1, 2, 3, 4, 5, 6],
                   "v": [1.0, 3, 2, 5, 4, 6], "w": [1, 9, 1, 1, 9, 1]})
XY, GV, BAR = {"x": "x", "y": "v"}, {"x": "g", "y": "v"}, {"x": "g", "fill": "h"}
POINT, COL = {"name": "plotnine_geom_point"}, {"name": "plotnine_geom_col"}


def L(component, **params):
    return {"name": component, "params": params}


def _case(name, mapping, layers, without, expected, **entry):
    """`without`: (mapping, layers) of the same figure without the setting, for `seen`."""
    return pytest.param(mapping, layers, without, expected, entry, id=name)


def _same(mapping, layers):
    return mapping, layers


CASES = [
    _case("palette of distinct colours", BAR, [L("plotnine_geom_bar")], _same(BAR, [L("plotnine_geom_bar")]), "seen", palette="Set1"),
    _case("weight on a bar", {"x": "g", "weight": "w"}, [L("plotnine_geom_bar")], _same({"x": "g"}, [L("plotnine_geom_bar")]), "seen"),
    _case("weight on a mean", {**GV, "weight": "w"}, [L("plotnine_stat_summary", fun_data="mean_se")], None, "refused"),
    _case("weight on density contours", {**XY, "weight": "w"}, [L("plotnine_geom_density_2d")], None, "refused"),
    _case("weight on sina points", {**GV, "weight": "w"}, [L("modif_geom_sina")], None, "refused"),
    _case("weight on columns", {**GV, "weight": "w"}, [COL], None, "refused"),
    _case("scales of the facets", BAR, [L("plotnine_geom_bar"), L("plotnine_facet_wrap", facets="g"), L("step_facet_scales", scales="free")],
          _same(BAR, [L("plotnine_geom_bar"), L("plotnine_facet_wrap", facets="g")]), "seen"),
    _case("misspelled scales of the facets", BAR, [L("plotnine_geom_bar"), L("plotnine_facet_wrap", facets="g"), L("step_facet_scales", scale="free")], None, "refused"),
    _case("legend position", BAR, [L("plotnine_geom_bar"), L("step_theme_legend_position", position="bottom")], _same(BAR, [L("plotnine_geom_bar")]), "seen"),
    _case("misspelled legend position", BAR, [L("plotnine_geom_bar"), L("step_theme_legend_position", positon="bottom")], None, "refused"),
    _case("setting of the identity statistic", XY, [L("modif_stat_identity", geom="point")], None, "refused"),
    _case("two scales of one axis", XY, [POINT, L("plotnine_scale_x_log10"), L("plotnine_scale_x_continuous", name="A")], None, "refused"),
    _case("limits then a scale", XY, [POINT, L("plotnine_lims", y=[0, 9]), L("plotnine_scale_y_continuous", name="A")], None, "refused"),
    _case("facet_by beside a facet", XY, [POINT, L("plotnine_facet_wrap", facets="h")], None, "refused", facet_by="g"),
    _case("two coordinates", XY, [POINT, L("plotnine_coord_flip"), L("plotnine_coord_cartesian", ylim=[0, 9])], None, "refused"),
    _case("color and colour", XY, [L("plotnine_geom_point", color="red", colour="blue")], None, "refused"),
    _case("dashes on a bar with an outline", {"x": "g", "linetype": "g"}, [L("plotnine_geom_bar", color="black")],
          _same({"x": "g"}, [L("plotnine_geom_bar", color="black")]), "seen"),
    _case("dashes on a bar without an outline", {"x": "g", "linetype": "g"}, [L("plotnine_geom_bar")], None, "refused"),
    _case("path effects of a text", {**XY, "label": "g"}, [L("plotnine_geom_text", path_effects="red")], None, "refused"),
]


def picture(mapping, layers, entry):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": layers, **entry}}}
    figure = draw_checked(VizFactory().render(DF, recipe, "p"), "p")
    buffer = io.BytesIO()
    figure.savefig(buffer, format="raw", dpi=50)
    return np.frombuffer(buffer.getvalue(), dtype=np.uint8)


@pytest.mark.parametrize("mapping,layers,without,expected,entry", CASES)
def test_each_setting_is_refused_or_seen(mapping, layers, without, expected, entry):
    if expected == "refused":
        with pytest.raises(VisualizationError):
            picture(mapping, layers, entry)
        return
    assert not np.array_equal(picture(mapping, layers, entry), picture(*without, {}))
