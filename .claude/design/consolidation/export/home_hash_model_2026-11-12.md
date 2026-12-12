# Checklist: .claude/design/home_evidence/home_hash_model_2026-11-12.md (read in full; HISTORICAL; export elements; the key definitions belong to the data-engine document)

**Complete: yes** for the export elements. The key and hash definitions (series key, parts, 128 bits, the two phases, invariants, T1 per table) are NOT about the export format: they belong to the data-engine / keys document, which must receive them before this file is removed (named here so that it is not forgotten).

| Element of the source | Where it went |
|---|---|
| Section 1 table of what exists (`data_analysis_recipe_sha256`, `data_batch_hash`, `engine_fingerprint` with git commit, image ref and `uv.lock` hash, `tier1_key`, `tier2_key`, `session_key`, `t3_audit_steps_sha256`, `decision_hash`, the plot input key) and where each is stored or exported | section 6 (run-file table, the engine leg); `session_key` and `decision_hash` are gone (D-0345; the session has a stable id: sessions document) |
| Section 2: the questions the hashes answer; "recomputation is decided by node keys only; the whole-recipe hashes never decide it" | section 6 ("What each hash answers") |
| Section 3: gaps (T1 key recipe-wide, no T3 key, no content hash, the steps leg old, two mechanisms) | not about the format: data-engine document (the T3 key and the tier keys are built, section 6) |
| Section 4: whole-recipe hashes `D`, `R`, `E`; parts `dC`, `rC`, `s2`, `s3`, `a1`, `a2`, `a3`; the series key; on demand `c`, `A`, `Rec`, `AR`; which hash decides what; what an import verifies; "checkable with `sha256sum`" | section 6; the part and series definitions: data-engine document |
| Section 4: invariants (property tests) | not about the format: data-engine document and tests |
| Section 5 decisions (1) to (5): series of labelled parts, precise parts from the recipe graph, the full data hash once per session, the record hash `Rec`, retire `decision_hash` | (1)(2)(3): data-engine document; (4) `Rec` in section 6 as target only (D-0643 asks that it is shown as not decided); (5) retired: section 6 |
| Section 6 UML and documents amended (diagrams deleted, replaced by `DM-KEYS-HOME-AUDIT`) | not about the format: the UML plan |
