# Checklist: `.claude/design/lab_revision/` (14 files and the folder `prior_work`; 2507 lines in the 14 files)

**Complete: yes, by file and by numbered element.** Method: the headings of every file read; `GUIDE.md` sections 1 to 8 read (its defect table in section 5 and the parked items in section 7 row by row); the other files by section. The folder is the review TESTLAB-REVIEW-1 (D-0396, 2026-11-21): history that round 4 and the decisions D-1147 to D-1196 replaced. It decided nothing. Nothing is deleted here (D-1258, D-1255). TL = `.claude/design/spaces/TEST_LAB.md`.

## Files

| File | Element | Disposition |
|---|---|---|
| `ORDER.md` | her order of 2026-11-20 (a set of utilities for the user: testing from synthetic data, preparing data files in the correct format; low priority; the folder `lab_revision`) | where it went: TL section 1 (the purpose, D-1147, D-1162 say it in decided words) |
| `SUBTASKS.md` | the subtasks of the review (done, parked) | dropped: process record of a finished review |
| `01_sources.md` | the sources on the Test Lab: design files, ADRs, rules, ledger lines, tasks, docs, UML, code, prior work | replaced: this checklist set and TL section 22 list the sources again at the date of consolidation |
| `02_planned_vs_existing.md` A to J | what was planned against what existed (mounting, scaffold, ID reconciliation, synthetic data, anonymisation, reformatting, the screen and help, library boundaries, hand-offs, flags) | replaced by the built state of TL sections 16 and 20 (the code of 2026-11-21 is not the code of 2026-12-12) |
| `02` K1 to K18 (contradictions) | join in the scaffold; what the Test Lab writes into tier 1; six tools wired; known bugs; entity key; pattern sharing; the shim; boilerplate gate; injected actions; where anonymisation and the key live; scenario loader name; panel reset; one task in two states; which ADR made `libs/test_lab`; install; library imports; the transformation file; who it is for | K1, K2, K5, K9: replaced by D-1163, D-1175, D-1181 (scaffold to BLUEPRINT; ids in copies). K3: replaced (TL section 1). K4, K7: the bootstrapper moves (D-1163); the shim retires with TL10 (task TL10-ID-PATTERNS-RETIRE). K6: no importer exists (TL section 18 point 8). K8, K11, K17: gone with the old code. K10: D-0632 (anonymisation before the data enters the app). K12: stateless rule kept; TL section 2. K13: not TEST_LAB's; the task state is a records matter (`tasks.md`). K14: ADR-068 made `libs/test_lab`; TL section 22. K15: the library retires (TL section 12.3). K16: `utils` declared (D-1182, `libs/test_lab/pyproject.toml:15`). K18: D-1158 |
| `02` L, M | the review of 2026-11-18 point by point; open choices | replaced: the 2026-11-18 exploration has its own checklist; the open choices are answered by D-1147 to D-1196 |
| `03` 1.1 to 1.12 | parked items: order of work, the review's fixes, three ID cleaning defects (strict xfail), silent `sample_id`, a recipe with no plot, the shim, formula evaluation, packaging, parts never built, the three ideas, her two examples, others | 1.1: replaced by D-1166 (both go ahead). 1.2: replaced by the design. 1.3: the three xfail tests retire with the old library (TL section 12.1). 1.4: D-1181 (no `sample_id`); slice BP-S12d. 1.5: BLUEPRINT's build profile (D-1163); BLUEPRINT document. 1.6: TL10. 1.7: formula evaluation goes with `generate_transformation` (TL section 12.1); FORMULA-SAFETY-1 is HOME's/recipe side. 1.8: D-1182, D-1196; the library retires. 1.9: parts never built: confirm each match, several files, per-column synthetic config, scenarios on screen, several-file anonymisation, session log: replaced by TL sections 6, 8, 9 (several-file anonymisation built, D-1202; "session log" dropped: no session). 1.10: TL section 18 point 11, section 19 point 2. 1.11: TL sections 8 and 5. 1.12: the rest replaced or retired with the old page |
| `03` 2 (defects 1 to 40 and gaps) | known defects of the old tools | see the table below |
| `03` 3 | texts out of date | where it went: TL section 20 (Built differs 11, 12, 13, 15) |
| `04` sections 1, 2 | her words and the decided rules for output; journeys J1 to J5 (raw files to the format; synthetic data with planted errors; ids that do not match; anonymise; start a recipe from data files) | where it went: TL section 1 (J1: sections 5 and 6; J2: section 8; J3: section 6; J4: section 9; J5: moved to BLUEPRINT, section 13) |
| `04` section 3 | the tools one by one (reformatting, Excel extractor, ID reconciliation, scaffold, synthetic data, anonymisation, the same jobs outside the Test Lab) | replaced by TL sections 5 to 9 and 12 |
| `04` section 4 | what the decided format and rules require of what the Test Lab writes (D-0225 numeric id as text, D-0082 no key by name, D-0050 no silent change) | where it went: TL section 2 and sections 6 to 8 |
| `04` section 5 | boundaries with BLUEPRINT and HOME | where it went: TL section 13 |
| `04` section 6 and "To decide" | who it is for; the 14 choices | answered by D-1158, D-1147, D-1163, D-1175, D-1187, D-1194; the rest in TL section 19 |
| `05_three_ideas.md` | pilot recipe, tool-specific recipe, combined recipes: readings, needs, size, options | TL section 18 point 11 and section 19 point 2 (no decision, no task; recommendation to carry them to BLUEPRINT's document) |
| `06_panel_brief.md`, `06_proposal_architect.md`, `06_proposal_developer.md`, `06_proposal_scientist.md`, `06_proposal_user.md` | the four approaches A to D and each viewpoint's recommendation (approach A as base: a small safe toolbox with a record on every file) | where it went: TL sections 1 and 2 (the record on every output is D-1179, D-1253, `decisions.yaml`, `dummy_data.yaml`; the scaffold left); approaches B, C, D replaced by D-1147, D-1162, D-1163 |
| `06_proposals_one_table.md` | the four viewpoints in one table; flagged first (silent changes, hidden steps, decisions reconsidered); the HOME finding X1 (two definitions of the format a file must have) | silent changes: TL sections 5, 6, 9 (copies, change tables); X1: closed by `app/shared/file_check.py` (TL6, `data_matching.md` section 7) |
| `GUIDE.md` sections 1 to 4 | one page, the ranked larger decisions (1 to 12), what to verify before a rebuild, a proposed order | decisions 1, 2, 4, 6, 7 answered by D-1147, D-1158, D-1162, D-1175, D-1187, D-1194; 3 (record on every file): D-1179, D-1253; 5 (recipe-making): D-1163; 8, 9: D-1159, D-1187; 10 to 12: TL section 19 point 2; the order: replaced by TL section 16 |
| `GUIDE.md` section 5 | defects (40 rows) | see the table below |
| `GUIDE.md` section 6 | contradictions K1 to K18 and the ones added by steps 2 to 4 | as `02` K above; the 2026-11-08 choice "Test Lab reads no recipe" reversed by D-1162 (check against a recipe of this app, TL section 7) |
| `GUIDE.md` section 7 | parked items 7.1 to 7.18 | 7.1, 7.2: replaced (D-1166; the 2026-11-18 review has its own checklist). 7.3 to 7.6, 7.8, 7.17, 7.18: the old library and scripts retire (TL section 12). 7.4, 7.5: BLUEPRINT. 7.7: not TEST_LAB's after D-1175. 7.9: TL sections 6, 8, 9. 7.10, 7.11: TL section 18 point 11. 7.12: "reconcile ids first" kept as advice (TL section 9). 7.13: Info panel text: `app/testlab/words.py` (TL9). 7.14: side panels like HOME's: TL section 4.1 (the three-panel frame). 7.15: rule proposals R077 to R086: with CONSOL-RULES-SPLIT. 7.16: TL section 14. |
| `GUIDE.md` section 8 | not verified | dropped: the review's own limits |
| `prior_work/README.md`, `step4c_report.md` | the pointer to the probes; the partial report of step 4c (the rewrite of the Test Lab writers for recipe format 1, its provisional choices) | dropped: the writers it rewrote move to BLUEPRINT (D-1163); history |
| `prior_work/test_lab_review_2026-11-18/` (2 scripts, 24 lines), `probes_2026-11-21/` (2 scripts, 90 lines), `probes_step4_2026-11-21/` (9 files, 136 lines) | probe scripts: scaffold runs, anonymiser collisions, id reconciliation on messy ids, the seed's process-wide effect | dropped: scratch evidence for defects that D-1163, D-1175, D-1187, D-1194 replaced; the findings are carried in the defect table below; git keeps the scripts |

## The defect table of `GUIDE.md` section 5 (numbers as in that table)

| Defects | Tool | Disposition |
|---|---|---|
| 1 | Anonymisation: unsalted 8-hex hash | replaced by D-1194, built (`anonymiser.py:115-117`) |
| 2 | sequential code depends on row order | built: sorted order of distinct ids (`anonymiser.py:486`); D-1175 |
| 3 | `S1`, `S1 `, `s1` three codes | D-1176 (trim) and the set check (TL section 6); built in the copies |
| 4 | the id column renamed `anon_<column>` | TL section 18 point 13 (not answered in words; built `anonymiser.py:226`) |
| 5 | the key in the same zip | TL section 9: the mapping is a separate download with a warning (design; the screen is TL9) |
| 6 | a missing id crashes | built: `MissingId` with file and line (`anonymiser.py:77`) |
| 7 | one file only on screen | built as the library function (D-1202); the screen waits for TL9 |
| 8 | the way back not shown, old action `join` | replaced by D-1187: the file tool, built as `restore_ids` (`anonymiser.py:343`) |
| 9 | a custom pattern with no placeholder gives one code | a clash of codes stops the run (`CodeCollision`, `anonymiser.py:85`); not run here |
| 10 to 17 | ID reconciliation (cutoff 70, cleaning step breaks matched ids, steps that change nothing, fuzzy not written, crash on a missing id, case and trailing spaces, reason not enforced, silent defaults) | replaced by D-1147, D-1160, D-1175, D-1187, D-1193 (TL section 6; the old tool retires, section 12) |
| 18 to 23 | Synthetic data (no seed, global seed, no list of planted errors, types from 100 rows, comma read as tab, duplicate slider, silent exceptions) | replaced by D-1159, D-1181, D-1187 (TL section 8) |
| 24 to 30 | Recipe scaffolding | moved to BLUEPRINT (D-1163, D-1181, D-1188; TL sections 12.4, 13) |
| 31 to 33 | File reformatting (unticking all sheets gives all, no delimiter shown, two sheet names one file) | replaced by `reading` (TL section 5); the file-name collision is TL section 18 point 13 |
| 34 | Excel extractor: no screen | retired by D-1175 (TL section 12.1) |
| 35, 36 | 21 quiet `except Exception`; no log | replaced: strict reading, a log per run (TL sections 2, 5, 10) |
| 37 | packaging | `utils` declared (D-1182); `fastexcel` (D-1196); `id_reconciliation` leaves with TL10 |
| 38 | no browser test of any tool | TL9 browser tests (TL section 15) |
| 39, 40 | audit greps of the rule file; stale texts | with CONSOL-RULES-SPLIT and TL-D (TL section 20) |
