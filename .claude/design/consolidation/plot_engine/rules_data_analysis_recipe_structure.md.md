# Checklist: `.claude/rules/rules_data_analysis_recipe_structure.md`, section 10 (behaviour parts) and the plot-related lines of sections 8 and 6

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). Source left unchanged (D-1258). The format side of this file was consolidated into `recipe_format_spec.md` (see `consolidation/recipe_format/`).

**Complete: yes (plot-engine parts).** Section 10 lines: 10a, 10b, 10c and the built-in palette table. Sections 8 and 6 only where they say how a plot is drawn.

| Element of the source | Where it went |
|---|---|
| 10 intro: `plot_defaults` is tier L2 of the five-tier cascade (L5 > L4 > L3 > L2 > L1) | PE 3.1 and 5.1 |
| 10a allowed keys (`palette`, `theme`, `layers`, `random_state`) and the removed keys (D-0220, D-0242); unknown key PD01, removed key PD02 | The key list: spec 7.8 (PE points to it). The behaviour and the removal: PE 5.1 |
| 10b `palette` key: deployment or matplotlib name; resolved by the cascade; skipped when the mapping has no fill/colour or a scale layer exists; resolution order | PE 5.1 and 5.2 |
| 10c `theme` key: registered theme component; a plot's `theme` overrides (L4 over L2); with no theme a plot is drawn with plotnine's own default (D-0258) | PE 5.1, 6.2 and 3.1 |
| Built-in palettes table (`sparmvet_brand` colours); deployment palettes in `config/palettes.yaml`; agents must not assume a name exists | PE 5.2 (the colours themselves stay in `config/palettes.yaml` and the CSS rule file) |
| Section 8 plot spec file structure: `ui_label`, `target_dataset`, `mapping`, `theme`, `layers` (geom first), `labs` | Format side: spec 7.7. Behaviour (layers append-dedupe, the first geom): PE 3.2. The DEPRECATED `factory_id` banner: PE 3.3 (it raises; tombstone) |
| Section 8 "`position`, `labels`, `color/fill` scales as flat keys are not supported; they are named layers" | PE 3.3 (flat aesthetic and flat keys refused) |
| Section 8 visible labels: `ui_label`, figure text only in `labs` (D-0253) | PE 1 (rule row); the key is in spec 7.7 |
| Section 6 biological typing: a numeric used as category is cast in the tables to get a discrete scale | Belongs to `data_engine.md` (steps) and the user book; not a plot-engine rule. Dropped here |
