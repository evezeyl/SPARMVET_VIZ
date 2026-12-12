# Checklist: docs/foundations/reproducibility_hash_schema.qmd (read in full; user documentation; stays; export elements)

**Complete: yes** for the export elements. The page stays and must follow the data-engine document (keys) and this page (export).

| Element of the source | Where it went |
|---|---|
| Three hashes (stage keys, recipe file-set hash, data batch hash): definitions | section 6 (run-file table); the key definitions: data-engine document |
| Cache chain (ADR-089), what goes into each key, the fail-safe rule, detecting changes, developing in Tier 2 | not about the export format: data-engine document |
| "The session and the hashes": a session is a register with a stable id, not a key of hashes | not about export: sessions document |
| "Where Hashes Appear in Exports": README, QMD provenance table, PNG/SVG metadata (`sparmvet:tier1_key`, `tier2_key`, `tier3_key`); the export records the keys it used and refuses when the keys of the view differ from now | section 6 (paragraph "Where the hashes appear"), section 5 (picture metadata), section 9 (key check) |
| "How to verify independently": the commands for the recipe hash, the data batch hash and the Parquet key | section 6 (the rule in words); the commands stay in the page (user documentation) |
| Consequences: whitespace changes the file-set hash; the stage keys use resolved content; the data batch hash covers bytes only | section 6 |
