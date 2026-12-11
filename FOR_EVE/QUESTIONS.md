# Questions for Eve

2026-12-11: items 149 and 150 added in section 7 (GitHub issues); index lines for 137 to 142 added. 2026-12-03 (fourth round): section 7 rewritten in plain words; 20, 21, 33, 34, 35 moved to agent tasks.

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

About the recipe spec and the deployment lists.

No open question in this section today.

## 3. HOME, not blocking

About HOME: the sessions, the id log, the audit, the Filters, the lineage ("Path of the data") and the HOME screen.

Items 19, 22 to 25, 30, 40 to 59, 62 to 64, 66 to 69 are answered (2026-12-02 and 2026-12-03), except 65, which is deferred (see "Deferred after 2 - DEMO"); see the answered index. Items 60 and 61 (section 1) are answered too. Items 73 and 74 are answered too (2026-12-03: D-1043 to D-1045).

No open question in this section today.

## 4. GALLERY, not blocking









About the GALLERY user space: the Gallery texts, the info fields, the pictures.

Item 39 is answered (2026-12-02); see the answered index.

No open question in this section today.

## 5. BLUEPRINT

About the BLUEPRINT user space. Items 145 and 148 are answered (D-1200, D-1204). BLUEPRINT is active as a first version (D-1166, 2026-12-10). The design is in `tmpAI/panel/blueprint_testlab_study/round2/design.md`.

Q-026 (Blueprint lists only the recipes of the app folder) is answered by the BLUEPRINT decisions of 2026-12-10 (see the answered index). Items 97 to 104, 112 and 113 are answered (2026-12-10, D-1148 to D-1157; see the answered index).

## 6. TEST_LAB

The TEST_LAB design now lives at `.claude/design/studies/testlab_2026-12/round4/design.md` (its revision 3 is task TESTLAB-DESIGN-REV3 in `tasks.md`). The questions of its section 16 (design Q1 to Q7) were items 128 to 134: answered 2026-12-10, D-1184 to D-1190 (see the answered index).

Items 105 to 113 are answered (2026-12-10, D-1156 to D-1165; see the answered index). Items 91 to 96 are asked again after the review of TEST_LAB's purpose (D-1147).

Item 152 is answered (D-1212; see the answered index).

## 7. Other (records, documents, process)

**What this section is.** These items are NOT about sessions or the app's behaviour. They are housekeeping of the project's own documents, scripts and records, found by a documentation review on 2026-12-02. Your session redesign does not touch them.

**Reworked 2026-12-03.** Six of the nine earlier items (20, 21, 33, 34, 35, and the reference part of 36) are already settled by existing rules, so they should not have been asked:
- documentation must match the code and the rules ("sync mandate", `rules_documentation_aesthetics.md` section 1);
- the UML model is kept in step with the app (`workspace_standard.md`, "UML & ADR Sync Law");
- contradictions in the records are fixed by agents.
They are now tasks for agents, after the demo (task DOC-HOUSEKEEPING-2026-12 in `tasks.md`). Only the items below need you, because they touch your own file, your own rule, your own documents, or your licence.

Items 149 and 150 are answered (D-1209, D-1210; see the answered index). Item 151 is answered (D-1222), and the batch-file part of item 153 is answered (D-1223, D-1224).

### 151. GitHub issue #81, last "Done when" box: what happens to the old coherence audit script (asked 2026-12-11, answered 2026-12-11)

**What it is about.** The scheduled audits now run the recipe check (merged a5500f16). The old assembler audit is removed. The old coherence audit script is no longer scheduled, but it stays because BLUEPRINT's Validate button runs it (`app/modules/validate_runner.py`). The last box of issue #81 asks whether that script goes.

| Option | Pro | Con |
|---|---|---|
| A. Keep the script for BLUEPRINT's Validate; close #81 with a note | Nothing more to build; no risk | Two mechanisms check recipes (the shared check and this script) |
| B. A separate task makes BLUEPRINT's Validate call the shared check (`app/shared/gate.py`) directly and deletes the script; then #81 closes | One mechanism; the same verdict in HOME, BLUEPRINT and the audits | One more task; #81 closes later |

**Recommendation: B** (one mechanism; BLUEPRINT is active again, D-1166).
**Answered:** option B, by D-1222 (2026-12-11); see the answered index. Report: `tmpAI/reports/issue81_review.md`.
Eve (2026-12-11): leans to B, one mechanism; BLUEPRINT may use app/shared and libs/utils (D-1136, D-1137); a scout compares the coherence script with the shared checker (tmpAI/reports/coherence_vs_checker_scout.md) before the options are final.

### 153. Batch stacking tool: questions B1-B7 (section 17 of the TEST_LAB round 4 design) (answered 2026-12-11)

**What it is about.** The batch stacking tool (D-1211) stacks the results of several batch runs of one pipeline. Section 17 of `.claude/design/studies/testlab_2026-12/round4/design.md` asked seven questions. Answered in the coordinator chat, 2026-12-11.

- B1, one choice of batch per repeated id, applied to every output type: D-1214.
- B2, no "keep all batches" option for a repeated id: D-1215.
- B3, a column `batch` names the batch of each row, on by default; the tool stops if the column already exists: D-1216.
- B4, different kinds of values across batches: the tool says so and stops (the files are wrong); this replaces "tell only": D-1217.
- B5, a batch may have no file for an output type, with a tick to confirm and a warning: D-1218.
- B6, a metadata file per batch may be stacked as an option; the user's own metadata is checked on its own (a guideline): D-1219.
- B7, the record of the choices of an earlier stacking can be reused in the first version: D-1220.

How the user gives the files of each batch: answered by D-1223 and D-1224.

## Deferred after 2 - DEMO

One line each: what, the ledger number, the task or the place.

Reviewed 2026-12-10 (demo past, D-1166): only what is still deferred stays here; active items are tasks in .claude/tasks/tasks.md.

- Update of a session to the current recipe: D-0958, task SESSION-UPDATE-TO-TEMPLATE; deferred, Eve said "later".
- Release versioning and a format number for export bundles: D-0824, task RELEASE-FORMAT-NUMBER-1; before the first release (RELEASE-READINESS, D-0964).
- D-3, publishing the demo data: D-0912; Eve's own step (her fork first, then the Norwegian Veterinary Institute).
- Engine refactor and the Gallery engine plan: D-0856, D-0964, task ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1; part of the renewal.
- Maintenance panel of sessions (sortable list, multi-select delete): D-0944, task SESSION-REGISTER-S11; LATER, waits for S3 and S5.
- Galaxy and IRIDA (23-C to 23-E, PIPELINE-PATHS-GALAXY, current_limits.md line 62): D-1048, D-0976; waits for the Galaxy study.
- Other deferred tasks (tasks.md), reason as the review of 2026-12-10 gives it: THEME-BUILDER-PROPOSAL-1 (waits for Eve's yes, D-0256); DEFERRED-SHORT-KEYS-1 (only if needed, D-0242); STAT-FUNCTION-POLARS-WAY-LATER-1 and USER-FUNCTIONS-EVALUATION-LATER-1 (reopen on need, D-0275, D-0276); STAT-FUNCTION-NONFINITE-WARN-1 (waits with the text form, D-0261); CODE-DOCS-RETROSPECTIVE (pre-deployment sprint not begun); VIZ-GEOM-MAP-1 and GALLERY-MAP (architecture choice; Solution B study); GALLERY-FLOW (needs a design pass and an ADR); EXPORT-TUBEMAP (blocked by the stability of BLUEPRINT); UX-PLOTSTYLE-1 (too much for now); RECIPE-STEPS-TRIED (waits for her recipe draft path); DATA-PATHS-FULL-IN-EXPORT-AND-SESSION (her choice a, b or c); OTHER-PYTHON-PATHS-1 and CONTAINER-RECIPE-UPDATE-1 (D-0263; container deferred); RESEARCH-LIMS-1 (LIMS project); RECIPE-SWITCH-AUDIT-RECIPE (parked, D-0690); DECISION-HASH-REMOVE-1 (gate: the audit export texts, D-0025, D-0345); WHOLE-PICTURE-SOURCES-MOVE and LINEAGE-SCOPE-STUDY-MOVE (when the build they describe is merged, D-0691); DEPS-REVIEW-1 (no upgrade until more advanced, Eve 2026-11-05).

Removed from this section 2026-12-10 (answered, done, superseded, or active; they live in tasks.md or in the answered index): BLUEPRINT's sessions (D-1030 now active under D-1166); the hold on BLUEPRINT and TEST_LAB (D-0846, D-0847, D-0848; superseded by D-1166); Q-026 and Q-028 (their texts are not in the working tree: see sections 5 and 6); Q-027 (answered by D-0305); Q-017 b and l, Q-018 j, k and e (active or studied, see tasks); Q-020 and Q-021 (done, D-0830 and D-0831 in merge 707a564a); Q-024 (active, GALLERY-INDEX-FILE-TEST-1); Q-044 (superseded by D-0950); the session default study (superseded by D-0966 and D-1034); the source table read-only, the plot place, the legend, the Show buttons (answered or done); the BLUEPRINT engine study (active); the colour meaning of the map (question 124); the virulence genes (done); D-4 (active: D-0913 says right after the demo); the column drop wording (T1 and T2 answered by D-0878; chooser wording active).

## Answered index

One line per answer, newest first. Her words are in git and in the ledger.

- 151: GitHub issue #81, the old coherence audit script: option B, BLUEPRINT's Validate calls the shared gate; the script and validate_runner are removed after a test; then #81 closes: D-1222.
- 153, batch file part: each batch in its own folder, all files of the folder selected; common file-name pattern checked; output type proposed and confirmed; Excel converted to tab-separated text first: D-1223; suggested order (convert, then stack) in the TEST_LAB docs and help: D-1224.

- 153: batch stacking tool, questions B1 to B7: B1 D-1214, B2 D-1215, B3 D-1216, B4 D-1217, B5 D-1218, B6 D-1219, B7 D-1220; how the files of each batch are given is open, study running: D-1221.
- 152: anonymising several files, two files with different personal values for one id: refuse before anything is written and name the id, column, values and files (as built); later the user picks the value per id on the TEST_LAB screen: D-1212.
- 150: the institute repository's issues #4, #5, #6 are closed as deprecated (closed as not planned, with a comment pointing to the fork; done 2026-12-11): D-1210.
- 149: GitHub issue #81 stays open until the scheduled audits run the recipe check and its "Done when" boxes are met; then it is closed: D-1209.

- 142: TEST_LAB does not support Mac Roman text files (old Mac files); it is a known limit in current_limits.md; the other formats stay supported: D-1199.
- 141: an agent adds the fastexcel line to libs/test_lab/pyproject.toml, this once (an exception to the rule that packaging files are written by hand, like D-1182): D-1196.
- 140: .xls conversion: the id columns and the columns the user marks are items to answer before the copy is written (the two losses: leading zeros Excel only showed, 18-digit precision): D-1195.
- 139: the anonymiser's hash mode becomes a keyed hash, labelled pseudonymisation; the secret is in the mapping file: D-1194.
- 138: TEST_LAB always lists fuzzy close matches of ids as items to answer; a later move to "only on request" is possible: D-1193.
- 137: the full check of the recipe editor becomes a fixed sample in every run, the full corpus at night and whenever the recipe-editor code or recipe files change: D-1197.
- 148: no fixed length limit for the Claude helper's instructions for one place; a test only warns above a size (the helper is mostly used step by step): D-1204.
- 144: HOME's warning about look-alike ids shows one line per kind of detection (invisible character, capitals), even when one group holds the other: D-1205.
- 147: invented example data for the cgMLST recipe, made by a fixed-seed script from the structure of the real data; any recipe without example data is reported as not covered: D-1203.
- 146: anonymising several files: the mapping keeps the personal columns of every file, joined on the id; the user chooses which columns in which file; originals untouched, anonymised files saved separately: D-1202.
- 143: capitals are grouped with lower() after NFC, not casefold; ß/ss and ﬁ/fi are not grouped: D-1201.
- 145: proposal only when the table has no fields; with fields, no button and no message; nothing replaced: D-1200.
- 135: D-1191 (the ledger gets a third documented exception: an allowlist pinned to commit 79d8620f, D-1161, relation field only; option A).
- 136: D-1192 (TEST_LAB: the fix for unusual spaces and invisible characters is offered already ticked, one click for all kinds, each kind can be unticked, all recorded in the change table; option a; refines D-1186).
- 128 to 134: D-1184 to D-1190 (TEST_LAB: the corrected-copy step after BLUEPRINT's S8b, TEST_LAB's first version at step 7; one switch for all TEST_LAB tools; unusual spaces and invisible characters decided per kind, nothing removed automatically; every id function kept, grouped; text type for leading zeros, changeable; .xls converted; Claude helper off by default and only in BLUEPRINT; HOME refuses a file that is not UTF-8, with a known limit).

- 114 to 127 and Q-028: D-1167 to D-1181 (row-count study; plots reused per recipe; cgMLST isolate table; test recipes kept; lineage naming and spacing; warnings, no refusals; Gallery texts later; TEST_LAB: duplicate code retired, every cell trimmed, the user chooses Unicode cases, change table and recorded decisions, ask before reusing choices; HOME warns and points to TEST_LAB; data-agnostic join key).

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
- 84 (the 2026-12-07 numbering): the sub-address of Galaxy: D-1099.
- 84 (the 2026-12-06 numbering, a different question, the changed template; the number was used twice): answered 2026-12-06 (clarification relayed by session sparmvet-viz-55, then option a): D-1060 and D-1061.
- 85 (2026-12-06): answered, option a: D-1062 and D-1063.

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
- 2026-12-02, third round, item 19 (a missing recipe copy at Restore: refused; the export carries the recipes): D-0960 and D-0980 (D-0980 confirms D-0960).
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
- 2026-12-02, item 18 (session format number and the copy of the recipe: a session works on its own copy; an imported session of another app or engine version is refused for now): D-0953 (the order to study), D-0954, D-0955, D-0956.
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
- 2026-12-02, item 7 (the four tests' expected-error types, yes to the recommendations) and second round (data-import test: wrap the engine's read errors, then narrow the test): D-0936 and D-0941.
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

2026-12-11 (scribe, item 151 answered as D-1222; the batch-file part of item 153 answered as D-1223 and D-1224). Open: none (0). Ledger total 1224 (EVE 1201, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-11 (scribe, items B1 to B7 recorded as item 153 and D-1213 to D-1221; ledger total 1221, EVE 1198). Open: 151 (1); the batch files question is open in D-1221, not numbered here.
2026-12-11 (scribe): new item 151 (section 7 Other, issue #81 last box) and item 152 (section 6 TEST_LAB, anonymise: conflicting personal values). Open: 151, 152 (2).
2026-12-11 (scribe, items 149 and 150 answered as D-1209 and D-1210; open blocks removed from section 7). Open: none (0). Ledger total 1210 (EVE 1187, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-11 (scribe, item 152 answered as D-1212; item 151 gets Eve's lean to B, still open). Open: 151 (1). Ledger total 1212 (EVE 1189, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-11 (scribe, consolidation group 3, issue review): new items 149 and 150 in section 7 Other (GitHub issue #81 of the fork; institute issues #4, #5, #6). Index lines added for 137 to 142; double ledger numbers completed (items 7, 18, 19, 84, 85). Open: 149, 150 (2).
2026-12-11 (scribe, answers to items 143, 146, 147 recorded as D-1201 to D-1203; item 144 rewritten): open 144, 148 (2).
2026-12-11 (scribe, items 144 and 148 answered as D-1205 and D-1204; removed from sections 5 and 6). Open: none (0).
2026-12-11 (scribe, item 145 answered as D-1200; new item 148 in section 5 BLUEPRINT): open 143, 144, 146, 147, 148 (5).
2026-12-11 (scribe): new item 147 in section 7 Other (cgMLST golden baseline has no example data). Open: 143, 144, 145, 146, 147 (5).
2026-12-11 night (scribe): new item 146 in section 6 TEST_LAB. Open: 143, 144, 145, 146 (4).
2026-12-11 night (scribe): new item 145 in section 5 BLUEPRINT. Open: 143, 144, 145 (3).
2026-12-10 night (scribe, TL1 review): new items 143 and 144 in section 6 TEST_LAB. Open: 143, 144 (2).

2026-12-10 (scribe, answers to items 135 and 136): answered and recorded as D-1191 and D-1192. Open: none of 135, 136 (0). Ledger total 1192 (EVE 1169, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-10 (scribe, answers to items 128 to 134): answered and recorded as D-1184 to D-1190; new item 135 (section 7 Other, ledger history test) and item 136 (section 6 TEST_LAB, follow-up of 130). Open: 135, 136 (2). Ledger total 1190 (EVE 1167, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
2026-12-10 (scribe, TEST_LAB design round 4, revision 2): new items 128 to 134 in section 6 TEST_LAB (the seven questions of `design.md` section 16; 128 is first). Item 129's packaging part is answered by D-1182. Open: 128 to 134 (7). Ledger total 1183 (EVE 1160, AGENT 16, NOT STATED 3, REVIEW SESSION 4).

2026-12-10 (scribe, Eve's answers to items 114 to 127 and Q-028, recorded as D-1167 to D-1181): open questions none (section 1 0; section 2 0; section 3 HOME 0; section 4 GALLERY 0; section 5 BLUEPRINT 0; section 6 TEST_LAB 0; section 7 Other 0 open, items 20, 21, 31 to 36, 47 settled earlier). Ledger total 1181.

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
