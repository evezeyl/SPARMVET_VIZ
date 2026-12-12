# Checklist: ADR-084 and the other ADRs that name TEST_LAB in `.claude/knowledge/architecture_decisions.md`

**Complete: yes.** Method: ADR-084 read in full (lines 4009-4094 of the log); every other ADR with TEST_LAB, Test Lab or `test_lab` in its text found by a count per ADR (ADR-068 9 lines, ADR-073 7, ADR-056 6, ADR-052 2, ADR-094, ADR-092, ADR-082, ADR-099, ADR-093, ADR-076, ADR-057: one or two mentions each) and read at those lines. The ADR log is removed after its text moves (D-1259); each point is carried here. The log is not edited by this task. TL = `.claude/design/spaces/TEST_LAB.md`. `data_matching/architecture_decisions.md.md` dispositions the matching parts.

| ADR | Point | Disposition |
|---|---|---|
| ADR-084 (4009-4016) | status banner "Partly stale (2026-11-14)", status ACCEPTED, authority, extends ADR-011, ADR-016, ADR-071, ADR-074, agent rules companion | where it went: TL section 22 (the state of each point) |
| ADR-084 context | six decisions before the build | replaced by the design |
| ADR-084 point 1 | stateless toolbox; only named files persist | kept: TL section 2 (with the records of D-1179, D-1180, D-1220, D-1253) |
| ADR-084 point 2 | `libs/id_reconciliation/` as a new independent Tier 1 library | superseded by D-1175, D-1187: TL section 12.3 |
| ADR-084 point 3 | the pattern helper in `libs/utils/id_patterns.py`, shared with BLUEPRINT's Join Designer | superseded: `value_variants` (TL section 3.4); `id_patterns.py` has no importer in `blueprint_arch` or `app` (TL section 18 point 8) |
| ADR-084 point 4 | the synthetic config is an archive record, not a recipe; mandatory header; never loaded by `ConfigManager` | kept: TL section 2 and section 8 |
| ADR-084 point 5 | single-key reconciliation; composite keys in BLUEPRINT; a boilerplate stub handed off | replaced by D-1147, D-1160 (a set); kept as the scope of one run: TL section 6.8 (composite keys, join strategy and post-join wrangling are BLUEPRINT's; the n-way line replaced by the set check) |
| ADR-084 point 6 | boilerplate scope: structure and verified keys; ID cleaning baked into `tier1:` | replaced by D-1175 and D-1163: TL sections 12.1, 12.4, 13 |
| ADR-084 consequences | the library, `id_patterns.py`, the bootstrapper's three bugs, AquaSynthesizer upgrade, UI gated by `test_lab_enabled`, `UX-DEVINSP-1` superseded | replaced by TL sections 12 and 16; the gate: TL section 14 |
| ADR-084 "implementation decisions locked 2026-05-22" | `rapidfuzz` token-set; no reuse caching; `reconciler.py` migration | `rapidfuzz`: replaced by D-1187 and `difflib` (TL section 6.7); no reuse caching: replaced by D-1180, D-1220 (reuse asked, on a given record); `reconciler.py`: migrated, done |
| ADR-068 (2128) | the library `libs/test_lab/` absorbs `generator_utils` (four modules); `dev_studio` renamed `test_lab_studio` | carried: TL section 3.5 (the library `libs/test_lab/`, the four absorbed modules and where each goes in section 12, the rename to `TestLabStudio`, which retires with TL9) |
| ADR-056 (1747) | view title banner; "Developer Studio" renamed "Test Lab"; the right sidebar of Gallery and Test Lab deferred | carried: TL section 3.5 (the name "Test Lab", the banner pattern, the right panel); the right sidebar of TEST_LAB: TL section 4.1; sidebar texts: `app/testlab/words.py` (TL9) |
| ADR-052 (1479), point 52-6 | the nav pill renamed "Test Lab", same gate flag | carried: TL sections 3.5 and 14 |
| ADR-073 (2385) | the sidebar slot registry, per workspace `test_lab` entry | HOME's/the registry's document; TL section 4.1 uses its three-panel frame |
| ADR-082 (3858, 3918) | the pattern helper: "reuse the TEST_LAB component if feasible, not MVP-blocking"; "each space keeps its own implementation until a clear duplication emerges" | replaced by D-1161 (one shared function, `value_variants`, in `libs/utils`: TL section 3.4); the BLUEPRINT part belongs to the BLUEPRINT document |
| ADR-076 (3005) | the helper's schema summary "reuses extraction logic from `AquaSynthesizer`" | belongs to the BLUEPRINT document; the class retires (TL section 12.2); the reuse is not TEST_LAB's (no helper in TEST_LAB, D-1189 (g)) |
| ADR-092 (4524, 4532) | `test_lab_enabled` controls the Test Lab; the `id:` key marks the root of a recipe (`rules_test_lab.md` section 3a) | TL section 14; the id rule: recipe-format document and TL section 11 (the reference to `rules_test_lab.md` 3a is stale: 3a is the synthetic config) |
| ADR-093 (4579) | "module independence": no handoff between spaces | carried: TL section 13 |
| ADR-094 (4623-4624) | HOME's "no recipe yet" message names Blueprint and Test Lab, whichever this deployment enables | belongs to the HOME document; after TL10 the hint points to BLUEPRINT for a recipe from files (TL section 12.4) |
| ADR-099 (5153) point 16 | development rules: wrong recipes are corrected, no shim | agent rule (repository rules); TL section 12.3 (the `pattern_detector.py` shim retires) |
| ADR-057 (1778) | Gallery sidebar refactor, mentions Home, Blueprint and Test Lab sidebars | belongs to the GALLERY document |
