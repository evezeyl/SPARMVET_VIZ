# Checklist: the other files of `.claude/design/studies/testlab_2026-12/` (not `round4/design.md`)

**Complete: yes, by file.** Method: every file read by its headings and line count; the matching rows were dispositioned in `consolidation/data_matching/studies_panels_and_reviews.md.md`, `studies_scout_inventory.md.md`, `data_matching_study.md.md` and `unicode_nordic_study.md.md`; the rows those files left OPEN ("belongs to the TEST_LAB document") are closed here. All files are study evidence; their recommendations were taken or replaced by the decisions named. They are deleted only under D-1255 (the push to the fork verified first). TL = `.claude/design/spaces/TEST_LAB.md`.

| File (lines) | Element | Disposition |
|---|---|---|
| `README.md` (10) | pointer to round 4; names revision 2 | dropped: stale (round 4 is revision 3); TL replaces it |
| `BRIEF.md` (31), `BRIEF_round2.md` (25) | the panel's question, facts and options (rounds 1 and 2) | dropped: the briefs of the panels; their questions are answered by D-1147 to D-1166 |
| `00_scout_decided_state.md` (236) sections 1 to 3 | decided lines D-0946 to D-1181; rules, ADRs; what is built | where it went: TL sections 17 and 20 (re-verified against the ledger on 2026-12-12) |
| `00` sections 4, 5 | broken items B1 to B-n; open questions | replaced: answered by D-1147 to D-1196; the broken items of the old code retire with it (TL section 12) |
| `00` sections 6 to 10 | how BLUEPRINT's design touches TEST_LAB; counts; points for the panel; not found | where it went: TL section 13 (hand-over); the rest dropped (panel process) |
| `01_function_inventory.md` (203) section 1 | intended functions in the libraries and the scripts; planned but never built | where it went: TL sections 1 and 12 (every function with a successor); the scripts that do TEST_LAB jobs outside the library (`assets/scripts/`) stay scripts (TL section 11 for the recipe-id one) |
| `01` section 2 | what HOME needs from prepared data; what a user can get wrong in their own files | data_matching.md sections 1, 4, 5, 6, 10; TL section 7 |
| `01` section 3 | runs: synthetic data resamples ids, id reconciliation on a set, HOME's own read of file faults | where it went: TL section 8 (the old tool's faults named), `data_matching.md` section 3 |
| `01` sections 4, 5 | gaps no tool covers; facts | where it went: TL sections 5, 6, 7 |
| `architect.md` (58), `scientist.md` (37), `user.md` (23), `review_sonnet.md` (38) (round 1) | the first viewpoints (one core with a later companion to a recipe; silent changes of a result; what a recipe maker needs in plain words; the review's defects) | replaced by D-1147, D-1162, D-1175, D-1187 and the design: TL sections 1, 2, 4 (plain words), 6 |
| `round2/architect.md` (52), `scientist.md` (65), `user.md` (55), `review_sonnet.md` (61) | function set, ids checked on a set of files (information only), dummy data, order, questions replacing 91 to 96 | where it went: TL sections 1, 6, 8; D-1147, D-1159, D-1160 |
| `round3/data_matching_study.md` (83) | catalogue of data-matching problems, proposals, tests, questions | data_matching.md (its checklist `data_matching_study.md.md`); TL section 6 |
| `round3/review_sonnet.md` (33) | review of the matching study | answered by D-1177 to D-1181 (data_matching.md) |
| `round4/review_sonnet.md` (42) | decision compliance of round 4, tests, 7 questions | answered by D-1193 to D-1196 and D-1184 to D-1192; TL section 15 (the tests it asked for are in the table) |
| `unicode_nordic_study.md` (49) | findings on Norwegian letters through each conversion; rows for `current_limits.md`; nine test cases | data_matching.md section 9 and its checklist; TL section 18 point 7 (the tests: task NORWEGIAN-CHARS-TEST-1) |
