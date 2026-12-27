"""A caption of the recipe that runs out of the picture is broken into lines, the way the app breaks its own sentence under a picture; a caption that fits is left alone, to the pixel.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_caption_fits.py -q
"""
import io

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import polars as pl
import pytest
from plotnine import theme
from plotnine.ggplot import ggplot

from viz_factory.viz_factory import VizFactory

LONG = "Counts the isolates that are in at least one pair of the table and says nothing about the pairs that are not there at all. " * 2
BROKEN = "First line written by the recipe.\n" + LONG + "\nLast line written by the recipe."
WORD = "AcquiredResistanceGenesOnlyAndNoPointMutationsOfAnyKindWereLookedForInThisAnalysis" * 2
ROWS = pl.DataFrame({"x": [1.0, 2.0, 3.0] * 4, "y": ["a rather long name of a row in the figure " + str(i % 4) for i in range(12)], "f": [f"facet {i % 3}" for i in range(12)]})


def made(caption, faceted=True):
    layers = [{"name": "plotnine_geom_point"}]
    if caption is not None:
        layers.append({"name": "plotnine_labs", "params": {"caption": caption}})
    if faceted:
        layers.append({"name": "plotnine_facet_wrap", "params": {"facets": "~f"}})
    recipe = {"plots": {"p": {"mapping": {"x": "x", "y": "y"}, "layers": layers}}}
    return VizFactory().render(ROWS.lazy(), recipe, "p")


def drawn(plot, width, height=4):
    figure = (plot + theme(figure_size=(width, height))).draw()
    figure.draw_without_rendering()
    return figure


def captions(figure):
    return [t for t in figure.texts if "line" in t.get_text() or "isolates" in t.get_text() or t.get_text().startswith("Acquired")]


def assert_inside(figure):
    (text,) = captions(figure)
    box = text.get_window_extent()
    assert box.x0 >= -0.5 and box.x1 <= figure.bbox.width + 0.5, (box.x0, box.x1, figure.bbox.width)
    return text.get_text()


@pytest.mark.parametrize("width", [3, 5, 8])
def test_a_long_caption_stays_inside_the_picture_with_its_words_and_line_breaks(width):
    figure = drawn(made(BROKEN), width)
    said = assert_inside(figure)
    assert said.split() == BROKEN.split()
    assert said.startswith("First line written by the recipe.\n") and said.endswith("\nLast line written by the recipe.")
    plt.close(figure)


def test_one_very_long_word_is_cut_over_lines_and_keeps_every_character():
    figure = drawn(made(WORD), 4)
    said = assert_inside(figure)
    assert "\n" in said and said.replace("\n", "") == WORD
    plt.close(figure)


def _pixels(plot, width, height, kind="png"):
    buffer = io.BytesIO()
    plot.save(buffer, format=kind, verbose=False, width=width, height=height, dpi=100)
    return buffer.getvalue()


@pytest.mark.parametrize("caption,width", [("A short caption of one line.", 8), ("Short line one.\nShort line two.", 8), ("", 4), (None, 4)], ids=["short", "two lines", "empty", "none"])
def test_a_figure_whose_caption_fits_is_the_same_to_the_pixel_as_plotnine_draws_it(monkeypatch, caption, width):
    plot = made(caption)
    here = _pixels(plot, width, 4)
    monkeypatch.setattr(type(plot), "draw", ggplot.draw)
    assert here == _pixels(plot, width, 4)


@pytest.mark.parametrize("kind", ["png", "svg", "pdf"])
def test_every_picture_format_is_drawn_the_same_way(monkeypatch, kind):
    plot = made(BROKEN)
    seen = []
    from matplotlib.figure import Figure
    real = Figure.savefig
    monkeypatch.setattr(Figure, "savefig", lambda self, *a, **k: (real(self, *a, **k), seen.append(assert_inside(self))))
    assert _pixels(plot, 4, 4, kind)
    assert seen and seen[0].split() == BROKEN.split()
    assert plot.labels.caption == BROKEN, "the plot the picture came from keeps the caption as written"
