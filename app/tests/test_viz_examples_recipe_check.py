"""The example of every plot component, in a small generated recipe, passes the recipe check and draws (ADR-106 V10, D-0051).

The library test `libs/viz_factory/tests/test_every_yaml_example_renders.py` draws every example. The recipe check needs the catalogues of the app
(`checker_catalogs`), so the checks that use it are here, in the app tests, and the library imports nothing of the app. The parameters that only the
removed hand-written test recipes drew beyond the example are `EXTRA_PARAMETERS` (one list, here).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_viz_examples_recipe_check.py -q
"""
import importlib.util
import warnings
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

import transformer.actions  # noqa: F401  (loads the registry the checker reads)
import viz_factory  # noqa: F401
from app.shared.catalogues import checker_catalogs
from matplotlib import pyplot as plt
from utils.recipe_check import check_recipe
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory, draw_checked

_path = Path(__file__).resolve().parents[2] / "libs" / "viz_factory" / "tests" / "test_every_yaml_example_renders.py"
_spec = importlib.util.spec_from_file_location("viz_examples_library_test", _path)
LIB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LIB)
TABLE, NOT_JUDGED, recipe_of = LIB.TABLE, LIB.NOT_JUDGED, LIB.recipe_of
CATALOGS = checker_catalogs()
DATE_FORMATS = {"Date": "%Y-%m-%d", "Datetime": "%Y-%m-%d %H:%M:%S"}


def generated_recipe(name):
    """The example in a small generated standard recipe (format 1): one table with the columns of TABLE (a duration cannot be written in a
    text file, so that column is left out), one plot that reads it. This is the form a user who copies the example gets."""
    plot = recipe_of(name)["plots"]["p"]
    fields = {column: {"type": str(dtype).split("(")[0]} for column, dtype in TABLE.schema.items() if not str(dtype).startswith("Duration")}
    for definition in fields.values():      # a date column states how its text is written (FD07, item 409): the form TABLE writes to a text file
        if definition["type"] in DATE_FORMATS:
            definition["format"] = DATE_FORMATS[definition["type"]]
    return {"id": "generated", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "generated"},
            "data_schemas": {"d": {"ui_label": "d", "source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": fields,
                                   "tier1": {"steps": []}}},
            "analysis_groups": {"g": {"ui_label": "g", "plots": {"p": {"ui_label": "p", **plot}}}}}


@pytest.mark.parametrize("name", sorted(n for n in COMPONENT_SCHEMAS if n not in NOT_JUDGED))
def test_the_yaml_example_in_a_generated_recipe_passes_the_recipe_check(name):
    result = check_recipe(generated_recipe(name), "run", file_stem="generated", catalogs=CATALOGS)
    assert [f"[{e.code}] {e.path}: {e.message}" for e in result.errors] == []


def test_the_recipe_check_can_refuse_a_generated_recipe():
    recipe = generated_recipe("plotnine_geom_point")
    recipe["analysis_groups"]["g"]["plots"]["p"]["layers"][-1]["name"] = "geom_point"      # the old name, without its prefix
    assert check_recipe(recipe, "run", file_stem="generated", catalogs=CATALOGS).errors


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
    ('plotnine_scale_x_discrete', {'name': 'Category X', 'labels': {'a': 'Alpha', 'b': 'Beta', 'c': 'Gamma'}}),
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
    recipe = with_extra_parameters(name, params)
    assert [f"[{e.code}] {e.message}" for e in check_recipe(recipe, "run", file_stem="generated", catalogs=CATALOGS).errors] == []
    layers = recipe["analysis_groups"]["g"]["plots"]["p"]["layers"]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": {"from": "d", "mapping": recipe_of(name)["plots"]["p"]["mapping"], "layers": layers}}}, "p"))
    plt.close(figure)
