"""Every layer a recipe writes is in the figure (D-0050), read from the drawn figure: its texts, tick labels, colours and lines.

Inside one list of layers only a complete theme, a coord, a facet and a scale of one aesthetic replace an earlier one; every other
layer is applied in the written order. The same holds across the tiers of the cascade (plot_defaults, the computed axis text,
the plot). The app's own axis text never beats what the recipe writes.

# @deps
# consumes: libs/viz_factory/src/viz_factory/plot_config_resolver.py, libs/viz_factory/src/viz_factory/viz_factory.py
# doc: .claude/design/plot_config_cascade.md (3.2, 6.1)
# @end_deps
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.colors import to_hex
from matplotlib.text import Text
from utils.component_names import is_family
from utils.errors import VisualizationError
from viz_factory.plot_config_resolver import _THEMES_WITHOUT_AXIS_TEXT, is_partial_theme
from viz_factory.registry import PLOT_COMPONENTS
from viz_factory.viz_factory import VizFactory, draw_checked

TABLE = pl.DataFrame({"g": ["a", "b", "c", "a", "b"], "h": ["u", "v", "u", "v", "u"], "v": [1.0, 2.0, 3.0, 4.0, 5.0]})
LONG = pl.DataFrame({"g": ["a long category name", "another long name", "third long label"], "v": [1.0, 2.0, 3.0], "h": ["u", "v", "u"]})
LONG_Y = pl.DataFrame({"g": ["a long category name", "another long name", "third long label"],
                       "v": ["category number one", "category number two", "category number three"], "h": ["u", "v", "u"]})
RED = "#ff0000"


def layer(name, **params):
    return {"name": name, "params": params} if params else {"name": name}


COL = layer("plotnine_geom_col")


def text(target, **params):
    return layer("modif_element_text", target=target, **params)


def blank(target):
    return layer("modif_element_blank", target=target)


def custom(**elements):
    return layer("step_theme_custom", **{key: {"name": name, "params": params} for key, (name, params) in elements.items()})


def built(*layers, df=TABLE, defaults=None, mapping=None):
    spec = {"from": "d", "mapping": mapping or {"x": "g", "y": "v", "fill": "h"}, "layers": [dict(l) for l in layers]}
    recipe = {"plots": {"p": spec}, "plot_defaults": {"layers": [dict(l) for l in defaults]} if defaults else {}}
    return VizFactory().render(df, recipe, "p")


def figure_of(*layers, **kwargs):
    figure = draw_checked(built(*layers, **kwargs))
    figure.canvas.draw()
    plt.close(figure)
    return figure


def texts(figure):
    return {t.get_text() for t in figure.findobj(Text) if t.get_visible() and t.get_text()}


def ticks(figure, axis="x"):
    ax = figure.axes[0]
    labels = ax.get_xticklabels() if axis == "x" else ax.get_yticklabels()
    return [t for t in labels if t.get_visible() and t.get_text()]


def looks(figure, axis="x"):
    """(colour, size, rotation) of the first tick label."""
    first = ticks(figure, axis)[0]
    return to_hex(first.get_color()), first.get_fontsize(), first.get_rotation()


# ---- inside one list: every layer that is not a theme, coord, facet or scale accumulates ----

def test_two_labs_layers_give_both_titles():
    found = texts(figure_of(COL, layer("plotnine_labs", x="QX"), layer("plotnine_labs", y="RY")))
    assert {"QX", "RY"} <= found


def test_two_annotations_are_both_drawn():
    one = layer("plotnine_annotate", geom="text", x=1, y=3, label="Qfirst")
    two = layer("plotnine_annotate", geom="text", x=2, y=3, label="Rsecond")
    assert {"Qfirst", "Rsecond"} <= texts(figure_of(COL, one, two))


def test_two_element_text_layers_of_one_target_are_combined():
    colour, size, _ = looks(figure_of(COL, text("axis_text_x", size=20), text("axis_text_x", colour=RED)))
    assert (colour, size) == (RED, 20)


def test_each_position_layer_sets_the_geom_before_it():
    plot = built(layer("plotnine_geom_col", alpha=0.5), layer("modif_position_dodge"), layer("plotnine_geom_col", width=0.3),
                 layer("modif_position_dodge"))
    assert [type(l.position).__name__ for l in plot.layers] == ["position_dodge", "position_dodge"]


def test_two_guide_layers_of_two_aesthetics_give_both_legend_titles():
    mapping = {"x": "g", "y": "v", "fill": "h", "color": "g"}
    found = texts(figure_of(COL, layer("modif_guide_legend", mapping="fill", title="FFF"),
                            layer("modif_guide_legend", mapping="color", title="CCC"), mapping=mapping))
    assert {"FFF", "CCC"} <= found


def test_two_blank_layers_remove_both_targets():
    figure = figure_of(COL, blank("axis_text_x"), blank("axis_text_y"))
    assert not ticks(figure, "x") and not ticks(figure, "y")


def test_two_line_layers_are_both_drawn():
    figure = figure_of(COL, layer("modif_element_line", target="panel_grid_major_y", colour=RED),
                       layer("modif_element_line", target="axis_line_x", colour="#0000ff"))
    colours = {to_hex(a.get_color()) for a in figure.axes[0].get_ygridlines() if a.get_visible()}
    assert colours == {RED} and to_hex(figure.axes[0].spines["bottom"].get_edgecolor()) == "#0000ff"


# ---- the written order: text, blank, parent targets, theme settings ----

def test_a_later_blank_removes_an_earlier_text_of_the_same_target():
    assert not ticks(figure_of(COL, text("axis_text_x", colour=RED, size=20), blank("axis_text_x")))


def test_a_later_text_comes_back_after_a_blank():
    colour, size, _ = looks(figure_of(COL, blank("axis_text_x"), text("axis_text_x", colour=RED, size=20)))
    assert (colour, size) == (RED, 20)


def test_a_later_blank_of_the_parent_target_removes_an_earlier_text():
    figure = figure_of(COL, text("axis_text_x", size=20), blank("axis_text"))
    assert not ticks(figure, "x") and not ticks(figure, "y")


def test_a_theme_custom_written_after_an_element_text_wins():
    colour, size, _ = looks(figure_of(COL, text("axis_text_x", size=20),
                                      custom(axis_text_x=("element_text", {"size": 6, "colour": RED}))))
    assert (colour, size) == (RED, 6)


@pytest.mark.parametrize("setting", [
    text("axis_text_x", colour=RED),
    layer("modif_element_line", target="axis_line_x", colour=RED),
    layer("modif_element_rect", target="panel_background", fill=RED),
])
def test_a_setting_written_before_a_complete_theme_is_still_drawn(setting):
    figure = figure_of(COL, setting, layer("modif_theme_bw"))
    ax = figure.axes[0]
    found = {to_hex(ticks(figure)[0].get_color()), to_hex(ax.spines["bottom"].get_edgecolor())}
    found |= {to_hex(p.get_facecolor()) for p in figure.findobj(matplotlib.patches.Patch) if p.get_visible()}
    assert RED in found


# ---- what replaces inside one list stays as it was ----

@pytest.mark.parametrize("first,second,check", [
    (layer("modif_theme_void"), layer("modif_theme_bw"), lambda p: type(p.theme).__name__ == "theme_bw"),
    (layer("plotnine_coord_flip"), layer("plotnine_coord_cartesian"), lambda p: type(p.coordinates).__name__ == "coord_cartesian"),
    (layer("plotnine_facet_wrap", facets="h"), layer("plotnine_facet_null"), lambda p: type(p.facet).__name__ == "facet_null"),
    (layer("plotnine_scale_y_log10"), layer("plotnine_scale_y_continuous"), lambda p: [type(s).__name__ for s in p.scales] == ["scale_y_continuous"]),
])
def test_the_later_theme_coord_facet_and_scale_replace_the_earlier_one(first, second, check):
    assert check(built(COL, first, second))


# ---- between the tiers: the plot and plot_defaults combine as plotnine combines them ----

def test_a_plot_labs_keeps_what_the_default_labs_writes_for_another_key():
    found = texts(figure_of(COL, layer("plotnine_labs", y="RY"), defaults=[layer("plotnine_labs", x="QX", y="DY")]))
    assert {"RY", "QX"} <= found and "DY" not in found


def test_a_plot_blank_removes_a_default_text_of_the_same_target():
    assert not ticks(figure_of(COL, blank("axis_text_x"), defaults=[text("axis_text_x", size=20)]))


def test_a_plot_blank_keeps_a_default_blank_of_another_target():
    figure = figure_of(COL, blank("axis_text_y"), defaults=[blank("axis_text_x")])
    assert not ticks(figure, "x") and not ticks(figure, "y")


# ---- the app's own axis text (computed for long labels) never beats the recipe ----

def test_the_computed_axis_text_is_there_when_the_recipe_writes_nothing():
    assert looks(figure_of(COL, df=LONG))[1:] == (8, 45)


@pytest.mark.parametrize("where", ["plot", "plot_defaults"])
@pytest.mark.parametrize("written,expected", [
    (text("axis_text_x", angle=0, size=20), (20, 0)),
    (custom(axis_text_x=("element_text", {"angle": 0, "size": 20})), (20, 0)),
    (text("axis_text", angle=0, size=20), (20, 0)),
    (custom(axis_text=("element_text", {"angle": 0, "size": 20})), (20, 0)),
])
def test_axis_text_written_by_the_recipe_wins_over_the_computed_one(where, written, expected):
    kwargs = {"defaults": [written]} if where == "plot_defaults" else {}
    layers = (COL,) if where == "plot_defaults" else (COL, written)
    assert looks(figure_of(*layers, df=LONG, **kwargs))[1:] == expected


@pytest.mark.parametrize("written", [custom(text=("element_text", {"size": 20})), layer("modif_theme_bw", base_size=25)])
def test_a_general_text_size_of_the_recipe_is_not_overridden_by_the_computed_size(written):
    size = looks(figure_of(COL, written, df=LONG))[1]
    assert size == looks(figure_of(COL, written, df=LONG, mapping={"x": "g", "y": "v"}))[1] and size >= 16


def test_a_general_text_size_keeps_the_computed_rotation():
    assert looks(figure_of(COL, custom(text=("element_text", {"size": 20})), df=LONG))[2] == 45


def test_a_blank_of_all_axis_text_is_not_undone_by_the_computed_axis_text():
    figure = figure_of(COL, blank("axis_text"), df=LONG_Y)
    assert not ticks(figure, "x") and not ticks(figure, "y")


def test_a_theme_without_axis_text_stays_without():
    assert not ticks(figure_of(COL, layer("modif_theme_void"), df=LONG))


def test_writing_one_axis_leaves_the_computed_text_of_the_other():
    figure = figure_of(COL, text("axis_text_y", angle=30), df=LONG_Y)
    assert looks(figure, "x")[2] == 45 and looks(figure, "y")[2] == 30


def _complete_themes():
    return sorted(n for n in PLOT_COMPONENTS if is_family(n, "theme") and not is_partial_theme(n))


def test_the_list_of_themes_without_axis_text_is_the_truth():
    """A theme that draws no axis text must be listed, or the computed axis text would bring the text back."""
    without = set()
    for name in _complete_themes():
        figure = figure_of(COL, layer(name))
        if not ticks(figure):
            without.add(name)
    assert without == set(_THEMES_WITHOUT_AXIS_TEXT)


def test_the_axis_text_targets_are_all_that_plotnine_has():
    """A side target such as `axis_text_x_bottom` does not exist, so it needs no place in the computed-text rule; a release that adds one fails here."""
    from plotnine.themes.themeable import themeable
    assert sorted(n for n in themeable._registry if n.startswith("axis_text")) == ["axis_text", "axis_text_x", "axis_text_y"]
    with pytest.raises(VisualizationError, match="axis_text_x_bottom"):
        figure_of(COL, text("axis_text_x_bottom", size=20), df=LONG)
