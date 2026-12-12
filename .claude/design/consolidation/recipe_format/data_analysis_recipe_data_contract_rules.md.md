# Checklist: `.claude/knowledge/data_analysis_recipe_data_contract_rules.md` (527 lines)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source:** section 7 (ctx_map, navigator) until `spaces/BLUEPRINT.md`; the historical parts are archived by their owner. The format facts are in the spec.

| Element of the source | Where it went |
|---|---|
| `input_fields` and `output_fields` / `final_contract` inheritance | historical: `output_fields` and `final_contract` are removed (DEC23); `input_fields` in spec 7.4 |
| Section 12 base ingredient first | spec 7.6 (the first ingredient is the base) and 7.3 (J16) |
| Section 13 join-key cast to String | stale: removed by D-0044 (ADR-102: join keys keep their declared types); J09 to J11 in spec 11 stand |
| Section 7 ctx_map, navigator | belong to `spaces/BLUEPRINT.md` |
| Type rules, entity key, labels | spec 7.4 |
