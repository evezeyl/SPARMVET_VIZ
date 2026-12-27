"""`colour:` and `color:` in the mapping of a plot give the same figure and the same words (a layer cannot write a mapping of its own).

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py, libs/utils/src/utils/component_names.py
# @end_deps
"""
import warnings

import polars as pl
import pytest
from utils.errors import VisualizationError
from viz_factory.viz_factory import VizFactory, draw_checked

NINE = {"g": list("aaabbbccc"), "y": [1.0, 2.0, 4.0] * 3, "c": ["red"] * 3 + ["blue"] * 3 + [None] * 3}
SHORT = {"x": [1.0, 2, 3], "y": [1.0, 2, 3], "s": ["a", "b", "c"]}


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


def refusal(table, mapping, layers):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": [dict(one, params=dict(one["params"])) for one in layers]}}}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with pytest.raises(VisualizationError) as raised:
            draw_checked(VizFactory().render(pl.DataFrame(table, strict=False).lazy(), recipe, "p"))
    return str(raised.value).split("Fix: ")[0], str(raised.value)


@pytest.mark.parametrize("geom", ["geom_col", "geom_boxplot"])
def test_an_empty_cell_under_an_identity_scale_of_the_plot_mapping(geom):
    said = {}
    for spelled in ("color", "colour"):
        _, said[spelled] = refusal(NINE, {"x": "g", "y": "y", spelled: "c"}, [layer(geom), layer(f"scale_{spelled}_identity")])
        assert "has no value in 3 of 9 rows" in said[spelled] and "take color out of the mapping" in said[spelled], said[spelled]
    assert said["colour"].replace("colour_identity", "color_identity") == said["color"]


@pytest.mark.parametrize("spelled", ["color", "colour"])
def test_the_figure_keeps_one_name_for_the_look(spelled):
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y", spelled: "s"}, "layers": [layer("geom_point")]}}}
    plot = VizFactory().render(pl.DataFrame(SHORT).lazy(), recipe, "p")
    assert plot._sparmvet.mapping == {"x": "x", "y": "y", "color": "s"}
