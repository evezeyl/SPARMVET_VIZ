# Checklist: `.claude/rules/rules_viz_factory.md`

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source** until CONSOL-PLOT-ENGINE exists: sections 1 (parity), 2, 4 (predicate pushdown), 5, 6 (palette injection as a process), 7 (cascade), 8 (seed in the engine). The format values of `plot_defaults`, the palette value rules and the seed refusal are in the spec (7.8).

| Element of the source | Where it went |
|---|---|
| 1 and 1a Names of the plot components (`plotnine_`, `modif_`, `step_`, full parity, both spellings, shortcuts deleted, values stay plotnine names) | spec 1 and 7.5.1 (the same logic as the Polars actions; D-0091, D-0210 to D-0214); the registered list belongs to the plot engine document (planned task CONSOL-PLOT-ENGINE) |
| 2 Law of aesthetics (typo defence, prefixed names) | spec 8 (PS04), plot engine document (planned task CONSOL-PLOT-ENGINE) for rendering |
| 4 predicate pushdown ops, 7 plot configuration cascade | belong to the plot engine document (planned task CONSOL-PLOT-ENGINE); the format key types of `plot_defaults` are in spec 7.8 |
| 8 reproducibility seed (`random_state` a whole number; null and `random` refused; a seed fixed in the recipe holds) | the rule and the refusal: spec 7.8 (seed rule) and section 11 (PS04, PD01; D-0056, D-0052); the engine side (`_seed_random_components`, the Reshuffle) belongs to CONSOL-PLOT-ENGINE |
| 6a to 6c Palette injection: construction, `palette` key, resolution order, scale injection rules, guards | the value rules, the resolution order and the guards: spec 7.8 ("The values of `plot_defaults`"); the injection mechanism (`_apply_palette`, the registry hand-in) belongs to the plot engine document (planned task CONSOL-PLOT-ENGINE) |
