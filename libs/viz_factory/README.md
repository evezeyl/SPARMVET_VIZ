# Viz Factory (Artist Pillar)

## Purpose

The `VizFactory (viz_factory.py)` library provides a high-level, declarative interface for generating data-agnostic visualizations. It decouples the analytical pipeline from visual rendering by using a YAML-based data analysis recipe system.

## I/O

- **Input**: `pl.LazyFrame` (Polars) and a Dictionary (Data analysis recipe) following the SPARMVET visualization spec.
- **Output**: A `ggplot` object (Plotnine) ready for rendering or export.

Importing `viz_factory` sets matplotlib's settings of the whole program back to matplotlib's own defaults, so a script sets its own matplotlib settings after the import.

## Tiered Data Consumption

The `VizFactory (viz_factory.py)` is agnostic to the analytical depth of the incoming data, relying on the **Tier 2 (Branch)** or **Tier 1 (Anchor)** provided by the Transformer.

- **Standard Flow**: The factory consumes **Tier 2** data, which has been pre-reshaped (e.g., pivoted to long format) and filtered for a specific functional group of plots.
- **Identity Fallback**: If no Tier 2 logic is defined (e.g., for a raw metadata table), the factory consumes **Tier 1** "As-Is", applying visual aesthetics directly to the wide tidy data.
- **Tier 3 (named place)**: the steps of a named T3 are run by the engine before the plot is drawn; the plot holds no steps.

## Architectural Features

- **Visual Cookbook Integration (ADR-033)**: Supports educational split-pane documentation, pairing technical data analysis recipes with structured Markdown guidance for enhanced visual literacy.

## Canonical Plot Format (ADR-083)

As of ADR-083, all plots use the grammar-of-graphics format: explicit `plotnine_geom_*` (or `modif_geom_*`) layers in `layers:`, aesthetics in `mapping:`. The `factory_id` shorthand key is **removed** — any plot containing it receives a hard `VisualizationError` at normalisation time.

Since 2026-11-17 the content of a plot is written in the plot entry itself (`analysis_groups.<group>.plots.<id>`): there is no `spec:` key. The keys that belong to the app and not to the plot content (`plot_engine`, `ui_label`, `description`, `comment`, `taxonomy`, `from`, `why`) are listed as `entry_keys` of `libs/utils/src/utils/recipe_spec.yaml`; the factory takes the other keys of the entry as the content of the plot and refuses a key that is on neither list. The text of the figure, its title too, is written only in the `plotnine_labs` layer (there is no `title:` key).

```yaml
ui_label: Resistance by Year        # the short name of the tab (not read by the factory)
from: AMR_Profile_Joint            # the table or named place the plot reads; a plot holds no steps
mapping:
  x: Year
  fill: Multiresistant
theme: modif_theme_light
layers:
  - name: plotnine_geom_bar
    params: {}
  - name: plotnine_labs
    params:
      title: "Resistance by Year"
```

**The engine.** This library is the plot engine `python-plotnine`: every registered plot component carries the field `engine` (set by the decorator, default `python-plotnine`; an engine the app has no library for is refused at registration), and the entry file `engine_python_plotnine.py` names the engine and exposes `ENTRY` (`PlotEngineEntry`). The app chooses the library by the value of `plot_engine` (the plot entry's own, else the data analysis recipe's); the library does not import another engine library. The theme as applied (component names and values, or plotnine's own default) is reported per plot for the export record (`effective_run.yaml`).

**Migration:** A plot that still uses `factory_id` (or flat aesthetics such as `x:` at the top of the plot) is rewritten by hand: write an explicit `plotnine_geom_*` layer in `layers:` and the aesthetics under `mapping:`. No script converts it (`assets/scripts/migrate_plot_specs.py` refuses to run). A recipe in an older file shape is converted by `assets/scripts/migrate_recipe_engine_keys.py`.

**Plots that are refused.** A plot from the factory watches its own build and stops with one plain line (plot, layer, column, how many rows, what to do) in two cases. It is too big: bins, raster cells, date breaks, or the rows of one group of a density (`plot_size.py`, `KINDS`; the app can hand in another number with `VizFactory(plot_limits={"density rows": 80000})`, this library reads no file). It would show something false: a value its scale has no place for, for example 0 on an axis with a logarithm, a bar, a calculated shape (boxplot, mean, smooth line) or a shape with a size (area, tile, error bar) that the limits of an axis cut or leave rows out of, or pieces stacked on an axis with a logarithm or a square root (`false_plot.py`; what limits do to every component: `libs/viz_factory/tests/test_limits_of_every_component.py`).

---

## Plot Config Resolver (`plot_config_resolver.py`)

The resolver is the single merge point for all configuration tiers. It implements `resolve_plot_config()` which collapses the five-tier cascade into a single flat config dict consumed by `VizFactory.render()`.

### Five-tier cascade (L5 wins per key)

| Tier | Source | Who controls |
|---|---|---|
| **L5** | The seed pin of the active plot (Reshuffle; D-1304: no colour, theme or geom key is read) | Analyst (Audit mode) |
| **L4** | The plot entry in `analysis_groups` (its content keys) | Data analysis recipe author |
| **L3** | Optimisation layer (axis text, panel spacing — visual only) | VizFactory |
| **L2** | Data analysis recipe `plot_defaults:` block | Data analysis recipe author |
| **L1** | VizFactory built-in defaults (`plotnine_coord_cartesian`, `plotnine_facet_null`; no theme: a plot with no theme written is drawn with plotnine's own default, `theme_gray`, D-0258) | Developer |

`layers:` lists are deduplicated by `(layer_kind, target)` — highest tier wins for the same kind. `geom_*`/`stat_*` layers are never deduplicated (stack in order).

### Public functions

```python
from viz_factory.plot_config_resolver import (
    normalise_plot_spec,    # (raw_spec: dict) -> dict  — idempotent L4 normalisation; raises VisualizationError on factory_id
    serialise_plot_spec,    # (canonical: dict) -> dict — serialise-safe form for Blueprint YAML save; never emits factory_id
    resolve_plot_config,    # (l4_spec, l2_defaults, df, l5_override) -> dict — full cascade merge
    resolve_layer_seeds,    # (layers, audit_pin, default=) -> tuple[LayerSeed] — the one order of precedence for the seed, per random layer
)
```

### The seed of the random layers (SEED-HOLDS-1, ADR-104)

Which layers are random is one rule, `utils.random_layers.is_random_layer` (jitter, `plotnine_geom_sina`/`plotnine_stat_sina`, a geom with `position: jitter`/`jitterdodge`, a bootstrapped summary, and any geom with `stat: sina`): the factory seeds exactly those and the recipe checker accepts `random_state` on exactly those. Order of precedence, per random layer, in `resolve_layer_seeds`: a seed pinned by an audit step (`seed_pin["random_state"]`, L5) > the number written on that layer in the recipe > PROVISIONAL (S3) `plot_defaults: random_state`, the one seed of the whole recipe > the factory's seed (`DEFAULT_RANDOM_STATE`, 0) when it writes none. No caller offers or draws a seed (Eve, 2026-11-15). A number written in the recipe is never replaced, and a layer that writes none never takes another layer's number. PROVISIONAL (S1): `random_state: null` and `random` in a layer are refused (`VisualizationError`, checker PS04); `VizFactory(random_state=None)` stays as the handle for tests. `libs/viz_factory/tests/test_every_component_randomness.py` draws every registered component to prove none is random once seeded.

---

## Palette Injection (ADR-081)

`VizFactory` accepts a `palette_registry` dict at construction time (injected by `app/src/bootloader.py` `Bootloader.get_palettes()`, line 1020). Palette names are resolved from the plot config cascade and applied via `_apply_palette()`:

| Palette name | Scale injected |
|---|---|
| Deployment palette name (in registry) | `plotnine_scale_fill_manual` / `plotnine_scale_color_manual` with hex list |
| Viridis family (`viridis`, `plasma`, `magma`, `inferno`, `cividis`) | `plotnine_scale_fill_cmap_d` / `plotnine_scale_color_cmap_d` for a discrete column, `plotnine_scale_fill_cmap` / `plotnine_scale_color_cmap` for a numeric one, with `cmap_name` set to the palette name (plotnine has no `scale_*_viridis_*`) |
| Any other string | `plotnine_scale_fill_brewer` / `plotnine_scale_color_brewer` |
| Unknown name | Warning with list of valid palette names; no scale injected |

Scale injection is skipped when:
- The plot mapping has no `fill` or `color` aesthetic
- The data analysis recipe already declares a `scale_fill_*` or `scale_color_*` layer

---

## Smart Default Hierarchy

The `VizFactory (viz_factory.py)` implements a tiered default injection policy to ensure plots render successfully even with sparse data analysis recipe definitions:

1. **Plot-Level Specs**: Explicit layers defined in the plot's `layers` block take absolute priority.
2. **Data analysis recipe-Level Defaults**: The factory automatically merges the top-level `plot_defaults` block from the active data analysis recipe into each plot's configuration. This allows you to define a global theme or color scheme once for an entire pipeline.
3. **Library-Hardcoded Fallbacks**: If no coordinate system or facet is specified at either data analysis recipe level, the factory injects `plotnine_coord_cartesian` and `plotnine_facet_null`. It injects no theme: with none written the plot is drawn with plotnine's own default (`theme_gray`).

## Tier 3 Predicate Pushdown (library level)

`VizFactory.render()` still accepts a `filters` list in the plot config it is handed (`libs/viz_factory/src/viz_factory/viz_factory.py`), but a recipe cannot hold one (P06) and HOME passes none (D-0327): a filter of a recipe is a step of a named place that the plot reads. Filters handed to the library are applied to the Polars LazyFrame **before** Pandas materialisation, preserving the Polars-first mandate.

Supported ops: `eq`, `ne`, `gt`, `ge`, `lt`, `le`, `in`, `not_in`, `between`.

- `in` / `not_in`: value must be a list; `pl.col(col).cast(Utf8).is_in(str_vals)` (string-cast both sides for safe comparison).
- Scalar ops: value is auto-coerced to the column dtype read from `df.collect_schema()` (string operands on numeric columns get converted to int/float). String operand on a numeric column triggers a `[viz_factory] ⚠️` log line — that signals a widget bypass.
- `between`: value is `[lo, hi]`; uses `pl.col(c).is_between(lo, hi, closed=...)`. Honours an optional `closed` field on the filter row (`'both'` default = inclusive, `'none'` = exclusive).
- Auto-promotion: `eq` with a list value is silently upgraded to `in`; same for `ne` → `not_in`.
- **Note:** `dtype` key from the filter builder is stripped before injection — VizFactory filter dicts do not use it (the dtype is re-read from the LF schema each call).

Both filter paths (this one + `_apply_filter_rows` in `home_theater.py`) implement identical logic. Locked down by `app/tests/test_filter_operators.py` (21 cases).

## Auto Axis Label Adjustment (IU-7, 2026-04-23)

The axis text is adjusted automatically in every `render()` call, by the L3 optimisation layer (`compute_optimisation_layer` in `plot_config_resolver.py`, which gives `modif_element_text` layers for `axis_text_x` and `axis_text_y`), unless the data analysis recipe already has an explicit `modif_element_text` layer targeting that axis (a higher tier wins). It changes only the size, rotation and alignment of the tick text, never a title or a value.

**X-axis rules (categorical only — numeric/datetime left untouched):**

| Condition | Result |
|-----------|--------|
| `max_len > 12` | 45° rotation, size 8, ha right |
| `max_len > 6` | 35° rotation, size 9, ha right |
| `n_unique > 12` (short labels) | size 8, no rotation |
| `n_unique > 6` (short labels) | size 9, no rotation |

**Y-axis rules (a categorical axis by the length and number of its labels, a numeric axis by the number of distinct values):**

| Condition | Result |
|-----------|--------|
| `n_unique > 20` or `max_len > 20` | size 7 |
| `n_unique > 12` or `max_len > 12` | size 8 |

To suppress auto-adjustment for a specific axis, add a `modif_element_text` layer targeting `axis_text_x` or `axis_text_y` in the data analysis recipe — the auto-adjuster skips axes already addressed by the data analysis recipe.

## Default axis and legend titles (D-0892)

When a plot has no title written for an axis or a legend, the title shown is the column name with its underscores written as spaces (`mean_resistance` is shown as "mean resistance"). The rule is `default_titles` in `plot_config_resolver.py`, applied by `VizFactory.render` before every layer, for the aesthetics `x`, `y`, `color`, `fill`, `size`, `shape`, `alpha`, `linetype` and `stroke`:

- Only TITLES change. Tick values, legend entries and facet labels are data (ids, gene names, species) and keep their underscores; the column names of the data are never touched.
- A title the author writes always wins: a `plotnine_labs`, `modif_xlab`, `modif_ylab` or `modif_ggtitle` layer, a scale `name`, a guide `title`, the spec's `labels` block.
- A column with no underscore in its name is shown as plotnine shows it (its name); no title is added.
- The title is no longer equal to the column name: say so to a user who looks for the column. Tests: `libs/viz_factory/tests/test_default_titles.py`.

## Aesthetic Validation Gate (ADR-034)

To prevent silent failures, the factory performs a "Pre-Flight" check before rendering:

- **Typo Detection**: If a data analysis recipe aesthetic (x, y, fill) references a missing column, the system uses string-similarity heuristics to suggest the closest matches in the dataset.
- **Fail-Fast**: Invalid aesthetics trigger a `VisualizationError` with a helpful `tip` for the user, rather than producing an empty frame or crashing the UI.

## One error form (VIZ-STANDARD-1, V6 and V7)

Every error of the factory, and every error of plotnine that appears while the factory builds or draws a plot, is one `VisualizationError` that says what, which plot and layer, and how to fix it:

    Plot 'p', layer 2 (plotnine_geom_point): the value 'big' for 'size' is not a number. Fix: write a number, for example size: 3.

- `layer N` is the position of the layer in the author's `layers:` list; a default or automatic layer is named by where it came from (`built-in layer (coord_cartesian)`).
- The structured record (`pipeline_error`: who fixes it, where it is shown) and the fix alone (`tip`) travel with the error.
- A component that cannot act fails: `modif_element_*` without `target`, `step_guide_*` without `mapping` (and without its value for `guide_nrow`, `guide_ncol`, `guide_title`), `position_*` with no layer before it, `modif_annotate` without `geom`, and a plot spec key that is not part of the format (`theem: theme_bw`). A component raises `CannotAct(what, fix)`; the factory adds the plot and the layer. The two filter paths (an unknown column is skipped, an unknown operator is ignored) are not covered yet: they wait for FILTER-UNIFY-1.
- plotnine builds a plot lazily, so a wrong value is found when the plot is drawn. `VizFactory.render` therefore returns a `CheckedPlot` (a `ggplot`); when drawing fails it draws the plot again layer by layer, finds the layer and the parameter, and raises the form above. A plot that draws is drawn once.
- `draw_checked(plot)` draws a plot once and returns its figure; `plot.save(...)` and Shiny's own draw are checked the same way. `show_draw_errors(plot, on_error=...)` is for a screen: a failing plot draws the message in the place of the plot and calls `on_error` (the alerts panel) instead of raising. A file that is exported never uses it.

### How a failed plot and a warning reach the user

An error is raised by `draw_checked(plot)` (a file, an export). A screen calls `show_draw_errors(plot, on_error=..., on_warning=...)`: when drawing fails it draws the message in the place of the plot and calls `on_error`; a warning (the plot is still drawn: a palette that exists nowhere, a `plot_defaults` problem) is kept on the plot by `VizFactory.render` and `plot_warnings(plot)` returns the list; `show_draw_errors` calls `on_warning` once for each. In HOME both callbacks go to `make_issue_reporter` (`app/modules/plot_issue_reporter.py`): the render only queues the report, and after the flush it is written once to the Processing issues panel and to the Alerts panel (an error in the error colour, a warning in the warning colour).

### Theme rule (decided by Eve, D-0244, 2026-11-17)

A complete theme (`modif_theme_bw`, `modif_theme_minimal`, ...) replaces a complete theme: the one written last wins, whatever its tier. A partial theme setting (`step_theme_legend_position` and the other components that wrap plotnine's `theme`) is added to the theme and replaces nothing; when it is written before a complete theme, the complete theme is moved before it, because plotnine drops what was set before when a complete theme is added. This is how the code works (`_dedupe_layers` in `plot_config_resolver.py`) and it is the decided rule (D-0244, 2026-11-17): a complete theme replaces a complete theme, a partial one is added. A plot that writes its own complete theme therefore loses the font and the legend that the recipe's default theme sets; this matches plotnine. Tests: `libs/viz_factory/tests/test_theme_slots.py`.

## Documentation
>
> [!IMPORTANT]
> This README is a high-level summary. For exhaustive component deep-dives, usage tutorials, and the testing rationale, you MUST refer to the official [Viz Factory Dev-to-User Guide](../../docs/workflows/visualisation_factory.qmd).

## Library Integrity Status

- **Components registered**: 191 (counted 2026-11-14 from the plot component registry).
- **Library tests**: the pytest files of the library pass (535 passed, 2026-11-14).
- **Test recipes**: the old hand-written test recipes (`tests/test_data/*_test.yaml`) and the integrity suite were removed (Eve, 2026-11-14, D-0051, ADR-106 V10). The `yaml_example` of each component is its test, in a small generated recipe: `tests/test_every_yaml_example_renders.py` (it draws, it passes the recipe check, extra parameters), `libs/viz_factory/tests/test_registry_audit_vs_plotnine.py` (an exact component equals plotnine), `libs/viz_factory/tests/test_every_component_randomness.py` and `app/tests/test_golden_s0b_pictures.py` (the same input gives the same picture). The `.tsv` files in `tests/test_data/` stay: another test reads them.

## Key Components (Violet Standard)

- **VizFactory (viz_factory.py)**: Central orchestration class that handles data analysis recipe parsing and ggplot composition. Supports explicit `title`, `subtitle`, and `caption` mapping from the data analysis recipe via the `labs` layer.
- **GeomFactory (geoms/core.py)**: Registry for 40+ geometric and statistical layers (Point, Line, Bar, Density, Sina, etc.) including the boxplot/violin family.
- **ScaleFactory (scales/core.py)**: Handles visual scaling, axis naming, and math/date transformations (log10, sqrt, datetime). DECO-2 (2026-04-30) added the aesthetic-generic family: `modif_scale_alpha` / `plotnine_scale_alpha_manual`, `modif_scale_size` / `plotnine_scale_size_manual` / `plotnine_scale_size_area`, `plotnine_scale_shape` / `plotnine_scale_shape_manual`, `plotnine_scale_linetype` / `plotnine_scale_linetype_manual`, `modif_scale_color_hue` / `modif_scale_fill_hue`, `plotnine_scale_color_continuous` / `plotnine_scale_fill_continuous`.
- **ThemeFactory (themes/core.py)**: Manages stylistic presets including 3rd-party themes (538, Seaborn, XKCD), the multi-label `plotnine_labs` component, and DECO-2 single-axis label helpers `modif_xlab` / `modif_ylab` / `modif_ggtitle` / `modif_annotate` (free-form text/segment/rect/point overlays).
- **FacetFactory (facets/core.py)**: Orchestrates layout partitioning (Wrap, Grid).
- **headless art audit (libs/viz_factory/tests/debug_gallery.py)**: [Audit Utility] Cross-pillar tool for materializing all plots in a data analysis recipe into Layer 3 PNGs for bulk verification.

- **Distiller (tests/debug_distiller.py)** - [Component Debugger]: Isolated test for Color Distiller palettes and scaling.
- **ActionRegistry (registry.py)**: Decorator-based system for the dynamic extension of plot components.
- **PlotCount (rows_not_drawn.py)**: `rows_not_drawn(plot)` counts, for each layer, the rows of the table that the plot does not draw, with the cause and the row numbers (D-1508 to D-1511). It watches the build of a copy, never the plot itself, and says `known = False` with the reason when the count cannot be right. Call it before the draw. `nothing_can_be_lost(plot)` is the quick look that spares the build. No screen uses it yet; what it keeps apart and why: `.claude/design/current_limits.md`.

## Tests

Three tiers of automated tests:

### 1. Pytest — fast component contract check (sub-second)

Verifies every registered component imports correctly, accepts realistic specs, and returns a valid `ggplot` object. Run from the project root:

```bash
./.venv/bin/python -m pytest libs/viz_factory/tests/ -v
```

Test modules:
- `libs/viz_factory/tests/test_deco2_components.py` — DECO-2 wrappers (42 cases)

### 2. The example of each component is its test

`tests/test_every_yaml_example_renders.py` takes the `yaml_example` of every registered component, draws it, puts it in a small generated recipe and checks it with the recipe check. A new component without an example fails it. To see one component, copy its example from the help into a recipe and open it in HOME or BLUEPRINT.

For each new `@register_plot_component`:
1. Write its `yaml_example` in the schema (it is the test).
2. Add a pytest case in the appropriate `tests/test_*.py` module (or create a new one) for what the example does not show.
3. Update this README; mark the task done.

Refer to the [Visualisation Factory Workflow](../../docs/workflows/visualisation_factory.qmd) for detailed implementation and usage examples.

## Component UI Schema (ADR-075)

Components that should appear in the **Blueprint Architect IDE** picker must declare a `ui_schema` dict in their `@register_plot_component(...)` decorator. The schema drives automatic form generation in the Blueprint IDE.

### Adding a schema to a component

```python
from viz_factory.registry import register_plot_component

@register_plot_component("geom_mygeom", ui_schema={
    "label": "My Geom",
    "category": "distribution",          # semantic category (see vocabulary)
    "context": ["plot"],                  # always ["plot"] for geoms
    "tags": ["distribution", "my-geom"],
    "wraps": [{"lib": "plotnine", "attr_path": ["geom_mygeom"]}],
    "plotnine": "exact",                  # only passes its parameters to plotnine: they are read from plotnine
    "allow_extra_params": True,           # pass-through for plotnine kwargs not listed here
    "overlay": {                          # what plotnine does not say: label, widget, allowed values
        "alpha": {"widget": "number", "label": "Opacity (0–1)"},
        "fill": {"widget": "color", "label": "Fill colour (fixed, not mapped)"},
    },
})
def handle_mygeom(p, spec):
    from plotnine import geom_mygeom
    return p + geom_mygeom(**spec)
```

### Schema fields

| Field | Required | Description |
|---|---|---|
| `label` | Yes | Human-readable name in the IDE picker |
| `category` | Yes | Visualization family (see below) |
| `context` | Yes | Always `["plot"]` for geom/stat/theme components |
| `tags` | Yes | Search keywords for the picker |
| `wraps` | Yes | Link to plotnine source (`lib`, `attr_path`) |
| `plotnine` | Yes | What the component is to plotnine (ADR-106 V1): `exact` (only passes its parameters to the plotnine object of the same name), `modified` (adds logic or wraps another object) or `own` (no plotnine object of that name). The value is re-derived from the code by `libs/viz_factory/tests/test_component_plotnine_field.py`. A `modified` or `own` component ends its description with a sentence that starts `Differs from plotnine:` or `Not in plotnine:` and says what it changes. |
| `allow_extra_params` | Yes | Must be `True` — allows any valid plotnine kwarg via data analysis recipe |
| `params` | `modified` and `own`: written by hand. `exact`: never written, read from plotnine at registration | Dict of param definitions (widget, label, required, default, …) |
| `overlay` | `exact`, optional | Per parameter name: `label`, `widget`, `options`, `hint`. It cannot add a name plotnine does not accept and cannot state a `default` or `required` (plotnine says both) |
| `not_exposed` | `exact`, optional | `{parameter: reason}` for what plotnine accepts and a recipe does not offer. `data`, `mapping` (layers) and `rescaler`, `oob` (scales: Python functions) are listed for every component that has them |

### Where the parameter list of an `exact` component comes from (ADR-106 V3)

An `exact` component's list is what plotnine accepts, read at registration by `viz_factory.parameters.exact_parameters`:
the aesthetics and parameters of a geom's and a stat's own objects, or the signature of any other plotnine object
(`utils.signature_params`, the reader the `polars_` actions use). The widget follows the type only when plotnine's
annotation is one plain type (`bool`, `int`, `float`, `str`); otherwise it is `any`, so a form never refuses a value
plotnine accepts. plotnine spells names with `color`; an overlay may write `colour`, and it describes the `color`
parameter. A parameter that cannot be read, an overlay entry for a name plotnine does not have, a `default` or `required`
in an overlay, or a widget that contradicts plotnine's default (`number` for `shape`, whose default is `'o'`) stops the
import with a message that names the component. `libs/viz_factory/tests/test_exact_parameters_equal_plotnine.py` compares every `exact`
component with plotnine, declared == accepted - not exposed.

### Category vocabulary

`distribution` · `correlation` · `comparison` · `evolution` · `part-to-whole` · `ranking` · `annotation` · `uncertainty`

These match the Gallery taxonomy (see `assets/gallery_data/TAXONOMY_CHEATSHEET.md`).

### Why `allow_extra_params: True`?

Components do `p + geom_bar(**spec)` — the spec dict passes through directly to plotnine. The `params` dict in the schema lists the most common kwargs for the form renderer, but the user can always add additional plotnine kwargs directly in the data analysis recipe YAML. Setting `allow_extra_params: True` tells the form renderer to allow this.

### Which arguments a component accepts (`viz_factory.arguments`)

`allowed_arguments(name)` returns
what the component accepts: for a geom or stat exactly what plotnine accepts (aesthetics and parameters of its geom and
stat, plus the layer arguments), for any other plotnine class or function its signature together with the schema, and
`None` when the names are free-form (`modif_annotate`, `modif_element_*`, `step_theme_custom`). `unknown_arguments(name, names)` lists
the names a layer uses that the component does not accept; `argument_catalog()` returns all of it as plain data for
the recipe checker. `libs/viz_factory/tests/test_component_arguments.py` asks plotnine itself about every enumerated name.

### Accessing the component catalog

```python
from blueprint_arch.schema_registry import (
    get_component_catalog,
    get_components_for_context,
)

# All annotated components
catalog = get_component_catalog()

# All plot-context components
plot_comps = get_components_for_context("plot")
```

### Tests

Component schema tests:
- `libs/viz_factory/tests/test_component_schemas.py` — structure, param coverage, semantic rules
- `libs/viz_factory/tests/test_deco2_components.py` — runtime handler tests (42 cases)

```bash
PYTHONPATH=. .venv/bin/python -m pytest libs/viz_factory/tests/ -v
```
