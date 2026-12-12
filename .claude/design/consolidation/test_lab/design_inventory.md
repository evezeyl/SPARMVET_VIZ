# Checklist: the TEST_LAB section of the inventory `tmpAI/reports/design_inventory_B_bp_gallery_testlab.md` (T1 to T6)

**Complete: yes.** Method: the inventory (a scratch report in the main checkout, git-ignored, not a source of rules) used as a list of documents, topics and open points to resolve; every row of T1 (19 documents), T2 (17 topics), T4 (study items) and T5 (15 open points) is dispositioned. Each "open" point was searched in the ledger, `tasks.md` and its archive, the history of `FOR_EVE/QUESTIONS.md`, the handoff, the agent channel and the study files before it was sorted (D-1262); no typed answer of Eve was found beyond the ledger lines named. TL = `.claude/design/spaces/TEST_LAB.md`.

## T5: the 15 open points

| # | Point of the inventory | Sorted as | Where |
|---|---|---|---|
| 1 | Fuzzy close matches: always listed (D-1193); the study's F4 still says OPEN Q1 | settled by Eve (D-1193); the stale study line is named in the round 4 checklist | TL sections 6.7, 17 point 12 |
| 2 | Hash mode: keyed (D-1194); F14 still says OPEN Q2 | settled by Eve (D-1194) | TL sections 9, 17 point 15 |
| 3 | How the tool shows the lost display format of an `.xls` | settled by Eve (D-1195: the id columns and the marked columns are items); the inventory's "OPEN Q3" is stale | TL section 5 |
| 4 | Packaging of `fastexcel` and `utils` | settled by Eve (D-1196, D-1182); built (`libs/test_lab/pyproject.toml:14-15`) | TL sections 3.2, 17 point 16 |
| 5 | Name-guessed dummy columns | the function is kept (D-1187), the form is the design's PROVISIONAL reading, no later decision | TL section 8 and section 19 (agent design, PROVISIONAL) |
| 6 | Scenario folder or a user-held file for dummy configs | resolved by the design: the user-held `dummy_data.yaml` (ADR-084 point 1: named files the user saves; D-1187), PROVISIONAL; the old rule text names the folder | TL sections 8, 12.2 |
| 7 | Anonymiser access control: `mapping_access_level` against "no access control" in the same old page | the old page was inconsistent; D-0632 says anonymisation is done before the data enters the app; not built, not decided | TL section 18 point 10 (Planned or waiting) |
| 8 | Anonymiser, several files: pick the value per id later (D-1212 option c) | scheduled: the screen (TL9) | TL section 18 point 6; task TL-ANON-CONFLICT-PICK |
| 9 | Batch stacking: proposals P22 to P27, the form of the record, the headless API, whether the check after stacking is optional | settled: D-1227 to D-1248 answer P1 to P27 as written in the ledger; D-1253 (one log), D-1254 (order E, the check on the combined files, D-1228 holds); the PROPOSAL points left are read in TB-W | TL sections 10, 18 point 5 |
| 10 | The stateless rule against the records (D-1179, D-1180, D-1220, D-1246, D-1253) | a consequence written down, not a decision: ADR-084 point 1 is kept and the records are files the user holds | TL section 2; TL section 21 mark 4 |
| 11 | Pattern helper module name: `id_patterns.py` or `utils.value_variants` | settled: `value_variants` (D-1161, D-1201); `id_patterns.py` has no importer outside the old library and retires with TL10 | TL sections 3.4, 18 point 8 |
| 12 | The "session audit log" for file generation against no session in TEST_LAB | resolved: no session; the log of a run is a file the tool writes (D-1246, D-1253) | TL section 2 |
| 13 | Which tools appear on the TEST_LAB screen | PROVISIONAL: the entries of TL section 4.1, read by Eve in TL-W | TL sections 1, 4.1, 18 point 1 |
| 14 | Norwegian letter tests (D-1177) | scheduled: task NORWEGIAN-CHARS-TEST-1 | TL section 18 point 7 |
| 15 | "Possible, check" look-alike matches (D-1254): a threshold | resolved: no threshold; the weak kinds of `value_variants` are "possible, check" (`data_matching.md` sections 2 and 3.1) | TL section 10 (Step B look-alikes) |

## T2: the 17 topics

| T2 | Topic | Where it is now |
|---|---|---|
| 1 | purpose and audience | TL sections 1, 14; the contradiction with the contract line 391 and the rationale page: TL section 20 (Built differs 12, 11) |
| 2 | the tools list (five lists that differ) | TL section 1 (one list); the old lists: TL section 12 |
| 3 | ID matching, set or pair, certainty | TL section 6; `data_matching.md` section 8 |
| 4 | changing ids: copy, change table, decisions | TL sections 6.2 to 6.5; D-1175 |
| 5 | trim, unusual spaces, invisible characters | `data_matching.md` sections 4, 5; TL section 4.2 |
| 6 | the look-alike check, one function | `data_matching.md` section 2; TL section 3.4 |
| 7 | encoding and reading files | `data_matching.md` section 6; TL section 5 |
| 8 | the scaffold | BLUEPRINT (D-1163); TL section 13 |
| 9 | synthetic and dummy data | TL section 8 |
| 10 | the anonymiser | TL section 9 |
| 11 | batch stacking | TL section 10 |
| 12 | stateless principle, records | TL section 2 |
| 13 | gating and switch | TL section 14; `app_features_scoping_guide.md` section 7 |
| 14 | code modules and file layout | TL section 3.1 |
| 15 | the recipe-id check | TL section 11 |
| 16 | build plan, slices, tasks | TL section 16 |
| 17 | certainty scores (fuzzy) | replaced by TL section 6.7 |

## T1, T4 and T6

| Inventory row | Disposition |
|---|---|
| T1.1 `spaces/TEST_LAB.md` | rewritten in place: TL; checklist `TEST_LAB.md.md` |
| T1.2 round 4 design | checklist `round4_design.md.md` |
| T1.3 `rules_test_lab.md` | checklist `rules_test_lab.md.md` |
| T1.4 ADR-084 | checklist `architecture_decisions.md.md` |
| T1.5 `developer_workflow.md`, T1.6 contract, T1.7 dependency map | checklist `design_and_contract_pointers.md` |
| T1.8, T1.9 the two docs pages | checklist `docs_pages.md` |
| T1.10 to T1.17 the study files | checklist `studies_testlab_other.md` (and the data_matching checklists for the matching parts) |
| T1.18 `template_versioning_2026-12/` | not a TEST_LAB source: it concerns HOME sessions (D-1029); not covered here |
| T1.19 `staruml_text_practice/` | not a TEST_LAB source |
| T4 study items; `lab_revision` "not found on dev" | `lab_revision` is present on `dev` and has its own checklist `lab_revision.md`; the study items are in `studies_testlab_other.md` |
| T6 coverage: batch stacking, the record of choices, the look-alike check's name, the encodings rule, the recipe-id entry had "no home" | all have a home now: TL sections 10, 2, 3.4, 5, 11 |
