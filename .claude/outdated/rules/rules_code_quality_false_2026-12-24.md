> Replaced on 2026-12-24 in `.claude/rules/rules_code_quality.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

# output_fields may be absent if the schema uses identity passthrough (ADR-014)
for schema_id, schema in schemas.items():
    fields.update(schema.get("input_fields", schema.get("output_fields", {})).keys())
