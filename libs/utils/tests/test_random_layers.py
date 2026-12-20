"""Which layers of a plot are random: one rule for the factory (which seeds them) and the recipe checker (which
accepts `random_state` on them and only on them). SEED-HOLDS-1, ADR-104.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_random_layers.py -q
"""
import pytest

from utils.random_layers import ALWAYS_RANDOM, is_random_layer, is_seed_value, needs_written_seed, position_of, stat_of, unseeded_exact


@pytest.mark.parametrize("name", ALWAYS_RANDOM)
def test_a_component_that_is_random_by_itself_is_a_random_layer(name):
    assert is_random_layer(name, {}) and is_random_layer(name, None)


def test_the_always_random_components_are_the_ones_found_by_drawing_twice():
    # libs/viz_factory/tests/test_every_component_randomness.py draws every registered component twice;
    # this list must be what that scan finds
    assert set(ALWAYS_RANDOM) == {"geom_jitter", "position_jitter", "position_jitterdodge", "geom_sina", "stat_sina"}


@pytest.mark.parametrize("position", ["jitter", "jitterdodge"])
def test_any_layer_with_a_jitter_position_is_random(position):
    assert is_random_layer("geom_point", {"position": position})
    assert is_random_layer("geom_boxplot", {"position": position})


@pytest.mark.parametrize("name, params", [
    ("stat_summary", {"fun_data": "mean_cl_boot"}),
    ("stat_summary_bin", {"fun_data": "mean_cl_boot", "bins": 5}),
    ("geom_pointrange", {"stat": "summary", "fun_data": "mean_cl_boot"}),
    ("geom_crossbar", {"stat": "summary_bin", "fun_data": "mean_cl_boot"}),
])
def test_a_bootstrapped_summary_is_a_random_layer(name, params):
    assert is_random_layer(name, params)


@pytest.mark.parametrize("name, params", [
    ("geom_point", {}),
    ("geom_point", {"position": "dodge"}),
    ("geom_bar", None),
    ("stat_summary", {"fun_data": "mean_se"}),
    ("geom_pointrange", {"fun_data": "mean_cl_boot"}),       # the identity stat never reads fun_data
    ("geom_point", {"stat": "summary", "fun_data": "mean_sdl"}),
    ("theme_bw", {}),
])
def test_everything_else_is_not_random(name, params):
    assert not is_random_layer(name, params)


# -- a random statistic or position named as a parameter of ANY layer (review of SEED-HOLDS-1) ---------------------

@pytest.mark.parametrize("name", ["geom_point", "geom_boxplot", "geom_line", "geom_text", "geom_pointrange"])
def test_any_geom_with_the_sina_statistic_is_random(name):
    assert is_random_layer(name, {"stat": "sina"})


@pytest.mark.parametrize("name, params", [
    ("stat_summary", {}),                                  # plotnine's default fun_data is mean_cl_boot: random
    ("stat_summary", {"fun_data": None}),
    ("geom_point", {"stat": "summary"}),
])
def test_a_summary_without_a_named_function_is_random_because_the_default_is_the_bootstrap(name, params):
    assert is_random_layer(name, params)


@pytest.mark.parametrize("fun_data", ["mean_se", "mean_cl_normal", "mean_sdl", "median_hilow"])
def test_a_summary_with_another_named_function_is_not_random(fun_data):
    assert not is_random_layer("stat_summary", {"fun_data": fun_data})
    assert not is_random_layer("geom_point", {"stat": "summary", "fun_data": fun_data})


def test_the_other_statistics_are_not_random():
    for stat in ("identity", "count", "bin", "density", "smooth", "boxplot", "ecdf", "unique", "sum", "ydensity"):
        assert not is_random_layer("geom_point", {"stat": stat})


@pytest.mark.parametrize("value", [0, 1, 42, "7", " 12 ", "4294967295"])
def test_a_seed_is_a_whole_number_or_its_text(value):
    assert is_seed_value(value)


@pytest.mark.parametrize("value", [None, "random", " Random ", "abc", "1.5", 1.5, True, False, [1], {"a": 1}, "", -3, "-3", 2**32, "4294967296"])
def test_everything_else_is_not_a_seed(value):
    assert not is_seed_value(value)


def test_a_binned_summary_is_random_only_with_the_bootstrap_named():
    """plotnine's default fun_data of stat_summary_bin is not the bootstrap (drawn unseeded, it repeats)."""
    for name, params in (("stat_summary_bin", {"bins": 4}), ("geom_pointrange", {"stat": "summary_bin", "bins": 4}),
                         ("stat_summary_bin", {"fun_data": "mean_se"})):
        assert not is_random_layer(name, params)
    assert is_random_layer("stat_summary_bin", {"fun_data": "mean_cl_boot"})
    assert is_random_layer("geom_pointrange", {"stat": "summary_bin", "fun_data": "mean_cl_boot"})


# -- plotnine accepts a position and a stat as text with or without its prefix (review, third round) -------------------
# `position: position_jitter` is the same as `position: jitter`; plotnine adds the prefix when it is missing and takes
# the name as written (no case change, no spaces). One normalisation, the same as plotnine's, in one place.

@pytest.mark.parametrize("written, name", [("jitter", "position_jitter"), ("position_jitter", "position_jitter"),
                                           ("dodge2", "position_dodge2"), ("position_dodge2", "position_dodge2")])
def test_a_position_is_named_the_way_plotnine_names_it(written, name):
    assert position_of({"position": written}) == name


@pytest.mark.parametrize("written, name", [("sina", "stat_sina"), ("stat_sina", "stat_sina"),
                                           ("summary_bin", "stat_summary_bin"), ("stat_summary_bin", "stat_summary_bin")])
def test_a_stat_is_named_the_way_plotnine_names_it(written, name):
    assert stat_of({"stat": written}) == name


@pytest.mark.parametrize("params", [{}, {"position": None}, {"position": 3}, {"position": {"name": "jitter"}}, {"position": ["jitter"]}])
def test_what_is_not_a_text_has_no_position_name(params):
    assert position_of(params) is None and stat_of(params) is None


@pytest.mark.parametrize("position", ["position_jitter", "position_jitterdodge"])
def test_a_position_written_with_its_prefix_is_random(position):
    assert is_random_layer("geom_point", {"position": position})


@pytest.mark.parametrize("params", [
    {"stat": "stat_sina"},
    {"stat": "stat_summary"}, {"stat": "stat_summary", "fun_data": None},
    {"stat": "stat_summary_bin", "fun_data": "mean_cl_boot"},
])
def test_a_stat_written_with_its_prefix_is_random(params):
    assert is_random_layer("geom_pointrange", params)


@pytest.mark.parametrize("params", [
    {"stat": "stat_summary", "fun_data": "mean_se"}, {"stat": "stat_summary_bin"}, {"stat": "stat_identity"},
    {"position": "position_dodge"}, {"position": "position_identity"},
])
def test_the_prefixed_spellings_that_are_not_random_stay_not_random(params):
    assert not is_random_layer("geom_pointrange", params)


# -- the exact random components need a written seed: jitter, sina, a position jitter, a resampled summary (D-1603, 2026-12-20) --

@pytest.mark.parametrize("name, params", [
    ("plotnine_geom_jitter", {}), ("plotnine_geom_sina", {}), ("plotnine_stat_sina", {}),
    ("plotnine_geom_point", {"position": "jitter"}), ("plotnine_geom_point", {"position": "position_jitter"}),
    ("plotnine_geom_boxplot", {"position": "jitterdodge"}), ("plotnine_position_jitter", {}),
    ("plotnine_stat_summary", {}), ("plotnine_stat_summary", {"fun_data": "mean_cl_boot"}),
    ("plotnine_stat_summary_bin", {"fun_data": "mean_cl_boot"}),
    ("plotnine_geom_pointrange", {"stat": "summary"}),
])
def test_an_exact_random_layer_without_a_seed_is_refused(name, params):
    assert needs_written_seed(name, params)
    what, fix = unseeded_exact(name, params)
    assert "random_state" in what and "random_state" in fix and "plot_defaults" in fix   # the two ways are named


@pytest.mark.parametrize("name, params", [
    ("plotnine_stat_summary", {"fun_data": "mean_se"}), ("plotnine_stat_summary", {"fun_data": "median_hilow"}),
    ("plotnine_stat_summary_bin", {}),                      # its default is not a resampling
    ("plotnine_geom_point", {}), ("plotnine_geom_point", {"position": "dodge"}), ("plotnine_geom_point", None),
    ("modif_geom_jitter", {}), ("modif_position_jitter", {}),   # the modified neighbour brings its own seed
    ("modif_stat_summary", {}), (None, {}), (5, {}),
])
def test_what_draws_no_random_number_or_brings_a_seed_is_not_refused(name, params):
    assert unseeded_exact(name, params) is None and not needs_written_seed(name, params)


@pytest.mark.parametrize("written", [0, 7, "5"])
def test_a_layer_seed_is_a_seed_zero_included(written):
    assert unseeded_exact("plotnine_stat_summary", {"random_state": written}) is None
    assert unseeded_exact("plotnine_geom_point", {"position": "jitter", "random_state": written}) is None


@pytest.mark.parametrize("name, params", [("plotnine_stat_summary", {}), ("plotnine_geom_point", {"position": "jitter"}), ("plotnine_geom_jitter", {})])
def test_a_seed_in_plot_defaults_counts_but_the_layer_wins(name, params):
    assert unseeded_exact(name, params, recipe_seed_written=True) is None
    # a layer that writes a wrong value is still refused: the layer's own word wins over the recipe's seed
    assert unseeded_exact(name, {**params, "random_state": None}, recipe_seed_written=True) is not None


@pytest.mark.parametrize("written", [None, "random", True, "abc", 1.5, -1, 2 ** 32])
def test_a_layer_seed_that_is_not_a_number_is_refused(written):
    assert unseeded_exact("plotnine_stat_summary", {"random_state": written}) is not None
