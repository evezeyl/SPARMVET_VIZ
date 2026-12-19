"""The recipe alone decides the colours and the theme of a drawn plot (D-1304); the per-plot override holds the seed pin only.

# @deps
# consumes: libs/viz_factory/src/viz_factory/viz_factory.py (VizFactory.render), libs/viz_factory/src/viz_factory/plot_config_resolver.py
# @end_deps

D-0665 removed the authoring of colour, shape and fill settings; D-1304 removes the code that still applied them from a stored
session: `fill_palette`, `fill_color`, `theme`, `color`, `alpha`, `shape`, `size` in a plot's override change nothing of the
drawn plot. The Reshuffle seed pin (`random_state`) stays (rules_viz_factory.md section 8).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_recipe_alone_decides_colours.py -q
"""
import numpy as np
import polars as pl
import pytest

from utils.component_names import is_family

from viz_factory.checked_plot import applied_theme
from viz_factory.viz_factory import VizFactory

DF = pl.DataFrame({"x": ["a", "b", "c", "d"], "y": [1.0, 2.0, 3.0, 4.0], "g": ["u", "v", "u", "v"]})
BAR = {"name": "plotnine_geom_col", "params": {}}
OLD_KEYS = {"fill_palette": "nvi_official", "fill_color": "#ff0000", "theme": "modif_theme_classic", "color": "red",
            "alpha": 0.2, "shape": "square", "size": 9}


def recipe(**spec_more):
    spec = {"mapping": {"x": "x", "y": "y", "fill": "g"}, "layers": [BAR], "palette": "viridis", **spec_more}
    return {"plot_engine": "python-plotnine", "plots": {"p": spec}}


def layer_names(plot):
    return [type(layer).__name__ for layer in plot.layers] + [type(s).__name__ for s in plot.scales]


@pytest.mark.parametrize("key", sorted(OLD_KEYS))
def test_an_old_colour_key_in_the_override_does_not_change_the_drawn_plot(key):
    plain = VizFactory().render(DF, recipe(), "p")
    stored = VizFactory().render(DF, recipe(), "p", seed_pin={key: OLD_KEYS[key]})
    assert layer_names(stored) == layer_names(plain)
    assert applied_theme(stored) == applied_theme(plain)
    assert "plotnine_scale_fill_manual" not in {type(s).__name__.lower() for s in stored.scales}


def test_the_recipe_theme_is_the_theme_drawn_even_when_the_override_holds_another():
    plot = VizFactory().render(DF, recipe(layers=[BAR, {"name": "modif_theme_bw", "params": {}}]), "p",
                               seed_pin={"theme": "modif_theme_classic", "fill_palette": "nvi_official"})
    names = [c["component"] for c in applied_theme(plot)["components"] if is_family(c["component"], "theme")]
    assert names == ["modif_theme_bw"]


def test_the_seed_pin_still_changes_the_random_layer_next_to_old_keys():
    jitter = {"name": "modif_geom_jitter", "params": {}}
    rec = recipe(layers=[jitter])
    def points(override):
        fig = VizFactory().render(DF, rec, "p", seed_pin=override).draw()
        return np.concatenate([c.get_offsets().data.ravel() for ax in fig.axes for c in ax.collections])
    a, b = points({"random_state": 1, "fill_palette": "nvi_official"}), points({"random_state": 2})
    assert not np.array_equal(a, b), "a different pin gives other positions"
    assert np.array_equal(a, points({"random_state": 1})), "the old key beside the pin changes nothing"
