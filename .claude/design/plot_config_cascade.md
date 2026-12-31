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

The plot engine takes one plot entry of a recipe and the table of the place its `from:` names (`DataOrchestrator.materialize_plot_table`, `data_engine.md` 4.2), and returns a drawn figure. The same recipe and the same data give the same picture; a plot that cannot be drawn says why in plain words and never draws something else.

| Rule | Source |
|---|---|
| The same data and the same recipe give the same picture: every random layer has a seed written in the recipe or in the audit | D-0052, D-0056, ADR-090 |
| No silent error: a part that cannot be applied is an error or a warning that reaches the user, never skipped | D-0050 |
| An exploration filter never changes a plot | D-0327 |
| No code is executed from recipe text; a `modif_stat_function` written as text is refused | D-0273, D-0274 |
| The figure text (axis names, legend names, title) is written only in the `plotnine_labs` layer; names of tabs are `ui_label` | D-0253 |
| A plot only draws: it reads one place with `from:` (a table, a named T2 or a named T3) and holds no data steps; its steps are in that place | D-1425, D-1426 |
| The recipe is the scientific document: a seed or an option fixed in the recipe holds; the app does not overwrite it | D-0052 |
| What is registered is exact plotnine; what plotnine has and the registry lacks is listed, not hidden | ADR-106 point V9, D-0212, D-0213 (see 2.4 and "Settled by Eve") |

Words. Plot entry = the mapping under `analysis_groups.<group>.plots.<plot id>` (there is no `spec:` key, D-0237). Component = a registered plot part (a geom, stat, scale, theme, facet, coord, position, guide, element or label), named with its prefix (`plotnine_`, `modif_`, `step_`; 2.3); its family is the first word after the prefix (`utils.component_names.component_family`), and code asks the family, never the start of the name. Layer = one component call in the `layers:` list. Cascade = the five tiers L1 to L5 that decide the one resolved configuration of a plot. Plot engine = the library that draws (today `python-plotnine`).

## 2. Engines and the registry of components

### 2.1 The plot engine

The engine that draws a plot is chosen by the `plot_engine` key of the plot entry, else of the recipe; a recipe states it (D-0029, D-0219, D-0236). The engine names are an open list: a new name ships with an app release, and an app without its library refuses the value with "no library for this engine in this app" and lists the engines it has (D-0239). The plot engine is in no table key (D-0240). What a drawn plot records for the export (engine, applied theme) is `PlotEngines.record_of` (D-0248).

Built: `app/shared/engines.py` holds `REGISTRY` (line 36), `plot_entry` (53) and `PlotEngines` (65); the one entry of the only plot engine is `libs/viz_factory/src/viz_factory/engine_python_plotnine.py:23` (`ENTRY = PlotEngineEntry(engine, factory=VizFactory, applied_theme)`). The data side of the same registry is in `data_engine.md` 5.1.

### 2.2 Components and the registration

A component is registered with `@register_plot_component(name, ui_schema, engine=, renamed_from=)` (`registry.py:56`); `renamed_from` is its name before the rename, from which the table of old names (`viz_factory.old_names.OLD_COMPONENT_NAMES`) is generated. Three parallel registries hold the callable, its `ui_schema` and its engine (`PLOT_COMPONENTS`, `COMPONENT_SCHEMAS`, `COMPONENT_ENGINES`; D-0238: every entry carries the field `engine`, and a `modif_` or `step_` name carries no engine in the name). A component named in a recipe but not registered raises `VisualizationError` with "did you mean" suggestions (D-0091, ADR-079); an old name is refused by the checker with the new one (PS04). `get_component` (`registry.py:142`) wraps each component with the text check of 7.1.

Each entry carries the field `plotnine`: `exact` (the plotnine object, nothing changed), `modified` (a documented change) or `own` (no plotnine equivalent). A test checks that the field and the facts agree, and that the parameters of an `exact` component are read from plotnine itself (`parameters.exact_parameters`) (ADR-106 V1, V3; D-0092). Every component carries `description` and `yaml_example` in its `ui_schema` (ADR-075).

Built, by a run of the registry on 2026-12-20: 263 components, 263 schemas; `plotnine` field: exact 196, modified 46, own 21; every one has the engine `python-plotnine`.

A name that a component does not take is refused, never dropped: by the checker (PS04) and by the draw, with "did you mean". This includes the components of this library that read their parameters themselves (`step_facet_scales`, `step_facet_space`, `step_facet_margins`, `step_facet_labeller`, `step_theme_legend_position`, `modif_stat_identity`; their schema says `allow_extra_params: False`, `arguments.closed_own_arguments`); the four facet settings also take `value` for their one setting. Test: `libs/viz_factory/tests/test_own_component_names.py`.

### 2.3 Names

DECIDED and BUILT with the `from:` change (D-1517, one migration of every recipe):

| Name | Means | Source |
|---|---|---|
| `plotnine_<name>` | exactly the plotnine object `<name>`, nothing changed | D-0091, D-0210 |
| `modif_<name>` | the plotnine object with a documented change; the exact one is always registered next to it | D-0091, D-0210 |
| `step_<name>` | a composite of several components | D-0091, D-0210 |

Further decided points: a shortcut component that an exact plotnine component already does is deleted, and a recipe writes the exact component with its arguments (D-0211); a `modif_` exists only when it does more than change argument values, so as few as possible (D-0254, which amends D-0210); both spellings of the 15 name pairs (`colour` and `color`, `theme_grey` and `theme_gray`, `geom_bin2d` and `geom_bin_2d`) are registered, each exact (D-0213); names written as values stay plotnine's own (`geom: geom_area`, `stat: stat_bin`, `position: position_identity`) while the `theme:` key becomes a component call, and this must be tested thoroughly (D-0214); old names without a prefix are refused with "did you mean" (D-0091); a bundle whose recipe uses old component names is refused at import with a plain message, and the app converts nothing (D-0207); the prefix rule is written into the rule file (D-0218); the registering decorator keeps the field that says exact, modified or own, and a test checks that prefix and field agree (D-0092). A typed value (a library object with parameters in the slot where plotnine takes it) is written `{name: ..., params: {...}}` (D-0277). How arguments and nested objects are passed in general is not decided (D-0218 leaves it open). `step_coord_lims` is removed: a recipe writes `plotnine_coord_cartesian` (D-1602). Beside `modif_geom_jitter`, `modif_geom_sina` and `modif_stat_sina` the exact components are registered, and an exact random layer with no seed written on the layer or in `plot_defaults: random_state` is refused (D-1603; see the table of section 4). Built: every registered name carries its prefix (`registry.py:56-100` refuses a name whose prefix and field disagree); the old names are refused with the new name (PS04, the table `OLD_COMPONENT_NAMES`, 192 names); D-1524 requires the same pictures as before, checked by tests. The refusal of an old export bundle is the import's (D-1616; `recipe_format_spec.md` 12).

### 2.4 Parity with plotnine

Decided: full parity, meaning the 30 plotnine objects that need no extra package are registered (D-0212); both spellings of the 15 pairs (D-0213); `theme_get`, `theme_set` and `theme_update` are not registered, because they read or change plotnine's global default and do not draw a theme (D-0245). ADR-106 V9 replaced the old "Artist Parity Mandate" wording (the MUST of `rules_viz_factory.md` section 1 cited ADR-036, which is not about plotnine; the parity rule is ADR-106 V9): what is registered is exact or marked, and what plotnine has and the registry lacks is listed and tested, not claimed.

Built: `libs/viz_factory/tests/test_registry_audit_vs_plotnine.py` runs plotnine and classifies every public plotnine object: a registered component, a named non-component (13), a spelling of a registered one that is not registered (15) or a known gap (35). It pins the numbers (232 plotnine names, 212 registered by plotnine name, 13 named non-components, 7 known gaps: `geom_map`, the 4 labellers, `xlim`, `ylim`; `test_registry_audit_vs_plotnine.py:72-80, 102-105`) and the 21 own names, so a new plotnine object at an upgrade fails until somebody classifies it. The 15 spellings are registered, each exact (D-0213).

## 3. The cascade

### 3.1 The five tiers

One plot has one resolved configuration. It is the result of five tiers merged by one pure function, `resolve_plot_config(raw_spec, plot_defaults, df_collected, *, seed_pin=None)` (`plot_config_resolver.py:554`), called once inside `VizFactory.render` (defined at `viz_factory.py:190`). The function imports no plotnine.

| Tier | Source | Who writes it |
|---|---|---|
| L5 | the pin of the plot's seed (3.4) | the analyst in Audit mode (the pin only) |
| L4 | the plot entry | the recipe author |
| L3 | the optimisation layer: computed from data and entry, visual only (6.1) | nobody: emitted by the factory |
| L2 | the recipe's `plot_defaults` block | the recipe author |
| L1 | the factory's built-in defaults: `plotnine_coord_cartesian`, `plotnine_facet_null` (`plot_config_resolver.py:51-52`). No theme (D-0258) | the developer |

Resolution rule: a higher tier wins per key (winner takes all, no merging of values; when two tiers compete for one key the higher one wins silently, for example L5 `palette: foo` over L4 `palette: bar`). Component wrappers hardcode no aesthetic default unless stability needs it: parameters pass through from the plot entry (`rules_viz_factory.md` section 2, Agnostic Mapping). The `layers:` list is the exception (3.2). Every resolved key carries its provenance (`_provenance`), so a test and a report can say which tier set it. Built: `plot_config_resolver.py:554` (resolver), `:57` (`PLOTNINE_DEFAULT_THEME = "plotnine_theme_gray"`, only the NAME reported for a plot with no theme written; no theme is injected). D-0258 decided this: a plot with no theme written is drawn with plotnine's own default, and the earlier built-in bw theme was removed.

### 3.2 The `layers:` list: what accumulates and what replaces

The rule follows plotnine, so that a recipe keeps the logic of the library it is written for. Layers of all tiers are appended in the order L1, L2, L3, L4, L5; `_dedupe_layers` (`plot_config_resolver.py`, key `_layer_dedup_key`) then decides what stays, and every layer that stays is applied in that order. Only the things plotnine holds one of are replaced, whatever the tier: the later one stays. Every other layer is kept, between the tiers too, and plotnine combines it: a plot that writes `plotnine_labs(x=)` keeps the title of a default `plotnine_labs`.

| Layer | Key | What stays |
|---|---|---|
| complete theme (`modif_theme_bw`, `plotnine_theme_void`, ...) | ("theme") | the later one (D-0244) |
| family `coord` | ("coord") | the later one |
| family `facet` | ("facet") | the later one; the settings `step_facet_scales`, `step_facet_space`, `step_facet_margins`, `step_facet_labeller` change the facet before them and are all applied (they do not cancel `facet_by`) |
| family `scale` | one per aesthetic | the later one |
| everything else (`geom`, `stat`, partial themes, element settings, `labs`, `annotate`, guides, positions, ...) | none | all, in the written order |

Two settings of one thing, and a setting for something the figure does not show, are never refused: the recipe check gives an advice (BLUEPRINT shows it) that names both and says which one acts (PS11), or names the setting that does nothing (PS13) (`libs/utils/src/utils/plot_settings.py`). A plot that writes over `plot_defaults` is not reported: that is how the two work together.

plotnine keeps one guide per aesthetic, so the guide components keep what was written: a setting of one layer (`title`, `reverse`, `ncol`, ...) is added to the guide of the earlier layers, whatever their order; a later value of the same setting wins. A guide shortcut (`step_guide_nrow`, ...) does not choose the kind of guide: it stays what plotnine would draw, so a colour bar stays a colour bar, and a setting that kind does not have (`nrow`, `ncol` on a colour bar) is left out with a warning under the plot (`guides/core.py`, `_set_guide`). The kinds a `plotnine_guides` layer names (legend, colorbar) are applied as a `modif_guides` layer at the same place, so the settings written before stay; its `none` and `false` entries hide as plotnine does. On a scale, `guide: none` hides the legend of that scale and a `direction` written as text is read as the number (`registry._scale_values`, one place for every scale); a position scale (x, y) has no legend, so its `guide` is neither offered nor accepted.

A complete theme is moved before the first partial one, so a partial setting is never lost. Rule A (D-0244): a plot that writes its own complete theme loses the font and legend settings of a default theme; the docs and BLUEPRINT tell the author, the checker gives a one-line note when a complete plot theme replaces a default that has settings (not silent), and a copy-and-edit custom theme template is part of the design (D-0244, D-0256; the template page is not verified as built).

Tests: `libs/viz_factory/tests/test_plot_config_resolver.py` (the truth table), `test_shortcuts_follow_plotnine.py`, `app/tests/test_plot_setting_advices.py`.

### 3.3 The canonical plot model

A plot entry is read into one canonical model (`normalise_plot_spec`, `plot_config_resolver.py:325`) and written back (`serialise_plot_spec`, `:377`), so that BLUEPRINT and the factory read the same shape (ADR-083). The keys are the plot entry keys of the spec (`utils.recipe_check.plot_keys`); the keys that belong to the app (`from`, `ui_label`, `why`, ...; `recipe_spec.yaml` `entry_keys`) are not plot content; `_meta` passes through unchanged. A removed key (`factory_id`) or a flat aesthetic (`x:`, `y:` at the top of the entry) raises `VisualizationError` and is not translated (`:348`); an unknown plot key is refused by the factory (`unknown_spec_keys`, `:85`). `facet_by` inside `mapping` is moved to the entry level and a `plotnine_facet_wrap` is added when the entry has no facet layer (issue #65). The authoring side (how BLUEPRINT loads, edits and commits a plot entry, `_meta` round trip) is in `plot_authoring_model.md`.

### 3.4 What remains of L5

D-0665 removed the AUTHORING of `aesthetic_override` in HOME (the Plot Style panel and its colour, shape and fill pop-up); D-1304 (Eve, 2026-12-13) removed the code that still applied the old keys: no session file holds them (the app is not in production), so nothing converts them. What stays: tier L5 of the cascade holds one thing, the pin of a plot's seed (the Reshuffle), in the dict `t3_plot_overrides` {plot sub-tab id: {`random_state`}} of the session (renamed `plot_overrides` in session format 11, `session_register.py` and `session_manager.py`): one entry per plot, no cross-plot propagation. The resolver reads only `random_state` (`apply_pin_to_layers`; `app/modules/plot_seeds.py`); any other key of the dict is ignored, and only the recipe decides colours, palette, theme and geom settings. Aesthetic changes in the audit may be offered one day (D-0120, D-0145, D-0665(a), D-1304); not now. The export collects and records only the seed pin.

## 4. Seeds and reproducibility

### 4.1 The rules

| Rule | Source |
|---|---|
| The same data and recipe give the same picture, so every random component is seeded | ADR-090 point 2, D-0056 |
| The seed is 0 by default and written in the recipe; every seed that is used is written in the recipe or the audit recipe; HOME draws no seed per session | D-0056 |
| A seed fixed in the recipe holds; the app warns and does not overwrite it. Reshuffle is hidden when the recipe fixes a seed | D-0052 |
| A seed is a number. `random_state: null` or the word `random` on a random layer or in `plot_defaults` is refused (checker PS04, PD01; the render `_refuse_unseeded_layer`). `VizFactory(random_state=None)` stays only as the handle of a test | D-0056 (replaces D-0004 on this point), D-0278, D-0279 |
| The seed rule covers jitter in all its forms and the random summary layer (`plotnine_stat_summary` without `fun_data`); "anything that depends on randomness needs a seed" | D-0278, D-0279 |
| An exact random layer (a `plotnine_<name>` that is jitter or sina, or is placed with `position: jitter` or `jitterdodge`, or is a summary that resamples) is refused, in the check and in the draw, when no seed is written on the layer nor in `plot_defaults: random_state`. The layer's own number wins; 0 is a seed. The `modif_` component brings its own seed (`utils.random_layers.needs_written_seed`, `unseeded_exact`) | D-1603 |
| The Reshuffle button of a plot with a random layer is offered only in Audit mode. It is HOME's: see `spaces/HOME.md` | D-0341 |
| A new random component is seeded in `_seed_random_components` and covered by `test_reproducible_render.py` | ADR-090 |

Not decided and parked (D-0341: not critical for now; her words asked the agents to check what is possible): how a reshuffle is written as an audit step at the right place, and whether registered components carry a field that marks a seed requirement. A study was made (2026-11-20: `.claude/design/studies/scratch_records_2026-11/panel/seed_step/TABLE_FOR_THE_OWNER.md`) and no answer of hers is recorded. Flags the study found: the export wrote the chosen seed into the author's layer of the exported recipe (`bake_plot_seeds`; removed in ES-6, no recipe is exported any more); a reshuffle leaves no reason and no date; an audit pin can beat a seed the author wrote (D-0052). Nothing is asked of Eve now.

### 4.2 Order of the seed and how it is applied

Precedence for one random layer (`resolve_layer_seeds(layers, audit_pin, *, default, recipe_default)`, `plot_config_resolver.py:265`, returns `LayerSeed(index, layer, seed, source)`): (1) the audit pin of that plot; (2) the layer's own `random_state`; (3) `plot_defaults.random_state` (D-1275: the one seed of the whole recipe, written in the recipe and used in the export; the key NAME is an agent's choice, PROVISIONAL); (4) the factory default `DEFAULT_RANDOM_STATE = 0` (`viz_factory.py:47`). `VizFactory(random_state=...)` changes the default for the whole factory (the way to vary the seed in tests). The seed is handed to plotnine as a numpy generator, never as a bare number, because plotnine treats `random_state=0` as "no seed" (`_generator`, `viz_factory.py:51`; `_seed_random_components`, `:71`). Which components are random: `utils.random_layers.is_random_layer`.

How the app carries the seed to a drawing: `app/modules/plot_seeds.py` (`audit_pin_of` reads `t3_plot_overrides["subtab_<plot>"]["random_state"]`, `render_seed_args`, `export_plot_seeds`, `export_seed_plan`); the export records the seeds that were used in `effective_run.yaml` (`seeds_per_plot`, `seed_source_per_plot`, `seeds_per_layer`) and writes no seed into any recipe (ES-6 removed `bake_plot_seeds`; a Reshuffle pin is in the saves of the session part; `export_specification.md`). HOME's Reshuffle draws one number on a user click (`app/handlers/home_theater.py:1169`, `secrets.randbits(31)`) and stores it as the pin; that is the only place a random seed is drawn.

Tests: `test_plot_seed.py`, `test_reproducible_render.py`, `test_every_component_randomness.py`.

## 5. `plot_defaults` and palettes

### 5.1 `plot_defaults` (behaviour)

The key list, the values and the checker codes are in `recipe_format_spec.md` 7.8. The behaviour here: `plot_defaults` is tier L2, applied to every plot of the recipe, and a plot entry may override any key (L4 wins over L2). `palette` resolution: plot-level `palette` over `plot_defaults.palette` over none. A `theme` key of `plot_defaults` becomes an L2 theme layer named by the value. `layers` of `plot_defaults` are added to every plot. `random_state` is the seed of 4.2 (D-1275; the key name PROVISIONAL). Four keys that did nothing are removed and refused with a text naming the replacement (D-0220, D-0242): `default_font_family`, `facet_panel_spacing`, `legend_position` and `optimisation`; font, legend position and panel spacing are set through a theme layer. An unknown key is refused by the checker (PD01; D-0033) and the removed ones with a text (PD02). The BLUEPRINT form for `plot_defaults` is not built (D-0246: fix the form bug first; task VIZFAC-BLUEPRINT-FORM-1).

### 5.2 Palettes

Palette names come from `_BUILTIN_PALETTES` (`viz_factory.py:167`: `sparmvet_brand`, always present) and from the registry the app injects into `VizFactory(palette_registry=)`: the Bootloader reads `config/palettes.yaml` of the app's own folder at the start (`get_palettes` in `app/src/bootloader.py`; a missing or unreadable file is said, because a plot that names one of its palettes is then drawn in the standard colours) and the library never reads that file itself (ADR-011, ADR-081). `_apply_palette` (`viz_factory.py:450`):

| Palette name | Scale injected |
|---|---|
| a deployment or built-in palette (the registry) | plotnine's `scale_fill_manual` / `scale_color_manual` with its list |
| `viridis`, `plasma`, `magma`, `inferno`, `cividis` | plotnine's `scale_*_cmap_d` for a discrete column or `scale_*_cmap` for a numeric one, chosen from the dtype of the mapped column (plotnine has no `scale_*_viridis_*`: `viz_factory.py:499-513`) |
| a ColorBrewer name (sequential, qualitative or diverging) | plotnine's `scale_*_brewer` with the kind of the name (`false_plot.brewer_type`): without it plotnine looks every name up as sequential |
| a name unknown to all three | a warning that lists the valid deployment palette names |

Guards: nothing is injected when the aesthetic (`fill`, `color`) is not in the plot mapping, or when a fill or colour scale layer (family `scale`, `scale_aesthetic`) is already in the layers. An agent must not assume a deployment palette exists until `config/palettes.yaml` has been read. The built-in colours are in `rules_css_style_spec.md` and `config/palettes.yaml`; A registry palette or a ColorBrewer name on a column of numbers, and any named palette on dates, times or durations, cannot colour it: a palette written in the plot is refused with what works, a palette of `plot_defaults` is left off that column with a warning (viridis, or a `plotnine_scale_*_distiller` layer, for numbers). A discrete colour or fill scale that has no colour for some groups of the data (ColorBrewer, the registry, `scale_*_manual` with a list or by name): the plot draws, those groups are in the colour of a missing value, and a warning says how many and NAMES them as the legend does, the first five and how many more; when the column also has rows with no value it says that they have the same colour (D for item 689; `false_plot.groups_without_a_colour`, which asks a trained copy of the scale for the colour of each value). The warning is the one of the plot: HOME shows it in its Alerts panel and the export writes it under the figure; nothing is written into the picture. A value outside the written `limits` of the scale is not judged there. Tests: `test_named_palettes.py`, `test_groups_without_colour_named.py`.

**The audited figure keeps the colours of the original (item 690).** A discrete scale gives colours by the place of a category among the categories present, so one category less moves the colours of others. When an audit step or a trial changes the plot's table, the callers (`home_theater.py` `_colours_of`, `export_handlers.py`) hand the original table to `VizFactory.render(colours_of=)`. The original plot is built (not drawn) with the same seed, the colour of each category is read from its built scales, and at build time only the palette of the audited scale is replaced by those colours by name (`kept_colours.py`; the hook is `_WatchedLayers.map`). The data, the order of bars, stacks, axes and legend entries, and the categories the legend shows are unchanged. This holds for the standard colours, registry, ColorBrewer and viridis palettes and lists written by order in a layer; a list by name already keeps its colours and is not touched. A category the original does not have gets the colour of the palette farthest from those of the original (a colour map is also asked for the colours between), or none (grey) when none is left; a warning says it, and says when the colour given is close to one in use (no red, green or blue difference of 45 of 255). The colours read from an original are remembered in the factory (128 originals), under a mark of the original table's rows and of the recipe plot and colour settings, so that the original is built once. When the original cannot be read or built or is empty, colours are given anew and a warning says it, on HOME and in the report of the export. Not covered: a continuous colour or fill scale (its ends follow the audited values, so colours shift), shapes, line types and sizes, and a figure drawn outside the app from the audited table alone. Tests: `test_kept_colours.py`, `app/tests/test_kept_colours_home_export.py`.

**The list in BLUEPRINT (item 676).** The key `palette` of a plot and of `plot_defaults` is a list of the palettes a recipe can name, each with its number of colours (`viz_factory/palettes.py` `offered_palettes`: the registry with the built-in one, ColorBrewer, the viridis family as continuous with no number), handed to the screen by `PlotEngines.palettes`. A name that is not in the list is kept and shown, marked as not in the list. Tests: `test_offered_palettes.py`, `test_blueprint_palette_list.py`.

## 6. Themes, axis text, titles

### 6.1 The optimisation layer L3 (visual only)

Why L3 sits between the entry and the defaults: L3 is a computed default. It fills in what the entry did not say and never overrides what the entry did say. Above `plot_defaults`, auto axis rotation fires only when neither the entry nor the recipe defaults addressed the axis text; below the entry, an author's explicit `modif_element_text` always wins. L3 is computed from data and the entry by `compute_optimisation_layer(seed, raw_spec, df_collected)` (`plot_config_resolver.py:464`), returns a list of `modif_element_text` layer dicts, and is overridden by any L4 or L5 `modif_element_text` for the same axis (3.2). It also yields, per axis, to every other way a recipe writes the axis text (`_computed_text_yields`): an `element_text` or `element_blank` layer or a theme setting for `axis_text`, `axis_text_x`, `axis_text_y` or one of their sides; a general `text` or `base_size` takes away only the properties it writes; a blank of all text, or a theme that draws no axis text (`theme_void`), takes away the whole computed text. Its scope is locked: it changes only how things look (axis text size, rotation and alignment); it never changes `mapping`, `layers` content, the geoms or `palette`. A new optimisation behaviour needs this scope extended first. Today the only behaviour is the axis-text rule below (the old `_auto_adjust_axis_labels` logic):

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

Numeric and date X axes are never changed. A recipe overrides it with a `modif_element_text` layer for that axis. There is no switch: the `optimisation` key was removed (D-0242). Ideas not built and not decided: density-aware jitter, facet panel spacing, legend columns, and a two-pass render that measures the drawn tick labels (L3 must stay a pure function of its inputs). These need a new decision first.

### 6.2 Themes

Themes are code (D-0256): a named theme is a registered component added by a commit and shipped with a release; there is no theme folder or theme file format; a recipe maker who wants an unshipped look writes `step_theme_custom`, and `step_theme_dashboard` and `step_theme_publication` stay as code. `step_theme_dashboard` is the app's own style; the Seaborn, 538 and Tufte themes are registered and supported. A plot with no theme written is drawn with plotnine's own default (D-0258). The matplotlib theme refuses `rc` and `fname` with a plain message (D-0280). The rule A of complete and partial themes is in 3.2. What a drawn plot reports as its theme: `applied_theme` (`checked_plot.py:352`; D-0248).

### 6.3 Default titles

A mapped column with no title in the recipe gets its name as title, with underscores written as spaces; an explicit `plotnine_labs` title always wins (`default_titles`, `plot_config_resolver.py:438`; D-0892 for the human-readable labels). Test: `test_default_titles.py`.

### 6.4 The order of the levels and the missing values (D-1299, refines D-0004 and D-1284)

The recipe decides first and the app never overrides it: a recipe can declare the order of the levels (an `Enum` column with its `categories`; a discrete scale layer (`plotnine_scale_*_discrete`) with `limits` for the legend and the colours) and can name its missing values (a `polars_fill_null` step in the named place the plot reads, with a text, which then is a real level). Only when the recipe says nothing: the real values are in code order (D-1284) and the missing values are last, in grey, labelled `nan` (the legend, and the bottom of a stacked bar). The same data and recipe give the same picture in every process.

Why this needed code (found 2026-12-13): plotnine orders the groups of a layer in `plotnine._utils._id_var`; for a column of text with a missing value it falls back to `multitype_sort(list(set(x)))`, which lists the types in the order of a `set` of texts, and that order depends on Python's hash seed. The group of the missing values was first in about one process of seven and last in the others (RAN: 7 of 40 seeds), so the segment moved while the table stayed identical. `libs/viz_factory/src/viz_factory/group_order.py` replaces that one function with an order that does not depend on the seed (numbers, then other types by name, each sorted, missing values last); `viz_factory.py` installs it at import, and the import fails loudly if plotnine no longer has the function. Test: `libs/viz_factory/tests/test_missing_values_order.py` (13 processes with different hash seeds, one at a time; seven of them flip without the fix).

Decided (D-1326, D-1329): an order with a meaning is set on the column as an ordered category (`Enum`); a discrete scale's `limits` does not reorder a stack. For an `Enum` column that also holds missing values, plotnine's categorical path (`_id_var`, codes + 1, missing = 0) put the missing values FIRST, at the top of the stack, while the legend ends with `nan`. `group_order.ordered_id_var` replaces `_id_var` for that one case (categorical, `drop=True`, a missing value) and gives them the last group, so the missing values are last for text and for `Enum` alike; the categories keep the recipe's order. A column that is entirely missing has no order to give. Guard: `test_guard_plotnine_source_of_the_replaced_functions_is_unchanged` hashes the source of the two replaced plotnine functions and fails when a plotnine release changes either.

## 7. Safety, one error form, the draw

### 7.1 Text in a plot is data, never code

PS06 and `utils/plot_text_check.py`: a `modif_stat_function` whose function is written as text is refused with a plain message (D-0273, D-0274; the question of a safe replacement, the Polars way, stays open and is deferred by D-0275); a smoother formula is checked against an allow-list; a facet variable must be a plain column name; `get_component` runs the check on every component call (`registry.py:39`, `refuse_unsafe_texts`). The plot environment offers math names only (`checked_plot.plot_environment`). Evidence of the study: `.claude/design/decisions_2026-11-14/evidence/plot_text_code_execution_2026-11-16.md` (cited by the code). Test: `test_plot_text_runs_no_code.py`.

### 7.2 Predicate pushdown

`VizFactory.render` reads `raw_spec.get('filters')` (`viz_factory.py:250-280`) and applies the filters to the Polars LazyFrame before the hand-off to pandas, with `utils.filter_values.filter_condition`: the values are typed in the type of the column, with `na` (keep or remove missing) and `closed` for `between`. The operators are `eq`, `ne`, `gt`, `ge`, `lt`, `le`, `in`, `not_in`, `between` (a list for `in` and `not_in`; `[lo, hi]` for `between`, a number or date column). An unknown column raises the plain plot error. The checker refuses `filters` in a plot entry (P06: a filter is a step of the named place the plot reads, D-1426), and HOME passes none because an exploration filter never changes a plot (D-0327), so today the path is reached only by direct library callers and tests. Adding an operator needs a change of `filter_condition` and this section. Built differs: an unknown operator gives a raw `KeyError`, not a plain error (see "Built differs" 3).

### 7.3 The checked draw and the one error form

Before the draw, the factory checks the mapping: an aesthetic (`x`, `y`, `fill`, ...) that names a column the table does not have fails fast with a `VisualizationError` that says which column and suggests the closest columns of the table, instead of an empty frame or a crash of the screen (ADR-034; `viz_factory.py:318`). An unregistered component named in a recipe gets the same kind of "did you mean" (2.2).


A plot is drawn by `draw_checked` (`checked_plot.py:326`): the factory builds a `CheckedPlot` (`:298`) whose build is tried part by part (`PlotContext`, `Step`), so that a failure names the plot, the part and what to do, in the same words in HOME and in the export (one error form, `errors.plot_failure`; ADR-106 V7, D-0050). A warning of the draw (a missing font, points left out of a curve) is collected (`plot_warnings`, `:341`) and shown to the user; the export collects the warnings of the pictures it draws into its record, shown in HOME or not (D-0269). A figure that cannot be drawn shows its error in its own place and never another picture.

Two things plotnine or matplotlib can only stop with an unreadable error are told in words: dashes (`linetype`, tied or written) on a shape that draws no outline, where the legend has no line to draw them on (bar, column, histogram, rectangle, tile, polygon and counts in cells; the plot is rendered once more inside the checked draw when its recipe names `linetype`, because matplotlib finds it only then), and `path_effects` of `plotnine_geom_text` and `plotnine_geom_label`, which takes drawing objects that a recipe cannot write (`REFUSED_PARAMETERS`, also refused by the checker). Test: `test_plain_words_for_technical_errors.py`.

A component that cannot act fails with `CannotAct(what, fix)` and the factory adds the plot and the layer: an element without `target`, a guide without `mapping` (and `step_guide_nrow`, `step_guide_ncol`, `step_guide_title` without their value), a position with no layer before it, `plotnine_annotate` without `geom`, and a plot entry key that is not part of the format (`theem: modif_theme_bw`). The error names the plot, the layer by its place in the author's `layers:` list (a default layer by where it came from, for example `built-in layer (plotnine_coord_cartesian)`), and how to fix it; the record (`pipeline_error`: who fixes it, where it is shown) and the fix alone (`tip`) travel with it. plotnine builds lazily, so a wrong value is found at the draw: `VizFactory.render` returns a `CheckedPlot`, and when drawing fails it draws again layer by layer to find the layer and the parameter; a plot that draws is drawn once.

How an error or a warning reaches the user. A file or an export calls `draw_checked(plot)` and gets the error raised. A screen calls `show_draw_errors(plot, on_error=..., on_warning=...)` (`checked_plot.py:376`): a failing plot draws the message in the place of the plot and calls `on_error` instead of raising; a warning (the plot still draws: a palette that exists nowhere, a `plot_defaults` problem) is kept on the plot and `plot_warnings(plot)` returns it, and `on_warning` is called once for each. In HOME both callbacks go to `make_issue_reporter` (`app/modules/plot_issue_reporter.py`): the render only queues the report, and after the flush it is written once to the Processing issues panel and to the Alerts panel (an error in the error colour, a warning in the warning colour). A file that is exported never uses `show_draw_errors`. Tests: `test_one_error_form.py`, `test_no_silent_error.py`, `test_warnings_reach_the_user.py`.

### 7.4 The draw in the shared build

HOME and BLUEPRINT draw through `app/shared/build.py`: `draw_plot` returns the checked figure and `draw_plot_proof` draws once and closes it (HOME's opening). At the opening of a recipe every plot is drawn once as the proof that it draws, no picture is stored, and a plot is drawn again when selected (D-0335). A plot that cannot be drawn does not refuse the recipe; the opening goes on and a notice names the plot (ADR-107). A plot receiving more than 1,000,000 rows gets a plain warning and nothing is refused (D-0336, D-0363; `opening_build.py:46`, `large_plot_warning` `:140`). The build is described in `data_engine.md` sections 8 and 11.

## 8. Evidence and tests

The 1:1:1 evidence loop (`rules_viz_factory.md` section 3): no component counts as verified without a YAML recipe that uses it, a TSV with the columns it needs and a rendered PNG. Today the loop is run by pytest: `test_every_yaml_example_renders.py` renders the `yaml_example` of every component, `test_registry_audit_vs_plotnine.py` (2.4), `test_exact_parameters_equal_plotnine.py`, `test_component_*`, `test_plot_config_resolver.py` (3), `test_plot_engine.py` (2.1), `test_theme_slots.py`, `test_applied_theme.py`, `test_palette_viridis_family.py`, `test_plot_defaults_keys.py`. The old library integrity suite and the 192 hand-written test recipes of the components were removed (ADR-106 V10, D-0051; commits d1034b879 and e330f03ce, 2026-12-20): the `yaml_example` of each component is its test (`test_every_yaml_example_renders.py`). `debug_gallery.py` stays as a command-line runner; the `.tsv` files of `libs/viz_factory/tests/test_data` stay because another test reads them.

## 9. Where it lives

| What | Where |
|---|---|
| The factory, `render`, seeds, palettes, pushdown | `libs/viz_factory/src/viz_factory/viz_factory.py` |
| The cascade, dedup, canonical model, default titles, L3 | `libs/viz_factory/src/viz_factory/plot_config_resolver.py` |
| The registry and the text check | `libs/viz_factory/src/viz_factory/registry.py` |
| The checked draw and the one error form | `checked_plot.py`, `errors.py`; the size of a plot, counted before its numbers are made: `plot_size.py` (`KINDS`: the limits; each is a setting of the deployment, `plot_limits`, `app/modules/plot_limits.py`); a plot that would show something false: `false_plot.py` |
| The components | `geoms/`, `scales/`, `themes/`, `coords/`, `facets/`, `positions/`, `guides/`, `summaries.py` |
| The parameters read from plotnine, the arguments | `parameters.py`, `arguments.py` |
| The engine entry | `engine_python_plotnine.py`; the app-side registry `app/shared/engines.py` |
| The recipe a plot is drawn from | `libs/utils/src/utils/plot_render_recipe.py` (`{"plots": {plot_id: entry}, "plot_defaults": ..., engine}`); the table is the place its `from:` names |
| The seeds of the app | `app/modules/plot_seeds.py`, `libs/utils/src/utils/random_layers.py` |
| The plot text check | `libs/utils/src/utils/plot_text_check.py` |
| The shared draw | `app/shared/build.py` |
| The library page for developers | `libs/viz_factory/README.md`: stays the developer reference (install, I/O, the component catalogue, the `ui_schema` guide, `exact_parameters`, tests). Its sections that state rules (resolver, seed, palette, pushdown, axis text, titles, error form, theme rule) are to be reduced to a pointer to this page by a follow-up task |

## Settled by Eve (not questions)

| Point | Settled by | Remaining note |
|---|---|---|
| Parity: the 30 plotnine objects that need no extra package are registered (D-0212) and both spellings of the 15 pairs (D-0213). Built with the rename: the audit test now lists 7 known gaps (`geom_map`, the 4 labellers, `xlim`, `ylim`; `test_registry_audit_vs_plotnine.py:72-80`) | D-0212, D-0213 | `xlim` and `ylim` are marked "open for Eve" in the test (positional arguments) |
| V10 of ADR-106: the 194 old test recipes are dropped, the yaml_example of each component is its test | D-0051 (V1 to V10 as recommended) | Built 2026-12-20 (commits d1034b879, e330f03ce) |
| The rename and the names (D-0091, D-0210, D-0218, D-0254) are decided | D-0091 and the lines named; D-1517 and D-1518 (built with the `from:` change, in one migration) | Built (2.3) |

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
| 2 | `plot_defaults.random_state`: the one seed of the whole recipe | D-1275 (recorded 2026-12-12 from her turn of 2026-11-15; refines D-0056): a random layer that has no seed of its own uses the one seed of the whole recipe; the seed is written in the recipe and used in the export (an exact random layer with no seed written anywhere is refused, D-1603). The key `plot_defaults.random_state` holds it; **the key NAME is an agent's choice, PROVISIONAL**. The per-step seed field asked in the same turn stays open (D-0341, parked). The PROVISIONAL marks of the code and of `recipe_format_spec.md` 7.8 may name D-1275 (task DOC-FIXES-2026-12-12 point g) |
| 3 | L5 keys `color`, `alpha`, `size`, `shape` stored and never applied | Done (D-1304, 2026-12-13): the path was removed; the resolver reads the seed pin only, the other keys of the override are ignored; aesthetic changes in the audit stay a deferred later extension (D-0120, D-0145, D-0665(a)) |
| 4 | Predicate pushdown | Settled in policy: filters are steps of the named place a plot reads (D-1426), the plot equals its table, nothing silent (DEC17 in D-0034, D-0343, D-0327, D-0050). The library path of `viz_factory.py:250-280` is code residue, agent-only: a raw `KeyError` for an unknown operator breaks D-0050 whatever happens to the path, so the plain error is owed; whether to keep the path is architecture (ADR-024) and may ride with point 3's clean-up. `rules_viz_factory.md` section 4 and `libs/viz_factory/README.md` still describe it as live (Built differs 3 and 6) |

### Planned

| # | Point | What |
|---|---|---|
| 1 | Timing of the rename (V1-B-RENAME) | Done: the rename is built together with the `from:` change, in one migration (D-1517; the condition "before BLUEPRINT writes recipes" is dropped, D-1518). Q7 is answered: `step_guide_label` is removed and refused (D-1875) |

### Parked

| # | Point | State |
|---|---|---|
| 5 | D-0341: how a reshuffle is written as an audit step, and whether components carry a field that marks a seed requirement | Parked: Eve said it is not critical now (D-0341); no question is asked. The study and its flags are under "Not decided and parked" in section 4.2 |

Parked (not a question now): other plot engines (R, maps, interactive plots) are exploration only (`.claude/design/feature_extension/`), nothing decided; storing the pictures of plots and drawing plots in the background, "consider later" (D-0335, D-0336); `modif_mean_se` waits for a design note (D-0279); the Polars way for `stat_function` is deferred (D-0275); the theme template page (D-0256) is not verified as written.

## Built differs

| # | Where | Text says | Code or other source says | Evidence |
|---|---|---|---|---|
| 1 | Names | `plotnine_`, `modif_`, `step_` prefixes; both spellings; the 30 objects (D-0091, D-0210, D-0212, D-0213) | Prefixes and both spellings built; 7 plotnine objects stay known gaps (`geom_map`, 4 labellers, `xlim`, `ylim`) | run of the registry 2026-12-20; `test_registry_audit_vs_plotnine.py:72-80` |
| 3 | Pushdown | "an unknown operator is ignored" (`libs/viz_factory/README.md`) | An unknown operator raises a raw `KeyError` | `filter_values.py:411-412` (run) |
| 4 | Integrity suite | Run by the library as the 1:1:1 check (older rule text: `rules_viz_factory.md` section 3 still names a recipe, a TSV and a PNG per component) | removed 2026-12-20 (commits d1034b879, e330f03ce); the 1:1:1 check is `test_every_yaml_example_renders.py` | `libs/viz_factory/README.md` "Test recipes" |
| 5 | `plot_defaults` unknown key | Refused by the checker (PD01) | The factory only warns | `plot_config_resolver.py:611-629`; `viz_factory.py` step 4 |
| 6 | HOME passes `filters` | README says `filters` are injected by `home_theater.py` | HOME passes none (D-0327) | grep in `app/handlers` finds no injection |
| 7 | Viridis | ADR-081 says `scale_*_viridis_d` | The code uses plotnine's `scale_*_cmap` and `scale_*_cmap_d` | `viz_factory.py:499-513` |
| 8 | Theme as a call | `theme:` is a component call (D-0214) | The value is a component name (`modif_theme_bw`), made into a theme layer; no parameters can be written | `plot_config_resolver.py` theme layer from the value |
| 9 | ADR-106 status | "BUILT: V5 only" | V1, V3, V5, V6, V7, V8 are built (V1 and V6 merged: `tasks.md:158-160`; V3 `parameters.py`, V7 `checked_plot.py`, V1 field `registry.py`) | `tasks.md:158-160` |
| 10 | The old cascade page | resolver signatures, a task table, "current state 2026-05-10", the render pseudo-code | Replaced by this page; the signature is in 3.1 | `plot_config_resolver.py:554` |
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
