"""The dictionary the plot engine is handed (`utils.plot_render_recipe`): the plot entry, the recipe's `plot_defaults` and its plot engine.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_plot_render_recipe.py -q
"""
from utils.plot_render_recipe import plot_render_recipe


def test_the_dictionary_is_a_copy_of_the_entry_and_carries_defaults_and_engine():
    spec = {"layers": [{"name": "plotnine_geom_bar"}]}
    recipe = plot_render_recipe({"plot_engine": "python-plotnine", "plot_defaults": {"palette": "x"}}, "p", spec)
    assert recipe["plot_defaults"] == {"palette": "x"} and recipe["plot_engine"] == "python-plotnine"
    recipe["plots"]["p"]["layers"].append(1)
    assert spec == {"layers": [{"name": "plotnine_geom_bar"}]}, "the entry is copied, never shared"
