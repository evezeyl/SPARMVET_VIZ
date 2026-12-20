# engine: python-plotnine (the plotnine geoms, positions and stats that draw random numbers)
"""Which layers of a plot are random (SEED-HOLDS-1, ADR-104).

One rule for two readers: the plot factory seeds exactly these layers, and the recipe checker accepts the argument
`random_state` on exactly these layers (code PS04). A layer is random when

- its component draws random numbers by itself (`ALWAYS_RANDOM`: found by drawing every registered component twice,
  `libs/viz_factory/tests/test_every_component_randomness.py`), or
- it places its points with `position: jitter` or `jitterdodge` (any geom), or
- it computes the `sina` statistic (`stat: sina` on any geom), or
- it summarises with a bootstrapped function in a summary stat, written as the component `stat_summary` /
  `stat_summary_bin` or as `stat: summary` / `summary_bin` on a geom. plotnine's default `fun_data` of
  `stat_summary` is the bootstrap (`mean_cl_boot`), so a `summary` that names no function is random; the default of
  `stat_summary_bin` is not (it is random only with `fun_data: mean_cl_boot`); a named `mean_se`, `mean_cl_normal`,
  `mean_sdl` or `median_hilow` is never random.

A `position` or a `stat` written as text is read the way plotnine reads it: `jitter` and `position_jitter`, `sina` and
`stat_sina` are the same (`position_of`, `stat_of`: the one place that does it).

Found by drawing: every plotnine statistic and position with a geom, and every geom with each random statistic and
position (`libs/viz_factory/tests/test_every_component_randomness.py`).

# @deps
# provides: constant:EXACT_NEEDS_SEED, function:needs_written_seed, function:unseeded_exact, constant:ALWAYS_RANDOM, function:is_random_layer, function:is_seed_value, constant:SEED_MAX, constant:SEED_WORDS, function:position_of, function:stat_of
# consumed_by: libs/viz_factory/src/viz_factory/plot_config_resolver.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/utils/src/utils/recipe_check.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-104
# @end_deps
"""
from __future__ import annotations

from utils.component_names import plotnine_name_of

# The names of the plotnine objects that draw random numbers; a component built on one (`modif_geom_jitter`, `plotnine_stat_summary`)
# and the value of a `position` or `stat` parameter (plotnine's own text) are both compared with these.
ALWAYS_RANDOM = ("geom_jitter", "position_jitter", "position_jitterdodge", "geom_sina", "stat_sina")
JITTER_POSITIONS = ("position_jitter", "position_jitterdodge")
RANDOM_STATS = ("stat_sina",)
SUMMARY_STATS = ("stat_summary", "stat_summary_bin")
BOOTSTRAP_FUNCTIONS = ("mean_cl_boot",)
DEFAULT_SUMMARY_FUNCTION = "mean_cl_boot"   # plotnine's default fun_data of stat_summary


# The exact twins of the components that bring their own seed: the exact component is plotnine's object with no changed
# default, so the recipe must write the seed itself (D-1603, D-0210, D-0056). The modified one is `modif_<name>`.
# Besides these names, every exact component that `is_random_layer` finds random (position jitter, a resampled summary)
# needs a written seed too (`needs_written_seed`).
EXACT_NEEDS_SEED = ("geom_jitter", "geom_sina", "stat_sina")


def _plotnine_name(value, prefix: str) -> str | None:
    """The name plotnine looks up for a `position` or a `stat` given as text: the text itself when it starts with the
    prefix, else the prefix is added (`jitter` and `position_jitter` are the same position). Exactly plotnine's
    rule (`position.from_geom`, `stat.from_geom`): no case change, no trimming. What is not text (a class, an object,
    a mapping) has no name here; a recipe cannot hold a class, and plotnine refuses a mapping."""
    if not isinstance(value, str):
        return None
    return value if value.startswith(prefix) else prefix + value


def position_of(params: dict | None) -> str | None:
    """The full plotnine name of the layer's `position` parameter (`position_jitter`), or None."""
    return _plotnine_name((params or {}).get("position"), "position_")


def stat_of(params: dict | None) -> str | None:
    """The full plotnine name of the layer's `stat` parameter (`stat_sina`), or None."""
    return _plotnine_name((params or {}).get("stat"), "stat_")


def is_random_layer(name: str | None, params: dict | None) -> bool:
    """True when drawing this layer uses random numbers, so it needs a seed to be reproducible."""
    params = params or {}
    stat = stat_of(params)
    plotnine_object = plotnine_name_of(name) if isinstance(name, str) else None
    if plotnine_object in ALWAYS_RANDOM or position_of(params) in JITTER_POSITIONS or stat in RANDOM_STATS:
        return True
    if plotnine_object not in SUMMARY_STATS and stat not in SUMMARY_STATS:
        return False
    binned = plotnine_object == "stat_summary_bin" or stat == "stat_summary_bin"
    default = None if binned else DEFAULT_SUMMARY_FUNCTION
    return (params.get("fun_data") or default) in BOOTSTRAP_FUNCTIONS


def needs_written_seed(name: str | None, params: dict | None) -> bool:
    """True for an EXACT component (`plotnine_<name>`: plotnine's object with no changed default) that draws random numbers
    and so must have its seed written (D-1603, D-0056, and the decision of 2026-12-20): `EXACT_NEEDS_SEED` (jitter and sina),
    any exact component placed with `position: jitter` or `jitterdodge`, and any exact component that summarises by resampling
    (`plotnine_stat_summary` without a named function, or with `fun_data: mean_cl_boot`; the same for `stat_summary_bin`).
    The modified neighbour (`modif_<name>`) brings its own default seed and never needs one. One rule: `is_random_layer`."""
    if not isinstance(name, str) or not name.startswith("plotnine_"):
        return False
    return plotnine_name_of(name) in EXACT_NEEDS_SEED or is_random_layer(name, params)


def unseeded_exact(name: str | None, params: dict | None, recipe_seed_written: bool = False) -> tuple[str, str] | None:
    """For an exact random component (`needs_written_seed`) whose layer writes no seed (no `random_state`, or one that is not a
    number: null, the word random, a bool, other text), the plain line (what, fix) that names the two ways to write one; None
    for any other layer or when a number is written. `recipe_seed_written` is True when the recipe writes `plot_defaults:
    random_state` (a layer that writes none then uses it; a layer's own number wins; a wrong value there is judged once, PD01,
    so it is not told again for every layer). Words PROVISIONAL (D-1603)."""
    params = params or {}
    if not needs_written_seed(name, params):
        return None
    if "random_state" in params:
        if is_seed_value(params["random_state"]):
            return None
    elif recipe_seed_written:
        return None
    written = f"random_state is {params['random_state']!r}, but a seed is {SEED_WORDS}" if "random_state" in params \
        else "random_state is not written"
    twin = "modif_" + plotnine_name_of(name)
    twin_text = f", or use {twin}" if plotnine_name_of(name) in EXACT_NEEDS_SEED else ""
    return (f"{name} draws random numbers and brings no seed of its own: {written}",
            f"write random_state: 0 (any whole number from 0 to 4294967295) on the layer, or once for the whole recipe in plot_defaults{twin_text}")


SEED_MAX = 2 ** 32 - 1   # numpy's own limit for a seed; a seed outside 0..SEED_MAX is refused here, plainly, before numpy refuses it with its own words
SEED_WORDS = "a number from 0 to 4294967295"


def is_seed_value(value) -> bool:
    """True for a seed: a whole number from 0 to 2**32 - 1 (not a bool), or the text of one ("7"). null, the word random, other text, a float, a list, a
    negative number and a number above 2**32 - 1 are not seeds; the checker and the factory refuse them with the same plain message."""
    if isinstance(value, bool):
        return False
    if isinstance(value, str):
        try:
            value = int(value.strip())
        except ValueError:
            return False
    return isinstance(value, int) and 0 <= value <= SEED_MAX
