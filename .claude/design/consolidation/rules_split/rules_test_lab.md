# Checklist: `.claude/rules/rules_test_lab.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (300 lines, 15,417 bytes) was read in full with the earlier checklist `consolidation/test_lab/rules_test_lab.md.md` (which gives, per element, "design: copied to TEST_LAB.md section N" or "replaced by D-nnnn"). After: 10,187 bytes. Most of the removed text is the old design of the old libraries (`id_reconciliation`, bootstrapper, named scenarios); decisions D-1163, D-1175, D-1187 replaced it, so by `rules_legacy_management.md` section 2b the old wording went to the archive `.claude/outdated/rules/rules_test_lab_old_design_2026-12-12.md` (first line says what replaced it), and the rule file keeps a pointer to the live page. The code of those parts still exists until their retirement is built, so the eight prohibitions, the stateless principle, the forbidden imports, the firewall of the synthetic config, the Two-Category Law, the gate rule, the test protocol and the audit greps stay unchanged.

| Old lines | Element | Class | Where it is now |
|---|---|---|---|
| 1-19 | Header, prohibitions 1 to 8 | A | stays, byte for byte |
| 23-32 | Section 1, stateless tool principle | A | stays (the page: section 2) |
| 36-39, 51-58 | Section 2 intro, 2b forbidden imports | A | stays |
| 40-50 | 2a allowed dependencies | B (replaced) | pointer to TEST_LAB.md 3.2; old wording archived |
| 60-78 | 2c pattern helper placement, 2d public API | B (replaced) | pointer to TEST_LAB.md 3.4, data_matching.md 8; archived |
| 81-115 | Section 3, 3a to 3c firewall | A | stays |
| 116-119 | 3d named scenarios | B (replaced by `dummy_data.yaml`, D-1187) | pointer to TEST_LAB.md 12.2; archived |
| 122-124 | Section 4 heading, "boilerplate only" | A | stays |
| 125-156 | 4a table, 4b known bugs, 4c id cleaning injection | B (the scaffold moves to BLUEPRINT, D-1163) | pointer to TEST_LAB.md 12.4 and BLUEPRINT.md 14.2; archived (the table of generated elements and the three bugs are in the archive only) |
| 159-162, 174 | Section 5, one key column per run; composite keys are a scope violation | A | stays |
| 163-173 | What TEST_LAB handles and does not (table) | B | pointer to TEST_LAB.md 6.8; archived |
| 178-189 | Section 6, Two-Category Law | A | stays |
| 191-194, 197-204 | Section 7, the gate rule and its code | A | stays |
| 195 | Flag values per app features file | B | pointer to `rules_app_features_flags.md` and TEST_LAB.md 14 (D-1158, D-1185); archived |
| 212-263 | Section 8, file layout | B (replaced) | pointer to TEST_LAB.md 3.1, 3.2; archived |
| 264-300 | Sections 9 and 10, debug protocol, audit greps | A | stays |

Not changed, reported: the prohibitions and the greps still name `libs/id_reconciliation`, `AquaSynthesizer` and `scenarios/` (they update when the retirement is built); two of the greps fail on harmless files (GUIDE defect 39, from the earlier checklist).


Correction after the review (2026-12-12): sections 2a, 2c, 2d, 3d and 4 (4a to 4c) are live again in the rules file with the mark "until D-1187's retirement is built (TL10)", because the code still exists; only sections 5 (table), 7 (flag values) and 8 (file layout) stay archived. Section 9's named-scenario round trip is required for the live code until TL10 (source: `libs/test_lab/tests/test_synthesizer.py:165-181`), then replaced by the `dummy_data.yaml` round trip (TEST_LAB.md section 15). The table rows above that say 'replaced, archived' for 2a, 2c, 2d, 3d, 4 are superseded by this line.
