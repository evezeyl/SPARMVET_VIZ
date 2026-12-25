"""A later setting that cancels an earlier one is refused, by the recipe check and by the draw (item 576).

# @deps
# consumes: libs/utils/src/utils/double_settings.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py
# @end_deps
"""
import io

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.double_settings import doubled_layers, doubled_spellings, lost_facet_by_of
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "b", "a", "b"], "h": ["c", "c", "d", "d"], "x": [1, 2, 3, 4], "v": [1.0, 2, 3, 4]})
XY = {"x": "x", "y": "v"}
POINT = {"name": "plotnine_geom_point"}


def L(component, **params):
    return {"name": component, "params": params}


def draw(layers=(), *, mapping=XY, defaults=None, **entry):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": [POINT, *layers], **entry}}}
    if defaults:
        recipe["plot_defaults"] = {"layers": defaults}
    draw_checked(VizFactory().render(DF, recipe, "p"), "p").savefig(io.BytesIO(), format="png")


REFUSED = {
    "two scales of an axis": ([L("plotnine_scale_x_continuous", name="A"), L("plotnine_scale_x_log10")], "both set the scale of x"),
    "one component twice": ([L("plotnine_scale_y_continuous", name="A"), L("plotnine_scale_y_continuous", limits=[0, 9])], "both set the scale of y"),
    "two scales of a look": ([L("plotnine_scale_color_grey"), L("modif_scale_color_hue")], "both set the scale of color"),
    "lims before a scale": ([L("plotnine_lims", y=[0, 9]), L("plotnine_scale_y_continuous", name="A")], "both set the scale of y"),
    "scale before lims": ([L("plotnine_scale_y_continuous", name="A"), L("plotnine_lims", y=[0, 9])], "both set the scale of y"),
    "two facets": ([L("plotnine_facet_wrap", facets="g"), L("modif_facet_grid", rows="h")], "each split the plot into panels"),
    "rows and cols apart": ([L("step_facet_rows", facets="g"), L("step_facet_cols", facets="h")], "Fix: write one modif_facet_grid with rows and cols"),
    "no panels after panels": ([L("plotnine_facet_wrap", facets="g"), L("plotnine_facet_null")], "each split the plot into panels"),
    "two coordinates": ([L("plotnine_coord_flip"), L("plotnine_coord_cartesian", ylim=[0, 9])], "two coordinate systems"),
    "both spellings": ([L("plotnine_geom_point", color="red", colour="blue")], "color and colour are one setting"),
}
ALLOWED = {
    "scales of two axes": [L("plotnine_scale_x_continuous", name="A"), L("plotnine_scale_y_continuous", name="B")],
    "lims of one axis and a scale of the other": [L("plotnine_lims", x=[0, 9]), L("plotnine_scale_y_continuous", name="B")],
    "a later one that repeats and adds": [L("plotnine_scale_y_continuous", name="A"), L("plotnine_scale_y_continuous", name="A", limits=[0, 9])],
    "a facet and its setting": [L("plotnine_facet_wrap", facets="g"), L("step_facet_scales", scales="free")],
    "a constant colour beside a tied column": [L("plotnine_geom_point", color="red")],
    "expanded limits and a scale": [L("plotnine_expand_limits", y=0), L("plotnine_scale_y_continuous", name="A")],
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_setting_that_cancels_another_is_refused(case):
    layers, words = REFUSED[case]
    with pytest.raises(VisualizationError, match=words):
        draw(layers)


@pytest.mark.parametrize("case", ALLOWED)
def test_what_cancels_nothing_is_drawn(case):
    draw(ALLOWED[case], mapping={**XY, "color": "g"})


def test_both_spellings_in_the_mapping_are_refused():
    with pytest.raises(VisualizationError, match="mapping: color and colour"):
        draw(mapping={**XY, "color": "g", "colour": "h"})


@pytest.mark.parametrize("entry", [{"facet_by": "g"}, {"mapping": {**XY, "facet_by": "g"}}], ids=["entry", "mapping"])
def test_facet_by_beside_a_facet_layer_of_another_column_is_refused(entry):
    with pytest.raises(VisualizationError, match="facet_by is lost"):
        draw([L("plotnine_facet_wrap", facets="h")], **entry)


@pytest.mark.parametrize("layer", [L("plotnine_facet_wrap", facets="g", ncol=1), L("modif_facet_grid", facets="h ~ g")])
def test_facet_by_is_not_lost_when_the_facet_layer_splits_by_it(layer):
    draw([layer], facet_by="g")


def test_a_plot_overrides_plot_defaults_without_a_refusal():
    draw([L("plotnine_coord_cartesian", ylim=[0, 9]), L("plotnine_scale_x_log10"), L("plotnine_facet_wrap", facets="g")],
         defaults=[L("plotnine_coord_flip"), L("plotnine_scale_x_continuous", name="A"), L("plotnine_facet_wrap", facets="h")])
    draw(defaults=[L("plotnine_facet_wrap", facets="h")], facet_by="g")


def test_two_in_plot_defaults_are_refused():
    with pytest.raises(VisualizationError, match="plot_defaults layer 2: .*two coordinate systems"):
        draw(defaults=[L("plotnine_coord_flip"), L("plotnine_coord_cartesian")])


def test_the_rules_leave_a_layer_that_is_no_mapping_to_the_check_of_its_form():
    assert not list(doubled_layers(["x", {"params": {}}]))
    assert not list(doubled_spellings(None, "mapping"))
    assert not list(lost_facet_by_of({"facet_by": "g", "layers": "x"}))
