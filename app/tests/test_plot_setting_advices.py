"""The recipe check warns about two settings of one thing and about a setting that does nothing, and refuses neither.

# @deps
# consumes: libs/utils/src/utils/plot_settings.py, libs/utils/src/utils/recipe_check.py, app/shared/catalogues.py
# @end_deps
"""
from pathlib import Path

import pytest

from app.shared.catalogues import checker_catalogs
from app.tests.test_checker_names_what_a_component_is import _recipe
from app.tests.test_every_recipe_follows_the_spec import GALLERY, GALLERY_RECIPE, recipe_folders, rel
from utils.plot_settings import setting_advices
from utils.recipe_check import check_recipe
from utils.recipe_loader import load_recipe
from app.modules.data_analysis_recipe_validator import find_data_analysis_recipes

CATALOGS = checker_catalogs()
BASE = {"x": "g", "y": "v", "fill": "h", "color": "h"}


def L(component, /, **params):
    return {"name": component, "params": params}


COL = L("plotnine_geom_col")


def advices(*layers, mapping=None, defaults=None, **entry):
    plot = {"mapping": BASE if mapping is None else mapping, "layers": [COL, *layers], **entry}
    return setting_advices(plot, defaults, CATALOGS, "p")


def one(found, code):
    assert [f[0] for f in found] == [code], found
    return found[0]


# -- two settings of one thing: the advice names both and the one that acts --------------------------------------------
@pytest.mark.parametrize("layers, loser, winner", [
    ((L("plotnine_scale_fill_brewer"), L("plotnine_scale_fill_grey")), "brewer", "grey"),
    ((L("plotnine_scale_y_log10"), L("plotnine_lims", y=[0, 10])), "log10", "lims"),
    ((L("plotnine_coord_flip"), L("plotnine_coord_fixed")), "coord_flip", "coord_fixed"),
    ((L("plotnine_theme_bw"), L("plotnine_theme_dark")), "theme_bw", "theme_dark"),
    ((L("plotnine_facet_wrap", facets="h"), L("plotnine_facet_grid", cols="h")), "facet_wrap", "facet_grid"),
    ((L("plotnine_position_dodge"), L("plotnine_position_stack")), "position_dodge", "position_stack"),
    ((L("plotnine_labs", title="A"), L("plotnine_labs", title="B")), "layer 2", "layer 3"),
    ((L("step_guide_nrow", mapping="fill", nrow=2), L("step_guide_nrow", mapping="fill", nrow=3)), "layer 2", "layer 3"),
    ((L("plotnine_guides", fill=False), L("plotnine_guides", fill="legend")), "layer 2", "layer 3"),
    ((L("step_facet_scales", scales="free"), L("step_facet_scales", scales="fixed")), "layer 2", "layer 3"),
])
def test_two_settings_of_one_thing_are_both_named(layers, loser, winner):
    _, _, what, suggestion = one(advices(*layers), "PS11")
    assert loser in what and winner in what and suggestion.startswith("Suggestion:")


@pytest.mark.parametrize("layers", [
    (L("plotnine_labs", title="A"), L("plotnine_labs", x="B")),
    (L("plotnine_labs", title="A"), L("plotnine_labs", title="A")),
    (L("plotnine_theme_bw"), L("plotnine_theme", legend_position="top")),
    (L("plotnine_scale_fill_grey"), L("plotnine_scale_color_grey")),
    (L("plotnine_position_dodge"),),
    (L("step_guide_title", mapping="fill", title="T"), L("step_guide_reverse", mapping="fill", reverse=True)),
    (L("plotnine_facet_wrap", facets="h"), L("step_facet_scales", scales="free")),
])
def test_settings_plotnine_keeps_both_of_are_not_reported(layers):
    assert advices(*layers) == []


def test_the_guide_title_acts_over_the_scale_name_and_over_labs_whatever_the_order():
    found = advices(L("step_guide_title", mapping="fill", title="GUIDE"), L("plotnine_scale_fill_grey", name="SCALE"),
                    L("plotnine_labs", fill="LABS"))
    assert len(found) == 2 and all("'GUIDE'" in what for _, _, what, _ in found)


def test_facet_by_and_a_facet_layer_that_does_not_split_by_it():
    _, path, what, _ = one(advices(L("plotnine_facet_wrap", facets="g"), facet_by="h"), "PS11")
    assert path == "p.facet_by" and "not split by h" in what
    assert advices(L("plotnine_facet_wrap", facets="h"), facet_by="h") == []


def test_color_and_colour():
    _, _, what, _ = one(advices(L("plotnine_geom_point", color="red", colour="blue"), mapping={"x": "g", "y": "v"}), "PS11")
    assert "'blue'" in what


def test_a_fixed_value_in_every_geom_hides_the_mapped_column():
    found = setting_advices({"mapping": {"x": "g", "fill": "h"}, "layers": [L("plotnine_geom_col", fill="red")]}, None, CATALOGS, "p")
    assert "does not show h" in one(found, "PS11")[2]
    assert advices(L("plotnine_geom_point", fill="red")) == []       # another geom still shows it


@pytest.mark.parametrize("entry, layers", [
    ({"palette": "Set1"}, (L("plotnine_scale_fill_grey"),)),
    ({"labels": {"title": "A"}}, (L("plotnine_labs", title="B"),)),
])
def test_keys_of_the_plot_entry_against_layers(entry, layers):
    mapping = {"x": "g", "y": "v", "fill": "h"}
    one(advices(*layers, mapping=mapping, **entry), "PS11")


# -- a setting that does nothing ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("layers, mapping", [
    ((L("step_guide_title", mapping="fill", title="T"),), {"x": "g", "y": "v"}),
    ((L("plotnine_scale_fill_grey"),), {"x": "g", "y": "v"}),
    ((L("plotnine_labs", shape="T"),), {"x": "g", "y": "v"}),
    ((L("plotnine_guides", x=False),), {"x": "g", "y": "v"}),
    ((L("plotnine_theme", legend_position="top"),), {"x": "g", "y": "v"}),
    ((L("plotnine_theme", strip_text=L("element_blank")),), {"x": "g", "y": "v"}),
    ((L("modif_element_text", target="plot_caption", size=8),), {"x": "g", "y": "v"}),
    ((L("plotnine_geom_boxplot", notchwidth=0.3),), {"x": "g", "y": "v"}),
])
def test_a_setting_for_something_the_figure_does_not_show(layers, mapping):
    _, _, what, suggestion = one(advices(*layers, mapping=mapping), "PS13")
    assert "nothing" in what and suggestion.startswith("Suggestion:")


def test_a_title_for_a_hidden_legend_is_not_shown():
    found = advices(L("plotnine_guides", fill=False), L("plotnine_labs", fill="T"), mapping={"x": "g", "y": "v", "fill": "h"})
    assert "hidden" in one(found, "PS13")[2]


def test_a_legend_the_statistic_computes_counts_as_shown():
    found = setting_advices({"mapping": {"x": "v", "y": "v"}, "layers": [L("plotnine_geom_bin_2d"), L("plotnine_scale_fill_gradient")]},
                            None, CATALOGS, "p")
    assert found == []


def test_the_partner_of_a_parameter_silences_the_advice():
    assert advices(L("plotnine_geom_boxplot", notchwidth=0.3, notch=True)) == []


# -- plot_defaults and the plot ----------------------------------------------------------------------------------------
def test_a_plot_that_writes_over_a_default_is_not_reported():
    defaults = {"theme": "theme_bw", "layers": [L("plotnine_labs", title="A"), L("plotnine_scale_fill_grey")]}
    assert advices(L("plotnine_theme_dark"), L("plotnine_labs", title="B"), L("plotnine_scale_fill_brewer"), defaults=defaults) == []


def test_two_settings_inside_plot_defaults_are_reported_once_at_plot_defaults():
    defaults = {"layers": [L("plotnine_coord_flip"), L("plotnine_coord_fixed")]}
    assert advices(defaults=defaults) == []
    _, path, _, _ = one(setting_advices(None, defaults, CATALOGS), "PS11")
    assert path.startswith("plot_defaults.layers")


def test_a_setting_of_the_plot_that_a_default_beats_is_reported():
    found = advices(L("plotnine_labs", fill="MINE"), defaults={"layers": [L("plotnine_scale_fill_grey", name="DEFAULT")]})
    assert "'DEFAULT'" in one(found, "PS11")[2]


# -- through the recipe check --------------------------------------------------------------------------------------------
def test_the_check_gives_the_advice_and_does_not_refuse():
    recipe = _recipe(L("plotnine_coord_flip"))
    plot = recipe["analysis_groups"]["g"]["plots"]["p"]
    plot["layers"].append(L("plotnine_coord_fixed"))
    result = check_recipe(recipe, "run", catalogs=CATALOGS, file_stem="r")
    found = [p for p in result.problems if p.code == "PS11"]
    assert [p.severity for p in found] == ["A"] and not [p for p in result.errors if ".layers" in p.path]


def test_the_check_refuses_the_removed_component_and_says_what_to_write():
    result = check_recipe(_recipe(L("step_guide_label", mapping="fill", labels=["a"])), "run", catalogs=CATALOGS, file_stem="r")
    found = [p for p in result.errors if p.code == "PS04"]
    assert len(found) == 1 and "was removed" in found[0].message and "labels" in found[0].fix


# -- the recipes that ship ----------------------------------------------------------------------------------------------
# (file, code, words of the advice, why it stays). The test fails when a hit is new and when a hit listed here is gone.
KNOWN_IN_SHIPPED = [
    ("testing/recipes/cgmlst_hamming.yaml", "PS11", "'Isolates with missing alleles'",
     "a second plotnine_labs writes the title again; the recipe is corrected in another task"),
]


def test_the_shipped_recipes_have_no_advice_about_settings_but_the_known_ones():
    files = [p for folder in recipe_folders() for p in find_data_analysis_recipes(folder)] + sorted(Path(GALLERY).glob(f"*/{GALLERY_RECIPE}"))
    found, plots = [], 0
    for path in files:
        raw, _ = load_recipe(path)
        if not isinstance(raw, dict) or not isinstance(raw.get("analysis_groups"), dict):
            continue
        defaults = raw.get("plot_defaults")
        advices_here = setting_advices(None, defaults, CATALOGS)
        for group in raw["analysis_groups"].values():
            for plot in (group.get("plots") or {}).values():
                if isinstance(plot, dict):
                    plots += 1
                    advices_here += setting_advices(plot, defaults, CATALOGS)
        found += [(rel(path), code, what) for code, _, what, _ in advices_here]
    assert plots > 50, "the walk found the shipped plots"
    matched = [[hit for hit in found if hit[:2] == (file, code) and words in hit[2]] for file, code, words, _ in KNOWN_IN_SHIPPED]
    assert all(len(hits) == 1 for hits in matched), ("a known exception is gone: take its line out", KNOWN_IN_SHIPPED, matched)
    assert [hit for hit in found if not any(hit in hits for hits in matched)] == []
