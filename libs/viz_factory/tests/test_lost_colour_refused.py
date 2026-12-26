"""A column written as the colour or the fill of a plot that no layer would show is refused (item 559).

The judge reads the built layers, not a list of names in the recipe: the values of the colour before the statistic, and what
is left of them after it. A right figure must never be refused, so those cases are tested beside the wrong ones.
"""
import contextlib
import io
import warnings

import matplotlib
import polars as pl
import pytest
from matplotlib import pyplot as plt

from viz_factory.viz_factory import VizFactory, draw_checked

matplotlib.use("Agg")

DATA = pl.DataFrame({
    "g": ["a", "b", "c"] * 4,
    "v": [float(n) for n in range(12)],
    "num": [1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2],     # two values in every group of g
    "one": [1, 2, 3] * 4,                            # one value in every group of g
    "some": [1, 2, 3, 1, 2, 4, 1, 2, 5, 1, 2, 6],    # one value in a and b, several in c
    "txt": ["p", "q"] * 6,                           # two texts in every group of g
})


def draw(mapping, *layers):
    spec = {"plots": {"p": {"from": "d", "mapping": mapping,
                            "layers": [{"name": f"plotnine_{name}", "params": params} for name, params in layers]}}}
    with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(DATA, spec, "p"))
    plt.close(figure)


def refused(mapping, *layers) -> str:
    with pytest.raises(Exception) as refusal:
        draw(mapping, *layers)
    return str(refusal.value)


@pytest.mark.parametrize("role", ["color", "fill"])
@pytest.mark.parametrize("geom", ["geom_bar", "geom_boxplot", "geom_violin"])
def test_a_shape_that_loses_the_colour_is_refused_and_the_column_is_named(geom, role):
    mapping = {"x": "g", role: "num"} | ({} if geom == "geom_bar" else {"y": "v"})
    assert "'num'" in refused(mapping, (geom, {}))


@pytest.mark.parametrize("stat", ["stat_ecdf", "stat_ellipse", "stat_summary", "stat_summary_bin", "geom_smooth"])
def test_a_statistic_that_loses_the_colour_is_refused(stat):
    mapping = {"x": "v", "color": "num"} | ({} if stat == "stat_ecdf" else {"y": "some"})
    if stat.startswith("stat_summary"):
        mapping = {"x": "g", "y": "v", "color": "num"}
    seed = {"random_state": 0} if stat == "stat_summary" else {}
    assert "'num'" in refused(mapping, (stat, seed))


def test_a_text_column_lost_because_group_is_written_is_refused():
    message = refused({"x": "g", "y": "v", "fill": "txt", "group": "g"}, ("geom_boxplot", {}))
    assert "'txt'" in message and "group" in message


def test_boxes_of_which_some_would_be_drawn_like_a_missing_value_are_refused_even_beside_coloured_points():
    assert "'some'" in refused({"x": "g", "y": "v", "color": "some"}, ("geom_boxplot", {}), ("geom_point", {}))


@pytest.mark.parametrize("geom, role, other", [("geom_line", "fill", "color"), ("geom_errorbar", "fill", "color"),
                                               ("geom_raster", "color", "fill")])
def test_a_shape_that_has_no_such_colour_is_refused_and_the_other_name_is_given(geom, role, other):
    column = "v" if geom == "geom_raster" else "g"   # a raster has no place for the fill of a text
    mapping = {"x": "v", role: column} | ({"ymin": "v", "ymax": "v"} if geom == "geom_errorbar" else {"y": "v"})   # an error bar takes no y
    assert f"write {other}" in refused(mapping, (geom, {}))


@pytest.mark.parametrize("mapping, layers", [
    ({"x": "v", "y": "v", "color": "g"}, [("geom_raster", {})]),   # a raster has no place for the fill of a text
    ({"x": "v", "y": "v", "fill": "v"}, [("geom_area", {"fill": "red"}), ("geom_line", {})]),   # the area would take the colour, and it varies
], ids=repr)
def test_the_other_name_is_not_given_where_it_would_not_draw(mapping, layers):
    message = refused(mapping, *layers)
    assert "in the place of" not in message and "out of the mapping" in message, message


def test_the_fill_of_a_trend_line_without_a_band_is_refused():
    assert "write color" in refused({"x": "v", "y": "v", "fill": "txt"}, ("geom_smooth", {"method": "lm", "se": False}))
    draw({"x": "v", "y": "v", "fill": "txt"}, ("geom_smooth", {"method": "lm"}))


@pytest.mark.parametrize("geom, role", [("geom_bin_2d", "fill"), ("geom_pointdensity", "color")])
def test_a_colour_replaced_by_what_the_layer_counts_is_refused(geom, role):
    assert "'one'" in refused({"x": "v", "y": "v", role: "one"}, (geom, {}))


@pytest.mark.parametrize("mapping, layers", [
    # one value in every shape: the colour is drawn
    ({"x": "g", "y": "v", "fill": "one"}, [("geom_boxplot", {})]),
    ({"x": "g", "color": "one"}, [("geom_bar", {})]),
    ({"x": "g", "fill": "txt"}, [("geom_bar", {})]),
    # points show the colour; one trend line over all of them has none
    ({"x": "v", "y": "v", "color": "num"}, [("geom_point", {}), ("geom_smooth", {"method": "lm"})]),
    ({"x": "g", "y": "v", "color": "num"}, [("geom_boxplot", {}), ("geom_point", {})]),
    # the bars show the fill; the error bars have none
    ({"x": "g", "y": "v", "ymin": "v", "ymax": "v", "fill": "one"}, [("geom_col", {}), ("geom_errorbar", {})]),
    # a fixed colour written on the layer on purpose
    ({"x": "g", "y": "v", "color": "num"}, [("geom_boxplot", {"color": "red"})]),
    ({"x": "g", "y": "v", "color": "num"}, [("geom_point", {}), ("geom_hline", {"yintercept": 3})]),
])
def test_a_right_figure_is_drawn(mapping, layers):
    draw(mapping, *layers)
