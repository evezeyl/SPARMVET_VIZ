Replaced on 2026-12-25 by section 3.2 of `.claude/design/plot_config_cascade.md` (D-1867, D-1868, D-1875): the layers follow plotnine between the tiers too, and two settings of one thing are warned about.

### 3.2 The `layers:` list: what accumulates and what replaces

Layers of all tiers are appended in the order L1, L2, L3, L4, L5; `_dedupe_layers` (`plot_config_resolver.py`, key `_layer_dedup_key`) then decides what stays, and every layer that stays is applied in that order. Between tiers, the highest tier that writes a key wins over the lower ones. Inside ONE tier (one list of a recipe) a later layer replaces an earlier one only for a complete theme, a coord, a facet and a scale of one aesthetic (`_replaces_within_a_tier`; plotnine keeps one of each); every other layer accumulates in the written order and plotnine combines it, so nothing written is dropped:

| Layer | Key | Between tiers | Inside one list |
|---|---|---|---|
| family `geom`, `stat` | none | all stay | all stay |
| partial theme (a setting such as `step_theme_legend_position`) | none | all stay | all stay |
| complete theme (`modif_theme_bw`, `plotnine_theme_void`, ...) | ("theme") | higher tier wins (D-0244) | the later one |
| family `coord` | ("coord") | higher tier wins | the later one |
| family `facet` | ("facet"); the settings `step_facet_scales`, `step_facet_space`, `step_facet_margins`, `step_facet_labeller` have their own key | higher tier wins | the later one (a setting: all stay) |
| family `scale` | one per aesthetic | higher tier wins | the later one |
| `modif_element_text`, `modif_element_blank` | per target, shared by the two | higher tier wins | all stay: a later blank removes an earlier text of the target, a later text comes back after a blank |
| anything else (`labs`, `annotate`, guides, positions, ...) | its exact name | higher tier wins | all stay |

plotnine keeps one guide per aesthetic, so the guide components keep what was written: a setting of one layer (`title`, `reverse`, `ncol`, ...) is added to the guide of the earlier layers, whatever their order; a later value of the same setting wins, and a setting the resulting guide does not have (`nrow` on a colour bar) is refused (`guides/core.py`, `_set_guide`). The kinds a `plotnine_guides` layer names (legend, colorbar) are applied as a `modif_guides` layer at the same place, so the settings written before stay; its `none` and `false` entries hide as plotnine does. On a scale, `guide: none` hides the legend of that scale and a `direction` written as text is read as the number (`registry._scale_values`, one place for every scale); a position scale (x, y) has no legend, so its `guide` is neither offered nor accepted.

A complete theme is moved before the first partial one, so a partial setting is never lost. Rule A (D-0244): a plot that writes its own complete theme loses the font and legend settings of a default theme; the docs and BLUEPRINT tell the author, the checker gives a one-line note when a complete plot theme replaces a default that has settings (not silent), and a copy-and-edit custom theme template is part of the design (D-0244, D-0256; the template page is not verified as built).

Built differs: none found for these rules; `libs/viz_factory/tests/test_plot_config_resolver.py` pins them (the truth table: a tier and its winner for each theme, axis-text, palette and dedup case).

