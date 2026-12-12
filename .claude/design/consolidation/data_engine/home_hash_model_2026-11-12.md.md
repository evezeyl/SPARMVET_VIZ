# Checklist: `.claude/design/home_evidence/home_hash_model_2026-11-12.md (60 lines; the brief names `.claude/design/home_hash_model.md`, which does not exist)`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes**

Historical record (its banner says so); the decided model is in DE section 7. Every section is listed.

| Element of the source (lines) | Where it went |
|---|---|
| 1-6 header, historical banner, status, Eve's question | DE section 7 (decided model); the banner and the question are history, dropped |
| 7-21 section 1 "what exists today": table of the hashes of 2026-11-12 (`data_analysis_recipe_sha256`, `data_batch_hash`, `engine_fingerprint`, `material_hash`, `tier1_key`, `tier2_key`, `session_key`, `t3_audit_steps_sha256`, `decision_hash`, plot input key) and the facts about the hashing (SHA-256, 64 hex) | Replaced by the series key (D-0025): DE section 7.1; identity hashes: 7.2; `decision_hash`: DE section 6 Built differs; `session_key`: gone (D-0716); `t3_audit_steps_sha256`: DE section 7.2; the plot input key was dropped |
| 22-30 section 2 the questions the hashes answer (node keys, identity hashes, steps hash, content hash) | DE section 7.2 ("Which hash decides what") |
| 31-38 section 3 gaps against the redesign (T1 key recipe-wide, no T3 key, no content hash, steps leg, two mechanisms, old documents) | Gaps closed by D-0025 and the build (cache version 6); the hashes `R`, `D`, `E`, `Rec` are decided by D-1276 (DE O5, settled); `c` and `A` stay not decided; the old documents: DE Built differs (hash schema page) |
| 39-51 section 4 the proposed model: where the time goes, engines, leaves `d(file)` `r(file)`, identity hashes `R`, `D`, `E`, parts `dC`, `rC`, `s2`, `s3`, `a1`, `a2`, `a3`, the series key and its properties, on demand `c`, `A`, `Rec`, `AR`, which hash decides what, two phases, invariants | DE section 7.1 (series key, properties, invariants), 7.2 (identity hashes, which hash decides what, `c`, `A`, `Rec`, `AR` not decided, `AR` decided D-0331, D-0333) |
| 52-55 section 5 decisions (1) to (5): series of parts, precise parts, data hash full content once per session, record hash, retire `decision_hash` | DE sections 7.1 and 6 (D-0025). The record hash `Rec`: decided by D-1276 (her "4. yes" of 2026-11-12), not built; O5 settled |
| 56-60 section 6 UML and documents (the four `DM-KEYS` diagrams deleted; `DM-KEYS-HOME-AUDIT`) | Belongs to the UML plan (`uml_model_plan.md`); not engine |
