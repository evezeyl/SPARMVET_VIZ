# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here.

## 1. Blocking

Items that block a branch, a slice, or work planned now.

No open question.

## 2. Recipe for the demo

About the recipe spec and the deployment lists.

No open question.

## 3. HOME, not blocking

About HOME: the sessions, the id log, the audit, the Filters, the lineage and the HOME screen.

No open question.

## 4. GALLERY, not blocking

About the GALLERY user space: the Gallery texts, the info fields, the pictures.

No open question.

## 5. BLUEPRINT

About the BLUEPRINT user space (active as a first version, D-1166). Design: `.claude/design/studies/blueprint_2026-12/round2/design.md`.

No open question.

## 6. TEST_LAB

About TEST_LAB. Design: `.claude/design/studies/testlab_2026-12/round4/design.md`.

### 154. Batch stacking tool: the remaining proposals, 22 points (section 17 of the TEST_LAB round 4 design) (asked 2026-12-11)

The tool stacks the result files of several batch runs of one pipeline, type by type, and lets you choose one batch for each repeated sample id (D-1211, D-1213).
Answer each, or write "all as recommended" and list only the ones you change.
All points answered (D-1227 to D-1248); two confirmations pending: the log (D-1246) and the check after stacking (D-1228, D-1247).

1. P1 (step 3 of the order of work). After stacking, you run "Prepare and check files" on the combined files. Recommendation: yes, the stack tool does no cleaning itself (one rule for one thing). Alternative: the tool runs the cleaning itself. Your answer: @eve: seems good to reuse - who is doing the check ? so yes (recorded D-1228: the user runs TEST_LAB's file check on the combined files)
2. P2. You type the name of each batch (required, unique, 40 characters at most); the box is pre-filled with what the file names share. Recommendation: yes. Alternative: none possible (the tool cannot read the folder name). Your answer: @eve: can not the names of the batch be taken from the directory name ? as all batches will need to be in separate directories - and put rule < 40 characters (recorded D-1229: name from the folder name, 40 characters at most; where the app cannot read the folder name, the box is pre-filled and you correct it: please confirm)
3. P3 (detail). Output types are found by the same file name in every batch; if that fails, a part that is the same inside one batch and differs between batches (a run prefix such as `run42_`) is taken off. You confirm every proposed type. Recommendation: this two-step rule. Alternative: exact name only. Your answer: @eve: exact name - but with a warning if problem so the user can correct and retry (recorded D-1230)
4. P4. An output type with no id column (a look-up) is stacked but takes no part in the choice; all its rows are kept. Recommendation: yes. Alternative: refuse such a type. Your answer: @eve: we should not have those types of tables - ensure that an id column can be defined, the user choose what is the common id column - and say which files it cant process automatically - add this to the known current limitations - this should eg. cover 95% of our cases if not 100%. eg the lookup tables usually do not come from pipeline results so they are treated differently - because they do not contain observations. (recorded D-1231: no look-up tables; the user chooses the id column; unprocessable files are named; added to current_limits.md)
5. P6. Optional: a free note per batch (for example the pipeline version), your initials once per run, and up to three columns you tick to see at the choice. No role is guessed from a column name. Recommendation: yes. Alternative: a fixed list of column names looked up. Your answer: no notes, no initials, no ticked columns (D-1232)
6. P7. The batches must have the same column names; a missing or extra column stops the run, and all problems are listed at once. Nothing is filled with empty values. Recommendation: yes. Alternative: fill with empty values (not recommended). Your answer: same columns required; a difference gives the information and stops, nothing is filled (D-1233)
7. P8. The same columns in another order are stacked by name, in the order of the first batch, and the screen says so. Recommendation: yes. Alternative: stop on a different order too. Your answer: same order required; a different order gives the information and stops (D-1234)
8. P9 (exact kinds). Kinds compared per
9.  column: number with a point, number with a decimal comma, date, true/false, text, mixed. Whole numbers and decimals with a point count as ONE kind. A column that is mixed inside one batch also stops the run. Empty cells are no kind. Recommendation: yes to all of this. Alternative: whole numbers and decimals as two kinds (stricter). Your answer: the same column holds the same kind of values in every batch; kinds are recognised automatically and tested; the output is tab-separated text with no column types, in the format of the input files (D-1235)
10. P10 (metadata type). A metadata file per batch is checked like HOME's metadata: an id repeated inside one batch's file is refused with its lines. Recommendation: yes. Alternative: no check here. Your answer: no metadata check as in HOME (D-1236; D-1219 unchanged)
11. P11. A row with no id (empty or only spaces) is kept, counted and listed, and belongs to no choice. Recommendation: yes (the app never repairs it). Alternative: refuse the run. Your answer: empty rows are removed with a warning; empty rows at the end of a file are removed without a warning (D-1237)
12. P12. An id is "repeated" when it is in two or more batches in any output type. An id repeated inside one batch (a long table) is not a repeat. Recommendation: yes. Alternative: also count repeats inside one batch. Your answer: repeated = in two or more batches; long tables supported, a repeat inside one batch is not a repeat (D-1238)
13. P13. Ids that differ only by spelling (`S010`, `s010`, a no-break space) are listed as look-alikes and never merged. The list does not block Write. Recommendation: yes; the set check owns merging. Alternative: offer to merge here. Your answer: look-alikes listed, never merged (D-1239)
14. P15. Write is enabled only when every repeated id is decided; a counter shows "9 of 17 decided". Recommendation: yes. Alternative: allow Write with open ids (their rows from every batch would stay). Your answer: writing only when every repeated id has a choice (D-1240)
15. P16. At each choice you see: rows per batch and type, the batch notes (with a warning when the notes differ), the columns you ticked, and the consequence sentence. No batch is preselected. Recommendation: yes. Alternative: fewer details. Your answer: the rows of each repeated id in each batch with the batch information; nothing preselected (D-1241)
16. P17. A "latest batch" is shown only as a labelled suggestion (the batch you listed last), never selected and never applied without your click. Recommendation: yes. Alternative: a date typed per batch to compute "latest". Your answer: no "latest batch" suggestion (D-1241)
17. P18. A button "Keep batch 4 for every undecided id that is in it": your own click, with the ids, the rows lost and the ids that lose a whole type shown first; each id is one decision with its own Undo. Recommendation: yes. Alternative: no bulk button, every id by hand. Your answer: one button "keep batch X for every repeated id", clicked by the user, kept although rarely used (D-1242)
18. P20. A list "Decided ids" shows the batch kept and the rows not kept per id, each with Undo, until Write. Recommendation: yes. Alternative: no list. Your answer: no list; the user changes a choice before writing (D-1243)
19. P21. Before Write, one list shows per type the rows read, kept and not kept, and names the ids that lose all rows in a type, with what HOME will do about them. Recommendation: yes. Alternative: one sentence with counts. Your answer: a short summary per file of rows dropped and ids left with no rows, also in the log (D-1244)
20. P23. The rows not kept are written to a file per output type (a header only when empty). It is a record, not data for HOME. Recommendation: yes. Alternative: not written. Your answer: the rows not kept go to their own data file, named in the log (D-1245)
21. P24. The record (`batch_choices.tsv`, `batch_record.yaml`) is complete enough to rebuild the combined files byte for byte from the originals. Recommendation: yes, with a test. Alternative: a shorter record. Your answer: the record of the choices is written with the output; one log file per run is the coordinator's proposal, to confirm (D-1246)
22. P25. This tool does not clean cells (no trim, no byte-order mark fix); only the compared id is trimmed. Recommendation: yes; cleaning stays in "Prepare and check files". Alternative: apply the same automatic cleaning and write a change table. Your answer: no cleaning in the tool; cleaning before stacking, advised to the user, cleaning tool before stacking tool in TEST_LAB; whether the check after stacking (D-1228) stays optional is to confirm (D-1247)
23. P27. The tool is a headless library module (`test_lab.batches`, no Shiny, no ingestion) and the screen only wires it. Recommendation: yes. Alternative: logic in the screen code. Your answer: the functions also work without the screen, for scripts and tests (D-1248)

Building (slices TB1 to TB-D) starts after this item is answered.

## 7. Other (records, documents, process)

Housekeeping of the project's own documents, scripts and records.

## Deferred after 2 - DEMO

One line each: what, the ledger number, the task or the place.

- Update of a session to the current recipe: D-0958, task SESSION-UPDATE-TO-TEMPLATE; deferred, Eve said "later".
- Release versioning and a format number for export bundles: D-0824, task RELEASE-FORMAT-NUMBER-1; before the first release (RELEASE-READINESS, D-0964).
- D-3, publishing the demo data: D-0912; Eve's own step (her fork first, then the Norwegian Veterinary Institute).
- Engine refactor and the Gallery engine plan: D-0856, D-0964, task ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1; part of the renewal.
- Maintenance panel of sessions (sortable list, multi-select delete): D-0944, task SESSION-REGISTER-S11; LATER, waits for S3 and S5.
- Galaxy and IRIDA (23-C to 23-E, PIPELINE-PATHS-GALAXY, current_limits.md line 62): D-1048, D-0976; waits for the Galaxy study.
- Other deferred tasks (tasks.md), reason as the review of 2026-12-10 gives it: THEME-BUILDER-PROPOSAL-1 (waits for Eve's yes, D-0256); DEFERRED-SHORT-KEYS-1 (only if needed, D-0242); STAT-FUNCTION-POLARS-WAY-LATER-1 and USER-FUNCTIONS-EVALUATION-LATER-1 (reopen on need, D-0275, D-0276); STAT-FUNCTION-NONFINITE-WARN-1 (waits with the text form, D-0261); CODE-DOCS-RETROSPECTIVE (pre-deployment sprint not begun); VIZ-GEOM-MAP-1 and GALLERY-MAP (architecture choice; Solution B study); GALLERY-FLOW (needs a design pass and an ADR); EXPORT-TUBEMAP (blocked by the stability of BLUEPRINT); UX-PLOTSTYLE-1 (too much for now); RECIPE-STEPS-TRIED (waits for her recipe draft path); DATA-PATHS-FULL-IN-EXPORT-AND-SESSION (her choice a, b or c); OTHER-PYTHON-PATHS-1 and CONTAINER-RECIPE-UPDATE-1 (D-0263; container deferred); RESEARCH-LIMS-1 (LIMS project); RECIPE-SWITCH-AUDIT-RECIPE (parked, D-0690); DECISION-HASH-REMOVE-1 (gate: the audit export texts, D-0025, D-0345); WHOLE-PICTURE-SOURCES-MOVE and LINEAGE-SCOPE-STUDY-MOVE (when the build they describe is merged, D-0691); DEPS-REVIEW-1 (no upgrade until more advanced, Eve 2026-11-05).

## Answered index

One line per answer, newest first. Her words are in git and in the ledger.

- 155: no project boundary for example-data paths; relative or absolute paths allowed; nothing moved: D-1225.
- 156: the pipeline data file needs no change now; the pipeline hands its data or the user copies it into the user folder: D-1225.
- 151: GitHub issue #81, the old coherence audit script: option B, BLUEPRINT's Validate calls the shared gate; the script and validate_runner are removed after a test; then #81 closes: D-1222.
- 153, batch file part: each batch in its own folder, all files of the folder selected; common file-name pattern checked; output type proposed and confirmed; Excel converted to tab-separated text first: D-1223; suggested order (convert, then stack) in the TEST_LAB docs and help: D-1224.

- 153: batch stacking tool, questions B1 to B7: the tool's job D-1213, B1 D-1214, B2 D-1215, B3 D-1216, B4 D-1217, B5 D-1218, B6 D-1219, B7 D-1220; the input: D-1223, D-1224 (line above).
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

2026-12-11: open items 154 (1, two confirmations pending). Ledger total 1248 (EVE 1225, AGENT 16, NOT STATED 3, REVIEW SESSION 4).
