# Checklist: `.claude/rules/rules_viz_factory.md` (what HOME shows)

**Complete: yes, for HOME.** Method: the whole file (149 lines, 14 headings at lines 9, 13, 21, 38, 44, 52, 66, 71, 75, 82, 89, 97, 112, 139) read. It is a RULE file of the plot engine and STAYS; HOME.md keeps only what the HOME user sees. Everything else belongs to the plot engine document (to be written; this rule file is its source today).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-12 | Front matter, parity mandate (ADR-036) | belongs to plot engine document |
| 13-36 | Section 1a: names of plot components (`plotnine_`, `modif_`, `step_`; DECIDED, not built) | belongs to plot engine document; the recipe keys: `recipe_format_spec.md` |
| 38-42 | Section 2: law of aesthetics, typo defense, prefixed names | belongs to plot engine document |
| 44-50 | Section 3: 1:1:1 evidence loop | belongs to plot engine document (testing) |
| 52-64 | Section 4: predicate pushdown; HOME passes no exploration filter to a plot (D-0327); op list; auto axis label rule; default titles (branch, not merged) | HOME.md section 5 ("an exploration filter never changes a plot"); the pushdown, the axis-text adjustment and default titles belong to plot engine document; HOME.md section 25 keeps "Auto-label rules need a spec" |
| 66-69 | Section 5: theme sovereignty | belongs to plot engine document |
| 71-95 | Section 6: palette injection (registry, recipe keys, scale rules) | belongs to plot engine document; HOME.md section 25 (palette override in HOME deferred) |
| 97-110 | Section 7: plot configuration cascade L1 to L5 | belongs to plot engine document |
| 110 | L5 `aesthetic_override` authoring removed in HOME (FLOW-3, D-0665); `t3_plot_overrides` keeps the Reshuffle pin | HOME.md section 14 |
| 111-137 | Cascade constraints, engines (D-0238 to D-0240) | belongs to plot engine document |
| 139-149 | Section 8: reproducibility and the seed (ADR-090): default seed, layer seed, numpy generator, a seed is a number (D-0056), a fixed seed holds (D-0052) | HOME.md section 1 (same in, same out) and section 14 (Reshuffle hidden when the recipe fixes the seed); the seed mechanics belong to plot engine document |
| 147 | Reshuffle offered only in Audit mode (D-0341); how a reshuffle is written as an audit step is not decided | HOME.md sections 5, 14 (D-0341); the open part is stated in the rule file, line 147, and not repeated as an open point here because D-0341 itself records it as not decided |
| 148 | A new random component must be seeded and tested | belongs to plot engine document |
