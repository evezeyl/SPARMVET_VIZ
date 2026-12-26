"""`rc` and `fname` of the matplotlib theme are refused, and `format_string` is a number format only (D-0280).

`rc` sets any matplotlib setting, `fname` reads a file as a style file, and `str.format` in `format_string` follows attributes.

# @deps
# consumes: libs/viz_factory/src/viz_factory/registry.py, libs/viz_factory/src/viz_factory/arguments.py
# @end_deps
"""
import matplotlib
import pytest

matplotlib.use("Agg")

from test_no_layer_lost import TABLE, layer, texts
from matplotlib import pyplot as plt
from utils.errors import VisualizationError
from utils.recipe_check import check_recipe
from viz_factory.arguments import argument_catalog
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory, draw_checked

MAPPING = {"x": "g", "y": "v", "label": "v"}


def drawn(*layers):
    spec = {"from": "d", "mapping": MAPPING, "layers": [layer("plotnine_geom_point"), *layers]}
    figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": spec}}, "p"))
    figure.canvas.draw()
    plt.close(figure)
    return figure


def refusal(*layers):
    with pytest.raises(VisualizationError) as error:
        drawn(*layers)
    return str(error.value)


@pytest.mark.parametrize("name, value", [("rc", {"lines.linewidth": 3}), ("fname", "/etc/hostname")])
def test_rc_and_fname_of_the_matplotlib_theme_are_refused_and_not_offered(name, value):
    said = refusal(layer("plotnine_theme_matplotlib", **{name: value}))
    assert name in said and "cannot be written" in said
    assert name not in COMPONENT_SCHEMAS["plotnine_theme_matplotlib"]["params"]
    assert name not in argument_catalog()["plotnine_theme_matplotlib"]


def test_the_matplotlib_theme_itself_still_draws():
    # with a text layer: the mapping ties `v` to label, and a figure of points alone shows no label (it is refused for that)
    drawn(layer("plotnine_geom_text"), layer("plotnine_theme_matplotlib"))
    drawn(layer("plotnine_geom_text"), layer("plotnine_theme_matplotlib", use_defaults=True))


@pytest.mark.parametrize("component", ["plotnine_geom_text", "plotnine_geom_label"])
@pytest.mark.parametrize("text", [
    "{.__class__.__mro__}", "{0.__class__}", "{0[0]}", "{name}", "{1}", "{!r}", "{:{}}", "{:%Y}", "{:s}{0.real}", "{", "{:.1f}{x}",
])
def test_a_format_string_that_is_not_a_number_format_is_refused(component, text):
    said = refusal(layer(component, format_string=text))
    assert "format_string" in said and "number format" in said


@pytest.mark.parametrize("component", ["plotnine_geom_text", "plotnine_geom_label"])
@pytest.mark.parametrize("text, expected", [
    ("{:.1f}", "3.0"), ("n = {:.0f}", "n = 3"), ("{0:.2e}", "3.00e+00"), ("{:+.1f} %", "+3.0 %"), ("{}", "3.0"), ("{:>6,.1f}", "   3.0"),
    ("{{{:g}}}", "{3}"),
])
def test_a_number_format_is_applied(component, text, expected):
    assert expected in texts(drawn(layer(component, format_string=text)))


def test_a_format_string_of_another_type_is_refused():
    assert "format_string" in refusal(layer("plotnine_geom_text", format_string=5))
