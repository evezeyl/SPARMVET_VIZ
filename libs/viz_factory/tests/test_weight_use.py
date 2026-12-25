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
        (X, L("plotnine_geom_density")), (GV, L("plotnine_geom_violin")), (GV, L("plotnine_geom_boxplot")),
        (XY, L("plotnine_geom_smooth", method="lm")), ({"x": "g"}, L("plotnine_geom_point", stat="count"))]


def _ids(cases):
    return [layer["name"] for _, layer in cases]


@pytest.mark.parametrize("mapping,layer", CALCULATES, ids=_ids(CALCULATES))
def test_a_statistic_that_leaves_the_weight_out_is_refused(mapping, layer):
    with pytest.raises(VisualizationError, match="the weight 'w' would be left out.*Fix: take weight out"):
        draw(mapping, [layer])


def test_it_is_refused_beside_a_layer_that_uses_the_weight_too():
    with pytest.raises(VisualizationError, match="would be left out"):
        draw(GV, [L("plotnine_geom_boxplot"), L("plotnine_stat_summary", fun_data="mean_se")])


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


@pytest.mark.parametrize("name,mapping", [("plotnine_geom_density", {"x": "v"}), ("plotnine_geom_violin", {"x": "g", "y": "v"})])
def test_a_weight_with_decimals_on_a_density_or_a_violin_gives_the_numbers_of_repeated_rows(name, mapping):
    """Weights 0.5 and 1.5 are 1 and 3 copies of a row. The bandwidth is written: the library takes it from the rows, not from the weights."""
    table = pl.DataFrame({"g": ["a"] * 6, "v": [1.0, 2.0, 3.0, 4.0, 5.0, 7.0], "w": [0.5, 1.5, 0.5, 1.5, 0.5, 1.5]})
    repeated = table.select(pl.all().repeat_by((pl.col("w") * 2).cast(pl.Int64)).explode())

    def density(df, weight):
        layer = {"name": name, "params": {"bw": 0.6}}
        plot = VizFactory().render(df, {"plots": {"p": {"mapping": {**mapping, **weight}, "layers": [layer]}}}, "p")
        draw_checked(plot, "p")
        built = copy.deepcopy(plot)
        built._build()
        return built.layers[0].data["density"].to_numpy()

    assert np.allclose(density(table, {"weight": "w"}), density(repeated, {}))
    assert not np.allclose(density(table, {"weight": "w"}), density(table, {}))
