"""A text where plotnine takes a list is refused (D-0051, ADR-106 V3 and V4): `limits: abc` was read letter by letter and a wrong picture drawn without a word.

The set of parameters that take a list and no text is READ from plotnine's annotation of each parameter (`parameters.list_only_parameters`), never written by
hand; the recipe check and the plot factory judge a written value with the same function (`utils.list_params`). This file tests the reading, the factory
and the texts that plotnine means, which must stay allowed. The recipe check and the app's catalogue: `app/tests/test_text_where_a_list_is_meant_recipe.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_text_where_a_list_is_meant.py -q
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from viz_factory.arguments import list_only_arguments, list_only_catalog
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"g": ["a", "b", "c", "a"], "h": ["u", "v", "u", "v"], "v": [1.0, 2.0, 3.0, 4.0], "w": [2.0, 1.0, 4.0, 3.0]})


def draw(layers, mapping=None, df=DF):
    spec = {"mapping": mapping or {"x": "g", "y": "v"}, "layers": layers}
    plot = VizFactory(random_state=0).render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p")
    import matplotlib.pyplot as plt
    figure = plot.draw()
    plt.close(figure)


COL = [{"name": "plotnine_geom_col"}]


def with_layer(name, **params):
    return COL + [{"name": name, "params": params}]


# -- what is read from plotnine

@pytest.mark.parametrize("component, parameter", [
    ("plotnine_scale_x_discrete", "limits"), ("plotnine_scale_x_discrete", "breaks"), ("plotnine_scale_x_discrete", "labels"),
    ("plotnine_scale_x_continuous", "breaks"), ("plotnine_scale_x_continuous", "minor_breaks"), ("plotnine_scale_x_continuous", "limits"),
    ("plotnine_scale_x_continuous", "aesthetics"), ("plotnine_scale_fill_manual", "values"), ("plotnine_scale_color_gradientn", "colors"),
    ("plotnine_scale_size_continuous", "range"), ("plotnine_facet_grid", "margins"),
])
def test_the_parameters_that_take_a_list_and_no_text_are_read_from_plotnine(component, parameter):
    assert parameter in list_only_arguments(component)


@pytest.mark.parametrize("component, parameter", [
    ("plotnine_facet_wrap", "facets"),              # `str | Sequence[str]`: a name of a column is a text
    ("plotnine_facet_grid", "rows"),
    ("plotnine_facet_grid", "cols"),
    ("plotnine_scale_x_datetime", "breaks"),        # plotnine's code reads a text such as "1 month" (isinstance(self.breaks, str))
    ("plotnine_scale_x_datetime", "labels"),
    ("plotnine_scale_x_datetime", "minor_breaks"),
    ("plotnine_scale_x_datetime", "date_breaks"),   # `str | None`
    ("plotnine_scale_x_continuous", "trans"),       # `trans | str | Type[trans] | None`
    ("plotnine_annotate", "x"),                     # `float | list[float]`: a text may be a value of a discrete axis, the annotation does not say
    ("plotnine_annotate", "geom"),
    ("plotnine_geom_point", "color"),               # a layer has no parameter annotation
    ("plotnine_theme_bw", "base_size"),
])
def test_texts_that_plotnine_means_are_not_in_the_set(component, parameter):
    assert parameter not in list_only_arguments(component)


def test_a_layer_has_no_list_only_parameter_and_the_catalogue_is_plain_data():
    assert list_only_arguments("plotnine_geom_point") == frozenset()
    catalogue = list_only_catalog()
    assert "plotnine_geom_point" not in catalogue and catalogue["plotnine_scale_x_discrete"] == sorted(list_only_arguments("plotnine_scale_x_discrete"))


def test_an_unknown_component_is_a_key_error():
    with pytest.raises(KeyError):
        list_only_arguments("plotnine_not_a_component")


# -- the plot factory refuses the text and says how to write it

@pytest.mark.parametrize("name, key", [
    ("plotnine_scale_x_discrete", "limits"), ("plotnine_scale_x_discrete", "breaks"), ("plotnine_scale_x_discrete", "labels"),
    ("modif_scale_fill_hue", "limits"),
])
def test_a_text_for_a_list_is_refused_naming_component_parameter_value_and_the_way_to_write_it(name, key):
    with pytest.raises(VisualizationError) as raised:
        draw(with_layer(name, **{key: "abc"}), mapping={"x": "g", "y": "v", "fill": "h"})
    text = str(raised.value)
    way = 'labels: {<value 1>: "name 1"' if key == "labels" else f"{key}: [abc]"   # a list of names is refused too (item 557)
    assert name in text and key in text and "'abc'" in text and way in text, text


def test_a_text_that_needs_quotes_in_a_list_is_shown_quoted():
    with pytest.raises(VisualizationError) as raised:
        draw(with_layer("plotnine_scale_x_discrete", limits="a, b"))
    assert 'limits: ["a, b"]' in str(raised.value)


def test_the_same_check_stops_a_text_in_a_batched_or_scale_of_another_kind():
    with pytest.raises(VisualizationError):
        draw(with_layer("plotnine_scale_fill_manual", values="red"), mapping={"x": "g", "y": "v", "fill": "h"})
    with pytest.raises(VisualizationError):
        draw([{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_x_continuous", "params": {"breaks": "abc"}}], mapping={"x": "v", "y": "w"})


# -- what stays as before

@pytest.mark.parametrize("layers, mapping", [
    (with_layer("plotnine_scale_x_discrete", limits=["c", "b", "a"]), None),
    ([{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_x_discrete", "params": {"breaks": ["a"]}}], {"x": "g", "y": "v"}),    # a list with one item
    (with_layer("plotnine_scale_x_discrete", limits=None), None),                       # null
    (with_layer("plotnine_scale_x_discrete", breaks=True), None),                       # yes or no
    (with_layer("plotnine_scale_x_discrete", labels={"a": "A"}), None),                 # a mapping
    (COL + [{"name": "plotnine_scale_y_continuous", "params": {"limits": [0, 5]}}], None),
    (COL + [{"name": "plotnine_scale_y_continuous", "params": {"breaks": [1, 2, 3]}}], None),
    (COL + [{"name": "plotnine_scale_y_continuous", "params": {"trans": "sqrt"}}], None),     # a text plotnine means
    (COL + [{"name": "plotnine_facet_wrap", "params": {"facets": "h"}}], None),               # a text plotnine means
    (COL + [{"name": "plotnine_scale_y_continuous", "params": {"name": "Value"}}], None),
])
def test_what_plotnine_accepts_still_draws(layers, mapping):
    draw(layers, mapping)


def test_a_date_scale_keeps_its_text_breaks():
    frame = pl.DataFrame({"d": [__import__("datetime").date(2024, m, 1) for m in (1, 2, 3, 4)], "v": [1.0, 2.0, 3.0, 4.0]})
    draw([{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_x_datetime", "params": {"date_breaks": "1 month"}}], {"x": "d", "y": "v"}, frame)
    draw([{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_x_datetime", "params": {"breaks": "1 month"}}], {"x": "d", "y": "v"}, frame)


TRICKY = ["abc", "2020", "1.10", "yes", "no", "on", "off", "null", "~", "2024-01-01", "-", "a, b", "a: b", "#x", "[x]", "say \"hi\"", "it's", "back\\slash", "ä ö", " pad ", "", "0x10", "1e3", "true"]


@pytest.mark.parametrize("value", TRICKY)
def test_the_advice_gives_back_the_same_text_when_it_is_copied_into_the_recipe(value):
    """YAML reads 2020 as a number, yes as a boolean, 2024-01-01 as a date: the advice must not change the type of the text it advises."""
    import yaml
    from utils.list_params import text_for_list
    _, fix = text_for_list("c", "limits", value, ["limits"])
    assert fix.startswith("write ")
    assert yaml.safe_load(fix.removeprefix("write ")) == {"limits": [value]}


# -- plotnine_lims: the arguments are free names, one per aesthetic

LIMS_AESTHETICS = ["alpha", "color", "fill", "linetype", "shape", "size", "stroke", "x", "y"]


def test_every_aesthetic_of_plotnine_lims_takes_a_list_and_no_text():
    assert sorted(list_only_arguments("plotnine_lims")) == LIMS_AESTHETICS


@pytest.mark.parametrize("aesthetic", LIMS_AESTHETICS)
def test_a_text_in_plotnine_lims_is_refused_at_the_render(aesthetic):
    """`x: "cb"` on a, b, c drew c and b and left a out without a word."""
    with pytest.raises(VisualizationError) as caught:
        draw(with_layer("plotnine_lims", **{aesthetic: "cb"}))
    said = str(caught.value)
    assert f"{aesthetic} is the text 'cb', but plotnine_lims takes a list there" in said
    assert not caught.value.pipeline_error.reference, "no page explains this: none is named"
    assert "[cb]" not in said


def test_a_list_in_plotnine_lims_is_drawn():
    draw(with_layer("plotnine_lims", x=["c", "b", "a"]))
