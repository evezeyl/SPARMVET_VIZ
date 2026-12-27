"""A title, subtitle or caption that runs out of the picture is broken into lines (D-2069): the words and the written line breaks stay, the alignment stays, the drawn box is inside the picture
on every side, and the three boxes do not run into each other or into the panels. A text that fits is drawn as plotnine draws it, to the pixel.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_long_titles.py -q
"""
import io

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import polars as pl
import pytest
from matplotlib.offsetbox import AnchoredOffsetbox
from plotnine import element_text, theme
from plotnine.ggplot import ggplot
from utils.errors import VisualizationError

from viz_factory.viz_factory import VizFactory

TITLE = "Antimicrobial resistance genes reported by the database, by sequence type of the samples that were sequenced in the whole study period of the project"
WORD = "AcquiredResistanceGenesOnlyAndNoPointMutationsOfAnyKindWereLookedForInThisAnalysisAtAllForAnyOfThem"
ROWS = pl.DataFrame({"x": [1.0, 2.0, 3.0] * 4, "y": ["a rather long name of a row in the figure " + str(i % 4) for i in range(12)],
                     "f": [f"facet {i % 3}" for i in range(12)], "g": [f"a legend entry number {i % 4}" for i in range(12)]})
KINDS = ("title", "subtitle", "caption")


def made(texts, faceted=False, colour=False):
    layers = [{"name": "plotnine_geom_point"}, {"name": "plotnine_labs", "params": dict(texts)}]
    if faceted:
        layers.append({"name": "plotnine_facet_wrap", "params": {"facets": "~f"}})
    mapping = {"x": "x", "y": "y", **({"color": "g"} if colour else {})}
    return VizFactory().render(ROWS.lazy(), {"plots": {"p": {"mapping": mapping, "layers": layers}}}, "p")


def drawn(plot, width, height=4.0, dpi=100):
    figure = (plot + theme(figure_size=(width, height), dpi=dpi)).draw()
    figure.draw_without_rendering()
    return figure


def artists(plot_theme_figure, texts):
    figure = plot_theme_figure
    found = {}
    for kind, said in texts.items():
        (found[kind],) = [t for t in figure.texts if t.get_text().split() and "".join(t.get_text().split()) == "".join(said.split())]
    return found


def assert_placed(figure, texts):
    """Every text inside the picture on all four sides, none over another or over a panel."""
    found = artists(figure, texts)
    boxes = {kind: t.get_window_extent() for kind, t in found.items()}
    for kind, box in boxes.items():
        assert box.x0 >= -0.5 and box.x1 <= figure.bbox.width + 0.5, (kind, box.x0, box.x1, figure.bbox.width)
        assert box.y0 >= -0.5 and box.y1 <= figure.bbox.height + 0.5, (kind, box.y0, box.y1, figure.bbox.height)
    panels = [ax.get_window_extent() for ax in figure.axes]
    others = [*boxes.values(), *panels]
    for kind, box in boxes.items():
        for other in others:
            if other is not box:
                w, h = min(box.x1, other.x1) - max(box.x0, other.x0), min(box.y1, other.y1) - max(box.y0, other.y0)
                assert w <= 1 or h <= 1, (kind, "overlaps", box, other)
    return found


ALL = {"title": TITLE, "subtitle": TITLE + " (second line of the heading)", "caption": TITLE + " and the source of the data"}


@pytest.mark.parametrize("width,height", [(6.4, 4.8), (8, 5), (7, 4.4)])
@pytest.mark.parametrize("faceted,colour,extra", [
    (False, False, {}), (True, False, {}), (False, True, {}), (False, True, {"legend_position": "top"}),
    (False, False, {"plot_title_position": "plot", "plot_caption_position": "plot"}),
    (False, False, {"plot_title": element_text(size=18, ha="center"), "plot_subtitle": element_text(ha="right"), "plot_caption": element_text(ha="left")}),
], ids=["plain", "facets", "legend-side", "legend-top", "over-figure", "sized-aligned"])
def test_long_texts_are_inside_the_picture_with_their_words(width, height, faceted, colour, extra):
    figure = drawn(made(ALL, faceted, colour) + theme(**extra), width, height)
    found = assert_placed(figure, ALL)
    for kind, text in found.items():
        assert text.get_text().split() == ALL[kind].split()
    plt.close(figure)


def test_the_written_line_breaks_and_the_alignment_stay():
    texts = {"title": "First line written by the recipe.\n" + TITLE + "\nLast line written by the recipe."}
    figure = drawn(made(texts) + theme(plot_title=element_text(ha="center")), 8, 5)
    text = assert_placed(figure, texts)["title"]
    said = text.get_text()
    assert said.startswith("First line written by the recipe.\n") and said.endswith("\nLast line written by the recipe.")
    assert text._multialignment == "center"
    box = text.get_window_extent()
    (panel,) = [ax.get_window_extent() for ax in figure.axes]
    middle = (box.x0 + box.x1) / 2
    assert abs(middle - (panel.x0 + panel.x1) / 2) < 3 or box.x1 >= figure.bbox.width * 0.97, "the title stays centred on the panel unless it has to move in"
    plt.close(figure)


@pytest.mark.parametrize("word", [WORD, "\U0001F9EC" * 120, "抗微生物薬耐性遺伝子" * 20])
def test_one_long_word_is_cut_and_keeps_every_character(word):
    figure = drawn(made({"title": word}), 5)
    said = assert_placed(figure, {"title": word})["title"].get_text()
    assert "\n" in said and said.replace("\n", "") == word
    plt.close(figure)


def test_math_between_dollar_signs_is_not_broken():
    math = r"$\mathrm{mean\ of\ the\ counts} = \frac{1}{n}\sum_{i=1}^{n} x_i$"
    texts = {"title": TITLE + " " + math + " " + TITLE}
    figure = drawn(made(texts), 5, 5)
    said = assert_placed(figure, texts)["title"].get_text()
    assert any(math in line for line in said.split("\n")), said
    plt.close(figure)


def test_a_turned_title_stays_inside():
    texts = {"title": TITLE}
    figure = drawn(made(texts) + theme(plot_title=element_text(angle=90)), 6, 4)
    assert_placed(figure, texts)
    plt.close(figure)


@pytest.mark.parametrize("kind", KINDS)
def test_texts_that_would_leave_no_room_for_the_drawing_are_refused_and_named(kind):
    plot = made({kind: TITLE * 30})
    with pytest.raises(VisualizationError) as told:
        drawn(plot, 6.4, 4.0)
    assert kind in str(told.value) and "half" in str(told.value)


@pytest.mark.parametrize("width,height", [(4.7, 4.6), (6, 4.5)])
def test_a_tall_legend_beside_the_drawing_is_not_written_over(width, height):
    texts = {"title": TITLE, "subtitle": "What the colours mean.\n" + TITLE}
    plot = VizFactory().render(ROWS.with_columns(pl.Series("g", [f"legend entry {i}" for i in range(12)])).lazy(),
                               {"plots": {"p": {"mapping": {"x": "x", "y": "y", "color": "g"},
                                                "layers": [{"name": "plotnine_geom_point"}, {"name": "plotnine_labs", "params": texts}]}}}, "p")
    figure = drawn(plot, width, height)
    found = assert_placed(figure, texts)
    legends = [a.get_window_extent() for a in figure.artists if isinstance(a, AnchoredOffsetbox)]
    assert legends
    for kind, text in found.items():
        box = text.get_window_extent()
        for legend in legends:
            over = min(box.x1, legend.x1) - max(box.x0, legend.x0), min(box.y1, legend.y1) - max(box.y0, legend.y0)
            assert over[0] <= 1 or over[1] <= 1, (kind, box, legend)
    plt.close(figure)


def _pixels(plot, width, height, kind="png"):
    buffer = io.BytesIO()
    plot.save(buffer, format=kind, verbose=False, width=width, height=height, dpi=100)
    return buffer.getvalue()


@pytest.mark.parametrize("texts", [{"title": "A short title", "subtitle": "Two\nlines", "caption": "Short."}, {}], ids=["short", "none"])
def test_texts_that_fit_are_drawn_as_plotnine_draws_them(monkeypatch, texts):
    plot = made(texts)
    here = _pixels(plot, 6, 4)
    monkeypatch.setattr(type(plot), "draw", ggplot.draw)
    assert here == _pixels(plot, 6, 4)


@pytest.mark.parametrize("kind", ["png", "svg", "pdf"])
def test_every_format_is_inside_and_the_plot_keeps_the_texts_as_written(monkeypatch, kind):
    plot = made(ALL)
    seen = []
    from matplotlib.figure import Figure
    real = Figure.savefig
    monkeypatch.setattr(Figure, "savefig", lambda self, *a, **k: (real(self, *a, **k), seen.append(assert_placed(self, ALL))))
    assert _pixels(plot, 5, 5, kind)
    assert seen
    assert (plot.labels.title, plot.labels.caption) == (ALL["title"], ALL["caption"]), "the plot the picture came from keeps the texts as written"
