"""The same data and data analysis recipe must give the same picture, also for random scatter (jitter).

Every way jitter reaches a plot is seeded by default, a layer can set its own `random_state`, and
VizFactory(random_state=...) sets the default for a whole factory (the handle for tests that need
a known arrangement).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_reproducible_render.py -q
"""
import hashlib
import io
import random

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from utils.random_layers import is_random_layer, needs_written_seed
from viz_factory.viz_factory import DEFAULT_RANDOM_STATE, VizFactory

RENDERS = 3  # unseeded jitter differs on every render


@pytest.fixture(scope="module")
def df():
    rng = random.Random(11)
    return pl.DataFrame({
        "g": [rng.choice(["a", "b", "c"]) for _ in range(120)],
        "h": [rng.choice(["x", "y"]) for _ in range(120)],
        "v": [rng.random() for _ in range(120)],
    })


def render_bytes(factory, df, layers, mapping=None, plot_defaults=None) -> str:
    spec = {"mapping": mapping or {"x": "g", "y": "v"}, "layers": layers}
    plot = factory.render(df, {"plots": {"p": spec}, "plot_defaults": plot_defaults or {}}, "p")
    buf = io.BytesIO()
    plot.draw().savefig(buf, format="png", dpi=60)
    return hashlib.sha256(buf.getvalue()).hexdigest()


def written(layers, seed, only_exact=False):
    """The layers with `random_state: seed` written on every random layer (only the exact ones when `only_exact`)."""
    out = []
    for layer in layers:
        params = dict(layer.get("params") or {})
        random = needs_written_seed(layer["name"], params) if only_exact else is_random_layer(layer["name"], params)
        if random:
            params["random_state"] = seed
        out.append(dict(layer, params=params))
    return out


def is_exact_route(layers) -> bool:
    return any(needs_written_seed(layer["name"], layer.get("params")) for layer in layers)


JITTER_ROUTES = {
    "position string on a geom": ([{"name": "plotnine_geom_point", "params": {"position": "jitter"}}], None),
    "geom_jitter": ([{"name": "modif_geom_jitter", "params": {}}], None),
    "position_jitter layer": ([{"name": "plotnine_geom_point"}, {"name": "modif_position_jitter"}], None),
    "jitterdodge on a geom": ([{"name": "plotnine_geom_point", "params": {"position": "jitterdodge"}}], {"x": "g", "y": "v", "fill": "h"}),
    "geom_sina": ([{"name": "modif_geom_sina"}], None),
    "stat_sina": ([{"name": "modif_stat_sina"}], None),
    "bootstrapped summary": ([{"name": "plotnine_stat_summary", "params": {"fun_data": "mean_cl_boot"}}], None),
    "geom_point with stat sina": ([{"name": "plotnine_geom_point", "params": {"stat": "sina"}}], None),
    "position written position_jitter": ([{"name": "plotnine_geom_point", "params": {"position": "position_jitter"}}], None),
    "position written position_jitterdodge": ([{"name": "plotnine_geom_point", "params": {"position": "position_jitterdodge"}}], {"x": "g", "y": "v", "fill": "h"}),
    "stat written stat_sina": ([{"name": "plotnine_geom_point", "params": {"stat": "stat_sina"}}], None),
    "stat written stat_summary": ([{"name": "plotnine_geom_pointrange", "params": {"stat": "stat_summary"}}], None),
    "summary with no function named (plotnine's default is the bootstrap)": ([{"name": "plotnine_stat_summary"}], None),
    "bootstrapped summary on a geom": ([{"name": "plotnine_geom_pointrange", "params": {"stat": "summary", "fun_data": "mean_cl_boot"}}], None),
}


EXACT_ROUTES = [r for r, (layers, _) in JITTER_ROUTES.items() if is_exact_route(layers)]
MODIF_ROUTES = [r for r in JITTER_ROUTES if r not in EXACT_ROUTES]


def test_the_routes_are_split_into_exact_and_modif_so_that_neither_group_is_empty():
    assert len(EXACT_ROUTES) >= 8 and len(MODIF_ROUTES) >= 3, (EXACT_ROUTES, MODIF_ROUTES)


# Old promise (before D-1603): "every random layer, written without a seed, renders identically every time (the factory seed)".
# New: an exact layer with its seed WRITTEN renders identically; a `modif_` layer with none written still does (it brings its default seed).
@pytest.mark.parametrize("route", list(JITTER_ROUTES))
def test_jitter_renders_identically_every_time(df, route):
    layers, mapping = JITTER_ROUTES[route]
    layers = written(layers, 0, only_exact=True)
    hashes = {render_bytes(VizFactory(), df, layers, mapping) for _ in range(RENDERS)}
    assert len(hashes) == 1, f"{route}: {RENDERS} renders gave {len(hashes)} different pictures"


# Old promise: "an exact layer with no seed takes the factory's seed". New (D-1603, D-1632): it is refused, with the way to write one.
@pytest.mark.parametrize("route", EXACT_ROUTES)
def test_an_exact_random_layer_with_no_seed_written_is_refused(df, route):
    layers, mapping = JITTER_ROUTES[route]
    with pytest.raises(VisualizationError) as raised:
        render_bytes(VizFactory(), df, layers, mapping)
    assert "random_state is not written" in str(raised.value) and "random_state: 0" in raised.value.tip


@pytest.mark.parametrize("route", EXACT_ROUTES)
def test_the_factory_handle_gives_an_exact_layer_no_seed_either(df, route):
    layers, mapping = JITTER_ROUTES[route]
    with pytest.raises(VisualizationError):
        render_bytes(VizFactory(random_state=None), df, layers, mapping)
    with pytest.raises(VisualizationError):
        render_bytes(VizFactory(random_state=3), df, layers, mapping)


# D-1633: a seed written once in plot_defaults counts for the exact layers; a number on the layer wins over it.
@pytest.mark.parametrize("route", EXACT_ROUTES)
def test_a_seed_in_plot_defaults_counts_for_an_exact_layer_and_the_layers_number_wins(df, route):
    layers, mapping = JITTER_ROUTES[route]
    once = render_bytes(VizFactory(), df, layers, mapping, {"random_state": 5})
    assert once == render_bytes(VizFactory(), df, written(layers, 5, only_exact=True), mapping)
    assert once != render_bytes(VizFactory(), df, written(layers, 6, only_exact=True), mapping)
    assert render_bytes(VizFactory(), df, written(layers, 6, only_exact=True), mapping, {"random_state": 5}) == \
        render_bytes(VizFactory(), df, written(layers, 6, only_exact=True), mapping)


# Old promise: "another factory seed gives another arrangement". New: another WRITTEN seed does, for every route; the factory seed still does for `modif_` routes.
@pytest.mark.parametrize("route", [r for r in JITTER_ROUTES if r != "jitterdodge on a geom"])
def test_a_different_written_seed_gives_a_different_arrangement(df, route):
    layers, mapping = JITTER_ROUTES[route]
    first = render_bytes(VizFactory(), df, written(layers, 0), mapping)
    other = render_bytes(VizFactory(), df, written(layers, 7), mapping)
    assert first != other
    assert other == render_bytes(VizFactory(), df, written(layers, 7), mapping)


@pytest.mark.parametrize("route", [r for r in MODIF_ROUTES if r != "jitterdodge on a geom"])
def test_a_different_factory_seed_gives_a_different_arrangement_for_a_modif_layer(df, route):
    layers, mapping = JITTER_ROUTES[route]
    default = render_bytes(VizFactory(), df, layers, mapping)
    other = render_bytes(VizFactory(random_state=DEFAULT_RANDOM_STATE + 7), df, layers, mapping)
    assert default != other
    assert other == render_bytes(VizFactory(random_state=DEFAULT_RANDOM_STATE + 7), df, layers, mapping)


@pytest.mark.parametrize("layers", [
    [{"name": "modif_geom_sina", "params": {"random_state": 5}}],
    [{"name": "plotnine_stat_summary", "params": {"fun_data": "mean_cl_boot", "random_state": 5}}],
])
def test_a_seed_written_on_sina_or_a_bootstrapped_summary_wins_over_the_factory_seed(df, layers):
    assert render_bytes(VizFactory(random_state=1), df, layers) == render_bytes(VizFactory(random_state=2), df, layers)


def test_random_state_zero_repeats_on_sina(df):
    layers = [{"name": "modif_geom_sina", "params": {"random_state": 0}}]
    assert len({render_bytes(VizFactory(random_state=None), df, layers) for _ in range(RENDERS)}) == 1


def test_a_layer_can_set_its_own_seed(df):
    mine = [{"name": "plotnine_geom_point"}, {"name": "modif_position_jitter", "params": {"random_state": 123}}]
    a = render_bytes(VizFactory(random_state=1), df, mine)
    b = render_bytes(VizFactory(random_state=2), df, mine)
    assert a == b, "a seed set on the layer wins over the factory seed"


def test_plots_without_randomness_are_unchanged_by_the_seed(df):
    layers = [{"name": "plotnine_geom_boxplot"}]
    assert render_bytes(VizFactory(), df, layers) == render_bytes(VizFactory(random_state=99), df, layers)


# --- PROVISIONAL (S1, Eve's rule of 2026-11-15): a seed is a number; null and "random" are refused ---------------


@pytest.mark.parametrize("written", [None, "random", " Random ", "abc", 1.5])
@pytest.mark.parametrize("layers", [
    [{"name": "plotnine_geom_point"}, {"name": "modif_position_jitter", "params": {"random_state": "?"}}],
    [{"name": "plotnine_geom_point", "params": {"position": "jitter", "random_state": "?"}}],
    [{"name": "modif_geom_jitter", "params": {"random_state": "?"}}],
    [{"name": "modif_geom_sina", "params": {"random_state": "?"}}],
    [{"name": "plotnine_stat_summary", "params": {"fun_data": "mean_cl_boot", "random_state": "?"}}],
])
def test_a_recipe_that_writes_null_or_random_is_refused_with_the_fix(df, layers, written):
    import copy
    from utils.errors import VisualizationError
    layers = copy.deepcopy(layers)
    for layer in layers:
        if (layer.get("params") or {}).get("random_state") == "?":
            layer["params"]["random_state"] = written
    with pytest.raises(VisualizationError) as raised:
        render_bytes(VizFactory(), df, layers)
    assert "random_state: 0" in raised.value.tip and "number" in str(raised.value).lower()


def test_the_factory_handle_for_tests_stays_a_factory_can_be_unseeded_for_its_modif_jitter(df):
    """VizFactory(random_state=None) is the library handle for a test that needs a different arrangement each time;
    it is not a recipe key, and it now reaches only the `modif_` layers: an exact layer is refused (D-1603). Kept on purpose (S1)."""
    layers = [{"name": "modif_geom_jitter"}]
    hashes = {render_bytes(VizFactory(random_state=None), df, layers) for _ in range(RENDERS)}
    assert len(hashes) > 1


def test_seed_zero_really_seeds_the_arrangement(df):
    """plotnine treats random_state=0 as no seed; a generator object makes 0 work (ADR-090)."""
    layers = [{"name": "plotnine_geom_point"}, {"name": "modif_position_jitter", "params": {"random_state": 0}}]
    assert len({render_bytes(VizFactory(random_state=None), df, layers) for _ in range(RENDERS)}) == 1
    exact = [{"name": "plotnine_geom_point", "params": {"position": "jitter", "random_state": 0}}]
    assert len({render_bytes(VizFactory(random_state=None), df, exact) for _ in range(RENDERS)}) == 1


def test_the_default_seed_is_the_number_zero(df):
    """Written as the literal: a test that compares with DEFAULT_RANDOM_STATE cannot see the constant change. The `modif_` layer with no seed
    equals the same layer with 0 written, even from a factory with no seed of its own."""
    assert DEFAULT_RANDOM_STATE == 0 and VizFactory().default_random_state == 0
    for layers in ([{"name": "modif_geom_jitter"}], [{"name": "modif_geom_sina"}], [{"name": "modif_stat_sina"}],
                   [{"name": "plotnine_geom_point"}, {"name": "modif_position_jitter"}]):
        assert render_bytes(VizFactory(), df, layers) == render_bytes(VizFactory(random_state=None), df, written(layers, 0))
