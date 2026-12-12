# Checklist: `.claude/design/adr_100_recipe_format_1_draft.md` (214 lines)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: yes**

| Element of the source | Where it went |
|---|---|
| The ADR text (format 1 decisions) | the spec (section 2.1); the ADR log is not a second source (D-1259) |
| Discrepancies D1 to D6 (D2: `columns` vs `column`) | D-1274 (section 21 O1, settled); D1, D3 to D6 are build-state items of 2026-11-14 (history); not re-checked |
| Per-item build table (built or not, file:line, 2026-11-14) | dropped: a state of 2026-11-14; the current build state is in the code and in the "Built" tags of the spec with evidence read on 2026-12-12 |
| ADR-090 rewording (determinism a required parameter) | spec section 2.1 DEC34 |
| ADR-013 and ADR-014 superseded | spec DEC23 (`final_contract` and `output_fields` removed) |
| Open items: point 7 `derive_categories`, point 8 `column` vs `columns` | D-0037 and D-1274 (section 21 O2 and O1, settled) |
