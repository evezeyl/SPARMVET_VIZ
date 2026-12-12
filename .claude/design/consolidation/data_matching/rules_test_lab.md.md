# Checklist: `.claude/rules/rules_test_lab.md` (sections 2 and 5, and the matching parts of the rest)

**Complete for its matching part: yes; the rows that went to the TEST_LAB document are closed and name its section (task CONSOL-TEST-LAB, D-1258; the element map of the rule file is in `consolidation/test_lab/rules_test_lab.md.md`).** Method: headings of the whole file (296 lines) read; sections 2 and 5 read in full. The rule file stays; its matching sections are stale (record work, TL-D).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-22 | Prohibitions 1 to 8 | no matching element except: no peer-domain import in `libs/id_reconciliation/` (5) goes with the library when it retires; data_matching.md section 8 |
| 23-35 | Section 1: stateless tool principle | kept (ADR-084 section 1); data_matching.md section 8 |
| 36-80 | Section 2: library boundary of `libs/id_reconciliation/`; 2c pattern helpers in `utils.id_patterns`; 2d public API | repoint to data_matching.md section 8 and D-1175, D-1187 (the library retires after successors' tests pass); data_matching.md section 8; 2c stale (no BLUEPRINT importer) in Built differs |
| 81-121 | Section 3: synthetic config firewall | TEST_LAB.md section 2 (the firewall of records) and section 12 (the synthetic config retires) |
| 122-158 | Section 4: bootstrapper output scope | moves to BLUEPRINT (D-1163) |
| 159-177 | Section 5: single-key reconciliation boundary | pairwise part repointed to D-1147, D-1160; single-key and composite-key part is agent-only and settled by D-1163, D-1181, D-0702, D-1169 (data_matching.md section 8) |
| 178-211 | Sections 6 and 7: Two-Category Law, gate flag | TEST_LAB.md sections 3 and 14 (D-1185 gating) |
| 212-296 | Sections 8 to 10: file layout, testing protocol, audit checklist | file layout names `libs/id_reconciliation` (retires, TL10); the rest is carried in TEST_LAB.md sections 3 and 15 |
