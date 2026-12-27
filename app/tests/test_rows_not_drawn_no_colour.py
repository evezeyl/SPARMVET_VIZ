"""A mark that the recipe leaves without a colour, because its row has no value in the colour or fill column, is told as not drawn (D-1886).

# @deps
# consumes: app/shared/plot_rows_line.py, libs/viz_factory/src/viz_factory/rows_not_drawn.py
# doc: .claude/knowledge/decision_ledger.md (D-1886)
# @end_deps
"""
import warnings

import numpy as np
import polars as pl
import pytest
from app.shared.plot_rows_line import plot_lines
from matplotlib import pyplot as plt
from viz_factory import rows_not_drawn as rnd
from viz_factory.viz_factory import VizFactory

T = {"x": [1.0, 2, 3, 4], "y": [1.0, 2, 3, 4], "g": ["a", "b", None, "a"]}
XY = {"x": "x", "y": "y"}
WHY = "and the recipe gives missing values no colour"
ONE = f"1 of 4 rows is not drawn: it has no value in the column g, {WHY}."


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


def blank(look, na="none", kind="discrete"):
    return layer(f"scale_{look}_{'gradient' if kind == 'continuous' else 'discrete'}", na_value=na)


def render(table, mapping, layers):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": [dict(one, params=dict(one["params"])) for one in layers]}}}
    return VizFactory().render(pl.DataFrame(table, strict=False).lazy(), recipe, "p")


def lines(table, mapping, *layers):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return plot_lines(render(table, mapping, layers))


def black_at(table, mapping, layers, at):
    """How many black pixels the drawn figure has around the place `at` of the panel."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = render(table, mapping, [*layers, layer("theme_void")]).draw()
    try:
        figure.canvas.draw()
        image = np.asarray(figure.canvas.buffer_rgba())
        x, y = figure.axes[0].transData.transform(at)
        row, column = int(image.shape[0] - y), int(x)
        return int((image[row - 12:row + 12, column - 12:column + 12, :3].astype(int).sum(axis=2) < 150).sum())
    finally:
        plt.close(figure)


def said(found):
    return [(line.text, line.rows) for line in found]


@pytest.mark.parametrize("na", ["none", "#00000000"])
@pytest.mark.parametrize("look", ["color", "fill"])
def test_a_point_without_a_colour_is_told(na, look):
    # fill alone: the point of the default shape keeps its black outline and is seen
    expected = [(ONE, (2,))] if look == "color" else []
    assert said(lines(T, {**XY, look: "g"}, layer("geom_point"), blank(look, na))) == expected


@pytest.mark.parametrize("layers", [
    [layer("geom_point"), layer("scale_color_discrete")],                                   # grey: seen
    [layer("geom_point"), layer("scale_color_discrete", na_value="red")],
    [layer("geom_point", alpha=0), layer("scale_color_discrete")],                          # made invisible another way
    [layer("geom_point", size=0), layer("scale_color_discrete")],
])
def test_what_stays_drawn(layers):
    assert lines(T, {**XY, "color": "g"}, *layers) == []


def test_no_line_when_no_value_is_missing():
    assert lines({**T, "g": list("abab")}, {**XY, "color": "g"}, layer("geom_point"), blank("color")) == []


def test_colour_and_fill_of_one_point():
    table = {**T, "h": ["p", "q", None, "p"]}
    mapping = {**XY, "color": "g", "fill": "h"}
    (line,) = lines(table, mapping, layer("geom_point"), blank("color"), blank("fill"))
    assert line.rows == (2,) and line.text == f"1 of 4 rows is not drawn: it has no value in the columns g and h, {WHY}."
    assert lines(table, mapping, layer("geom_point"), blank("color")) == []      # the fill is grey
    assert lines({**table, "h": list("pqpp")}, mapping, layer("geom_point"), blank("color")) == []   # the fill is seen


def test_a_row_that_lacks_its_place_too_is_counted_once():
    table = {"x": [1.0, None, 3, 4], "y": [1.0, 2, 3, 4], "g": ["a", None, None, "a"]}
    (line,) = lines(table, {**XY, "color": "g"}, layer("geom_point"), blank("color"))
    assert line.rows == (1, 2)
    assert line.text == f"2 of 4 rows are not drawn: 1 has no value in the column x; 1 has no value in the column g, {WHY}."


def test_a_column_of_numbers_as_colour():
    table = {**T, "n": [1.0, 2, None, 3]}
    (line,) = lines(table, {**XY, "color": "n"}, layer("geom_point"), blank("color", kind="continuous"))
    assert line.rows == (2,) and WHY in line.text


def test_bars_of_the_values_of_the_table():
    mapping = {**XY, "color": "g"}
    assert lines(T, mapping, layer("geom_col"), blank("color")) == []      # only the outline: the bar is filled
    assert said(lines(T, {**XY, "fill": "g"}, layer("geom_col"), blank("fill"))) == [(ONE, (2,))]


def test_bars_that_count_rows_say_the_shapes_and_the_rows():
    table = {"x": list("pqpqp"), "g": ["a", "a", None, None, None]}
    (line,) = lines(table, {"x": "x", "fill": "g"}, layer("geom_bar"), blank("fill"))
    assert line.rows == (2, 3, 4)
    assert line.text == f"2 of the 4 shapes this layer calculates are not drawn (3 of 5 rows): no value in the column g, {WHY}."


def test_a_line_of_a_group_without_a_colour():
    table = {"x": [1.0, 2, 3, 4], "y": [1.0, 2, 3, 4], "g": ["a", "a", None, None]}
    (line,) = lines(table, {**XY, "color": "g"}, layer("geom_line"), blank("color"))
    assert line.rows == (2, 3) and line.text == f"2 of 4 rows are not drawn: they have no value in the column g, {WHY}."


@pytest.mark.parametrize("values", [[1.0, None, 3, 4], [1.0, 2, 3, None]])
def test_a_line_whose_point_touches_a_piece_with_a_colour_is_drawn(values):
    table = {"x": [1.0, 2, 3, 4], "y": [1.0, 2, 3, 4], "n": values}
    assert lines(table, {**XY, "color": "n"}, layer("geom_line"), blank("color", kind="continuous")) == []


def test_a_curve_without_a_colour():
    table = {"x": [1.0, 2, 3, 4, 5, 7], "g": ["a", "a", "a", None, None, None]}
    (line,) = lines(table, {"x": "x", "color": "g"}, layer("geom_density"), blank("color"))
    assert line.rows == (3, 4, 5) and "3 of 6 rows" in line.text and WHY in line.text


def test_two_layers():
    mapping = {**XY, "color": "g"}
    assert said(lines(T, mapping, layer("geom_point"), layer("geom_point", size=3), blank("color"))) == [(ONE, (2,))]
    found = lines(T, mapping, layer("geom_point"), layer("geom_text", label="here", color="black"), blank("color"))
    assert said(found) == [(f"Point (layer 1): {ONE}", (2,))]


def test_the_short_way_does_not_pass_a_transparent_colour():
    recipe = {"plots": {"p": {"mapping": {**XY, "color": "g"}, "layers": [layer("geom_point"), blank("color", "#00000000")]}}}
    plot = VizFactory().render(pl.DataFrame(T).lazy(), recipe, "p")
    assert rnd.nothing_can_be_lost(plot) is False


# plotnine draws a word and a raster tile without a colour in black, so the row is on the figure and no line says otherwise.
NO_PAINT = ["none", "", "#00000000"]


@pytest.mark.parametrize("na", NO_PAINT)
def test_a_word_without_a_colour_is_black_and_not_told(na):
    mapping = {**XY, "color": "g"}
    layers = [layer("geom_text", label="HHHH"), blank("color", na)]
    assert black_at(T, mapping, layers, (3, 3)) > 0
    assert lines(T, mapping, *layers) == []


@pytest.mark.parametrize("na", NO_PAINT)
def test_a_label_without_a_colour_is_black_and_not_told(na):
    mapping = {**XY, "color": "g", "fill": "g"}
    layers = [layer("geom_label", label="HHHH"), blank("color", na), blank("fill", na)]
    assert black_at(T, mapping, layers, (3, 3)) > 0
    assert lines(T, mapping, *layers) == []


@pytest.mark.parametrize("na", ["none", "#00000000"])     # plotnine refuses an empty text for a raster
def test_a_raster_tile_without_a_colour_is_black_and_not_told(na):
    table = {"x": [1.0, 1, 2, 2], "y": [1.0, 2, 1, 2], "n": [1.0, 2, None, 3]}
    mapping = {**XY, "fill": "n"}
    layers = [layer("geom_raster"), blank("fill", na, kind="continuous")]
    assert black_at(table, mapping, layers, (2, 1)) > 0
    assert lines(table, mapping, *layers) == []
