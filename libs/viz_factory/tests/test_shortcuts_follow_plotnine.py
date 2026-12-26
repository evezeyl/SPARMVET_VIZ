"""A guide shortcut keeps the kind of guide plotnine alone would draw, and a setting that kind lacks is left out with a warning.

A later `labs` that writes only one key keeps the others, as plotnine does, also between plot_defaults and the plot.

# @deps
# consumes: libs/viz_factory/src/viz_factory/guides/core.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py
# doc: .claude/design/plot_config_cascade.md (3.2)
# @end_deps
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.collections import QuadMesh
from matplotlib.offsetbox import AnchoredOffsetbox
from test_no_layer_lost import COL, built, figure_of, layer, texts
from utils.errors import VisualizationError
from viz_factory.checked_plot import plot_warnings
from viz_factory.viz_factory import VizFactory, draw_checked

DATA = pl.DataFrame({"g": ["a", "b", "c", "d", "e"], "h": ["u", "v", "u", "v", "u"], "v": [1.0, 2.0, 3.0, 4.0, 5.0]})
POINT = layer("plotnine_geom_point")
CONTINUOUS = {"x": "g", "y": "v", "color": "v"}
DISCRETE = {"x": "g", "y": "v", "color": "h"}

SHORTCUTS = {
    "title": layer("step_guide_title", mapping="color", title="QTITLE"),
    "nrow": layer("step_guide_nrow", mapping="color", nrow=2),
    "ncol": layer("step_guide_ncol", mapping="color", ncol=2),
    "direction": layer("step_guide_direction", mapping="color", direction="horizontal"),
    "reverse": layer("step_guide_reverse", mapping="color", reverse=True),
}
NOT_OF_A_BAR = {"nrow", "ncol"}


def drawn(*layers, mapping, defaults=None):
    plot = built(*layers, df=DATA, mapping=mapping, defaults=defaults)
    figure = draw_checked(plot)
    figure.canvas.draw()
    plt.close(figure)
    return figure, [w.problem for w in plot_warnings(plot)]


def is_bar(figure) -> bool:
    return any(box.findobj(QuadMesh) for box in figure.findobj(AnchoredOffsetbox))


def test_the_probe_tells_a_colour_bar_from_keys():
    assert is_bar(drawn(POINT, mapping=CONTINUOUS)[0])
    assert not is_bar(drawn(POINT, mapping=DISCRETE)[0])


@pytest.mark.parametrize("setting", sorted(SHORTCUTS))
def test_a_shortcut_on_a_continuous_colour_keeps_the_colour_bar(setting):
    figure, warnings = drawn(POINT, SHORTCUTS[setting], mapping=CONTINUOUS)
    assert is_bar(figure)
    left_out = [w for w in warnings if "colour bar" in w]
    if setting in NOT_OF_A_BAR:
        assert left_out == [f"Plot 'p': the guide of color is a colour bar, which has no setting {setting}: {setting} is not used, "
                            "and the guide stays a colour bar."]
    else:
        assert left_out == []


@pytest.mark.parametrize("setting", sorted(SHORTCUTS))
def test_a_shortcut_on_a_discrete_colour_keeps_the_keys_and_takes_the_setting(setting):
    figure, warnings = drawn(POINT, SHORTCUTS[setting], mapping=DISCRETE)
    assert not is_bar(figure) and not [w for w in warnings if "not used" in w]


def test_a_written_colour_bar_leaves_out_what_it_lacks_and_keeps_the_rest():
    figure, warnings = drawn(POINT, layer("modif_guide_colorbar", mapping="color"), SHORTCUTS["nrow"], SHORTCUTS["title"],
                             mapping=CONTINUOUS)
    assert is_bar(figure) and "QTITLE" in texts(figure)
    assert len([w for w in warnings if "nrow is not used" in w]) == 1


def test_written_keys_for_a_continuous_colour_are_kept():
    figure, warnings = drawn(POINT, layer("modif_guide_legend", mapping="color"), SHORTCUTS["ncol"], mapping=CONTINUOUS)
    assert not is_bar(figure) and not [w for w in warnings if "not used" in w]


@pytest.mark.parametrize("name", ["step_guide_label", "guide_label"])
def test_the_removed_component_is_refused_and_says_what_to_write(name):
    with pytest.raises(VisualizationError) as refused:
        draw_checked(built(COL, layer(name, mapping="fill", labels=["A", "B"])))
    told = str(refused.value)
    assert f"'{name}' was removed" in told and "`labels` on the scale" in told


def test_a_later_labs_that_writes_only_x_keeps_the_title():
    figure = figure_of(COL, layer("plotnine_labs", title="QTITLE"), layer("plotnine_labs", x="QX"))
    assert {"QTITLE", "QX"} <= texts(figure)


def test_the_labs_of_the_plot_keeps_the_keys_of_the_default_labs_it_does_not_write():
    figure = figure_of(COL, layer("plotnine_labs", x="QX"), defaults=[layer("plotnine_labs", title="QTITLE", x="DEFAULTX")])
    assert {"QTITLE", "QX"} <= texts(figure) and "DEFAULTX" not in texts(figure)


def test_a_facet_setting_does_not_cancel_facet_by():
    recipe = {"plots": {"p": {"from": "d", "mapping": {"x": "g", "y": "v"}, "facet_by": "h",
                              "layers": [COL, layer("step_facet_scales", scales="free")]}}}
    figure = draw_checked(VizFactory().render(DATA, recipe, "p"))
    plt.close(figure)
    assert len(figure.axes) == 2
    assert {"u", "v"} <= texts(figure)
