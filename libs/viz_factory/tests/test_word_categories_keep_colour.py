"""A category written as a word that means "no value" elsewhere (`nan`, `NaN`, `None`, `NA`) is a category like any other.

With every offered palette: it has its bar, its place in the legend (the missing values stay last) and the colour the palette gives its place. A palette with
fewer colours than the categories names the ones it leaves grey, the word ones too. Invented data.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_word_categories_keep_colour.py -q
"""
import warnings
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
import pytest
import yaml

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import to_hex
from matplotlib.offsetbox import AnchoredOffsetbox
from matplotlib.text import Text
from mizani.palettes import brewer_pal, hue_pal
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.false_plot import brewer_type
from viz_factory.palettes import VIRIDIS_NAMES, offered_palettes
from viz_factory.viz_factory import VizFactory

REGISTRY = yaml.safe_load((Path(__file__).parents[3] / "config" / "palettes.yaml").read_text(encoding="utf-8"))["palettes"]
WORDS = ["b", "nan", "NaN", "None", "NA", "a"]
# the word at place i has i + 1 rows, so that each bar is known by its height; two rows have no value
VALUES = [word for i, word in enumerate(WORDS) for _ in range(i + 1)] + [None, None]
COUNTS = {**{word: i + 1 for i, word in enumerate(WORDS)}, "missing": 2}
GREY = "#7f7f7f"


def _colours_of_the_palette(palette, count):
    """What `count` categories get from the palette, taken from its source and not from the plot engine's choice: the list of the registry file (or the
    built-in list), the ColorBrewer palette of mizani, the matplotlib colour map at equal steps, or without a palette plotnine's own hue colours."""
    listed = {**VizFactory._BUILTIN_PALETTES, **REGISTRY}
    if palette in listed:
        return [to_hex(colour) for colour in listed[palette][:count]]
    if palette in VIRIDIS_NAMES:
        return [to_hex(colour) for colour in matplotlib.colormaps[palette](np.linspace(0, 1, count))]
    if palette is None:
        return [to_hex(colour) for colour in hue_pal()(count)]
    with warnings.catch_warnings():   # more categories than the palette has
        warnings.simplefilter("ignore")
        given = brewer_pal(brewer_type(palette), palette)(count)
    return [to_hex(colour) for colour in given if isinstance(colour, str)]


@pytest.mark.parametrize("palette, size", [(None, None), *offered_palettes(REGISTRY)], ids=lambda value: str(value))
def test_a_word_category_has_its_bar_its_legend_place_and_its_colour(palette, size):
    spec = {"mapping": {"x": "g", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    if palette:
        spec["palette"] = palette
    plot = VizFactory(palette_registry=REGISTRY).render(pl.DataFrame({"g": VALUES}), {"plots": {"p": spec}}, "p")
    said = " ".join(warning.problem for warning in plot_warnings(plot))
    figure = draw_checked(plot, "p")
    try:
        axes = figure.axes[0]
        ticks = [label.get_text() for label in axes.get_xticklabels()]
        bars = {}   # place on the axis -> (height, colour): by place, as the word `nan` and the missing values are both written "nan"
        for collection in axes.collections:
            for path, colour in zip(collection.get_paths(), collection.get_facecolor()):
                corners = path.vertices[:-1]
                bars[round(float(corners[:, 0].mean()))] = (round(float(corners[:, 1].max())), to_hex(colour))
        legend = [text.get_text() for box in figure.get_children() if isinstance(box, AnchoredOffsetbox) for text in box.findobj(Text)]
    finally:
        plt.close(figure)
    words = sorted(WORDS)
    assert ticks == [*words, "nan"], "the words in code order, the missing values after them"
    assert [bars[place][0] for place in sorted(bars)] == [*(COUNTS[word] for word in words), COUNTS["missing"]]
    assert [text for text in legend if text != "g"] == [*words, "nan"]
    colours = [bars[place][1] for place in sorted(bars)][:len(words)]
    painted = len(words) if size is None else min(size, len(words))
    assert colours[:painted] == _colours_of_the_palette(palette, len(words))[:painted], colours
    assert colours[painted:] == [GREY] * (len(words) - painted)
    for word in words[painted:]:
        assert "because the list of colours is too short" in said and word in said, said
