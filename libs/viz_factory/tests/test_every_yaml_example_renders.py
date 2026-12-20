"""The yaml_example of every registered component renders and draws (VIZ-STANDARD-1, V6/V7).

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/registry.py
# @end_deps

The example a user copies from the help must work. Each example is put in a recipe on a table that has the columns
its geom needs (`shape_of`), then rendered and drawn. A component that cannot be given a fair table here is listed
in `NOT_JUDGED` with the reason; a component whose own example fails is listed in `KNOWN_DEFECTS` (strict xfail: the
test fails when the defect is fixed, so the entry is removed then). Neither list may hold a name that is not registered.

The same example, in a small generated standard recipe (one table, one plot), must also pass the recipe check; a component without an example
fails; and the parameters the removed hand-written test recipes drew beyond the example are cases in code (`EXTRA_PARAMETERS`). Together with
`test_registry_audit_vs_plotnine.py` (an exact component equals plotnine), `test_every_component_randomness.py` and `app/tests/test_golden_s0b_pictures.py`
(the same input gives the same picture) these are the three proofs per component of ADR-106 V10.
"""
import datetime as dt
import warnings

import matplotlib
import numpy as np
import polars as pl
import pytest
import yaml

matplotlib.use("Agg")

import viz_factory  # noqa: F401  (registers the components)
from utils.component_names import is_family, plotnine_name_of
from matplotlib import pyplot as plt
from viz_factory.registry import COMPONENT_SCHEMAS, PLOT_COMPONENTS
from viz_factory.viz_factory import VizFactory, draw_checked

N = 30
_rng = np.random.RandomState(1)
TABLE = pl.DataFrame({
    "x": _rng.rand(N) * 100, "y": _rng.rand(N) * 100, "v": _rng.rand(N) * 100, "s": _rng.rand(N),
    "g": ["a", "b", "c"] * 10, "Year": [2018 + i % 4 for i in range(N)], "Country": ["N", "S"] * 15,
    "d": [dt.date(2020, 1, 1) + dt.timedelta(days=10 * i) for i in range(N)],
    "dtm": [dt.datetime(2020, 1, 1) + dt.timedelta(days=10 * i) for i in range(N)],
    "td": [dt.timedelta(days=i) for i in range(N)],
    "lo": _rng.rand(N), "hi": _rng.rand(N) + 1, "xlo": _rng.rand(N), "xhi": _rng.rand(N) + 1, "xe": _rng.rand(N), "ye": _rng.rand(N),
    "lab": ["l"] * N, "colr": ["red", "blue", "green"] * 10, "shp": ["o", "s", "^"] * 10, "lt": ["solid", "dashed", "dotted"] * 10,
})

# components whose example cannot be judged on this table, with the reason
NOT_JUDGED = {}      # geom_smooth's loess needs scikit-misc, a declared dependency since 2026-12-19
# components whose own example fails today: the defect, found by this test
KNOWN_DEFECTS = {
    "plotnine_scale_size_datetime": "plotnine's own scale_size_datetime fails on a date-time column (ValueError: object of too small depth)",
    "step_guide_label": "calls guide_legend(labels=...), which plotnine refuses",
}


def layers_of(name):
    return yaml.safe_load(COMPONENT_SCHEMAS[name]["yaml_example"])["layers"]


def shape_of(name, layers):
    """(extra first layer or None, mapping) that give the example a table it can draw."""
    name = plotnine_name_of(name)   # the shape depends on the plotnine object, never on the prefix of the component name
    names = [plotnine_name_of(layer["name"]) for layer in layers]
    geom = next((n for n in names if is_family(n, "geom", "stat")), None)
    base = None if geom else "plotnine_geom_point"
    mapping = {"x": "x", "y": "y"}
    focus = geom or name
    if focus in ("geom_bar", "stat_count") or name.startswith("position_") and focus in ("geom_bar", "stat_count"):
        mapping = {"x": "g", "fill": "g"}
    elif focus in ("geom_histogram", "geom_freqpoly", "stat_bin", "geom_density", "stat_density", "geom_dotplot"):
        mapping = {"x": "x"}
    elif focus in ("geom_violin", "geom_boxplot", "geom_sina", "stat_sina", "geom_col", "geom_jitter"):
        mapping = {"x": "g", "y": "v"}
    elif focus in ("geom_crossbar", "geom_errorbar", "geom_linerange", "geom_pointrange", "geom_ribbon"):
        mapping = {"x": "x", "y": "y", "ymin": "lo", "ymax": "hi"}
        if focus == "geom_crossbar":
            mapping["x"] = "g"
    elif focus == "geom_errorbarh":
        mapping = {"y": "g", "xmin": "xlo", "xmax": "xhi"}
    elif focus == "geom_rect":
        mapping = {"xmin": "xlo", "xmax": "xhi", "ymin": "lo", "ymax": "hi"}
    elif focus == "geom_segment":
        mapping = {"x": "x", "y": "y", "xend": "xe", "yend": "ye"}
    elif focus in ("geom_qq", "stat_qq", "geom_qq_line", "stat_qq_line"):
        mapping = {"sample": "v"}
    elif focus in ("geom_text", "geom_label"):
        mapping = {"x": "x", "y": "y", "label": "lab"}
    elif focus == "geom_spoke":
        mapping = {"x": "x", "y": "y", "angle": "s", "radius": "s"}
    elif focus == "geom_raster":
        mapping = {"x": "Year", "y": "s", "fill": "v"}
    elif focus in ("geom_bin_2d", "stat_bin_2d", "geom_pointdensity", "geom_density_2d", "geom_tile"):
        mapping = {"x": "x", "y": "y"}
    if name == "position_jitterdodge":
        mapping = {"x": "g", "y": "v", "fill": "g"}
    if name == "position_nudge":
        mapping = {"x": "x", "y": "y", "label": "lab"}
    continuous = ("continuous", "gradient", "distiller", "viridis_c", "_cmap", "cmap", "desaturate", "radius")
    if name.startswith("scale_"):
        kind = {"colour": "color"}.get(name.split("_")[1], name.split("_")[1])
        if name.endswith("_identity"):
            column = {"color": "colr", "fill": "colr", "alpha": "s", "size": "s", "shape": "shp", "linetype": "lt", "stroke": "s"}[kind]
            mapping = {**mapping, ("colour" if kind == "color" else kind): column}
        elif kind in ("color", "fill", "alpha", "size", "stroke", "shape", "linetype"):
            wants_continuous = any(word in name for word in continuous) and not name.endswith("_d") and "discrete" not in name
            wants_continuous = wants_continuous or name in ("scale_alpha", "scale_size", "scale_size_area", "scale_stroke_continuous")
            wants_continuous = wants_continuous or name == "scale_stroke"
            column = "dtm" if name.endswith("_datetime") else "v" if wants_continuous else "g"
            mapping = {**mapping, kind: column}
        elif name.startswith(("scale_x_", "scale_y_")):
            axis = name[6]
            column = {"date": "d", "datetime": "dtm", "timedelta": "td", "discrete": "g"}.get(name.split("_")[-1])
            if column:
                mapping = {**mapping, axis: column}
            elif name.split("_")[-1] in ("log10", "sqrt", "symlog", "reverse", "continuous"):
                mapping = {**mapping, axis: "v"}
    if name.startswith("guide_") or name == "guides":
        mapping = {**mapping, "fill": "g", "color": "g"}
    return base, mapping


def recipe_of(name):
    layers = layers_of(name)
    base, mapping = shape_of(name, layers)
    layers = ([{"name": base}] if base else []) + layers
    return {"plots": {"p": {"from": "d", "mapping": mapping, "layers": layers}}}


def _draw(name):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(TABLE, recipe_of(name), "p"))
    plt.close(figure)


def test_the_two_lists_name_registered_components_only():
    assert set(NOT_JUDGED) | set(KNOWN_DEFECTS) <= set(COMPONENT_SCHEMAS)


@pytest.mark.parametrize("name", [
    pytest.param(n, marks=pytest.mark.xfail(strict=True, reason=KNOWN_DEFECTS[n])) if n in KNOWN_DEFECTS else n
    for n in sorted(COMPONENT_SCHEMAS) if n not in NOT_JUDGED
])
def test_the_yaml_example_renders_and_draws(name):
    _draw(name)


def test_every_registered_component_has_an_example():
    # a new component without a yaml_example fails here, before the example tests below could skip it
    assert set(COMPONENT_SCHEMAS) == set(PLOT_COMPONENTS)
    assert [n for n, schema in COMPONENT_SCHEMAS.items() if not str(schema.get("yaml_example") or "").strip()] == []


def generated_recipe(name):
    """The example in a small generated standard recipe (format 1): one table with the columns of TABLE (a duration cannot be written in a
    text file, so that column is left out), one plot that reads it. This is the form a user who copies the example gets."""
    plot = recipe_of(name)["plots"]["p"]
    fields = {column: {"type": str(dtype).split("(")[0]} for column, dtype in TABLE.schema.items() if not str(dtype).startswith("Duration")}
    return {"id": "generated", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "generated"},
            "data_schemas": {"d": {"ui_label": "d", "source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": fields,
                                   "tier1": {"steps": []}}},
            "analysis_groups": {"g": {"ui_label": "g", "plots": {"p": {"ui_label": "p", **plot}}}}}


@pytest.mark.parametrize("name", sorted(n for n in COMPONENT_SCHEMAS if n not in NOT_JUDGED))
def test_the_yaml_example_in_a_generated_recipe_passes_the_recipe_check(name):
    from utils.recipe_check import check_recipe
    result = check_recipe(generated_recipe(name), "run", file_stem="generated", catalogs=_catalogs())
    assert [f"[{e.code}] {e.path}: {e.message}" for e in result.errors] == []


def test_the_recipe_check_can_refuse_a_generated_recipe():
    from utils.recipe_check import check_recipe
    recipe = generated_recipe("plotnine_geom_point")
    recipe["analysis_groups"]["g"]["plots"]["p"]["layers"][-1]["name"] = "geom_point"      # the old name, without its prefix
    assert check_recipe(recipe, "run", file_stem="generated", catalogs=_catalogs()).errors


_CATALOGS = []


def _catalogs():
    if not _CATALOGS:
        from app.shared.catalogues import checker_catalogs
        _CATALOGS.append(checker_catalogs())
    return _CATALOGS[0]


# Parameters of a component that the removed hand-written test recipes (OLD-FORM-VIZ-TEST-YAMLS, V10) drew and its yaml_example does not
# carry: (component, extra parameters). Each is added to the layer of the example, checked by the recipe check and drawn.
EXTRA_PARAMETERS = [
    ('plotnine_coord_cartesian', {'ylim': [0, 10]}),
    ('plotnine_coord_equal', {'ratio': 1}),
    ('plotnine_coord_trans', {'y': 'sqrt'}),
    ('modif_element_line', {'color': 'blue'}),
    ('modif_element_text', {'color': 'red'}),
    ('plotnine_geom_bar', {'show_legend': False}),
    ('plotnine_geom_boxplot', {'outlier_shape': 'x', 'outlier_size': 3, 'show_legend': False}),
    ('plotnine_geom_col', {'show_legend': False}),
    ('plotnine_geom_density', {'alpha': 0.5, 'show_legend': False}),
    ('plotnine_geom_histogram', {'fill': 'steelblue', 'color': 'white'}),
    ('modif_geom_jitter', {'show_legend': False}),
    ('plotnine_geom_label', {'nudge_y': 2, 'fill': 'white'}),
    ('plotnine_geom_line', {'size': 1}),
    ('plotnine_geom_point', {'size': 3, 'alpha': 0.8}),
    ('plotnine_geom_pointrange', {'color': '#4B0082', 'size': 1, 'show_legend': False}),
    ('plotnine_geom_raster', {'alpha': 0.8, 'show_legend': False}),
    ('plotnine_geom_rect', {'xmin': 1, 'xmax': 2, 'ymin': 1, 'ymax': 2}),
    ('plotnine_geom_smooth', {'color': 'red', 'fill': 'pink'}),
    ('plotnine_geom_text', {'nudge_y': 1}),
    ('plotnine_geom_tile', {'color': 'white', 'size': 0.5}),
    ('plotnine_geom_violin', {'style': 'full', 'draw_quantiles': [0.25, 0.5, 0.75], 'show_legend': False}),
    ('modif_ggtitle', {'subtitle': 'ggtitle wrapper'}),
    ('modif_guide_colorbar', {'nbin': 5, 'title': 'Binned Colorbar'}),
    ('modif_guide_legend', {'title': 'Horizontal Legend'}),
    ('plotnine_labs', {'subtitle': 'Test Subtitle'}),
    ('plotnine_scale_alpha_discrete', {'range': [0.2, 1.0]}),
    ('plotnine_scale_color_discrete', {'name': 'Group Type'}),
    ('plotnine_scale_color_distiller', {'type': 'div', 'palette': 'Spectral'}),
    ('plotnine_scale_size_discrete', {'range': [2, 12]}),
    ('modif_scale_x_continuous', {'name': 'Adjusted X Axis', 'limits': [0, 10]}),
    ('plotnine_scale_x_datetime', {'name': 'Timeline'}),
    ('plotnine_scale_x_discrete', {'name': 'Category X', 'labels': ['Alpha', 'Beta', 'Gamma']}),
    ('plotnine_scale_x_log10', {'name': 'Log Scale X'}),
    ('plotnine_scale_x_reverse', {'name': 'Reverse X'}),
    ('modif_scale_y_continuous', {'name': 'Adjusted Y Axis', 'breaks': [0, 25, 50, 75, 100]}),
    ('plotnine_scale_y_datetime', {'name': 'Timeline Vertical'}),
    ('plotnine_scale_y_discrete', {'name': 'Category Y'}),
    ('plotnine_scale_y_log10', {'name': 'Logarithmic Y Axis'}),
    ('plotnine_scale_y_reverse', {'name': 'Reverse Y'}),
    ('modif_theme_bw', {'base_size': 11}),
    ('modif_theme_classic', {'base_size': 11}),
    ('modif_theme_dark', {'base_size': 11}),
    ('step_theme_dashboard', {'base_size': 16}),
    ('modif_theme_gray', {'base_size': 11}),
    ('modif_theme_light', {'base_size': 11}),
    ('modif_theme_linedraw', {'base_size': 11}),
    ('modif_theme_minimal', {'base_size': 11}),
    ('step_theme_publication', {'base_size': 10}),
    ('modif_theme_void', {'base_size': 11}),
]


def with_extra_parameters(name, params):
    recipe = generated_recipe(name)
    layers = recipe["analysis_groups"]["g"]["plots"]["p"]["layers"]
    layer = next(layer for layer in layers if layer["name"] == name)
    layer["params"] = {**(layer.get("params") or {}), **params}
    return recipe


@pytest.mark.parametrize("name, params", EXTRA_PARAMETERS, ids=[f"{n}-{'-'.join(p)}" for n, p in EXTRA_PARAMETERS])
def test_the_example_with_more_parameters_passes_the_recipe_check_and_draws(name, params):
    from utils.recipe_check import check_recipe
    recipe = with_extra_parameters(name, params)
    assert [f"[{e.code}] {e.message}" for e in check_recipe(recipe, "run", file_stem="generated", catalogs=_catalogs()).errors] == []
    layers = recipe["analysis_groups"]["g"]["plots"]["p"]["layers"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": {"from": "d", "mapping": recipe_of(name)["plots"]["p"]["mapping"], "layers": layers}}}, "p"))
    plt.close(figure)
