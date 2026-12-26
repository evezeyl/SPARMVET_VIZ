---
trigger: always_on
deps:
  provides: [rule:artist_pillar, rule:plotnine_parity, rule:core_geoms_standard]
  documents: [libs/viz_factory/src/viz_factory/viz_factory.py, libs/viz_factory/src/viz_factory/geoms/core.py, libs/viz_factory/src/viz_factory/themes/core.py, libs/viz_factory/src/viz_factory/registry.py, libs/viz_factory/src/viz_factory/engine_python_plotnine.py, libs/viz_factory/src/viz_factory/plot_config_resolver.py]
  consumed_by: [.claude/rules/rules_agent_role_bioscientist.md, .claude/knowledge/dependency_index.md]
---

# Viz Factory & Artist Pillar Protocols (rules_viz_factory.md)

**Authority:** Defines the Artist Pillar standards and Plotnine parity requirements.

## 1. The Artist Parity Mandate (ADR-106 V9; D-0211, D-0212)

The earlier citation "ADR-036" was wrong (ADR-036 is the ID sanitation); the rule "the `viz_factory` MUST maintain 1:1 functional parity" is replaced by ADR-106 V9, D-0211 and D-0212.

Design: parity with plotnine, what is registered and what is missing: `.claude/design/plot_config_cascade.md` section 2.4.

- **Maintenance**: Upon Plotnine library updates, the agent MUST perform an integrity audit to identify new visual components or parameter changes.
- **Verification**: All new components MUST pass the 1:1:1 evidence loop (Data analysis recipe -> Data -> Plot) before being marked as [DONE].

### 1a. Names of the plot components

Status: built (D-0091, D-0210, D-0218). Every registered component has one of the prefixes below; an old name is refused and the message names the new one. `libs/viz_factory/tests/test_component_plotnine_field.py` checks what each component says it is to plotnine (exact, modified or own).

- `plotnine_<name>`: the component is exactly the plotnine object `<name>`, nothing changed (D-0091, D-0210).
- `modif_<name>`: the plotnine object `<name>` with a documented change, for example other argument defaults (D-0091, D-0210).
- The exact `plotnine_<name>` is always registered next to a `modif_<name>` (D-0091, D-0210).
- `step_<name>`: a composite of several components (D-0091, D-0210).
- Old names without a prefix are not accepted. An old name is refused with "did you mean" (D-0091).
- The registering decorator keeps a field that says exact, modified or own. A test checks that the prefix and the field agree (D-0092).
- Full parity: the 30 plotnine objects that need no extra package are registered (D-0212).
- Both spellings of the 15 name pairs (`colour` and `color`, `theme_grey` and `theme_gray`, `geom_bin2d` and `geom_bin_2d`) are registered, each exact (D-0213).
- A shortcut component that an exact plotnine component already does is deleted. A recipe writes the exact plotnine component with its arguments (D-0211). Exception, her words: "only functional modifications that are important could eventually be kept"; such a one is kept as a `modif_<name>` next to its exact original (D-0211, D-0210).
- Names written as values stay plotnine's own names (`geom: geom_area`, `stat: stat_bin`, `position: position_identity`) (D-0214).
- The same logic as the Polars actions (`polars_`, `modif_`, `step_`): `.claude/design/recipe_format_spec.md`, DEC31 (D-0091, D-0210).
- Not decided yet: how arguments and nested objects (positions, theme elements, guides, functions as parameters) are passed. This will follow (D-0218).

## 2. The Law of Aesthetics (Data analysis recipe Mapping)

- **Agnostic Mapping**: Component wrappers MUST NOT hardcode aesthetic defaults unless required for stability. Parameters must be passed through from the YAML `spec`.
- **Typo Defense**: All component handlers MUST be registered via `@register_plot_component`. Invalid components requested in a data analysis recipe MUST trigger a `VisualizationError` with closest-match suggestions.
- **Prefixed names**: the naming rule of section 1a applies to every component (D-0218). An old name without a prefix is refused and the message names the new one (D-0091).

## 3. The 1:1:1 Evidence Loop (Testing)

No visual component is considered verified without:

1. **A recipe example**: the `yaml_example` of its registration (a component without one fails the tests).
2. **Data** with the columns the component needs.
3. **A rendered picture**: `libs/viz_factory/tests/test_every_yaml_example_renders.py` draws the example of every registered component on such data (its lists `NOT_JUDGED` and `KNOWN_DEFECTS` name the exceptions, with reasons); `libs/viz_factory/tests/debug_gallery.py` writes PNG files to look at.

## 4. Predicate Pushdown — UI Filter Contract

Design (the predicate pushdown interface, ADR-024): `.claude/design/plot_config_cascade.md` section 7.2; HOME passes no exploration filter to a plot (D-0327).

**Authoritative op list:** `eq`, `ne`, `gt`, `ge`, `lt`, `le`, `in`, `not_in`, `between`, `has_value`.

- `in` / `not_in`: `value` must be a Python list; values are compared typed, in the type of the column (ADR-104 point 7: `utils.filter_values.filter_condition`, shared with the HOME table and the recipe action `modif_filter`). Only a column of another type (Categorical, Datetime) compares text.
- `between`: `value` must be `[lo, hi]`; uses `pl.col(c).is_between(lo, hi, closed=...)`. Honours optional `closed` field (`'both'` default, `'left'`, `'right'`, `'none'`); needs a number or a date column.
- `has_value`: takes no value. It keeps the rows that are not empty (null) and, in a column of decimal numbers (`Float`), not NaN; an empty text is a value. A filter and an audit step only: it is not an operator of `modif_filter`; the audit recipe writes it as `polars_drop_nulls`, plus `polars_drop_nans` for decimal numbers, each with `subset: [<column>]` (D-1854).
- Adding new ops requires updating `viz_factory.py:render()` **and** documenting here.
- The `dtype` key from the filter builder is UI-layer metadata — strip it before injecting into `plot_config["filters"]`.

Design (the auto axis label rule of `compute_optimisation_layer`, default titles): `.claude/design/plot_config_cascade.md` sections 6.1 and 6.3.

## 5. Theme Sovereignty

Design (the authoritative theme, third-party themes): `.claude/design/plot_config_cascade.md` section 6.2.

## 6. Palette Injection (ADR-081, BP-COLOR-3)

Design (construction, the recipe keys, the resolution order, the scale injection rules and guards): `.claude/design/plot_config_cascade.md` sections 5.1 and 5.2; the key values: `.claude/design/recipe_format_spec.md` section 7.8. Rule for agents that stays here:

- Never reads `config/palettes.yaml` directly — library must remain file-system-independent (ADR-011).

## 7. Plot Configuration Cascade (designed 2026-05-10, VIZFAC-PLOT-CASCADE-1)

Design (the five tiers, the resolution rule, the `layers:` exception, the names in the cascade, the engine of a component, L5 and what remains of it): `.claude/design/plot_config_cascade.md` section 3 and section 2.1. Rule for agents that stays here:

- L3 (optimisation) is **purely visual/aesthetic** — MUST NOT change `mapping`, `layers`, `geom_*`, `filters`, or `palette`. Allowed: axis text rotation/size, panel spacing, density-aware positions.

## 8. Reproducibility and the random seed (ADR-090)

The same data and the same data analysis recipe must give the same picture. Every random component is seeded: an exact one by the seed written in the recipe, so that a reader of the recipe sees it; a `modif_` one by its own default seed:

- `DEFAULT_RANDOM_STATE = 0` in `viz_factory.py` is the default seed of the `modif_` components.
- A layer sets its own with `random_state` (for example `modif_position_jitter` with `random_state: 123`); a seed set on the layer wins over the factory's.
- `VizFactory(random_state=...)` changes the default seed of the `modif_` components for the whole factory; an exact layer takes no seed from it. This is the way to fix or vary that seed in tests.
- The seed is handed to plotnine as a numpy generator, never as a bare number: plotnine treats `random_state=0` as "no seed" (it checks `if not random_state`).
- A seed is a number: `random_state: null` or the word `random` on a random layer or in `plot_defaults` is refused by the checker (PS04, PD01) and by the render (`viz_factory._refuse_unseeded_layer`), because the same recipe must give the same picture; every seed that is used is written in the recipe or the audit recipe (D-0056; D-0004 is replaced on this point; built, refusal wording provisional). `VizFactory(random_state=None)` stays only as the handle of a test. A seed fixed in the recipe holds; the app does not overwrite it (D-0052; built: Reshuffle is hidden when the recipe fixes a seed, `plot_config_resolver.fixed_seed_of`).
- An exact random layer (`plotnine_<name>` that is jitter, sina, placed with `position: jitter` or `jitterdodge`, or a summary that resamples) is refused when no seed is written, on the layer or once in `plot_defaults: random_state`; the layer's number wins; 0 is a seed. The `modif_` component brings its own default seed.
- The Reshuffle button of a plot with a random layer is offered only in Audit mode (D-0341; built). How a reshuffle is written down as an audit step at the right place, and whether registered components carry a field that marks a seed requirement, is not decided (D-0341).
- The order of the groups of a plot does not depend on the hash seed either: a text column with a missing value is ordered by `viz_factory/group_order.py` (real values in code order, the missing values last, D-1299), installed when `viz_factory.viz_factory` is imported; the recipe's own order (an `Enum` column) and its named missing values come first. Design: `.claude/design/plot_config_cascade.md` section 6.4; test: `libs/viz_factory/tests/test_missing_values_order.py`.
- A new random component must be seeded in `_seed_random_components`, and `libs/viz_factory/tests/test_reproducible_render.py` must cover it.
