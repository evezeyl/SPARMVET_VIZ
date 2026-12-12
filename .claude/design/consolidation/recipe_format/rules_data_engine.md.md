# Checklist: `.claude/rules/rules_data_engine.md`

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source** until CONSOL-DATA-ENGINE exists: sections 1 (tiers, caches, opening, trial), 2 (decorator standards, the registry mechanism), 6 and the process parts of 3 to 5. The format facts (tiers as keys, names, data contract) and the advice of section 7 are in the spec.

| Element of the source | Where it went |
|---|---|
| 1 Three tiers lifecycle, caches, keys, opening of a recipe, the trial | belongs to the data engine document (planned task CONSOL-DATA-ENGINE); the recipe-side facts (tiers are own keys, `data_engine`) are in spec 7.5 |
| 2 Wrangling decorator standards (`@register_action`, two arguments, determinism, 1:1:1 naming, ui_schema documentation) | spec 7.5.1 and 8; determinism: DEC34 |
| 3 The tiered recipe mandate (tier1 required, tier2 optional, `data_engine`, flat list rejection) | spec 7.5, 5 (containers), 12 |
| 4 Data contract (`input_fields` rich dictionary, `output_fields` removed, identity logic) | spec 7.3, 7.4, DEC23 |
| 5 Polars parity mandate, names `polars_`, `modif_`, `step_` | spec 7.5.1 (D-0036, D-0037) |
| 6 Scientific audit protocol | not the file format: development practice; belongs to the data engine document (planned task CONSOL-DATA-ENGINE) |
| 7 Precision renaming and column retention (identity columns kept through tiers 1 and 2, dropped only by the last `polars_select`; biological precision names; rename early in tier 1) | spec 13.1 (advice to the recipe maker; DEC23, DEC26) |
| Tier 2 content ("specific subsetting") | tier 2 may filter (D-0818, D-0022, D-0535, D-0541; section 21 O5, settled, agent-only); the old texts are to be corrected |
