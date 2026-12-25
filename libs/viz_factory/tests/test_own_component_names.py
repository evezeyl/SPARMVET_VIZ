"""A component that reads its parameters itself refuses a name it does not read (item 576): it was dropped without a word.

# @deps
# consumes: libs/viz_factory/src/viz_factory/arguments.py (closed_own_arguments, allowed_arguments), libs/viz_factory/src/viz_factory/registry.py
# @end_deps
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from viz_factory.arguments import allowed_arguments, closed_own_arguments
from viz_factory.checked_plot import draw_checked
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "b"], "h": ["c", "d"]})
WRAP = {"name": "plotnine_facet_wrap", "params": {"facets": "g"}}
GRID = {"name": "modif_facet_grid", "params": {"rows": "g"}}
SIX = {   # component: (what stands before it, a misspelled name, the name meant, a value)
    "step_facet_scales": ([WRAP], "scale", "scales", "free"),
    "step_facet_space": ([GRID], "spce", "space", "free"),
    "step_facet_margins": ([GRID], "margin", "margins", False),
    "step_facet_labeller": ([WRAP], "labeler", "labeller", "label_both"),
    "step_theme_legend_position": ([], "positon", "position", "bottom"),
    "modif_stat_identity": ([], "geom", None, "point"),
}


def draw(layers):
    spec = {"mapping": {"x": "g", "fill": "h"}, "layers": [{"name": "plotnine_geom_bar"}, *layers]}
    draw_checked(VizFactory().render(DF, {"plots": {"p": spec}}, "p"), "p")


def test_the_six_components_are_the_ones_that_read_their_parameters_themselves():
    assert sorted(name for name in COMPONENT_SCHEMAS if closed_own_arguments(name) is not None) == sorted(SIX)


@pytest.mark.parametrize("name", SIX)
def test_an_unknown_name_is_refused_with_the_name_meant(name):
    before, wrong, meant, value = SIX[name]
    fix = f"write {meant}" if meant else f"remove '{wrong}'"
    with pytest.raises(VisualizationError, match=f"'{wrong}' is not an argument of {name}. Fix: {fix}"):
        draw([*before, {"name": name, "params": {wrong: value}}])
    assert wrong not in allowed_arguments(name), "the recipe check refuses the same name"
    draw([*before, {"name": name, "params": {meant: value} if meant else {}}])


@pytest.mark.parametrize("name", ["step_facet_scales", "step_facet_space", "step_facet_margins", "step_facet_labeller"])
def test_value_still_names_the_one_setting(name):
    before, _wrong, _meant, value = SIX[name]
    draw([*before, {"name": name, "params": {"value": value}}])
