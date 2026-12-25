# engine: python-plotnine (the plot settings cascade on plain dicts; it imports no plotnine and imports pandas only inside a function, for column type checks)
# @deps
# provides: function:resolve_plot_config, function:compute_optimisation_layer, function:default_titles, constant:TITLED_AESTHETICS,
#           function:_dedupe_layers, constant:_BUILTIN_DEFAULTS,
#           function:normalise_plot_spec, function:serialise_plot_spec, function:unknown_spec_keys, function:spec_key_names,
#           function:layers_have_random (REPRO-SEED-2), function:recipe_pins_random_state (REPRO-RESHUFFLE-1),
#           function:resolve_layer_seeds, function:apply_pin_to_layers, function:fixed_seed_of, class:LayerSeed (SEED-HOLDS-1)
# consumes: libs/utils/src/utils/display_names.py (readable_name: the rule for default titles), libs/utils/src/utils/errors.py (VisualizationError — hard error on legacy keys), libs/utils/src/utils/recipe_check.py (plot_keys: the entry keys and the content keys of a plot entry; plot_defaults_keys: the allowed and the removed keys of plot_defaults)
# consumed_by: libs/viz_factory/src/viz_factory/viz_factory.py,
#              libs/viz_factory/tests/test_plot_config_resolver.py,
#              libs/viz_factory/tests/test_plot_spec_roundtrip.py
# doc: .claude/design/plot_config_cascade.md, .claude/design/plot_authoring_model.md,
#      ADR-097 (seed_pin.random_state, REPRO-SEED-1)
# @end_deps
"""
Five-tier plot configuration cascade resolver (ADR-024 / cascade design 2026-05-10).

This module is intentionally free of plotnine imports — it works on plain Python
dicts and is independently testable. VizFactory.render() calls resolve_plot_config()
as the one merge point, then walks the returned dict to emit plotnine objects.

Tier order (highest wins per key):
  L5 — the seed pin of the active plot (Reshuffle, analyst)
  L4 — plot entry (analysis_groups.<grp>.plots.<id>, its content keys)  (data analysis recipe author)
  L3 — optimisation layer (computed from data + spec)  (VizFactory)
  L2 — data analysis recipe plot_defaults block  (data analysis recipe author)
  L1 — VizFactory built-in defaults  (developer)

The `layers` list uses append-then-deduplicate rather than winner-takes-all.
Inside ONE tier (one list) only a complete theme, a coord, a facet and a scale of
one aesthetic replace an earlier one; every other layer accumulates in the written
order and plotnine combines it (nothing written is lost without a word, D-0050).
Between tiers a higher tier still replaces the layers of the same key of a lower
one (geom_* and stat_* never). The computed axis text (L3) yields to anything the
recipe writes about the axis text.
"""
from __future__ import annotations

import copy
from typing import Any, NamedTuple

from utils.component_names import component_family, is_family, scale_aesthetic
from utils.double_settings import doubled_layers, doubled_spellings, lost_facet_by_of
from utils.errors import VisualizationError
from utils.plot_text_check import guides_block_problems
from utils.random_layers import is_random_layer
from utils.recipe_check import plot_defaults_keys, plot_keys

# ---------------------------------------------------------------------------
# L1 — Built-in defaults (constants)
# ---------------------------------------------------------------------------

# Layer lists injected at L1 when no higher tier provides the same kind.
# No theme is injected (D-0258): a plot with no theme written is drawn with plotnine's own default.
_L1_LAYERS: list[dict] = [
    {"name": "plotnine_coord_cartesian",  "params": {}, "_tier": "L1"},
    {"name": "plotnine_facet_null",       "params": {}, "_tier": "L1"},
]

# The theme plotnine draws when none is added (`ggplot` with no theme). Only the NAME the resolved config reports for
# a plot that writes no theme; nothing is added to the plot for it.
PLOTNINE_DEFAULT_THEME = "plotnine_theme_gray"

# Scalar defaults used as the seed before tier merging.
_BUILTIN_DEFAULTS: dict = {
    "mapping":        {},
    "palette":        None,
    "palette_scope":  set(),
    "facet_by":       None,
    "labels":         {},
    "guides":         {},
    "filters":        [],
    "element_text":   {},   # convenience dict for L3 axis-text overrides
    "theme":          PLOTNINE_DEFAULT_THEME,  # derived from resolved layers after dedup
}

# Allowed keys in plot_defaults: the list of the recipe specification, the same one the recipe checker reads (D-0220).
# An unknown key emits a PipelineError warning; a key REMOVED from the format is refused (see resolve_plot_config).
_VALID_PLOT_DEFAULTS_KEYS: frozenset = frozenset(plot_defaults_keys()[0])
_REMOVED_PLOT_DEFAULTS_KEYS: frozenset = frozenset(plot_defaults_keys()[1])

# The keys of a plot entry come from the recipe specification (`utils.recipe_check.plot_keys`), the list the recipe checker
# reads: the CONTENT keys are what this library draws from; the ENTRY keys (ui_label, description, comment,
# taxonomy, plot_engine, why, from) belong to the app and are ignored here, not refused (D-0237, D-0253). A key on neither list
# is refused by VizFactory.render (`unknown_spec_keys`). `title` is on neither: the figure title is the `title` argument of a
# labs layer (D-0253). Keys that are not content are moved into `_meta` by normalise_plot_spec.
_ENTRY_KEYS: frozenset = frozenset(plot_keys()[0])
_CANONICAL_SPEC_KEYS: frozenset = frozenset(plot_keys()[1]) | {"_meta"}

def unknown_spec_keys(raw_spec: dict) -> list:
    """The keys of a plot entry that are on neither list of the specification, in the order written (VIZ-STANDARD-1, V6).

    The content keys and the entry keys of the recipe specification are known (the entry keys are ignored by the
    factory, not refused). `normalise_plot_spec` moves a key it does not draw from into `_meta`, where nothing reads it, so a
    mistyped key (`theem: theme_bw`) used to be dropped without a word. The factory refuses them. `factory_id` and the flat
    aesthetics are not listed here: `normalise_plot_spec` refuses those with its own message (ADR-083). An explicit `_meta`
    block is allowed.
    """
    return [k for k in raw_spec if k not in _CANONICAL_SPEC_KEYS and k not in _ENTRY_KEYS
            and k != "factory_id" and k not in _LEGACY_FLAT_AES]


def spec_key_names() -> list:
    """The keys a plot entry may have (content and entry keys), sorted, for a message."""
    return sorted((_CANONICAL_SPEC_KEYS | _ENTRY_KEYS) - {"_meta"})


# Former flat aesthetic keys — checked early in normalise_plot_spec to raise a
# helpful error (ADR-083). Not exported; use mapping: block for canonical specs.
_LEGACY_FLAT_AES: frozenset = frozenset(
    ("x", "y", "color", "colour", "fill", "size", "alpha", "shape", "label")
)


# ---------------------------------------------------------------------------
# Layer dedup key
# ---------------------------------------------------------------------------

def is_partial_theme(name: str) -> bool:
    """True for a `theme_*` component that only sets some properties of the theme, read from the registry.

    A component that wraps plotnine's `theme` itself (its `wraps` is `plotnine.theme`) sets properties; one that wraps a
    named theme (`theme_bw`, `theme_minimal`, ...) is a complete theme. An unregistered name counts as complete: the
    factory refuses it when it looks the component up.
    """
    from viz_factory.registry import COMPONENT_SCHEMAS
    wraps = (COMPONENT_SCHEMAS.get(name) or {}).get("wraps") or []
    return bool(wraps) and wraps[0].get("lib") == "plotnine" and list(wraps[0].get("attr_path") or []) == ["theme"]


_TEXT_ELEMENTS = ("modif_element_text", "modif_element_blank")

FACET_SETTINGS = ("step_facet_scales", "step_facet_space", "step_facet_margins", "step_facet_labeller")


def _layer_dedup_key(layer: dict) -> tuple | None:
    """Return the (kind, target) key of a layer, or None for a layer that no other layer can replace (geom, stat, partial theme).

    A higher tier of the cascade replaces the layers of the same key of a lower tier. Inside one tier only the keys of
    `_replaces_within_a_tier` replace; the other layers all stay.
    """
    name = layer.get("name", "")
    if not name:
        return None
    family = component_family(name)
    # Geoms and stats accumulate
    if family in ("geom", "stat"):
        return None
    # element_text and element_blank are the two states of the text of one target, so they share the key
    if name in _TEXT_ELEMENTS:
        target = layer.get("params", {}).get("target", "")
        return ("element_text", target)
    # Named layer families (single instance per plot)
    if family == "theme":
        # A complete theme replaces a complete theme (one slot, the later wins). A partial theme setting is added to the theme
        # (no slot): `theme_legend_position` after `theme_minimal` used to replace it, and the picture lost the minimal theme.
        return None if is_partial_theme(name) else ("theme", None)
    if family == "coord":
        return ("coord", None)
    if name in FACET_SETTINGS:
        # These change a setting of the facet written before them; they are not a facet, so they must not replace it.
        return (name, None)
    if family == "facet":
        return ("facet", None)
    if family == "scale":
        # one scale per aesthetic: the later one replaces the earlier (`color` and `colour` are one aesthetic)
        return ("scale_" + scale_aesthetic(name), None)
    # Everything else: the exact name
    return (name, None)


def _replaces_within_a_tier(layer: dict) -> bool:
    """True when a later layer of this key replaces an earlier one of the SAME list: a complete theme, a coord, a facet and a
    scale of one aesthetic (plotnine keeps one of each). Every other layer accumulates."""
    return (_layer_dedup_key(layer) or (None,))[0] in ("theme", "coord", "facet") or is_family(layer.get("name", ""), "scale")


# ---------------------------------------------------------------------------
# _dedupe_layers
# ---------------------------------------------------------------------------

# Components the factory treats by NAME, outside their own handler: it seeds the random ones. The registry field `plotnine`
# of these is therefore never `exact` (libs/viz_factory/tests/test_component_plotnine_field.py derives it from this set).
# No component is held back and applied at the end: every layer is applied in the written order.
BATCHED_COMPONENTS = ()
# the components the factory handles by name outside their handler (they are `modified`; a test proves each is registered and is not `exact`)
FACTORY_NAMED_COMPONENTS = frozenset(("modif_geom_jitter", "modif_position_jitter", "modif_position_jitterdodge",
                                      "modif_geom_sina", "modif_stat_sina") + BATCHED_COMPONENTS)


def _is_random_layer(layer: dict) -> bool:
    """True if a layer is random: a component that draws random numbers, a layer placed with `position: jitter`
    or `jitterdodge`, or a bootstrapped summary (`utils.random_layers`, the one rule the recipe checker shares).
    Used by the L5 random_state injection below and by callers that need to know whether a seed is meaningful
    for a plot before resolving the full config."""
    return is_random_layer(layer.get("name"), layer.get("params"))


def layers_have_random(layers: list[dict]) -> bool:
    """True if any layer in an unresolved L4 `layers:` list carries jitter (ADR-097
    decision 2 / REPRO-SEED-2) — used to decide whether a plot's seed is worth drawing,
    bookkeeping, or exporting at all, before paying for a full `resolve_plot_config()` call."""
    return any(_is_random_layer(layer) for layer in (layers or []))


def _is_random_word(seed) -> bool:
    """True for the spellings that mean "no fixed seed": None (null in YAML) and the word random,
    in any case and with spaces. Mirrors viz_factory._generator, which is what really reads the value."""
    return seed is None or (isinstance(seed, str) and seed.strip().lower() == "random")


def _as_seed(seed):
    """The seed as the number it stands for (the recipe may write 123 or "123"); a value that is
    not a number is returned as written, so that the render refuses it with its own message."""
    try:
        return int(seed)
    except (TypeError, ValueError):
        return seed


_NO_NUMBER = object()


def _written_seed(layer: dict):
    """The number a jitter layer's recipe writes as `random_state`, or _NO_NUMBER when it writes none
    (no key, null, or the word random)."""
    params = layer.get("params") or {}
    if "random_state" not in params or _is_random_word(params["random_state"]):
        return _NO_NUMBER
    return _as_seed(params["random_state"])


def fixed_seed_of(layers: list[dict]):
    """The number written on the first jitter layer of a plot that carries one, or None when no jitter
    layer carries a number. Only a yes/no for callers (Reshuffle is hidden when the recipe fixes a seed);
    the seed each layer really uses is `resolve_layer_seeds`."""
    for layer in (layers or []):
        if _is_random_layer(layer):
            written = _written_seed(layer)
            if written is not _NO_NUMBER:
                return written
    return None


def recipe_pins_random_state(layers: list[dict]) -> bool:
    """True if the recipe's own L4 `layers:` already pins a jitter layer's
    `random_state` to a fixed number (issue #49/REPRO-RESHUFFLE-1) — `None` or the
    string `"random"` both mean "no fixed seed, draw fresh" (viz_factory.py's own
    `_seed_random_components` rule), anything else is a deliberate author pin. Used to
    decide whether a "Reshuffle" control is meaningful: redrawing a seed the recipe
    author already fixed would silently override their choice without being obviously
    so — the control stays hidden in that case."""
    return fixed_seed_of(layers) is not None


def apply_pin_to_layers(layers: list[dict], seed) -> None:
    """Write an audit pin as `random_state` on every random layer, in place: it replaces any number the recipe
    wrote. The one place that writes a seed into layers (the cascade does it)."""
    for layer in layers:
        if _is_random_layer(layer):
            layer["params"] = {**(layer.get("params") or {}), "random_state": seed}


class LayerSeed(NamedTuple):
    """The seed one random layer of a plot uses, and where it comes from.

    index: position of the layer in the plot's `layers:` list. layer: its name.
    source: "audit" (pinned by an audit step), "recipe" (the number the recipe writes on THIS layer), "default"
    (the recipe writes none: the factory's seed, 0 unless the factory was built with another), "recipe default"
    (the recipe writes none on the layer but `plot_defaults.random_state`: PROVISIONAL S3).
    """
    index: int
    layer: str
    seed: Any
    source: str


def resolve_layer_seeds(layers: list[dict], audit_pin=None, *, default, recipe_default=None) -> tuple[LayerSeed, ...]:
    """The seed of every random layer of a plot, in one place (SEED-HOLDS-1, ADR-104).

    Per layer: a seed pinned by an audit step (cascade level L5, every random layer) > the number the recipe
    writes on THIS layer > PROVISIONAL (S3) `plot_defaults.random_state`, the one seed of the whole recipe
    (`recipe_default`) > the default (`default`: the factory's seed, 0) when the layer writes none. A layer that
    writes a number keeps it and never gives it to another layer. Empty when the plot has no random layer.
    (`random_state: null` and the word random are refused by the checker and the factory: a seed is a number.)
    """
    out = []
    for index, layer in enumerate(layers or []):
        if not _is_random_layer(layer):
            continue
        name = layer.get("name") or ""
        written = _written_seed(layer)
        if audit_pin is not None:
            out.append(LayerSeed(index, name, _as_seed(audit_pin), "audit"))
        elif written is _NO_NUMBER and recipe_default is not None:
            out.append(LayerSeed(index, name, _as_seed(recipe_default), "recipe default"))
        elif written is _NO_NUMBER:
            out.append(LayerSeed(index, name, default, "default"))
        else:
            out.append(LayerSeed(index, name, written, "recipe"))
    return tuple(out)


def _named_guides_keep_settings(layer: dict) -> list[dict]:
    """`plotnine_guides` replaces the guide of an aesthetic, so the settings written before would be lost. Its entries that name a kind
    are written as `modif_guides`, which adds the kind to what is written; the other entries (none, false) stay as they are."""
    params = layer.get("params") or {}
    named = {k: v for k, v in params.items() if v in ("legend", "colorbar", "colourbar")}
    if layer.get("name") != "plotnine_guides" or not named:
        return [layer]
    others = {k: v for k, v in params.items() if k not in named}
    kinds = [{**layer, "name": "modif_guides", "params": named}]
    return kinds + ([{**layer, "params": others}] if others else [])


def _dedupe_layers(layers: list[dict]) -> list[dict]:
    """The layers that are drawn, in order.

    `layers` is in tier order (L1 to L5), each with `_tier` (a list without it counts as one tier). For each key the highest
    tier that writes it wins over the lower ones. Inside that tier the LAST layer wins only for the keys of
    `_replaces_within_a_tier`; all other layers stay. Layers without a key (geom, stat, partial theme) all stay.
    """
    last: dict[tuple, int] = {}
    for i, layer in enumerate(layers):
        key = _layer_dedup_key(layer)
        if key is not None:
            last[key] = i

    kept = []
    for i, layer in enumerate(layers):
        key = _layer_dedup_key(layer)
        if key is None or (layer.get("_tier") == layers[last[key]].get("_tier")
                           and (not _replaces_within_a_tier(layer) or i == last[key])):
            kept.append(layer)
    # plotnine drops what was set before when a complete theme is added, so a theme setting written first (a partial theme or an
    # element_*) would be lost: the complete theme goes before the first of them.
    complete = next((i for i, layer in enumerate(kept) if _layer_dedup_key(layer) == ("theme", None)), None)
    first_setting = next((i for i, layer in enumerate(kept) if _is_theme_setting(layer.get("name", ""))), None)
    if complete is not None and first_setting is not None and complete > first_setting:
        kept.insert(first_setting, kept.pop(complete))
    return [part for layer in kept for part in _named_guides_keep_settings(layer)]


def _is_theme_setting(name: str) -> bool:
    """True for a layer that changes properties of the theme: a partial theme or an element_*."""
    return bool(name) and (is_family(name, "element") or (is_family(name, "theme") and is_partial_theme(name)))


# ---------------------------------------------------------------------------
# The computed axis text (L3) yields to the recipe
# ---------------------------------------------------------------------------

# The theme targets that address the tick text of one axis; `axis_text` addresses both. plotnine has no side targets (no `_bottom`,
# `_left`, ...): test_no_layer_lost.py fails if a release adds one.
_AXIS_TEXT_TARGETS = {
    "axis_text_x": ("axis_text_x", "axis_text"),
    "axis_text_y": ("axis_text_y", "axis_text"),
}
# The two spellings of one property of a text element.
_TEXT_PROPERTY_SPELLINGS = (("angle", "rotation"), ("hjust", "ha"), ("vjust", "va"))
# The complete themes that draw no axis text (proved for every registered theme by test_no_layer_lost.py).
_THEMES_WITHOUT_AXIS_TEXT = ("modif_theme_void", "plotnine_theme_void")


def _written_theme_text(layer: dict):
    """(target, element name, parameters) for every theme text setting one layer writes. `base_size` is reported as the size
    of the target `text`."""
    name = layer.get("name") or ""
    params = layer.get("params") or {}
    if name in _TEXT_ELEMENTS:
        element = "element_blank" if name == "modif_element_blank" else "element_text"
        yield params.get("target"), element, {k: v for k, v in params.items() if k != "target"}
    elif name and is_family(name, "theme"):
        for key, value in params.items():
            if key == "base_size":
                yield "text", "element_text", {"size": value}
            elif isinstance(value, dict) and "name" in value:
                yield key, value["name"], value.get("params") or {}
            else:
                yield key, None, {}


def _computed_text_yields(layers: list[dict]) -> list[dict]:
    """The layers with the computed axis text (L3) reduced to what the recipe does not write.

    A recipe that writes anything for the tick text of an axis (its own target or `axis_text`, in any tier) gets no computed
    text for that axis. A general setting (`text`, `base_size`) takes away only the properties it writes, and a blank `text`
    all of them. A theme that draws no axis text gets none."""
    theme_name = next((l["name"] for l in reversed(layers)
                       if _layer_dedup_key(l) == ("theme", None)), None)
    targets: set = set()
    general: set = set()
    all_blank = theme_name in _THEMES_WITHOUT_AXIS_TEXT
    for layer in layers:
        if layer.get("_tier") == "L3":
            continue
        for target, element, params in _written_theme_text(layer):
            if target == "text":
                all_blank = all_blank or element == "element_blank"
                general.update(params)
            else:
                targets.add(target)
    for spellings in _TEXT_PROPERTY_SPELLINGS:
        if general.intersection(spellings):
            general.update(spellings)

    result = []
    for layer in layers:
        if layer.get("_tier") == "L3":
            target = layer["params"]["target"]
            if all_blank or targets.intersection(_AXIS_TEXT_TARGETS[target]):
                continue
            params = {k: v for k, v in layer["params"].items() if k not in general}
            if set(params) == {"target"}:
                continue
            layer = {**layer, "params": params}
        result.append(layer)
    return result


# ---------------------------------------------------------------------------
# Spec normalisation — collect _meta, hard-fail on removed legacy keys
# ---------------------------------------------------------------------------

def normalise_plot_spec(raw_spec: dict) -> dict:
    """Normalise a plot spec: collect gallery/author metadata into _meta.

    Pure transformation of the L4 spec; does not merge tiers. Idempotent.

    Keys not in _CANONICAL_SPEC_KEYS (gallery taxonomy, author notes, etc.) are
    moved into a ``_meta`` passthrough dict and preserved verbatim. serialise_plot_spec
    re-expands ``_meta`` to the top level when writing back to YAML.

    Raises VisualizationError for removed legacy keys (ADR-083):
      - factory_id: replaced by explicit geom_* layers in layers:
      - flat aesthetic keys (x, y, fill, …) at top level: replaced by mapping: block
    """
    # Fast-fail on removed legacy keys — actionable errors with migration instructions.
    if "factory_id" in raw_spec:
        factory_id = raw_spec["factory_id"]
        raise VisualizationError(
            f"Plot spec uses removed key 'factory_id' (value: {factory_id!r}). "
            "factory_id is not accepted any more. Use explicit 'geom_*' layer in "
            "'layers:' and all aesthetics under 'mapping:'.",
            tip=(
                f"Replace 'factory_id: {factory_id}' with the appropriate geom layer "
                "in 'layers:' (for example '- name: plotnine_geom_bar') and write the aesthetics "
                "under 'mapping:'. This is written by hand: no script converts it."
            ),
        )
    flat_aes_found = sorted(_LEGACY_FLAT_AES & raw_spec.keys())
    if flat_aes_found:
        raise VisualizationError(
            f"Plot spec contains flat aesthetic key(s) {flat_aes_found!r} at top level. "
            "Flat aesthetics are not accepted any more. Place all aesthetics under "
            "a 'mapping:' block.",
            tip=(
                "Use 'mapping: {x: col_name, fill: col_name}' instead of top-level "
                "'x: col_name, fill: col_name'. This is written by hand: no script converts it."
            ),
        )

    spec = copy.deepcopy(raw_spec)

    # Collect existing _meta and extract non-canonical keys into it.
    meta: dict = dict(spec.pop("_meta", {}))
    for k in [k for k in list(spec.keys()) if k not in _CANONICAL_SPEC_KEYS]:
        meta[k] = spec.pop(k)

    # Re-attach _meta only when non-empty.
    if meta:
        spec["_meta"] = meta

    return spec


def serialise_plot_spec(canonical: dict) -> dict:
    """Serialise a canonical (normalised) plot spec to a YAML-ready dict.

    The inverse of normalise_plot_spec for BLUEPRINT authoring and data analysis recipe emission:
    - Emits explicit ``mapping:`` (never flat x/y/fill).
    - Emits explicit ``layers:`` (geom is layers[0]).
    - Never emits ``factory_id`` — the canonical form is geom-first.
    - Re-expands ``_meta`` keys back to the top level (taxonomy, author notes).
    - Strips internal ``_tier`` / ``_meta`` markers from layer dicts.

    Round-trip render-equivalence holds: the geom layer and mapping are preserved.
    """
    out: dict = {}

    # `from:` (the place the plot reads, D-1425) first for readability; it is an entry key, so normalise_plot_spec keeps it in `_meta`
    place = canonical.get("from", (canonical.get("_meta") or {}).get("from"))
    if place is not None:
        out["from"] = place

    # mapping (never flat aes)
    mapping = canonical.get("mapping")
    if mapping:
        out["mapping"] = dict(mapping)

    # layers — strip internal keys, always include even when empty list
    raw_layers = canonical.get("layers")
    if raw_layers is not None:
        clean: list = []
        for layer in raw_layers:
            entry: dict = {"name": layer["name"], "params": dict(layer.get("params", {}))}
            clean.append(entry)
        out["layers"] = clean

    # scalar optional fields
    for key in ("theme", "facet_by", "palette"):
        val = canonical.get(key)
        if val:
            out[key] = val

    # collection optional fields (only when non-empty)
    for key in ("labels", "guides", "filters"):
        val = canonical.get(key)
        if val:
            out[key] = val

    # re-expand _meta keys to top level (taxonomy, author notes, etc.)
    for k, v in (canonical.get("_meta") or {}).items():
        if k != "from":
            out[k] = v

    return out


# ---------------------------------------------------------------------------
# Default axis and legend titles (D-0892)
# ---------------------------------------------------------------------------

# The aesthetics that have an axis or a legend title. `group`, `label`, `sample` and the interval ends (ymin, ymax, xend ...) have none.
TITLED_AESTHETICS = ("x", "y", "color", "colour", "fill", "size", "shape", "alpha", "linetype", "stroke")


def default_titles(mapping: dict) -> dict:
    """`{aesthetic: title}` for each mapped aesthetic whose readable title differs from the column name (D-0892).

    When a recipe writes no title for an axis or a legend, plotnine shows the column name as it is ("mean_resistance"); the factory
    shows the column name with its underscores written as spaces ("mean resistance"), the same rule as `utils.display_names`. Only TITLES
    change: tick values, legend entries and facet labels are data and are never rewritten, and the names of the columns are not touched.
    A title the author writes (a `labs`, `xlab`, `ylab` or `ggtitle` layer, a scale `name`, a guide `title`, the spec's `labels` block)
    always wins: `VizFactory.render` applies these defaults first and everything the author writes comes after them.
    A column whose name holds no underscore needs no entry: plotnine already shows its name. A mapping value that is not text is left alone.
    """
    from utils.display_names import readable_name
    titles: dict = {}
    for aesthetic in TITLED_AESTHETICS:
        column = mapping.get(aesthetic)
        if not isinstance(column, str):
            continue
        title = readable_name(None, column)
        if title != column:
            titles[aesthetic] = title
    return titles


# ---------------------------------------------------------------------------
# L3 — Optimisation layer
# ---------------------------------------------------------------------------

def compute_optimisation_layer(
    seed: dict,
    raw_spec: dict,
    df_collected,  # pandas DataFrame | None
) -> list[dict]:
    """Compute visual-only L3 optimisation layers from data characteristics.

    Currently implements the axis text auto-adjustment (size, rotation and alignment of the tick text; never a title).

    Returns a list of element_text layer dicts.  These are positioned at L3; `_computed_text_yields` removes
    from them whatever the recipe writes about the axis text, in any tier.
    """
    if df_collected is None:
        return []

    # Derive mapping from seed (already has L2) + peek at raw_spec for L4 mapping
    mapping = dict(seed.get("mapping") or {})
    if not mapping:
        raw_mapping = raw_spec.get("mapping") or {}
        mapping = dict(raw_mapping)

    x_col = mapping.get("x")
    y_col = mapping.get("y")

    if x_col is None and y_col is None:
        return []

    try:
        import pandas as pd
    except ImportError:
        return []

    layers = []

    # ── X-axis ──
    x_kwargs: dict = {}
    if x_col is not None and x_col in df_collected.columns:
        col = df_collected[x_col]
        if not (pd.api.types.is_numeric_dtype(col) or
                pd.api.types.is_datetime64_any_dtype(col)):
            unique_vals = col.dropna().unique()
            n_unique = len(unique_vals)
            max_len = max((len(str(v)) for v in unique_vals), default=0)
            if max_len > 12:
                x_kwargs = {"rotation": 45, "size": 8, "ha": "right"}
            elif max_len > 6:
                x_kwargs = {"rotation": 35, "size": 9, "ha": "right"}
            elif n_unique > 12:
                x_kwargs = {"size": 8}
            elif n_unique > 6:
                x_kwargs = {"size": 9}

    # ── Y-axis ──
    y_kwargs: dict = {}
    if y_col is not None and y_col in df_collected.columns:
        col = df_collected[y_col]
        if not (pd.api.types.is_numeric_dtype(col) or
                pd.api.types.is_datetime64_any_dtype(col)):
            unique_vals = col.dropna().unique()
            n_unique = len(unique_vals)
            max_len = max((len(str(v)) for v in unique_vals), default=0)
            if n_unique > 20 or max_len > 20:
                y_kwargs = {"size": 7}
            elif n_unique > 12 or max_len > 12:
                y_kwargs = {"size": 8}
        else:
            n_unique = df_collected[y_col].dropna().nunique()
            if n_unique > 20:
                y_kwargs = {"size": 7}
            elif n_unique > 12:
                y_kwargs = {"size": 8}

    if x_kwargs:
        layers.append({
            "name": "modif_element_text",
            "params": {"target": "axis_text_x", **x_kwargs},
        })
    if y_kwargs:
        layers.append({
            "name": "modif_element_text",
            "params": {"target": "axis_text_y", **y_kwargs},
        })

    return layers


# ---------------------------------------------------------------------------
# Main resolver
# ---------------------------------------------------------------------------

def _refuse_doubles(raw_spec: dict, default_layers) -> None:
    """A later setting that cancels an earlier one of the same list is refused (`utils.double_settings`, the rule of the recipe check)."""
    plot_layers = raw_spec.get("layers") or []
    found = [(f"plot_defaults layer {number}: {what}", fix) for number, what, fix in doubled_layers(default_layers)]
    found += [(f"{path}: {what}", fix) for path, what, fix in doubled_spellings(default_layers, "plot_defaults.layers")]
    found += [(f"layer {number}: {what}", fix) for number, what, fix in [*doubled_layers(plot_layers), *lost_facet_by_of(raw_spec)]]
    found += [(f"{path}: {what}", fix) for key in ("mapping", "layers", "labels", "guides")
              for path, what, fix in doubled_spellings(raw_spec.get(key), key)]
    if found:
        raise VisualizationError(found[0][0], tip=found[0][1])


def resolve_plot_config(
    raw_spec: dict,
    plot_defaults: dict,
    df_collected,  # pandas DataFrame | None
    *,
    seed_pin: dict | None = None,
) -> dict:
    """Resolve the five-tier cascade to a single flat config dict.

    Parameters
    ----------
    raw_spec : dict
        The plot spec from analysis_groups.<grp>.plots.<id>.spec (L4).
    plot_defaults : dict
        Data analysis recipe-level plot_defaults block (L2).
    df_collected : pd.DataFrame | None
        Materialised DataFrame used by the L3 optimisation layer.
        Pass None to skip optimisation (testing / headless contexts).
    seed_pin : dict | None
        The per-plot override of HOME (L5). Only its `random_state` (the Reshuffle pin) is read.

    Returns
    -------
    dict with keys:
      mapping, layers, theme, facet_by, palette, palette_scope,
      labels, guides, filters, element_text,
      _provenance, _unknown_plot_defaults_keys

    The `_provenance` dict maps config keys → "L1".."L5".
    The `_unknown_plot_defaults_keys` list names unrecognised plot_defaults keys
      — the caller (VizFactory) should emit PipelineError warnings for each.
    """
    provenance: dict[str, str] = {}
    unknown_pd_keys: list[str] = []

    # ── Accumulate layers in tier order (L1 → L5); dedup at the end ─────────
    all_layers: list[dict] = []

    # ── L1: Built-in defaults ────────────────────────────────────────────────
    seed: dict = copy.deepcopy(_BUILTIN_DEFAULTS)
    for layer in _L1_LAYERS:
        all_layers.append(copy.deepcopy(layer))
    for key in ("mapping", "palette", "facet_by",
                "labels", "guides", "filters"):
        provenance[key] = "L1"
    # the theme is not an app default: the plot is drawn with plotnine's own unless a recipe writes one (D-0258)
    provenance["theme"] = "plotnine"

    # ── L2: plot_defaults ────────────────────────────────────────────────────
    for key, val in (plot_defaults or {}).items():
        if key in _REMOVED_PLOT_DEFAULTS_KEYS:
            # WHY: the checker refuses these keys, so HOME never gets here; a script or Blueprint's preview can. They did
            # nothing for the picture, and ignoring one would let a recipe look as if it set a font or a legend.
            raise VisualizationError(
                f"plot_defaults.{key} was removed from the recipe format: the key did nothing.",
                tip=("Remove the key. Set the font, the legend and the panel spacing with a theme layer, for example "
                     "layers: [{name: modif_theme_bw, params: {legend_position: bottom}}]; the axis text of the app is changed "
                     "per axis with an element_text layer."))
        if key == "layers":
            for number, layer in enumerate(val or [], start=1):
                all_layers.append({**layer, "_tier": "L2", "_layer_no": number})
        elif key == "palette":
            seed["palette"] = val
            provenance["palette"] = "L2"
        elif key == "theme":
            # theme name from plot_defaults becomes a layer at L2 tier
            all_layers.append({"name": val, "params": {}, "_tier": "L2"})
            provenance["theme"] = "L2"
        elif key in _VALID_PLOT_DEFAULTS_KEYS:
            seed[key] = val
            provenance[key] = "L2"
        else:
            unknown_pd_keys.append(key)

    # ── L3: Optimisation (computed from data + spec) ─────────────────────────
    opt_layers = compute_optimisation_layer(seed, raw_spec, df_collected)
    for layer in opt_layers:
        all_layers.append({**layer, "_tier": "L3"})

    # ── L4: Plot spec ────────────────────────────────────────────────────────
    spec = normalise_plot_spec(raw_spec)
    _refuse_doubles(raw_spec, (plot_defaults or {}).get("layers"))

    # WHY: `facet_by` inside `mapping:` is the documented spelling (rules_data_analysis_recipe_structure.md
    # section 8; the Blueprint mapping form writes it there). Plotnine has no such aesthetic and ignores it
    # silently, so without this the plot got no panels (issue #65). A spec-level `facet_by` wins over it.
    if isinstance(spec.get("mapping"), dict) and "facet_by" in spec["mapping"]:
        mapping = dict(spec["mapping"])
        facet_from_mapping = mapping.pop("facet_by")
        spec = {**spec, "mapping": mapping}
        if facet_from_mapping and not spec.get("facet_by"):
            spec["facet_by"] = facet_from_mapping

    # Mapping
    if spec.get("mapping"):
        seed["mapping"] = spec["mapping"]
        provenance["mapping"] = "L4"

    # facet_by
    if spec.get("facet_by"):
        seed["facet_by"] = spec["facet_by"]
        provenance["facet_by"] = "L4"

    # palette (per-plot override beats plot_defaults)
    if spec.get("palette"):
        seed["palette"] = spec["palette"]
        provenance["palette"] = "L4"

    # filters (T3 predicate pushdown — only from spec)
    if spec.get("filters"):
        seed["filters"] = list(spec["filters"])
        provenance["filters"] = "L4"

    # labels: the flat `labels` block of the plot. The figure title is not seeded from anywhere: it comes only from a
    # labs layer (D-0253).
    labels = dict(spec.get("labels", {}))
    if labels:
        seed["labels"] = labels
        provenance["labels"] = "L4"

    # guides
    for what, suggestion in guides_block_problems(raw_spec.get("guides")):
        raise VisualizationError(what, tip=suggestion)
    if spec.get("guides"):
        seed["guides"] = dict(spec["guides"])
        provenance["guides"] = "L4"

    # theme at spec level → inject as a layer at L4
    if spec.get("theme"):
        all_layers.append({"name": spec["theme"], "params": {}, "_tier": "L4"})
        provenance["theme"] = "L4"

    # spec layers
    for number, layer in enumerate(spec.get("layers", []), start=1):
        # `_layer_no` is the position in the author's list, so an error names the layer the author wrote
        all_layers.append({**layer, "_tier": "L4", "_layer_no": number})

    # facet_by flat key → inject facet_wrap if no explicit facet_ layer in spec
    if spec.get("facet_by") and not any(
        is_family(l.get("name", ""), "facet") for l in spec.get("layers", [])
    ):
        all_layers.append({
            "name": "plotnine_facet_wrap",
            "params": {"facets": f"~{spec['facet_by']}"},
            "_tier": "L4",
        })

    # ── L5: the seed pin of the plot (Reshuffle) ─────────────────────────────
    # Only the seed pin is read (D-1304: the colour, theme and geom keys that D-0665 stopped authoring are not applied;
    # the recipe alone decides them). Any other key of the override is ignored.
    # random_state (issue #39/ADR-097 decision 2): pin or reshuffle the seed for every
    # jitter-capable layer this plot has, overriding whatever the recipe itself set.
    # Mutates the already-appended L1-L4 layers in place, before dedup; a plot with no
    # jitter at all has no layer to match, so this is a no-op for it.
    if seed_pin and "random_state" in seed_pin:
        apply_pin_to_layers(all_layers, seed_pin["random_state"])
        provenance["random_state"] = "L5"

    # ── Deduplicate layers ───────────────────────────────────────────────────
    seed["layers"] = _dedupe_layers(_computed_text_yields(all_layers))

    # ── Derive convenience fields from resolved layers ───────────────────────
    # theme: name of the surviving complete theme_* layer, or plotnine's own default when the recipe writes none
    resolved_theme = PLOTNINE_DEFAULT_THEME
    for layer in reversed(seed["layers"]):
        if is_family(layer.get("name", ""), "theme") and not is_partial_theme(layer["name"]):
            resolved_theme = layer["name"]
            break
    seed["theme"] = resolved_theme

    # palette_scope: which aesthetics the palette applies to
    scope: set[str] = set()
    if "fill" in seed["mapping"]:
        scope.add("fill")
    if "color" in seed["mapping"] or "colour" in seed["mapping"]:
        scope.add("color")
    # Check if any surviving scale_fill_* blocks palette injection for fill
    has_scale_fill = any(
        is_family(l.get("name", ""), "scale") and scale_aesthetic(l["name"]) == "fill" for l in seed["layers"]
    )
    has_scale_color = any(
        is_family(l.get("name", ""), "scale") and scale_aesthetic(l["name"]) == "color" for l in seed["layers"]
    )
    # Scope excludes axes already covered by an explicit scale layer
    if has_scale_fill:
        scope.discard("fill")
    if has_scale_color:
        scope.discard("color")
    seed["palette_scope"] = scope

    # element_text: compact view of optimisation axis overrides (for callers that
    # need the values directly without walking the layers list)
    element_text_map: dict = {}
    for layer in seed["layers"]:
        if layer.get("name") in _TEXT_ELEMENTS:
            target = (layer.get("params") or {}).get("target")
            if layer["name"] == "modif_element_blank":
                element_text_map.pop(target, None)
            elif target:
                element_text_map.setdefault(target, {}).update(
                    {k: v for k, v in layer["params"].items() if k != "target"})
    seed["element_text"] = element_text_map

    # ── Metadata ─────────────────────────────────────────────────────────────
    seed["_provenance"] = provenance
    seed["_unknown_plot_defaults_keys"] = unknown_pd_keys

    return seed
