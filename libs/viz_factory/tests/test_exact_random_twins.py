"""The exact random components (D-1603, D-0210, D-0056): plotnine_geom_jitter, plotnine_geom_sina and plotnine_stat_sina
are exactly plotnine's objects, so they bring no seed. A layer that writes no seed number is refused by the recipe check
and by the render; with a number the picture is the same twice, equals plotnine's own object called with the same seed, and
another number gives another picture. The modified neighbours keep their default seed.

Run: PYTHONPATH=<worktree>:<libs src> ./.venv/bin/python -m pytest libs/viz_factory/tests/test_exact_random_twins.py -q
"""
import hashlib
import io
import random
import subprocess
import sys
import textwrap

import matplotlib
import numpy as np
import pandas as pd
import polars as pl
import pytest

matplotlib.use("Agg")

from plotnine import aes, geom_jitter, geom_sina, ggplot, stat_sina
from utils.random_layers import unseeded_exact
from viz_factory.errors import VisualizationError
from viz_factory.viz_factory import VizFactory

TWINS = ["geom_jitter", "geom_sina", "stat_sina"]
PLOTNINE = {"geom_jitter": geom_jitter, "geom_sina": geom_sina, "stat_sina": stat_sina}


@pytest.fixture(scope="module")
def data():
    rng = random.Random(5)
    return {"g": [rng.choice(["a", "b", "c"]) for _ in range(90)], "v": [rng.random() for _ in range(90)]}


def _layers(name, params):
    layers = [{"name": f"plotnine_{name}", "params": params}]
    if name == "stat_sina":
        layers[0]["params"] = {"geom": "point", **params}
    return layers


def _digest(figure):
    buf = io.BytesIO()
    figure.savefig(buf, format="png", dpi=60)
    return hashlib.sha256(buf.getvalue()).hexdigest()


def _points(figure):
    """The positions of the drawn points (the theme and the axis text of the factory change the pixels, not the points)."""
    found = [np.asarray(c.get_offsets()) for ax in figure.axes for c in ax.collections if len(c.get_offsets())]
    return np.concatenate(found) if found else np.empty((0, 2))


def render_points(data, layers):
    spec = {"mapping": {"x": "g", "y": "v"}, "layers": layers}
    return _points(VizFactory().render(pl.DataFrame(data), {"plots": {"p": spec}, "plot_defaults": {}}, "p").draw())


def render(data, layers, factory=None):
    spec = {"mapping": {"x": "g", "y": "v"}, "layers": layers}
    plot = (factory or VizFactory()).render(pl.DataFrame(data), {"plots": {"p": spec}, "plot_defaults": {}}, "p")
    return _digest(plot.draw())


@pytest.mark.parametrize("name", TWINS)
def test_same_seed_same_picture_other_seed_other_picture(data, name):
    a, b = render(data, _layers(name, {"random_state": 3})), render(data, _layers(name, {"random_state": 3}))
    c = render(data, _layers(name, {"random_state": 4}))
    assert a == b
    assert a != c


@pytest.mark.parametrize("name", TWINS)
def test_exact_component_equals_plotnine_called_directly(data, name):
    ours = render_points(data, _layers(name, {"random_state": 7}))
    kwargs = {"geom": "point"} if name == "stat_sina" else {}
    direct = ggplot(pd.DataFrame(data), aes("g", "v")) + PLOTNINE[name](random_state=np.random.RandomState(7), **kwargs)
    theirs = _points(direct.draw())
    assert len(ours) == 90
    np.testing.assert_array_equal(ours, theirs)


@pytest.mark.parametrize("name", TWINS)
def test_same_picture_in_two_processes(data, name):
    code = textwrap.dedent(f"""
        import hashlib, io, random, matplotlib, polars as pl
        matplotlib.use("Agg")
        from viz_factory.viz_factory import VizFactory
        rng = random.Random(5)
        d = {{"g": [rng.choice(["a", "b", "c"]) for _ in range(90)], "v": [rng.random() for _ in range(90)]}}
        params = {{"random_state": 3}}
        if "{name}" == "stat_sina":
            params["geom"] = "point"
        spec = {{"mapping": {{"x": "g", "y": "v"}}, "layers": [{{"name": "plotnine_{name}", "params": params}}]}}
        plot = VizFactory().render(pl.DataFrame(d), {{"plots": {{"p": spec}}, "plot_defaults": {{}}}}, "p")
        buf = io.BytesIO(); plot.draw().savefig(buf, format="png", dpi=60)
        print(hashlib.sha256(buf.getvalue()).hexdigest())
    """)
    out = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1] for _ in range(2)]
    assert out[0] == out[1] == render(data, _layers(name, {"random_state": 3}))


@pytest.mark.parametrize("name", TWINS)
@pytest.mark.parametrize("params", [{}, {"random_state": None}, {"random_state": "random"}, {"random_state": True},
                                    {"random_state": "abc"}, {"random_state": 1.5}])
def test_render_refuses_a_layer_without_a_seed_number(data, name, params):
    with pytest.raises(VisualizationError) as caught:
        render(data, _layers(name, params))
    text = str(caught.value)
    assert "brings no seed of its own" in text and f"modif_{name}" in text and "random_state" in text


@pytest.mark.parametrize("name", TWINS)
def test_refusal_is_not_rescued_by_the_factory_seed(data, name):
    with pytest.raises(VisualizationError, match="random_state is not written"):
        render(data, _layers(name, {}), factory=VizFactory(random_state=0))


@pytest.mark.parametrize("name", TWINS)
def test_the_modified_neighbour_keeps_its_default_seed(data, name):
    a = render(data, [{"name": f"modif_{name}", "params": {"geom": "point"} if name == "stat_sina" else {}}])
    b = render(data, [{"name": f"modif_{name}", "params": {"geom": "point"} if name == "stat_sina" else {}}])
    assert a == b


def test_unseeded_exact_rule():
    assert unseeded_exact("plotnine_geom_jitter", {"random_state": 0}) is None
    assert unseeded_exact("plotnine_geom_jitter", {"random_state": "7"}) is None
    assert unseeded_exact("modif_geom_jitter", {}) is None
    assert unseeded_exact("plotnine_geom_point", {}) is None
    what, fix = unseeded_exact("plotnine_geom_sina", {})
    assert "modif_geom_sina" in fix and "random_state" in fix
    assert unseeded_exact("plotnine_geom_sina", {"random_state": True}) is not None


# -- stat_summary that resamples, and any exact layer with position jitter; a seed in plot_defaults (2026-12-20) ----------

RESAMPLED = [
    ("stat_summary", {}),
    ("stat_summary", {"fun_data": "mean_cl_boot"}),
    ("stat_summary_bin", {"fun_data": "mean_cl_boot", "bins": 5}),
    ("geom_point", {"position": "jitter"}),
    ("geom_point", {"position": "position_jitter"}),
]
NOT_RANDOM = [("stat_summary", {"fun_data": "mean_se"}), ("stat_summary_bin", {"bins": 5}), ("geom_point", {"position": "identity"})]


def render_with_defaults(data, name, params, plot_defaults=None, **layer):
    spec = {"mapping": {"x": "g", "y": "v"}, "layers": [{"name": f"plotnine_{name}", "params": {**params, **layer}}]}
    plot = VizFactory().render(pl.DataFrame(data), {"plots": {"p": spec}, "plot_defaults": plot_defaults or {}}, "p")
    return _digest(plot.draw())


@pytest.mark.parametrize("name, params", RESAMPLED)
def test_a_resampled_or_jittered_exact_layer_without_a_seed_is_refused_by_the_render(data, name, params):
    with pytest.raises(VisualizationError) as caught:
        render_with_defaults(data, name, params)
    text = str(caught.value)
    assert "random_state is not written" in text and "plot_defaults" in text


@pytest.mark.parametrize("name, params", NOT_RANDOM)
def test_a_summary_without_resampling_and_a_position_without_noise_need_no_seed(data, name, params):
    assert render_with_defaults(data, name, params) == render_with_defaults(data, name, params)


@pytest.mark.parametrize("name, params", RESAMPLED + [("geom_jitter", {}), ("geom_sina", {})])
def test_a_seed_in_plot_defaults_counts_and_the_same_recipe_gives_the_same_picture(data, name, params):
    a = render_with_defaults(data, name, params, {"random_state": 3})
    assert a == render_with_defaults(data, name, params, {"random_state": 3})
    assert a == render_with_defaults(data, name, params, None, random_state=3), "the recipe seed is the layer seed written once"


@pytest.mark.parametrize("name, params", [("geom_jitter", {}), ("geom_point", {"position": "jitter"})])
def test_the_layer_seed_wins_over_plot_defaults_and_a_seed_of_zero_is_a_seed(data, name, params):
    assert render_with_defaults(data, name, params, {"random_state": 9}, random_state=3) == render_with_defaults(data, name, params, None, random_state=3)
    assert render_with_defaults(data, name, params, {"random_state": 0}) == render_with_defaults(data, name, params, None, random_state=0)
    assert render_with_defaults(data, name, params, {"random_state": 0}) != render_with_defaults(data, name, params, {"random_state": 1})


@pytest.mark.parametrize("written", [None, "random", "abc"])
def test_a_wrong_seed_in_plot_defaults_is_refused_once_by_the_render(data, written):
    with pytest.raises(VisualizationError) as caught:
        render_with_defaults(data, "geom_jitter", {}, {"random_state": written})
    assert str(caught.value).count("is not a seed") + str(caught.value).count("but a seed is") == 1
