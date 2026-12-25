"""The recipe check warns about two settings of one thing and about a setting that does nothing, and refuses neither.

# @deps
# consumes: libs/utils/src/utils/plot_settings.py, libs/utils/src/utils/recipe_check.py, app/shared/catalogues.py, libs/viz_factory/src/viz_factory/viz_factory.py
# @end_deps
"""
import io
from pathlib import Path

import polars as pl
import pytest

from app.shared.catalogues import checker_catalogs
from app.tests.test_checker_names_what_a_component_is import _recipe
from app.tests.test_every_recipe_follows_the_spec import GALLERY, GALLERY_RECIPE, recipe_folders, rel
from utils.plot_settings import _PARTNERS, setting_advices
from utils.recipe_check import check_recipe
from utils.recipe_loader import load_recipe
from viz_factory.viz_factory import VizFactory, draw_checked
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


# -- a setting that holds several parts is named by the part that is lost -----------------------------------------------
@pytest.mark.parametrize("layers, lost, kept", [
    ((L("plotnine_lims", x=[0, 9], y=[0, 9]), L("plotnine_scale_x_continuous")), "x of plotnine_lims", "y of"),
    ((L("plotnine_coord_cartesian", xlim=[0, 9], ylim=[0, 9]), L("plotnine_coord_cartesian", ylim=[0, 9])), "xlim of plotnine_coord_cartesian", "ylim of"),
    ((L("plotnine_guides", fill="legend", color="legend"), L("plotnine_guides", fill=False)), "fill of plotnine_guides", "color of"),
    ((L("plotnine_labs", title="A", x="B"), L("plotnine_labs", title="C")), "title of plotnine_labs", "x of"),
])
def test_only_the_lost_part_is_named(layers, lost, kept):
    mapping = {**BASE, "x": "n"} if layers[1]["name"] == "plotnine_scale_x_continuous" else None
    _, _, what, suggestion = one(advices(*layers, mapping=mapping), "PS11")
    assert lost in what and kept not in what and kept not in suggestion


def test_a_guide_for_a_column_not_shown_names_that_one_only():
    _, _, what, _ = one(advices(L("plotnine_guides", fill="legend", size="legend")), "PS13")
    assert what.startswith("size of plotnine_guides") and "fill of" not in what


# -- one theme property written twice ----------------------------------------------------------------------------------
@pytest.mark.parametrize("layers, said", [
    ((L("modif_element_text", target="text", size=8), L("modif_element_text", target="text", size=20)), "size of text"),
    ((L("plotnine_theme", legend_position="none"), L("plotnine_theme", legend_position="bottom")), "legend_position"),
    ((L("plotnine_theme", legend_position="top"), L("plotnine_theme_legend_position", position="bottom")), "legend_position"),
    ((L("modif_element_text", target="axis_text_x", size=8), L("modif_element_blank", target="axis_text_x")), "axis_text_x"),
    ((L("modif_element_blank", target="axis_text_x"), L("modif_element_text", target="axis_text_x", size=8)), "axis_text_x"),
])
def test_a_theme_property_written_twice_is_named(layers, said):
    _, _, what, suggestion = one(advices(*layers), "PS11")
    assert said in what and "layer 2" in what and "layer 3" in what and said in suggestion


@pytest.mark.parametrize("layers, defaults", [
    ((L("modif_element_text", target="text", size=8), L("modif_element_text", target="text", color="red")), None),
    ((L("modif_element_text", target="text", size=8), L("modif_element_text", target="text", size=8)), None),
    ((L("modif_element_text", target="text", size=8), L("modif_element_text", target="title", size=20)), None),
    ((L("modif_element_text", target="text", size=20),), {"layers": [L("modif_element_text", target="text", size=8)]}),
])
def test_theme_settings_that_are_both_kept_are_not_reported(layers, defaults):
    assert advices(*layers, defaults=defaults) == []


def test_facet_by_of_the_plot_against_another_one_of_the_mapping():
    _, path, what, _ = one(advices(facet_by="g", mapping={**BASE, "facet_by": "h"}), "PS11")
    assert path == "p.mapping.facet_by" and "not split by h" in what
    assert advices(facet_by="g", mapping={**BASE, "facet_by": "g"}) == []


def test_the_kind_of_guide_of_a_scale_against_the_one_of_guides():
    _, _, what, _ = one(advices(L("plotnine_scale_color_continuous", guide="legend"), L("plotnine_guides", color="colorbar"),
                                mapping={"x": "g", "y": "v", "color": "n"}), "PS11")
    assert "a colour bar, not a legend" in what
    assert advices(L("plotnine_scale_color_continuous", guide="colorbar"), L("plotnine_guides", color="colorbar"),
                   mapping={"x": "g", "y": "v", "color": "n"}) == []


def test_two_kinds_of_guide_are_said_without_a_doubled_word():
    _, _, what, _ = one(advices(L("plotnine_guides", fill="colorbar"), L("plotnine_guides", fill="legend")), "PS11")
    assert "both choose the kind of guide of fill" in what and "guide of the guide" not in what


# -- settings that do nothing: each row of the table is proven by two equal pictures --------------------------------------
_XY = {"x": "n", "y": "v"}
_MAPPINGS = {
    "geom_bar": {"x": "g"}, "stat_count": {"x": "g"}, "geom_col": {"x": "g", "y": "v"}, "geom_histogram": {"x": "n"}, "stat_bin": {"x": "n"},
    "geom_density": {"x": "n"}, "stat_density": {"x": "n"}, "geom_tile": {"x": "g", "y": "h"}, "geom_bin_2d": _XY, "stat_bin_2d": _XY,
    "geom_rect": {"xmin": "n", "xmax": "hi", "ymin": "v", "ymax": "top"}, "geom_area": _XY, "geom_polygon": _XY,
    "geom_ribbon": {"x": "n", "ymin": "v", "ymax": "top"}, "geom_boxplot": {"x": "g", "y": "v"}, "stat_boxplot": {"x": "g", "y": "v"},
    "geom_sina": {"x": "g", "y": "v"}, "stat_sina": {"x": "g", "y": "v"}, "geom_raster": {"x": "n", "y": "k", "fill": "v"},
    "geom_dotplot": {"x": "n"}, "stat_bindot": _XY, "geom_quantile": _XY, "stat_quantile": _XY,
}
_VALUES = {"notchwidth": 0.9, "filterrad": 2.0, "bins": 3, "binwidth": 30, "linetype": "dashed", "size": 7, "shape": "s", "y": 20,
           "cut": 0, "gridsize": 5, "origin": 2.5, "right": False, "width": 0.15, "linejoin": "bevel", "show_legend": False, "use_defaults": False}
_BASE_PARAMS = {"geom_sina": {"random_state": 1}, "stat_sina": {"random_state": 1}, "geom_dotplot": {"binwidth": 2}, "stat_bindot": {"binwidth": 2},
                "geom_hline": {"yintercept": 40}, "geom_vline": {"xintercept": 20}}
_AFTER_A_POINT = ("geom_abline", "geom_hline", "geom_vline", "geom_blank", "theme_matplotlib")
_ROWS = [(row[0], component) for row in _PARTNERS for component in row[1].split()]


def _picture(mapping, layers) -> bytes:
    rows = 60
    n = [(i * 7) % rows + (i % 3) * 0.5 for i in range(rows)]
    v = [float((i * 13) % 41) for i in range(rows - 2)] + [400.0, -300.0]      # two far points, so that a box plot has outliers
    frame = pl.DataFrame({"n": n, "v": v, "g": [["a", "b", "c"][i % 3] for i in range(rows)], "h": [["u", "w"][(i // 3) % 2] for i in range(rows)],
                          "k": [float(i % 5) for i in range(rows)], "hi": [value + 3 for value in n], "top": [value + 9 for value in v]})
    figure = draw_checked(VizFactory().render(frame, {"plots": {"p": {"from": "d", "mapping": mapping, "layers": layers}}}, "p"))
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=60)
    return buffer.getvalue()


@pytest.mark.parametrize("parameter, component", _ROWS)
def test_a_row_of_the_table_is_a_setting_that_changes_nothing(parameter, component):
    mapping = _MAPPINGS.get(component, _XY)
    before = [L("plotnine_geom_point")] if component in _AFTER_A_POINT else []
    params = dict(_BASE_PARAMS.get(component, {}))
    without = L(f"plotnine_{component}", **params)
    with_it = L(f"plotnine_{component}", **params, **{parameter: _VALUES[parameter]})
    found = setting_advices({"mapping": mapping, "layers": [*before, with_it]}, None, CATALOGS, "p")
    assert [f[1].rsplit(".", 1)[-1] for f in found if f[0] == "PS13"] == [parameter], found
    assert _picture(mapping, [*before, with_it]) == _picture(mapping, [*before, without])


@pytest.mark.parametrize("component, mapping, partner, setting", [
    ("plotnine_geom_col", {"x": "g", "y": "v"}, {"color": "red"}, {"linetype": "dashed"}),
    ("plotnine_geom_bar", {"x": "g", "color": "g"}, {}, {"size": 4}),
    ("plotnine_geom_boxplot", {"x": "g", "y": "v"}, {}, {"outlier_shape": "s"}),
    ("plotnine_geom_density", {"x": "n"}, {"bounds": [0, 500]}, {"cut": 0}),
    ("plotnine_geom_dotplot", {"x": "n"}, {"method": "histodot", "binwidth": 2}, {"origin": 2.5}),
])
def test_with_its_partner_the_setting_acts_and_nothing_is_said(component, mapping, partner, setting):
    with_it = L(component, **partner, **setting)
    assert setting_advices({"mapping": mapping, "layers": [with_it]}, None, CATALOGS, "p") == []
    assert _picture(mapping, [with_it]) != _picture(mapping, [L(component, **partner)])


@pytest.mark.parametrize("component", ["plotnine_geom_dotplot", "plotnine_stat_bindot"])
@pytest.mark.parametrize("binaxis", [None, "x", "y"])
def test_the_width_of_a_dot_plot_is_said_to_do_nothing_only_when_the_pictures_are_equal(component, binaxis):
    mapping = {"x": "g", "y": "v"} if binaxis == "y" else _XY
    params = {"binwidth": 10, **({"binaxis": binaxis} if binaxis else {})}
    pictures = {width: _picture(mapping, [L(component, **params, width=width)]) for width in (0.2, 2.0)}
    said = setting_advices({"mapping": mapping, "layers": [L(component, **params, width=0.2)]}, None, CATALOGS, "p")
    assert (pictures[0.2] == pictures[2.0]) == (binaxis != "y")
    assert [f[1].rsplit(".", 1)[-1] for f in said] == ([] if binaxis == "y" else ["width"]), said
