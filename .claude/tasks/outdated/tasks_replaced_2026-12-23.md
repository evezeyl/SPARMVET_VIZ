# Tasks replaced or merged as doubles on 2026-12-23 (history only)

**Nothing here is a rule, a plan or an instruction.** The live list is `../tasks.md`. Each item keeps its old text, with the reason above it.

Reason (2026-12-23): double: answered by D-1752; the build is RESISTANCE-HEATMAP-359.
- [ ] **ST22-ANCHOR-PURPOSE-67** `[sonnet/medium]` (issue #67 stays OPEN; a status comment was posted): the table ST22_Anchor still fans out (476 rows for 42 samples). WAITS for Eve's answer a, b or c (question posted in `tmpAI/agent_channel.md`). Nothing to build before it. ANSWERED 2026-12-23 (item 359, D-1752): virulence only in ST22_Anchor and a separate resistance heatmap; the build is RESISTANCE-HEATMAP-359 below; issue #67 closes with it.

Reason (2026-12-23): without object: recipe `2_test_data_ST22_dummy` is dropped (D-1609). Its other points moved to JOIN-ROW-COUNTS.
- [ ] **RECIPE-SCIENCE-1** `[opus/high]` — Eve as the scientist of the recipes, point L33 (channel M88), her choice pending: the shipped recipe `2_test_data_ST22_dummy` counts gene rows (70) where the plot title speaks of samples (38): a sample with more genes weighs more. Options: (a) one row per sample before the count; (b) keep, and the title and axis say "genes". An inner join drops 4 of the 42 metadata samples from the AMR table and 1 from the plasmid table with no message (the engine does what the recipe writes; the loss is invisible; JOIN-COUNTS-1 shows it). The same check on the other shipped recipes (the scientist viewpoint lists them; not started).
  - **Waits for (wave 2):** (a) one row per sample before the count, or (b) keep gene rows and say genes in title and axis.

Reason (2026-12-23): without object: `assets/demo/demo_vetinst.css` does not exist.
- [ ] **[@user] UX-CSS-DEMO**: review `assets/demo/demo_vetinst.css` once the default theme is final.

Reason (2026-12-23): replaced by D-0183 (every self-join, the anti-join included, is a warning, never an error; `test_self_join_build.py`); the screen carrier is PIPELINE-WARNING-SURFACE-1.
- [ ] **SELF-JOIN-1 (addendum)** — DECIDED 2026-11-15 (N3, M94: "DECIDED N3: (a)"): one ERROR = a table anti-joined with itself on the same key (always empty); every other self-join a WARNING with the row numbers when the step runs. Only the anti-join on the same key is an error; a same-key join of a table with itself with any other `how` still runs with the warning of section 5, now with the row numbers. Partly done (2026-12-17): warnings built f44b3002 (libs/transformer/tests/test_self_join_build.py); left: the error for the anti-join on the same key (libs/utils/tests/test_self_join_rule.py exists, test names not read).

Reason (2026-12-23): replaced: built by RECIPE-GUIDE-BUILD (D-1655 to D-1663); the name change is RECIPE-GUIDE-RENAME-AND-RULES.
- [ ] **RECIPE-README** `[opus/high]` (284.6, D-1634 to D-1639): the recipe readme as a separate file `<recipe id>_readme.md`, required in every recipe. STUDY RUNNING; build after her answers on the open points (what "required" means for a recipe somebody makes, the exact version-check rule and wording, the viewer, the button name and place, the BLUEPRINT agent that drafts it).

Reason (2026-12-23): double of RECIPE-SECURITY-REVIEW (D-1564).
- [ ] **SECURITY-RECIPE-1** `[opus/high]` — Eve 2026-11-13 (O10): verify that a bad recipe cannot do bad things. First inventory in evidence file section 14 (read, not yet attacked): the three `eval` sites; `sink_parquet` writes to any path; `scan_parquet`, `derive_categories.reference_file` and the data source `path` read any path; `!include` has no confinement to the recipe folder (`config_loader.py:56-58`); zip import, `report.qmd` code cells, YAML alias expansion and regex still TO VERIFY. First inventory is from before fe856c26, which closed the three `eval` sites, the path rules and `!include` confinement (`libs/utils/tests/test_formula_check.py`, `test_include_confinement.py`, `test_recipe_paths.py`); zip import, `report.qmd` cells, YAML aliases and regex are still to verify. Method: write attack recipes as tests that must be refused (tests first), then the checks (path confinement, formula check, refusals in `check_recipe`), then a mutation check. Split: formulas (`libs/utils/src/utils/formula_check.py`) recipe session with me; paths, `!include`, zip, qmd me. Report to Eve: the list of what a recipe could do before and after.

Reason (2026-12-23): double of JOIN-ROW-COUNTS.
- [ ] **JOIN-COUNTS-1** `[sonnet/medium]` — PROVISIONAL, Eve's point L32 (channel M88): every join reports rows in, rows out and the number of keys of each table with no match, to the user (Blueprint, HOME recipe information, the exported report). Informs and changes no result. Built with the join messages of L13.

Reason (2026-12-23): double: goes with TL10 (D-1187).
- [ ] **PATTERN-DETECTOR-SHIM-1** `[sonnet/low]` — `libs/id_reconciliation/src/id_reconciliation/pattern_detector.py` only passes names on from another file. Eve's rule: no such in-between files. Fix: remove it and point the callers to the source. Checked 2026-12-17: dissolves with TL10 (D-1187).
  - **Waits for (wave 2):** remove the shim (a rule-file edit; rules_test_lab.md section 2c documents it).

Reason (2026-12-23): double of PY-RESEARCH.
- [ ] **PY-RECIPE-1** `[idea only, no build]`: Eve 2026-11-15 (M81, narrowed in M82): a restricted, structured Python file (only Polars and plotnine calls, plus comments with keywords that mark the tiers, joins, plots, inputs and outputs) and back to a recipe. Panel answer only, no build: the comment keywords, the allowed subset of Python, the calls that cannot be read back (refused with a clear message), the round trip recipe to Python to recipe on a shipped recipe (same result when run), effort and options. Eve 2026-11-15 (channel M83 point 1): recipe to Python and back as a Blueprint or Test Lab addon; the aim is that ALL Polars actions exist as `polars_`. Standing test idea (channel M84 point 11): for the shipped recipes, an independent hand-written Polars result equals the engine result; start with a few recipes. Seed for the conversion: default 0. No task started.

Reason (2026-12-23): replaced: its stage 5 is CONFIG-REVIEW-1; the flag cascades are built (D-0018, D-1535).
- [ ] **HOME-GATING-DECIDE-1** `[opus/high]` — **PAUSED** (stage 5, derived from the behaviour table): capability resolver, test configurations, companion rule, the two small defects. Start at stage 5 (CONFIG-REVIEW-1); HOME-DESIGN-FIRST-1 was superseded 2026-11-13 (same file, line 20) and the HOME design is decided (reading guide section 2).

Reason (2026-12-23): replaced: the Plot Style panel is removed (D-0665); a new one would be a new decision. Its idea of capturing aesthetics in the audit (grant candidate) is kept in this old text only.
- [ ] **UX-PLOTSTYLE-1** `[sonnet/medium]` `[deferred — eventual enhancement]` (HOME part superseded by D-0665, 2026-11-27: the Plot Style pop-up and its three choices are removed; a Plot Style panel again would be a new decision): The **Plot Style** panel (T3 `aesthetic_override`, `audit_stack.py` `aesthetic_style_panel_ui`, added 2026-05-11) is **not mounted** in HOME since 2026-11-05 (fork issue #15): letting users change in HOME what the data analysis recipe defines is too much for now, and using it broke the plot (test plan HOM-47). Code kept, unused, with a pointer comment at the mount point (`home_theater.py`). Later: find why it broke the plot, then decide whether to bring it back. Plot style that belongs to the data analysis recipe is authored in BLUEPRINT (separate). ADR-082 unchanged. Also here (merged 2026-11-13): aesthetics and automation visuals captured into the audit (possibilities, consequences, gating), and an axis-label adjustment module (title, colours, points) recorded in the audit: a large feature, a grant-exploration candidate.

Reason (2026-12-23): folded into RULES-TEXTS-UP-TO-DATE (D-1572).
- [ ] **RULE-EDITS-15** `[sonnet/low]` (tag set by the records, not decided) — waits for Eve. The 15 rule-file edits of the verification: six "a" and nine "c" (D-0173; D-0172). Evidence: `tmpAI/panel/verification/rule_edits_and_action_names.md`. The 67 old action names: 7 are nowhere in the code (`derive_categories`, D-0038 PROVISIONAL, open for her).
  - **Waits for (wave 2):** her yes on the 15 rule-file edits.

Reason (2026-12-23): replaced: no step is left out any more; a step that cannot be written is refused and nothing is built (`t3_translator.py`, `test_audit_step_refused_not_skipped.py`, D-1292, D-1315).
- [ ] **EXPORT-RECIPE-REFUSE-1** `[sonnet/medium]` — TO CONFIRM WITH EVE (point Y8 of `tmpAI/panel/round7/FOR_EVE_one_list.md`, 2026-11-16). What the user sees today: when the box "recipe and raw data" is ticked, a plot whose audit steps cannot be written as recipe steps is left out of the exported recipe, and the export names that plot. Not decided: the rule of 2026-11-15 covers a step the app cannot apply; here the step is applied in HOME and only its writing as a recipe step fails. Options: (a) refuse the export of the recipe with a plain message; (b) keep: leave the plot out and name it. Nothing is built before her answer.
  - Restored 2026-11-26 (wave 2, corrected after the check of the branch; `.claude/outdated/manifests/wave_2_tasks.md`): built and PROVISIONAL (the builder's choice, contract section 7.2 rules 8 and 10: a step that cannot be written stops the reproducibility part with its ERROR.txt); she has not confirmed it.
  - **Waits for (wave 2):** should the export refuse when a step cannot be written as a recipe step (as built), or leave the plot out and name it.

Reason (2026-12-23): replaced: the audit dialog is gone (D-0662, D-0672); the old proposal was `tmpAI/panel/dialog_preview/PROPOSAL_for_eve.md`.
- [ ] **AUDIT-DIALOG-PREVIEWS** `[sonnet/high]` — proposal DONE (`tmpAI/panel/dialog_preview/PROPOSAL_for_eve.md`); waits for Eve.
  - **Waits for (wave 2):** whether the preview proposal still applies to the new dialog (lineage panel, D-0672).

Reason (2026-12-23): double: an umbrella; its lines are EXAMPLE-DATA-PATH-LIMIT (done), SESSION-IMPORT-KEY-EXISTS-1 (done), INCLUDE-PRIVATE-LOADER-1 and ARGS-REFUSE-RC-FNAME-1 (open); figure size: no limit (D-0064).
- [ ] **SECURITY-FINDINGS-2026-11-17** `[sonnet/medium]` [records] — all wait for Eve; sections named in `tmpAI/panel/recipe_arguments/REPORT_for_eve.md` (questions 6, 8, 9, 10). One line each:
  - path containment check (PA02) is inactive in the app, against the spec;
  - a session zip can overwrite an existing session;
  - the `!include` constructor is registered on the global YAML loader;
  - risky plain parameters (`format_string`, `rc`, `fname`);
  - no limit on figure size (D-0064 says no limit now).
  - **Waits for (wave 2):** questions 6, 8, 9, 10 of the security findings.

Reason (2026-12-23): replaced: the history walk of `test_decision_ledger.py` starts after commit b5ed50ab.
- [ ] **LEDGER-HISTORY-EXCEPTION** `[sonnet/low]` — open, needs Eve's yes. One past ledger version (commit b5ed50ab) holds D-0852 with 11 fields; the walk over the history in `app/tests/test_decision_ledger.py` (the test named test_every_version_of_the_ledger_in_git...) fails on it. History is not rewritten. Needs her yes for a named exception, like the one of commit 48cc102e.

Reason (2026-12-23): replaced: decided by D-0923 and D-0924 (RECIPE-ID-CHECK-SCRIPT-1 and the task of option b).
- [ ] **RECIPE-ID-UNIQUE-STUDY** `[sonnet/medium]`: study the mechanism that keeps two recipes from sharing an id in the directories the app reads: a check at app launch (the newer of two same-id recipes is refused), a check when a recipe is added to a folder (a script, possibly in TEST_LAB), a check at save in BLUEPRINT later. The coordinator proposes; Eve decides. Also study Eve's note: a session delete removes only the stored files that no other session uses. Decided for the need: D-0914 (the id in the stored file name is option a, built under H-10).

Reason (2026-12-23): premise gone: there is no box to untick (D-1315, one bundle).
- [ ] **EXPORT-NO-CONFIRM-1** `[sonnet/low]` — to confirm with Eve. A plain successful download (box unticked) shows no confirmation; only failures and reproducibility exports have a notice. Option: one line after every export. Evidence: `tmpAI/panel/export_box/builder_report.md` ("What the user now sees after a download").
  - **Waits for (wave 2):** one line after every export, yes or no.

Reason (2026-12-23): premise gone: one bundle (D-1315); the "NOT built" README text is no longer in the export code.
- [ ] **EXPORT-README-AFTER-WRITE-1** `[sonnet/low]` — to confirm with Eve. If an exception comes after the recipe file of the reproducibility part was already written, the README says NOT built while a recipe file stands beside ERROR.txt. It errs on the safe side. Evidence: `tmpAI/panel/export_box/REVIEW_2.md` part 1, item 2.
  - **Waits for (wave 2):** keep the safe-side README text, yes or no.

Reason (2026-12-23): replaced by D-1315 (one bundle, no tick boxes).
- [ ] **EXPORT-MODES-QUESTION-1** `[opus/high]`: What Eve's two export modes mean exactly: A as built (publication always, a tick adds reproducibility), B a choice of three as the UML picture EXP-MODES draws it, C two downloads; and where the warning about sensitive data stands. Records, design pages, the picture and the code differ; ADR-097 says the publication part holds no data tables while the code and the user guide put the tier 1 and tier 2 tables in it. WAITS FOR EVE. Evidence: `tmpAI/panel/export_simplify/MODES_for_eve_2026-11-18.md`. DECIDED 2026-11-18 (D-0298): two ticks, Publication and Reproducibility, and one Export button; at least one on; both on = one zip. Still open with Eve: the warning about sensitive raw data; the publication part and its data tables against ADR-097. The warning is decided (D-0301). Still open: the publication part and its data tables against ADR-097.
  - **Waits for (wave 2):** do the Publication zip's data tables (T1/T2) stay despite ADR-097.
  - Merged 2026-12-17 from EXPORT-MODES: **EXPORT-MODES** `[opus/high]` — not started. The export in two cases (only explored; audit used) and two modes, one source for the three renderings. D-0187, D-0188, D-0189, D-0190, D-0191, D-0192, D-0193. Five points wait for Eve. Evidence: `tmpAI/panel/export_modes/export_modes_compare.md`; channel message M153.
  - Merged 2026-12-17 from EXP-MODES-DIAGRAM: **EXP-MODES-DIAGRAM** `[sonnet/medium]` — waits for Eve: the proposed text is in `tmpAI/panel/export_modes/EXP-MODES_new_text.md`.

Reason (2026-12-23): double: what is left is TL9-SCREEN.
- [ ] **TESTLAB-ID-SCRIPT-UPDATE** `[sonnet/medium]` the wait is over (2026-12-19): D-1176 decided the trim, and slice TL4 built it (`libs/test_lab/src/test_lab/reading.py`). Her words: the user verifies the consistency of the ids with the script in the lab. Confirmed by D-0951 (2026-12-02: the app does not change ids, it warns). What is left is the screen, TL9-SCREEN.

Reason (2026-12-23): double: one correction pass in GALLERY-PANEL-TAXONOMY-AND-CHECK (D-1560).
- [ ] **GALLERY-CONTENT-CORRECTIONS** `[sonnet/high]` — three examples teach something wrong (heatmap_correlation, tile_simple, dumbbell); tags and texts are unreliable. Waits for the owner's choices Q5 and Q6 of `tmpAI/panel/gallery_study/TABLE_FOR_THE_OWNER.md`. [Record corrected 2026-11-21: questions Q5 and Q6 are answered (ledger D-0401, D-0402); what this task waits for is her reading of `tmpAI/panel/gallery_verify/TABLE_FOR_THE_OWNER.md`.]
  - **Waits for (wave 2):** her reading of tmpAI/panel/gallery_verify/TABLE_FOR_THE_OWNER.md. (checked 2026-12-17: not settled: the table it waits for is gone; a scout re-checks heatmap_correlation, tile_simple and dumbbell)
