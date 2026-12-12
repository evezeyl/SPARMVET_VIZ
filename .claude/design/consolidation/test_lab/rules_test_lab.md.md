# Checklist: `.claude/rules/rules_test_lab.md` (300 lines)

**Complete: yes, element by element.** Method: every heading and every numbered prohibition read, all ten sections. The file is NOT edited here: its rewrite and split (the design parts to the design page, the agent rules kept) is task CONSOL-RULES-SPLIT. Each row says "design: copied to section N" (the design part now lives in `.claude/design/spaces/TEST_LAB.md`, TL) or "agent rule: stays" (a rule an agent must follow, not design). The file is stale in sections 2, 4, 5 and parts of 1, 3, 6, 8, 10 (D-1147, D-1160, D-1163, D-1175, D-1187). `data_matching/rules_test_lab.md.md` dispositions sections 2 and 5 for the matching part.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-9 | Title, authority, status ("ACTIVE 2026-05-21", companion ADR-084, design spec) | agent rule: stays, with the pointers repointed to TL |
| 12 | Prohibition 1: no Shiny in `libs/test_lab/` or `libs/id_reconciliation/` | design: copied to TL section 3.3 (rule 1); agent rule: stays (the library name `id_reconciliation` goes with TL10) |
| 13 | Prohibition 2: a synthetic config is never loaded by `ConfigManager.load()` | design: copied to TL section 2 (the firewall); agent rule: stays; the loader name `AquaSynthesizer` becomes `test_lab.dummy` |
| 14 | Prohibition 3: no composite-key join logic from TEST_LAB, single key `on: sample_id` | replaced: single key and `sample_id` by D-1163, D-1181 (the scaffold left; no `sample_id` assumed); composite keys stay BLUEPRINT's: TL section 6.8; agent rule: stays in the form "TEST_LAB writes no join" |
| 15 | Prohibition 4: no `analysis_groups`, plot specs or analysis wrangling from the bootstrapper | design: TL section 12.4 (the scaffold moved to BLUEPRINT); the rule goes with the scaffold |
| 16 | Prohibition 5: no peer-domain import in `libs/id_reconciliation/` | goes with the library (TL section 12.3) |
| 17 | Prohibition 6: no T3-style ghost state; only named YAML files persist | design: copied to TL section 2 (stateless, with the records the user holds, D-1179, D-1180); agent rule: stays, reworded |
| 18 | Prohibition 7: no TEST_LAB UI without `test_lab_enabled: true` | design: copied to TL section 14; agent rule: stays |
| 19 | Prohibition 8: no `sys.path` in tests of the libraries | agent rule: stays |
| 23-35 | Section 1: stateless tool principle (named files only persist; results reset when a panel closes; reactive stores) | design: copied to TL section 2; the "named files only" sentence is read with D-1179, D-1180, D-1220, D-1253 (TL section 21 mark 4); "reset when a panel closes" is not true of the old code (K12) and is not a decided rule of the new screen |
| 36-39 | Section 2 intro: `libs/id_reconciliation/` boundary | replaced by D-1175, D-1187: the library retires after the successors' tests pass (TL section 12.3) |
| 40-50 | 2a allowed dependencies (`polars`, `utils`, `rapidfuzz`) | replaced: `rapidfuzz` retires with the library (D-1187); `libs/test_lab` declares `utils`, `fastexcel`, `openpyxl` (TL section 3.2) |
| 51-59 | 2b forbidden imports | design: TL section 3.3 (rules 1 and 2 for `libs/test_lab`); agent rule: stays in that form |
| 60-65 | 2c pattern helper placement in `utils.id_patterns`, shim in `pattern_detector.py` | replaced by `utils.value_variants` (TL section 3.4); `id_patterns.py` retires with TL10 (TL section 18 point 8); the shim is a retired practice (rules_legacy_management) |
| 66-80 | 2d public API names | replaced: the public names of the successors are in `data_matching.md` section 8 and TL section 3.1 |
| 81-99 | Section 3 and 3a: root key discipline of the synthetic config | design: copied to TL section 2 (the firewall) and section 8 (`dummy_data.yaml`); agent rule: stays |
| 100-111 | 3b: mandatory header comment of a generated config | design: TL section 2 (first line `# NOT a data analysis recipe. ...`); agent rule: stays; the wording follows the built record (`assistant.py:70`) |
| 112-115 | 3c: the synthesizer's own reader | design: TL section 2; agent rule: stays |
| 116-121 | 3d: named scenarios in `libs/test_lab/scenarios/`, `load_scenario()` | replaced by D-1187: `dummy_data.yaml`, a file the user holds (TL section 12.2) |
| 122-144 | Section 4, 4a: what the bootstrapper generates | design: TL section 12.4 (moved to BLUEPRINT); BLUEPRINT's document owns the scope |
| 145-152 | 4b: three known bugs, fix before integration | replaced by D-1163, D-1181, D-1188 (the scaffold left; its four defects are fixed in the move); TL section 20 (Built differs 7) |
| 153-158 | 4c: id cleaning steps injected into `tier1:` | replaced by D-1175 (ids corrected in copies, not as recipe steps) |
| 159-177 | Section 5: single-key reconciliation boundary, pairwise | replaced by D-1147, D-1160 (a set of files, one id column per file); composite keys stay BLUEPRINT's; the table of what is out of scope (composite keys, n-way, join strategy, post-join wrangling) is TL section 6.8 (the scope of one run) |
| 178-190 | Section 6: Two-Category Law for TEST_LAB; `TestLabStudio` as the coordinator | design: TL section 3.1 and 3.3; `TestLabStudio` and the handler retire with TL10 (TL section 12.4); agent rule: stays in the form of the import rules |
| 191-211 | Section 7: gate `test_lab_enabled`, flag values by app features | replaced: the flag values by D-1158, D-1185 (TL section 14); the rule that code never checks an app features name: agent rule: stays |
| 212-263 | Section 8: file layout (`id_reconciliation`, `test_lab`, tests) | replaced by TL section 3.1 |
| 264-274 | Section 9: debug and testing protocol (outputs to `tmpAI/test_lab/`, named scenario round trip, the bootstrapper must pass `ConfigManager.load()`) | agent rule: stays for the output folder; the round trip becomes the `dummy_data.yaml` test (TL section 15); the bootstrapper gate goes with the scaffold |
| 275-300 | Section 10: audit checklist (greps) | agent rule: stays, updated when the library retires; two of the greps fail on harmless files (GUIDE defect 39) |
