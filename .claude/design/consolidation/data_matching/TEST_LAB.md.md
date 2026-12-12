# Checklist: `.claude/design/spaces/TEST_LAB.md` (matching parts)

**Complete for its matching part: yes; the rows that go to the TEST_LAB document stay OPEN until it exists (D-1258).** Method: headings of the whole file (975 lines) listed and each section dispositioned. The ID Reconciliation design (lines 70 to 325) is the OLD pairwise design; its header says round 4 wins. The page itself is not deleted here: it holds the screens, anonymisation, synthetic data and batch parts for the TEST_LAB document (CONSOL-TEST-LAB).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-22 | Title, purpose | belongs to the TEST_LAB document |
| 23-45 | Data reformatting, recipe scaffolding functionality | belongs to the TEST_LAB document; the scaffolder to BLUEPRINT (D-1163) |
| 46-69 | Anonymisation, synthetic data functionality | belongs to the TEST_LAB document (D-1194, D-1202 named in data_matching.md section 3) |
| 70-107 | ID Reconciliation Engine: purpose and scope | replaced by D-1147, D-1160, D-1175, D-1187; data_matching.md sections 3, 8 |
| 108-150 | Pairwise matching example | replaced by D-1160 (set check) |
| 151-165 | Certainty scoring per pair (100/95/80/0) | replaced by D-1161 (strong and weak kinds) and D-1254; data_matching.md section 2 |
| 166-212 | Id transformation format (declarative + audit) | replaced by D-1179 (id change table, record) and D-1175 (no recipe steps); data_matching.md section 3 |
| 213-238 | Side-by-side visualisation | replaced by the screens of the round 4 design; TEST_LAB document |
| 239-248 | Progressive matching (chunked) | not carried: no ledger line names it; agent reading (PROVISIONAL): the set check reads each file once and `SIMILAR_CAP` (`cleaning.py:89`) limits the similar-spelling search |
| 249-272 | Many-to-many detection | replaced by D-1179 groups decided one by one; `libs/id_reconciliation` retires (D-1187) |
| 273-300 | Recode workflow | replaced by D-1179 (id change table); data_matching.md section 3 |
| 301-325 | Multi-file smart sequencing | replaced by D-1160 (set check on all files) |
| 326-515 | Recipe scaffolding: from id reconciliation to boilerplate, example recipe with id steps baked in | replaced by D-1175 and D-1163 (scaffolder moves to BLUEPRINT; no baked id steps); data_matching.md section 3 |
| 516-660 | Anonymisation design | belongs to the TEST_LAB document |
| 661-817 | Synthetic data design and named scenarios | belongs to the TEST_LAB document |
| 818-975 | Non-goals, constraints, code modules, current state, open questions, build tasks 34-A to 34-H | 34-A, 34-B (id library, pattern helper): data_matching.md section 8 and Built differs; the rest belongs to the TEST_LAB document |
