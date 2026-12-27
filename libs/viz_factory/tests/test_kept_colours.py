"""The audited figure keeps the colours of the original (item 690): every case reads the colours of the two DRAWN figures.

# @deps
# consumes: libs/viz_factory/src/viz_factory/kept_colours.py, libs/viz_factory/src/viz_factory/viz_factory.py (VizFactory.render colours_of)
# @end_deps

The categories are invented. A bar stands for one category (x and fill are the same column), so the tick under a bar names it.
"""
from types import SimpleNamespace

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex, to_rgb
from utils.errors import VisualizationError
from viz_factory import kept_colours as kept
from viz_factory import viz_factory as viz_factory_module
from viz_factory.checked_plot import CheckedPlot, draw_checked, plot_warnings
from viz_factory.viz_factory import VizFactory

GREY = "#7f7f7f"
REGISTRY = {"five": ["#111111", "#222222", "#333333", "#444444", "#555555"]}
ELEVEN = ["c01", "c02", "c03", "c04", "c05", "c06", "c07", "c08", "c09", "c10", "c11"]


def table(names, **more):
    return pl.DataFrame({"g": names, "y": [1.0] * len(names), **more})


def bars(look="fill", *layers, **more):
    return {"mapping": {"x": "g", look: "g"}, "layers": [{"name": "plotnine_geom_bar"}, *layers], **more}


def manual(values, look="fill", **params):
    return {"name": f"plotnine_scale_{look}_manual", "params": {"values": values, **params}}


def render(df, spec, original=None):
    plot = VizFactory(palette_registry=REGISTRY).render(df, {"plots": {"p": spec}}, "p", colours_of=original)
    said = [warning.problem for warning in plot_warnings(plot)]
    return draw_checked(plot, "p"), said


def colours(figure, edge=False):
    """{tick label: colour} of the bars or points of the figure."""
    axes = figure.axes[0]
    ticks = {round(float(at)): label.get_text() for at, label in zip(axes.get_xticks(), axes.get_xticklabels())}
    found = {}
    for collection in axes.collections:
        drawn = [to_hex(colour) for colour in (collection.get_edgecolor() if edge else collection.get_facecolor())]
        places = [offset[0] for offset in collection.get_offsets()] if isinstance(collection, PathCollection) \
            else [path.vertices[:-1, 0].mean() for path in collection.get_paths()]
        found.update({ticks[round(float(x))]: colour for x, colour in zip(places, drawn)})
    return found


def texts(figure):
    return {text.get_text() for text in figure.findobj(matplotlib.text.Text)}


SPECS = {
    "standard fill": bars(),
    "standard colour": {"mapping": {"x": "g", "y": "y", "color": "g"}, "layers": [{"name": "plotnine_geom_point"}]},
    "named palette": bars(palette="Dark2"),
    "deployment palette": bars(palette="five"),
    "recipe's own list": bars("fill", manual(["red", "blue", "green", "black", "pink", "gold", "cyan", "navy", "olive", "teal", "plum"])),
    "viridis": bars(palette="viridis"),
}


@pytest.mark.parametrize("gone", ["c01", "c06", "c11"])
@pytest.mark.parametrize("name", SPECS)
def test_every_category_still_there_has_the_colour_of_the_original(name, gone):
    spec, full, rest = SPECS[name], table(ELEVEN), table([c for c in ELEVEN if c != gone])
    edge = False
    before = colours(render(full, spec)[0], edge)
    figure, _ = render(rest, spec, original=full)
    after = colours(figure, edge)
    assert set(after) == set(ELEVEN) - {gone}
    assert after == {category: before[category] for category in after}
    assert gone not in texts(figure), "the legend and the axis show only the categories present"


def test_without_the_original_the_colours_would_move():
    full, rest = table(ELEVEN), table(ELEVEN[1:])
    before, anew = colours(render(full, bars())[0]), colours(render(rest, bars())[0])
    assert any(anew[c] != before[c] for c in anew)


def test_grey_stays_grey_a_coloured_one_never_becomes_grey_and_the_sentence_is_true():
    full, rest = table(ELEVEN), table([c for c in ELEVEN if c != "c02"])
    before = colours(render(full, bars(palette="Dark2"))[0])
    figure, said = render(rest, bars(palette="Dark2"), original=full)
    after = colours(figure)
    assert [c for c in after if after[c] == GREY] == ["c09", "c10", "c11"] == [c for c in before if before[c] == GREY]
    sentence = next(s for s in said if "list of colours of the original figure is too short" in s)
    assert "too short: 'c09', 'c10', 'c11' (column g)." in sentence


def test_colour_and_fill_of_two_columns_are_both_kept():
    spec = {"mapping": {"x": "g", "y": "y", "color": "g", "fill": "h"}, "layers": [{"name": "plotnine_geom_point", "params": {"shape": "o", "size": 5}}]}
    full = table(["a", "b", "c", "d"], h=["k", "l", "m", "n"])
    rest = full.filter(pl.col("g") != "a")
    first = render(full, spec)[0]
    second = render(rest, spec, original=full)[0]
    for edge in (False, True):
        before, after = colours(first, edge), colours(second, edge)
        assert after == {c: before[c] for c in after}


@pytest.mark.parametrize("full,spec", [
    (table(["a", "b", "c", "d", None]), bars()),
    (table(["a", "b", "c", "d"]).with_columns(pl.col("g").cast(pl.Enum(["d", "b", "a", "c"]))), bars(palette="Dark2")),
    (table(["a", "b", "c", "d"]), bars("fill", {"name": "plotnine_scale_fill_discrete", "params": {"limits": ["d", "c", "b", "a"]}},
                                     {"name": "plotnine_scale_x_discrete", "params": {"drop": True}})),
    (table(["1", "2", "3", "10"]), bars(palette="Dark2")),
])
def test_missing_values_an_order_of_the_recipe_fixed_limits_and_numbers_as_text(full, spec):
    rest = full.slice(1)
    before = colours(render(full, spec)[0])
    after = colours(render(rest, spec, original=full)[0])
    assert after and after == {c: before[c] for c in after}


def test_true_and_false_keep_their_colours():
    full = pl.DataFrame({"g": ["x", "y"], "b": [False, True]})
    spec = {"mapping": {"x": "g", "fill": "b"}, "layers": [{"name": "plotnine_geom_bar"}]}
    before = colours(render(full, spec)[0])
    assert colours(render(full.slice(1), spec, original=full)[0]) == {"y": before["y"]}


def test_only_the_colours_change_not_the_order_of_the_bars_the_stack_or_the_panels():
    full = pl.DataFrame({"x": ["p", "p", "p", "q", "q", "q"], "g": ["a", "b", "c", "a", "b", "c"], "f": ["m", "m", "m", "n", "n", "n"]})
    rest = full.filter(pl.col("g") != "a")
    spec = {"mapping": {"x": "x", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar"}, {"name": "plotnine_facet_wrap", "params": {"facets": "~f"}}]}
    today, kept = render(rest, spec)[0], render(rest, spec, original=full)[0]

    def shapes(figure):
        return [[path.vertices.round(6).tolist() for c in axes.collections for path in c.get_paths()] for axes in figure.axes]

    assert shapes(today) == shapes(kept)


def test_a_category_the_original_does_not_have_gets_a_colour_of_no_original_one_and_it_is_said():
    full = table(["a", "b", "c"])
    before = colours(render(full, bars(palette="five"))[0])
    figure, said = render(table(["b", "c", "Other"]), bars(palette="five"), original=full)
    after = colours(figure)
    assert after["b"] == before["b"] and after["c"] == before["c"]
    assert after["Other"] not in before.values() and after["Other"] != GREY
    assert any("column 'g': 'Other'. It gets a colour that no category of the original figure has." in s for s in said)


def test_when_no_colour_is_left_a_new_category_is_grey_and_it_is_said():
    full = table(["a", "b", "c", "d", "e"])
    figure, said = render(table(["b", "c", "zz"]), bars(palette="five"), original=full)
    assert colours(figure)["zz"] == GREY
    assert any("'zz'. It has no colour: none of the palette is left." in s for s in said)
    assert any("of the original figure is too short: 'zz' (column g)." in s for s in said)


def test_a_list_by_name_is_left_as_it_is():
    full, spec = table(["a", "b", "c"]), bars("fill", manual({"b": "red", "c": "blue"}))
    assert colours(render(full.slice(1), spec, original=full)[0]) == {"b": "#ff0000", "c": "#0000ff"}


# an empty original is still drawn (empty axes), a table without the columns is refused: there is no original figure to compare with
@pytest.mark.parametrize("original, drawn", [(table(["a"]).clear(), True), (pl.DataFrame({"nothing": [1]}), False)], ids=["no row", "refused"])
def test_an_original_that_cannot_be_read_gives_todays_colours_and_no_error(original, drawn):
    rest = table(["b", "c"])
    figure, said = render(rest, bars(), original=original)
    assert colours(figure) == colours(render(rest, bars())[0])
    assert any("could not be read" in s for s in said) is drawn, said


def _fails(*args, **kwargs):
    raise TypeError("a fault of the app")


def test_a_fault_in_reading_the_colours_of_a_drawn_original_is_said(monkeypatch):
    monkeypatch.setattr(viz_factory_module, "kept_palettes", _fails)
    _, said = render(table(["b", "c"]), bars(), original=table(["a", "b", "c"]))
    assert any("could not be read, so colours are given anew" in s for s in said), said


def test_a_scale_of_numbers_is_not_touched():
    full = table(["a", "b", "c"], n=[1, 5, 9])
    spec = {"mapping": {"x": "g", "y": "y", "color": "n"}, "layers": [{"name": "plotnine_geom_point"}]}
    assert colours(render(full.slice(1), spec, original=full)[0]) == colours(render(full.slice(1), spec)[0])


def farthest_channel(colour, others):
    """The smallest, over the colours in use, of the largest red, green or blue difference (of 255)."""
    return min(max(abs(a - b) for a, b in zip(to_rgb(colour), to_rgb(other))) * 255 for other in others)


@pytest.mark.parametrize("n,clear", [(3, True), (6, True), (11, False)])
def test_a_new_category_in_viridis_is_unlike_those_in_use_or_is_said_to_be_close(n, clear):
    full = table(ELEVEN[:n])
    before = colours(render(full, bars(palette="viridis"))[0])
    figure, said = render(table(ELEVEN[:n] + ["zz"]), bars(palette="viridis"), original=full)
    apart = farthest_channel(colours(figure)["zz"], before.values())
    assert apart > 0
    assert any("is close to a colour of the original figure" in s for s in said) == (apart < 45), (apart, said)
    assert (apart >= 45) == clear, apart


def test_the_original_is_built_once_and_again_when_its_table_or_a_colour_setting_changes(monkeypatch):
    factory = VizFactory(palette_registry=REGISTRY)
    built = []
    real = kept.colour_key
    monkeypatch.setattr(viz_factory_module, "colour_key", lambda plot, columns: built.append(1) or real(plot, columns))
    full = table(ELEVEN)

    def draw(original, spec):
        return colours(draw_checked(factory.render(table(ELEVEN[1:]), {"plots": {"p": spec}}, "p", colours_of=original), "p"))

    first = draw(full, bars())
    assert draw(full.clone(), bars()) == first and draw(lambda: full.lazy(), bars()) == first and len(built) == 1
    fewer = draw(table(ELEVEN[:-1] + ["c00"]), bars())      # another original table
    assert len(built) == 2 and fewer != first
    assert draw(full, bars(palette="viridis")) != first and len(built) == 3      # another colour setting
    assert draw(full, bars()) == first and len(built) == 3


def test_the_colours_of_few_originals_are_kept():
    factory = VizFactory()
    for i in range(kept.KEPT_ORIGINALS + 3):
        factory._key_of_original(table([f"a{i}", "b"]), {"plots": {"p": bars()}}, "p", None, {"fill": "g"})
    assert len(factory._colour_keys) == kept.KEPT_ORIGINALS


# -- a colour scale of numbers (line 5 of the figure lines) ---------------------------------------------------------------------------------------------------------
DIFFERS = "The colour scale of this figure differs from the original: the same colour can stand for another number."


def numbers(names, values):
    return pl.DataFrame({"g": names, "y": [1.0] * len(names), "n": values})


DOTS = {"mapping": {"x": "g", "y": "y", "color": "n"}, "layers": [{"name": "plotnine_geom_point"}]}
FULL = numbers(["a", "b", "c"], [1.0, 2.0, 10.0])


def test_a_number_colour_scale_with_another_range_is_said():
    _, said = render(numbers(["a", "b"], [1.0, 2.0]), DOTS, original=FULL)
    assert sum(line.endswith(DIFFERS) for line in said) == 1


def test_a_number_colour_scale_with_the_same_range_is_not_said():
    _, said = render(numbers(["a", "c"], [1.0, 10.0]), DOTS, original=FULL)
    assert not any(line.endswith(DIFFERS) for line in said)


def test_a_written_range_of_a_number_colour_scale_is_the_same_in_both():
    spec = {**DOTS, "layers": [{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_color_gradient", "params": {"limits": [0, 20]}}]}
    _, said = render(numbers(["a", "b"], [1.0, 2.0]), spec, original=FULL)
    assert not any(line.endswith(DIFFERS) for line in said)


def test_a_colour_that_is_a_computed_count_is_compared_too():
    spec = {"mapping": {"x": "n", "y": "m"}, "layers": [{"name": "plotnine_geom_bin_2d", "params": {"bins": 2}}]}
    full = numbers(["a"] * 6, [1.0, 1.0, 1.0, 1.0, 1.0, 9.0]).with_columns(m=pl.col("n"))
    _, said = render(full.slice(4), spec, original=full)
    assert any(line.endswith(DIFFERS) for line in said)


def test_an_original_that_cannot_be_built_is_said_and_nothing_is_guessed():
    def broken():
        raise ValueError("no table")

    _, said = render(numbers(["a", "b"], [1.0, 2.0]), DOTS, original=broken)
    assert any(line.endswith("could not be read, so the two cannot be compared: the same colour can stand for another number.") for line in said)


# A density of two variables needs more rows than the audited table has here: plotnine refuses the figure.
REFUSED = {"mapping": {"x": "n", "y": "m", "color": "n"}, "layers": [{"name": "plotnine_geom_density_2d"}, {"name": "plotnine_geom_point"}]}


@pytest.mark.parametrize("spec, original", [
    (REFUSED,
     numbers(["a"] * 6, [1.0, 2.0, 3.0, 5.0, 8.0, 13.0]).with_columns(m=pl.Series([2.0, 1.0, 5.0, 3.0, 13.0, 8.0]))),
    ({"mapping": {"x": "n", "y": "m", "fill": "g"}, "layers": [{"name": "plotnine_geom_density_2d"}, {"name": "plotnine_geom_point"}]},
     pl.DataFrame({"g": ["a"] * 6, "n": [1.0, 2.0, 3.0, 5.0, 8.0, 13.0], "m": [2.0, 1.0, 5.0, 3.0, 13.0, 8.0]})),
], ids=["a scale of numbers", "a category the original does not have"])
def test_a_figure_that_is_refused_gets_no_line_about_the_colours_of_the_original(spec, original):
    audited = pl.DataFrame({"g": ["z"], "n": [1.0], "m": [2.0]})
    plot = VizFactory(palette_registry=REGISTRY).render(audited, {"plots": {"p": spec}}, "p", colours_of=original)
    with pytest.raises(Exception, match="refused"):
        draw_checked(plot, "p")
    assert not any("original" in warning.problem for warning in plot_warnings(plot)), [w.problem for w in plot_warnings(plot)]


@pytest.mark.parametrize("broken", ["ranges_differ", "number_ranges", "original_mark"])
def test_a_fault_in_comparing_the_ranges_of_two_drawn_figures_is_said(monkeypatch, broken):
    monkeypatch.setattr(viz_factory_module, broken, _fails)
    _, said = render(numbers(["a", "b"], [1.0, 2.0]), DOTS, original=FULL)
    assert any(line.endswith("could not be read, so the two cannot be compared: the same colour can stand for another number.") for line in said), said


def test_a_figure_that_is_refused_is_in_the_log(caplog):
    plot = VizFactory().render(pl.DataFrame({"g": ["z"], "n": [1.0], "m": [2.0]}), {"plots": {"p": REFUSED}}, "p", colours_of=FULL.with_columns(m=pl.col("n")))
    assert "a figure cannot be built" in caplog.text and any(record.exc_info for record in caplog.records)
    assert not any("original" in warning.problem for warning in plot_warnings(plot))


def _unreadable():
    raise OSError("the table cannot be read")


@pytest.mark.parametrize("audited, spec, words", [
    (table(["b", "c"]), bars(), "could not be read, so colours are given anew"),
    (numbers(["a", "b"], [1.0, 2.0]), DOTS, "could not be read, so the two cannot be compared"),
], ids=["categories", "numbers"])
def test_an_original_table_that_cannot_be_read_is_said(audited, spec, words):
    _, said = render(audited, spec, original=_unreadable)
    assert any(words in line for line in said), said


def _failing_build(monkeypatch, rows, error, times):
    """The build of a figure of `rows` rows raises `error` the first `times` times."""
    real, left = CheckedPlot._build, [times]

    def build(self):
        if len(self.data) == rows and left[0]:
            left[0] -= 1
            raise error
        return real(self)
    monkeypatch.setattr(CheckedPlot, "_build", build)


@pytest.mark.parametrize("error, times", [(OSError("the audited table cannot be read"), 2), (ValueError("only once"), 1)], ids=["a failed read", "only the first time"])
def test_an_audited_figure_that_is_not_known_to_be_refused_keeps_its_line(monkeypatch, error, times):
    _failing_build(monkeypatch, 2, error, times)
    plot = VizFactory().render(table(["b", "z"]), {"plots": {"p": bars()}}, "p", colours_of=table(["a", "b", "c"]))
    said = [warning.problem for warning in plot_warnings(plot)]
    assert any("Not in the original figure" in line for line in said), said


def _refusal_caused_by_a_failed_read():
    error = VisualizationError("the plot cannot be built")
    error.__cause__ = OSError("the file cannot be read")
    raise error


def _value_error_of_our_own_code():
    kept.number_ranges(SimpleNamespace(data=[]))      # raises ValueError inside viz_factory


@pytest.mark.parametrize("fail", [_refusal_caused_by_a_failed_read, _value_error_of_our_own_code], ids=["a read behind a refusal", "our own ValueError"])
def test_a_failure_that_is_no_refusal_of_the_plot_keeps_the_line(monkeypatch, fail):
    real = CheckedPlot._build
    monkeypatch.setattr(CheckedPlot, "_build", lambda self: fail() if len(self.data) == 2 else real(self))
    plot = VizFactory().render(table(["b", "z"]), {"plots": {"p": bars()}}, "p", colours_of=table(["a", "b", "c"]))
    said = [warning.problem for warning in plot_warnings(plot)]
    assert any("Not in the original figure" in line for line in said), said


def test_an_audited_figure_with_no_row_says_nothing_about_colours():
    for original in (FULL, lambda: (_ for _ in ()).throw(ValueError("no table"))):
        _, said = render(FULL.clear(), DOTS, original=original)
        assert not any("colour" in line.lower() for line in said), said
