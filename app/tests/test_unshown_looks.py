"""A column tied to a look that no layer of the figure can show is refused, by the recipe check and by the draw
(item 666, question 102 part 1). What a layer can show is what its geom, statistic and position of plotnine say they take.

# @deps
# consumes: libs/utils/src/utils/plot_looks.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/utils/src/utils/recipe_check.py, app/shared/catalogues.py
# @end_deps
"""
import io

import matplotlib
import plotnine
import polars as pl
import pytest

matplotlib.use("Agg")

from app.shared.catalogues import checker_catalogs
from utils.errors import VisualizationError
from utils.recipe_check import check_recipe
from viz_factory.checked_plot import draw_checked
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "a", "b", "b"], "x": [1.0, 2, 3, 4], "v": [1.0, 3, 2, 5], "n": [0.0, 45, 90, 135]})


def L(component, **params):
    return {"name": component, "params": params}


def draw(mapping, layers, defaults=None):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": layers}}, "plot_defaults": defaults or {}}
    draw_checked(VizFactory().render(DF, recipe, "p"), "p").savefig(io.BytesIO(), format="png")


def checked(mapping, layers, defaults=None) -> list:
    """The problems of code PS15 that the recipe check gives for one plot with `mapping` and `layers`."""
    recipe = {
        "info": {"ui_label": "T"},
        "data_schemas": {"T": {"input_fields": {name: {"type": "String"} for name in DF.columns}, "tier1": {"steps": []}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "T", "mapping": mapping, "layers": layers}}}},
    }
    if defaults:
        recipe["plot_defaults"] = defaults
    return [problem for problem in check_recipe(recipe, catalogs=checker_catalogs()).problems if problem.code == "PS15"]


REFUSED = [({"x": "g", "angle": "n"}, [L("plotnine_geom_bar")], "angle"),
           ({"x": "x", "y": "v", "shape": "g"}, [L("plotnine_geom_line")], "shape"),
           ({"x": "x", "y": "v", "label": "g"}, [L("plotnine_geom_point")], "label"),
           ({"x": "x", "y": "v", "size": "n"}, [L("plotnine_geom_blank")], "size"),
           ({"x": "x", "y": "v", "xmin": "n"}, [L("plotnine_geom_point")], "xmin"),
           ({"x": "x", "y": "v", "width": "n"}, [L("plotnine_geom_jitter", random_state=1)], "width")]
MISSPELLED = [({"x": "x", "y": "v", "colr": "g"}, "colr", "color"), ({"x": "x", "y": "v", "shap": "g"}, "shap", "shape")]
DRAWN = [({"x": "x", "y": "v", "label": "g"}, [L("plotnine_geom_point"), L("plotnine_geom_text")]),
         ({"x": "x", "y": "v", "angle": "n", "label": "g"}, [L("plotnine_geom_text")]),
         ({"x": "x", "y": "v", "colour": "g"}, [L("plotnine_geom_point")]),
         ({"x": "x", "y": "v", "color": "g", "group": "g"}, [L("plotnine_geom_line")]),
         ({"x": "g", "weight": "n"}, [L("plotnine_geom_bar")]),
         ({"x": "x", "y": "v", "size": "n"}, [L("plotnine_geom_line"), L("plotnine_geom_point")]),
         ({"x": "g", "size": "g"}, [L("plotnine_stat_count", geom="point")]),
         ({"x": "g", "lower": "v", "upper": "v", "middle": "v", "ymin": "v", "ymax": "v"}, [L("plotnine_geom_boxplot", stat="identity")]),
         ({"sample": "v"}, [L("plotnine_geom_qq")]),
         ({"x": "g", "y": "v", "width": "v"}, [L("plotnine_geom_col")]),
         ({"x": "x", "ymin": "v", "ymax": "n", "width": "v"}, [L("plotnine_geom_errorbar")]),
         ({"x": "x", "y": "v", "facet_by": "g"}, [L("plotnine_geom_point")])]


@pytest.mark.parametrize("mapping,layers,look", REFUSED, ids=[case[2] for case in REFUSED])
def test_a_look_no_layer_shows_is_refused_by_draw_and_check(mapping, layers, look):
    with pytest.raises(VisualizationError, match=f"no layer of this figure shows {look}.*Fix: Take {look} out of the mapping"):
        draw(mapping, layers)
    [problem] = checked(mapping, layers)
    assert problem.severity == "E" and problem.path.endswith(f"mapping.{look}")
    assert f"no layer of this figure shows {look}" in problem.message


@pytest.mark.parametrize("mapping,look,meant", MISSPELLED, ids=[case[1] for case in MISSPELLED])
def test_a_misspelled_look_is_refused_and_the_name_is_offered(mapping, look, meant):
    with pytest.raises(VisualizationError, match=f"'{look}' is not a look that a figure has.*Fix: Write {meant}"):
        draw(mapping, [L("plotnine_geom_point")])
    [problem] = checked(mapping, [L("plotnine_geom_point")])
    assert meant in problem.fix


@pytest.mark.parametrize("mapping,layers", DRAWN, ids=[str(number) for number in range(len(DRAWN))])
def test_a_look_that_a_layer_takes_is_not_refused(mapping, layers):
    draw(mapping, layers)
    assert checked(mapping, layers) == []


def test_a_layer_of_the_plot_defaults_counts():
    mapping, own, shared = {"x": "x", "y": "v", "label": "g"}, [L("plotnine_geom_point")], {"layers": [L("plotnine_geom_text")]}
    draw(mapping, own, shared)
    assert checked(mapping, own, shared) == []


def test_a_layer_that_does_not_take_the_mapping_of_the_plot_does_not_count():
    mapping, layers = {"x": "x", "y": "v", "label": "g"}, [L("plotnine_geom_point"), L("plotnine_geom_text", inherit_aes=False, x=1, y=1, label="hi")]
    with pytest.raises(VisualizationError, match="no layer of this figure shows label"):
        draw(mapping, layers)
    assert len(checked(mapping, layers)) == 1


POINTS = L("plotnine_geom_point")
LINES = [L("plotnine_geom_hline", yintercept=1), L("plotnine_geom_vline", xintercept=2), L("plotnine_geom_abline", slope=1, intercept=0)]


@pytest.mark.parametrize("line", LINES, ids=["hline", "vline", "abline"])
def test_a_reference_line_does_not_take_the_mapping_in_the_check_as_in_the_drawing(line):
    """plotnine gives these geoms `inherit_aes` false by itself: they show no column of the mapping of the plot."""
    with pytest.raises(VisualizationError, match="no layer of this figure shows linetype"):
        draw({"x": "x", "y": "v", "linetype": "g"}, [POINTS, line])
    [problem] = checked({"x": "x", "y": "v", "linetype": "g"}, [POINTS, line])
    assert "no layer of this figure shows linetype" in problem.message
    draw({"x": "x", "y": "v"}, [line])
    assert checked({"x": "x", "y": "v"}, [line]) == []


def limits_of(column, values, **more):
    """The draw and the check of bars with `values` written as the limits of x, the column of x of the type of the table."""
    table = pl.DataFrame({"k": [2, 3, 4], "t": ["2", "3", "4"]})
    layers = [L("plotnine_geom_bar"), L("plotnine_scale_x_discrete", limits=values)]
    recipe = {"info": {"ui_label": "T"}, "data_schemas": {"T": {"input_fields": {"k": {"type": "Int64"}, "t": {"type": "String"}}, "tier1": {"steps": []}}},
              "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "T", "mapping": {"x": column}, "layers": layers}}}}}
    found = [p for p in check_recipe(recipe, catalogs=checker_catalogs()).problems if p.code == "PS16"]
    draw_checked(VizFactory().render(table, {"plots": {"p": {"mapping": {"x": column}, "layers": layers}}}, "p"), "p").savefig(io.BytesIO(), format="png")
    return found, recipe


@pytest.mark.parametrize("values", [[3, 2, 4], [2, 3, 4]], ids=["reordered", "in order"])
def test_a_list_of_categories_for_a_column_of_numbers_is_refused_by_draw_and_check(values):
    with pytest.raises(VisualizationError, match="'k' holds numbers.*Fix: [Mm]ake the column text"):
        limits_of("k", values)
    recipe = {"info": {"ui_label": "T"}, "data_schemas": {"T": {"input_fields": {"k": {"type": "Int64"}}, "tier1": {"steps": []}}},
              "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "T", "mapping": {"x": "k"},
                                                                        "layers": [L("plotnine_geom_bar"), L("plotnine_scale_x_discrete", limits=values)]}}}}}
    [problem] = [p for p in check_recipe(recipe, catalogs=checker_catalogs()).problems if p.code == "PS16"]
    assert problem.severity == "E" and problem.path.endswith("mapping.x")


def test_a_list_of_categories_for_text_and_a_reference_line_at_a_number_are_not_refused():
    found, _ = limits_of("t", ["3", "2", "4"])
    assert found == []
    draw({"x": "g"}, [L("plotnine_geom_bar"), L("plotnine_scale_x_discrete", limits=["b", "a"]), L("plotnine_geom_vline", xintercept=1.5)])


@pytest.mark.parametrize("mapping,layer", [({"x": "g", "width": "n"}, L("plotnine_geom_bar")),
                                          ({"x": "g", "y": "v", "width": "v"}, L("plotnine_geom_boxplot")),
                                          ({"x": "v", "width": "v"}, L("plotnine_geom_dotplot"))], ids=["counts", "boxplot", "dots along x"])
def test_a_width_that_the_statistic_writes_over_is_refused_by_draw_and_check(mapping, layer):
    with pytest.raises(VisualizationError, match="no layer of this figure shows width"):
        draw(mapping, [layer])
    assert [p for p in checked(mapping, [layer]) if "shows width" in p.message]


@pytest.mark.parametrize("mapping,layer", [({"x": "g", "y": "v", "width": "v"}, L("plotnine_geom_violin")),
                                          ({"x": "g", "y": "v", "width": "v"}, L("plotnine_geom_dotplot", binaxis="y"))], ids=["violin", "dots along y"])
def test_a_width_that_is_used_is_not_refused(mapping, layer):
    draw(mapping, [layer])
    assert checked(mapping, [layer]) == []


@pytest.mark.parametrize("layer,mapped", [("geom_bar", {"x": "g"}), ("geom_boxplot", {"x": "g", "y": "v"})], ids=["counts", "boxplot"])
def test_plotnine_still_writes_over_a_mapped_width(layer, mapped):
    """The reason of the rule, asked of plotnine itself: the marks are as wide with a width column as without it."""
    frame = DF.to_pandas().assign(narrow=0.2)
    edges = []
    for extra in ({}, {"width": "narrow"}):
        built = plotnine.ggplot(frame, plotnine.aes(**mapped, **extra)) + getattr(plotnine, layer)()
        built._build()
        data = built.layers[0].data
        edges.append((list(data["xmin"]), list(data["xmax"])))
    assert edges[0] == edges[1]
