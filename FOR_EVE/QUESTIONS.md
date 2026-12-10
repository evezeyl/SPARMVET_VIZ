# Questions for Eve

2026-12-03 (fourth round): section 7 rewritten in plain words; 20, 21, 33, 34, 35 moved to agent tasks.

Owner: the coordinator. Scribe refresh 2026-12-02: reorganised into the sections Eve asked for (1. Blocking, 2. Recipe for the demo, 3. HOME, not blocking, 4. GALLERY, not blocking, 5. BLUEPRINT, 6. TEST_LAB, 7. Other). Earlier refreshes are in git.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here.

## 1. Blocking

Items that block a branch, a slice, or work planned now. Each item says what it blocks.

No open item in section 1.

## 2. Recipe for the demo

About the recipe spec and the deployment lists. Items 120 to 123 come from the review of 2026-12-10 (tasks.md, "Order (2026-12-10)").

**120. A rule for the number of rows of a table (RECIPE-ROW-COUNT-ASSERT). (Answer this first.)**
- What is chosen: whether a recipe may state how many rows a table must have, and what happens when it has another number.
- Why it matters: an example. Your information table has exactly one row, and a join uses a key that is the same on every line. If a second row slips in, every row of the other table is doubled (3 rows become 6). If the table is empty, an inner join empties the other table (3 rows become 0). Nothing warns (`.claude/design/current_limits.md` line 42, run on 2026-11-28: constant key, 3 rows joined with 0, 1 and 2 rows give inner 0, 3, 6 and left 3, 3, 6).
- What exists today (verified): a join step can already carry `validate: m:1` (the form offers it, `libs/transformer/src/transformer/actions/polars_calls.py:91`); with 2 rows the join then fails with "did not fulfill m:1 validation" (run, current_limits.md line 42). So a join can protect itself, but only if the recipe maker thinks of it, and it does not say "this table must have one row". I found no step or rule that checks a row count (searched `libs/transformer/src`).
- Options:
  a. A rule on the table in the recipe ("exactly N rows" or "at most N"), checked when the recipe loads and when data is uploaded, with a plain refusal that names the table and the count. Pro: one place, found before any figure is drawn; works for every recipe. Con: it adds a key to the recipe spec (D-0033: unknown keys are refused, so the spec and the checker change).
  b. A visible step in the table's steps that stops the build with a plain message when the count is wrong. Pro: no new key in the table; the check is a step you can see in the recipe. Con: a new action to add and document; it only runs when the table is built, so it is found later than in a.
  c. Only the preparation script checks. Pro: nothing to build. Con: nothing protects an upload or a table changed by hand; this is the case that fails silently.
  d. Do nothing new; tell recipe makers to write `validate: m:1` on such joins. Pro: works now. Con: protects only the joins where the maker remembers; the table itself is not checked.
- Recommendation: a, with d written in the recipe guide meanwhile. Reason: the damage is silent and the user cannot see it in a figure; a refusal at load costs the user nothing, and it says "this table must have one row" where the intent is. Eve decides, because it changes the recipe spec.
- Decisions: D-0033, D-0706 (after the demo; options a, b, c as above). Blocks: silent wrong tables in the deployment.

**121. The same plot id in two recipes (PLOT-ID-RULE-CONFLICT).**
- What is chosen: the wording of the rule for plot ids. Either per recipe (D-0771, decided 2026-11-29), or once for the whole folder as section 8 of `rules_data_analysis_recipe_structure.md` and check X5 say today.
- Why it matters: the stored files and the sessions carry the recipe id, so two recipes may share a plot id without mixing. The check X5 still refuses it (`libs/utils/src/utils/recipe_check.py:1404`); only the Gallery manager runs it.
- Options: a. follow D-0771 (per recipe; the code and the rule text change); b. keep the folder-wide rule and undo D-0771 for plots.
- Recommendation: a, the decided rule; Eve confirms only the wording (task text).
- Decisions: D-0771 (replaces D-0534). Task PLOT-ID-RULE-CONFLICT.

**122. An isolate table for the cgMLST pairs (CGMLST-ISOLATE-TABLE).**
- What is chosen: whether the cgMLST pair table gets an isolate table (one row per isolate). The pair table would then be joined on isolate1 and isolate2, and a removal would reach both columns.
- Why it matters: today the pair table has no entity id on purpose, because an id key on a table with two id columns gives incorrect results (D-1063 confirms D-0702; `current_limits.md` line 27).
- Options: a. build the isolate table (the panel in `tmpAI/panel/cgmlst_entity_id/`: scientist and architect agree on it); b. keep option 1 (no entity id on the pair table).
- Recommendation: a, as the panel's agreed view (task text). Eve says yes or no.
- Decisions: D-1063, D-0702. Task CGMLST-ISOLATE-TABLE.

**123. Which test-only recipes a deployment lists (LISTED-RECIPES-OPEN).**
- What is chosen: how each deployment decides which recipes HOME offers.
- How it works today (verified): the deployment file may have the key `listed_data_analysis_recipes`; with it, HOME offers exactly the named recipes and a name not in the folder stops the app with a plain message; without it, every recipe of the folder is offered (`app/src/bootloader.py:544-575`). So today the list is a positive list. Three files use it: `testing/deployments/202612_demo_deployment.yaml`, `cgmlst_full_default.yaml` and the release settings. `testing/deployments/local.yaml`, `web-demo.yaml` and `demo-vetinst.yaml` have no list and read the folder `testing/recipes/` (5 recipes, among them the stress test and the test-only ones). Note: the file the task calls `config/deployment/local/local.yaml` is `testing/deployments/local.yaml`.
- Why it matters: a person who opens `web-demo` or `demo-vetinst` sees the test-only recipes next to the real ones. In local.yaml the missing list is useful: tests in 10 test files name this file and open test-only recipes through it (listing only 3 would break them).
- Options:
  a. Keep it as it is: a list only where a deployment is shown to others (demo, release); local.yaml stays without one. Pro: nothing breaks; the demo already works. Con: web-demo and demo-vetinst still show test recipes.
  b. a plus a list for web-demo and demo-vetinst too. Pro: nothing for the public to see that is test-only. Con: two more files to keep in step with the recipes; a new recipe is invisible until added (that is the point of a positive list).
  c. Change to an exclusion list (everything except the named test recipes). Pro: a new real recipe appears by itself. Con: a new test recipe appears for everybody until someone lists it; this is the unsafe direction for a shared deployment; also a second key and a second rule.
- Recommendation: b. Reason: a positive list is already built and tested (the demo and the release use it), it fails safe, and the only cost is one line per new recipe. local.yaml stays without a list (your tests need the whole folder).
- Decisions: D-0872 (hide test-only recipes by the deployment's list for now; other options studied later). Blocks nothing.

## 3. HOME, not blocking

About HOME: the sessions, the id log, the audit, the Filters, the lineage ("Path of the data") and the HOME screen.

Items 19, 22 to 25, 30, 40 to 59, 62 to 64, 66 to 69 are answered (2026-12-02 and 2026-12-03), except 65, which is deferred (see "Deferred after 2 - DEMO"); see the answered index. Items 60 and 61 (section 1) are answered too. Items 73 and 74 are answered too (2026-12-03: D-1043 to D-1045).

Reviewed 2026-12-10: items 124 to 126 added (from tasks.md "Needs Eve's word before build", review of the deferred items).

**124. The colours and symbols of the lineage map (LINEAGE-LEGEND-1).**
- What is chosen: whether the colours and symbols of the map in "Path of the data" stay as they are. Built now (`ui_implementation_contract.md` section 2, D-0916, D-0925, D-0926): grey = can be viewed, not edited (source files, the figure of a plot); teal = an editable place whose lineage can be followed; red = a place where the lineage cannot yet be followed (still editable, D-0925); black = chosen; amber = built from the chosen place; `*` = holds an audit step; square = table, circle = figure; hover gives an outline and no colour change. The legend says each meaning once.
- Why it matters: D-0862 (2026-11-30) asked to review the colours after the demo so that colour shows something useful, for example risky places or places with steps that can be followed. Since then you confirmed this very legend on 2026-12-01 (D-0916): red already means "steps cannot yet be followed" and teal "can be followed", which is your second example. What is not shown is "risky places". An example of a risky place: a table that many plots read, where one audit step changes many figures.
- Options:
  a. Keep as built (the colours of D-0916). Pro: confirmed by you, tested, nothing to change. Con: no signal for risk.
  b. Keep the colours and add a risk mark (a small symbol, not a colour, so the meaning of the colours does not change), for example for a table that more than a number of plots are built from. Pro: shows the risk you named. Con: you must say what counts as risky and the number; a new symbol in the legend.
  c. Change the colours. Pro: none that I can name. Con: breaks the confirmed legend and its tests.
- Recommendation: a for now, and b only if you name what is risky. Reason: D-0862 was answered in large part by D-0916; the open part is a definition of "risky" that only you can give. I did not find a decision that defines it.
- Decisions: D-0862, D-0854, D-0916, D-0925, D-0926.

**125. Session limits: a warning or a refusal above 20 sessions (SESSION-GROWTH-LIMITS-CONFIG).**
- What is chosen: whether going over the limits (10 GB on disk in total and 20 sessions, both settable in the deployment file) is a warning or a refusal.
- Why it matters: a refusal stops the user from working; a warning deletes nothing (D-0722).
- Options: a. a warning (as built; the agent's reading); b. a refusal above 20 sessions.
- Recommendation: a (the agent's reading in the task; Eve confirms).
- Decisions: D-0994, D-0997, D-0722, D-1015.

**126. A tag on an earlier session whose data was changed by hand (HOME-TAG-EARLIER-SESSION-1).**
- What is chosen: whether the earlier session gets a visible tag when its data file was changed by hand and a new session was made for the changed file.
- How it works today (verified): the new session records the event `found_on_disk` and HOME shows one notice with the file name, the date and the earlier session (`app/modules/session_manager.py:638-657`). The earlier session is not touched (D-0825, your option a). So the earlier session's card gives no sign that its data file no longer matches. Whether this detector is still reached after the recipe stopped naming data files (W5) is not verified in this pass: ask the builder before relying on the tag.
- Why it matters: an example. You change `metadata.tsv` by hand and open the recipe; a new session starts, and the old one still looks fine in the list. A week later you open the old one and do not know that its file is another file.
- Options:
  a. No tag (as built). Pro: the earlier session stays exactly as saved, as D-0825 says; nothing to build. Con: the card is silent.
  b. A tag shown on the card only, computed when the list is drawn (the register file is not changed). Pro: respects D-0825 (nothing written to the earlier session). Con: it must compare the file now with the recorded hash at each draw; it needs the file to be there.
  c. Write the tag into the earlier session's register. Pro: simple to show. Con: changes the earlier session after the fact, against D-0825.
- Recommendation: b, when the session behaviour is reviewed (D-0826 says after the demo, with the session behaviour). It informs and changes nothing (principle 3). If you prefer, leave it deferred: it blocks nothing.
- Decisions: D-0825, D-0826 (Q-034).

## 4. GALLERY, not blocking









About the GALLERY user space: the Gallery texts, the info fields, the pictures.

Item 39 is answered (2026-12-02); see the answered index.

**127. The Gallery texts that changed (GALLERY-TEXTS-SHOW-EVE).**
- What is chosen: when you review the Gallery texts that changed. Your decision of 2026-12-02 (D-0933): the texts were rewritten without showing you each one; you review them after the demo, from Tuesday 2026-12-08 ("your task is to review the text shown"). The demo is past (D-1046 put it on Monday 2026-12-07).
- Why it matters: the texts (`example_meta.md` of the 34 examples and their info fields) are what a user reads to choose and read a plot; the pictures you see first (D-0892, each changed picture is shown to you before it is written). Until you read them, they are the agents' words, not yours.
- Options:
  a. Review now: the coordinator shows you the changed texts in one batch, with the old and new text side by side. Pro: it was your own plan for this week. Con: it takes your reading time (34 texts).
  b. Review later, in batches by family (Distribution, Comparison and the others). Pro: shorter sittings. Con: texts stay unreviewed longer.
  c. Review only the texts the agents mark as changed in meaning (not in spelling). Pro: least reading. Con: depends on the agents' judgment of "meaning".
- Recommendation: b, starting with the examples used in the demo. Reason: the demo examples are the ones other people see; the rest can follow in batches. This is only an order of work; you decide.
- Decisions: D-0933, D-1046, D-0892.

## 5. BLUEPRINT

About the BLUEPRINT user space. No numbered open question today. BLUEPRINT is active as a first version (D-1166, 2026-12-10). The design is in `tmpAI/panel/blueprint_testlab_study/round2/design.md`.

Q-026 (Blueprint lists only the recipes of the app folder) is answered by the BLUEPRINT decisions of 2026-12-10 (see the answered index). Items 97 to 104, 112 and 113 are answered (2026-12-10, D-1148 to D-1157; see the answered index).

## 6. TEST_LAB

Items 105 to 113 are answered (2026-12-10, D-1156 to D-1165; see the answered index). Items 91 to 96 are asked again after the review of TEST_LAB's purpose (D-1147).

**114. Three old pieces of code that do a job another tool already does (item 109 asked again, in clearer words).**
- What is chosen: every function of TEST_LAB stays (D-1162). The question is only about duplicate code, in three places:
  1. the command line of the dummy-data tool (`aqua_synthesizer.py`, used by no screen; it ignores its options for errors and has no seed). The dummy data itself stays, as a screen tool, fixed to D-1159;
  2. the Excel extractor (`extractor.py`), a second way to turn Excel sheets into TSV beside the reformatter, which no screen calls. The conversion of Excel and CSV to TSV stays;
  3. the step that changes all ids of a column at once (`EC_01` became `EC-01` and stopped matching; `010` became `0`). The id matching stays, with suggestions accepted one by one (D-1160).
- Also: an id correction is written into a corrected copy of the FILE, never as a step in the recipe, because HOME completes the ids before the recipe's steps run, so a renamed id gives two rows for one sample (verified by a run).
- Why it matters: example: the dummy-data command line turned the ids 001, 002, 003 into 2, 3, 2. An id fix written as a tier-1 step, for example renaming `S-009` to `S009`, leaves two `S009` rows, one of them empty.
- Options:
  a. Retire the three pieces of duplicate code, keep every function; ids are corrected in the files.
  b. Keep them.
- Recommendation: a.
- Decisions: D-1162, D-1159, D-1160, ADR-084 section 6 ("bake in" a fix into the recipe: reconsidered by option a).

The four questions below come from the TEST_LAB data-matching study, round 3 (`tmpAI/panel/testlab_study/round3/data_matching_study.md`, section 4, and the review `round3/review_sonnet.md`). Each gives the study's recommendation; Eve decides.

**115. Trimming the ends of every cell, not only the ids (in the corrected copy only).**
- What is chosen: whether spaces at the start and end are removed from every cell of a table, or from the ids only, in the corrected copy that TEST_LAB writes. HOME keeps the recipe's `strip` and never changes an id.
- Why it matters: with trimming off, `S1` and `S1 ` (a space at the end) are two samples; a field `Norway ` is a different value from `Norway` in a filter.
- Options: a. every cell, ends only; inner spaces are never collapsed automatically; b. the ids only (D-0707: "where the recipe maker asks").
- Recommendation (study, question 1): a.
- Decisions: D-0707, D-0996 (trimming of ids stays the recipe's strip), D-1161, D-1160.

**116. Unicode forms: NFC automatically, never NFKC.**
- What is chosen: the fixed list of invisible characters is removed and the Unicode form NFC is applied automatically; NFKC is never applied.
- Why it matters: `Café` written with a combining accent is a second sample beside `Café` (two ids, no warning today). NFKC would also change `²` to `2` and full-width digits, which changes meaning.
- Options: a. NFC automatically, never NFKC; b. no automatic form change (the user decides each case).
- Recommendation (study, question 2): a. The study's tests keep `²` and full-width digits unchanged.
- Decisions: D-1161, D-1164 (UTF-8 for all written files).

**117. HOME's warning on capitals and invisible look-alikes.**
- What is chosen: whether HOME's warning about two ids that look the same covers capitals only (D-0951), or also the invisible look-alikes (a zero-width space, a byte-order mark, a non-breaking space when `strip` is off). The same function serves the set check of TEST_LAB.
- Why it matters: `S010` in the metadata and `s010` in an AMR file are two samples in HOME today, and nothing warns; `S1` with an invisible space is also a second id with no warning.
- Options: a. capitals only (D-0951); b. capitals and invisible look-alikes. HOME only warns in both cases and never changes an id (D-0996).
- Recommendation (study, question 3): b. The other levels stay in TEST_LAB.
- Decisions: D-0951, D-0996, D-1161. Task ID-LOOKALIKE-WARN-1.

**118. When the corrected copy may be written.**
- What is chosen: whether TEST_LAB writes the corrected copy when the user chose "keep separate" for a group, even if the groups were not merged. Every group must be decided before any copy is written.
- Why it matters: a user who decides that two ids are different must still get a copy, but a copy must never be written while a group is open.
- Options: a. only when the groups are merged; b. when every group is decided, "keep separate" counting as a decision.
- Recommendation (study, section 2, option B, "recommended"): b.
- Decisions: D-1161, D-1160, D-0951.

**119. A replay of the same files reuses the choices already made.**
- What is chosen: when the same files come back with the same choices, the copies are byte-identical; when a file has changed, the earlier choices apply only to the exact values listed, and only new groups are asked about.
- Why it matters: a user who re-sends a corrected file should not answer the same questions again, and should be told when the input changed (the sha256 is compared).
- Options: a. reuse the choices and ask only for new groups; b. ask every time.
- Recommendation (study, question 5): a.
- Decisions: D-1161, D-1160.

**Not in these questions.** The study's missing points go to the TEST_LAB design, not to Eve's questions now: a header edit breaks the recipe's `original_name`; a decimal-comma conversion changes values; repeats in data tables (not only the metadata); Excel input; a group spanning the metadata and a data table. The study's flags 2 (UTF-16 refusal) and 4 (line numbers of repeats) are bugs and are tasks UTF16-REFUSAL-MESSAGE-1 and ID-DUPLICATE-LINE-NUMBERS-1, not questions.

Q-028 (TEST_LAB uses `sample_id` when the join key is empty; its old text is in git, commit 2a4c2056, recommendation b): goes to the BLUEPRINT and TEST_LAB design as a requirement, because the scaffold moves to BLUEPRINT (D-1163): the join key is always asked from the user and never filled in silently. As built it is both pre-filled with "sample_id" (`app/handlers/test_lab_handlers.py:341`) and replaced by "sample_id" when empty (`:423`, `:425`). Tasks: BLUEPRINT-REBUILD-STUDY and TESTLAB-REVIEW-1 carry it; no task line names it yet.





## 7. Other (records, documents, process)

**What this section is.** These items are NOT about sessions or the app's behaviour. They are housekeeping of the project's own documents, scripts and records, found by a documentation review on 2026-12-02. Your session redesign does not touch them.

**Reworked 2026-12-03.** Six of the nine earlier items (20, 21, 33, 34, 35, and the reference part of 36) are already settled by existing rules, so they should not have been asked:
- documentation must match the code and the rules ("sync mandate", `rules_documentation_aesthetics.md` section 1);
- the UML model is kept in step with the app (`workspace_standard.md`, "UML & ADR Sync Law");
- contradictions in the records are fixed by agents.
They are now tasks for agents, after the demo (task DOC-HOUSEKEEPING-2026-12 in `tasks.md`). Only the items below need you, because they touch your own file, your own rule, your own documents, or your licence.

## Deferred after 2 - DEMO

One line each: what, the ledger number, the task or the place.

Reviewed 2026-12-10 (demo past, D-1166): only what is still deferred stays here; active items are tasks in .claude/tasks/tasks.md.

- Update of a session to the current recipe: D-0958, task SESSION-UPDATE-TO-TEMPLATE; deferred, Eve said "later".
- Tag on an earlier session whose data was changed by hand: D-0826, D-0825, task HOME-TAG-EARLIER-SESSION-1; the tag is not decided (question 126).
- Release versioning and a format number for export bundles: D-0824, task RELEASE-FORMAT-NUMBER-1; before the first release (RELEASE-READINESS, D-0964).
- D-3, publishing the demo data: D-0912; Eve's own step (her fork first, then the Norwegian Veterinary Institute).
- Engine refactor and the Gallery engine plan: D-0856, D-0964, task ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1; part of the renewal.
- Maintenance panel of sessions (sortable list, multi-select delete): D-0944, task SESSION-REGISTER-S11; LATER, waits for S3 and S5.
- Galaxy and IRIDA (23-C to 23-E, PIPELINE-PATHS-GALAXY, current_limits.md line 62): D-1048, D-0976; waits for the Galaxy study.
- Other deferred tasks (tasks.md), reason as the review of 2026-12-10 gives it: THEME-BUILDER-PROPOSAL-1 (waits for Eve's yes, D-0256); DEFERRED-SHORT-KEYS-1 (only if needed, D-0242); STAT-FUNCTION-POLARS-WAY-LATER-1 and USER-FUNCTIONS-EVALUATION-LATER-1 (reopen on need, D-0275, D-0276); STAT-FUNCTION-NONFINITE-WARN-1 (waits with the text form, D-0261); CODE-DOCS-RETROSPECTIVE (pre-deployment sprint not begun); VIZ-GEOM-MAP-1 and GALLERY-MAP (architecture choice; Solution B study); GALLERY-FLOW (needs a design pass and an ADR); EXPORT-TUBEMAP (blocked by the stability of BLUEPRINT); UX-PLOTSTYLE-1 (too much for now); RECIPE-STEPS-TRIED (waits for her recipe draft path); DATA-PATHS-FULL-IN-EXPORT-AND-SESSION (her choice a, b or c); OTHER-PYTHON-PATHS-1 and CONTAINER-RECIPE-UPDATE-1 (D-0263; container deferred); RESEARCH-LIMS-1 (LIMS project); RECIPE-SWITCH-AUDIT-RECIPE (parked, D-0690); DECISION-HASH-REMOVE-1 (gate: the audit export texts, D-0025, D-0345); WHOLE-PICTURE-SOURCES-MOVE and LINEAGE-SCOPE-STUDY-MOVE (when the build they describe is merged, D-0691); DEPS-REVIEW-1 (no upgrade until more advanced, Eve 2026-11-05).

Removed from this section 2026-12-10 (answered, done, superseded, or active; they live in tasks.md or in the answered index): BLUEPRINT's sessions (D-1030 now active under D-1166); the hold on BLUEPRINT and TEST_LAB (D-0846, D-0847, D-0848; superseded by D-1166); Q-026 and Q-028 (their texts are not in the working tree: see sections 5 and 6); Q-027 (answered by D-0305); Q-017 b and l, Q-018 j, k and e (active or studied, see tasks); Q-020 and Q-021 (done, D-0830 and D-0831 in merge 707a564a); Q-024 (active, GALLERY-INDEX-FILE-TEST-1); Q-044 (superseded by D-0950); the session default study (superseded by D-0966 and D-1034); the source table read-only, the plot place, the legend, the Show buttons (answered or done); the BLUEPRINT engine study (active); the colour meaning of the map (question 124); the virulence genes (done); D-4 (active: D-0913 says right after the demo); the column drop wording (T1 and T2 answered by D-0878; chooser wording active).

## Answered index

One line per answer, newest first. Her words are in git and in the ledger.

- Q-026 (Blueprint lists only the recipes of the app folder): answered by the BLUEPRINT decisions of 2026-12-10: BLUEPRINT never reads HOME's folder or state by itself (D-1133); exports go to a user-named folder with a dated name and an id-clash warning (D-1142); any recipe file the user names can be imported (D-1105). The places study of D-0394 only decides where HOME stores recipes.
- 105 to 113 and the names line: D-1156 to D-1165 (TEST_LAB for scientists and developers, gated by the deployment; dummy data with the same ids in every file; set check with suggestions; one id check for HOME and TEST_LAB, a study of data-matching problems; what TEST_LAB is for; scaffold to BLUEPRINT; UTF-8; parent paths for shipped data; several users later; name-length guidelines).
- 97 to 104: example-data paths from the recipe's folder (D-1148); branching at the end of a tier (D-1149); clean CLI context, app rules not erasable (D-1150); plan for several users (D-1151, keys: item 113); keyring (D-1152); input_fields editable, names and types sent (D-1153); summary per action, view of the field and engine help (D-1154); one writer (D-1155).
- 90 to 96: bug fixes yes; review TEST_LAB's purpose and functions first, then propose the questions again: D-1147.
- 89: BLUEPRINT sessions as in HOME, separate folder: D-1144; branching and the lineage map: D-1145.
- 88: the Claude helper: recipe sent, data only on request; key kept safely; on/off; API and login with a toggle: D-1143.
- 87: export only when it passes the check; dated name; example-data file; id clash warning: D-1142.
- 86: Opus for the panel, then a review on Sonnet: D-1132.
- 75: question 4 (publish to ghcr.io too, or by hand only) answered: D-1079 (Docker Hub and ghcr.io), D-1080. Your push to Docker Hub is still a to-do on your machine.
- 76: D-1088, confirmed by D-1121.
- 77: D-1089.
- 78: (b), LaTeX (TinyTeX) in every build: D-1091.
- 79: (a), Quarto fetched at first start in the uv way; the uv way needs the internet: D-1093.
- 80: (b), exports also written to an exports folder; the folder sits inside the user data folder: D-1095, refined by D-1100.
- 81: (a), the environment variable wins over the settings file; start options win over it; a deployment may lock folders: D-1096, refined by D-1118.
- 82: later, settled by 84; the documentation link relative and the online docs: D-1097.
- 83: (b), writable recipes folder: D-1098.
- 84: the sub-address of Galaxy: D-1099.
- 84: answered 2026-12-06 (clarification relayed by session sparmvet-viz-55): D-1060.
- 85: answered 2026-12-06 (option a): D-1062.

- 2026-12-04, items 76, 77, 79, 80, 81, 82, 83 (2026-12-06 processing: the ledger lines D-1048, D-1049, D-1051 to D-1055 and the tasks of the 2026-12-04 block of tasks.md): recorded. Items 73 and 74 were recorded earlier (D-1043 to D-1045) and removed on 2026-12-06. Items 75 and 78 were recorded (D-1047, D-1056) and removed on 2026-12-06; the verification of branch 2 is task PLOT-ID-BRANCH-VERIFY.

- 2026-12-03, item 74 (W4a: the old session logs deleted with the sessions, the waiting folder kept, a zip without a copy refused, option a for the logs; "1a. 2 and 3 keep"): Recorded (2026-12-03): D-1045.
- 2026-12-03, item 73 (W7 for the demo kept as built; a changed template: a new session without deleting the old one after the demo, a later conversion and a log of template changes): Recorded (2026-12-03): D-1043, D-1044.
- 2026-12-03, item 72 (the ledger history check starts at 22c8a395, option a): Recorded (2026-12-03): D-1042.
- 2026-12-03, item 47 (the UML diagram pictures: no export for now, the model will be refactored): Recorded (2026-12-03): D-1040.
- 2026-12-03, item 36 (five scratch files: the demo build plan moves to the studies folder, option a; the sorting note is temporary and stays; files 3 to 5 stay in scratch): Recorded (2026-12-03): D-1039.
- 2026-12-03, item 32 (old notices: a tombstone is deleted one week after its date, option a, with her change: while development is active): Recorded (2026-12-03): D-1038.
- 2026-12-03, item 31 (three knowledge files added to the list in CLAUDE.md section 3.4, option a): Recorded (2026-12-03): D-1037.

- 20, 21, 33, 34, 35 (2026-12-03): not questions for Eve; settled by existing rules (documentation sync, UML sync, records fixed by agents); task DOC-HOUSEKEEPING-2026-12.

- 2026-12-03, item 70 (the session as a sandbox: its own folder holds its template copy and its data; the shared store goes; option a): Recorded (2026-12-03): D-1034; readings D-1036 (PROVISIONAL).
- 2026-12-03, item 71 (the cgMLST template: Eve moves it into `testing/recipes/`, then an agent checks the demo, option a): Recorded (2026-12-03): D-1035.
- 2026-12-03, item 61 (a changed template: question 1 a, the old session is deleted first; question 2 V3, after the demo): Recorded (2026-12-03): D-1028, D-1029.
- 2026-12-03, item 65 (where BLUEPRINT keeps its work): Deferred to the BLUEPRINT redesign (2026-12-03): D-1030.
- 2026-12-03, item 67 (which templates each installation offers; the launch command decides what runs; study after the demo; question 1 read as "not now" by an agent, to confirm; question 2 is item 71): Recorded (2026-12-03): D-1031.
- 2026-12-03, item 69 (the session copy: points 1 to 3 kept as built; point 4, the session as a sandbox, consequences in item 70): Recorded (2026-12-03): D-1032, D-1033.
- 2026-12-03, item 60 (the example-data file: a YAML file `<template id>.data.yaml` next to the template, option a): Recorded (2026-12-03): D-1022.
- 2026-12-03, item 62 (the session zip carries the template copy now, as a small slice before W4, option a): Recorded (2026-12-03): D-1023.
- 2026-12-03, item 63 (W4 raises the session format number to 10; the earlier sessions are deleted by an agent, option a): Recorded (2026-12-03): D-1024.
- 2026-12-03, item 64 (BLUEPRINT edits draft templates, with sessions; exports a production template after validation; answer: the session holds the recipe): Recorded (2026-12-03): D-1025.
- 2026-12-03, item 66 (a session made before the versions were recorded is refused, option b): Recorded (2026-12-03): D-1026.
- 2026-12-03, item 68 (every template, fixture and test-data folder must work under the new mechanism; the four options are replaced): Recorded (2026-12-03): D-1027.

- 2026-12-02, fourth round, item 59 (the coordinator gives Eve the exact folders for the old sessions and id logs; she deletes them): Recorded (2026-12-02): D-1009.
- 2026-12-02, fourth round, item 55 (deleting the only copy: the words name what goes and say the template and the user's own files stay): Recorded (2026-12-02): D-1008.
- 2026-12-02, fourth round, item 52 (the data file is named in a deployment setting that an environment variable can override): Recorded (2026-12-02): D-1007.
- 2026-12-02, fourth round, item 50 (a new session on other main data starts from the template in the list): Recorded (2026-12-02): D-1006.
- 2026-12-02, fourth round, item 58 (S7, the metadata update of a session, is built before the demo; overrides the recommendation b): Recorded (2026-12-02): D-1005.
- 2026-12-02, fourth round, item 57 (the export warns above the zip limit of 500 MB, monitored): Recorded (2026-12-02): D-1004.
- 2026-12-02, fourth round, item 56 (the 20 sessions and total size limits are a warning only): Recorded (2026-12-02): D-1003.
- 2026-12-02, fourth round, item 54 (the session's recipe copy is checked at every opening): Recorded (2026-12-02): D-1002.
- 2026-12-02, fourth round, item 53 (very large data is always copied into the session, with the growth warning): Recorded (2026-12-02): D-1001.
- 2026-12-02, fourth round, item 51 (source.type stays in the recipe; to be reviewed later): Recorded (2026-12-02): D-1000.
- 2026-12-02, fourth round, item 49 (one session per recipe and the exact same set of data files): Recorded (2026-12-02): D-0999.
- 2026-12-02, fourth round, item 44 (the joined-table tag marks only the joins the app does not follow): Recorded (2026-12-02): D-0998.
- 2026-12-02, third round, item 19 (a missing recipe copy at Restore: refused; the export carries the recipes): D-0980 (confirms D-0960).
- 2026-12-02, third round, item 22 (what the session export carries: recipe and TSV data, no tick, size warning above a limit): D-0981.
- 2026-12-02, third round, item 23 (deleting a session deletes its id log): D-0982.
- 2026-12-02, third round, item 24 (the id log of a session is carried in its zip): D-0983.
- 2026-12-02, third round, item 25 (all previous sessions and id logs are removed): D-0984.
- 2026-12-02, third round, item 26 (the ids of a metadata update: the union of D-0572): D-0985.
- 2026-12-02, third round, item 27 (the set of ids of a session does not change in an update): D-0986.
- 2026-12-02, third round, item 28 (re-measured rows and steps set aside: on the card and in Data Import): D-0987.
- 2026-12-02, third round, item 30 (empty text wording in the Filters dialog: kept; empty-list case open): D-0988.
- 2026-12-02, third round, item 38 (Gallery picture fingerprints: rewritten now, pixels identical): D-0989.
- 2026-12-02, third round, item 39 ("Method source" is the Gallery info label): D-0990.
- 2026-12-02, third round, item 40 (the right panel follows the mode after a round trip): D-0991.
- 2026-12-02, third round, item 41 (the Step to create switch kept only for a round trip to another space): D-0992.
- 2026-12-02, third round, item 42 (a value typed in the add-row form kept on a round trip): D-0993.
- 2026-12-02, third round, item 43 (growth limits 10 GB and 20 sessions, settable in the deployment file): D-0994 (replaces D-0932 and D-0943 on the numbers); refined by D-0997 (10 GB is the total of all the app's storage).
- 2026-12-02, third round, item 45 ("All rows" and the folded data panel kept at a recipe change; verify with the session change): D-0995.
- 2026-12-02, third round, item 46 (trimming of ids stays the recipe's strip; confirms D-0952): D-0996.
- 2026-12-02, item 48 (before the demo: the coordinator merges task/session-d5 and writes the design page for D-0954, no code): D-0957.
- 2026-12-02, item 29 (is "update to the current recipe" part of S7: for now no update, reconsider later): D-0958 (deferred, see "Deferred after 2 - DEMO").
- 2026-12-02, item 18 (session format number and the copy of the recipe: a session works on its own copy; an imported session of another app or engine version is refused for now): D-0954, D-0955, D-0956.
- 2026-12-02, item 16 (ids that differ only by capitals or spaces: the app warns, never changes an id; the checks also warn about capitals): D-0951 (after D-0946).
- 2026-12-02, item 13 (HOME does not reopen the last session by itself after a reload; the user presses Restore): b; D-0950 (replaces D-0849 on this point).
- 2026-12-02, item 12 (the lookup of a session keeps reading the session registers): a; D-0949.
- 2026-12-02, item 14 (tag of a joined table: the tables in join order, with the kind of each join; answered in chat): c + d; D-0948.
- 2026-12-02, second round, item 17 (Restore on an edited recipe: a restored session runs on its kept copy, Blueprint not part of it): option c, now; D-0947.
- 2026-12-02, second round, item 16 (trimming spaces around ids; reading PROVISIONAL, question back open): D-0946.
- 2026-12-02, second round, item 15 (session names and the refusal of old files): a, as built; D-0945.
- 2026-12-02, second round, item 11 (Restore and Delete per session; maintenance panel is SESSION-REGISTER-S11): a, as built; D-0944.
- 2026-12-02, second round, item 10 (growth notices: keep the limits of D-0932 and the words): a; D-0943.
- 2026-12-02, second round, item 9 (which deployments load Blueprint): b, no change to the deployment files now; D-0942.
- 2026-12-02, second round, item 7 (data-import test: wrap the engine's read errors, then narrow the test): D-0941.
- 2026-12-02, second round, item 4 (times written by the app: local time with offset kept): D-0940.
- 2026-12-02, item 1 (deleting a session's stored files): A, consistent with D-0722; D-0931.
- 2026-12-02, item 2 (growth notices, limits set in the deployment file; reading "10 G" as 10 sessions PROVISIONAL): D-0932.
- 2026-12-02, item 3 (Gallery texts shown after the demo, from Tuesday 2026-12-08): D-0933.
- 2026-12-02, item 5 (recommendations for CLAUDE.md, .aiignore, reports, Gallery pictures; superseded decisions are not current context): D-0934; the UML order of the same day: D-0939.
- 2026-12-02, item 6 (limits of the test machine, page eve-test-env.md confirmed; headless threshold stays load below 10): D-0935.
- 2026-12-02, item 8 (Gallery info fields: option b, contact required; brings forward the guide and the issue templates of D-0913): D-0937.
- 2026-12-02, item 37 (HOME returns to its previous open state after a visit to Gallery; fix now): D-0938.
- 2026-12-01, the D5 points of the session review (not questions; source: `tmpAI/reports/session-d5_builder.md`): D5 (b), carrying steps to other data, refused by her on 2026-11-28 (ledger D-0712: option C refused); D5 (c), where a session's data lives, answered by S5 (D-0720: the app keeps a copy of each upload); D5 (d), a running session follows a change of data or recipe, built by S1 (test `app/tests/test_steps_cannot_mix_live.py`); D5 (e), the metadata update, is slice S7: items 26 to 29.
- 2026-12-01, lost questions recovered (the cleanup of commit e84bfcc6 had removed them; texts from git 9b6083ba^ and 538f9053): Q-050 d, map colours: D-0898 (refined by D-0916, D-0925, D-0926). Q-050 f, range line: the principle is D-0915 (it must never say something false); the cause and the fix are open as task RANGE-LINE-CAUSE-1 (merged 28df5dd1). N-1, a table with plot data: D-0877 (D-0808 is the earlier line; the part that shows a table's own plot stays not built). N-6, Gallery after HOME: timing D-0895 (the big HOME and GALLERY changes before the demo); each changed picture is shown to her first, D-0892.
- 2026-12-01 night: unique recipe id, option a now, option b planned (D-0923, D-0924); red places are editable (D-0925); hover and keyboard focus get an outline (D-0926); column drop refused when a later step or plot reads the column (D-0927, replaces in part D-0371).
- 2026-12-01 evening: H-10 recipe id in the stored file name kept, unique id needed (D-0914); range line must never say something false, cause open as a task (D-0915); lineage map legend, colours and layout (D-0916); Gallery info view like HOME info, the field list open (D-0917); virulence per-sample form in the bar plot's own tier 3 (D-0918); violins trimmed to the real values (D-0919); the same reason at all places, information at deletion (D-0920); lollipop kept, fill colour on the simple box plot (D-0921); ledger history test, option a with a note (D-0922).
- 2026-12-01: Gallery data and the list of Gallery changes (D-0896 build scope: HOME and GALLERY now, BLUEPRINT and TEST_LAB deferred); read-only source files (D-0898, D-0899); Gallery review examples kept, steps where the data needs them, tags, log2 for MIC box and violin (D-0900 to D-0904); virulence bar plot without colour by gene, genes joined alphabetically, only the 11 APEC/STEC genes (D-0905, D-0906); demo recipes FIG-1 and CGM-1 (D-0907 to D-0910); D-2 two isolate columns (D-0911); D-3 (D-0912); D-4 (D-0913); the H-9 full join study (D-0897); the metadata repeated id refused in the file (D-0888); H-1 audit entry redesign and audit log before the demo (D-0886); H-2 (D-0887); H-3 (D-0888); H-4 virulence count (D-0889); H-5 several places, one at a time to view (D-0890); H-6 withdrawn (D-0891); H-7 Gallery axes and labels (D-0892); H-8 filter form stays in the left panel (D-0893); the logs stay in the app folder (D-0894, Q-039); the testing folder move before the demo (D-0895, Q-050 a); the agents read `USER_DIRECTORY/` read only (D-0882); which extras go before the demo (Q-050 b, built, D-0883); D-0884 and D-0885 (their wording is in the ledger, not re-checked in this pass).
- 2026-11-30: a Try is a test, never recorded (D-0837); a reason is needed only to Add (D-0838); showing another item keeps the condition and the trial (D-0839); Try disabled with one sentence in three cases (D-0840); the step bar as built until the manual test (D-0841); a source table read-only from the lineage (D-0842); a full join's other key shown red (D-0844); a step that removes no row warns (D-0845); BLUEPRINT and Test Lab rules (D-0846, D-0847, D-0848); reload and session (D-0849); a table shows its plot only when it is its target (D-0850, refines D-0808); the "Table to view" below the plot area and the centred mode control before the demo (D-0851, D-0852, D-0860); the Try sentence (D-0837); a join key drop refused, the reason shown (D-0861); unpivot names plain (D-0862); filters follow the recipe's types (D-0863); the empty column wording (D-0865); the lines follow the data flow (D-0866); the empty plot holder "No plot for this table" (D-0867); a table with no plot can be shown (D-0877); a column drop at T1 and T2 (D-0878); the build timeline (D-0879); the testing layout (D-0870 to D-0876, Q-048); the orders for after the demo (D-0853 to D-0859); the Show buttons (D-0868).
- 2026-11-28 and 2026-11-29: the hand-copied session folder refused (D-0742); "keep both" on an equal session import refused (D-0743); no hash of a stored file at every read (D-0744); a table with zero rows is valid (D-0745); both upload refusals lifted (D-0746); exact duplicate rows removed as a visible step (D-0747); the stored file of a plot belongs to its recipe (D-0771, replaces D-0534); exploration filters cleared when the data choice changes (D-0772); a metadata table no join uses refused in HOME (D-0773); date and time comparisons kept (D-0774); a duplicated id in the metadata refused at the data check (D-0775); samples with no hit get a line (D-0776, D-0777); the no-hit wording and the counts (D-0787 to D-0794, D-0801); the ledger of the export re-runs the checks of Add (D-0784); one ordered list of a table's steps (D-0779); a column drop at every tier with a warning (D-0781); the reason box and Add (D-0778 to D-0780, D-0782, D-0783, D-0790); the audit log and the session names (D-0785, D-0823); the logs in the app folder (D-0748); the parked session (D-0786, D-0825); the three parked branches (D-0749); the rows that look doubled after a join (D-0757, D-0758); the VirulenceFinder step removed (D-0759); the recipe with a bug and the data checked only when chosen (D-0766 to D-0768, D-0769, D-0770); HOME's Audit flow (D-0802 to D-0817); the lineage walk and the trial (D-0818 to D-0822); the layout of the test data (D-0801); the recipe of the names (D-0827 to D-0829).

## Counts

2026-12-10 (scribe, review of the deferred items, demo past, D-1166): "Deferred after 2 - DEMO" reduced to the still-deferred lines; new items 115 to 119 (section 6 TEST_LAB), 120 to 123 (section 2 Recipe, 120 first), 124 to 126 (section 3 HOME), 127 (section 4 GALLERY); Q-026 (section 5) and Q-028 (section 6) recorded as texts NOT FOUND. Open: 115 to 127 (13). Item 114 untouched. Later the same day: items 120, 123, 124, 126 and 127 written out with options and a recommendation; Q-026 recorded as answered (D-1133, D-1142, D-1105); Q-028 recorded as a requirement of the BLUEPRINT and TEST_LAB design. The open count is unchanged (13).

2026-12-10 (scribe, processing of Eve's answers, items 105 to 113): answered and recorded as D-1156 to D-1165; new item 114 in section 6 TEST_LAB. Open: 114 only. Ledger total 1166 (EVE 1143, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-10 (scribe, processing of Eve's answers): items 97 to 104 answered (D-1148 to D-1155); new items 112 and 113 in section 5 BLUEPRINT; new items 105 to 111 in section 6 TEST_LAB. Open: 105 to 113 (9); 105 first. Ledger total 1155 (EVE 1132, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-10 (scribe, BLUEPRINT round 2): new items 97 to 104 added in section 5 BLUEPRINT (design.md sections 6.2, 7.3, 11, 12 and review_sonnet item 6; item 97 is the first to answer). Open: 97 to 104 (section 5 only).
2026-12-10 (scribe, D-1147): item 90 answered (bug fixes yes); items 91 to 96 withdrawn, to be proposed again after the review of TEST_LAB's purpose. Open questions: none.
2026-12-10 (scribe): item 86 is answered (D-1132). New items 87 to 89 (section 5 BLUEPRINT, from the study round 2, design.md section 11 Q4 to Q6). Open: 87, 88, 89.
2026-12-10 (scribe): new items 90 to 96 added in section 6 TEST_LAB (from `tmpAI/panel/testlab_study/`, review_sonnet.md section 5). Open: 87, 88, 89 (BLUEPRINT) and 90 to 96 (TEST_LAB).
2026-12-10 (scribe): 87 to 89 answered as D-1142 to D-1145 (section 5 BLUEPRINT now holds no item). Open: 90 to 96 (TEST_LAB, section 6 untouched).
2026-12-10: items 75 to 84 answered (D-1079 to D-1099, refined by D-1100 and D-1118; 76 confirmed by D-1121) and moved to the answered index; sections 1 and 7 cleared of them. New item 86 (BLUEPRINT-TESTLAB-STUDY-1 panel model) added in section 1. Open: 86 only.
2026-12-07 (later): items 78 to 84 added in section 1 (release and container). Open: none. Answered: 78 to 84.
2026-12-07: new items 75 (to do: publishing setup), 76, 77 added in section 7. Open: none; to do: 75. Answered: 76, 77.

Today (2026-12-03, checked against the file): no open item in sections 1 to 7; item 65 is deferred (see "Deferred after 2 - DEMO"); items 60 to 64, 66 to 71 and 31, 32, 36, 47 are answered.

2026-12-03 (fifth round): 31, 32, 36, 47 recorded (D-1037 to D-1040). No open question.

2026-12-03: new items 60 to 69 added (section 1 Blocking: 60, 61; section 3 HOME: 62 to 69). Open questions 19: section 1 Blocking 2; section 2 0; section 3 HOME 8; section 4 0; section 5 0; section 6 0; section 7 Other 9 (20, 21, 31, 32, 33, 34, 35, 36, 47).

2026-12-02, fourth round: 12 items answered (44, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59), recorded as D-0998 to D-1009 (D-0998 was already recorded). Open questions 9: section 1 Blocking 0; section 2 Recipe for the demo 0; section 3 HOME 0; section 4 GALLERY 0; section 5 BLUEPRINT 0; section 6 TEST_LAB 0; section 7 Other 9 (20, 21, 31, 32, 33, 34, 35, 36, 47). Ledger total 1009 (EVE 990, AGENT 13, NOT STATED 2, REVIEW SESSION 4).

2026-12-02, after the coordinator's addition: item 43 refined by D-0997 (10 GB is the total of all the app's storage, 20 sessions, both settable); item 44 has its options; new items 49 to 59 (section 3, HOME): open questions 21 (section 1: 0; section 3: 12, items 44 and 49 to 59; section 4: 0; section 7: 9). Ledger total 997 (EVE 978, AGENT 13, NOT STATED 2, REVIEW SESSION 4).

2026-12-02, third round: 17 items answered (19, 22 to 28, 30, 38 to 43, 45, 46), recorded as D-0980 to D-0996 (the state of the counts is the paragraph above).

2026-12-02, after the reorganisation into the sections 1 to 7 (items 12, 13, 14 and 16 moved to the answered index; item 18 answered in its main part by D-0954, its sub-question open; new items 44 to 48): open questions 27 (items 18, 29 and 48 closed later the same day by D-0956, D-0958 and D-0957; moved to the answered index). Section 1 Blocking 4 (26, 27, 28, 38); section 2 Recipe for the demo 0; section 3 HOME 13 (19, 22, 23, 24, 25, 30, 40, 41, 42, 43, 44, 45, 46); section 4 GALLERY 1 (39); section 5 BLUEPRINT 0; section 6 TEST_LAB 0; section 7 Other 9 (20, 21, 31, 32, 33, 34, 35, 36, 47). Ledger total 958 (EVE 940, AGENT 13, NOT STATED 2, REVIEW SESSION 4), with D-0955 to D-0958 added.
Before that, 2026-12-02, after D-0947 (second round: items 4, 7, 9, 10, 11, 15 and 17 answered and moved to the answered index; items 12, 13, 14 and 16 stay open with a line "In progress"): open questions 29 (items 12 to 14, 16, 18 to 36 and 38 to 43). Before that, 2026-12-02, after D-0939 and the new items 38 to 43: open questions 36 (items 4, 7, 9 to 36 and 38 to 43; items 1, 2, 3, 5, 6, 8 and 37 were answered on 2026-12-02 and moved to the answered index; items 4 and 7 now carry the coordinator's answer and wait for her); before that the count was 37 (items 1 to 37 above; item 37 added 2026-12-02 from the review of 60ff01ac; item 36 added 2026-12-02 from the doc review, part B; items 31 to 35 added 2026-12-02 from the documentation review D-0930; item 30 added 2026-12-02 from the filter-dialog builder report; items 22 to 29 added 2026-12-01 from the reports of sessions S9, S10 and D5; items 17 to 21 added from the S6 and data-checks reports; items 8 to 16 added after D-0930; items 10 to 12 from the session S3 builder report; items 13 to 16 are the open ones among N-2 to N-5; N-1 and N-6 and Q-050 d and f are answered, see the answered index); deferred after the demo 23 lines (BLUEPRINT and Test Lab on hold included); answered index 9 lines of 2026-12-01 and 2 older groups. Ledger total 939 (EVE 921, AGENT 12, NOT STATED 2, REVIEW SESSION 4).
