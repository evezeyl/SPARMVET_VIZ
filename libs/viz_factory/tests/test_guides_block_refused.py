"""The `guides:` block of a plot: a name or text it does not know is refused with the possible names, not ignored (D-0050).

# @deps
# consumes: libs/viz_factory/src/viz_factory/plot_config_resolver.py
# @end_deps
"""
import matplotlib
import pytest

matplotlib.use("Agg")

from test_no_layer_lost import COL, TABLE, texts
from matplotlib import pyplot as plt
from utils.errors import VisualizationError
from viz_factory.viz_factory import VizFactory, draw_checked


def drawn(guides_block, defaults=None):
    spec = {"from": "d", "mapping": {"x": "g", "y": "v", "fill": "h"}, "layers": [COL]}
    if guides_block is not None:
        spec["guides"] = guides_block
    recipe = {"plots": {"p": spec}, "plot_defaults": defaults or {}}
    figure = draw_checked(VizFactory().render(TABLE, recipe, "p"))
    figure.canvas.draw()
    plt.close(figure)
    return figure


@pytest.mark.parametrize("block, said", [
    ({"fill": {"name": "guide_colourbarr"}}, "guide_colourbarr"),
    ({"fill": {"name": "guide_legendd", "title": "QTITLE"}}, "guide_legendd"),
    ({"fill": "colorbar"}, "colorbar"),
    ({"fill": "off"}, "off"),
    ({"fill": True}, "True"),
    ("none", "none"),
    (False, "False"),
])
def test_an_unknown_name_or_text_is_refused_with_the_possible_names(block, said):
    with pytest.raises(VisualizationError) as error:
        drawn(block)
    message = f"{error.value} {getattr(error.value, 'tip', '')}"
    assert said in message
    for name in ("guide_legend", "guide_colorbar", "none"):
        assert name in message


def test_the_known_forms_still_work():
    assert "QTITLE" in texts(drawn({"fill": {"name": "guide_legend", "title": "QTITLE"}}))
    assert "QTITLE" in texts(drawn({"fill": {"title": "QTITLE"}}))
    assert "u" not in texts(drawn({"fill": "none"}))
    assert "u" not in texts(drawn({"fill": False}))
    assert "u" in texts(drawn({}))
    assert "u" in texts(drawn(None))
