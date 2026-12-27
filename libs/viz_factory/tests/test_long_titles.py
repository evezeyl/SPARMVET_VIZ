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
from matplotlib.cbook import is_math_text
from matplotlib.offsetbox import AnchoredOffsetbox
from plotnine import element_text, theme
from plotnine.ggplot import ggplot
from utils.errors import VisualizationError

from viz_factory import checked_plot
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


def _counted(monkeypatch):
    """The lengths of the pieces of text that are measured, from here on."""
    lengths: list = []
    real = checked_plot._measure

    def counting(renderer, artist, room):
        fits = real(renderer, artist, room)
        return lambda line: (lengths.append(len(line)), fits(line))[1]

    monkeypatch.setattr(checked_plot, "_measure", counting)
    return lengths


HUGE = {"one-word": "a" * 12000, "many-words": "word " * 2400, "no-spaces-cjk": "抗微生物薬耐性遺伝子" * 1200,
        "many-lines": "a line\n" * 2000, "many-formulas": "$x$ " * 3000, "many-dollars": "a" * 6000 + "\\$" * 3000}


@pytest.mark.parametrize("text", HUGE.values(), ids=HUGE.keys())
def test_a_refusal_measures_only_as_many_lines_as_the_height_allows(monkeypatch, text):
    lengths = _counted(monkeypatch)
    with pytest.raises(VisualizationError, match="half"):
        drawn(made({"title": text}), 6, 4)
    assert len(lengths) < 3000 and sum(lengths) < 200_000 and max(lengths) <= 800, (len(lengths), sum(lengths), max(lengths))


def test_a_long_word_is_broken_by_measuring_short_pieces():
    lengths: list = []
    word = "a" * 12000
    said = checked_plot._wrapped(word, lambda line: (lengths.append(len(line)), len(line) <= 50)[1])
    assert said.replace("\n", "") == word and all(len(line) == 50 for line in said.split("\n"))
    assert max(lengths) <= 400 and sum(lengths) < 40 * len(word), (max(lengths), sum(lengths))


def _shown(line: str) -> str:
    return line.replace("\\$", "$")


@pytest.mark.parametrize("word", ["http://example.org/genes/search?database=all&limit=none&cost=$5&sort=name_of_the_gene_and_more_of_the_same_address",
                                  "File_" + "a" * 150 + "\\$x", "cost$" * 40, "$" + "a" * 90 + "$" + "b" * 90 + "$" + "c" * 30],
                         ids=["one-dollar", "escaped-dollar", "many", "three"])
def test_a_dollar_sign_that_is_no_formula_does_not_stop_the_break(word):
    if word.count("$") % 2 == 0 and "\\$" not in word:
        word += "$"
    figure = drawn(made({"title": word}), 4, 6)
    (text,) = [t for t in figure.texts if _shown(t.get_text().replace("\n", "")) == _shown(word)]
    box = text.get_window_extent()
    assert box.x0 >= -0.5 and box.x1 <= figure.bbox.width + 0.5, (box.x0, box.x1)
    lines = text.get_text().split("\n")
    assert len(lines) > 1
    assert not any(is_math_text(line) for line in lines), "a piece of a word that was no formula must not be read as one"
    plt.close(figure)


def test_a_formula_inside_a_long_word_stays_whole():
    word = "a" * 80 + r"$\mathrm{x}^2$" + "b" * 80
    figure = drawn(made({"title": word}), 4, 5)
    said = assert_placed(figure, {"title": word})["title"].get_text()
    assert said.replace("\n", "") == word and any(r"$\mathrm{x}^2$" in line for line in said.split("\n")), said
    plt.close(figure)


@pytest.mark.parametrize("kind", KINDS)
def test_a_formula_wider_than_the_figure_is_refused_and_named(kind):
    with pytest.raises(VisualizationError) as told:
        drawn(made({kind: "What is measured: $" + "x+" * 80 + "x$"}), 4, 5)
    assert f"formula in the {kind}" in str(told.value) and "wider" in str(told.value) and r"write \$ for a money sign" in str(told.value)


def test_the_refusal_says_that_a_wider_figure_helps():
    with pytest.raises(VisualizationError, match="draw the figure wider or higher"):
        drawn(made({"title": TITLE * 30}), 6, 4)


@pytest.mark.parametrize("sign", ["e\u0301", "\U0001F44D\U0001F3FD", "\U0001F469\u200d\U0001F52C"], ids=["accent", "skin-tone", "joined"])
def test_a_word_is_not_cut_inside_a_sign_of_several_characters(sign):
    word = sign * 60
    for longest in (7, 8, 9, 10):
        lines = checked_plot._wrapped(word, lambda line, longest=longest: len(line) <= longest).split("\n")
        assert "".join(lines) == word and len(lines) > 1
        assert all(len(line) % len(sign) == 0 for line in lines), lines


def test_a_line_of_many_formulas_is_not_read_anew_for_every_line_tried(monkeypatch):
    from matplotlib.backends.backend_agg import RendererAgg

    read: list = []
    real = RendererAgg.get_text_width_height_descent
    monkeypatch.setattr(RendererAgg, "get_text_width_height_descent", lambda self, text, prop, ismath: (read.append(text.count("$") if ismath is True else 0), real(self, text, prop, ismath))[1])
    with pytest.raises(VisualizationError, match="half"):
        drawn(made({"title": " ".join(f"$x_{{{i}}}$" for i in range(1500))}), 6, 4)
    assert sum(read) < 8000, sum(read)


def test_many_formulas_in_a_line_are_broken_and_stay_inside():
    texts = {"title": " and ".join(f"$x_{{{i}}}$" for i in range(30))}
    figure = drawn(made(texts), 4, 6)
    said = assert_placed(figure, texts)["title"].get_text()
    assert "\n" in said and said.split() == texts["title"].split()
    plt.close(figure)


def test_a_long_line_that_fits_is_measured_once():
    lengths: list = []
    line = "word " * 200
    assert checked_plot._wrapped(line, lambda text: (lengths.append(len(text)), True)[1]) == line
    assert lengths == [len(line)]
