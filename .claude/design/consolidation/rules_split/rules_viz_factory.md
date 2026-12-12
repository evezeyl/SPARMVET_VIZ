# Checklist: `.claude/rules/rules_viz_factory.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (149 lines) was read in full. `.claude/design/plot_config_cascade.md` holds the plot engine; the earlier checklist `consolidation/plot_engine/rules_viz_factory.md.md` maps each section to its page section. Kept as rules for agents (unchanged): section 1a (naming laws of components, DECIDED, not built), section 2 (law of aesthetics), section 3 (evidence loop), the operator list and the duty to document a new operator (section 4), the rule that the library never reads `config/palettes.yaml` (section 6), the rule that the optimisation layer L3 never changes mapping, layers, geoms, filters or palette (section 7), and section 8 (reproducibility and seeds). Moved: the pushdown description, the auto axis label rule and default titles (section 4), theme sovereignty (section 5), palette injection (section 6) and the cascade (section 7). Section 1: the citation of ADR-036 was wrong (ADR-106); the "MUST maintain 1:1 parity" rule is replaced by ADR-106 V9 (plot_config_cascade.md section 2.4); its Maintenance and Verification bullets stay. Names carried to the appendix of plot_config_cascade.md.

| Lines | Starts with | Class | Destination | Where / why |
|---|---|---|---|---|
| 1-12 | --- | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 13-17 | 1. The Artist Parity Mandate (ADR-036) | C | .claude/design/plot_config_cascade.md | plot_config_cascade.md section 2.4 (parity; ADR-106 replaced the mandate; wrong ADR-036 citation fixed) |
| 18-53 | - Maintenance: Upon Plotnine library updates, the agent MUST perform an integrit | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 54-55 | VizFactory.render() accepts a filters key in the plot config dict. This is the T | B | .claude/design/plot_config_cascade.md | Design (the predicate pushdown interface, ADR-024): `.claude/design/plot_config_cascade.md` section 7.2; HOME passes no exploration filter to a plot (D-0327).  |
| 56-62 | Authoritative op list: eq, ne, gt, ge, lt, le, in, not_in, between. | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 63-65 | Auto axis label rule: compute_optimisation_layer (libs/viz_factory/src/viz_facto | B | .claude/design/plot_config_cascade.md | Design (the auto axis label rule of `compute_optimisation_layer`, default titles): `.claude/design/plot_config_cascade.md` sections 6.1 and 6.3.  |
| 66-79 | 5. Theme Sovereignty | C | .claude/design/plot_config_cascade.md | plot_config_cascade.md sections 5.1, 5.2, 6.2 (themes, palettes) |
| 80-80 | - Never reads config/palettes.yaml directly — library must remain file-system-in | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 81-111 | 6b. Data analysis recipe keys | B | .claude/design/plot_config_cascade.md |  |
| 112-128 | 7. Plot Configuration Cascade (designed 2026-05-10, VIZFAC-PLOT-CASCADE-1) | C | .claude/design/plot_config_cascade.md | plot_config_cascade.md section 3 (cascade); the rule "L3 MUST NOT change mapping, layers, geom, filters or palette" stays |
| 129-129 | - L3 (optimisation) is purely visual/aesthetic — MUST NOT change mapping, layers | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 130-138 | - L5 aesthetic_override has a fixed schema (design §6): fill_color ⊕ fill_palett | B | .claude/design/plot_config_cascade.md |  |
| 139-150 | 8. Reproducibility and the random seed (ADR-090) | A | rules file | stays in the rules file |
