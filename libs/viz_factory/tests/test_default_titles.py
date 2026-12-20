"""Default axis and legend titles (D-0892): the column name with underscores written as spaces, for titles only.

A plot whose recipe writes no `labs` shows "mean resistance" and not "mean_resistance"; a title the author writes always wins; tick
values, legend entries and facet labels are data and keep their underscores; a column with no underscore is shown as it is.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_default_titles.py -q
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.text
import polars as pl
import pytest

from viz_factory.plot_config_resolver import default_titles
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({
    "species_name": ["e_coli", "k_pneumoniae", "e_coli", "k_pneumoniae"],
    "mean_resistance": [10.0, 20.0, 30.0, 40.0],
    "drug_class": ["beta_lactam", "beta_lactam", "macrolide_x", "macrolide_x"],
    "year": [2020, 2021, 2022, 2023],
})


def figure(mapping, layers, df=DF):
    recipe = {"plot_engine": "python-plotnine", "plots": {"p": {"mapping": mapping, "layers": layers}}}
    plot = VizFactory().render(df, recipe, "p")
    fig = plot.draw()
    return fig, plot


def texts(fig):
    return [t.get_text() for t in fig.findobj(matplotlib.text.Text) if t.get_text()]


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


POINT = {"name": "plotnine_geom_point", "params": {}}


def test_mapping_values_with_underscores_get_titles_with_spaces_for_every_titled_aesthetic():
    mapping = {"x": "species_name", "y": "mean_resistance", "colour": "drug_class", "fill": "drug_class", "size": "mean_resistance",
               "group": "species_name", "label": "species_name", "ymin": "mean_resistance"}
    assert default_titles(mapping) == {"x": "species name", "y": "mean resistance", "colour": "drug class", "fill": "drug class",
                                       "size": "mean resistance"}   # group, label and the interval ends have no title


def test_a_column_without_an_underscore_needs_no_title_and_a_value_that_is_not_text_is_left_alone():
    assert default_titles({"x": "year", "y": "mean_resistance", "color": None, "fill": 3}) == {"y": "mean resistance"}


def test_a_plot_without_labs_shows_the_titles_with_spaces_on_the_axes_and_the_legend():
    fig, _ = figure({"x": "species_name", "y": "mean_resistance", "color": "drug_class"}, [POINT])
    found = texts(fig)
    assert "species name" in found and "mean resistance" in found and "drug class" in found
    assert "species_name" not in found and "mean_resistance" not in found and "drug_class" not in found


def test_a_title_the_author_writes_wins_over_the_default_and_the_other_default_stays():
    fig, _ = figure({"x": "species_name", "y": "mean_resistance"},
                    [POINT, {"name": "plotnine_labs", "params": {"x": "Species"}}])
    found = texts(fig)
    assert "Species" in found and "mean resistance" in found
    assert "species name" not in found and "species_name" not in found


def test_xlab_and_a_scale_name_also_win_over_the_default():
    fig, _ = figure({"x": "species_name", "y": "mean_resistance"},
                    [POINT, {"name": "modif_xlab", "params": {"label": "Organism"}},
                     {"name": "modif_scale_y_continuous", "params": {"name": "Resistant (%)"}}])
    found = texts(fig)
    assert "Organism" in found and "Resistant (%)" in found
    assert "species name" not in found and "mean resistance" not in found


def test_tick_values_legend_entries_and_facet_labels_keep_their_underscores():
    fig, _ = figure({"x": "species_name", "y": "mean_resistance", "color": "drug_class"},
                    [POINT, {"name": "plotnine_facet_wrap", "params": {"facets": "drug_class"}}])
    found = texts(fig)
    assert "e_coli" in found and "k_pneumoniae" in found      # the ticks of the x axis
    assert "beta_lactam" in found and "macrolide_x" in found   # the facet strips and the legend entries
    assert "e coli" not in found and "beta lactam" not in found


def test_a_column_name_with_no_underscore_is_shown_as_it_is_and_adds_no_step():
    fig, plot = figure({"x": "year", "y": "mean_resistance"}, [POINT])
    assert "year" in texts(fig)
    steps = [s.name for s in plot._sparmvet.steps]
    assert steps.count("default_titles") == 1
    assert plot._sparmvet.steps[steps.index("default_titles")].params == {"y": "mean resistance"}


def test_a_plot_whose_columns_have_no_underscore_gets_no_default_step_at_all():
    df = pl.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
    fig, plot = figure({"x": "a", "y": "b"}, [POINT], df=df)
    assert "default_titles" not in [s.name for s in plot._sparmvet.steps]
    assert "a" in texts(fig) and "b" in texts(fig)


def test_the_data_keep_their_column_names():
    _, plot = figure({"x": "species_name", "y": "mean_resistance"}, [POINT])
    assert list(plot.data.columns) == DF.columns
