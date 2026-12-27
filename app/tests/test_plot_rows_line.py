"""The line under a figure (`app/shared/plot_rows_line.py`, PLOT-ROWS-NOT-DRAWN S2): the numbers, the causes and the words.

The split into "the table has no line for them" and "empty in the data" is tried with hand-made origins on a plot whose
marker column says which rows were added, and the origins themselves on the demo recipe with the engine's plan.
"""
from pathlib import Path

import polars as pl
import pytest

from app.modules.gallery_examples import _build
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.shared.engines import PlotEngines
from app.shared.plot_rows_line import NOT_COUNTED, Origin, column_origins, has_no_row, plot_lines, sentences
from assets.scripts import recipe_pictures
from utils.id_completion import resolve_markers
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from viz_factory.rows_not_drawn import PlotCount
from viz_factory.viz_factory import VizFactory

ROOT = Path(__file__).resolve().parents[2]
XY = {"x": "x", "y": "y"}
FIVE = {"x": [1.0, 2.0, 3.0, 4.0, 5.0], "y": [1.0, None, None, None, 5.0]}


def _plot(data, mapping, layers):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": layers}}}
    return VizFactory().render(pl.DataFrame(data, strict=False).lazy(), recipe, "p")


def _layer(geom, **params):
    return {"name": f"plotnine_geom_{geom}", "params": params}


def _texts(plot, origins_of=None):
    return [line.text for line in plot_lines(plot, origins_of)]


def test_a_figure_that_draws_every_row_has_no_line():
    assert plot_lines(_plot({"x": [1.0, 2.0], "y": [1.0, 2.0]}, XY, [_layer("point")])) == []


def test_the_line_gives_the_rows_it_is_about():
    [line] = plot_lines(_plot(FIVE, XY, [_layer("point")]))
    assert line.text == "3 of 5 rows are not drawn: they have no value in the column y." and line.rows == (1, 2, 3)


def test_the_empty_values_are_split_and_the_parts_add_up():
    data = {**FIVE, "B_added": [False, True, False, None, False]}
    asked = []

    def origins_of(columns):
        asked.append(columns)
        return {"y": Origin("table", "B", "B_added")}

    assert _texts(_plot(data, XY, [_layer("point")]), origins_of) == [
        "3 of 5 rows are not drawn: they have no value in the column y. 1 of them: table B has no line for it (a line was added there to complete the ids). "
        "1 is empty in the data. 1 has no value because a step of the recipe gives none."]
    assert asked == [("y",)]


def test_measured_rows_of_a_joined_table_are_not_said_to_be_added():
    """T has 3 measured rows for s1 (2) and s3; the metadata has no line for them (lines added there by the completion, so `age` is empty)."""
    data = {"sample_id": ["s1", "s1", "s3", "s2"], "score": [1.0, 2.0, 3.0, 4.0], "age": [None, None, None, 30.0], "metadata_schema_not_in_original_data": [True, True, True, False]}
    origins = lambda columns: {"age": Origin("table", "metadata_schema", "metadata_schema_not_in_original_data")}
    assert _texts(_plot(data, {"x": "score", "y": "age"}, [_layer("point")]), origins) == [
        "3 of 4 rows are not drawn: they have no value in the column age. 3 of them: table metadata_schema has no line for them (a line was added there to complete the ids)."]


@pytest.mark.parametrize("origin, detail", [
    (Origin("step"), " 3 have no value because a step of the recipe gives none."),
    (Origin("unknown"), ""),
    (Origin("table", "B", "not_in_this_table"), ""),
])
def test_no_split_is_guessed(origin, detail):
    assert _texts(_plot(FIVE, XY, [_layer("point")]), lambda columns: {"y": origin}) == [
        "3 of 5 rows are not drawn: they have no value in the column y." + detail]


def test_origins_are_not_asked_when_no_value_is_empty():
    plot = _plot({"x": [1.0, 2.0, 30.0], "y": [1.0, 2.0, 3.0]}, XY,
                 [_layer("point"), {"name": "plotnine_lims", "params": {"x": [0, 10]}}])
    assert _texts(plot, lambda columns: pytest.fail("asked")) == [
        "1 of 3 rows is not drawn: it is outside the axis limits you set. Check the limits in the recipe."]


@pytest.mark.parametrize("geom, text", [
    ("line", "1 row has no value in the column y: the line is broken there."),
    ("area", "1 row has no value in the column y: the area is drawn straight across them."),
    ("smooth", "1 row has no value in the column y: the curve is calculated without it."),
])
def test_an_empty_value_in_a_line_an_area_or_a_curve_has_its_own_words(geom, text):
    data = {"x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0], "y": [1.0, 2.0, None, 4.0, 3.0, 5.0]}
    extra = {"method": "lm"} if geom == "smooth" else {}
    assert _texts(_plot(data, XY, [_layer(geom, **extra)])) == [text]


def test_a_statistic_says_not_used():
    assert _texts(_plot(FIVE, XY, [_layer("boxplot")])) == ["3 of 5 rows are not used: they have no value in the column y."]


def test_a_group_left_out_is_named_and_more_than_five_are_counted():
    groups = ["A"] * 5 + list("BCDEFGH")
    data = {"c": groups, "y": [1.0, 2.0, 3.0, 4.0, 5.0] + [1.0] * 7}
    assert _texts(_plot(data, {"x": "c", "y": "y"}, [_layer("violin")])) == [
        "7 of 12 rows are not used: the groups B, C, D, E, F and 2 others have only one value each, too few for this shape."]


def test_each_layer_is_named_when_the_layers_lose_different_rows_and_said_once_when_the_same():
    data = {"x": [1.0, 2.0, 3.0], "y": [1.0, None, 3.0], "t": ["a", "b", None]}
    different = _texts(_plot(data, {**XY, "label": "t"}, [_layer("point"), _layer("text")]))
    assert different == ["Point (layer 1): 1 of 3 rows is not drawn: it has no value in the column y.",
                         "Text (layer 2): 2 of 3 rows are not drawn: 1 has no value in the column t; 1 has no value in the column y."]
    same = _texts(_plot(data, XY, [_layer("point"), _layer("point")]))
    assert same == ["1 of 3 rows is not drawn: it has no value in the column y."]
    named = _texts(_plot(data, XY, [_layer("point"), _layer("line")]))
    assert [t.split(":")[0] for t in named] == ["Point (layer 1)", "Line (layer 2)"]


def test_na_rm_silences_its_own_layer_only():
    assert plot_lines(_plot(FIVE, XY, [_layer("point", na_rm=True)])) == []
    assert _texts(_plot(FIVE, XY, [_layer("point", na_rm=True), _layer("point")])) == [
        "Point (layer 2): 3 of 5 rows are not drawn: they have no value in the column y."]


@pytest.mark.parametrize("se, lines", [
    (True, ["No band around the trend line of the group A: it has 2 rows, too few to calculate one."]),
    (False, []),
])
def test_a_trend_line_of_two_rows_says_that_it_has_no_band(se, lines):
    data = {"x": [1.0, 2.0, 1.0, 2.0, 3.0], "y": [1.0, 3.0, 2.0, 4.0, 3.0], "g": ["A", "A", "B", "B", "B"]}
    assert _texts(_plot(data, {"x": "x", "y": "y", "color": "g"}, [_layer("smooth", method="lm", se=se)])) == lines


def test_a_count_that_could_not_be_made_is_said():
    [line] = sentences(PlotCount(known=False, why_unknown="because", rows=3), None)
    assert line.text == f"{NOT_COUNTED} Reason: because."


def test_the_origins_of_the_columns_of_the_demo():
    clear_data_analysis_recipe_cache()
    recipes = ROOT / "testing" / "recipes"
    loaded = load_data_analysis_recipe(recipes / "1_test_data_ST22_dummy.yaml")
    graph = build_graph(loaded.raw)
    plans = compose_plan_book(DataOrchestrator(recipes), "1_test_data_ST22_dummy", loaded, graph)
    markers = resolve_markers(loaded.raw)
    found = column_origins(graph, plans, markers, "T1:ST22_Anchor", ["source", "sample_id", "no_such_column"])
    formula = column_origins(graph, plans, markers, "T1:ResFinder", ["identity"])   # the anchor keeps no column of ResFinder
    clear_data_analysis_recipe_cache()
    assert found["source"] == Origin("table", "metadata_schema", markers["metadata_schema"][0])   # through two joins, unchanged
    assert formula["identity"] == Origin("step")    # recomputed by a formula
    assert found["sample_id"] == Origin("step")     # the join key comes from every table that was joined on it
    assert found["no_such_column"] == Origin("unknown")


def test_the_shipped_figures_have_no_line(tmp_path, monkeypatch):
    """No figure that ships leaves a row out: every recipe plot and every Gallery example says nothing."""
    original = PlotEngines.render
    said, seen = {}, []

    def render_and_ask(self, df, recipe, plot_id, **arguments):
        plot = original(self, df, recipe, plot_id, **arguments)
        seen.append(plot_id)
        lines = plot_lines(plot)
        if lines:
            said[plot_id] = [line.text for line in lines]
        return plot

    monkeypatch.setattr(PlotEngines, "render", render_and_ask)
    recipes, _ = recipe_pictures.discover([ROOT / folder for folder in recipe_pictures.DEFAULT_RECIPE_DIRS])
    palettes = recipe_pictures.load_palettes(ROOT / recipe_pictures.DEFAULT_PALETTES)
    for recipe_id, path in recipes:
        recipe_pictures.draw_recipe(recipe_id, path, palettes, tmp_path, recipe_pictures.DEFAULT_SIZE, 1)
    of_recipes = len(seen)
    for folder in sorted((ROOT / "assets" / "gallery_data").iterdir()):
        if (folder / "data_analysis_recipe.yaml").is_file():
            raw, plot_id, table = _build(folder, tmp_path / folder.name)
            PlotEngines().render(table.lazy(), raw, plot_id)
    assert said == {}
    assert of_recipes >= 20 and len(seen) - of_recipes >= 30, (of_recipes, len(seen))   # the plots were really drawn
    clear_data_analysis_recipe_cache()


DAY = [__import__("datetime").date(2020, 1, day) for day in (1, 2, 3)]


LM = {"name": "plotnine_geom_smooth", "params": {"method": "lm"}}


def _alone(of: str) -> str:
    return f"1 of 4 rows is not used: {of} only one value, too few for this shape."


@pytest.mark.parametrize("x", [[2020, 2021, 2022, 2020], [*DAY, DAY[0]]], ids=["whole_number", "date"])
def test_a_number_or_a_date_on_x_is_not_part_of_a_group_name(x):
    data = {"x": x, "y": [1.0, 3.0, 2.0, 4.0], "g": ["a", "a", "a", "b"]}
    assert _texts(_plot(data, {**XY, "color": "g"}, [LM])) == [_alone("the group b has")]


def test_the_measured_value_of_a_density_is_not_part_of_a_group_name():
    data = {"x": [1, 2, 3, 5], "g": ["a", "a", "a", "b"]}
    assert _texts(_plot(data, {"x": "x", "color": "g"}, [_layer("density")])) == [_alone("the group b has")]


def test_a_text_x_splits_the_groups_and_is_part_of_the_name():
    data = {"x": ["u", "u", "u", "v"], "y": [1.0, 2.0, 3.0, 4.0]}
    assert _texts(_plot(data, XY, [_layer("violin")])) == [_alone("the group v has")]


def test_a_group_with_too_few_rows_for_a_band_is_named_without_the_x():
    data = {"x": [2020, 2021, 2022, 2023, 2020, 2021], "y": [1.0, 3.0, 2.0, 4.0, 1.0, 2.0], "g": [*"aaaa", *"bb"]}
    assert _texts(_plot(data, {**XY, "color": "g"}, [LM])) == [
        "No band around the trend line of the group b: it has 2 rows, too few to calculate one."]


def test_a_group_that_is_small_in_one_panel_only_is_named_with_the_panel():
    data = {"x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 2.0, 3.0, 4.0], "g": ["a"] * 4, "v": ["u", "u", "u", "w"]}
    facet = {"name": "plotnine_facet_wrap", "params": {"facets": ["v"]}}
    assert _texts(_plot(data, {**XY, "color": "g"}, [LM, facet])) == [
        _alone("the group a in the panel v = w has")]
    assert _texts(_plot(data, XY, [LM, facet])) == [_alone("a group in the panel v = w has")]


def _broken(*args, **kwargs):
    raise RuntimeError("injected")


@pytest.mark.parametrize("function", ["rnd.nothing_can_be_lost", "rnd.rows_not_drawn", "sentences", "_of_layer",
                                      "_of_losses", "_cause_alone", "_split_detail"])
def test_a_failure_of_the_count_or_of_the_words_gives_a_line_and_never_an_error(monkeypatch, caplog, function):
    plot = _plot(FIVE, XY, [_layer("point")])
    monkeypatch.setattr(f"app.shared.plot_rows_line.{function}", _broken)
    [line] = plot_lines(plot)
    assert line.text == f"{NOT_COUNTED} Reason: the count failed inside the app."
    assert line.why_not_counted == "RuntimeError" and "injected" in caplog.text      # the record has the kind, the log the text


def test_a_failure_of_the_group_names_gives_a_line_too(monkeypatch):
    data = {"x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 2.0, 3.0, 4.0], "g": ["a", "a", "a", "b"]}
    plot = _plot(data, {**XY, "color": "g"}, [LM])
    monkeypatch.setattr("app.shared.plot_rows_line._group_names", _broken)
    assert [line.why_not_counted for line in plot_lines(plot)] == ["RuntimeError"]


def test_a_count_that_cannot_be_trusted_records_its_reason():
    plot = _plot(FIVE, XY, [_layer("point")])
    [line] = sentences(PlotCount(known=False, why_unknown="not studied"), plot)
    assert line.why_not_counted == "not studied"


def test_a_group_with_an_empty_value_is_named_empty():
    data = {"x": [1.0, 2.0, 3.0, 4.0], "y": [1.0, 3.0, 2.0, 4.0], "g": ["a", "a", "a", None]}
    assert _texts(_plot(data, {**XY, "color": "g"}, [LM])) == [_alone("the group (empty) has")]


@pytest.mark.parametrize("data, mapping, layer, name", [
    ({"x": ["u", "u", "u", "v"], "y": [1.0, 2.0, 3.0, 4.0]}, {**XY, "fill": "x"}, "violin", "v"),
    ({"x": [1, 2, 3, 5], "g": ["a", "a", "a", "b"]}, {"x": "x", "color": "g", "fill": "g"}, "density", "b"),
    ({"x": ["u", "u", "u", "v"], "y": [1.0, 2.0, 3.0, 4.0], "g": ["u", "u", "u", "v"]}, {**XY, "fill": "g"}, "violin", "v / v"),
], ids=["fill_is_x", "colour_is_fill", "two_columns_with_the_same_words"])
def test_a_column_that_two_looks_hold_is_named_once(data, mapping, layer, name):
    assert _texts(_plot(data, mapping, [_layer(layer)])) == [_alone(f"the group {name} has")]


@pytest.mark.parametrize("facet", [None, "g"])
@pytest.mark.parametrize("layers", [["geom_point"], ["geom_point", "geom_line", "geom_boxplot"]])
def test_a_table_with_no_row_has_no_line_about_rows(facet, layers):
    """Gate of merge 12, N1: the count of an empty table said "could not count ... IndexError". The figure has the sentence of an empty table alone."""
    import pandas as pd
    from plotnine import aes, facet_wrap, geom_boxplot, geom_line, geom_point, ggplot

    geoms = {"geom_point": geom_point, "geom_line": geom_line, "geom_boxplot": geom_boxplot}
    plot = ggplot(pd.DataFrame({"g": pd.Series([], dtype=str), "v": pd.Series([], dtype=float)}), aes("g", "v"))
    for name in layers:
        plot = plot + geoms[name]()
    if facet:
        plot = plot + facet_wrap(facet)
    assert has_no_row(plot) and plot_lines(plot) == []
