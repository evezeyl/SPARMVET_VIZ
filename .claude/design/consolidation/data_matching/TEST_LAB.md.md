# Checklist: `.claude/design/spaces/TEST_LAB.md` (matching parts)

**Complete for its matching part: yes; the rows that went to the TEST_LAB document are closed and name its section (task CONSOL-TEST-LAB, D-1258; the full checklist for the page is in `consolidation/test_lab/`).** Method: headings of the whole file (975 lines) listed and each section dispositioned. The ID Reconciliation design (lines 70 to 325) is the OLD pairwise design; its header says round 4 wins. The page itself is not deleted here: it holds the screens, anonymisation, synthetic data and batch parts, now carried in `.claude/design/spaces/TEST_LAB.md` (its own checklist: `consolidation/test_lab/TEST_LAB.md.md`).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-22 | Title, purpose | TEST_LAB.md sections 1 and 2 |
| 23-45 | Data reformatting, recipe scaffolding functionality | TEST_LAB.md sections 5, 6 and 12; the scaffolder to BLUEPRINT (D-1163) |
| 46-69 | Anonymisation, synthetic data functionality | TEST_LAB.md sections 8 and 9 (D-1194, D-1202 named in data_matching.md section 3) |
| 70-107 | ID Reconciliation Engine: purpose and scope | replaced by D-1147, D-1160, D-1175, D-1187; data_matching.md sections 3, 8 |
| 108-150 | Pairwise matching example | replaced by D-1160 (set check) |
| 151-165 | Certainty scoring per pair (100/95/80/0) | replaced by D-1161 (strong and weak kinds) and D-1254; data_matching.md section 2 |
| 166-212 | Id transformation format (declarative + audit) | replaced by D-1179 (id change table, record) and D-1175 (no recipe steps); data_matching.md section 3 |
| 213-238 | Side-by-side visualisation | replaced by the screens of the round 4 design; TEST_LAB.md section 4 |
| 239-248 | Progressive matching (chunked) | not carried: no ledger line names it; agent reading (PROVISIONAL): the set check reads each file once and `SIMILAR_CAP` (`cleaning.py:89`) limits the similar-spelling search |
| 249-272 | Many-to-many detection | replaced by D-1179 groups decided one by one; `libs/id_reconciliation` retires (D-1187) |
| 273-300 | Recode workflow | replaced by D-1179 (id change table); data_matching.md section 3 |
| 301-325 | Multi-file smart sequencing | replaced by D-1160 (set check on all files) |
| 326-515 | Recipe scaffolding: from id reconciliation to boilerplate, example recipe with id steps baked in | replaced by D-1175 and D-1163 (scaffolder moves to BLUEPRINT; no baked id steps); data_matching.md section 3 |
| 516-660 | Anonymisation design | TEST_LAB.md section 9 |
| 661-817 | Synthetic data design and named scenarios | TEST_LAB.md sections 8 and 12 (the named scenarios retire) |
| 818-975 | Non-goals, constraints, code modules, current state, open questions, build tasks 34-A to 34-H | 34-A, 34-B (id library, pattern helper): data_matching.md section 8 and Built differs; the rest is carried in TEST_LAB.md sections 3, 12, 16 and 19 |
