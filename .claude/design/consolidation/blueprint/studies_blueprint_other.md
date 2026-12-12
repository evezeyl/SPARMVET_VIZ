# Checklist: the other files of `.claude/design/studies/blueprint_2026-12/`

**Status per file.** `00_scout_decided_state.md` (328 lines): complete item by item (below: O1 to O15, B1 to B25, S1 to S8, section 6 contradictions). `README.md`, the two `BRIEF.md`, the round-1 viewpoints (architect, scientist, user) and the two `review_sonnet.md`: **heading-level only: not enough for deletion** (these are the record of how round 2 was reached; round 2 and Eve's decisions took their conclusions). Round 2 is the base of the page (checklist `round2_design.md.md`). Nothing is deleted here (D-1258).

## `00_scout_decided_state.md`: the OPEN points O1 to O15 (section 1.3)

| # | Point | Latest decision found (D-1262 check) | Disposition |
|---|---|---|---|
| O1 | the recipe form 3 (derived tables, `from:`, `results`) and the HOME lineage picker (D-0496) | the picker is built in HOME ("Path of the data"); Eve did not confirm form 3 (D-0496, D-0517, D-0518); no later line decides it; the format built has no derived tables (D-0250, recipe_format_spec.md) | page 16 row 25: waiting for her word on the format; owner `recipe_format_spec.md` |
| O2 | Q-042 b, c, d (D-0827) | DEFERRED to the BLUEPRINT design (D-0846); D-0847 answers the requirement (separate recipes) | page 16 row 27 |
| O3 | HOME gate: "Check again", where HOME goes after a BLUEPRINT save, a lasting line (D-0846) | deferred | page 16 row 27 |
| O4 | D-0495's questions: slice 1 before HOME and Gallery answers; Save with errors; a plot mapped to a missing column; "production ready"; Save protecting an existing file | the slice order is D-1166/D-1184; Save: the draft is never written to HOME's folder, the export only when the check passes (D-1142); a mapping to a missing column is a checker problem shown, not blocking (D-0009, D-0079); an existing file is never overwritten (D-0390 to D-0394, D-1142) | page 6.2, 5; answered |
| O5 | the form of the encouragement to declare the entity key (D-0500) | the rule is decided (D-0498, D-0500); the form is not | page 16 row 26 (placing, PROVISIONAL), 5, 8.2 |
| O6 | where the rule "one column name, one meaning; declare the ID key" is written; a checker advice? (D-0498) | the rule is decided; placing not decided | page 16 row 26 |
| O7 | where the plot-id clash check across recipes runs (D-0534) | replaced by D-0771, D-1168: plot ids are unique per recipe; no check across recipes; the set check X5 is removed | page 0.4 F4, 15 row 31 |
| O8 | the BLUEPRINT build plan (D-0494) | the plan is plan B (D-1184) and the slices of page 10 | answered |
| O9 | whether a recipe name carries the date and the id (D-0391) | D-0391 (ISO date), D-1142 (dated name `<id>_YYYY-MM-DD`, the id follows) | page 6.2 |
| O10 | the library to keep comments on save (BP-COMMENTS-1) | D-1139: no new library, a text store | page 1.3, 16.1 |
| O11 | where BLUEPRINT lists and keeps its recipes (Q-026, BLUEPRINT-RECIPE-LOCATION) | D-1144, D-0847 | page 6.1, 16.1 |
| O12 | the default join key of the scaffold when empty (`sample_id`, Q-028) | D-1181: no `sample_id` assumed; D-1163 the scaffold is BLUEPRINT's | page 14.2 |
| O13 | the warning words and place for the cast to integer (D-0376) and the undeclared columns (D-0374) | decided as information, not built; the words are not | page 4 (not built), 16.1 |
| O14 | what TEST_LAB must be | answered by `spaces/TEST_LAB.md` | not BLUEPRINT's |
| O15 | the design of the Claude agent: no ledger decision found (scout) | D-1138 to D-1154 (the scout predates them) | page 7 |

## Defects and limits B1 to B25 (section 3.1) and superseded S1 to S8 (section 1.5)

| # | Item | Disposition |
|---|---|---|
| B1 | failed load keeps the previous recipe (BP-STALE-VIEW-1) | page 16 row 24, 16.1: retires with S21 |
| B2, B3 | plot preview not mounted; a source table node loads another table's steps | 16.1: old screen, retire with S21; replaced by S13 and S19 |
| B4, B7 | duplicate plot id shown wrong; plot-id uniqueness across recipes not checked | 16.1, O7: D-0771, D-1168 |
| B5 | a table id reused as a join id gives a silent split; `RecipeStructure.left_out` shown nowhere (BLUEPRINT-ID-REUSED-AND-LEFT-OUT-NOT-SHOWN) | 16.1: retires with the old navigator (S21); verify at S18 whether the checker refuses the reuse |
| B6 | the BLUEPRINT preview reads HOME's table (BLUEPRINT-PREVIEW-READS-HOME-TABLE) | 16.1: answered by D-1137 (own preview folder, isolation test in S13) |
| B8, B18 | the plot-defaults form drops `random_state` and `layers`, writes `theme_light`; theme fields | 16.1: old form retires; the new form is generated from the spec |
| B9 | "Add plot wrangling" and "Forward clear" removed on a branch only | 16.1 (BLUEPRINT-REMOVED-BUTTON-AND-HINT-1) |
| B10 | a tier-2 step saved into a tier-1 file refused with a message | 16.1: answered by D-1140 |
| B11 | `outer` join offered, not an action | 16.1, page 16 row 20 |
| B12, B13 | undeclared columns; cast to integer warning not built | page 4, 16.1 |
| B14 | keep comments on save | D-1139, 16.1 |
| B15 | Save overwrites in place; no dated copy | D-0390 to D-0394, D-1142, D-1144 (page 6.1, 6.2) |
| B16 | the recipe folder is fixed, not the deployment's | D-1144; 16.1 |
| B17 | plot component names without prefix | page 16 row 3 (VIZ-RENAME-BUILD-ORDER) |
| B19 | lineage isolation deferred | page 16 row 16 |
| B20 | the agent switch turns off most of BLUEPRINT | D-1146 (page 7.3); closed |
| B21 | the chat cannot work (adapter argument, no session) | the old adapter retires (S16, S21); page 18 row 6 |
| B22 | security: the Claude CLI tools are not restricted | D-1150 and the design with no tools (7.1); S16 and its canary probe; open until S16 |
| B23 | four built parts unreachable (Save hidden, plot preview, undo, agent controls) | the old screen retires (S21) |
| B24 | stale citations in tasks.md and the ledger | records task, not design |
| B25 | open GitHub issues about BLUEPRINT or TEST_LAB | none named open; historical issues #33, #42, #53, #55 |
| S1 to S8 | superseded lines (D-0305 in part by D-0306; ADR-082 section 4 by D-0063; ADR-082 "Q2 OPEN"; ADR-040 right column; ADR-084 format 0; D-0848 in part by D-1025; D-0637 by D-0773; D-0534 by D-0771) | page 19 (marks 3, 10, 12), 0.4 F4, 15 |

## Other sections of the scout page

| Section | Element | Disposition |
|---|---|---|
| 0 | reading order for the panel | not carried |
| 1.1, 1.2 | the DECIDED and CONFIRM lists (C1 to C13, S-tags) | the DECIDED lines are in page 15; the CONFIRM records are ADRs (checklist `architecture_decisions.md.md`); C13 the ux spec (checklist) |
| 1.4 | what Eve asked BLUEPRINT to do (D-1105) | page 0.2 |
| 2 | what is built and how it matches format 1 | superseded by page 18 (as of 2026-12-12) |
| 4 | HOME pieces BLUEPRINT could reuse | page 1.2, 1.5 (`app/shared`, `utils`) |
| 5 | reusable material in the renewal WORKBENCH and in the repo | page 1.7 |
| 6 | contradictions between records (6.1 plot ids; S2) | page 0.4 F4, F7; 19 |
| 7, 8 | not found; process | not carried |
