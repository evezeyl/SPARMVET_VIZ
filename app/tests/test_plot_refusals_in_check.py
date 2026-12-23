"""What the drawing refuses in a plot, the recipe check refuses too, with the same words (D-0050, D-0280).

HOME runs the check before it draws anything, so the advice a user reads is the one of the check.

# @deps
# consumes: app/shared/catalogues.py (checker_catalogs), libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/plot_text_check.py, libs/viz_factory/src/viz_factory/registry.py (REFUSED_PARAMETERS)
# @end_deps
"""
import pytest

from app.shared.catalogues import checker_catalogs
from app.tests.test_checker_names_what_a_component_is import _recipe
from utils.recipe_check import check_recipe
from viz_factory.registry import REFUSED_PARAMETERS

CATALOGS = checker_catalogs()
REFUSED = [(name, parameter) for name, found in sorted(REFUSED_PARAMETERS.items()) for parameter in sorted(found)]


def problems_of(recipe, where):
    result = check_recipe(recipe, "run", catalogs=CATALOGS, file_stem="r")
    return [p for p in result.errors if where in p.path]


@pytest.mark.parametrize("name,parameter", REFUSED)
def test_the_check_says_why_a_parameter_is_refused_and_how_to_get_the_effect(name, parameter):
    found = problems_of(_recipe({"name": name, "params": {parameter: 1}}), f".params.{parameter}")
    why, instead = REFUSED_PARAMETERS[name][parameter]
    assert [(p.message, p.fix) for p in found] == [(f"'{parameter}' cannot be written for {name}: {why}", f"remove {parameter}; {instead}")]


def test_the_label_position_advice_does_not_send_the_user_to_position():
    found = problems_of(_recipe({"name": "modif_guide_legend", "params": {"mapping": "fill", "label_position": "left"}}), "label_position")
    assert found[0].fix != "write position" and "legend_text_position" in found[0].fix


def _with_guides_block(block):
    recipe = _recipe({"name": "plotnine_geom_point"})
    plots = [plot for group in recipe["analysis_groups"].values() for plot in group["plots"].values()]
    plots[0]["guides"] = block
    return recipe


@pytest.mark.parametrize("layer", [
    {"name": "plotnine_geom_text", "params": {"format_string": "{.__class__}"}},
    {"name": "plotnine_geom_label", "params": {"format_string": "{:%Y}"}},
    {"name": "modif_guides", "params": {"fill": "legnd"}},
    {"name": "plotnine_guides", "params": {"fill": "legnd"}},
])
def test_the_check_refuses_a_text_the_drawing_would_refuse(layer):
    found = problems_of(_recipe(layer), ".params.")
    assert len(found) == 1 and found[0].fix, [p.message for p in found]


@pytest.mark.parametrize("block", [{"fill": "legnd"}, {"fill": {"name": "guide_bar"}}, {"fill": True}, ["fill"]])
def test_the_check_refuses_an_unknown_guides_block(block):
    found = problems_of(_with_guides_block(block), ".guides")
    assert len(found) == 1 and "guide" in found[0].message and "guide_colorbar" in found[0].fix


@pytest.mark.parametrize("recipe", [
    _recipe({"name": "plotnine_geom_text", "params": {"format_string": "{:.1f}"}}),
    _recipe({"name": "modif_guides", "params": {"fill": "colourbar", "color": False, "size": None}}),
    _recipe({"name": "plotnine_guides", "params": {"fill": "legend", "color": "none"}}),
    _with_guides_block({"fill": "none", "color": False, "size": {"title": "t"}, "alpha": {"name": "guide_colorbar"}}),
])
def test_what_the_drawing_accepts_passes_the_check(recipe):
    assert [p.message for p in check_recipe(recipe, "run", catalogs=CATALOGS, file_stem="r").errors if ".layers" in p.path or ".guides" in p.path] == []
