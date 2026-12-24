"""Every value a form offers for a scale draws, and `guide: none` hides the legend of the scale (D-1799).

A position scale (x, y) has no legend, so no form offers `guide` there and the recipe check and the drawing refuse it.

# @deps
# consumes: libs/viz_factory/src/viz_factory/registry.py (COMPONENT_SCHEMAS, get_component, REFUSED_PARAMETERS)
# @end_deps
"""
import datetime as dt
import functools

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.offsetbox import AnchoredOffsetbox
from utils.component_names import component_family, scale_aesthetic
from utils.errors import VisualizationError
from viz_factory.arguments import allowed_arguments
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory, draw_checked

DAYS = (1, 2, 3)
TABLE = pl.DataFrame({
    "g": ["a", "b", "c"], "v": [1.0, 2.0, 3.0], "date": [dt.date(2020, 1, i) for i in DAYS], "time": [dt.datetime(2020, 1, i) for i in DAYS],
    "span": [dt.timedelta(days=i) for i in DAYS], "hex": ["#ff0000", "#00ff00", "#0000ff"], "shape": ["o", "s", "^"],
    "line": ["solid", "dashed", "dotted"], "part": [0.2, 0.5, 1.0],
})
MANUAL = {"color": ["red", "blue", "green"], "fill": ["red", "blue", "green"], "shape": ["o", "s", "^"],
          "linetype": ["solid", "dashed", "dotted"], "size": [1, 2, 3], "alpha": [0.2, 0.5, 1]}
IDENTITY_COLUMN = {"color": "hex", "fill": "hex", "shape": "shape", "linetype": "line", "alpha": "part"}
GEOM = {"fill": "plotnine_geom_col", "linetype": "plotnine_geom_line"}
# plotnine itself draws nothing with this scale (ValueError in its breaks), with or without a choice.
CANNOT_DRAW = {"plotnine_scale_size_datetime"}
SCALES = sorted(n for n in COMPONENT_SCHEMAS if component_family(n) == "scale")
POSITION = [n for n in SCALES if scale_aesthetic(n) in ("x", "y")]


def extra(name):
    if name.endswith("gradientn"):
        return {"colors": ["#000000", "#ffffff"]}
    if name.endswith("manual"):
        return {"values": MANUAL[scale_aesthetic(name)]}
    return {}


def drawn(name, params, column):
    """The number of legends in the figure of one scale on the aesthetic it acts on."""
    aesthetic = scale_aesthetic(name)
    mapping = {"x": "v", "y": "v"} if aesthetic in ("x", "y") else {"x": "g", "y": "v"}
    mapping[aesthetic] = column
    if aesthetic == "linetype":
        mapping["group"] = column
    spec = {"from": "d", "mapping": mapping,
            "layers": [{"name": GEOM.get(aesthetic, "plotnine_geom_point")}, {"name": name, "params": {**extra(name), **params}}]}
    figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": spec}}, "p"))
    figure.canvas.draw()
    plt.close(figure)
    return len(figure.findobj(AnchoredOffsetbox))


@functools.lru_cache(maxsize=None)
def column_of(name):
    """A column the scale draws with."""
    aesthetic = scale_aesthetic(name)
    columns = ["g", "v", "date", "time", "span", "part"]
    if name.endswith("identity"):
        columns = [IDENTITY_COLUMN.get(aesthetic, "v")]
    for column in columns:
        try:
            drawn(name, {}, column)
            return column
        except VisualizationError:
            pass
    raise AssertionError(f"{name} draws with no column of the probe table")


@pytest.mark.parametrize("name", [n for n in SCALES if n not in CANNOT_DRAW])
def test_every_value_the_form_offers_draws(name):
    failed = []
    for parameter, definition in COMPONENT_SCHEMAS[name]["params"].items():
        for value in definition.get("options") or ():
            try:
                drawn(name, {parameter: value}, column_of(name))
            except VisualizationError as error:
                failed.append(f"{parameter}: {value!r}: {error}")
    assert failed == []


@pytest.mark.parametrize("name", [n for n in SCALES if n not in POSITION and n not in CANNOT_DRAW])
def test_guide_none_hides_the_legend(name):
    assert drawn(name, {"guide": "none"}, column_of(name)) == 0


def test_the_probe_sees_a_legend():
    assert drawn("plotnine_scale_fill_hue", {}, "g") > 0


@pytest.mark.parametrize("name", POSITION)
def test_a_position_scale_offers_no_guide_and_refuses_one(name):
    assert "guide" not in COMPONENT_SCHEMAS[name]["params"] and "guide" not in allowed_arguments(name)
    with pytest.raises(VisualizationError, match="'guide' cannot be written"):
        drawn(name, {"guide": "none"}, "v")


def test_a_direction_written_as_text_reverses_like_the_number():
    colors = []
    for direction in ("-1", -1, "1"):
        spec = {"from": "d", "mapping": {"x": "g", "y": "v", "fill": "g"},
                "layers": [{"name": "plotnine_geom_col"}, {"name": "plotnine_scale_fill_brewer", "params": {"direction": direction}}]}
        figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": spec}}, "p"))
        figure.canvas.draw()
        plt.close(figure)
        colors.append([tuple(patch.get_facecolor()) for patch in figure.axes[0].collections for patch in [patch]])
    assert str(colors[0]) == str(colors[1]) != str(colors[2])
