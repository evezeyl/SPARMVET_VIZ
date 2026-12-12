# Checklist: `docs/appendix/data_analysis_recipe_structure.yaml` (145 lines)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source** (the user-facing appendix). Stale: plot id "GLOBALLY UNIQUE" (fixed by the task `plot-id-per-recipe`) and group id snake_case (spec section 21 O11, settled by D-1279: letters allowed in every id).

| Element of the source | Where it went |
|---|---|
| Directory layout and `!include` conventions | spec 6.1 |
| Example of each element | the spec section 1 example and the element tables 7.x; the appendix remains the user-facing reference |
| "plot_id GLOBALLY UNIQUE across all recipes" | stale vs D-0771 and D-1168: O7 |
| plot_defaults block and `palette_registry` ("authoritative schema in rules ...") | spec 7.8 ("The values of `plot_defaults`"); "extend by ADR amendment" settled by D-1259, D-1260 |
| Reserved YAML words as keys (`on`, `yes`, `no`, `true`, `false`) | spec 7.5 (the quote rule) |
| `group_id` snake_case, no spaces | stale; D-1279 allows letters in every id, spec section 21 O11 (settled) |
