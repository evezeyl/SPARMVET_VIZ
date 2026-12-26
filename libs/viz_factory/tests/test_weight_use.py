"""A mapped weight is used, or the plot is refused, by the recipe check and by the draw (item 576, D-1842).

# @deps
# consumes: libs/utils/src/utils/weight_use.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/utils/src/utils/recipe_check.py
# @end_deps
"""
import io

import copy
import matplotlib
import numpy as np
import polars as pl
import pytest

matplotlib.use("Agg")

import plotnine
from utils.errors import VisualizationError
from utils.weight_use import CALCULATES_WITHOUT_WEIGHT, READS_WEIGHT, statistic_of
from viz_factory.checked_plot import draw_checked
from viz_factory.registry import PLOT_COMPONENTS
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "a", "a", "b", "b", "b"], "x": [1, 2, 3, 4, 5, 6], "v": [1.0, 3, 2, 5, 4, 6], "w": [1, 9, 1, 1, 9, 1]})
XY, GV, X = {"x": "x", "y": "v"}, {"x": "g", "y": "v"}, {"x": "x"}


def L(component, **params):
    return {"name": component, "params": params}


def draw(mapping, layers):
    recipe = {"plots": {"p": {"mapping": {**mapping, "weight": "w"}, "layers": layers}}}
    draw_checked(VizFactory().render(DF, recipe, "p"), "p").savefig(io.BytesIO(), format="png")


CALCULATES = [(GV, L("plotnine_stat_summary", fun_data="mean_se")), (XY, L("plotnine_stat_summary_bin", fun_data="mean_se", bins=3)),
              (X, L("plotnine_stat_ecdf")), ({"sample": "v"}, L("plotnine_geom_qq")), ({"sample": "v"}, L("plotnine_geom_qq_line")),
              (XY, L("plotnine_stat_ellipse")), (XY, L("plotnine_geom_density_2d")), (GV, L("plotnine_geom_sina", random_state=1)),
              (XY, L("plotnine_geom_pointdensity"))]
AS_THEY_ARE = [(GV, L("plotnine_geom_col")), (XY, L("plotnine_geom_area")), (XY, L("plotnine_geom_line")), (XY, L("plotnine_geom_point")),
               (XY, L("plotnine_stat_hull")), (XY, L("plotnine_geom_bar", stat="identity"))]
USES = [({"x": "g"}, L("plotnine_geom_bar")), (X, L("plotnine_geom_histogram", bins=3)), (X, L("plotnine_geom_freqpoly", bins=3)),
        (XY, L("plotnine_geom_bin_2d", bins=3)), ({"x": "g", "y": "g"}, L("plotnine_geom_count")), (X, L("plotnine_geom_dotplot", binwidth=1)),
        (XY, L("plotnine_geom_smooth", method="lm")), ({"x": "g"}, L("plotnine_geom_point", stat="count"))]


def _ids(cases):
    return [layer["name"] for _, layer in cases]


@pytest.mark.parametrize("mapping,layer", CALCULATES, ids=_ids(CALCULATES))
def test_a_statistic_that_leaves_the_weight_out_is_refused(mapping, layer):
    with pytest.raises(VisualizationError, match="the weight 'w' would be left out.*Fix: take weight out"):
        draw(mapping, [layer])


def test_it_is_refused_beside_a_layer_that_uses_the_weight_too():
    with pytest.raises(VisualizationError, match="would be left out"):
        draw(XY, [L("plotnine_geom_smooth", method="lm"), L("plotnine_stat_summary", fun_data="mean_se")])


CANNOT_FOLLOW = [(X, L("plotnine_geom_density"), "smoothing"), (GV, L("plotnine_geom_violin"), "smoothing"),
                 (GV, L("plotnine_geom_boxplot"), "quartiles"), (GV, L("plotnine_stat_boxplot"), "quartiles"),
                 (GV, L("plotnine_stat_ydensity"), "smoothing"), (X, L("plotnine_stat_density"), "smoothing"),
                 (X, L("plotnine_geom_histogram", stat="density"), "smoothing")]


@pytest.mark.parametrize("mapping,layer,what", CANNOT_FOLLOW, ids=[f"{case[1]['name']}-{case[2]}" for case in CANNOT_FOLLOW])
def test_a_weight_is_refused_for_a_density_a_violin_and_a_box_figure(mapping, layer, what):
    """Item 666, part 3: the smoothing and the quartiles do not follow the weight."""
    with pytest.raises(VisualizationError, match=f"{what}.*not follow the weight.*Fix: repeat the rows in a step.*count or a bar"):
        draw(mapping, [layer])


def test_it_is_refused_beside_a_layer_that_counts_the_weight():
    with pytest.raises(VisualizationError, match="not follow the weight"):
        draw(X, [L("plotnine_geom_histogram", bins=3), L("plotnine_geom_density")])


def test_the_recipe_check_refuses_it_with_the_same_words():
    from utils.weight_use import ignored_weights
    [(index, what, fix)] = list(ignored_weights(["ydensity"], "w"))
    assert index == 0 and "not follow the weight" in what and "repeat the rows in a step" in fix


@pytest.mark.parametrize("mapping,layer", AS_THEY_ARE, ids=_ids(AS_THEY_ARE))
def test_a_weight_no_layer_uses_is_refused(mapping, layer):
    with pytest.raises(VisualizationError, match="the weight 'w' does nothing.*draws the rows as they are"):
        draw(mapping, [layer])


@pytest.mark.parametrize("mapping,layer", USES, ids=_ids(USES))
def test_a_layer_that_uses_the_weight_is_drawn(mapping, layer):
    draw(mapping, [layer])


def test_a_layer_that_cannot_use_a_weight_is_left_alone_beside_one_that_does():
    draw(XY, [L("plotnine_geom_point"), L("plotnine_geom_smooth", method="lm")])
    draw({"x": "g"}, [L("plotnine_geom_bar"), L("plotnine_geom_blank")])


def test_every_geom_has_the_statistic_that_plotnine_gives_it():
    """The recipe check does not import plotnine: its table of default statistics is held to the library here."""
    checked = 0
    for name in PLOT_COMPONENTS:
        if not name.startswith(("plotnine_geom_", "modif_geom_")):
            continue
        stat = getattr(plotnine, name.split("_", 1)[1]).DEFAULT_PARAMS["stat"]
        assert statistic_of(name, {}) == statistic_of("plotnine_geom_point", {"stat": stat if isinstance(stat, str) else stat.__name__}), name
        checked += 1
    assert checked > 40


def test_the_two_lists_of_statistics_are_apart():
    assert not set(READS_WEIGHT) & set(CALCULATES_WITHOUT_WEIGHT)
    assert all(hasattr(plotnine, f"stat_{statistic}") for statistic in READS_WEIGHT + CALCULATES_WITHOUT_WEIGHT)
