# Plot engine

Status: consolidated 2026-12-12 (task CONSOL-PLOT-ENGINE; ledger D-0605, D-1255 to D-1262). This is the ONE page of the plot engine: how a plot is drawn from a recipe's plot entry and a table, which components exist and how they are named, how the plot configuration is resolved (the cascade), how colours, themes, labels and seeds are decided, and how a plot that cannot be drawn says so. The file name `plot_config_cascade.md` is kept because code comments and records point to it (D-0605); the page is the plot engine as a whole, not only the cascade. Where it differs from an older text, this page wins; the older texts and the place each element went are listed in "Sources consolidated" (`.claude/design/consolidation/plot_engine/`).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where there is file:line evidence or a run. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code is not what the decision says. "Open for Eve" lists real conflicts and unanswered points; nothing in them is chosen here.

## Not in this page

| Topic | Where it is |
|---|---|
| The keys of a plot entry and of `plot_defaults`, their values, the checker codes (P, PD, PS) | `recipe_format_spec.md` sections 7.7 and 7.8 |
| The build of the tables a plot reads, the tiers, the keys, the opening, the large-plot warning (1,000,000 rows) | `data_engine.md` (sections 8 and 11) |
| What HOME shows: the Reshuffle button, the seed shown beside the plot, the Audit mode plot area, the plot notices | `spaces/HOME.md` |
| What an export holds of a plot: pictures, the seeds written, the plot warnings in the record | `export_specification.md` |
| The Gallery picture, its key and its tag checks (`preview_plot.png`, `preview_plot.picture_key.json`) | the GALLERY document (planned) |
| The user book pages on plots (`docs/`) | follow later (D-1260) |

## 1. Purpose and rules that hold everywhere

The plot engine takes one plot entry of a recipe and the table that plot reads, and returns a drawn figure. The same recipe and the same data give the same picture; a plot that cannot be drawn says why in plain words and never draws something else.

| Rule | Source |
|---|---|
| The same data and the same recipe give the same picture: every random layer has a seed written in the recipe or in the audit | D-0052, D-0056, ADR-090 |
| No silent error: a part that cannot be applied is an error or a warning that reaches the user, never skipped | D-0050 |
| An exploration filter never changes a plot | D-0327 |
| No code is executed from recipe text; a `stat_function` written as text is refused | D-0273, D-0274 |
| The figure text (axis names, legend names, title) is written only in the `labs` layer; names of tabs are `ui_label` | D-0253 |
| The recipe is the scientific document: a seed or an option fixed in the recipe holds; the app does not overwrite it | D-0052 |
| What is registered is exact plotnine; what plotnine has and the registry lacks is listed, not hidden | ADR-106 point V9, D-0212, D-0213 (see 2.4 and "Settled by Eve") |

Words. Plot entry = the mapping under `analysis_groups.<group>.plots.<plot id>` (there is no `spec:` key, D-0237). Component = a registered plot part (a geom, stat, scale, theme, facet, coord, position, guide, element or label). Layer = one component call in the `layers:` list. Cascade = the five tiers L1 to L5 that decide the one resolved configuration of a plot. Plot engine = the library that draws (today `python-plotnine`).

## 2. Engines and the registry of components

### 2.1 The plot engine

The engine that draws a plot is chosen by the `plot_engine` key of the plot entry, else of the recipe; a recipe states it (D-0029, D-0219, D-0236). The engine names are an open list: a new name ships with an app release, and an app without its library refuses the value with "no library for this engine in this app" and lists the engines it has (D-0239). The plot engine is in no table key (D-0240). What a drawn plot records for the export (engine, applied theme) is `PlotEngines.record_of` (D-0248).

Built: `app/shared/engines.py` holds `REGISTRY` (line 36), `plot_entry` (53) and `PlotEngines` (65); the one entry of the only plot engine is `libs/viz_factory/src/viz_factory/engine_python_plotnine.py:23` (`ENTRY = PlotEngineEntry(engine, factory=VizFactory, applied_theme)`). The data side of the same registry is in `data_engine.md` 5.1.

### 2.2 Components and the registration

A component is registered with `@register_plot_component(name, ui_schema, engine=)` (`registry.py:50`). Three parallel registries hold the callable, its `ui_schema` and its engine (`PLOT_COMPONENTS`, `COMPONENT_SCHEMAS`, `COMPONENT_ENGINES`; D-0238: every entry carries the field `engine`, and a `modif_` or `step_` name carries no engine in the name). A component named in a recipe but not registered raises `VisualizationError` with "did you mean" suggestions (D-0091, ADR-079). `get_component` (`registry.py:119`) wraps each component with the text check of 7.1.

Each entry carries the field `plotnine`: `exact` (the plotnine object, nothing changed), `modified` (a documented change) or `own` (no plotnine equivalent). A test checks that the field and the facts agree, and that the parameters of an `exact` component are read from plotnine itself (`parameters.exact_parameters`) (ADR-106 V1, V3; D-0092). Every component carries `description` and `yaml_example` in its `ui_schema` (ADR-075).

Built, by a run of the registry on 2026-12-12 (plotnine 0.15.4): 191 components, 191 schemas; `plotnine` field: exact 123, modified 46, own 22; every one has the engine `python-plotnine`.

### 2.3 Names

DECIDED, NOT BUILT (see "Built differs"):

| Name | Means | Source |
|---|---|---|
| `plotnine_<name>` | exactly the plotnine object `<name>`, nothing changed | D-0091, D-0210 |
| `modif_<name>` | the plotnine object with a documented change; the exact one is always registered next to it | D-0091, D-0210 |
| `step_<name>` | a composite of several components | D-0091, D-0210 |

Further decided points: a shortcut component that an exact plotnine component already does is deleted, and a recipe writes the exact component with its arguments (D-0211); a `modif_` exists only when it does more than change argument values, so as few as possible (D-0254, which amends D-0210); both spellings of the 15 name pairs (`colour` and `color`, `theme_grey` and `theme_gray`, `geom_bin2d` and `geom_bin_2d`) are registered, each exact (D-0213); names written as values stay plotnine's own (`geom: geom_area`, `stat: stat_bin`, `position: position_identity`) while the `theme:` key becomes a component call, and this must be tested thoroughly (D-0214); old names without a prefix are refused with "did you mean" (D-0091); a bundle whose recipe uses old component names is refused at import with a plain message, and the app converts nothing (D-0207); the prefix rule is written into the rule file (D-0218); the registering decorator keeps the field that says exact, modified or own, and a test checks that prefix and field agree (D-0092). A typed value (a library object with parameters in the slot where plotnine takes it) is written `{name: ..., params: {...}}` (D-0277). How arguments and nested objects are passed in general is not decided (D-0218 leaves it open). Today the registered names carry no prefix and the old names are accepted; the rename is open as tasks V1-B, V1-B-AUDIT, VIZ-OWN-22-1 and IMPORT-OLD-BUNDLE-MESSAGE-1 (`tasks.md`).

### 2.4 Parity with plotnine

Decided: full parity, meaning the 30 plotnine objects that need no extra package are registered (D-0212); both spellings of the 15 pairs (D-0213); `theme_get`, `theme_set` and `theme_update` are not registered, because they read or change plotnine's global default and do not draw a theme (D-0245). ADR-106 V9 replaced the old "Artist Parity Mandate" wording (the MUST of `rules_viz_factory.md` section 1 cited ADR-036, which is not about plotnine; the parity rule is ADR-106 V9): what is registered is exact or marked, and what plotnine has and the registry lacks is listed and tested, not claimed.

Built: `libs/viz_factory/tests/test_registry_audit_vs_plotnine.py` runs plotnine and classifies every public plotnine object: a registered component, a named non-component (13), a spelling of a registered one that is not registered (15) or a known gap (35). It pins the numbers (232 plotnine names, 169 registered by plotnine name) and the 22 own names, so a new plotnine object at an upgrade fails until somebody classifies it. D-0212 and D-0213 are not met today: see "Settled by Eve" and "Built differs" 1.

## 3. The cascade

### 3.1 The five tiers

One plot has one resolved configuration. It is the result of five tiers merged by one pure function, `resolve_plot_config(raw_spec, plot_defaults, df_collected, *, aesthetic_override=None)` (`plot_config_resolver.py:558`), called once inside `VizFactory.render` (defined at `viz_factory.py:177`, the call at `:273`). The function imports no plotnine.

| Tier | Source | Who writes it |
|---|---|---|
| L5 | the pin of the plot's seed and, in the code, `aesthetic_override` (3.4) | the analyst in Audit mode (the pin only) |
| L4 | the plot entry | the recipe author |
| L3 | the optimisation layer: computed from data and entry, visual only (6.1) | nobody: emitted by the factory |
| L2 | the recipe's `plot_defaults` block | the recipe author |
| L1 | the factory's built-in defaults: `coord_cartesian`, `facet_null`. No theme (D-0258) | the developer |

Resolution rule: a higher tier wins per key (winner takes all, no merging of values; when two tiers compete for one key the higher one wins silently, for example L5 `palette: foo` over L4 `palette: bar`). Component wrappers hardcode no aesthetic default unless stability needs it: parameters pass through from the plot entry (`rules_viz_factory.md` section 2, Agnostic Mapping). The `layers:` list is the exception (3.2). Every resolved key carries its provenance (`_provenance`), so a test and a report can say which tier set it. Built: `plot_config_resolver.py:558` (resolver), `:56` (`PLOTNINE_DEFAULT_THEME = "theme_gray"`, only the NAME reported for a plot with no theme written; no theme is injected). D-0258 decided this: a plot with no theme written is drawn with plotnine's own default, and the earlier built-in `theme_bw` was removed.

### 3.2 The `layers:` list: append, then deduplicate

Layers of all tiers are appended in the order L1, L2, L3, L4, L5 and then deduplicated by a key; the LAST layer of a key wins (`_dedupe_layers`, `plot_config_resolver.py:297`; key `_layer_dedup_key`, `:128`).

| Layer | Key | Result |
|---|---|---|
| `geom_*`, `stat_*` | none | never deduplicated: they accumulate |
| complete theme (`theme_bw`, `theme_void`, ...) | ("theme") | the later complete theme replaces the earlier (rule A, D-0244) |
| partial theme (a setting such as `theme_legend_position`; it wraps `plotnine.theme`) | none | added to the theme, never replaces a complete theme |
| `coord_*` | ("coord") | the last wins |
| `facet_*` | ("facet") | the last wins; the settings `facet_scales`, `facet_space`, `facet_margins`, `facet_labeller` each have their own key and do not replace the facet |
| `scale_fill_*`, `scale_color_*` and `scale_colour_*`, `scale_x_*`, `scale_y_*`, other `scale_*` | one slot per family | the last wins |
| `element_text` | per target (`axis_text_x`, ...) | the last wins per target |
| anything else | its exact name | the last wins |

A complete theme is moved before the first partial one, so a partial setting is never lost. Rule A (D-0244): a plot that writes its own complete theme loses the font and legend settings of a default theme; the docs and BLUEPRINT tell the author, the checker gives a one-line note when a complete plot theme replaces a default that has settings (not silent), and a copy-and-edit custom theme template is part of the design (D-0244, D-0256; the template page is not verified as built).

Built differs: none found for these rules; `libs/viz_factory/tests/test_plot_config_resolver.py` pins them (the truth table: a tier and its winner for each theme, axis-text, palette and dedup case).

### 3.3 The canonical plot model

A plot entry is read into one canonical model (`normalise_plot_spec`, `plot_config_resolver.py:331`) and written back (`serialise_plot_spec`, `:383`), so that BLUEPRINT and the factory read the same shape (ADR-083). The keys are the plot entry keys of the spec (`utils.recipe_check.plot_keys`); `_meta` passes through unchanged. A removed key (`factory_id`) or a flat aesthetic (`x:`, `y:` at the top of the entry) raises `VisualizationError` and is not translated (`:348`); an unknown plot key is refused by the factory (`unknown_spec_keys`, `:84`). `facet_by` inside `mapping` is moved to the entry level and a `facet_wrap` is added when the entry has no facet layer (issue #65). The authoring side (how BLUEPRINT loads, edits and commits a plot entry, `_meta` round trip, the commit bug of tier 3) is in `plot_authoring_model.md`.

### 3.4 What remains of L5

D-0665 removed the AUTHORING of `aesthetic_override` in HOME (the Plot Style panel and its colour, shape and fill pop-up). What stays: tier L5 of the cascade, and the dict `t3_plot_overrides` {plot sub-tab id: overrides} in the session, which holds the pin of a plot's seed (the Reshuffle): one entry per plot, no cross-plot propagation. The meaning of the keys the resolver still reads:

| L5 key | Effect | Evidence |
|---|---|---|
| `random_state` | the pin of the seed of the random layers of that plot (4.2) | `apply_pin_to_layers` `plot_config_resolver.py:249`; `app/modules/plot_seeds.py:34` |
| `fill_palette` | becomes the plot's `palette` | resolver, tested |
| `fill_color` | a `scale_fill_manual` layer with one colour | resolver, tested |
| `fill_color` and `fill_palette` together | `fill_palette` wins and a warning is emitted (`_l5_mutex_warn`, `viz_factory.py`) | tested |
| `theme` | replaces the L4 and L2 theme | resolver, tested |
| `color`, `alpha`, `size`, `shape` | stored as `_l5_geom_overrides`; nothing reads them | see "Built differs" 2 |

Nothing in HOME writes any L5 key except the seed pin since D-0665. Aesthetic changes in the audit are a deferred later extension (D-0120, D-0145, D-0665(a)); how the unused keys are left in the code is agent housekeeping ("Planned and agent-only" below).

## 4. Seeds and reproducibility

### 4.1 The rules

| Rule | Source |
|---|---|
| The same data and recipe give the same picture, so every random component is seeded | ADR-090 point 2, D-0056 |
| The seed is 0 by default and written in the recipe; every seed that is used is written in the recipe or the audit recipe; HOME draws no seed per session | D-0056 |
| A seed fixed in the recipe holds; the app warns and does not overwrite it. Reshuffle is hidden when the recipe fixes a seed | D-0052 |
| A seed is a number. `random_state: null` or the word `random` on a random layer or in `plot_defaults` is refused (checker PS04, PD01; the render `_refuse_unseeded_layer`). `VizFactory(random_state=None)` stays only as the handle of a test | D-0056 (replaces D-0004 on this point), D-0278, D-0279 |
| The seed rule covers jitter in all its forms and the random summary layer (`stat_summary` without `fun_data`); "anything that depends on randomness needs a seed" | D-0278, D-0279 |
| The Reshuffle button of a plot with a random layer is offered only in Audit mode. It is HOME's: see `spaces/HOME.md` | D-0341 |
| A new random component is seeded in `_seed_random_components` and covered by `test_reproducible_render.py` | ADR-090 |

Not decided and parked (D-0341: not critical for now; her words asked the agents to check what is possible): how a reshuffle is written as an audit step at the right place, and whether registered components carry a field that marks a seed requirement. A study was made (2026-11-20, in the archive: `.claude/outdated/design/studies/scratch_records_2026-11/panel/seed_step/TABLE_FOR_THE_OWNER.md`) and no answer of hers is recorded. Flags the study found, read again at `app/modules/plot_seeds.py:156-189` (`bake_plot_seeds`; not run): the export writes the chosen seed into the author's layer of the exported recipe, which conflicts with "the audit copy minus its additions equals the original" (D-0040, D-0332 replaced by D-1280); a reshuffle leaves no reason and no date; an audit pin can beat a seed the author wrote (D-0052). Nothing is asked of Eve now.

### 4.2 Order of the seed and how it is applied

Precedence for one random layer (`resolve_layer_seeds(layers, audit_pin, *, default, recipe_default)`, `plot_config_resolver.py:271`, returns `LayerSeed(index, layer, seed, source)`): (1) the audit pin of that plot; (2) the layer's own `random_state`; (3) `plot_defaults.random_state` (D-1275: the one seed of the whole recipe, written in the recipe and used in the export; the key NAME is an agent's choice, PROVISIONAL); (4) the factory default `DEFAULT_RANDOM_STATE = 0` (`viz_factory.py:39`). `VizFactory(random_state=...)` changes the default for the whole factory (the way to vary the seed in tests). The seed is handed to plotnine as a numpy generator, never as a bare number, because plotnine treats `random_state=0` as "no seed" (`_generator`, `viz_factory.py:43`; `_seed_random_components`, `:62`). Which components are random: `utils.random_layers.is_random_layer`.

How the app carries the seed to a drawing: `app/modules/plot_seeds.py` (`audit_pin_of` reads `t3_plot_overrides["subtab_<plot>"]["random_state"]`, `render_seed_args`, `export_plot_seeds`, `export_seed_plan`); the export writes the seeds that were used into the exported recipe (`export_specification.md`). HOME's Reshuffle draws one number on a user click (`app/handlers/home_theater.py:1169`, `secrets.randbits(31)`) and stores it as the pin; that is the only place a random seed is drawn.

Tests: `test_plot_seed.py`, `test_reproducible_render.py`, `test_every_component_randomness.py`.

## 5. `plot_defaults` and palettes

### 5.1 `plot_defaults` (behaviour)

The key list, the values and the checker codes are in `recipe_format_spec.md` 7.8. The behaviour here: `plot_defaults` is tier L2, applied to every plot of the recipe, and a plot entry may override any key (L4 wins over L2). `palette` resolution: plot-level `palette` over `plot_defaults.palette` over none. A `theme` key of `plot_defaults` becomes an L2 theme layer named by the value. `layers` of `plot_defaults` are added to every plot. `random_state` is the seed of 4.2 (D-1275; the key name PROVISIONAL). Four keys that did nothing are removed and refused with a text naming the replacement (D-0220, D-0242): `default_font_family`, `facet_panel_spacing`, `legend_position` and `optimisation`; font, legend position and panel spacing are set through a theme layer. An unknown key is refused by the checker (PD01; D-0033) and the removed ones with a text (PD02). The BLUEPRINT form for `plot_defaults` is not built (D-0246: fix the form bug first; task VIZFAC-BLUEPRINT-FORM-1).

### 5.2 Palettes

Palette names come from `_BUILTIN_PALETTES` (`viz_factory.py:154`: `sparmvet_brand`, always present) and from the registry the app injects into `VizFactory(palette_registry=)`: the Bootloader reads `config/palettes.yaml` (`app/src/bootloader.py:1165`) and the library never reads that file itself (ADR-011, ADR-081). `_apply_palette` (`viz_factory.py:445`):

| Palette name | Scale injected |
|---|---|
| a deployment or built-in palette (the registry) | `scale_fill_manual` / `scale_color_manual` with its list |
| `viridis`, `plasma`, `magma`, `inferno`, `cividis` | `scale_*_cmap_d` for a discrete column or `scale_*_cmap` for a numeric one, chosen from the dtype of the mapped column (plotnine has no `scale_*_viridis_*`: `viz_factory.py:494-509`) |
| any other name | `scale_*_brewer` (plotnine wraps ColorBrewer) |
| a name unknown to all three | a warning that lists the valid deployment palette names |

Guards: nothing is injected when the aesthetic (`fill`, `color`) is not in the plot mapping, or when a `scale_fill_*` or `scale_color_*` layer is already in the layers. An agent must not assume a deployment palette exists until `config/palettes.yaml` has been read. The built-in colours are in `rules_css_style_spec.md` and `config/palettes.yaml`; a continuous brewer (`distiller`) is only a fallback idea in the code comment, not a rule.

## 6. Themes, axis text, titles

### 6.1 The optimisation layer L3 (visual only)

Why L3 sits between the entry and the defaults: L3 is a computed default. It fills in what the entry did not say and never overrides what the entry did say. Above `plot_defaults`, auto axis rotation fires only when neither the entry nor the recipe defaults addressed the axis text; below the entry, an author's explicit `element_text` always wins. L3 is computed from data and the entry by `compute_optimisation_layer(seed, raw_spec, df_collected)` (`plot_config_resolver.py:468`), returns a list of `element_text` layer dicts, and is overridden by any L4 or L5 `element_text` for the same axis (dedup, 3.2). Its scope is locked: it changes only how things look (axis text size, rotation and alignment); it never changes `mapping`, `layers` content, `geom_*`, `filters` or `palette`. A new optimisation behaviour needs this scope extended first. Today the only behaviour is the axis-text rule below (the old `_auto_adjust_axis_labels` logic):

| Axis and column | Condition | Result |
|---|---|---|
| X, text or category | longest value over 12 characters | rotation 45, size 8, right-aligned |
| X, text or category | longest value over 6 characters | rotation 35, size 9, right-aligned |
| X, text or category | more than 12 distinct values | size 8 |
| X, text or category | more than 6 distinct values | size 9 |
| Y, text or category | more than 20 distinct values or longest over 20 | size 7 |
| Y, text or category | more than 12 distinct values or longest over 12 | size 8 |
| Y, number | more than 20 distinct values | size 7 |
| Y, number | more than 12 distinct values | size 8 |

Numeric and date X axes are never changed. A recipe overrides it with an `element_text` layer for that axis. There is no switch: the `optimisation` key was removed (D-0242). Ideas not built and not decided: density-aware jitter, facet panel spacing, legend columns, and a two-pass render that measures the drawn tick labels (L3 must stay a pure function of its inputs). These need a new decision first.

### 6.2 Themes

Themes are code (D-0256): a named theme is a registered component added by a commit and shipped with a release; there is no theme folder or theme file format; a recipe maker who wants an unshipped look writes `theme_custom`, and `theme_dashboard` and the Publication theme stay as code. `theme_dashboard` is the app's own style; the Seaborn, 538 and Tufte themes are registered and supported. A plot with no theme written is drawn with plotnine's own default (D-0258). `theme_matplotlib` refuses `rc` and `fname` with a plain message (D-0280). The rule A of complete and partial themes is in 3.2. What a drawn plot reports as its theme: `applied_theme` (`checked_plot.py:351`; D-0248).

### 6.3 Default titles

A mapped column with no title in the recipe gets its name as title, with underscores written as spaces; an explicit `labs` title always wins (`default_titles`, `plot_config_resolver.py:442`; D-0892 for the human-readable labels). Test: `test_default_titles.py`.

### 6.4 The order of the levels and the missing values (D-1299, refines D-0004 and D-1284)

The recipe decides first and the app never overrides it: a recipe can declare the order of the levels (an `Enum` column with its `categories`; a `scale_*_discrete` layer with `limits` for the legend and the colours) and can name its missing values (a `polars_fill_null` step with a text, which then is a real level). Only when the recipe says nothing: the real values are in code order (D-1284) and the missing values are last, in grey, labelled `nan` (the legend, and the bottom of a stacked bar). The same data and recipe give the same picture in every process.

Why this needed code (found 2026-12-13): plotnine orders the groups of a layer in `plotnine._utils._id_var`; for a column of text with a missing value it falls back to `multitype_sort(list(set(x)))`, which lists the types in the order of a `set` of texts, and that order depends on Python's hash seed. The group of the missing values was first in about one process of seven and last in the others (RAN: 7 of 40 seeds), so the segment moved while the table stayed identical. `libs/viz_factory/src/viz_factory/group_order.py` replaces that one function with an order that does not depend on the seed (numbers, then other types by name, each sorted, missing values last); `viz_factory.py` installs it at import, and the import fails loudly if plotnine no longer has the function. Test: `libs/viz_factory/tests/test_missing_values_order.py` (13 processes with different hash seeds, one at a time; seven of them flip without the fix).

Not decided (reported to Eve): for an `Enum` column plotnine puts the missing values at the top of the stack (its categorical path), while the legend ends with `nan`; whether the fallback should put them at the bottom as for text is open. `.claude/design/current_limits.md` lists it.

## 7. Safety, one error form, the draw

### 7.1 Text in a plot is data, never code

PS06 and `utils/plot_text_check.py`: a `stat_function` whose function is written as text is refused with a plain message (D-0273, D-0274; the question of a safe replacement, the Polars way, stays open and is deferred by D-0275); a smoother formula is checked against an allow-list; a facet variable must be a plain column name; `get_component` runs the check on every component call (`registry.py:33`, `refuse_unsafe_texts`). The plot environment offers math names only (`checked_plot.plot_environment`). Evidence of the study: `.claude/design/evidence/plot_text_code_execution_2026-11-16.md` (cited by the code). Test: `test_plot_text_runs_no_code.py`.

### 7.2 Predicate pushdown

`VizFactory.render` reads `raw_spec.get('filters')` (`viz_factory.py:238-266`) and applies the filters to the Polars LazyFrame before the hand-off to pandas, with `utils.filter_values.filter_condition`: the values are typed in the type of the column, with `na` (keep or remove missing) and `closed` for `between`. The operators are `eq`, `ne`, `gt`, `ge`, `lt`, `le`, `in`, `not_in`, `between` (a list for `in` and `not_in`; `[lo, hi]` for `between`, a number or date column). An unknown column raises the plain plot error. The checker refuses `filters` in a plot entry (P06), and HOME passes none because an exploration filter never changes a plot (D-0327), so today the path is reached only by direct library callers and tests. Adding an operator needs a change of `filter_condition` and this section. Built differs: an unknown operator gives a raw `KeyError`, not a plain error (see "Built differs" 3).

### 7.3 The checked draw and the one error form

Before the draw, the factory checks the mapping: an aesthetic (`x`, `y`, `fill`, ...) that names a column the table does not have fails fast with a `VisualizationError` that says which column and suggests the closest columns of the table, instead of an empty frame or a crash of the screen (ADR-034; `viz_factory.py:318`). An unregistered component named in a recipe gets the same kind of "did you mean" (2.2).


A plot is drawn by `draw_checked` (`checked_plot.py:325`): the factory builds a `CheckedPlot` (`:297`) whose build is tried part by part (`PlotContext`, `Step`), so that a failure names the plot, the part and what to do, in the same words in HOME and in the export (one error form, `errors.plot_failure`; ADR-106 V7, D-0050). A warning of the draw (a missing font, points left out of a curve) is collected (`plot_warnings`, `:340`) and shown to the user; the export collects the warnings of the pictures it draws into its record, shown in HOME or not (D-0269). A figure that cannot be drawn shows its error in its own place and never another picture.

A component that cannot act fails with `CannotAct(what, fix)` and the factory adds the plot and the layer: `element_*` without `target`, `guide_*` without `mapping` (and `guide_nrow`, `guide_ncol`, `guide_title` without their value), `position_*` with no layer before it, `annotate` without `geom`, and a plot entry key that is not part of the format (`theem: theme_bw`). The error names the plot, the layer by its place in the author's `layers:` list (a default layer by where it came from, for example `built-in layer (coord_cartesian)`), and how to fix it; the record (`pipeline_error`: who fixes it, where it is shown) and the fix alone (`tip`) travel with it. plotnine builds lazily, so a wrong value is found at the draw: `VizFactory.render` returns a `CheckedPlot`, and when drawing fails it draws again layer by layer to find the layer and the parameter; a plot that draws is drawn once.

How an error or a warning reaches the user. A file or an export calls `draw_checked(plot)` and gets the error raised. A screen calls `show_draw_errors(plot, on_error=..., on_warning=...)` (`checked_plot.py:375`): a failing plot draws the message in the place of the plot and calls `on_error` instead of raising; a warning (the plot still draws: a palette that exists nowhere, a `plot_defaults` problem, an L5 `fill_color` and `fill_palette` together) is kept on the plot and `plot_warnings(plot)` returns it, and `on_warning` is called once for each. In HOME both callbacks go to `make_issue_reporter` (`app/modules/plot_issue_reporter.py`): the render only queues the report, and after the flush it is written once to the Processing issues panel and to the Alerts panel (an error in the error colour, a warning in the warning colour). A file that is exported never uses `show_draw_errors`. Tests: `test_one_error_form.py`, `test_no_silent_error.py`, `test_warnings_reach_the_user.py`.

### 7.4 The draw in the shared build

HOME and BLUEPRINT draw through `app/shared/build.py`: `draw_plot` (line 465) returns the checked figure and `draw_plot_proof` (line 475) draws once and closes it (HOME's opening). At the opening of a recipe every plot is drawn once as the proof that it draws, no picture is stored, and a plot is drawn again when selected (D-0335). A plot that cannot be drawn does not refuse the recipe; the opening goes on and a notice names the plot (ADR-107). A plot receiving more than 1,000,000 rows gets a plain warning and nothing is refused (D-0336, D-0363; `opening_build.py:45`, `:115`). The build is described in `data_engine.md` sections 8 and 11.

## 8. Evidence and tests

The 1:1:1 evidence loop (`rules_viz_factory.md` section 3): no component counts as verified without a YAML recipe that uses it, a TSV with the columns it needs and a rendered PNG. Today the loop is run by pytest: `test_every_yaml_example_renders.py` renders the `yaml_example` of every component, `test_registry_audit_vs_plotnine.py` (2.4), `test_exact_parameters_equal_plotnine.py`, `test_component_*`, `test_plot_config_resolver.py` (3), `test_plot_engine.py` (2.1), `test_theme_slots.py`, `test_applied_theme.py`, `test_palette_viridis_family.py`, `test_plot_defaults_keys.py`. The library integrity suite `libs/viz_factory/tests/viz_factory_integrity_suite.py` and `debug_gallery.py` exist as command-line runners; the suite cannot pass today because the 194 old test recipes (yaml; with 24 tsv data files, 218 files in `libs/viz_factory/tests/test_data`) remain in the old form (see "Built differs" 4).

## 9. Where it lives

| What | Where |
|---|---|
| The factory, `render`, seeds, palettes, pushdown | `libs/viz_factory/src/viz_factory/viz_factory.py` |
| The cascade, dedup, canonical model, default titles, L3 | `libs/viz_factory/src/viz_factory/plot_config_resolver.py` |
| The registry and the text check | `libs/viz_factory/src/viz_factory/registry.py` |
| The checked draw and the one error form | `checked_plot.py`, `errors.py` |
| The components | `geoms/`, `scales/`, `themes/`, `coords/`, `facets/`, `positions/`, `guides/`, `summaries.py` |
| The parameters read from plotnine, the arguments | `parameters.py`, `arguments.py` |
| The engine entry | `engine_python_plotnine.py`; the app-side registry `app/shared/engines.py` |
| The recipe a plot is drawn from | `libs/utils/src/utils/plot_render_recipe.py` (`{"plots": {plot_id: entry}, "plot_defaults": ..., engine}`) |
| The seeds of the app | `app/modules/plot_seeds.py`, `libs/utils/src/utils/random_layers.py` |
| The plot text check | `libs/utils/src/utils/plot_text_check.py` |
| The shared draw | `app/shared/build.py` |
| The library page for developers | `libs/viz_factory/README.md`: stays the developer reference (install, I/O, the component catalogue, the `ui_schema` guide, `exact_parameters`, tests). Its sections that state rules (resolver, seed, palette, pushdown, axis text, titles, error form, theme rule) are to be reduced to a pointer to this page by a follow-up task |

## Settled by Eve (not questions)

| Point | Settled by | Remaining note |
|---|---|---|
| Parity: the 30 plotnine objects that need no extra package are registered (D-0212) and both spellings of the 15 pairs (D-0213). The 35 known gaps of the audit test are the 30 objects plus `geom_map` and the 4 labellers, which stay listed gaps (`tasks.md:593`, task VIZ-PARITY-30-1; its "No ledger line yet" is stale, D-0212 exists) | D-0212, D-0213 | Build order only: its own task after the rename. The test comment "question Q3" is the question these lines answer |
| V10 of ADR-106: the 194 old test recipes are dropped and the integrity suite is rewritten | D-0051 (V1 to V10 as recommended); `tasks.md:157`, `:434` (V10-B queued) | Build order only (Built differs 4) |
| The rename and the names (D-0091, D-0210, D-0218, D-0254) are decided | D-0091 and the lines named | Timing: the coordinator orders it before BLUEPRINT writes recipes (task VIZ-RENAME-BUILD-ORDER); see "Planned" |

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- VizFactory predicate pushdown (rules line 330): `plot_config["filters"]`

**From `rules_viz_factory.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- 3rd-Party Parity (rules line 69): `themes/core.py`
- palette_registry injected by app/src/server.py via bootloader.get_pale (rules line 79): `bootloader.get_palettes()`
- palette_name in self._palette_registry | scale_fill_manual / scale_col (rules line 103): `palette_name`, `self._palette_registry`
- palette_name in viridis family (viridis, plasma, magma, inferno, civid (rules line 104): `palette_name`
- palette_name unknown to all three | WARNING with list of valid deploym (rules line 106): `palette_name`
- L4 | The plot entry (analysis_groups.<grp>.plots.<id>; the entry has n (rules line 119): `analysis_groups.<grp>.plots.<id>`
- The engine (D-0238, D-0239, D-0240; built) (rules line 134): `registry.py:49`

## Open for Eve

Nothing is open on this page (2026-12-12). The five points that stood here were checked (verification `tmpAI/reports/verify_open_items_D.md`, A1 to A5) and are settled, planned, agent-only or parked; no decision of Eve is waiting.

### Settled by Eve

| # | Point | Settled by |
|---|---|---|
| 2 | `plot_defaults.random_state`: the one seed of the whole recipe | D-1275 (recorded 2026-12-12 from her turn of 2026-11-15; refines D-0056): a random layer that has no seed of its own uses the one seed of the whole recipe; the seed is written in the recipe (0 when none) and used in the export. The key `plot_defaults.random_state` holds it; **the key NAME is an agent's choice, PROVISIONAL**. The per-step seed field asked in the same turn stays open (D-0341, parked). The PROVISIONAL marks of the code and of `recipe_format_spec.md` 7.8 may name D-1275 (task DOC-FIXES-2026-12-12 point g) |
| 3 | L5 keys `color`, `alpha`, `size`, `shape` stored and never applied | Settled in direction: aesthetic changes in the audit are a deferred later extension and the panel is gone (D-0120, D-0145, D-0665(a)); no new line. What is left is housekeeping of the dead path, agent-only: the store-and-ignore at `plot_config_resolver.py:742-743` goes against D-0050 (no silent failure), so either refuse such a key with a plain message until the feature is built, or remove the path and keep the seed pin only. Record fixes: `tasks.md` UX-PLOTSTYLE-1 (its "later decide" is answered: deferred) and the contradiction of `tasks.md:120` against `:787` |
| 4 | Predicate pushdown | Settled in policy: filters belong to tier 3, the plot equals its table, nothing silent (DEC17 in D-0034, D-0343, D-0327, D-0050). The library path of `viz_factory.py:238-266` is code residue, agent-only: a raw `KeyError` for an unknown operator breaks D-0050 whatever happens to the path, so the plain error is owed; whether to keep the path is architecture (ADR-024) and may ride with point 3's clean-up. `rules_viz_factory.md` section 4 and `libs/viz_factory/README.md` still describe it as live (Built differs 3 and 6) |

### Planned

| # | Point | What |
|---|---|---|
| 1 | Timing of the rename (V1-B-RENAME) | The names are decided (D-0091, D-0210 to D-0214, D-0218, D-0254) and the gate in `tasks.md:450-451` ("after she has seen the impact list") is met in fact: she answered its questions on 2026-11-17 and 2026-11-18. The rename is decided; when to build it is not a decision of Eve's lines: the order of decided work is the coordinator's role (CLAUDE.md section 2.1), and the coordinator schedules it before BLUEPRINT writes recipes (task VIZ-RENAME-BUILD-ORDER). The reason is D-1166, which puts BLUEPRINT into the app now: it would otherwise write the old names. Eve was told and may change the order. Old names are refused with "did you mean"; an old bundle is refused, nothing converted (D-0207). Still unanswered inside the list: Q7, `guide_label` (the component is still registered). `tasks.md:596` (VIZ-NOT-ADDABLE-15-1, "waits for Eve (Q6)") looks answered by D-0254: a record fix. The renewal proposals lean to a curated surface instead of full parity (D-0212); that is a proposal, not a decision |

### Parked

| # | Point | State |
|---|---|---|
| 5 | D-0341: how a reshuffle is written as an audit step, and whether components carry a field that marks a seed requirement | Parked: Eve said it is not critical now (D-0341); no question is asked. The study and its flags are under "Not decided and parked" in section 4.2 |

Parked (not a question now): other plot engines (R, maps, interactive plots) are exploration only (`.claude/design/feature_extension/`), nothing decided; storing the pictures of plots and drawing plots in the background, "consider later" (D-0335, D-0336); `modif_mean_se` waits for a design note (D-0279); the Polars way for `stat_function` is deferred (D-0275); the theme template page (D-0256) is not verified as written.

## Built differs

| # | Where | Text says | Code or other source says | Evidence |
|---|---|---|---|---|
| 1 | Names | `plotnine_`, `modif_`, `step_` prefixes; both spellings; the 30 objects (D-0091, D-0210, D-0212, D-0213) | No component name has a prefix; 15 spellings and 35 objects (the 30 + `geom_map` + 4 labellers, `tasks.md:593`) are not registered | run of the registry 2026-12-12; `test_registry_audit_vs_plotnine.py` |
| 2 | L5 | `color`, `alpha`, `size`, `shape` apply to the first geom (old design section 6) | Stored as `_l5_geom_overrides`; nothing in `viz_factory.py` reads it | `plot_config_resolver.py:742-743`; grep over libs, app, assets finds only the resolver and its tests (`test_plot_config_resolver.py:640-650`) |
| 3 | Pushdown | "an unknown operator is ignored" (`libs/viz_factory/README.md`) | An unknown operator raises a raw `KeyError` | `filter_values.py:411-412` (run) |
| 4 | Integrity suite | Run by the library as the 1:1:1 check (older rule text) | 194 old yaml recipes and 24 tsv files (218 files); the suite cannot pass | `libs/viz_factory/tests/test_data`; README "library integrity status" |
| 5 | `plot_defaults` unknown key | Refused by the checker (PD01) | The factory only warns | `plot_config_resolver.py:611-629`; `viz_factory.py` step 4 |
| 6 | HOME passes `filters` | README says `filters` are injected by `home_theater.py` | HOME passes none (D-0327) | grep in `app/handlers` finds no injection |
| 7 | Viridis | ADR-081 says `scale_*_viridis_d` | The code uses `scale_*_cmap` and `scale_*_cmap_d` | `viz_factory.py:494-509` |
| 8 | Theme as a call | `theme:` is a component call (D-0214) | The value is still a plain name such as `theme_bw` | `plot_config_resolver.py` theme layer from the value |
| 9 | ADR-106 status | "BUILT: V5 only" | V1, V3, V5, V6, V7, V8 are built (V1 and V6 merged: `tasks.md:158-160`; V3 `parameters.py`, V7 `checked_plot.py`, V1 field `registry.py`) | `tasks.md:158-160` |
| 10 | The old cascade page | resolver signatures, a task table, "current state 2026-05-10", the render pseudo-code | Replaced by this page; the signature is in 3.1 | `plot_config_resolver.py:558` |
| 11 | ADR citations | `rules_viz_factory.md` section 1 and `plot_authoring_model.md` cite ADR-035 and ADR-036 for parity | ADR-035 is the Gallery taxonomy and ADR-036 is the id sanitation; the parity rule is ADR-106 V9 | `architecture_decisions.md` |

## Sources consolidated

The checklists are in `.claude/design/consolidation/plot_engine/`. Each says whether the source is complete here. The sources are left unchanged (D-1258); the rule files are rewritten later by their own tasks.

| Source | Checklist |
|---|---|
| `.claude/design/plot_config_cascade.md` (the old cascade design, 350 lines; replaced by this page) | `plot_config_cascade.md.md` |
| `.claude/rules/rules_viz_factory.md` | `rules_viz_factory.md.md` |
| `.claude/rules/rules_data_analysis_recipe_structure.md` (section 10, behaviour parts) | `rules_data_analysis_recipe_structure.md.md` |
| `.claude/rules/rules_gallery_standards.md` (section 6, draw path) | `rules_gallery_standards.md.md` |
| `libs/viz_factory/README.md` | `README.md.md` |
| `.claude/design/plot_authoring_model.md` | `plot_authoring_model.md.md` |
| `.claude/knowledge/architecture_decisions.md` (plot, viz, palette, theme, cascade and seed entries) | `architecture_decisions.md.md` |
| `docs/workflows/visualisation_factory.qmd`, `docs/appendix/viz_factory_rationale.qmd`, `docs/appendix/viz_factory_components.qmd`, `docs/user_guide/reproducible_plots.qmd` | `docs_viz_pages.md` |
| Plot-engine items that earlier consolidations sent to this page | `carried_from_earlier_checklists.md` |
