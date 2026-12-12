# Checklist: `.claude/knowledge/architecture_decisions.md` (ADR-013, 014, 024, 041, 083, 092, 100, 102, 103, 104)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays:** the ADR log is a record, not a rule file; nothing was edited. Its design text is carried into the spec (D-1259); the entries are marked or removed by the task that owns the ADR log.

| Element of the source | Where it went |
|---|---|
| ADR-013, ADR-014 (output_fields, identity) | superseded (spec DEC23); not moved |
| ADR-024 tiered recipe | spec 7.5 |
| ADR-041 container form, fragments flat | spec 5 and 6.1 |
| ADR-083 canonical plot model, `factory_id` removed, `_meta` retired | spec 7.7, 7.8, 12 |
| ADR-092 `id` equals the file name | spec 16 |
| ADR-100 format version 1 (and its open points 7 and 8) | spec as a whole; O1 settled by D-1274, O2 by D-0037 |
| ADR-102 join keys keep declared types, J09 to J11; self-join note | spec 11 (J09 to J12); the self-join "error" wording is stale vs D-0183: O8 |
| ADR-103 `na` required on filters, ADR-104 filter value has the column type | spec DEC29 and 11 (ST11, ST12) |
| Rule for the ADR text itself | the ADR log is not a second source: D-1259; no ADR was edited |
