# Checklist: `.claude/design/plot_config_cascade.md` (section 7 and the format parts)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: for its format part.**

**Stays in the source** until CONSOL-PLOT-ENGINE exists: the five-tier cascade (sections 1 to 6), the resolver, the render path (section 8), the optimisation layer, the L5 override schema.

| Element of the source | Where it went |
|---|---|
| 7 `plot_defaults` schema: key list `palette`, `theme`, `layers`, `random_state` and their types (string, string, list, integer) | spec 7.8 table "The values of `plot_defaults`" |
| 7a "initial set, extend by ADR amendment" | settled by D-1259, D-1260 (spec section 21, Settled O3); the source line 223 is stale |
| 7a removed keys `default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation` (D-0220, D-0242), PD02 | spec 7.8 and section 11 (PD02) |
| 7a "unknown keys emit a PipelineError warning" | superseded: an unknown key is an error, PD01 (D-0033); spec 7.8 |
| 7b per-plot override: the plot entry accepts `palette` and `theme` | spec 7.8 (plot level wins over `plot_defaults`) |
| Cascade tiers L1 to L5, winner-takes-all, layers append and deduplicate | belongs to the plot engine document (planned task CONSOL-PLOT-ENGINE) |
| L5 `aesthetic_override` schema, `plot_scope` | belongs to CONSOL-PLOT-ENGINE (authoring removed in HOME, D-0665) |
