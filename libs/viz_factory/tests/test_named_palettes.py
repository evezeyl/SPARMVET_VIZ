"""A named palette of a plot is applied, and a figure with more groups than colours says so (items 575 and 576).

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py (VizFactory._apply_palette), libs/viz_factory/src/viz_factory/false_plot.py (groups_without_a_colour)
# @end_deps

plotnine takes every ColorBrewer name as a sequential one unless it is told the kind, so Set1 and its family were "not found" and the figure had the
standard colours. Each case reads the colours of the drawn bars.
"""
import datetime as dt

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib.colors import to_hex
from mizani.palettes import brewer_pal
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.viz_factory import VizFactory

QUALITATIVE = ["Accent", "Dark2", "Paired", "Pastel1", "Pastel2", "Set1", "Set2", "Set3"]
DIVERGING = ["BrBG", "PiYG", "PRGn", "PuOr", "RdBu", "RdGy", "RdYlBu", "RdYlGn", "Spectral"]


def table(groups):
    return pl.DataFrame({"g": [f"g{i:02d}" for i in range(groups)], "y": [1.0] * groups})


def draw(df, spec, registry=None):
    plot = VizFactory(palette_registry=registry).render(df, {"plots": {"p": spec}}, "p")
    figure = draw_checked(plot, "p")
    colours = [to_hex(colour) for collection in figure.axes[0].collections for colour in collection.get_facecolor()]
    return colours, [warning.problem for warning in plot_warnings(plot)]


def bars(**more):
    return {"mapping": {"x": "g", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar"}], **more}


@pytest.mark.parametrize("name,kind", [(n, "qual") for n in QUALITATIVE] + [(n, "div") for n in DIVERGING] + [("Blues", "seq"), ("YlGnBu", "seq")])
def test_every_colorbrewer_name_gives_its_own_colours(name, kind):
    colours, warnings = draw(table(3), bars(palette=name))
    assert colours == [colour.lower() for colour in brewer_pal(kind, name)(3)]
    assert warnings == []


@pytest.mark.parametrize("spec,registry,have", [
    (bars(palette="Set1"), None, 9),
    (bars(palette="three"), {"three": ["#111111", "#222222", "#333333"]}, 3),
    (bars(layers=[{"name": "plotnine_geom_bar"}, {"name": "plotnine_scale_fill_brewer", "params": {"type": "qual", "palette": "Set2"}}]), None, 8),
    (bars(layers=[{"name": "plotnine_geom_bar"}, {"name": "plotnine_scale_fill_manual", "params": {"values": ["red", "blue"]}}]), None, 2),
])
def test_more_groups_than_colours_is_said(spec, registry, have):
    colours, warnings = draw(table(12), spec, registry)
    assert colours.count("#7f7f7f") == 12 - have
    assert len(warnings) == 1
    assert "because the list of colours is too short" in warnings[0] and f"({have} colours for 12 groups of the column g)." in warnings[0]


def test_as_many_groups_as_colours_says_nothing_and_missing_values_are_no_group():
    df = pl.DataFrame({"g": [f"g{i}" for i in range(9)] + [None], "y": [1.0] * 10})
    assert draw(df, bars(palette="Set1"))[1] == []
    assert draw(table(12), bars())[1] == [], "the standard colours have no limit"
    assert draw(table(12), bars(palette="viridis"))[1] == []


def test_a_na_value_none_is_said_as_not_visible():
    layers = [{"name": "plotnine_geom_bar"}, {"name": "plotnine_scale_fill_manual", "params": {"values": ["red"], "na_value": "none"}}]
    assert "Not shown, because the list of colours is too short" in draw(table(2), bars(layers=layers))[1][0]


def test_a_scale_setting_that_cannot_be_used_is_still_refused_in_one_form_when_the_plot_is_drawn():
    layers = [{"name": "plotnine_geom_bar"}, {"name": "modif_scale_fill_hue", "params": {"h": "[0, 360]"}}]
    with pytest.raises(VisualizationError, match="modif_scale_fill_hue"):
        draw(table(3), bars(layers=layers))


@pytest.mark.parametrize("name,registry", [("Set1", None), ("Blues", None), ("mine", {"mine": ["#111111"]})])
def test_a_palette_of_groups_on_numbers_is_refused_and_the_remedies_draw(name, registry):
    mapping = {"x": "g", "y": "y", "fill": "y"}
    spec = {"mapping": mapping, "layers": [{"name": "plotnine_geom_col"}], "palette": name}
    with pytest.raises(VisualizationError, match="colours separate groups, and the column 'y' holds numbers"):
        draw(table(3), spec, registry)
    draw(table(3), {**spec, "palette": "viridis"})
    distiller = {"name": "plotnine_scale_fill_distiller", "params": {"palette": "Blues"}}
    draw(table(3), {"mapping": mapping, "layers": [{"name": "plotnine_geom_col"}, distiller]})


@pytest.mark.parametrize("name", ["Set1", "viridis"])
def test_a_palette_on_dates_is_refused_and_without_it_the_plot_draws(name):
    df = table(3).with_columns(d=pl.Series([dt.date(2020, 1, day) for day in (1, 2, 3)]))
    spec = {"mapping": {"x": "g", "y": "y", "color": "d"}, "layers": [{"name": "plotnine_geom_point"}]}
    with pytest.raises(VisualizationError, match="dates, times or durations"):
        draw(df, {**spec, "palette": name})
    draw(df, spec)


@pytest.mark.parametrize("name,registry", [("Set1", None), ("Blues", None), ("mine", {"mine": ["#111111"]})])
def test_a_palette_of_plot_defaults_is_left_off_a_column_it_cannot_colour_and_that_is_said(name, registry):
    df = table(3).with_columns(d=pl.Series([dt.date(2020, 1, day) for day in (1, 2, 3)]))
    for column, what in (("y", "holds numbers"), ("d", "dates, times or durations")):
        mapping = {"x": "g", "y": "y", "color": column}
        recipe = {"plot_defaults": {"palette": name}, "plots": {"p": {"mapping": mapping, "layers": [{"name": "plotnine_geom_point"}]}}}
        plot = VizFactory(palette_registry=registry).render(df, recipe, "p")
        drawn = draw_checked(plot, "p")
        plain = draw_checked(VizFactory().render(df, {"plots": {"p": recipe["plots"]["p"]}}, "p"), "p")
        assert drawn.axes[0].collections[0].get_facecolor().tolist() == plain.axes[0].collections[0].get_facecolor().tolist()
        said = [warning.problem for warning in plot_warnings(plot)]
        assert len(said) == 1 and what in said[0] and "plot_defaults is left off" in said[0], said


def test_a_palette_of_plot_defaults_still_colours_the_look_it_fits():
    mapping = {"x": "g", "y": "y", "fill": "g", "color": "y"}
    recipe = {"plot_defaults": {"palette": "Set1"}, "plots": {"p": {"mapping": mapping, "layers": [{"name": "plotnine_geom_col"}]}}}
    plot = VizFactory().render(table(3), recipe, "p")
    bars_drawn = draw_checked(plot, "p").axes[0].collections[0]
    assert [to_hex(c) for c in bars_drawn.get_facecolor()] == [c.lower() for c in brewer_pal("qual", "Set1")(3)]
    assert len(plot_warnings(plot)) == 1
