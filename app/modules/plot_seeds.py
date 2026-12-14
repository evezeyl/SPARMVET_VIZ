"""app/modules/plot_seeds.py
The seed of a plot's random layers in the export, outside the Shiny handlers (Two-Category Law, ADR-045).

SEED-HOLDS-1 (ADR-104, Eve 2026-11-15): a seed written in the recipe holds; a layer that writes none uses the
factory's seed, 0, in EVERY place (HOME, the comparison reference pane, the gallery, Blueprint, the results bundle,
the session part of the export); HOME draws no seed; an audit pin is the same everywhere. The order of
precedence itself is one function in the cascade resolver (`viz_factory.plot_config_resolver.resolve_layer_seeds`,
one seed per random LAYER: a layer's number never flows to another layer). HOME only passes the audit pin it holds
in `home_state` to the render; this module shapes what the export hands to the render and to the record (`effective_run.yaml`) and
the audit pin as a step of the audit trail; no recipe is written with the seeds baked in (ADR-108, D-1311).
"""
from __future__ import annotations

# @deps
# provides: function:audit_pin_of, function:seed_pins_from_home_state, function:render_seed_args,
#           function:export_plot_seeds, function:export_seed_plan, function:seeds_per_plot_record,
#           function:seed_sources_per_plot, function:seeds_per_layer_record,
#           function:seed_pin_steps, function:with_seed_steps, function:seed_in_use, function:reshuffle_offered,
#           function:seed_caption, constant:RESHUFFLE_TITLE
# consumes: libs/viz_factory/src/viz_factory/plot_config_resolver.py (resolve_layer_seeds, LayerSeed)
# consumed_by: app/handlers/export_handlers.py, app/tests/test_plot_seeds.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-104, .claude/rules/rules_viz_factory.md#8
# @end_deps

from viz_factory.plot_config_resolver import resolve_layer_seeds


Seeds = tuple  # tuple[LayerSeed, ...]: one entry per random layer of a plot; empty when it has none


def audit_pin_of(home_state: dict | None, plot_id: str):
    """The seed pinned for a plot in HOME's per-plot overrides (Reshuffle, or an audit override), or None.

    Read whether or not the audit trail (`t3_sandbox_enabled`) is on: the Reshuffle button is not gated by it,
    so HOME and the export both read the pin here, with no flag.
    """
    overrides = (home_state or {}).get("t3_plot_overrides", {}) or {}
    return (overrides.get(f"subtab_{plot_id}") or {}).get("random_state")


def seed_pins_from_home_state(home_state: dict | None, plot_ids) -> dict[str, object]:
    """{plot_id: seed} for the plots that have a pin (see audit_pin_of)."""
    pins = {}
    for plot_id in plot_ids:
        pin = audit_pin_of(home_state, plot_id)
        if pin is not None:
            pins[plot_id] = pin
    return pins


def render_seed_args(seeds: Seeds) -> dict:
    """The keyword arguments of `VizFactory.render` that carry the seeds of an exported plot.

    Only an audit pin is passed, as `seed_pin` (it beats the recipe on every random layer). Nothing else is passed: a
    layer that writes a number keeps it and a layer that writes none uses the factory's seed.
    """
    audit = next((ls.seed for ls in seeds if ls.source == "audit"), None)
    return {"seed_pin": {"random_state": audit} if audit is not None else None}


def export_plot_seeds(plots: dict[str, dict], audit_pins: dict[str, object], *, default,
                      recipe_default=None) -> dict[str, Seeds]:
    """The seed of every random layer of every exported plot, and so what is rendered and recorded.

    Per layer: audit pin > the layer's own number > `plot_defaults.random_state` of the recipe (D-1275; the key name is PROVISIONAL)
    (`recipe_default`) > the default (`default`: the factory's seed, 0). `plots` is {plot_id: spec}.
    """
    return {
        plot_id: resolve_layer_seeds((spec or {}).get("layers", []), audit_pins.get(plot_id), default=default,
                                     recipe_default=recipe_default)
        for plot_id, spec in plots.items()
    }


def export_seed_plan(plots: dict[str, dict], home_state: dict | None, *, default, recipe_default=None) -> dict[str, Seeds]:
    """What the export handler calls: the pins come from home_state with no flag in between."""
    return export_plot_seeds(plots, seed_pins_from_home_state(home_state, list(plots)), default=default,
                             recipe_default=recipe_default)


def _plot_seeds_flat(seeds: Seeds) -> list:
    return [ls.seed for ls in seeds]


def seeds_per_plot_record(seeds: dict[str, Seeds]) -> dict[str, object]:
    """`seeds_per_plot` of effective_run.yaml: one number per exported random plot when all its random layers
    share it (the shape the file always had), else the list of numbers in layer order; the detail is
    `seeds_per_layer`."""
    out = {}
    for pid, layer_seeds in seeds.items():
        if not layer_seeds:
            continue
        flat = _plot_seeds_flat(layer_seeds)
        out[pid] = flat[0] if len(set(flat)) == 1 else flat
    return out


def seed_sources_per_plot(seeds: dict[str, Seeds]) -> dict[str, str]:
    """`seed_source_per_plot`: the one source word of a plot, or "mixed" when its layers differ."""
    out = {}
    for pid, layer_seeds in seeds.items():
        if not layer_seeds:
            continue
        words = {ls.source for ls in layer_seeds}
        out[pid] = words.pop() if len(words) == 1 else "mixed"
    return out


def seeds_per_layer_record(seeds: dict[str, Seeds]) -> dict[str, list[dict]]:
    """`seeds_per_layer`: for every random layer, its position, name, seed and where the seed comes from."""
    return {
        pid: [{"layer_index": ls.index, "layer": ls.layer, "seed": ls.seed, "source": ls.source} for ls in layer_seeds]
        for pid, layer_seeds in seeds.items() if layer_seeds
    }


def seed_pin_steps(seeds: dict[str, Seeds]) -> dict[str, list[dict]]:
    """{plot_id: [step]}: the audit pin of each pinned plot as a step of the audit trail (Eve, 2026-11-15).

    The pin (Reshuffle, or an audit override) changes the picture, so it is a decision of the user and is listed like
    one: in `audit_steps.yaml`, in the Methods text and in the audit trail table of the report, and it is part of the
    audit-steps hash. It is not read from `t3_sandbox_enabled`: Reshuffle works without the audit trail.
    """
    steps = {}
    for plot_id, layer_seeds in seeds.items():
        pinned = [ls for ls in layer_seeds if ls.source == "audit"]
        if pinned:
            steps[plot_id] = [{
                "node_type": "random_seed",
                "id": f"random_seed_{plot_id}",
                "created_at": "",
                "params": {"seed": pinned[0].seed, "layers": [ls.index for ls in pinned]},
                "reason": "The arrangement of the random points was fixed with this seed (Reshuffle arrangement, or an "
                          "audit override); it replaces any seed written in the recipe for these layers.",
            }]
    return steps


def with_seed_steps(steps_by_plot: dict[str, list[dict]], seeds: dict[str, Seeds]) -> dict[str, list[dict]]:
    """A copy of the step lists per plot with the seed step of each pinned plot added at the end (the export lists the seed pins apart from the audit steps, as `plot_seeds`)."""
    listed = {plot_id: list(nodes) for plot_id, nodes in steps_by_plot.items()}
    for plot_id, steps in seed_pin_steps(seeds).items():
        listed[plot_id] = listed.get(plot_id, []) + steps
    return listed


# ---------------------------------------------------------------------------
# what HOME shows and offers: one rule, the resolver's precedence
# ---------------------------------------------------------------------------

RESHUFFLE_TITLE = ("Draw a new random arrangement and pin it for every random layer of this plot. "
                   "Remove the pinned seed to go back.")
_SOURCE_TEXT = {
    "audit": "pinned in the audit",
    "recipe": "written in the recipe",
    "recipe default": "recipe default (plot_defaults)",
    "default": "default (nothing written in the recipe)",
}
_SOURCE_SHORT = {**_SOURCE_TEXT, "recipe default": "recipe default", "default": "default"}


def seed_in_use(layers: list[dict], plot_defaults: dict | None, home_state: dict | None, plot_id: str, *,
                default) -> Seeds:
    """The seed of every random layer as HOME draws it: the audit pin in `home_state`, the layer's own number,
    `plot_defaults.random_state`, then the factory's `default`. The same function the export uses (resolver)."""
    return resolve_layer_seeds(layers, audit_pin_of(home_state, plot_id), default=default,
                               recipe_default=(plot_defaults or {}).get("random_state"))


def reshuffle_offered(seeds: Seeds) -> bool:
    """Reshuffle is offered only where the plot has a random layer and no seed is written anywhere: every random layer
    is at the default. A written number (layer or plot_defaults) holds and a pin is already there. A pin applies to
    every random layer, which is why a plot with one written number is not offered it (the other layer stays at 0)."""
    return bool(seeds) and all(ls.source == "default" for ls in seeds)


def seed_caption(seeds: Seeds) -> str | None:
    """The one line HOME shows with a plot: the seed and where it comes from; None without a random layer.
    Layers that share a seed and a source are one entry; different ones are listed."""
    if not seeds:
        return None
    entries = []
    for ls in seeds:
        entry = (ls.seed, ls.source)
        if entry not in entries:
            entries.append(entry)
    if len(entries) == 1:
        seed, source = entries[0]
        return f"seed {seed}, {_SOURCE_TEXT[source]}"
    return "seeds " + ", ".join(f"{seed} ({_SOURCE_SHORT[source]})" for seed, source in entries)
