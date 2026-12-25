"""The settings written for the guide of one aesthetic are all in the legend (D-0050), read from the drawn figure.

plotnine keeps one guide per aesthetic and a new one replaces it, so a second setting used to drop the first. The settings are
merged, whatever their order; a setting the kind of guide does not have is left out with a warning.

# @deps
# consumes: libs/viz_factory/src/viz_factory/guides/core.py
# @end_deps
"""
import matplotlib
import pytest

matplotlib.use("Agg")

from matplotlib.offsetbox import AnchoredOffsetbox
from matplotlib.text import Text
from matplotlib import pyplot as plt
from test_no_layer_lost import COL, TABLE, built, figure_of, layer, texts
from utils.errors import VisualizationError
from viz_factory.checked_plot import plot_warnings
from viz_factory.viz_factory import draw_checked

FOUR = TABLE  # columns g (3 values), h (u, v), v (number)


def title(value="QTITLE", mapping="fill"):
    return layer("step_guide_title", mapping=mapping, title=value)


def reverse(value=True):
    return layer("step_guide_reverse", mapping="fill", reverse=value)


def columns(n=2):
    return layer("step_guide_ncol", mapping="fill", ncol=n)


def rows(n=1):
    return layer("step_guide_nrow", mapping="fill", nrow=n)


def legend(**params):
    return layer("modif_guide_legend", mapping="fill", **params)


def colorbar(**params):
    return layer("modif_guide_colorbar", mapping="fill", **params)


def position_of(figure, text):
    figure.canvas.draw()
    found = [t for t in figure.findobj(Text) if t.get_visible() and t.get_text() == text]
    assert found, f"{text!r} is not in the figure: {sorted(texts(figure))}"
    box = found[0].get_window_extent()
    return box.x0, box.y0


def state(figure):
    """(title shown, u above or left of v, u and v side by side)."""
    u, v = position_of(figure, "u"), position_of(figure, "v")
    side_by_side = abs(u[1] - v[1]) < 2
    u_first = u[0] < v[0] if side_by_side else u[1] > v[1]
    return "QTITLE" in texts(figure), u_first, side_by_side


def test_the_probe_reads_the_plain_legend_and_each_setting():
    assert state(figure_of(COL)) == (False, True, False)
    assert state(figure_of(COL, title())) == (True, True, False)
    assert state(figure_of(COL, reverse())) == (False, False, False)
    assert state(figure_of(COL, columns())) == (False, True, True)


@pytest.mark.parametrize("layers, expected", [
    ((title(), reverse()), (True, False, False)),
    ((reverse(), title()), (True, False, False)),
    ((columns(), title()), (True, True, True)),
    ((title(), columns()), (True, True, True)),
    ((rows(), title()), (True, True, True)),
    ((reverse(), columns(), title()), (True, False, True)),
    ((legend(title="QTITLE"), reverse()), (True, False, False)),
    ((reverse(), legend(title="QTITLE")), (True, False, False)),
    ((layer("modif_guides", fill="legend"), title()), (True, True, False)),
    ((title(), layer("modif_guides", fill="legend")), (True, True, False)),
    ((layer("plotnine_guides", fill="legend"), title()), (True, True, False)),
    ((title(), layer("plotnine_guides", fill="legend")), (True, True, False)),
])
def test_settings_of_one_aesthetic_are_merged(layers, expected):
    assert state(figure_of(COL, *layers)) == expected


def test_a_later_value_of_the_same_setting_wins():
    assert state(figure_of(COL, reverse(True), title(), reverse(False))) == (True, True, False)
    assert "SECOND" in texts(figure_of(COL, title("FIRST"), title("SECOND")))


def test_colour_and_color_are_one_aesthetic():
    mapping = {"x": "g", "y": "v", "color": "h"}
    point = layer("plotnine_geom_point")
    found = figure_of(point, layer("step_guide_title", mapping="colour", title="QTITLE"),
                      layer("step_guide_reverse", mapping="color", reverse=True), mapping=mapping)
    assert state(found) == (True, False, False)


def test_a_setting_of_the_default_layers_is_merged_with_one_of_the_plot():
    figure = figure_of(COL, title(), defaults=[reverse()])
    assert state(figure) == (True, False, False)


# ---- a colour bar ----

NUMBER = {"x": "g", "y": "v", "fill": "v"}


def bar_of(figure):
    figure.canvas.draw()
    return {type(a).__name__ for box in figure.findobj(AnchoredOffsetbox) for a in box.findobj()}


@pytest.mark.parametrize("layers", [
    (colorbar(), title()),
    (title(), colorbar()),
    (colorbar(title="QTITLE"), reverse()),
    (layer("modif_guides", fill="colorbar"), title()),
    (title(), layer("modif_guides", fill="colorbar")),
    (title(), layer("plotnine_guides", fill="colorbar")),
])
def test_a_colour_bar_keeps_its_kind_and_takes_the_setting(layers):
    figure = figure_of(COL, *layers, mapping=NUMBER)
    assert "QTITLE" in texts(figure)
    plain = figure_of(COL, colorbar(title="QTITLE"), mapping=NUMBER)
    listed = figure_of(COL, legend(title="QTITLE"), mapping=NUMBER)
    assert len(texts(plain)) != len(texts(listed)) or bar_of(plain) != bar_of(listed), "the probe cannot tell a bar from keys"
    assert bar_of(figure) == bar_of(plain)


@pytest.mark.parametrize("layers", [(colorbar(), columns()), (columns(), colorbar()), (rows(), layer("modif_guides", fill="colorbar"))])
def test_rows_or_columns_on_a_colour_bar_are_left_out_with_a_warning(layers):
    plot = built(COL, *layers, mapping=NUMBER)
    figure = draw_checked(plot)
    plt.close(figure)
    said = [w.problem for w in plot_warnings(plot)]
    assert len(said) == 1 and ("ncol" in said[0] or "nrow" in said[0]) and "colour bar" in said[0]



@pytest.mark.parametrize("value", ["colorbarr", "guide_colourbarr", True])
def test_an_unknown_guide_name_in_modif_guides_is_refused_with_the_names(value):
    with pytest.raises(VisualizationError) as error:
        draw_checked(built(COL, layer("modif_guides", fill=value)))
    assert "legend, colorbar, colourbar, none" in str(error.value)


@pytest.mark.parametrize("layers, expected", [
    ((title(), layer("plotnine_guides", fill="legend", color="none")), (True, True, False)),
    ((reverse(), layer("plotnine_guides", fill="legend", color=False)), (False, False, False)),
    ((columns(), layer("plotnine_guides", fill="legend", shape="none")), (False, True, True)),
    ((layer("plotnine_guides", fill="none"), layer("plotnine_guides", fill="legend"), title()), (True, True, False)),
])
def test_a_guides_layer_that_names_a_kind_and_hides_another_keeps_the_settings(layers, expected):
    assert state(figure_of(COL, *layers)) == expected
