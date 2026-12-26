"""What a written list of categories does with a category it does not hold, drawn once for each case.

The good practice page, the Claude helper and current_limits.md say these three things. A sentence there that is not
true makes a scientist rely on a warning that does not come.
"""
import contextlib
import io
import warnings
from pathlib import Path

import matplotlib
import polars as pl
import pytest

from viz_factory.viz_factory import VizFactory, draw_checked, plot_warnings

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[3]
GREY = "#7F7F7F"
DATA = pl.DataFrame({"g": list("abcabc"), "r": list("ppqqrr"), "y": [1.0, 2, 3, 4, 5, 6]})
SHORT_AXIS = ("scale_x_discrete", {"limits": ["a", "b"]})


def draw(mapping, layers):
    spec = {"plots": {"p": {"from": "d", "mapping": mapping,
                            "layers": [{"name": f"plotnine_{name}", "params": params} for name, params in layers]}}}
    with contextlib.redirect_stdout(io.StringIO()), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plot = VizFactory().render(DATA, spec, "p")
        draw_checked(plot)
        said = [warning.problem for warning in plot_warnings(plot)]
        plot._build()
    return plot.layers[0].data, said


@pytest.mark.parametrize("geom", ["geom_col", "geom_tile", "geom_boxplot", "geom_violin"])
def test_a_bar_or_a_calculated_shape_is_refused_and_the_category_is_named(geom):
    with pytest.raises(Exception) as refusal:
        draw({"x": "g", "y": "y"}, [(geom, {}), SHORT_AXIS])
    assert "'c'" in str(refusal.value)


@pytest.mark.parametrize("geom, more", [("geom_point", {}), ("geom_line", {"group": "r"}), ("geom_text", {"label": "r"})])
def test_points_lines_and_text_leave_the_category_out_without_a_word(geom, more):
    data, said = draw({"x": "g", "y": "y", **more}, [(geom, {}), SHORT_AXIS])
    assert int(data["x"].notna().sum()) == 4  # the two rows of "c" are not there
    assert said == []


@pytest.mark.parametrize("geom, role", [("geom_point", "color"), ("geom_line", "color"), ("geom_point", "fill"),
                                        ("geom_col", "fill"), ("geom_boxplot", "fill")])
def test_a_legend_colours_the_category_grey_like_a_missing_value_without_a_word(geom, role):
    data, said = draw({"x": "g", "y": "y", role: "r"},
                      [(geom, {}), (f"scale_{role}_discrete", {"limits": ["p", "q"]})])
    assert GREY in set(data[role])
    assert said == []


@pytest.mark.parametrize("page", ["docs/user_guide/good_practice_recipes.qmd", "config/ui/agents/recipe_agent.md"])
def test_the_page_and_the_helper_say_the_three_cases(page):
    text = " ".join((ROOT / page).read_text(encoding="utf-8").split())
    assert "calculated shapes" in text
    assert "without a word" in text
    assert "grey like a missing value" in text
