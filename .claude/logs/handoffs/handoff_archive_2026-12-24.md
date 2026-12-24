# Handoff blocks moved from handoff_active.md on 2026-12-24

History only; the live state is at the top of `handoff_active.md`.

## OPEN STATE 2026-12-24 (night)

The blocks below this one are history. The LIVE state is `tmpAI/coordinator/progress_2026-12-23.md` (main checkout): read it first.

- `dev` = bfe3b7ddc (first merge, task/merge-1224a; pushed, from the progress file).
- Second merge `task/merge-1224b` (1d142cc03): in its gate.
- Third merge `task/merge-1224c`: in preparation; task/home-marks and task/plot-rows-count are not in it.
- Records of answers 410 to 425: D-1811 to D-1839, on branch `task/records-1224`.
- Questions for Eve wait in `FOR_EVE/QUESTIONS.md`.

## OPEN STATE 2026-12-23 (evening)

The blocks below this one are history. The LIVE state is the coordinator's progress file `tmpAI/coordinator/progress_2026-12-23.md` (main checkout): read it first.

**Merged:** merges 9b2117aae and cd9039ed1; the records of the answers 308 to 380 (ledger D-1699 to D-1772; D-1689 retired, replaced by D-1745).

**Records of the answers 381 to 408:** D-1773 to D-1809, on branch `task/records-381-401`.

**Order now (D-1800):** hygiene and closing open tasks first (design to one source, control survey, task clean-up, TL10); nothing new is started before; ping her when an answer is needed.

**Eve, 2026-12-23: finish and merge first.**

- Batch E (`task/merge-1223e`): the flag comments, items 354, 355 and 380.
- Batch F: the BLUEPRINT new recipe (`bp-new-recipe-steps`), the guide window (`guide-window`), the incomplete removal with items 366 to 368 (`merge-1223d`, `incomplete-removal`).
- Then TEST_LAB (`testlab-screen-2`), after her look.
- The design of the lab sessions (379) is paused.

**Also open:** `exploration-audit-doc`, `release-anthropic-zip`; older TEST_LAB worktrees `testlab-screen` and `testlab-fix` are still there.

## 2026-12-23, merges 9b2117aae and cd9039ed1 (records pass; read first)

- Merged 9b2117aae (each test process removes its own browser state folder) and cd9039ed1 (docstring-only changes select no browser tests; docs use the current action names). All gates clean.

## 2026-12-22 (evening), merge 8ea573ee2 (records pass; read first)

- Merged 8511c23e7 (docs on followed joins and the entity key, two comment fixes): headless 23771 passed, 0 failed; smoke set 63 passed. xdist-folders-swept is in its gate (merge-1222k, whole browser list).
- **Merged 8ea573ee2 into dev (the four tasks: BROWSER-TESTS-SHARED-FOLDERS, PLOT-BUILD-ERROR-RAW-TEXT, EQUALITY-DIRTY-DATA-GENERATOR, P07-SMALL-POINTS; TRIAL-END-NOTICE-WAIT was in 286a373f3):** headless 23771 passed, 0 failed; browser 679 passed, 1 flake. The docs and comments branch merge-1222j is in its gate. New open tasks: XDIST-STATE-FOLDERS-NOT-SWEPT, FLAKY-RECIPE-GUIDE-ACCORDION.

## 2026-12-22 (afternoon), merges after 8266b9f77 (records pass; read first)

- **Merged today after 8266b9f77 into dev:** 3fe594f71, 58ad0e9aa, e057118fb (small tests and docs), 2693f1004 (trial sentences, library tests without app imports, identical-file tests).
- **Full gate:** headless 23762 passed, 0 failed; browser 678 passed, 1 flaky.
- **Waiting for Eve** (questions in `tmpAI/agent_channel.md`): M-coord-c3-incomplete-removal (INCOMPLETE-REMOVAL-LINE); M-coord-engine-keys-retire; M-coord-d0820-detection; M-coord-join-of-joins-map (GRAPH-REFUSES-JOIN-OF-JOINS); and issue #67 ST22_Anchor (M-coord-67-st22-anchor, a/b/c).
- **Closed in `tasks.md` this pass:** HOME-TRIAL-SENTENCES-1, LIB-TESTS-APP-IMPORTS, AFTER-DEMO: IDENTICAL-FILES-EXACT-CHECK, LEDGER-ADD-COMMAND and INGEST-HANDLER-DELETE (found built); HELP-MODAL-SIZE-AND-TITLE-1 and AUDIT-PANEL-UNTESTED (stale).
- **New open task:** TRIAL-END-NOTICE-WAIT, being fixed on task/trial-end-notice-wait (flaky wait in app/tests/test_audit_try_browser.py; `tmpAI/reports/trial_end_flake.md`).
- **Not committed:** the coordinator commits the records worktree (task/records-1222h).

## 2026-12-22, merge 8266b9f77 (records pass; read first)

- **Merged 8266b9f77 into dev:** the sample counts line at the place shown (app/modules/place_samples.py, app/handlers/audit_stack.py; the line on an incomplete removal is NOT built); the coalesce reading of a join (utils/step_effects.py; full joins stay unread); the template notice test fixed: it held the fixed version 1.8, the demo is 1.9 (the test reads info.version now).
- **Final gate:** headless 23732 passed, 0 failed; browser 677 passed, 1 flaky (FLAKY-SMOKE-MODE-AFTER-SWITCH, act only if it recurs).
- **Open question to Eve (C3):** what the line on an incomplete removal checks: (a) the same condition still matches rows at another place not chosen, (b) look-alike ids remain, (c) both, (d) nothing for now. Task INCOMPLETE-REMOVAL-LINE waits for it (channel M-coord-c3-incomplete-removal).
- **Tasks closed in tasks.md:** JOIN-COALESCE-READING, FORMULA-OLD-TEXT-754, DOCS-DEV-TWO-EDITS, DROP-NAMES-ONLY. SAMPLE-COUNTS-RIGHT-PANEL is PARTLY DONE and stays open.
- Not committed: the coordinator commits the records worktree (task/records-1222d).

## OPEN STATE 2026-12-22 (records pass after the merge of the combined batch; read first)

- **dev is 5f40d5494.** Merged 2026-12-21/22 (dc503dbc0, 99e9d3018, af8346271, ffd671c6a, f9942cc60, 5f40d5494): records D-1683 to D-1698 (D-0317 retired, live citations updated); spec 7.6 labels corrected (301); a version-change test (304); the combined batch f9942cc60: HOME-AUDIT-ENTRY-MOVE finished (the switch above the data removed, D-1690), BLUEPRINT-PLACE-RENAME-DELETE-WARN (D-1688), HOME-DATA-CHECK-FILE-PROBLEM-KIND (D-1687), Restore of any session on its own copy (D-1696, 305), the session label (D-1697, 306), the jump line (D-1698, 307), the recipe guide as an accordion panel (D-1693 part 1, 302), VIRULENCE-HEATMAP (D-1691, 299; the demo recipe is now version 1.9). Gates: headless 23675 passed, 0 failed; recipe-edit gate 193; browser 114 files, 678 passed, 0 failed.
- **Issue #67 is NOT closed.** A status comment was posted; ST22_Anchor still fans out (476 rows for 42 samples). Task ST22-ANCHOR-PURPOSE-67 waits for her a/b/c.
- **Waiting for Eve** (questions in `tmpAI/agent_channel.md`): 293 (rule 6c sentence, RULE-6C-WAITS-FOR-EVE); 298 Q1 to Q4 (SESSION-DATA-COPY-CHANGED); 300 A/B (RESTORE-DROP-SHIM-300); 301 A/B/C (LABELS-DISPLAY-301); 302 (how the guide window is made, RECIPE-GUIDE-WINDOW); 303 (the name of the guide file, GUIDE-FILE-NAME-303); 304 (the sentence); 305 and 306 (three points); #67 a/b/c; the column "(no listed gene)" of the heatmap. Older waits stay: `tmpAI/reports/small_choices_2026-12-21.md`, `exploration_audit_for_eve.md`, `decisions_shortened_final.md`, TEST_LAB first screen, RULE-SENTENCES-WAIT-FOR-YES, `FOR_EVE/QUESTIONS.md`.
- **Open tasks (new or follow-up):** ST22-ANCHOR-PURPOSE-67, VIRULENCE-TILE-PINS, JOIN-COALESCE-READING, RESTORE-REFUSAL-LEAVES-VIEW, SESSION-DATA-COPY-CHANGED, UML-AFTER-FROM-REDRAW (needs StarUML), COMMENT-KEY-ENTERS-THE-TABLE-KEY, FLAKY-FILTER-PICKERS-BETWEEN, FLAKY-GALLERY-TICK-AFTER-SELECT-ALL (the last two are edited by another worker).
- **Running:** nothing known to this record; check `tmpAI/agent_channel.md`.
- **Also to do (coordinator):** the browser coverage map must be in the main checkout `tmpAI/test_selection/` (still open from 2026-12-21).
- The block of 2026-12-21 below is history; where it says HOME-AUDIT-ENTRY-MOVE runs, this block wins.

## OPEN STATE 2026-12-21 (superseded by the block above; records pass after the merge of task/next-merge; read first; detail: `tmpAI/coordinator/progress_2026-12-18.md`, not in git)

- **dev is 23e6b0d0b.** Merged since 2026-12-20 (143d854b3, a14301bb1): the walk polish and the from-plot node fixes (897e6ccf8); the recipe guide and its button ?Recipe (ab3765b92); hidden faults of HOME readers told once (296ef0fa1); an Exploration filter that no longer fits its column is removed with a notice, and a start with the audit on and no audit panel is refused (1c2bbc4c5); rename and delete of a named place in BLUEPRINT (b6e98c379); the UML model after `from:` (c508b2a1c); the review of every limit (c9e50a926); dead links and viz test recipes; the viz and ingestion small fixes (old plot component name refused by the factory, text for a list refused, blank line inside a data file refused). Gates: headless 23638 passed, 0 failed (`tmpAI/reports/next_merge_gates2.md`); browser 666 of 669 passed, the three reds were flaky tests (rename and delete, gallery), rerun reports in the same file.
- **Running:** a builder works on HOME-AUDIT-ENTRY-MOVE (the scroll position part is not in the code yet).
- **Waiting for Eve:** `tmpAI/reports/small_choices_2026-12-21.md` (small choices; items 1, 5 and 7 are tasks COMMENT-KEY-ENTERS-THE-TABLE-KEY, HOME-DATA-CHECK-FILE-PROBLEM-KIND, SOURCE-VIEW-TWO-ALERTS-LINES), `tmpAI/reports/exploration_audit_for_eve.md`, `tmpAI/reports/decisions_shortened_final.md`, the example guide, and the open choice of `tmpAI/reports/small_fixes_c.md` (a caller of the recipe factory that passes no table of old names). Earlier waits stay: TEST_LAB first screen (`testlab_first_screen_for_eve.md`), her yes for the rule sentences (RULE-SENTENCES-WAIT-FOR-YES). Her questions: `FOR_EVE/QUESTIONS.md`.
- **New open tasks:** UML-AFTER-FROM-REDRAW (needs StarUML), FLAKY-FILTER-PICKERS-BETWEEN, FLAKY-GALLERY-TICK-AFTER-SELECT-ALL, COMMENT-KEY-ENTERS-THE-TABLE-KEY, HOME-DATA-CHECK-FILE-PROBLEM-KIND, SOURCE-VIEW-TWO-ALERTS-LINES.
- **Closed in `tasks.md` this pass:** CURRENT-LIMITS-REVIEW-AFTER-FROM, DEAD-LINKS-LIVE-DESIGN-PAGES, OLD-FORM-VIZ-TEST-YAMLS, UML-AFTER-FROM, BROAD-EXCEPT-IN-READERS, RECIPE-GUIDE-BUILD, PLACE-RENAME-DELETE-BLUEPRINT, RECIPE-FACTORY-REFUSES-OLD-COMPONENT-NAME, MODIF-FILTER-DESCRIPTION. Not found as a task by name: the filter on a missing column (built, a3b47a2a7, 666f7fa3f).
- **Also to do (coordinator):** the browser coverage map `nightly/tmpAI/test_selection/browser_map.json` must be in the main checkout `tmpAI/test_selection/` (the selector said WHOLE list because the map commit was not an ancestor).
- The open state of 2026-12-20 afternoon moved to `.claude/logs/handoffs/handoff_archive_2026-12-20.md`.


## OPEN STATE 2026-12-18 (coordinator c610056c; superseded by the block above)

**State.** Everything that is decided is built and merged. dev = d2389036 (pushed to origin). No agent runs, no test runs, the 30-minute check-in timer is OFF. Disk: /tmp about 20 %, /home 47 %. Coordinator note: `tmpAI/coordinator/progress_2026-12-16.md` (last line: queue empty, rest waits for Eve).

**Merged since 2026-12-14 (all reviewed READY):**
- ALERTS-PER-SPACE (ee3464d2), BLUEPRINT-AFTER-S21 (0a43406d); CYTOSCAPE-LAZY-1 marked moot.
- BLUEPRINT: add a table as data table, additional data or metadata (8ccea6e3); the "New join" form says a join with no other table is a branch of that table, and an added section keeps the comments above the next section (238a364b); test of the refusal of a branch from tier 2 of a joined table (c676a99b).
- HOME (D-1421 to D-1423): a double click on a map node shows it (Shift+Enter by keyboard), green "shown" mark with a tick (`#1e7e34`, PROVISIONAL), the plot stays above a table of its own lineage (5cc59973).
- HOME Exploration (D-1410, D-1413 to D-1416, D-1420): a picked table lists the plots of its lineage as buttons or says "No plot for this table"; a re-click on the open tab ends the pick; T3 not greyed and shows T2 when it has no T3 steps (1f6f35ae).
- Test reliability: FLAKY-OPEN-WAIT (2153696c), FLAKY-ZOOM-IMPORT (82d25d2d; the data-import session test now saves `failure_page.png` and `.html` on failure), CSS-UNUSED-TIER-OFF (dcce2cd9), FLAKY-FILTER-TEMPLATE (9628e87e).
- Full end-of-build run on dev 1f6f35ae: headless 18409 passed, full recipe-edit gate 193 passed, 104 browser files passed (2 load flakes, both fixed since). Report `tmpAI/reports/full_run_2026-12-18.md`; coverage map `tmpAI/test_selection/browser_map.json` (fresh, usable by `select_browser_tests.py`).

**Waiting for Eve (nothing to build before her answers):**
1. Question 248, points 248.2 to 248.6 (named T3s, option E). 248.1 is answered "E" in an UNCOMMITTED edit of `FOR_EVE/QUESTIONS.md` made by another session (with a plain-words block for 248). Do not commit or overwrite that file; wait until that session or Eve commits it. When 248 is answered: a builder records the answers as ledger lines (next free number, D-1424 or later), then build named T3s, RECIPE-TABLES-NO-PLOT and SHARED-STEPS-WORDS-AFTER-248 (`recipe_spec.yaml:132`, `BLUEPRINT.md:369,905`, `docs/workflows/blueprint_architect.qmd:37`).
2. Question 249 (50 points from the task cleaning).
3. Six new questions to ADD to `FOR_EVE/QUESTIONS.md` once the other session's edit there is committed (not yet written anywhere else):
   (a) should BLUEPRINT keep refusing a branch from a joined table (D-0344) and a branch from the end of a tier 2 that has steps (`recipe_branch.py:141`)?
   (b) should the "New join" form say that the metadata must also be chosen under "Join with these tables" when the recipe has one?
   (c) a pick of the table the open plot reads directly still draws that plot, with no buttons (D-1413 says "another tab"): is that right?
   (d) after a double click on a table outside the held plot's lineage, HOME forgets the held plot, and "Show" now takes the double-click path: is that right?
   (e) SLOW-EXPLORATION-APPLY (992 s; 57 % is `test_the_app_goes_idle_after_apply_and_after_export`, deliberate settle windows over 4 setups): (a) 1 setup per change and all 4 in the full run, (b) share the app for the short tests (about 7 % saved), (c) a shorter window (weakens the check).
   (f) minor BLUEPRINT edge: an indented trailing comment of the previous section moves with the next section in `add_key`.
4. `.claude/settings.json` lines 229 to 231 (curl of the removed cytoscape and dagre libraries): delete only with Eve's yes.

**Still open, no action until they recur:** FLAKY-TABLES-SECTION (3 of 8 failed once under load, then 8 of 8 passed); FLAKY-DATA-IMPORT-SESSION (the failure capture is in place; read the saved page when it fails again).

**Held tasks (not to start without Eve):** RELEASE-NAME-AND-UV-FOLDER, RELEASE-VENDOR-DEEP-LIBS, BP-AGENT-SESSION-MEMORY-STUDY, TAG-TESTLAB-BLUEPRINT, PILOT-HOME, BP-FROM-REWORK, BP-BROWSER-REBUILD.

**Worktrees:** `.claude/worktrees/nightly` (detached at 1f6f35ae, for the full run; keep); `.claude/worktrees/release-anthropic-zip` (not this coordinator's; leave it).

**For the next session:** read this block, `tmpAI/agent_channel.md` and `FOR_EVE/QUESTIONS.md` (Eve's answers may be there); start the check-in timer again only when agents or tests run.

## OPEN STATE 2026-12-14 (superseded by the block of 2026-12-18 above)

- **Merged on dev:** FULL-RUN-FLAKY-FOUR 7be7c792 (the four flaky browser tests now wait for a named state; proof in the next full run); CONTAINER-TEST-OFFLINE 8f750f97 (no downloads in the container test).
- **Running:** a second full browser run on dev 7be7c792 in .claude/worktrees/nightly; reports in tmpAI/reports/full_run_2026-12-16/.
- **Queued:** UML-IMPORT-PANEL-NAMES [sonnet/low] (needs StarUML open with the project); FLAKY-DATA-IMPORT-SESSION [sonnet/medium] (one failure on 2026-12-16, no log saved).
- **Waiting for Eve:** questions 196 and 229 (229: RELEASE-WINDOWS-LONG-PATHS); IMPORT-SWITCH-SESSION-COUPLING; the optional samples count in the Data Import notice.

- **2026-12-15 (latest):** 325bdad5 notice flake fixed (FLAKY-TRIAL-ENDS-NOTICE), 56c9825a one-notice count (TRIAL-ONE-NOTICE-COUNT); NIGHTLY-MAP-LIBS-PATH closed (no change needed). Open: FLAKY-TWO-PLACES-UNDER-LOAD (waits for a reoccurrence), UML-AUDIT-RECIPE-RUNS-ALONE (needs StarUML), questions 196, 225 to 228.
- **2026-12-15 (later):** BROWSER-MAP-INCOMPLETE-COVERAGE merged 00d4e323; FLAKY-TRIAL-ENDS-NOTICE fixed in test (68ba707b, branch task/flaky-notice) and in review; new open tasks NIGHTLY-MAP-LIBS-PATH and FLAKY-TWO-PLACES-UNDER-LOAD (tasks.md).
- **Merged on dev today:** export-as-session ES-0 to ES-7 (last ES-7 92c96259); SESSION-DUPLICATE-BY-AUDIT-STEPS be5770a6 (D-1325; load rule PROVISIONAL); EXPORT-IMPORT-SWITCH-PER-SETUP c5de238a (D-1322, D-1334; place and scope PROVISIONAL, question 228). The old worktree import-switch is removed.
- **Full browser run on dev c5de238a: done** (FULL-BROWSER-RUN-AFTER-EXPORT-PLAN; headless 18905 passed, browser 94 of 97 passed, 1 real failure fixed and merged aabb4152 as RESTORE-OWN-COPY-TEST-IMPORT, 2 flaky tests -> FLAKY-AUDIT-TRY-AND-RETURN-STATE). Report: tmpAI/reports/full_run_2026-12-14/report.md.
- **New open tasks:** FLAKY-AUDIT-TRY-AND-RETURN-STATE [sonnet/medium]; BROWSER-MAP-INCOMPLETE-COVERAGE [sonnet/low] (tasks.md).
- **Open follow-up:** IMPORT-SWITCH-SESSION-COUPLING (tasks.md, needs Eve's decision; review in tmpAI/reports/review_import_switch.md).
- **Open questions for Eve** (FOR_EVE/QUESTIONS.md): 196, 225, 226, 227, 228.
- **Next:** UML-AUDIT-RECIPE-RUNS-ALONE (about 28 stale boxes; needs StarUML with the main checkout's docs/UML/app.mdj open). REMEASURE-SAMPLES-COUNT waits for question 225.

## OPEN STATE 2026-12-14 (coordinator c610056c; earlier block of the day)

- **Export-as-session plan done except the UML boxes.** Merged and pushed on dev: ES-6 eed35ace, ES-7 92c96259 (docs fixed a833e497), METADATA-UPDATE-EXPORT-CONTENT-TEST 0ab003a1, JOIN-IDENTITY-GOLDEN-STALE-PARTS 09959d99. Full headless 18861 passed, 0 failed.
- **In progress:** SESSION-DUPLICATE-BY-AUDIT-STEPS (branch task/session-duplicate; browser run finishing) and EXPORT-IMPORT-SWITCH-PER-SETUP (branch task/import-switch2; the old task/import-switch is replaced).
- **Next:** merge those two, then FULL-BROWSER-RUN-AFTER-EXPORT-PLAN on dev.
- **UML (open):** UML-AUDIT-RECIPE-RUNS-ALONE is widened to about 28 stale boxes; it needs the main checkout with StarUML open there.
- **Open questions for Eve:** 196, 225, 226, 227 (227: the name of the import control of the Export panel).
- The older blocks below are history of the same day; where they say ES-6 or ES-7 is in progress, this block wins.

## OPEN STATE 2026-12-13 (coordinator c610056c)

- **combined-10 landed:** dev 7c9b74d1 (merge of `task/combined-10`, pushed). Checks: headless 18829 passed (two stale tests updated to D-1290 and reviewed); browser list 94 passed, 1 flaky, 2 failed under load and passed alone. Tasks ticked in `tasks.md` (done 2026-12-13): AUDIT-COMMENT-FORM, DOC-WINDOWS-UTF8-GUIDE, NAMES-GROUP-ID-FREE-TEXT, AUDIT-IDS-ONLY-IN-SESSION, SESSION-COPY-CHECK-AT-RESTORE-IMPORT, SEED-PLACES-WAIT-MARGIN, DEMO-DEPLOYMENT-USERS-ONE.
- **combined-11 landed (dev 90788951, 2026-12-14): ES-0b one steps hash, old-words check.** Figshare (task/plot-missing-values, PLOT-MISSING-VALUES-RECIPE-FIRST): merged 3f500a5f (2026-12-14; round 3 805d6015, goldens 12dfd2ca; D-1332, D-1333 applied; 79 browser files not run, in FULL-BROWSER-RUN-AFTER-EXPORT-PLAN). Open questions: see the line "Open questions for Eve" below.
- **Answered by Eve 2026-12-13 (ledger D-1311 to D-1314):** 211 (the export is applied again by import; no independent rerun of an audit; O5 (a)); 212 (the date in an audit step's comment is the day only); 213 (Restore and Import run the recipe check on the session's copy); 214 (the demo deployment is for one user: `users: one`). Records and tasks updated; new tasks SESSION-COPY-CHECK-AT-RESTORE-IMPORT and DEMO-DEPLOYMENT-USERS-ONE.
- **Open questions for Eve** (in `FOR_EVE/QUESTIONS.md`): 196 (a hyphen in a table id; open until a small study shows the effect) and 225 (2026-12-14: whether the re-measure should also record the removed sample ids; recommendation B; the samples note stays until answered). Answered 220 to 224 on 2026-12-14: ledger D-1332 to D-1337 (the figshare labels, the ANT(3'') note, the import switch per kind, the samples-removed count, the fingerprints at import, the save at a Reshuffle). Answered 215 to 219 on 2026-12-13: ledger D-1315 to D-1331.
- **Unparked (D-1326 to D-1331):** task/plot-missing-values (tip 179070b1; the rest of its work is in tasks.md); the one-steps-hash branch (task/one-steps-hash, clean; ES-0b); the old-words check (AUDIT-OLD-WORDS-DEV-FAILS).
- **Queue after combined-11:** PLOT-MISSING-VALUES-RECIPE-FIRST (decided, D-1326 to D-1329; waits for question 220); export-as-session (2026-12-14): ES-0 to ES-4 merged (ES-3 with 74733ffc, ES-4 45f4430c; ES-7 check: the failure test patches `_note_import`); ES-5 merged 84f40111; ES-6 in progress (worktree .claude/worktrees/es6-cleanup, branch task/es6-cleanup); next ES-7 (docs and records), then FULL-BROWSER-RUN-AFTER-EXPORT-PLAN; then EXPORT-IMPORT-SWITCH-PER-SETUP (D-1334, worktree import-switch) and METADATA-UPDATE-EXPORT-CONTENT-TEST; open questions for Eve: 196 only (220 to 224 answered 2026-12-14, D-1332 to D-1337). Then the studies, one Opus at a time: MULTI-USER-STUDY, RECIPE-FORM3-FROM-DESIGN, NAMES-STUDY.
- **New tasks (tasks.md, "Added 2026-12-13"):** ES-0b ONE-STEPS-HASH, AUDIT-OLD-WORDS-DEV-FAILS, SEED-PLACES-WAIT-MARGIN; EXPORT-IMPORT-SWITCH-PER-SETUP, SELECTION-EXPORT (timing is Eve's choice), REPORT-AUDIT-TABLE-SAMPLES-REMOVED-CHECK, SESSION-DUPLICATE-BY-AUDIT-STEPS.
- **UML:** StarUML is open now (question 216, C11); UML-AUDIT-RECIPE-RUNS-ALONE can run once the StarUML MCP is reachable (a session restart may be needed).

## OPEN STATE 2026-12-13 (parked for a session restart; superseded by the block above)

**Dev:** c11b9131, pushed to origin (Eve's fork). Landed today: combined-6 (b33e2d6f: BP-S13, BP-S16 to S16c, TB2, NORDIC-NAMES-END-TO-END, AUDIT-ONE-FORM), combined-7 (e58ae075: UTF-8 reads, TEST-DATA-IN-PLACE-1, sort and Excel limits, IMPORT-LEGS-IN-SESSION-EVENT, doc fixes of 2026-12-12, EXPORT-T3-FILE-EVERY-PLOT), DOC-POINTERS-SWEEP-1 (e973ea73), records (16503f5a, f19b72d5, 908e7d20, c11b9131).

**Running, detached (survives the restart):** the whole browser list (97 files, one at a time, qa) on `task/combined-8`, worktree `.claude/worktrees/combined-8`, head a42f0710 = dev f19b72d5 + task/browser-waits be459f3f (AUDIT-SHOWN-STAGE-WAIT, EXPORT-READY-BUSY-WAIT-ROBUST) + task/user-string-pointers 68266158 (USER-STRING-POINTERS-1) + task/doc-pointers-2 57651776 (DOC-POINTERS-SWEEP-2). Loop `bash tmpAI/run8.sh` (pid 3738411); results `.claude/worktrees/combined-8/tmpAI/c8_browser_results.txt` (PASS / FLAKE / FAIL per file, ends with ALLDONE), logs `tmpAI/c8_logs/`. Already done on it: headless suite 18701 passed, 0 failed, 17 skipped, 31 xfailed; all three branches reviewed READY (tmpAI/reports/combined-8_check.md, tmpAI/reports/pointers_2_review.md).

**Next, for the new coordinator session:**
1. When the results file ends with ALLDONE: classify any FAIL (read its log; compare on dev if needed). Check `git -C .claude/worktrees/combined-8 status --short testing/` is empty.
2. If clean: merge `task/combined-8` into dev with `--no-ff` (dev gained only records since f19b72d5; combined-8 does not touch tasks.md or QUESTIONS.md, so no conflict is expected), push origin.
3. A scribe ticks AUDIT-SHOWN-STAGE-WAIT, EXPORT-READY-BUSY-WAIT-ROBUST, USER-STRING-POINTERS-1 and DOC-POINTERS-SWEEP-2 (note: about 268 lines in the studies and records folders were left as history, the coordinator's call; the rules_data_analysis_recipe_structure.md sections 10, 11, 13 still exist, so their 9 pointers stay).
4. Remove the worktrees combined-8, browser-waits, user-string-pointers, doc-pointers-2 (keep `nightly`).

**Eve is answering in FOR_EVE/QUESTIONS.md (uncommitted, her own edits, seen 2026-12-13):** she has written `@eve:` answers under questions 198 to 201 so far. No agent writes in that file and nobody commits it until she says she is done; then her answers go to the ledger (new lines), the answered items leave the file, and any answer that asks a question back ("I do not understand the problem") gets a plain reply first.

**Waiting for Eve** (FOR_EVE/QUESTIONS.md): 206 asked in the chat on 2026-12-13 (missing value in a plot; she asked about the cause and got the answer: plotnine orders the levels by a Python set and a missing value hashes by memory address, so only the place of the missing segment changes, the values are identical; options 1/A explicit missing level recommended); 192 to 205 and 207 to 210 not yet asked one by one (210: a session file that still holds a removed colour setting is loaded unchecked, recommendation refuse).

**Follow-ups (tasks.md):** T3-OVERRIDES-LOAD-CHECK (waits for 210), TEST-DEPLOYMENT-SCRIPT-USERS (waits for 207), UML-AUDIT-RECIPE-ONE-FORM (needs StarUML open with the model), DOC-FIXES-2026-12-12 item (k). Minor, not tasks: the sidebar YAML comments point to "Built differs item 14" of app_features_scoping_guide.md, which fits only half of the comment (items 3 and 17 are nearer); an optional `{dataset: bool}` cache would lower the tier2_steps calls of export_handlers.py back to 3.

**Coordinator note:** tmpAI/coordinator/progress_2026-12-12.md (one screen of state, appended through the night).

## OPEN STATE 2026-12-13 (superseded by the block above)

- **combined-6 landed on dev b33e2d6f (merge of `task/combined-6`) and pushed.** In it: BP-S13, BP-S16, BP-S16b, BP-S16c (Claude helper, on/off and key, deployment keys users, backends, key), TB2 (repeated ids of stacked batches), NORDIC-NAMES-END-TO-END, AUDIT-ONE-FORM. Ticked in `tasks.md` with the landing note. Checks on 14f6c296: headless 18689 passed, 0 failed, 17 skipped, 31 xfailed (`tmpAI/reports/combined-6_check.md`); whole browser list 97 files: 96 passed, 1 passed on retry (`app/tests/test_audit_shown_browser.py`, new task AUDIT-SHOWN-STAGE-WAIT).
- **Waiting for Eve** (`FOR_EVE/QUESTIONS.md`): the missing values in plots; the BLUEPRINT helper without users: one (BP-S16c; TEST-DEPLOYMENT-SCRIPT-USERS waits for it); O13 form 3; the opening blocking other users; questions 192 to 205.
- **Next (open state):** follow-ups AUDIT-SHOWN-STAGE-WAIT, EXPORT-READY-BUSY-WAIT-ROBUST, DOC-POINTERS-SWEEP-1, UML-AUDIT-RECIPE-ONE-FORM, TEST-DEPLOYMENT-SCRIPT-USERS. DOC-FIXES-2026-12-12 stays open (item (k)).
- **combined-7 landed on dev e58ae075 (merge of `task/combined-7`) and pushed.** In it: encoding UTF-8 reads, table folder guard, test data in place (TEST-DATA-IN-PLACE-1), sort and Excel limits, import legs event, T3 file for every plot, doc fixes of 2026-12-12 (DOC-FIXES not ticked: item (k) is open). Checks: headless 18700 passed after the one-reader count fix; whole browser list 97 files: 94 passed, 2 passed on retry (test_exploration_apply_browser, test_export_ready_button), 1 failed (`test_audit_places_browser:165`, a wrong comparison in the test, fixed by 98a02ec3; rerun 5 passed). Tasks ticked in `tasks.md` with the landing notes.

## OPEN STATE 2026-12-12

- `dev` = 22de70da (merge `task/combined-4`), pushed to the fork. Merged in it: register-own-path, restore-own-copy, nordic-chars, recipe-copy-fallback, typed-value-all, tb1-stack-batches (TB1), tl2-lookalike-warn (ID-LOOKALIKE-WARN-1), bp-s15 (BP-S15), bp-s12d (BP-S12d), the export race fix; and 2bcf2655 (the Restore test adapted to D-0317 and D-1252). Tasks ticked in `tasks.md`. Reports: `tmpAI/reports/combined-4_check.md`.
- **combined-5**: landed as combined-6 (see the 2026-12-13 block above).
- **Waiting for Eve (2 questions):**
  1. Missing values in plots, options A to D (the panel recommends an explicit level, last, grey, told in the legend, report and export). Task PLOT-ORDER-MISSING-GROUP-1 (tasks.md); evidence `VIZAPP_RENEWAL/WORKBENCH/STUDIES/B_engine/MISSING_LEVEL_REPRODUCIBILITY.md`; panel `tmpAI/panel/missing_level/`.
  2. The Claude helper on a deployment without `users: one`: refuse to start, or helper off. Task BP-S16c; `tmpAI/reports/bp-s16b_builder.md`.
- **Also waiting for Eve (not new):** BP-S17, TL-W and TB-W.
- **Next:** the next plan B slices (BP-S18 and BP-S20 by their order in tasks.md; BP-S17, TL-W and TB-W wait for Eve).
- **New follow-up tasks (2026-12-12):** BP-S20 notes (helper command length, `DataNotSent` texts); RELEASE-PROFILE-AGENTS-CONFIG; EXPORT-READY-BUSY-WAIT-ROBUST (a load flake); BLUEPRINT-AGENT-BACKEND-KEY-REMOVE (depends on BP-S21).
- **Older blocks below are history.** The block "2026-12-11 evening" is superseded by this one.

## OPEN STATE 2026-12-11 evening (superseded by the block above)

- Date 2026-12-11 evening. `dev` = fc9ed239 (session id-log delete, D-0982, D-0983), pushed to the fork.
- Waiting to merge: task/growth-limits (0a693258) and task/typed-value (d8059bce). Both reviewed and headless-green; the full browser run on the check branch task/merge-check is in progress.
- Being built: task/tmp-retention (test runs must not fill /tmp, a RAM disk; D-1249).
- Waits for Eve: task/tl-batch-design2 (batch tool design) needs her choice of order E and three confirmations (`tmpAI/study/batch_order/report.md`).
- Full browser run of dev 2bb9e800: 4 reds, all rechecked as flakes or passes (`tmpAI/reports/reds_recheck_2026-12-11.md`).
- Records: tasks BP-S12a and BP-S14 done; new open tasks BP-ID-LENGTH-CHECK, CHECKER-GAP-EMPTY-MAPPING (waits for Eve), EXPORT-RACE-FLAKE. Not found in tasks.md: SESSION-DELETE-ID-LOG (id-log delete) and the paths-open task (BP-S15b); not added.

## OPEN STATE 2026-12-11 midday (coordinator 79e13298) (superseded by the block above)

- Merged today into dev and pushed to the fork (D-1208: the coordinator pushes dev after a reviewed merge): variants-nfc 037e5536, dev-reds 1377653f (ledger header counts, D-1206 allowlist, ruff B023), cgmlst-example 975b3046 (D-1203), bp-s16a 9f277564.
- Records: b64ccaf6 (D-1204, D-1205), 730f6519, 7c068afc and 280c8a44 (tasks archive and triage), cfa87402 (decisions consolidated into rule and design files), 960cad4e (D-1207 to D-1210).
- GitHub: comments on fork #93 and #20; institute #4-#6 closed.
- Merged today: 447c085c, 58a60712 (ledger D-1213 to D-1224), b17d9fa1 (TL-BATCH design), 9dd5d9a8 (BLUEPRINT's Validate uses one mechanism, #81 closed), 3044039f (browser reds), 2bb9e800 (BP-S15a).
- Running: a full browser run on dev 2bb9e800 (report tmpAI/reports/dev_full_run_2026-12-11b.md).
- Open for Eve: FOR_EVE/QUESTIONS.md items 154, 155, 156.
- Next, after the run: BP-S12a, BP-S14 (also moves Validate's data check out of HOME's code), BP-S13, BP-S16b, SESSION-DELETE-ID-LOG, HOME-TYPED-VALUE-KEPT-CHECK, SESSION-GROWTH-LIMITS-CONFIG, TEST-RECIPES-STAY-CHECK; TL-BATCH-CONCAT-BUILD after Eve's item 154. Other open tasks of today: BP-FIELDS-PROPOSE-ONLY-EMPTY, ANON-PERSONAL-COLUMNS, BP-AGENT-SESSION-MEMORY-STUDY, BP-HELPER-OLD-PANEL-PROMPT, BP-AMR-KNOWLEDGE-FILE, BP-INSTRUCTIONS-FILE-KEY.
- Questions for Eve: FOR_EVE/QUESTIONS.md items 154, 155, 156 (the #81 box-5 choice is closed by D-1222).

## OPEN STATE 2026-12-11 morning, RESTART (superseded by the block above)

- **Merged into `dev` today:** BP-S12c (429b3a25), restore-log (14c6f67f), test-gaps (d2917d5b). Records commits: e5215ec8, c1f81d47, D-1200 (ledger), and the processed answers D-1201 to D-1203. `dev` head d2917d5b is 172 commits ahead of origin/dev, never pushed: Eve pushes.
- **Parked branches (agents stopped; nothing lost; each needs the step named):**
  1. `task/bp-s16a`, worktree `.claude/worktrees/bp-s16a`, head 69a6c041 (dev merged in, clean). Built: the instructions of BLUEPRINT's Claude helper. Builder report: `tmpAI/reports/bp-s16a_builder.md`. NEXT: a reviewer (the review was stopped before its verdict). The length limit 24,000 is PROVISIONAL and waits for FOR_EVE/QUESTIONS.md item 148.
  2. `task/cgmlst-example`, worktree `.claude/worktrees/cgmlst-example`, commit 9d00be41: invented cgMLST example data (D-1203), `assets/scripts/cgmlst_synthetic_data.py`, `testing/recipes/cgmlst_hamming.data.yaml`, golden entries for baseline.json, join_identity.json and gate_baseline.json. UNCOMMITTED in the worktree: edits to `app/tests/test_cgmlst_upload_start_browser.py`, `app/tests/test_cgmlst_walk_browser.py` and `testing/recipes/cgmlst_hamming.yaml` (the description now says the example data is invented). The builder was running the two cgMLST browser tests; two tests were FAILING when it was stopped. Likely cause: HOME now asks "Replace it or continue" because the recipe has example data (W4b). NEXT: a builder (sonnet/medium) continues in the same worktree: rerun the two browser files under SPARMVET_APP_FEATURES=qa, one process at a time; adapt a test only where it assumed no example data and say exactly what changed; do not change HOME's behaviour; commit; then a reviewer reviews.
  3. `task/variants-nfc`, worktree `.claude/worktrees/variants-nfc`, commit 25b137e8: D-1201 (capitals grouped with lower() after NFC; RULES_VERSION 3). libs/utils and libs/test_lab passed (4153). NEXT: a reviewer (the review was stopped before its verdict).
- **Open questions for Eve:** FOR_EVE/QUESTIONS.md items 144 (rewritten with a use case) and 148.
- **Next work after these:** BP-FIELDS-PROPOSE-ONLY-EMPTY (D-1200); ANON-PERSONAL-COLUMNS (D-1202); BP-S12a, BP-S14, BP-S15a, BP-S13 and BP-S16 from the BLUEPRINT build block in tasks.md; small tasks: DEMO-VETINST-TEARDOWN, QUARTO-TIMEOUT-UNDER-LOAD (seen again today: Quarto export tests time out at load 15 or more and pass alone), BP-S12C-DEPLOY-TEST, TL5B-DESIGN-NOTES.
- **Waiting for Eve:** TL9 and TL7 (TL-W), TL2 (item 144), BP-D1 (StarUML), BP-S17 (texts).
- **Findings to keep:** deleting a table's entity-id field in BLUEPRINT is refused by HOME's structure check (E07, J10); the data check alone does not catch it. The old BLUEPRINT chat panel never loads its instructions file (`blueprint_handlers.py:1870`, a wrong argument); it is replaced at BP-S21. The TL3 hint "Test Lab converts it to UTF-8" is untrue until TL9.
- The block "2026-12-10 evening" below is older; where it says "Running" for task/dev-browser-reds and task/bp-s2, it is superseded by this block.

## OPEN STATE 2026-12-10 evening (superseded by the block above)

- **Done, merged into `dev`, not pushed (Eve pushes):** a23b0281 (encoding refusal names the encoding; id fixes); 09c51540 (a second app process keeps the intake folder of a running view); d104e27f (BP-S10 `utils.recipe_edit`); 28bb4d9b (BP-S1 import boundary test); 1839ca98 and f825bafd (ledger allowlist for the D-1161 relation fix, D-1191); c3df38f1 (D-1184 to D-1190); f35ddb99 and f05a3986 (TEST_LAB design revision 3 and its review fixes).
- **Running:** `task/dev-browser-reds` (test fixes for browser tests broken by the W4a/W5 decisions, in review); `task/bp-s2` (moves `lineage_view` to `utils.lineage_layout`, in review). Reviewers first; merge only with Eve's OK.
- **Next, in order:** Eve's answers to questions 137 to 141 (asked in the chat; Eve wants a ping when needed while she is away); BP-S3 and the later BLUEPRINT slices; UNICODE-NORDIC-STUDY; PLOT-ID-RULE-CONFLICT; LINEAGE-NAMING-SPACING-1; the nightly browser map rebuild (the map is stale).

- **APP RELEASE PUBLISHED 2026-12-10:** release r9 built from dev f6116f2f (licence fixes; D-1127 to D-1131; GitHub mirror release deps-2026-12 deleted with its tag). Smokes: linux zip, uv way, image runs 1-7 PASS; Windows zip not smoked this round (passed in round 5); licence content checked in each zip and the image. Report `tmpAI/reports/deploy_simple/release_r9_build.md`. Published on Eve's fork as GitHub release demo-0.1.0 (Latest; target f6116f2f; windows, linux and source zips, SHA256SUMS.txt; source zip hash verified): https://github.com/evezeyl/SPARMVET_VIZ/releases/tag/demo-0.1.0
- **Branches:** fork and institute `dev` and `main` in sync after PRs #95 (fork), #17 and #18 (institute); docs-pages published on both (https://norwegianveterinaryinstitute.github.io/SPARMVET_VIZ/).
- **Open list, in order:** (1) Eve pushes r9 to Docker Hub (0.1.0 and latest there are r8; r8 lacks the licence fixes and the logo notice); (2) Galaxy stage 3 (#93); (3) BLUEPRINT-TESTLAB-STUDY-1 `[opus/high]`, waits for Eve's go; (4) RELEASE-UI-POINTS-1 `[sonnet/medium]`; (5) CYTOSCAPE-LAZY-1 `[sonnet/low]`; (6) DOCS-PAGES-QUARTO-PIN-1 `[haiku/low]` (optional, a one-off Quarto API failure on 2026-12-10); (7) clean old worktrees and caches (`.claude/worktrees/`, `/tmp` scratch on tmpfs).
- **Done today:** UPSTREAM-SYNC-1.

## OPEN STATE 2026-12-10 (superseded by the block above; kept until the next move to the archive)

- **Release done 2026-12-10:** dev a23e59fe (task/mirror-names: two mirror asset names in `release/chromium.toml` fixed, the upload script refuses names GitHub would change, a test checks it) and 070f5d4e (task/release-docs-audit, merged). GitHub release `deps-2026-12` published (47 assets, hashes match the pins, DejaVu font included). Release r8 built from dev a23e59fe: linux full zip, windows full zip, source zip, image `sparmvet-demo:r8`; smokes linux zip, uv way and image 1-7 PASS; second source proven for libdrm2 and libgbm1. Report `tmpAI/reports/deploy_simple/release_r8_build.md`; artefacts in `~/.cache/sparmvet_scratch/release_r8/` (not in git). Issue #90 closed (D-1089); #93 commented, stays open.
- **Tasks marked done:** RELEASE-SMALL-1, RELEASE-R5-FIXES-1, DOCKER-RELEASE-1 (`.claude/tasks/tasks.md`, section Deployment).
- **Open, next:**
  - Galaxy stage 3 (#93: registry push by Eve, CI release workflow).
  - UPSTREAM-SYNC-1 `[sonnet/low]`: pull request from the fork to the institute `dev`.
  - BLUEPRINT-TESTLAB-STUDY-1 `[opus/high]`: waits for Eve's go.
  - FOR_EVE item 75: Docker push (Eve).
  - RELEASE-UI-POINTS-1 `[sonnet/medium]` (new): small UI points from the final browser test (reason box narrow, Compare plot titles cut at 1600 px, long restore notice, docs favicon 404, raw key:value lines in the Info panel, no "ready" line in the start text).
  - CYTOSCAPE-LAZY-1 `[sonnet/low]` (new): load Cytoscape only when BLUEPRINT is on.
- **Cleanup open:** old worktrees and caches under `.claude/worktrees/` and `/tmp` scratch (RAM: `/tmp` is tmpfs); owner to decide on the old worktrees listed in the 2026-12-01 block.
- **Machine:** nothing running; the coordinator's 30-minute timer is off.

## OPEN STATE 2026-12-06 evening (before the demo of 2026-12-07) (superseded by the block above; kept until the next move to the archive)

- **Merged into `dev` today (2026-12-06), Eve's OK; hashes from `tmpAI/coordinator/progress_2026-12-05.md` (UPDATE 17 to 62; a hash not listed there is in `git log`):**
  - demo-fixes 14ac1856 (demo fixes after the rehearsal; cheat sheet kept at dev's version); cgmlst-upload-start 577569a6 (cgMLST: two files uploaded at the start, no example data); figshare-audit-timeout 466ee638 (wait 60 s for the figshare Audit switch); deployments-user-dir 7df7304d (six deployments: user_data `USER_DIRECTORY/`).
  - bundle-reimport f6407601 (import of an export bundle; minor gaps in BUNDLE-IMPORT-GAPS); figshare-panel-wait e2f1b188 (test wait for the figshare lineage panel).
  - exploration-apply dc90359a (Exploration Apply updates the preview; the view key read the hidden selector).
  - template-change-notice 21166120 (the notice of a changed template, D-1060 to D-1062; D-1062 session = template content + main data).
  - source-view-session b038241a (Source view for a partial upload; the waiting block shows the held files).
  - session-label-kept (hash in git log; Eve OK: the label is kept, "Name saved.").
  - session-list-on-choice (hash in git log; D-1058: the session list on template choice; Continue = Restore; older-version mark).
  - dev-green (hash in git log; dev headless green: 16020 passed).
  - report-pdf-layout aaf2c09a and cgmlst-walk aaf2c09a (one merge commit; the PDF layout of the export report; cgMLST walk and the result-line rule).
  - bundle-import-session (hash in git log; D-1053: an imported bundle becomes its own session).
  - cheatsheet (hash in git log; `FOR_EVE/DEMO_CHEATSHEET.md` is Eve's version with her comments done).
  - restore-after-reload b314fd4c (merged, Eve OK; a test/harness problem, no app bug: Audit mode after Continue).
- **Not pushed:** all of the above. Eve pushes `dev`.
- **Waits for Eve:** nothing blocking the demo. Questions in `FOR_EVE/QUESTIONS.md`. Open decisions in `tasks.md`, section "From the demo rehearsal and the demo day, 2026-12-05 and 2026-12-06": DATA-CHANGED-LINE, PLOT-ID-RULE-CONFLICT (D-0771 against X5 and rules section 8).
- **Pie report (outside the repo):** `/home/evezeyl/Documents/Insync/gdrive/OBSWORK/20_GITS/_SPARMVET_VIZ_BASELINE/discussion/report/report.html` (round 4 done; Eve's review notes in `discussion/notes/`). The 64 CRAN packages and renv for it were installed; Eve kept them.
- **Found, not done (tasks.md, section of 2026-12-06):** RESULT-LINES-REST, EXPORT-PROGRESS (the export blocks the app 60 to 85 s), RESTORE-TWICE-AUDIT, CGMLST-ISOLATE-TABLE (after the demo, D-1063), METADATA-UPDATE-ID-CHECK-SKIPPED, NIGHTLY-BROWSER-RUN (after the demo), BUNDLE-IMPORT-GAPS, TEMPLATE-NOTICE-DOCSTRING.
- **Leftover processes:** agent Shiny apps from the worktrees of Dec 4 and Dec 5 are still running; the kill was refused by the classifier; Eve is told. `USER_DIRECTORY/` holds Eve's own app data (port 8002); no test writes there.

## OPEN STATE 2026-12-04 (moved to `.claude/logs/handoffs/archive/handoff_archive_2026-12-04.md` on 2026-12-06)

## OPEN STATE 2026-12-03 (read this first; newest before 2026-12-04)

- **Merged to `dev` 2026-12-03 (today's list):** f5d9d55c (flaky lane), 3f06c6ae (W8, version refusal), f5a50a53 (gate-gap wording), 22c8a395 (ledger format fix); also 0ee43ea9 (ledger history start, D-1042), 0062b659 (test isolation), 1b96bddb (W7).
- **Merged to `dev` 2026-12-03, a3be3f10:** W4a (SESSION-SANDBOX; review: headless 15722 passed, 0 failed; 17 browser files 100 passed). Old sessions deleted (D-1024, D-1045; 20 sessions of formats 7 to 9, their logs, the indexes, the old store folders).
- **Merged to `dev` 2026-12-03, 888ea755:** W4b (SESSION-W4B-EXAMPLE-DATA, example-data file; review fixes F1 to F5: example data not called an upload, a Data Import test race, the restore refusal asserted again, scripts skip `.data.yaml`, a bootloader test).
- **In build 2026-12-03:** W6 [opus], branch `task/w6-pipeline-handoff`, worktree `.claude/worktrees/w6-pipeline-handoff`; report `tmpAI/reports/w6_builder.md` in that worktree.
- **Merged to `dev` 2026-12-03:** `task/testing-layout` as 7eb47292 (testing/ layout B, D-0870 to D-0876, D-0801; review MERGE, `tmpAI/reports/testing_layout_review.md`). Full browser list on the branch: 520 passed, 10 skipped, 2 xfailed, 3 failed, 1 error. Two failures fail the same way on dev before the merge (`test_home_return_state_browser::test_exploration_source_table_and_a_folded_data_panel_come_back`, `test_export_ready_button::test_the_same_value_set_again_after_a_user_space_switch_greys_the_button_again`): task HOME-BROWSER-PREEXISTING-2. Two others passed on rerun (load flakiness, not proven).
- **Merged to `dev` 2026-12-03:** `task/identical-upload` as cacc7389: an upload byte-identical to the metadata in use is refused, nothing written (D-1020); an earlier version is accepted as a change back, rerun and recorded (D-1021); a table that reads the metadata's file is refused the same way (the builder's reading of D-1020, PROVISIONAL). Tests 94 passed.
- **Merged to `dev` 2026-12-03:** `task/testing-followups` as 8c910a5f (TESTING-LAYOUT-FOLLOWUPS: stale paths fixed, D-0872 optional deployment key `listed_data_analysis_recipes` built, dependency index regenerated). The D-0872 list is used only in `testing/deployments/202612_demo_deployment.yaml`.
- **Merged to `dev` 2026-12-03:** `task/zip-limits` as a4f3bfce (SESSION-ZIP-LIMITS-CONFIG, slice Z): session and bundle import refused above 500 MB zip and 2048 MB unpacked, both set in the deployment file (names PROVISIONAL); the export warns above 500 MB and still delivers (D-0972, D-0973, D-1004). Tests 22239d59.
- **Merged to `dev` 2026-12-03, 7ea4dd85:** `task/app-version` (SESSION-WORKSPACE-BUILD slice W1: app, polars and plotnine versions and the commit recorded; Restore refused on another app or engine version, D-0961, D-0956). Before the demo (2026-12-07, D-1046; D-1010).
- **Merged to `dev` 2026-12-03, 88376d40:** `task/flat-copy` (SESSION-WORKSPACE-BUILD slice W2, D-0954, D-0975, D-0977): every HOME view runs the session's own flat copy of its template (`app/modules/flat_recipe.py`, `recipe_copy.py`); session format 9; export audit recipe `<id>_audit`. First review FIX FIRST, fixed in 96b88886 (two sessions of one template on the same data: the export refuses plainly, each session named by label, id and time; remedy = delete the session, D-0962). Second review MERGE: headless 15675 passed, 5 skipped, 31 xfailed; browser 10 files 68 passed, 4 skipped (`tmpAI/reports/flat_copy_review2.md` was in the removed worktree; the verdict is in this line). Minor, not built: `ensure_register` at `app/handlers/home_theater.py:2196` would show a misleading notice if it raised DuplicateSessions (normally not reached); `.claude/design/home_audit_what_is_true_now.md:73` still has the old 'kept copy' wording; the UML still names `_audited.yaml` (needs StarUML).
- **W8 merged 3f06c6ae (was built, not reviewed):** branch `task/version-refuse`, worktree `.claude/worktrees/version-refuse`, commit d2ec371a (from dev 88376d40): a session of another app, polars or plotnine version is refused at import before anything is written and when the view opens it (HOME runs nothing, the card shows Delete); a session without recorded versions keeps its warning (question 66). Builder report: `tmpAI/reports/version_refuse_builder.md` in that worktree. NEXT: a reviewer (diff + full headless suite + session/export browser files under qa), then merge.
- **Lint fix merged `dev` ebf525d6 (2026-12-03):** ruff B017 at `app/tests/test_zip_limits.py:107,111`; the two zip-limit tests name the exceptions they expect; ruff check clean (task LINT-ZIP-TEST-B017).
- **Answered 2026-12-03 (FOR_EVE items 60, 62, 63, 66, 68; ledger D-1022 to D-1027):** the example-data file is `<template id>.data.yaml` (W4, W5, W6 unblocked); the session zip carries the template copy now (task SESSION-ZIP-CARRIES-COPY); W4 raises the session format to 10 and an agent deletes the earlier sessions; a session without recorded versions is refused (W8-REFUSE-UNVERSIONED, in build on `task/version-refuse`); every template, fixture and test-data folder must work under the new mechanism (TESTING-NEW-STRUCTURE-ALL). Direction decided, details open: BLUEPRINT sessions and export of a validated recipe (item 64, D-1025; BLUEPRINT-SESSIONS-DESIGN).
- **Waiting for Eve:** FOR_EVE item 73 (six W7 choices, not blocking).
- **Open for Eve:** no other blocking item today. 70 a and 71 a answered 2026-12-03 (D-1034, D-1035; the readings that follow are D-1036, PROVISIONAL). Section 7 (nine items, all still open). W7 is unblocked (61 answered, D-1028); 61 question 2 is D-1029 (after the demo); 65 is deferred to the BLUEPRINT redesign; 67 and 69 are answered (D-1031 to D-1033). Study: `.claude/design/studies/template_versioning_2026-12/`.
- **NEXT, in order (D-1010: all HOME and GALLERY before the demo 2026-12-08; what is not merged by Monday 2026-12-07 stays on its branch; fall-back tag demo-1-minimum):** (1) W8, W7 and test isolation are merged (3f06c6ae, 1b96bddb, 0062b659); (2) W4a merged (a3be3f10; the store goes, the session folder holds its copies, D-1034); merged: W4b (888ea755); in build: W6 on `task/w6-pipeline-handoff`; next: W6 review and merge, then the two small tasks (HOME-TEMPLATE-HEADING-TEST, DELETE-OPEN-SESSION-STEPS, sonnet), then W5 `[opus/high]`; then the full run on dev on Sunday; demo Monday 2026-12-07 (D-1046); (3) D-0981 (the session export carries the template copy and the TSV data; question 62); (4) at the end of the build the full suite on dev (all headless and the whole browser list, `assets/scripts/list_browser_tests.py --browser`), shown to Eve before she tests on Saturday. Testing rule (D-1011, D-1014): builders test what they touched, reviewers do not rerun the builder's runs, a shared component is tested once. Briefs say: run pytest in the foreground and wait for any other pytest first.
- The 2026-12-02 block below is older; its "in build" bullet (testing/ move) is done now.

## OPEN STATE 2026-12-02 (records block; earlier)

- **Merged to `dev` today:** the flaky browser tests (`task/flaky-and-range`, 60ff01ac); the contributing guide and the issue templates (da8b1986); the Q7 housekeeping, sites 2 and 3 (5bdb1ed1); the smoke-test waits (`task/smoke-accordion`, 2bdb1cf7); the UML verification commits (8f614b60, ca4d5126, f4f460fd, 68566771, ecc023ef, b7b20f89, 0bc09e6a).
- **Merged 2026-12-02, 48c96cb3:** `task/home-return-state` (question 37, D-0938): HOME keeps its controls when the user returns from another space. Review verdict MERGE (`tmpAI/reports/home_return_review.md`); three browser tests are flaky in a batch (task HOME-FLAKY-IMPORT-EXPORT-1). **For Eve:** "All rows" and the folded data panel now also survive a change of recipe (not in the docs; harmless per the reviewer). Keep them, or reset them at a recipe change?
- **Item 18 decided 2026-12-02 (D-0954, option c):** the session works on its own copy of the recipe; the recipe list is the templates; a notice when the template changes ("Keep my copy" or "Start a new session on the new template"). Build (task SESSION-WORKSPACE-BUILD) planned before the demo (D-1010, see the next line). Open points: (i) an imported session from another app or engine version: warn or refuse; (ii) an "update to the current recipe" button (FOR_EVE item 29, blocks S7).
- **D-1010 (2026-12-02, Eve, "all home and gallery before demo please"):** all decided HOME and GALLERY work is built before the demo (Tuesday 2026-12-08), including S7 and the session-workspace build (D-0954 to D-1009). Order: S7, Z, W1, W3, W2, W4, W6, W5, W7, W8, one after another; Gallery work in parallel. Not reviewed and merged by Monday 2026-12-07 stays on its branch; the fall-back `demo-1-minimum` stays.
- **Merged 2026-12-02, 9428f3f2:** `task/join-tag-order` (D-0948; branch head 38b10145, built f443f883; review MERGE, `tmpAI/reports/join_tag_order_review.md`). **For Eve to confirm:** (1) as-of joins are not marked (builder's choice); (2) full and cross joins are marked though they never remove rows (conservative).
- **Merged 2026-12-02, 61f24f1c:** the session chain `task/session-d5` (S3, S6, S6b, S9, S10, growth limits as deployment settings; the disk-recipe button removed, D-0959). Review `tmpAI/reports/session_d5_review.md`. Growth numbers 1/3 GB and 5/10 sessions are replaced by D-0994/D-0997 (10 GB, 20 sessions; SESSION-GROWTH-LIMITS-CONFIG still open). The zip without data bytes is replaced by D-0981 (SESSION-WORKSPACE-BUILD).
- **Merged 2026-12-02:** the design page `task/session-workspace-design` (`.claude/design/session_workspace.md`, `session_register.md` format 8); merge hash not recorded here, see git log.
- **Merged 2026-12-02, ee79c7d9:** `task/short-row` (SHORT-ROW-REFUSE, D-0965).
- **Merged 2026-12-02, 72d26409:** `task/join-tag-not-followed` (HOME-JOIN-TAG-NOT-FOLLOWED, D-0998).
- **Merged 2026-12-02, 9eac5d6d:** `task/session-s7` (S7, the metadata update; review MERGE, `tmpAI/reports/session_s7_review.md`, 15788 passed headless, smoke set passed; D-1017 to D-1019 fixed before the merge). Open: UML for S7, the Gallery converter removal and the word "data analysis template" (UML-SESSION-S7-GALLERY-1); an identical upload is told but not written (waits for Eve, SESSION-S7-IDENTICAL-UPLOAD); demo registers made before D-1018 are refused as other data, the user deletes them (D-0962).
- **Merged 2026-12-02, 4b0d27cb:** `task/gallery-info` (GALLERY-INFO-VIEW-1, GALLERY-INFO-LIKE-HOME: the Gallery info panel like HOME; contact and source_url required by GP08; converter `convert_gallery_examples.py` removed; `gallery_add_info.py` added).
- **Merged 2026-12-02, 1403548a:** W3, the HOME left panel renamed "Data analysis templates" (SESSION-WORKSPACE-BUILD, W3 part done).
- **In build 2026-12-02:** the testing/ layout move (RECIPES-CONSOLIDATE-ST22 PART 2, slices 3-7) on `task/testing-layout`, worktree `.claude/worktrees/testing-layout`, from dev 9eac5d6d. Then SESSION-WORKSPACE-BUILD: Z, W1, W2, W4, W6, W5, W7, W8.
- **Worktrees removed 2026-12-02** (merged and clean, per the coordinator): engine-read-wrap, gallery-info, home-return-state, join-tag-not-followed, join-tag-order, session-d5, session-s10, session-s3, session-s6, session-s7, session-s9, session-workspace-design, short-row, w3-templates. Not re-checked by the scribe.
- **Blocked:** UML-PNG-EXPORT. StarUML hangs on a file dialog opened by `project:export-diagram-to-png`; Eve must dismiss it. Open point: M691 says not to regenerate the pictures before the licence (trial watermark). Eve to confirm.
- **Waits for Eve (`FOR_EVE/QUESTIONS.md`):** new items 38 to 43 (Gallery picture fingerprints, the label "Method source", the right panel after a round trip, the "Step to create" switch after a round trip, a typed value lost after a round trip, the "10 G" reading). Items 4 (times: local with offset or universal time) and 7 (test error types, site 1) carry the coordinator's answer and wait for her.
- **Tasks added today** (section "From Eve's answers in FOR_EVE/QUESTIONS.md, 2026-12-02" of `tasks.md`): EXPORT-AESTHETIC-OVERRIDE-LEFTOVER, HOME-PLOT-COLLAPSE-TRACK, UML-PNG-EXPORT, Q7-EXPECTED-ERROR-HOUSEKEEPING.
- **Ledger:** D-0931 to D-0939 are in; the superseded line for D-0502 (replaced in part by D-0938) is added.

## OPEN STATE 2026-12-01 night — PARKED for Eve's updates (scribe; read this block first)

**2026-12-02, merge 60ff01ac:** `task/flaky-and-range` merged (three flaky browser tests made deterministic, range-line browser test); full check of `dev` (c21757d9) GREEN (headless 15591 passed; browser 503 passed, 1 flaky failure, now fixed; `tmpAI/reports/dev_fullcheck_2026-12-02.md`); new question 37 in `FOR_EVE/QUESTIONS.md` (should "Table to view" survive a visit to another space; waits for Eve). **2026-12-02 update (scribe, current state):** `dev` at 25410a01, with everything merged tonight: `task/audit-followups` (9f1e0475), the lineage legend (0beda68b), `task/tests-batch` (eb6ea30d: flaky tests, the value before "+ Add", D-0915), `task/gallery-small` (cc32e493), `task/data-checks` (a220bdfa: `check_recipe_ids.py`, D-0923), `task/filter-dialog-words` (c21757d9), and the documentation review D-0930 (98112d63, 5c3ceae4, 25410a01). The full check of `dev` is running (report `tmpAI/reports/dev_fullcheck_2026-12-02.md`). The session chain S3 to S6 to S10 to S9 to D5 (tip `task/session-d5` 5e0092a7) waits for Eve's question 17; EXPORT-BASELINE-AND-HASH waits for the session chain; S7 waits for questions 17 and 26 to 29. Open questions 1 to 36 are in `FOR_EVE/QUESTIONS.md`.
- Demo Monday 2026-12-07 (D-1046). Build order W4a, W4b, W6, W5 continues in full; Eve works on the demo plan.

**Where things stand.** Eve stops all sessions for updates. `dev` head e84bfcc6 (the scribe's record commit is MADE: e84bfcc6). Fall-back tag `demo-1-minimum` (7d8c361f, local, not pushed). Demo: Monday 2026-12-07 (D-1046). HOME and GALLERY only; BLUEPRINT and TEST_LAB are on hold (D-0896, D-0848).

**Read next:** the coordinator note `tmpAI/coordinator/progress_2026-12-01.md` (not in git) and `FOR_EVE/QUESTIONS.md` (cleaned: 7 open questions, none blocking; deferred list; answered index).

**FIRST WORK for the next session, in this order:**
1. Check `.claude/design/current_limits.md` and `.claude/design/home_audit_what_is_true_now.md` against today's merges (audit entry: Confirm and add per place, removal per place, right panel per tier, audit log in the app folder (801bd68c); stored file names with the recipe id (de9fbdb6); range line (28df5dd1); lineage colours and source/figure nodes (d49e31e8)) and fix them.
2. In `FOR_EVE/QUESTIONS.md` "Deferred", remove HOME-PLACE-ACCORDION-1 and HOME-AUDIT-LOG-MARK-1 (done in 801bd68c).
3. `task/lineage-legend-once`: add the hover outline (LINEAGE-HOVER-OUTLINE-1, D-0926), merge dev, review, merge.
4. `task/audit-followups`: full review from the start (the earlier one was stopped), then merge.
5. Full check of dev (headless and the whole browser list, about 2 h).
6. The `testing/` move, last.
7. Then RECIPE-ID-CHECK-SCRIPT-1, GALLERY-INFO-LIKE-HOME-1, GALLERY-VIOLIN-TRIM-BOX-FILL-1, USER-GUIDE-METADATA-COMPLETE-1, CGMLST-TITLE-1.
Note: a builder's stray background test script may have been left (`/tmp/claude-1000/run_af.sh`); ignore it.

**Merged to `dev` today, in order:** 0acc8ab5 (lane R checks), 0d20a27f (lineage items, source read-only), 707a564a (Gallery review), 1638ec44 (Gallery data script), 3fc5229a (ledger and debug fix), fd1b8c7d (Gallery steps, tags, log2), 06bc9ec2 (smoke selector), 801bd68c (audit entry redesign and audit log), d49e31e8 (lineage colours), de9fbdb6 (stored file names per recipe), 1666e83e (ledger format), 28df5dd1 (range line).

**PARKED branches (not merged; each has its next step):**
- `task/audit-followups`, worktree `.claude/worktrees/audit-followups`, head a16559f3, with `dev` de9fbdb6 merged in. Eight follow-up items built. NEXT: full review (headless with `-n 2`; browser list in `tmpAI/reports/audit-followups_builder.md`), then merge. Eve answered the column-drop question: refuse (D-0927).
- `task/lineage-legend-once`, worktree `.claude/worktrees/lineage-legend-once`, head 4423d0fc. NEXT: add the hover outline (LINEAGE-HOVER-OUTLINE-1, D-0926), merge `dev`, review, merge.
- Worktree kept for Eve: `.claude/worktrees/gallery-review` (compare page `tmpAI/gallery_review/compare.html`; its branch is merged).

**Next, in this order:** (1) full check of `dev` (headless and the whole browser list, about 2 hours) after both parked merges; (2) the `testing/` move (Q-050 a, D-0895), last, when no branch is open; (3) RECIPE-ID-CHECK-SCRIPT-1 (D-0923); (4) GALLERY-INFO-LIKE-HOME-1, GALLERY-VIOLIN-TRIM-BOX-FILL-1, USER-GUIDE-METADATA-COMPLETE-1, CGMLST-TITLE-1. RECIPE-ID-DEPLOYMENT-TYPE-1 (D-0924) after the demo unless Eve says otherwise.

**Waits for Eve** (all in `FOR_EVE/QUESTIONS.md`, section "Open questions", 21 items). BLOCKING the merge of `task/session-s6`: item 17, Restore on an edited recipe (D-0721; the coordinator recommends option a for the demo with its two conditions built first, then S6b after the demo). Not blocking, added 2026-12-01: item 18 session format number (no raise recommended); item 19 damaged recipe copy at Restore (refuse once only after S6b); item 20 `check_recipe_ids.py` on a differing id (no recommended); item 21 which folders the pre-merge routine passes (name them in the routine). Earlier items: deleting a session and the stored files other recipes use (D-0914 note); session names and numbers (PROVISIONAL); Gallery after HOME; times with offset; small authorizations (Q-031); test machine limits (Q-040); test error types (housekeeping); Gallery info fields (item 8, blocks GALLERY-INFO-LIKE-HOME-1); which deployments load Blueprint (item 9); growth warning limits (item 10); Restore and Delete per audit (item 11); lookup through the index (item 12); HOME reopens the last session after a reload (item 13, closed: D-0950, the user always presses Restore); the tag format of a joined table (item 14); session names and refusal of old files (item 15); wording for ids that differ by capitals or spaces (item 16).

**Process notes.** Worktree tests need `PYTHONPATH=$PWD:$(ls -d $PWD/libs/*/src | paste -sd:)`, because the venv's editable installs point at the main checkout. After every ledger edit run `PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_decision_ledger.py -q`. One full test run at a time on this machine (`-n 2`). The ledger header total is now 927 (EVE 909); the scribe could not run that test (no shell), so it must be run first thing.

**Not touched today, owner to decide:** old worktrees `check-demo1`, `nightly`, `one-python`, `formula-d`, and the two outside the repo, `SPARMVET_VIZ_wt_bp_dup` and `SPARMVET_VIZ_wt_id_across`.

**Records changed by the scribe tonight (committed in e84bfcc6):** `.claude/knowledge/decision_ledger.md` (D-0923 to D-0927), `FOR_EVE/QUESTIONS.md` (cleaned), `.claude/tasks/tasks.md` (merged tasks marked done; three new tasks), this handoff. Not checked: the design pages `current_limits.md` and `home_audit_what_is_true_now.md` against today's merges (the audit entry, the range line, the lineage colours). A contradiction there is open.

- 2026-12-01 evening (ledger D-0914 to D-0922, Eve's answers to FOR_EVE/QUESTIONS.md Blocking items 1-9): open with Eve: item 1 mechanism of the unique recipe id, item 2 range line cause, two points of the lineage legend (red editability, hover and focus); new tasks in tasks.md "From Eve's evening answers ... 2026-12-01".
- 2026-12-01 (ledger D-0896 to D-0913, Eve's answers to FOR_EVE/QUESTIONS.md Blocking items 1-11): build HOME and GALLERY only; new tasks in tasks.md "From Eve's answers ... 2026-12-01"; items 1, 4, 5 still open with Eve.

- 2026-12-01 (ledger D-0895, Eve): all big HOME and GALLERY changes are built before the demo (Tue 2026-12-08), each merged into dev when reviewed; fall-back tag `demo-1-minimum` (dev 7d8c361f). Blocking questions are at the top of `FOR_EVE/QUESTIONS.md`.

## OPEN STATE 2026-12-01, running branches and what waits for Eve (scribe, read first; newest)

- BUILT, IN REVIEW, NOT MERGED: `task/lane-r-checks` (head 9238d648; METADATA-DUPLICATE-IDS-REFUSED, VIRULENCE-GENES-SHAPE, METADATA-UNUSED-REFUSED; PLOT-FILES-PER-RECIPE hazard tests only). Report `tmpAI/reports/lane-r-checks_builder.md`.
- BUILT, IN REVIEW, NOT MERGED: `task/gallery-review` (head 58cc4dbe; GALLERY-TEXT-REVIEW, GALLERY-AXES-STUDY-1, GALLERY-CHART-TYPE-1, VISUALS-AXES-LABELS-1). Pictures NOT applied; the picture-key tests fail until Eve says yes. Report `tmpAI/reports/gallery-review_builder.md`.
- STARTED: `task/lane-h-lineage` (Lane H). Full-join study done (b65bd282); H-9 waits for Eve.
- AUDIT BATCH (earlier today): `task/audit-entry-redesign`, must merge by Friday 2026-12-04 18:00 or move after the demo.
- ANSWERED (the old "WAITS FOR EVE" list named a section 0b that `FOR_EVE/QUESTIONS.md` no longer has; the answers are in the ledger): H-9 = D-0897; H-10 = D-0914, D-0923, D-0924 (the PLOT-FILES build is merged, de9fbdb6); H-11 = D-0905, D-0906, D-0918; H-12 = D-0900 to D-0904; figshare start tab = D-0907; cgMLST = D-0907 to D-0910; D-2 = D-0911; D-3 = D-0912; D-4 = D-0913. The lineage answers of the night are item 3 of the answered index (D-0925, D-0926).
- OPEN, with a question in `FOR_EVE/QUESTIONS.md`: open item 3 (Gallery after HOME, D-0580); item 8 (Gallery info fields, D-0917); item 9 (which deployments load Blueprint, D-0848 and D-0884).
- LOST QUESTIONS, RECOVERED (the cleanup of commit e84bfcc6 had removed them; texts from git): Q-050 d = map colours, ANSWERED D-0898 (refined D-0916, D-0925, D-0926); Q-050 f = range line, principle D-0915, the cause and fix OPEN as task RANGE-LINE-CAUSE-1 (merged 28df5dd1); N-1 = D-0877 (answered); N-6 = D-0895 and D-0892 (answered); N-2 to N-5 = questions 13 to 16 in `FOR_EVE/QUESTIONS.md` (open, non-blocking). Listed in the answered index of that file.
- SESSION S3 (branch `task/session-s3`, cdd9543b, not merged): open questions 10 (growth warning limits and words), 11 (Restore and Delete per audit), 12 (lookup through the index), in `FOR_EVE/QUESTIONS.md`; none blocks the demo.
- WAITS FOR EVE, sessions S9, S10 and D5 (branches `task/session-s9` 066eebf4, `task/session-s10` 5378ce2c, `task/session-d5` 5e0092a7, none merged): questions 22 to 25 (zip contents, id log at deletion, finding old id logs, old id log names) do not block the demo; questions 26 to 29 (the metadata update) BLOCK SLICE S7 and the S7 part of D5 (e). D5 (b) refused by D-0712; D5 (c) answered by S5 (D-0720); D5 (d) built by S1 (answered index of `FOR_EVE/QUESTIONS.md`).
- WAITS FOR EVE, 2026-12-02: question 30 in `FOR_EVE/QUESTIONS.md` (wording of an empty text in the Filters dialog, HOME-MISSING-WORDS-1, D-0865; branch `task/filter-dialog-words` 1832a6f5, not merged; does not block the demo).
- OPEN, NOT A QUESTION: the docstring of `compute_optimisation_layer` (`libs/viz_factory/src/viz_factory/plot_config_resolver.py:445-446`) still says "same logic as the legacy _auto_adjust_axis_labels()", though the builder reported it fixed. A code fix for a builder.
- RECORDS UPDATED today by the scribe: `.claude/design/plot_config_cascade.md`, `.claude/rules/rules_viz_factory.md` (section 4 axis rule, default titles marked not merged), `.claude/design/current_limits.md` (title line, not merged), `.claude/tasks/tasks.md` (Lanes R, G, H).

## OPEN STATE 2026-12-01 (earlier today)

- ANSWERED by Eve (FOR_EVE/QUESTIONS.md answers H-1 to H-8 and D-1): ledger D-0886 (H-1 audit entry redesign and audit log before the demo, option a, the fall-back is the commit "1. DEMO Minimum demo ready"), D-0887 (H-2 full join: a study now, then her decision), D-0888 (H-3 duplicated metadata id: the file is refused), D-0889 (H-4 virulence: identity and coverage first, else one row per id with the unique genes as a string), D-0890 (H-5 one place at a time, then several places chosen; LINEAGE-SELECT-SHOW-1 and HOME-CHOSEN-SEVERAL-1 not built), D-0891 (H-6 withdrawn, D-0810 stands), D-0892 (H-7 the data science and statistician panels choose the axes; labels human readable; timing vs D-0830 to confirm), D-0893 (H-8 the filter form stays in the Filters panel; HOME-STEP-BAR-FORM-IN-BAR not built). D-1 answered by D-0882 (agents may read USER_DIRECTORY, read only).
- STARTED (coordinator's brief, 2026-12-01; to check with `git worktree list`): (1) the batch audit entry redesign and audit log, branch `task/audit-entry-redesign`, worktree `.claude/worktrees/audit-entry-redesign`; it must merge by Friday 2026-12-04 18:00 or move after the demo. The start of the audit log build lifts the wait on the quotas (D-0682); the new file names that refuse existing sessions (D-0823) are accepted. (2) Lane R, recipe check and stored files (METADATA-DUPLICATE-IDS-REFUSED, VIRULENCE-GENES-SHAPE, and the rest of the lane), branch `task/lane-r-checks`, worktree `.claude/worktrees/lane-r-checks`.
- Records done today: DEMO-NO-BLUEPRINT marked done (merged 7d8c361f). Branches deleted after merge and listed in `.claude/logs/branches_deleted.md`: task/demo-no-blueprint, task/cgmlst-recipe, task/demo-best-hit, task/demo-plan. Lane H: HOME-RIGHT-PANEL-OPEN-1 and HOME-PLACE-ACCORDION-1 are done inside the audit entry batch (D-0779). Lane G (Gallery) may start after the two batches.
- WAITS FOR EVE: Q-050 a (testing move; D-0895 moves it before the demo); Q-050 d answered D-0898; Q-050 f answered in principle D-0915, cause open (RANGE-LINE-CAUSE-1); D-2 confirm (the isolate shape built without a new action); D-3 (the public home for the community part of demo session 2); D-4 (contributing guide, issue templates, tests); the figshare start tab (answered D-0907); the cgMLST open points (answered D-0907 to D-0910); N-1 answered D-0877; N-6 answered D-0895 and D-0892; N-2 to N-5 open as questions 13 to 16 (non-blocking) of `FOR_EVE/QUESTIONS.md`. Lane G the axes and chart types after D-0892 timing confirmed.
- NEXT: the full-join study (LINEAGE-FULL-JOIN-FOLLOW-1, `[opus/high]`, study first, D-0887), then the Gallery lane (GALLERY-TEXT-REVIEW first) after these two batches; then Eve's decision on the full-join solution before or after the demo.

## OPEN STATE 2026-11-30, Blueprint out of the demo (records of Eve's message, read first; newest)

- DISPATCHED: DEMO-NO-BLUEPRINT `[sonnet/medium]`, builder in worktree `.claude/worktrees/demo-no-blueprint`, branch `task/demo-no-blueprint`: the demo deployment loads neither Blueprint nor Test Lab; HOME and GALLERY must work without them (D-0884). Blueprint is not used in the demo; if shown, it is said to be being rebuilt.
- RECORDED for after the demo: BLUEPRINT-REBUILD-STUDY `[opus/max]` in `.claude/tasks/tasks.md` (direction D-0885, details OPEN). Its failing test waits for the rebuild.

## OPEN STATE 2026-11-30, after the merge of batch-7 (merge commit a401cd5a; read after the newest)

- MERGED on `dev` as `a401cd5a` (2026-11-30, not pushed): `task/batch-7` (review batch) with `task/audit-drop-t1-t2` (drops at a T1 and T2 table shown, a refused join-key drop shown on screen with its reason, D-0878, D-0861, D-0358) and `task/register-s8` (S8: an upload of other main data asks first in a dialog with Cancel and Apply; Apply starts a new session and the earlier one is unchanged; D-0720, D-0743, D-0746); and `task/demo-screens` (`be92e4ac`: branded static deployment `config/deployment/demo/demo-vetinst-figshare.yaml`, logo plate, cheatsheet). Review `tmpAI/reports/batch-7_review.md`; merge `tmpAI/reports/batch-7_merge.md`. Branches deleted and logged in `.claude/logs/branches_deleted.md` (second section 2026-11-30).
- DONE in `.claude/tasks/tasks.md`: AUDIT-DROP-T1-T2-1, HOME-DROP-KEY-REASON-1, SESSION-REGISTER-S8, BATCH-7-REVIEW. OPEN: FLAKY-SEED-PLACES `[sonnet/low]` (`app/tests/test_shiny_seed_places.py`, 2 tests time out on dev ecb1f65b too: pre-existing); QUESTIONS-BATCH-7-PROVISIONAL `[haiku/low]` (non-blocking: the S8 dialog words, the 10-second key notice, the lists in the review, to Eve after `FOR_EVE/QUESTIONS.md`).
- RECORDS: the contract (section 2 table and the drop notes) and `session_register.md` (S8 built, PROVISIONAL dialog) and `current_limits.md` (upload of other main data) follow the built state.
- WHAT RUNS: the full check for the commit "1. DEMO Minimum demo ready" (no result of it in these records yet).
- NOT MERGED, waits for Eve's review: branch `task/cgmlst-recipe` (a recipe and two deployments for cgMLST). Its data is in USER_DIRECTORY (D-0882), not in the repo.
- NEXT: (1) commit 1 "DEMO Minimum demo ready" and its tag, once the full check is green; (2) then the lanes of "Towards 2 - DEMO Improved" (D-0883).

## OPEN STATE 2026-11-30, after the merge of batch-6 (merge commit ecb1f65b; read after the newest)

- MERGED on `dev` as `ecb1f65b` (2026-11-30, not pushed): batch-6 (task/home-layout-demo: strip below the plots, mode control centred; task/no-plot-holder: holder "No plot for this table", the Try sentence; task/audit-tests-demo; task/flaky-tests). Branches deleted and logged in `.claude/logs/branches_deleted.md`.
- DONE in `.claude/tasks/tasks.md`: HOME-NO-PLOT-NOTE-1, HOME-TABLE-STRIP-POSITION-1, HOME-MODE-CONTROL-CENTRE-1, HOME-TRY-SENTENCE-1 (all four demo tasks of batch-6).
- RECORDED, open: (a) LEDGER-HISTORY-EXCEPTION `[sonnet/low]`: commit b5ed50ab holds D-0852 with 11 fields; the history test fails on it; history is not rewritten; needs Eve's yes for a named exception (as for commit 48cc102e). (b) BATCH-7-REVIEW `[sonnet/medium]`: review and merge of task/batch-7 (drops at T1 and T2, S8).
- RECORDS: ledger header counts corrected to the computed 879 / 861 / 12 / 2 / 4 (no D- line touched); the contract and the CSS spec describe the strip position, the centred mode control, the holder and the Try sentence; ADR-043 line on the strip position marked superseded by D-0851/D-0852.

## OPEN STATE 2026-11-30, latest of the day (earlier block, read after the newest)

- MERGED on `dev` as `bf408553` (2026-11-30, not pushed): `task/lib-test-copies` (RECIPES-CONSOLIDATE-ST22 part 2, slice 2; tip 32065f19, branch deleted and logged). Library tests use their own data; shipped-recipe tests moved to `app/tests`; no test lost.
- LEDGER FORMAT REPAIRED: D-0852 had "Exploration | Audit" inside its decision field (11 fields); now "Exploration / Audit", content unchanged. D-0837 to D-0869 checked: 10 fields each.
- RUNNING: `task/home-layout-demo` (builder), `task/flaky-tests` (builder). BUILT, WAITING FOR ONE BATCH REVIEW: `task/no-plot-holder`, `task/audit-tests-demo`.
- WAITS FOR EVE (`FOR_EVE/QUESTIONS.md`): Q-047, Q-048 (the testing/ move; slices 3 and later wait), Q-049 (drops at T1/T2), and the older BLUEPRINT, TEST_LAB, sessions and tests items. Q-046 confirm still open (D-0864 PROVISIONAL).
- AFTER THE DEMO: LIB-TESTS-APP-IMPORTS `[sonnet/low]` (tasks.md): library tests that import `app.modules`, and two debug scripts that default to shared app data.

## OPEN STATE 2026-11-30, second answers of Eve (read first; newest)

- SECOND ANSWERS OF EVE 2026-11-30 (FOR_EVE/QUESTIONS.md, commit c9a47c8d) RECORDED in the ledger: D-0860 (the three before-demo requests yes; source table read-only after the demo), D-0861 (drop of a join key stays refused, D-0358; replaces D-0843, the rest of the audit not blocked), D-0862 (names from an unpivot plain; colour meaning reviewed after the demo), D-0863 (filters follow the column types), D-0864 (Q-046 reading, AGENT, PROVISIONAL), D-0865 (wording 2 for an empty column; the dialog gets the recipe's missing-value list), D-0866 (list order = data flow), D-0867 (empty plot holder "No plot for this table"), D-0868 (Show buttons kept for the demo).
- TASKS: HOME-MISSING-WORDS-1 added (before the demo if time); LINEAGE-LEGEND-1 carries the colour review (D-0862); HOME-DROP-KEY-REASON-1 changed to D-0861; HOME-NO-PLOT-NOTE-1, HOME-TABLE-STRIP-POSITION-1, HOME-MODE-CONTROL-CENTRE-1, HOME-TRY-SENTENCE-1 are "in build 2026-11-30 (branches task/no-plot-holder, task/home-layout-demo)"; HOME-SOURCE-TABLE-READONLY-1 is after the demo.
- TWO BUILDERS RUNNING: task/no-plot-holder and task/home-layout-demo.
- WAITS FOR EVE: Q-046 confirm (FOR_EVE/QUESTIONS.md, section 2): "the data preview keeps showing the true values (2024.0); only the Filters dialog shows 2024; yes / no". Until she answers, D-0864 stays PROVISIONAL. Q-040 keeps its empty `@eve:` line.

## OPEN STATE 2026-11-30, newest (the block below it is the same day, earlier)

- BATCH-5 MERGED on `dev` as `a03f475a` (2026-11-30, not pushed): the range line follows every value (task/whole-range-line, c16ced05; shared `all_whole_decimals`, D-0812), DEMO-WORDS-STALE-COMMENTS done (task/demo-words-comments, bbc1ee85; comments only). Review `tmpAI/reports/batch-5_review.md`: MERGE; headless 15353 passed, 5 skipped, 31 xfailed; 12 browser files passed (one per process, qa), the other 50 not run. Branches 504affc5, c16ced05, bbc1ee85 deleted and logged in `.claude/logs/branches_deleted.md`.
- NEW TASK HOME-RANGE-LINE-EDGE-CASES `[sonnet/low]` in `.claude/tasks/tasks.md` (from the batch-5 review): an all-null decimal column shows an invented "0.0 to 1.0"; a constant column shows "2024 to 2025"; a browser assertion is missing. A defect fix, not new behaviour; before or after the demo: Eve decides.
- IN REVIEW, NOT MERGED: `task/lib-test-copies` (RECIPES-CONSOLIDATE-ST22 part 2, slice 2: library tests get their own small copies; a62ce8a3).
- WAITS FOR EVE: `FOR_EVE/QUESTIONS.md` updated (1e4ca32b, answers of 2026-11-30 recorded as D-0837 to D-0859 above). The open points O1 to O7 of the testing/ layout (survey `tmpAI/reports/testing_layout_survey.md`, listed in `.claude/tasks/tasks.md` under RECIPES-CONSOLIDATE-ST22 part 2) wait for her before slices 3 and later.

## OPEN STATE 2026-11-30, latest (earlier block of the same day)

- ANSWERS OF EVE 2026-11-30 (FOR_EVE/QUESTIONS.md, commit b5ed50ab) RECORDED in the ledger: D-0837 (Try is a test, never recorded; sentence), D-0838 (no reason to Try; reason only to Add; a typed reason is dropped with the trial), D-0839 (showing another item keeps the condition and trial, option A, with a test), D-0840 (Try disabled cases kept), D-0841 (step bar stays until her manual test; revisit after the demo), D-0842 (source table openable read-only from the lineage), D-0843 (drop of a key a later step needs shows the reason, not blocked; replaces in part D-0358), D-0844 (full join key red until the walk follows full joins), D-0845 (zero rows: warn with both readings, never block), D-0846 (Q-042 b, c, d deferred to the BLUEPRINT design), D-0847 (BLUEPRINT must not disturb HOME; separate recipes), D-0848 (BLUEPRINT visible and loads, not used to make recipes yet), D-0849 (Q-044 Restore before the demo if time, else reopen after), D-0850 (Q-045 points 1 to 3; refines D-0808), D-0851 and D-0852 (her requests h and i, before the demo if small), D-0853 to D-0859 (after-demo orders a to g).
- TASKS ADDED in `.claude/tasks/tasks.md`, section "From Eve's answers in FOR_EVE/QUESTIONS.md, 2026-11-30": before the demo (small): HOME-TABLE-STRIP-POSITION-1, HOME-MODE-CONTROL-CENTRE-1, HOME-TRY-SENTENCE-1, HOME-TRIAL-SHOW-OTHER-TEST-1, HOME-DROP-KEY-REASON-1, HOME-SOURCE-TABLE-READONLY-1, BLUEPRINT-VISIBLE-LOAD-1; after the demo: HOME-REOPEN-LAST-SESSION-1, LINEAGE-PLOT-PLACE-LATER-1, LINEAGE-LEGEND-1, LINEAGE-SELECT-SHOW-1, ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1, BLUEPRINT-ENGINE-STUDY-1, LINEAGE-FULL-JOIN-FOLLOW-1, VISUALS-AXES-LABELS-1, LINEAGE-TIER-NAMES-T1-T2-T3-1 (may come before the demo if time).
- WAITS FOR CLARIFICATION (nothing recorded): Q-018 c, f, g, m; Q-046; her remark on the "Show" buttons in Audit mode; the follow-up of Q-045 (how to see a table when there is no plot). Eve's remark at the top of Q-017 t is in D-0841 as an order.

- BATCH-3 MERGED on `dev` as `5a580479` (2026-11-30, not pushed): MODE-ROW-REDRAW-1 (the mode row is its own output `home_mode_row_ui` above `dynamic_tabs`; the Audit click is no longer undone by a redraw), HOME-SAME-STEP-WARN-1 (D-0819: Try warns when the same step is already applied at the same place; blocks nothing), HOME-REMOVED-STEP-TEST-1 (D-0817: tests only; its log mark stays in HOME-AUDIT-LOG-MARK-1, after the demo). Branches deleted and logged in `.claude/logs/branches_deleted.md`.
- MERGED on `dev` as `b4c27ae9` (2026-11-30, not pushed): demo-words (the words of the three states, D-0806; the band line for unshown chosen places, D-0803). Branch `task/demo-words` (head c8884c98) deleted, logged in `.claude/logs/branches_deleted.md`.
- MERGED on `dev` as `6b66cd0a` (2026-11-30, not pushed): batch-4 (recipe-integration 87117733 and home-demo-small aa640753). RECIPES-CONSOLIDATE-ST22 part 1: one demo recipe `1_test_data_ST22_dummy` (PlasmidFinder table, multi-resistance flag: 3 or more antimicrobial categories, 1 of 42 samples, 16632098, 4 categories); `2_test_data_ST22_dummy`, `demo_abromics` and `1_Abromics_general_pipeline` are dropped. HOME-WHOLE-DECIMAL-1 (D-0812, whole numbers in the filter dialog, display only). Review: headless 15351 passed, 5 skipped, 31 xfailed; full browser list 62 of 62 passed. Branches deleted and logged in `.claude/logs/branches_deleted.md`.
- RUNNING NOW: task/whole-range-line (the range line follows all values, not only the two ends, plus a handler test of the line in `filter_and_audit_handlers.py`); task/demo-words-comments (stale comments, DEMO-WORDS-STALE-COMMENTS).
- RECIPES-CONSOLIDATE-ST22 part 2 (data folders, layout B in `testing/`, D-0801) is NOT done.
- OPEN FOR EVE: (a) the data preview grid and the band still show "2024.0" for a decimal column whose values are all whole numbers: should they too? Not decided. (b) the full stop at the end of the D-0803 sentence "...Select individually to show." (the builder put it; the ledger has none; the refusal then says "Nothing was tried.").
- NEW OPEN TESTS (before the demo): TEST-PLOT-ERRORS-EXPORT-ORDER (order-dependent timeout in `test_shiny_plot_errors.py`, also on dev 8cc3fdb1), TEST-STEP-ORDER-FLAKY (`test_shiny_step_order.py`, one failure in a full run, 5 of 5 on rerun), HOME-SAME-STEP-WARN-WIRING-TEST (no test of the wiring in `trial_handlers.py`). All in `.claude/tasks/tasks.md`.
- `task/small-words-decl` (HOME-FILTER-WORDS-1, GALLERY-PLOTNINE-DECL-1) is merged in `8cc3fdb1`; its tip hash is not recorded in `branches_deleted.md` (see the note there).

## OPEN STATE 2026-11-29, latest (earlier block; records update of this block)

- MERGES OPEN AGAIN: NIGHTLY-FIX-1 merged fee756c6 (the two nightly failures of 2026-11-29 from run 7f0e02eb: hardening of two tests; the failures could not be reproduced; the cause behind file 2 is MODE-ROW-REDRAW-1).
- TEST-SELECTION merged as 7f0e02eb (done; its local branch is already gone).
- CLOSED 2026-11-30 (merged 6b66cd0a): RECIPE-INTEGRATION FIXES (RECIPES-CONSOLIDATE-ST22 part 1, same worktree): 2 headless guards (test_shipped_recipes_pass_the_checker.py); 39 browser files with new failures (tests assume the plot is in the first group tab); the equality oracle misses the ResFinder identity threshold. Science itself checked: 1 of 42 recomputed independently, correct.
- S5 MERGED aed76158 (review: 15498 headless passed; 61 browser files, 480 passed, 0 failed). S5-F1-UNREADABLE MERGED b337307c (review: 15501 headless passed, 10 browser files green; a copy used only by an unreadable session stays in the store). F3/F4 after the demo, open.
- CLOSED 2026-11-30: RECIPE-INTEGRATION fixes (above); MODE-ROW-REDRAW-1 (mode row outside dynamic_tabs, before the demo).
- UNDER REVIEW: task/small-words-decl (33bf9db2, ec03d5ac): HOME-FILTER-WORDS-1 and GALLERY-PLOTNINE-DECL-1.
- Eve's open question Q-044 is F2 of the S5 review: after a reload the upload comes back only by Restore.
- NEXT after these: layout B part 2 (D-0801), then the 9 before-demo tasks from Eve's answers.

## OPEN STATE 2026-11-29, after the export-recheck merge (earlier block)

- MERGED on `dev` as `045a318b` (2026-11-29, not pushed; D-0784): EXPORT-RECHECK. Before the export writes the audit recipe and the reproducibility recipe it re-runs the checks of "Add to audit pipeline" on every committed step; a failing step gives `audit_recipe/ERROR.txt` and a notice, the rest of the bundle is written. `plans` is a required argument of `bake_place_steps` and `audit_recipe_of`. Controls: headless 15412 passed, 5 skipped, 31 xfailed; ruff clean; targeted browser set (11 export and audit files plus smoke) 114 passed, 5 skipped, 0 failed. Branch and worktree removed; logged in `.claude/logs/branches_deleted.md`.
- RUNNING (recipe-integration: closed 2026-11-30, see the top block): test-selection (two fixes F1 and F2, then merge).
- NEXT, in this order: the first nightly full browser run with the coverage map (`assets/scripts/build_browser_map.py`); then SESSION-REGISTER-S5 (builder-opus, alone), then S3, S9, S10. Also waiting for merge: `task/demo-best-hit` (waits for Eve on the multi-resistance plots, M747 point 3).

## OPEN STATE 2026-11-29 (earlier block, before the export-recheck merge)

- MERGED on `dev` as `bbe25ac3` (2026-11-29, not pushed): D1 and D2 (ADR-107; the recipe structure is checked at start, the data when the recipe is chosen; the 2-second poll is gone; a plot that fails keeps its recipe in the list; `app/modules/flush_now.py`). Tasks D1 and D2 marked done in `tasks.md` (HOME-DEMO-UPLOAD). Reviewer's controls before the merge: headless 15406 passed, 5 skipped, 31 xfailed; ruff clean; browser list (qa, one process) 481 passed, 10 skipped, 2 xfailed, zero failed.
- NEXT, in this order: (1) `task/export-recheck` (a builder brings `dev` into it now; then review and the full runs); (2) `task/demo-best-hit` (waits for Eve on the multi-resistance plots, M747 point 3); (3) D3 to D6 of HOME-DEMO-UPLOAD, after the sessions options page.

## OPEN STATE 2026-11-28 (coordinator session 728f05ae, Opus; the newest block before 2026-11-29)

- 2026-11-28, new Opus coordinator session 728f05ae: Cline branches being merged one at a time (M738): stage 1 merged f7a44405, review and full headless run running; then the gate, pt011-match, small-fixes, safe-cleanups, unused-vars; then the cleanup of merged branches (M739 point 2); then S1 (`task/register-s1`) after `git merge dev`.
- 2026-11-28 evening: merged S1 (d8c95ec4), duplicate rows (2959a998), debug_gallery (7bbb1d3d), Gallery test (b48e0f18), facet fix (6bf12e94); tmpAI permanent docs moved (004a77f0); S2 merged (eb8fb315); S4 in its final review; then the full browser run; then D1+D2 (done 2026-11-29, `bbe25ac3`).

## READ THIS FIRST: what is true now about HOME, the audit and the lineage (2026-11-26)

The full one-page version, trusted over any older text on the same subject: `.claude/design/home_audit_what_is_true_now.md`. The model in six sentences:
1. An audit step is applied in data, never "in a plot"; a plot's own drawing steps are not changed.
2. Where it is applied is a place: a table after its tier 1 (T1), after its tier 2 (T2), or the Result data (T3) of a plot (the last data table, the data that arrives at that plot).
3. The scope of a step is the place or places the user chooses in the panel "Path of the data"; nothing else says where a step goes.
4. What is built from a place follows by the recipe and is shown as information ("what the step reaches"); it is not chosen and not ticked.
5. At most one place on a path; the metadata is not a place; a step in several plots separately means choosing the Result data (T3) of each.
6. What the user verifies is the table at the place; Exploration never changes a plot and is never exported; the export holds the Result plus the applied audit steps.

| Say | Do not say |
|---|---|
| Result data (T3) | plot data, the plot's table |
| the table the plot reads (T1, T2 or T3) | the plot's table |
| place; the places chosen; what the step reaches | "This plot only", "All plots", "All plots except" (old thinking of ADR-049; removed in FLOW-3, 2026-11-27) |
| applied step, audit step, trial | "My view" (gone since 2026-11-20) |


Branch `dev`, not pushed; the owner pushes. Start here: the section OPEN STATE 2026-11-26 below (the section of 2026-11-25 after it is kept as history); one-screen state in `.claude/design/studies/scratch_records_2026-11/coordinator/progress_2026-11-25.md`; older blocks in `.claude/logs/handoffs/archive/handoff_archive_2026-11-25.md` (a local file: that folder is git-ignored).

## OPEN STATE 2026-11-28, S1 of the session register (the newest block; branch `task/register-s1`, NOT merged, from `dev` e39a77c4)

DONE (S1): a session is a register with a stable id (`app/modules/session_register.py`, `session.json`, saves `audits/<audit id>/t3_<time>.json`); saves by register id and audit id; steps cannot mix across datasets, live and at Restore (`test_steps_cannot_mix_live.py`, `test_steps_cannot_mix_restore.py`); `audit_of`; one audit on screen, `audits` a list; reopening notice; default label and "Audit of <label>"; `who` = "not recorded"; `last_used`; `stored`; first form of the session card. Format number 7: older sessions are refused (listed with Delete). `compute_session_key`, `restore_t1t2` and the assembly record are removed. The design page `.claude/design/session_register.md` holds every decision with its block (section 0) and the slices S2 to S12 with sizes (section 8); tasks `SESSION-REGISTER-S1` to `S12`. Ledger lines are owed (another job): decisions 1 to 14 of the page and the reopening of D-0434.
NEXT: the reviewer reviews the branch; merge; then S2 (the app root) and S4, then S5 (the store, the largest). Not done in S1: see the page section 9. Browser tests run for the session files only (restore 3, keep_both, panel_stays_open, audit_add 5): the full browser suite was NOT run; the full headless run is in the builder's report.

## OPEN STATE 2026-11-27, night (the newest block, read it first)

MERGED on `dev`, NOT pushed, head `8d32cf1e`: the whole new Audit flow: slices 1, 3a, 3b, FLOW-1 (Try), FLOW-2 (User verified, reason, Add to audit pipeline), FLOW-3 (the old way removed; session format 6), and the step bar (the form of a condition stays in the Filters panel, her choice a/b/c is task HOME-STEP-BAR-FORM-IN-BAR). Also on `dev`: the limits page `.claude/design/current_limits.md` and the statistician viewpoint (`panel-statistician`, merged on her yes, hook lists by the review session, bc439edb; never Opus by default). On branch `docs/guardrails` (records only, worktree `SPARMVET_VIZ_wt_lineage_look`, to be reviewed and merged): the guardrails page `.claude/design/home_guardrails.md`, the ledger lines D-0692 to D-0708, the new tasks, the contract section 8 correction, the limits page update.
NEXT, in this order: (1) the light review and merge of `docs/guardrails`, then tell the review session the head for her push and her manual test; (2) after the quota reset (2026-11-28 13:00): the full check on the final head (headless, then the browser files ONE process at a time) and the walk; (3) the demo-case slices D1 and D2 together, then D3, D4, D5, D6 (task HOME-DEMO-UPLOAD); (4) the sessions options page (read-only lane, her real files in `tmpAI/demo_upload_study/real_case/`); (5) the Gallery checks and the text review with claims verified (GALLERY-TEXT-REVIEW), then the sharing study and `panel-security` (their merge waits for her typed word in the coordinator session). ON HOLD: RECIPE-STEPS-TRIED until she gives the path of her recipe; the row-count assertion after the demo. UML edits need StarUML open and her Allow click.
WHERE THE STATE IS (main checkout, not in git): `tmpAI/coordinator/STATE_NOW.md`, `.claude/design/studies/status_2026-11/PLAN_TO_GOOD_ENOUGH_2026-11-27.md`, `.claude/design/studies/status_2026-11/FOR_HER_RETURN.md`, `tmpAI/demo_upload_study/` (the two study pages and her real files). Note: the main checkout holds 49 old session json files under `tmpAI/browser_state/**/_sessions/` (format 5): browser tests run there fail on them until removed.

## OPEN STATE 2026-11-27, the step bar (as built; the block above it is newer)

MERGED on `dev` (not pushed): up to FLOW-3 (`fbe88433`). IN WORK / BUILT, waiting for the review and the merge: the STEP BAR on branch `task/step-bar` (worktree `SPARMVET_VIZ_wt_lineage_look`, from `dev` `fbe88433`; not pushed). What the user sees in Audit mode: a region "Create an audit step" with the data preview, above its title: the band that names the item shown (the names of the other places chosen on hover), the plain switch "Condition on rows | Drop columns", the step in words, the ONE button "Try" (off, with one plain sentence, when it cannot be tried) and the fold-out of the answer (places, "User verified", reason, "Add to audit pipeline", "Discard"; it can be folded). The buttons "Try" and "Try the drop" and the trial panel under the Filters buttons are gone. **THE CONDITION FORM DID NOT MOVE into the bar** (the brief's fall-back): moving it gave "Duplicate output ID" client errors at each mode switch (an id must be mounted once); it stays in the Filters panel in both modes and the bar names the staged condition. The owner chooses (task HOME-STEP-BAR-FORM-IN-BAR, three options in the contract section 2). Files: `app/handlers/step_bar_handlers.py`, `app/modules/step_bar.py`, `app/src/www/step_bar.js`, `config/ui/theme.css` section 33, the edits of `trial_handlers.py`, `filter_and_audit_handlers.py`, `home_theater.py`; tests `app/tests/test_step_bar.py`, `test_step_bar_browser.py` and the helpers of `browser_view.py`. NEXT: the guardrails document, the records pass, the full check (the reviewer runs the whole browser suite once), then the demo-case mechanisms D1 to D5.

## OPEN STATE 2026-11-27, FLOW-3 (the block before the step bar)

FLOW-3 of the new Audit flow is BUILT on branch `task/audit-old-way-out` (worktree `SPARMVET_VIZ_wt_lineage_look`, from `dev` 1136ab1a), waiting for the review and the merge; not pushed. Two commits of work: stage A (`refactor(audit)!: remove the old ways of creating an audit step`, plus `feat(audit): try a column drop like a condition`) and stage B (`refactor(audit)!` the one rename of the stored names, session format number 6). What the user sees: a step is created in ONE way (stage the condition in the Filters panel or the columns to drop in the column chooser, Try, mark each place "User verified", write the reason, "Add to audit pipeline"); the pop-up of "Send to Audit", the lineage button and its small form, the staged cards, the separate Apply, the Pending badge and the Plot Style panel are gone. The stored names (PROVISIONAL): the steps are ONE list `audit_pipeline` (state and session file), no `plot_scope`, `audit_saves_count`, `audit_steps_sha256`, `t3_steps.yaml` with `steps_by_place` and `plot_seeds`, one report section "Audit steps", session format number 6 (an older file is refused as a whole). The name `audit_steps` was not used for the list on purpose: it is the recipe tier key of D-0329 and a guard test looks for it. Not renamed: the file names `t3_<time>.json`, `t3_steps.yaml`, `T3_data_<plot>.tsv`, the leg name `t3_steps` of the bundle import, `t3_plot_overrides` (it holds the Reshuffle pin). Records changed in the same branch: the contract (sections 2, 3, 4, 7, 12a-12g, 13), `rules_ui_dashboard.md`, `rules_app_structure.md`, `rules_css_style_spec.md`, `home_audit_what_is_true_now.md`, the user guide pages, `changelog.md`, `tasks.md` (AUDIT-OLD-SCOPE-REMOVE-1, AUDIT-REMOVAL-SESSION-COUNT-1, AUDIT-PENDING-BADGE-STARTS-ON closed; TOMBSTONE-AUDIT-OLD-WAY and four small tasks opened). The DEPRECATED banners that named the removal task are REMOVED tombstones (expiry Phase 40, PROVISIONAL). Next: the review, the merge, HOME-SLICE-S-BAR-STEP-BAR (the step bar), the UML session removes the elements named "(built, to go)".

## OPEN STATE 2026-11-27, later (FLOW-2; the newest block, read it first)

Merged on `dev` (not pushed; the owner pushes): slices 1, 3a, 3b and FLOW-1 (ebc5c0ee, "Try an audit step before it is applied"). In work: FLOW-2 on branch `task/audit-add` (worktree `SPARMVET_VIZ_wt_lineage_look`), waiting for the review and the merge: the mark "User verified" for each place of a trial, the summary "N of M places user verified", the required reason, the button "Add to audit pipeline" (it applies the trial through `PlaceTrial.apply_trial` and writes the step at ALL the places, each node with `user_verified`; session saved as the old Apply saves it; a failure leaves nothing applied), the marks in the export (`t3_steps.yaml`, README, report), the key check of a stored audited table (two tabs on one folder), and the save of the session when an applied step is removed (REMOVED-APPLIED-STEP-NOT-SAVED). The old way is untouched (the pop-up of Send to Audit, the staged cards and Apply, the lineage button, the column drop). Next: FLOW-3 (AUDIT-OLD-SCOPE-REMOVE-1: the old way goes, one rename of the stored names with a new session format number, the Pending badge decided), then the step bar (HOME-SLICE-S-BAR-STEP-BAR); the audit log and "who" (D-0677) after the demo flow. Page to trust: `.claude/design/home_audit_what_is_true_now.md`; contract section 2 ("Add to audit pipeline"). New tasks: AUDIT-REMOVAL-SESSION-COUNT-1, AUDIT-PENDING-BADGE-STARTS-ON, TEST-TRIAL-FILES-START-OF-BOOTLOADER, AUDIT-WHO-IN-USER-VERIFIED.

## OPEN STATE 2026-11-27 (FLOW-1; the newest block, read it before the one below)

Merged on `dev` (not pushed; the owner pushes): slice 1 (f445cd30, the mode row and Compare), slice 3a "the shown item" (9e82a623), slice 3b "one plot area, no plot tabs in Audit mode" (577b5638), the trial engine, the `info.audit_of` checks. In work: FLOW-1 "Try an audit step before it is applied" on branch `task/audit-try` (worktree `SPARMVET_VIZ_wt_lineage_look`; see `.claude/design/home_audit_what_is_true_now.md` "Built" and `.claude/rules/ui_implementation_contract.md` section 2): the button Try in the Filters panel, the panel of the trial (rows removed at each place, what the places reach, Show, Discard), the item shown shows the trial in words, Compare beside a trial; also the fix HOME-SESSION-PANEL-REDRAWS-ON-ANY-STATE. Next: FLOW-2 (Add to audit pipeline with the reason, reuse of the trial's tables through `PlaceTrial.apply_trial`, the mark "User verified"), FLOW-3 (remove the pop-up, the staged cards, the separate Apply, the Plot Style code; rename the stored names with a new format number), then the step bar (one entry). The one-screen state is `tmpAI/coordinator/STATE_NOW.md`, the owner's return list `.claude/design/studies/status_2026-11/FOR_HER_RETURN.md` (main tree, not in git).

## OPEN STATE 2026-11-26 (coordinator session sparmvet-viz-44; records round of branch `task/records-2026-11-26`) — READ THIS FIRST

1. **Git.** `dev` head is `8d7eba49` (it holds the one reader, `app/modules/audit_place_view.py`, merged and not yet wired into HOME, the records pass and the cleanup wave 1); not pushed, the owner pushes, agents never push. The ledger on `dev` runs to D-0671; branch `task/outdated-wave-tasks` (not merged) adds D-0672 to D-0691 (the separate Apply goes; the audit log; block M708 as the source of D-0669 to D-0671; the place model replaces D-0316, D-0359, D-0451; the tasks rule; "who" is initials; a configurable log place). The page "what is true now" is `.claude/design/home_audit_what_is_true_now.md`.
2. **On `dev` since the close of 2026-11-25:**
   - the every-recipe test (`app/tests/test_every_recipe_follows_the_spec.py`, merge `1f0da79c`) and the recipe fixes (merge `c7d5998d`: empty `test_logic.yaml` deleted, plot ids unique, example data for three templates, refusals on purpose declared beside the recipes; the table of exceptions is empty; D-0638);
   - the UML model cleaned (Mermaid shells and the default Model removed, GALLERY-BUNDLE moved; every element a build or a decision), the names rule (no line break, at most 45 characters, check in `assets/scripts/audit_uml_model.py`; D-0642), the one diagram `DM-KEYS-HOME-AUDIT`, the four old key diagrams deleted (D-0643, D-0659), "Result data (T3)" in the diagrams (D-0646); `audit_uml_model.py` finds no discrepancy;
   - the lineage panel look (merge `0a6965ae`: resizable areas, a visible "Chosen" line, list and map in sync, pan and zoom, graph numbers, level headings, plain names) and the section "My adjustments" with table and tier on every audit step (D-0644, D-0647).
3. **In progress (worktrees, not merged):** `task/strip-toggle-compare` (`../SPARMVET_VIZ_wt_lineage_look`: the toggle beside the recipe title and the Compare switch, slice 1 of the demo plan); `task/trial-engine` (`../SPARMVET_VIZ_wt_trial`: the effect of a pending step); `task/outdated-wave-tasks` (`../SPARMVET_VIZ_wt_outdated`: the cleanup wave of the task list and these records). Merged: the one reader (slice 2), `task/records-2026-11-26`, `task/outdated-wave1`.
4. **Where the plan and the questions are (all in `tmpAI/`, not in git):** the build plan `tmpAI/status/DEMO_BUILD_PLAN_2026-11-26.md` (about ten days; the review list is built before the demo, D-0658, to be confirmed); the questions for the owner `.claude/design/studies/status_2026-11/QUESTIONS_HOME_2026-11-26.md` and `QUESTIONS_GALLERY_2026-11-26.md`; the header-strip design `tmpAI/panel/header_strip_audit/DESIGN_FOR_THE_OWNER.md` (its two UPDATE sections hold her answers, D-0652 to D-0657); the review-list study `.claude/design/studies/scratch_records_2026-11/panel/review_queue/DESIGN_FOR_THE_OWNER.md`.
5. **The target of the audit (owner's correction M702, D-0662; the hold is RELEASED by D-0672, block M709, 2026-11-26 evening):** the behaviour page `.claude/design/studies/scratch_records_2026-11/panel/review_queue/BEHAVIOUR.md` replaces the flow of the study page in the same folder. The scope of a step is the place (a table at T1, a table at T2, or the Result data T3 of a plot), applied in data, never "in a plot"; a mark means the table at that place was verified; the dialog choices "this plot only / all plots / all plots except" go. Decided since: at "Add to audit pipeline" the step is written at all the chosen places (D-0669); the mark is called "User verified" and is written in the log (D-0670); Compare beside a trial shows "before this step" on the left with a switch to the original (D-0671) (all three: block M708); the separate Apply with the staged cards GOES, steps are added one at a time through the step bar (D-0672, block M709), so slice 4, Q2, Q3, the removal of the pop-ups and the one rename are free to build in the order of the plan (`tmpAI/status/DEMO_BUILD_PLAN_2026-11-26.md`, latest block: 3a, 3b, FLOW-1, FLOW-2, FLOW-3, S-bar); the audit log keeps the mark per place and is part of every export (D-0673, blocks M707 and M708; design page first, not decided: its structure, what "who" holds). "Who" in the log is initials typed once per session, accepted for now (D-0677); the old ticks at opening and the table-no-plot-reads line of the dialog are replaced by the place model (D-0675). The audit log design is accepted (D-0679: one history file per session, a view generated at each export, both in every export; no reason to remove an applied step, D-0684; the log goes with its session, D-0683); its BUILD WAITS until she is sure the quotas allow it (D-0682); removing an applied step does not save the session, to be fixed, not an emergency (D-0680). The log place is the key `locations.logs`, required for a shared deployment, write test at start on (D-0685); how a deployment says it is shared goes with the deployment study after the demo (D-0686); the ids of the removed rows: all of them, complete, confirmed by her (D-0688). They are stored inside the step's record in `audit_log.jsonl`, one list per place, with a size warning (D-0689). The recipe switch (read the original or the audit recipe) is her direction, parked until after the demo (D-0690, task RECIPE-SWITCH-AUDIT-RECIPE). Still open: the limits and words of that warning; how many ids the human view shows; a recipe of tables only.
6. **The task list was cleaned on 2026-11-26 (wave 2, branch `task/outdated-wave-tasks`, not merged):** `tasks.md` went from 499 open tasks to 400 (393 kept, 7 new) by the owner's rule (D-0676), after one correction round: 152 done tasks moved to the archive files of their unit (62 found done and 90 ticked), 44 superseded or duplicate tasks removed (listed with their evidence in `.claude/outdated/manifests/wave_2_tasks.md`), 146 tasks that wait for her carry a "Waits for" line, 28 a "Verdict needed" line; nine tasks the first pass had removed or archived are open again (S2-3 with D-0088, RECIPE-OVERVIEW-2, EXPORT-RECIPE-REFUSE-1, AUDIT-VIEW-1, RECIPE-RULE-ONE-NAME-ONE-MEANING, AUDIT-SAVE-RULE-TEXT-1, ENTITY-DECL-1, FILTER-PICKERS-1, FILTER-CONTROLS-TYPE); a top block "What is open now" says the demo order. Also 75 scratch study files moved to `.claude/outdated/` (part C). **New tasks of the records round** (in `tasks.md`): AUDIT-OLD-SCOPE-REMOVE-1 (open since D-0672) and the slices HOME-SLICE-1, 2, 3A, 3B, Q1, 4, Q2, Q3, S-BAR; also DECISION-HASH-REMOVE-1, METADATA-DUPLICATE-ID-MULTIPLIES-ROWS, RECIPE-UPLOAD-HANDLER-OVERWRITES, DATED-COPIES-VS-UNIQUE-PLOT-IDS, HOME-PREVIEW-FALLBACK-FIRST-PLOT, RECIPE-OF-TABLES-ONLY-REFUSED, AUDIT-DIALOG-TABLE-NO-PLOT-READS, PLOT-ID-ACROSS-RECIPES-APP-CHECK. Closed with evidence: GALLERY-RECIPES-1, RECIPES-SMALL-1, GALLERY-SUBMIT-EXAMPLE-UNUSED, GALLERY-STUDY-RECHECK, LINEAGE-UML-SYNC, AUDIT-UML-STALE-TAGS.
7. **Found, for others:** one test file name is used twice (`app/tests/test_id_completion.py` and `libs/utils/tests/test_id_completion.py`), so `pytest libs app/tests` in one run aborts at collection (the documented command of `rules_verification_testing.md` and `rules_toolchain.md`); the four old pictures `docs/UML/diagrams/DM-KEYS*.png` were removed from git in the second records pass (nothing referenced them); two decided lines disagree (dated copies of a recipe, D-0390 and D-0393, against plot ids unique across a deployment, D-0534).
8. **Records that were wrong and are corrected** (commits of this branch): `rules_data_engine.md`, the session examples of the contract section 12d, ADR-101 (status, and which points have no ledger line: they stay "not decided"), `decision_hash` (retired in the design, still written; marker and removal task), the notes on D-0358 and D-0501, the Gallery rule file and cheatsheet, the pointers to the deleted key diagrams.

## CLOSED STATE 2026-11-25 (history; replaced by the section above)

The state as it was at the close of coordinator session sparmvet-viz-98 (3ce2c163), kept unchanged except where a note says it is out of date:

1. **Git.** `dev` head is the closing record commit after `09db4e42`. Not pushed; the owner pushes. Agents never push. Ledger runs to D-0637.
2. **Done 2026-11-24 and 2026-11-25** (merges `80443853` and `578d69d2`, decisions D-0618 to D-0637):
   - typed values trimmed (D-0626); NOT DETECTED in `amr_heatmap` (D-0623); id-less lines removed from `demo_abromics` (D-0624); `left_join_lesson` deleted (D-0625);
   - T1 and T2 views show the audited tables in Audit mode; the audit recipe runs on its own (D-0622);
   - lineage data function `libs/utils/src/utils/lineage_data.py` and the panel "Path of the data" in HOME, Audit mode (list plus dots, mock-up G; D-0629 to D-0631; PROVISIONAL words and colours);
   - the metadata is not an audit place (D-0632); recipe checks J16, J17, S10 (D-0633, D-0636, D-0637); `figshare_integration` declares `metadata_schema`.
   - Records: `406c1bbc`, `09db4e42`; the lineage research in `.claude/design/studies/lineage_scope_2026-11/`.
3. **Running:** nothing.
4. **Branches not merged (parked), nine:** see item 6 of EVERYTHING STILL OPEN. Deleted on 2026-11-25 (restorable from `.claude/logs/branches_deleted.md`: name, tip hash, last subject, reason): the 50 local branches already merged into `dev`, and `task/remove-from-all-ticked` (95b6285e) and `trial/default-ticks` (07b8a9f1), superseded, with their worktrees. No remote branch was touched. Left alone: `/home/evezeyl/work/SPARMVET_VIZ_retest` (detached, e509c330, not the coordinator's).
5. **Waits for the owner, in this order:**
   1. Her manual test of HOME (the panel "Path of the data"; screenshots in `tmp/2026-11-25/lineage_view_G/`) and her push of `dev`.
   2. Open points (tasks in `tasks.md`): LINEAGE-OLD-SESSION-META-STEP; LINEAGE-STEP-AT-TABLE-NO-PLOT-LISTING; LINEAGE-SMALL-FORM-TYPES; LINEAGE-INCOMPARABLE-PLACES; HOME-MODE-SWITCH-SCROLL; METADATA-NO-JOIN-LISTS-IT (not decided, D-0637); EQUALITY-DIRTY-DATA-GENERATOR; the panel's words and three tier colours (PROVISIONAL); row order of `figshare_integration` (to confirm).
   3. The files she changed herself, still uncommitted (she decides): `CLAUDE.md`, `.claude/hooks/coordinator_guard.py`, `.claude/agents/panel-*.md`, `.claude/workflows/agent_dispatch_howto.md`, `.vscode/extensions.json`.
   4. Older: HOME-TABS-DRAWN-TWICE; AUDIT-ONE-FAILING-STEP-BREAKS-ALL-PLOTS; REMOVE-FROM-ALL-MISSES-TABLES; AUDIT-RECIPE-BESIDE-ORIGINAL; DATA-IMPORT-OVERWRITE.
6. **Next step for a new session:** [done 2026-11-26: the UML sync and the stale tags] UML: the 5 stale tags of `audit_uml_model.py` and the new panel (LINEAGE-UML-SYNC). Then the open points above, as she decides. BLUEPRINT held. Test Lab left alone (D-0637).
7. **Standing notes:**
   - BLUEPRINT held; Test Lab left alone (D-0637).
   - Incident: one builder ran `pkill -f "shiny run app/src/main.py"` once; it may have stopped another session's app; no file affected. Briefs must forbid `pkill -f` and `pgrep -f`.
   - Test state at close: app headless 5959 passed, 0 failed; browser run before the last three commits 534 passed, 3 failed (two load-sensitive, passing alone; one fixed in `25b5116c`), not rerun in full. `audit_uml_model.py` FAILS (5 stale tags) [out of date: it finds no discrepancy since 2026-11-26]. `audit_old_words.py --check` fails since before.

## EVERYTHING STILL OPEN at the close of 2026-11-25 (one list; each item says where its detail lives)

1. The owner's manual test of HOME: the panel "Path of the data" (Audit mode). Screenshots: `tmp/2026-11-25/lineage_view_G/`; mock-ups: `tmp/2026-11-24/lineage_mockups/`.
2. The owner's push of `dev` (agents never push).
3. Four tasks that say they wait for the owner while a ledger line names them (detail: `.claude/logs/records_2026-11-25/possible_contradictions.md`). Each: decided by a ledger line; task to close or reword; the owner to confirm. Only the titles were read, nothing more is judged:
   - DATA-IMPORT-OVERWRITE: decided by ledger lines D-0432 (HOME Data Import: replacing a data file, option B) and D-0434 (same subject, "decided"); task to close or reword; the owner to confirm.
   - TESTLAB-REVIEW-1: decided by ledger line D-0396 (TEST_LAB: a review to plan its rebuild); task to close or reword; the owner to confirm. Note: D-0637 says Test Lab is left alone.
   - BLUEPRINT-REMOVED-BUTTON-AND-HINT-1: decided by ledger line D-0305 (the button "Add plot wrangling" points to tier 3); task to close or reword; the owner to confirm. Note: BLUEPRINT is held (D-0636).
   - AUDIT-REMOVE-FROM-ALL-DATA: decided by ledger lines D-0498 to D-0501 (HOME audit, "remove from all the data": the table with a column of the key's name, untick and responsibility, what counts as the key, no warnings about natural consequences); task to close or reword; the owner to confirm.
4. 80 items marked done whose own text says something is open: `.claude/logs/records_2026-11-25/done_but_not_finished.md`.
5. 44 open tasks without a model/effort tag: `.claude/logs/records_2026-11-25/open_items.md` (lines marked `tag=NO`).
6. Nine parked branches, to keep or delete (the owner decides). Deleted already: see item 4 of the OPEN STATE.
   - `task/blueprint-duplicate-id` (349d1474): BLUEPRINT tells a plot id written in two groups; BLUEPRINT is held (D-0636); its review must be redone (REVIEWS-D0534-TO-REDO). Worktree `../SPARMVET_VIZ_wt_bp_dup`.
   - `task/plot-id-across-recipes` (fdc6380f): the gate refuses the same plot id in two recipes (D-0534); review to redo. Worktree `../SPARMVET_VIZ_wt_id_across`.
   - `task/one-python` (5bb9f719): removes the unused interpreter key of the deployment (D-0263); ready, waits for the owner's wording (ONE-PYTHON-RULE-WORDING-1). Worktree `.claude/worktrees/one-python`.
   - `task/audit-slice1-effects-log` (42d5ae6d): the measure of an audit step's effects and a log; on hold (D-0551); partly replaced by the places build; its fix so that `plot_columns` reads facet layers (09e988f7) may still be wanted. Worktree `../SPARMVET_VIZ_wt_audit_s1`.
   - `study/whole-picture-goals` (0744cafb): two plan documents (`AUDIT_FIRST_BUILD.md`, `BUILD_ORDER.md`) not on dev; likely partly stale; keep as a study or drop. Worktree `../SPARMVET_VIZ_wt_goals`.
   - `trial/formula-d` (bd1697cb): formulas built without eval; waits for the owner (FORMULA-BUILD-D-1). Worktree `.claude/worktrees/formula-d`.
   - `trial/axis-text` (0fb0b61e): trial of axis-text behaviours; its question waits for the owner. No worktree.
   - `trial/path-check` (f9f066bd): trial of the allowed-folders check; no task or ledger line closes it. Worktree `.claude/worktrees/path-check`.
   - `trial/stat-function-polars` (6f9b9def): deferred by the owner (D-0275). No worktree.
7. Two failing audits [the first passes since 2026-11-26]: `assets/scripts/audit_uml_model.py --project-root .` (5 stale tags: 3 cite ADR-098; `_clear_filters_on_recipe_change`; `test_audited_rows_and_drops_are_exported`) and `assets/scripts/audit_old_words.py --check` (fails since before merge 578d69d2).
8. The table `figshare_triple_join` of `figshare_integration`: same content, other column and row order after D-0636 (golden records renewed, commit f47d52bc in merge 578d69d2); accepted by the coordinator; the owner to confirm.
9. The lineage tasks in `tasks.md`: LINEAGE-OLD-SESSION-META-STEP, LINEAGE-STEP-AT-TABLE-NO-PLOT-LISTING, LINEAGE-SMALL-FORM-TYPES, LINEAGE-INCOMPARABLE-PLACES, LINEAGE-UML-SYNC, HOME-MODE-SWITCH-SCROLL, METADATA-NO-JOIN-LISTS-IT, EQUALITY-DIRTY-DATA-GENERATOR; the words and the three tier colours of the panel are PROVISIONAL.
10. Files changed by the owner, not committed, hers to decide: `CLAUDE.md`, `.claude/hooks/coordinator_guard.py`, `.claude/agents/panel-*.md`, `.claude/workflows/agent_dispatch_howto.md`, `.vscode/extensions.json`.
11. Older open tasks (in `tasks.md`): HOME-TABS-DRAWN-TWICE, AUDIT-ONE-FAILING-STEP-BREAKS-ALL-PLOTS, REMOVE-FROM-ALL-MISSES-TABLES, AUDIT-RECIPE-BESIDE-ORIGINAL, DATA-IMPORT-OVERWRITE.
12. The scratch sort of 2026-11-25, done: `.claude/logs/scratch_sort_2026-11-25/TRASH_LIST.md` (250 entries, about 300 MB moved, nothing deleted; the owner empties it; it also holds `agent_channel_removed_blocks_2026-11-25.md`, the 493 channel blocks removed today); `.claude/logs/scratch_sort_2026-11-25/KEEP_LIST.md` (61 entries kept, and 12 unclear entries for the owner). Commit 1811921d copied 789 scratch documents (10.8 MB) into `.claude/design/studies/scratch_records_2026-11/`, `whole_picture_2026-11/sources/` and `lineage_scope_2026-11/sources/`, each with `README.md` and `MAP.tsv` (old path to new path), and replaced 130 paths in 64 design files. The owner may look at that commit before she pushes (one commit, can be reverted alone). STILL TO DO: about 190 lines of `tasks.md`, about 85 lines of the ledger (never rewritten), 4 lines of `architecture_decisions.md` and 2 lines of this handoff still name the old `tmpAI/` or `tmp/` paths (the originals are kept in place, so the old paths still work on this machine); a few sentences in design files still say "scratch, not in git" (for example `.claude/design/engine_boundary_map.md`); the copied documents were not read for word-for-word quotations of the owner.
13. The handoff archive folder is git-ignored (`.gitignore` line 71): to track it or not is the owner's choice.
14. One test failed once while agents changed files in the tree: `app/tests/test_migrate_display_names.py::test_the_dry_run_on_the_real_tree_changes_no_file`; a reviewer reruns it on the quiet tree at the end of this round (the result is in the coordinator's closing message).
15. `tasks.md` is about 494 KB with 483 open items: a full pass needs a session with the owner (task RECORDS-TASKS-FULL-PASS).


**Weekly line (coordinator, week of 2026-11-23):** coordinator model Fable; quota at start and end: not known. Work: merges `80443853` and `578d69d2`, and the records. Mistakes the checks caught: golden records not renewed after a recipe change (caught by the reviewer's full run); a browser test that compared a screenshot cut by the scroll position (caught by the browser run); 28 failing tests after the metadata stopped being a place (caught by the first review); a headless run that ignored too many files (caught, rerun after the merge).

**The older blocks (everything dated before 2026-11-25) were moved unchanged on 2026-11-25 to `.claude/logs/handoffs/archive/handoff_archive_2026-11-25.md`.**

- 2026-11-25, after merge 578d69d2 (detail): on `dev` now: the lineage data function `libs/utils/src/utils/lineage_data.py`; the panel "Path of the data" in HOME, Audit mode, collapsed, list plus dots (`app/modules/lineage_view.py`, `lineage_step.py`, `app/handlers/lineage_handlers.py`, `app/src/www/lineage_view.js`); the metadata is not an audit place (D-0632); recipe checks J16, J17, S10 (D-0633, D-0636, D-0637); `figshare_integration` declares `metadata_schema`, its table has the same content with another column and row order, golden records renewed; remove-from-all leaves the metadata alone. `dev` is NOT pushed (the owner pushes). Screenshots for her: `tmp/2026-11-25/lineage_view_G/`. All words and the three tier colours of the panel are PROVISIONAL. Open tasks: LINEAGE-OLD-SESSION-META-STEP, LINEAGE-STEP-AT-TABLE-NO-PLOT-LISTING, LINEAGE-SMALL-FORM-TYPES, LINEAGE-INCOMPARABLE-PLACES, LINEAGE-UML-SYNC, HOME-MODE-SWITCH-SCROLL, METADATA-NO-JOIN-LISTS-IT, EQUALITY-DIRTY-DATA-GENERATOR. Load-sensitive browser tests (pass alone): `test_opening_browser.py::test_while_a_recipe_opens_the_previous_recipe_is_not_on_the_screen`, `test_shiny_step_order.py`, two tests of `test_shiny_seed_places.py`. `assets/scripts/audit_old_words.py --check` fails on `dev` since before this merge; `app/src/server.py` is above its line limit since before.
- 2026-11-25: after the build for the demo (NEWEST; RESTART FROM HERE): dev head `80443853`, NOT pushed (the owner pushes). The ledger runs to D-0628 (commit `f3b9298e`).
  A. Merged 2026-11-24/25 (merge `80443853`). Review: non-browser app suite 5775 passed; 4 browser files 20 passed. The builder's run: libs 8780; all 52 browser files 528 passed.
  - Typed values trimmed (D-0626).
  - The category NOT DETECTED in `amr_heatmap`, as a tier-3 step of the plot (D-0623).
  - The three lines with no usable id removed from the metadata of `demo_abromics` (D-0624).
  - The template `left_join_lesson`, its data and its test deleted (D-0625).
  - In Audit mode the T1 and T2 views show the audited tables (D-0622).
  - An export made in Audit mode writes `audit_recipe/<id>_audited.yaml`: the original recipe with every audit step at its place and its reason in the step's comment; it runs on its own (D-0622).
  - A plot whose recipe has its own tier-3 steps gets its `T3_data_<plot>.tsv` in every export. README and report say whether a file is after the recipe's own steps or after the audit steps (D-0623).
  B. RESEARCH DONE, waiting for the owner: the complete lineage in HOME, to choose the scope of an audit step. Files in `.claude/design/studies/lineage_scope_2026-11/` (copied from `tmpAI/panel/lineage_scope/`): `01_architect.md`, `02_data_scientist.md` (its headline is withdrawn by `05_review_of_test_logic.md`), `03_user.md`, `04_possibilities.md` (package survey; licences and sizes NOT verified online), `05_review_of_test_logic.md`, `TABLE_FOR_THE_OWNER.md`. Eight clickable mock-ups: `tmp/2026-11-24/lineage_mockups/index.html`. She looks at the mock-ups and chooses the skeleton. Nothing is built. The mock-ups stay in `tmp/` (not copied).
  C. Findings of `05_review_of_test_logic.md` that stay open: (1) the library option "remove from all the data" (`libs/utils/src/utils/remove_from_all.py`), run without the engine's plan, reaches only 17 places and misses MLST, VirulenceFinder, Summary and Detailed_summary; its own list breaks the rule of places; it is on no screen today. (2) The lineage must show each parent's role in a join (starting table, right-hand side, look-up); the graph does not hold it. (3) After a removal at ResFinder, a figure that left-joins ResFinder shows the entity with an empty status, while a completed entity shows "Not Found".
  D. WAITING for her choice of the lineage: an audit step at a result table with no plot (D-0627).
  E. For the owner (provisional choices of this merge, her decision):
    1. the NOT DETECTED tiles are grey, with a legend entry "nan" (the fill is the predicted phenotype, empty for them);
    2. the audit recipe is one file, `<id>_audited`, written only in an export made in Audit mode;
    3. a step that removes nothing still makes its table count as audited in the view badge;
    4. the reason typed in the audit panel is not trimmed;
    5. no notice yet when a step removes no row or every row;
    6. "fill empty values" is not added to the closed list of step readings (D-0351): her choice;
    7. dropping `<id>_audited.yaml` beside the original in the recipes folder gives two recipes with the same plot ids, and the app does not warn (the rule file says plot ids are unique across recipes);
    8. a failing tier-3 step shows its error also in the T1 and T2 views of the plot's table.
  F. Not built, decided earlier: the original recipe beside the audit recipe in the bundle; the audit log beside it (D-0478); the hash of the audit recipe in the run file.
  G. Worktrees merged and removable: `../SPARMVET_VIZ_wt_names`, `wt_entity_id`, `wt_ids`, `wt_warn`, `wt_audit_places`, `wt_dialog_path`, `wt_small`. Held, not used: `wt_audit_s1`.

Older blocks are in this archive file: .claude/logs/handoffs/archive/handoff_archive_2026-11-25.md
