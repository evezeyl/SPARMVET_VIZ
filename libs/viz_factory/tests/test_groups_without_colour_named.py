"""The groups that get no colour are named (item 689), and the names are those of the groups that are grey in the DRAWN figure.

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py (groups_without_a_colour), libs/viz_factory/src/viz_factory/viz_factory.py (VizFactory.render)
# @end_deps

Each case reads the colour of every drawn bar or point and the tick under it, so the expected names come from the picture and not from the code
that writes the sentence. The categories are invented.
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib.collections import PathCollection
from matplotlib.colors import to_hex
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.viz_factory import VizFactory

GREY = "#7f7f7f"
THREE = {"three": ["#111111", "#222222", "#333333"]}


def _left_out(problem):
    return "because the list of colours" in problem or "of the original figure is too short" in problem


def table(names, **more):
    return pl.DataFrame({"g": names, "y": [1.0] * len(names), **more})


def names(n):
    return [f"t{i:02d}" for i in range(n)]


def draw(df, spec, registry=THREE):
    plot = VizFactory(palette_registry=registry).render(df, {"plots": {"p": spec}}, "p")
    said = [warning.problem for warning in plot_warnings(plot) if _left_out(warning.problem)]
    axes = draw_checked(plot, "p").axes[0]
    ticks = {round(float(at)): label.get_text() for at, label in zip(axes.get_xticks(), axes.get_xticklabels())}
    marks = {}
    for collection in axes.collections:
        colours = [to_hex(colour) for colour in collection.get_facecolor()]
        places = [offset[0] for offset in collection.get_offsets()] if isinstance(collection, PathCollection) \
            else [path.vertices[:-1, 0].mean() for path in collection.get_paths()]
        marks.update({ticks[round(float(x))]: colour for x, colour in zip(places, colours)})
    return marks, said


def bars(look="fill", *layers, **more):
    return {"mapping": {"x": "g", look: "g"}, "layers": [{"name": "plotnine_geom_bar"}, *layers], **more}


def points(**more):
    return {"mapping": {"x": "g", "y": "y", "color": "g"}, "layers": [{"name": "plotnine_geom_point"}], **more}


def grey_names(marks):
    return [name for name, colour in marks.items() if colour == GREY]


def quoted(values):
    return ", ".join(f"'{value}'" for value in values)


def manual(values, look="fill", **params):
    return {"name": f"plotnine_scale_{look}_manual", "params": {"values": values, **params}}


@pytest.mark.parametrize("df,spec", [
    (table(names(7)), bars(palette="three")),
    (table(names(11)), bars(palette="Set1")),
    (table(names(11)), bars(palette="Blues")),
    (table(names(10)), bars("fill", manual(["red", "blue", "green", "black", "pink", "gold"]))),
    (table(names(5)), bars("fill", manual({"t01": "red", "t03": "blue"}))),
    (table(names(5)), points(palette="three")),
    (table(names(5)), {**points(), "layers": [{"name": "plotnine_geom_point"}, manual({"t00": "red"}, "color")]}),
    (table(names(5)).with_columns(pl.col("g").cast(pl.Enum(names(5)[::-1]))), bars(palette="three")),
])
def test_the_names_are_the_groups_that_are_grey_in_the_figure(df, spec):
    marks, said = draw(df, spec)
    grey = grey_names(marks)
    assert grey, "the case must have grey groups"
    assert len(said) == 1, said
    assert f"Shown in grey, because the list of colours" in said[0] and f": {quoted(grey[:5])}" in said[0], said[0]


def test_more_than_five_names_are_cut_and_the_rest_counted():
    marks, said = draw(table(names(12)), bars(palette="three"))
    assert len(grey_names(marks)) == 9
    assert f"too short: {quoted(names(12)[3:8])} and 4 more (3 colours for 12 groups of the column g)." in said[0]


def test_the_names_are_those_of_the_legend():
    labelled = manual(["red"], labels={"t00": "First", "t01": "Second type", "t02": "Third"})
    assert "too short: 'Second type', 'Third' (1 colour for 3 groups of the column g)." in draw(table(names(3)), bars("fill", labelled))[1][0]


def test_a_list_by_name_says_so():
    said = draw(table(names(3)), bars("fill", manual({"t00": "red"})))[1][0]
    assert "Shown in grey, because the list of colours does not name them: 't01', 't02' (no colour for 2 of 3 groups of the column g)." in said


def test_that_grey_also_means_a_missing_value_is_under_the_figure_when_no_row_has_one():
    two = draw(table(names(5)), bars(palette="three"))[1][0]
    assert "Grey is also the colour of a missing value, and colour does not tell these groups apart." in two
    one = draw(table(names(4)), bars(palette="three"))[1][0]
    assert "Grey is also the colour of a missing value." in one and "tell these groups apart" not in one


def test_the_rows_with_no_value_are_said_to_have_the_same_grey_only_when_there_are_some():
    with_missing = draw(table(names(5) + [None]), bars(palette="three"))[1][0]
    assert ("The rows with no value in the column g are grey too: colour does not tell these groups apart, nor tell them from the rows with no value."
            in with_missing)
    assert "'t03', 't04' (3 colours for 5 groups" in with_missing, "a missing value is not a group"
    one = draw(table(names(4) + [None]), bars(palette="three"))[1][0]
    assert "The rows with no value in the column g are grey too: colour does not tell them from this group." in one
    assert "no value in the column" not in draw(table(names(5)), bars(palette="three"))[1][0]


def test_another_colour_for_a_missing_value_is_named_as_it_is_written():
    said = draw(table(names(3)), bars("fill", manual(["red"], na_value="black")))[1][0]
    assert "Shown in black, because the list of colours is too short" in said and "grey" not in said.lower()


def test_a_scale_that_keeps_the_place_of_an_absent_category_counts_the_groups_the_figure_has():
    df = table(names(5)[1:]).with_columns(pl.col("g").cast(pl.Enum(names(5))))
    marks, said = draw(df, bars("fill", manual(["red", "blue", "green"], drop=False)))
    assert grey_names(marks) == ["t03", "t04"]
    assert "'t03', 't04' (3 colours for 4 groups of the column g)." in said[0]


@pytest.mark.parametrize("spec", [
    bars(palette="three"),
    bars("fill", manual({"t00": "red", "t01": "blue", "t02": "green"})),
    bars("fill", manual(["red", "blue", "green"])),
    bars(),
    bars(palette="viridis"),
])
def test_no_sentence_when_every_group_has_a_colour(spec):
    marks, said = draw(table(names(3) + [None]), spec)
    assert said == []


def test_a_column_of_colours_read_as_they_are_is_not_judged():
    spec = bars("fill", {"name": "plotnine_scale_fill_identity"})
    assert draw(table(["red", "blue"]), spec)[1] == []


@pytest.mark.parametrize("layer", [
    {"name": "plotnine_scale_fill_brewer", "params": {"type": "qual", "palette": "Set1"}},
    manual(["red", "blue"]),
    manual({"t00": "red"}),
])
def test_a_palette_is_not_named_when_the_plot_draws_a_scale_of_its_own(layer):
    """The palette of plot_defaults is not the list that is drawn: the sentence names the fill scale."""
    plot = VizFactory(palette_registry=THREE).render(table(names(12)), {"plot_defaults": {"palette": "three"}, "plots": {"p": bars("fill", layer)}}, "p")
    said = [warning.problem for warning in plot_warnings(plot) if _left_out(warning.problem)]
    assert len(said) == 1 and "'three'" not in f"{said[0]} {plot_warnings(plot)[0].fix}", said


def test_a_palette_is_named_when_the_app_added_its_scale():
    plot = VizFactory(palette_registry=THREE).render(table(names(7)), {"plots": {"p": bars(palette="three")}}, "p")
    assert "The colours are those of the palette 'three'." in plot_warnings(plot)[0].fix


def test_names_with_commas_and_apostrophes_stay_apart_and_a_long_name_is_shortened():
    odd = ["a0", "a1", "a2", "b, c", "d's e", "f" * 200]
    _marks, said = draw(table(odd), bars(palette="three"))
    assert """'b, c', "d's e", '""" + "f" * 57 + "...' (" in said[0], said
    assert "f" * 58 not in said[0]


def test_the_figure_and_the_groups_are_said_first():
    """The Alerts panel of HOME shows the first lines: the figure, what is grey, why and which stand there."""
    _marks, said = draw(table(names(5)), bars(palette="three"))
    assert said[0].startswith("Plot 'p': Shown in grey, because the list of colours is too short: 't03', 't04' "), said[0]
