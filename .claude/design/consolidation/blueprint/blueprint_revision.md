# Checklist: `.claude/design/blueprint_revision/` (538 KB, 14 files) and its `prior_work/` (the review of 2026-11-21, D-0395)

**Status: complete for `GUIDE.md`, the three "To decide" tables and the parked items point by point. All other files of `blueprint_revision/` and `prior_work/` are heading-level only: NOT ENOUGH FOR DELETION; keep them.** Method: `GUIDE.md` (265 lines) read in full; the "To decide" tables of `04`, `05` and `07` read; the headings of every other file and its summary lines read; `prior_work/` taken in through its digest (`GAP_DIGEST`, `GLOBAL_PICTURE`) and the places study (`recipe_places/`, D-0394). The review is history: it asked what BLUEPRINT must be; the study round 2 and the ledger lines D-1133 to D-1166 answered it. Nothing is deleted here (D-1258).

## Files

| File | Element | Disposition | State |
|---|---|---|---|
| `GUIDE.md` | the review's guide: the order, the 14 decisions, the parked items 7.1 to 7.13 | the 14 decisions: below; the parked items: below | history |
| `ORDER.md`, `SUBTASKS.md` | the order of the review steps and its subtasks | not carried | history |
| `01_sources.md` | the list of the records read | not carried (page section 20 lists the sources) | history |
| `02_planned_vs_existing.md` (A to L, K1 to K18, L1 to L23) | what was planned against what existed, item by item | the planned items are answered by the slices of page 10; the existing defects: the old screen retires (page 9, 18) | history |
| `03_parked_items_and_known_gaps.md` | known gaps | the parked items below | history |
| `04_what_blueprint_must_be.md` | the user's journey, the parts of the IDE, what a production recipe requires, the boundaries, 14 "To decide" | the 14: below | history |
| `05_engines_in_blueprint.md` | the engine in BLUEPRINT (E1 to E7) | below | history |
| `06_panel_brief.md`, the four `06_proposal_*` files, `06_proposals_one_table.md` | the decision panel's proposals (architect, developer, scientist, user) | the recommended parts are in round 2 (page 1 to 8); the options not taken stay in these files | history |
| `07_ai_agent_planned_vs_existing.md` | the Claude agent, planned against existing; choices A to J; privacy points P1 to P8 | below | history |
| `prior_work/` GAP reports 1 to 4, `GAP_DIGEST`, `GLOBAL_PICTURE` (F: 15 open questions, G: contradictions) | the gap analysis before the review | the contradictions: closed in page 17 (the revisions) and 19; the 15 questions are answered by D-1133 to D-1166 or are in the table below | history |
| `prior_work/recipe_places/` (P1 to P11, D-0394) | the study of where recipes are read and written | answered by D-1144 (BLUEPRINT's own place and sessions, never HOME's folder), D-0847, D-1142 | DECIDED |
| `prior_work/TIER3_facts`, `BLUEPRINT_T1_T2_PROOF`, `step4_REVIEW` | facts about tier 3; proof that tiers 1 and 2 can be built; a review | tier 3: page 3 (D-0063); the proof is carried by the tests of slices S10 to S12a; the tier-3 commit bug (`plot_authoring_model.md` 238-254) is `TIER3-STILL-VALID-TEST` in page 16 row 11 | history |

## The 14 decisions of `04` ("To decide")

| # | Choice | Answer | State |
|---|---|---|---|
| 1 | How a whole recipe starts and how a table enters it | a minimal recipe and "New recipe from data files" in BLUEPRINT (one scaffolder) | D-1163, page 14.2 |
| 2 | Which controls depend on the agent switch | only the helper; off never affects building | D-1146, page 7.3 |
| 3 | Which profile BLUEPRINT's checks use | the build profile after each change, plus "What HOME would say" shown apart | page 5 (S14 built); PROVISIONAL as to the words |
| 4 | What a step of the wrong tier does | the checker judges the place; the form writes where the user chose; the action list is `actions_at(place)` | D-1140, page 2.3 |
| 5 | Whether BLUEPRINT ever blocks | never blocks the building; only the export for HOME needs the check to pass | D-0009, D-0079, D-1142 |
| 6 | Where the columns of a picker come from | the facts of the draft (`draft_facts`) and the preview; the plan of each place | page 2.1; PROVISIONAL, no ledger line |
| 7 | The tier-3 form | built from the spec element table | D-0063, D-0305, page 2.2 |
| 8 | Where BLUEPRINT reads and writes recipes; what a final save is | its own sessions; a dated export | D-1144, D-1142, D-0390 to D-0394 |
| 9 | What a save may change in a file | only the edited value; comments kept | D-0174, D-1139 |
| 10 | The info key the form edits (`label` against `name`) | the form follows the spec (`ui_label`) | D-1140, D-0253 (page 2.2) |
| 11 | Where the user sees the tier and the file of each step, empty places, tier 3 | the tree and the map show places; a card names its file | page 3, 8.1 PROPOSAL |
| 12 | How the plot is built in BLUEPRINT | the plot element form (target, mapping, layers, theme, engine) | D-0305, D-0306, page 2.2 |
| 13 | Where the undeclared columns and the cast warning are shown | information in the preview and the form | D-0374, D-0376, page 4 (not built) |
| 14 | The names ("BLUEPRINT", "Blueprint Architect", "Wrangle Studio") | "BLUEPRINT" for the user space; `WrangleStudio` is the old code module and retires | CLAUDE.md section 1; PROVISIONAL |

## The engines E1 to E7 of `05`

| # | Answer | State |
|---|---|---|
| E1 | the engine is shown as a label where there is one engine | PROVISIONAL (page 16 row 18) |
| E2, E3, E5, E6, E7 | changing the engine of a part, what happens to written steps, a per-tier data engine, inheritance by a join and by tier 3, plot defaults with several plot engines: not designed; one engine each today; no result changes | PROVISIONAL (page 16 row 18); D-0239 refuses an engine with no library |
| E4 | the picker gets the engine of each entry from the app's engine registry | DECIDED D-1198 (page 0.3, 2.3); `app/shared/engines.py` |

## The choices A to J and P1 to P8 of `07` (the Claude agent)

| Choice | Answer | State |
|---|---|---|
| A API backend | the `anthropic` package may be added; API key and CLI login both, with a toggle | D-1143, D-1152 |
| B protection of the app and of the files | no tools; the CLI with `--setting-sources ""`; edits in a fixed form applied by the user | D-1138, D-1150 |
| C good-practice text | concise instructions: a curated file plus a generated part, the detail only at the place | D-1141, D-1204 (page 7.1) |
| D role file | the instructions file; the app's part cannot be removed or overridden | D-1138, D-1150; BP-INSTRUCTIONS-FILE-KEY |
| E API key | the name of the variable in the deployment; each user's key kept for that user; the keyring on one-user deployments | D-1143, D-1152 |
| F repair the MVP-1 wiring first | not done: the old wiring retires (S16, S21) | superseded by the rebuild (D-0885) |
| G what the agent switch gates | the helper only | D-1146 |
| H scientists' setups | the deployment and the user decide; off by default | D-1146, D-1157 |
| I local backend | `local` stays a declared value, not built | PROVISIONAL (scoping guide section 7) |
| J session folder | `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/` | D-1144 |
| P1 to P8 privacy points | the recipe is sent without asking, data only after a Yes; keys never stored in a session zip; the canary probe on request | D-1143, D-1150, D-1152 (page 7, 7.3) |

## The parked items 7.1 to 7.13 of `GUIDE.md`

| # | Item | Disposition | State |
|---|---|---|---|
| 7.1 | column pickers that follow the lineage | page 2.1 (`draft_facts`), 4 | PROVISIONAL |
| 7.2 | a warning when values read are cast to integer | page 4 | DECIDED D-0376; not built |
| 7.3 | the file columns the recipe does not declare | page 4 | DECIDED D-0374; not built |
| 7.4 | join counts | page 16 row 22 | JOIN-COUNTS-1 (PROVISIONAL) |
| 7.5 | the dated name, the final save, replace only in the user's own place | page 6.1, 6.2 | DECIDED D-0390 to D-0394, D-1142 |
| 7.6 | warnings distinct from errors; all warnings shown | page 5 | DECIDED D-0059, D-0079 |
| 7.7 | the `plotnine_` prefix | page 16 row 3: built BEFORE BLUEPRINT writes recipes | VIZ-RENAME-BUILD-ORDER; D-0091 |
| 7.8 | theme fields of the plot-defaults form | page 2.2 (plot defaults element from the spec; the four dead keys are removed, D-0220, D-0242) | D-0246 (the old bug retires with the old form) |
| 7.9 | open a recipe that fails, each failing point a point to fix | page 5 (problem-to-form) and 16 row 24 | built (S14) for the check; the screen S18 |
| 7.10 | the seed field linked to the steps that use jitter | page 2.2 (`random_state`); the checker refuses an unseeded random layer (PS04) | PROVISIONAL |
| 7.11 | a recipe changed in BLUEPRINT while HOME has it open | page 14.1: cannot arise (BLUEPRINT never writes HOME's folder) | PROVISIONAL, reasoned |
| 7.12 | the flags BLUEPRINT depends on | page 13 and 16 row 14 | CONFIG-REVIEW-1 |
| 7.13 | the recipe-to-Python research | page 16 row 23 | PY-RECIPE-1 (idea only) |
