"""An empty cell in the column of size, shape, line type or transparency: the plot is refused in plain words, and the advice draws it.

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py (empty_look_words, Watch.widths), libs/viz_factory/src/viz_factory/checked_plot.py
# @end_deps
"""
import matplotlib
import polars as pl
import pytest
from matplotlib import pyplot as plt
from plot_rows_cases import layer, make
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
from viz_factory.rows_not_drawn import rows_not_drawn
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

# three groups of four rows; `num` and `cat` are the same within a group
TABLE = pl.DataFrame({"x": [float(i) for i in range(12)], "y": [float((i * 5) % 11) for i in range(12)], "g": ["a", "b", "c"] * 4,
                      "num": [1.0, 2.0, 3.0] * 4, "cat": ["p", "q", "r"] * 4, "lo": [0.0] * 12, "hi": [20.0] * 12})
BOX = {"x": "g", "y": "y"}
POINT = {"x": "x", "y": "y"}
CROSSBAR = {"x": "x", "y": "y", "ymin": "lo", "ymax": "hi"}
GROUP_A = [0, 3, 6, 9]


def holed(column, rows):
    values = TABLE[column].to_list()
    for row in rows:
        values[row] = None
    return TABLE.with_columns(pl.Series(column, values, dtype=TABLE[column].dtype))


def draw(table, mapping, *layers):
    plot = VizFactory().render(table.lazy(), {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}, "p")
    draw_checked(plot, "p")
    plt.close("all")


def refusal(table, mapping, *layers) -> str:
    with pytest.raises(VisualizationError) as failure:
        draw(table, mapping, *layers)
    return str(failure.value)


CASES = [
    ("size", "num", "geom_boxplot", BOX, "0.5", "plotnine_scale_size_continuous"),
    ("size", "num", "geom_violin", BOX, "0.5", "plotnine_scale_size_continuous"),
    ("size", "num", "geom_crossbar", CROSSBAR, "0.5", "plotnine_scale_size_continuous"),
    ("shape", "cat", "geom_point", POINT, "x", "plotnine_scale_shape_discrete"),
    ("linetype", "cat", "geom_line", POINT, "dotted", "plotnine_scale_linetype_discrete"),
    ("linetype", "cat", "geom_boxplot", BOX, "dotted", "plotnine_scale_linetype_discrete"),
    ("alpha", "num", "geom_point", POINT, "0.3", "plotnine_scale_alpha_continuous"),
    ("alpha", "num", "geom_boxplot", BOX, "0.3", "plotnine_scale_alpha_continuous"),
]


@pytest.mark.parametrize("look, column, geom, mapping, na_value, scale", CASES, ids=[f"{c[2]}-{c[0]}" for c in CASES])
@pytest.mark.parametrize("rows", [[3], GROUP_A], ids=["one-row", "a-group"])
def test_an_empty_cell_is_refused_in_plain_words(look, column, geom, mapping, na_value, scale, rows):
    said = refusal(holed(column, rows), {**mapping, look: column}, layer(geom))
    words = {"linetype": "line type", "alpha": "transparency"}.get(look, look)
    assert f"the column '{column}' is the {words} of the figure, and it has no value in {len(rows)} of 12 rows" in said
    assert f"{scale} with na_value: {na_value}" in said
    assert f"take {look} out of the mapping" in said
    assert "or fill them in your data file if they are empty there" in said
    assert "Error" not in said and "documentation" not in said


@pytest.mark.parametrize("look, column, geom, mapping, na_value, scale", CASES, ids=[f"{c[2]}-{c[0]}" for c in CASES])
def test_the_advice_draws_the_figure(look, column, geom, mapping, na_value, scale):
    value = na_value if look in ("shape", "linetype") else float(na_value)
    draw(holed(column, GROUP_A), {**mapping, look: column}, layer(geom), layer(scale.removeprefix("plotnine_"), na_value=value))


def test_the_groups_of_the_empty_rows_are_named():
    said = refusal(holed("num", GROUP_A), {**BOX, "size": "num"}, layer("geom_boxplot"))
    assert "(g: 'a')" in said


@pytest.mark.parametrize("geom, mapping", [("geom_boxplot", BOX), ("geom_violin", BOX), ("geom_crossbar", CROSSBAR)])
def test_the_same_figure_without_an_empty_cell_is_drawn(geom, mapping):
    draw(TABLE, {**mapping, "size": "num"}, layer(geom))


@pytest.mark.parametrize("geom, mapping", [("geom_tile", POINT), ("geom_point", POINT), ("geom_col", POINT)])
def test_a_shape_that_keeps_what_it_says_without_a_width_is_drawn(geom, mapping):
    draw(holed("num", GROUP_A), {**mapping, "size": "num"}, layer(geom, color="black"))


@pytest.mark.parametrize("geom, mapping", [("geom_boxplot", BOX), ("geom_violin", BOX), ("geom_crossbar", CROSSBAR)])
def test_a_value_that_the_scale_gives_no_size_is_named_as_the_cause(geom, mapping):
    said = refusal(TABLE, {**mapping, "size": "cat"}, layer(geom), layer("scale_size_discrete", limits=["q", "r"]))
    assert "the scale of size gives no size to some values of 'cat'" in said


# a scale that names marks says itself what it lacks; one of the two speaks, never both and never none
SPEAKERS = [("shape", "geom_point", POINT, ["o", "s", "^"]), ("linetype", "geom_line", POINT, ["solid", "dashed", "dotted"]),
            ("linetype", "geom_boxplot", BOX, ["solid", "dashed", "dotted"]), ("linetype", "geom_crossbar", CROSSBAR, ["solid", "dashed", "dotted"]),
            ("size", "geom_point", POINT, [1.0, 2.0, 3.0]), ("size", "geom_boxplot", BOX, [1.0, 2.0, 3.0]), ("size", "geom_violin", BOX, [1.0, 2.0, 3.0]),
            ("size", "geom_crossbar", CROSSBAR, [1.0, 2.0, 3.0]), ("alpha", "geom_point", POINT, [0.3, 0.6, 1.0]), ("alpha", "geom_boxplot", BOX, [0.3, 0.6, 1.0])]
NAMING = {"by-name": lambda marks: {"values": dict(zip("pqr", marks))}, "a-list": lambda marks: {"values": marks}, "a-long-list": lambda marks: {"values": marks + marks[:1]},
          "a-short-list": lambda marks: {"values": marks[:2]}, "by-name-with-limits": lambda marks: {"values": marks, "limits": ["p", "q", "r"]},
          "one-name-less": lambda marks: {"values": dict(zip("pq", marks))}}


@pytest.mark.parametrize("given", list(NAMING))
@pytest.mark.parametrize("look, geom, mapping, marks", SPEAKERS, ids=[f"{c[1]}-{c[0]}" for c in SPEAKERS])
def test_a_scale_that_names_marks_says_what_it_lacks_or_shows_the_empty_cells(look, geom, mapping, marks, given):
    params, table, mapped = NAMING[given](marks), holed("cat", GROUP_A), {**mapping, look: "cat"}
    scale = f"scale_{look}_manual"
    if not (geom == "geom_line" and look == "size"):
        try:
            draw(table, mapped, layer(geom), layer(scale, **params))
        except VisualizationError as error:
            said = str(error)
            assert f"the {look} scale " in said and "it has no value in" not in said, said
            assert ("'r'" in said) if given == "one-name-less" else "na_value" in said, said   # a value with no name may be told first, on its own
        else:
            assert given == "by-name-with-limits" and geom in ("geom_point",), "a figure with an empty cell and no mark for it is refused"
    if given == "one-name-less":
        params = {"values": dict(zip("pqr", marks))}
    draw(table, mapped, layer(geom), layer(scale, **params, na_value=marks[0]))   # the remedy, followed


UNNAMING = [("discrete", {}), ("discrete", {"limits": ["q", "r"]}), ("discrete", {"breaks": ["q"]})]


@pytest.mark.parametrize("kind, params", UNNAMING, ids=["plain", "limits", "breaks"])
@pytest.mark.parametrize("look, geom, mapping, marks", SPEAKERS, ids=[f"{c[1]}-{c[0]}" for c in SPEAKERS])
def test_a_scale_that_names_no_marks_leaves_the_words_about_the_empty_cells(look, geom, mapping, marks, kind, params):
    table, mapped, scale = holed("cat", GROUP_A), {**mapping, look: "cat"}, f"scale_{look}_{kind}"
    try:
        draw(table, mapped, layer(geom), layer(scale, **params))
    except VisualizationError as error:
        assert "it has no value in 4 of 12 rows" in str(error), str(error)
    draw(table, mapped, layer(geom), layer(scale, **params, na_value=marks[0]))   # the remedy, followed


def test_a_failure_that_the_empty_cells_do_not_cause_is_not_blamed_on_them():
    """An area cannot vary in transparency, with or without empty cells."""
    said = refusal(holed("num", [3]), {**POINT, "alpha": "num"}, layer("geom_area"))
    assert "cannot vary" in said and "has no value" not in said


def test_every_cell_empty_is_refused_in_the_same_words():
    said = refusal(holed("cat", list(range(12))), {**POINT, "shape": "cat"}, layer("geom_point"))
    assert "it has no value in 12 of 12 rows" in said


# rows that have no y draw nothing with or without the look: an empty cell of the look in them changes no picture
NO_PLACE = pl.DataFrame({"x": [1.0, 2.0, 3.0], "y": [None] * 3, "g": ["a", "b", "c"], "num": [None] * 3, "cat": [None] * 3, "lo": [0.0] * 3, "hi": [20.0] * 3},
                        schema=TABLE.schema)
CROSSBAR_ON_Y = {"x": "x", "y": "y", "ymin": "y", "ymax": "hi"}


@pytest.mark.parametrize("geom, mapping", [("geom_boxplot", BOX), ("geom_violin", BOX), ("geom_crossbar", CROSSBAR), ("geom_crossbar", CROSSBAR_ON_Y)],
                         ids=["boxplot", "violin", "crossbar", "crossbar-from-y"])
def test_an_empty_size_in_rows_that_draw_nothing_is_not_refused(geom, mapping):
    draw(pl.concat([TABLE, NO_PLACE]), {**mapping, "size": "num"}, layer(geom))


def test_the_rows_that_draw_nothing_are_still_told_as_not_drawn():
    plot = make(pl.concat([TABLE, NO_PLACE]), {**CROSSBAR_ON_Y, "size": "num"}, layer("geom_crossbar"))
    losses = rows_not_drawn(plot).layers[0].losses
    assert sorted(row for loss in losses for row in loss.rows) == [12, 13, 14]
