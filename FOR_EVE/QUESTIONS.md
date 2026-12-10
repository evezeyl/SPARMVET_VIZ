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

About the demo recipe or the demo data.

No open item today.

## 3. HOME, not blocking

About HOME: the sessions, the id log, the audit, the Filters, the lineage ("Path of the data") and the HOME screen.

Items 19, 22 to 25, 30, 40 to 59, 62 to 64, 66 to 69 are answered (2026-12-02 and 2026-12-03), except 65, which is deferred (see "Deferred after 2 - DEMO"); see the answered index. Items 60 and 61 (section 1) are answered too. Items 73 and 74 are answered too (2026-12-03: D-1043 to D-1045).

## 4. GALLERY, not blocking









About the GALLERY user space: the Gallery texts, the info fields, the pictures.

No open question in this section today. Item 39 is answered (2026-12-02); see the answered index.


## 5. BLUEPRINT

About the BLUEPRINT user space. 8 open questions (97 to 104), 97 first. The design is in `tmpAI/panel/blueprint_testlab_study/round2/design.md`.

**97. Where the example-data paths point. (Answer this first.)**
- What is chosen: a recipe's example-data file lists the data file of each table. Each path starts at a folder. Today the paths start at the project root. Should they start at the folder of the recipe instead?
- Why it matters: when BLUEPRINT exports a recipe for HOME, it can write the example data next to the recipe. With paths from the project root, the exported folder cannot carry its own data. Example: the export `ST22_2026-12-10` is moved to another computer with its copies in `data/`; the path `data/fastp.tsv` works there only if it starts at the recipe's folder.
- Options:
  a. Paths relative to the recipe's own folder. The export writes the copies into `data/` inside the exported folder, and the folder moves as one piece. HOME must read these paths from the recipe's folder. The 10 shipped example-data files are rewritten. Their data sits in `testing/data`, outside the recipe folders, so either the data moves under the recipe folders, or paths to a parent folder inside the project are allowed (the path rules PA01 and PA02 decide this).
  b. Paths from the project root, as today. HOME needs no change. The export cannot know where the user will put the data, so it writes the paths for the place the user names and tells the user where the data must go.
- What HOME must change for option a (slice S15a): the reader calls at `orchestrator.py:349, 467, 476` pass the project root as base (default at `:247`). For a template's example-data file the base becomes that file's folder; the pipeline data file keeps its own base (to be confirmed). The cache signature at `:461` uses the same base, and the header text of `example_data.py:153` ("Paths are relative to the project root") changes.
- Recommendation: option a. It is the reading of the design and of the review panel (item 6 of `tmpAI/panel/testlab_study/review_sonnet.md`). Reason: a folder that moves as one piece is what the export promises; option b makes every exported recipe depend on the computer it was made on. The cost is one HOME slice and the rewrite of the 10 files.
- Decisions: D-1142 (question 4, export for HOME), D-1022 (example-data file), D-0967 (no data path in the recipe), D-1134.

**98. A branch in the middle of a table's tier 1 (design question Q7).**
- What is chosen: two tables often need the same first steps and then different ones (the demo recipe's `Summary` and `Summary_quality`). Today a split inside tier 1 is written as a second table with the first steps copied. Is that acceptable, or should one table be allowed to start from another table's tier 1, so that the shared steps are computed once?
- Why it matters: example: a cleaning of 10,000 samples is repeated for two outputs. With copied steps it is computed twice, and when someone edits one copy the two can drift apart.
- Options:
  a. Keep the format. The steps are copied (works today; repeated text and repeated computing).
  b. Change the format so that a table or join can name another table's tier 1 as its start (computed once). This changes the specification, the checker and HOME's build, and needs the golden baseline and its own `format_version` decision.
- Recommendation (MINE, the scribe's reading of design section 11): option a for the first version. BLUEPRINT's other branch actions can be built first. Reason: option b touches HOME's build; option a costs only repeated steps. Revisit b when the cost of computing twice is measured.
- Decisions: D-1145 (branching, ADR-082 question 3), D-1140 (iii, no format bump without a decision), J04 (a join cannot read a join).

**99. The clean context of the Claude helper's command line (to be confirmed).**
- What is chosen: when the helper runs through the Claude command line, it can load the person's own settings, hooks and memory notes, which change its answers. The plan starts it with `--setting-sources ""`, so none of them load. The coordinator read D-1143 this way; you have not confirmed it.
- Why it matters: example: a personal memory note "write dates in full" would quietly change the recipe the helper proposes, and the same request would give other results on another computer.
- Options:
  a. Use the flag, and let the probe of slice S16 prove that personal memory does not load.
  b. Run the helper from an empty folder and do not rely on the flag. Less certain: other settings may still load.
- Recommendation: option a, with the probe as the test. If the probe shows that personal memory still loads, switch to b and bring it back to you. Reason: the flag is the only option the plan can prove.
- Decisions: D-1143 and D-1146; the proof is slice S16.

**100. How the deployment says whether the helper is allowed, and whose key it uses (to be confirmed).**
- What is chosen: three new keys in the app features file of a deployment. (1) `backends`: the list of allowed backends, for example `[claude_api, claude_cli]`, instead of today's single `backend` key (this changes the form of an ADR-076 key). (2) `users: one` or `many`: whether one person or several people use the app. (3) `key: deployment`: the key is read from the environment variable of the deployment.
- Why it matters: example: on a shared server for a whole group, the command-line backend uses the login of the account that runs the server. If that is allowed for many users, every user uses one person's login. So a shared deployment must say `many`, and the command line and the keyring are then refused at start.
- Options:
  a. The three keys as above. `users` counts as `many` when the line is missing (the safe side).
  b. Keep one `backend` key and put the rule in the app's code.
- Recommendation: option a. Reason: the deployment, not the code, knows whether it is shared, and a forgotten line then gives the safer result. `developer.yaml` would declare `one`. No deployment file says `users` today.
- Decisions: D-1143, D-1146, ADR-076 section 2, ADR-071 (positive inclusion), `rules_app_features_flags.md` group D.

**101. The system keyring as a new dependency (to be confirmed).**
- What is chosen: a person may ask the app to remember the API key on the computer ("Remember on this computer"), in the system keyring (KDE Wallet or Secret Service). That needs the `keyring` Python package, which is not installed today. It would be declared in `blueprint_arch` only, and imported only where the keyring is offered.
- Why it matters: example: on a desktop the person does not want to type the key in each session. Without a keyring the key is typed in each session (kept only in memory) or comes from an environment variable set by the deployment.
- Options:
  a. Add `keyring`, offered only on deployments for one user (desktop, standalone).
  b. No keyring: the environment variable or a key typed in each session only.
- Recommendation: option a, limited to one-user deployments, added when slice S16b is built. Reason: it removes the retyping and is refused on shared servers. Our tests do not prove the safety of the keyring itself.
- Decisions: D-1143 (each user's key is kept for that user only, kept safely), D-1146.

**102. Column names and types count as part of the recipe (to be confirmed).**
- What is chosen: the helper receives the recipe text. Column names and types are written in the recipe (`input_fields`), so the design sends them without asking. Data values are never sent without a yes.
- Why it matters: example: the helper proposes `polars_cast` on `Year` only if it knows that `Year` is a column of type `Float64`. Asking the person each time would slow every request.
- Options:
  a. Names and types count as recipe: sent without asking.
  b. They count as data: asked first, each time.
- Recommendation: option a. Reason: they are already in the recipe file the person is editing, and no value of the data is sent.
- Decisions: D-1143 ("the recipe is sent without asking, data only after asking"), design section 7.

**103. One line per action for the helper, and the rule sections in its instructions (to be confirmed).**
- What is chosen: each action and component in the registries gets a `summary`, one line. The helper's instructions name the recipe rules in one line each, with the section of the spec they come from (`rules_data_analysis_recipe_structure.md`, sections 7 and 11). The plan is about 2,100 characters, instead of the 200 lines of `config/ui/agents/blueprint_default.md`, which describe three tools the new adapters do not have.
- Why it matters: example: when the person asks to "cast Year", the helper must know that `polars_cast` is the action and what it does. A long description costs more and makes the helper guess.
- Options:
  a. A `summary` field per action and component; the rules in the instructions, one line each.
  b. The full description of each action sent every time (longer, more guessing).
- Recommendation: option a. Reason: short, and it points to the spec instead of copying it.
- Decisions: D-1138, D-1141 (concise instructions), D-1140 (a `keys:` block and a `help` per parameter in the spec).

**104. The one writer of the recipe text (design point F2, to be confirmed).**
- What it is: the factory `recipe_factory.py` is the one writer of recipe text (D-1135). The plan adds a text-edit function of the same family. It puts the factory's new text into an existing file and keeps every comment. The design says it is not a second writer.
- Why it matters: example: a person writes the comment "check with the lab" above a step. After an edit by BLUEPRINT the comment must still be there. A second writer that rewrote the file its own way could drop it.
- Options:
  a. The text-edit function uses the factory's text and belongs to the same family (the design's reading).
  b. A separate writer inside BLUEPRINT. This contradicts "one writer" (D-1135).
- Recommendation: option a, with the property test on every shipped recipe file before the edit slice is built (D-1139). Reason: one writer keeps D-1135, and the test shows that comments survive.
- Decisions: D-1135, D-0174, D-1139 (question 2), `recipe_format_spec.md` section 6.2 and DEC07.


## 6. TEST_LAB

About the TEST_LAB user space. No open question in this section today. The review of what TEST_LAB is for (D-1147) is running; the questions of the earlier study (old items 91 to 96) will be proposed again after it. The study: `tmpAI/panel/testlab_study/`. 






## 7. Other (records, documents, process)

**What this section is.** These items are NOT about sessions or the app's behaviour. They are housekeeping of the project's own documents, scripts and records, found by a documentation review on 2026-12-02. Your session redesign does not touch them.

**Reworked 2026-12-03.** Six of the nine earlier items (20, 21, 33, 34, 35, and the reference part of 36) are already settled by existing rules, so they should not have been asked:
- documentation must match the code and the rules ("sync mandate", `rules_documentation_aesthetics.md` section 1);
- the UML model is kept in step with the app (`workspace_standard.md`, "UML & ADR Sync Law");
- contradictions in the records are fixed by agents.
They are now tasks for agents, after the demo (task DOC-HOUSEKEEPING-2026-12 in `tasks.md`). Only the items below need you, because they touch your own file, your own rule, your own documents, or your licence.

## Deferred after 2 - DEMO

One line each: what, the ledger number, the task or the place.

- Item 65 (BLUEPRINT's sessions and draft recipes): back when BLUEPRINT is redesigned (D-1030, D-1025).

- BLUEPRINT and TEST_LAB are on hold until the BLUEPRINT design (D-0848, D-0846, D-0847). Q-026 (Blueprint lists only the recipes of the app folder; decide with the recipe-places study, D-0394), Q-027 (the button "Add plot wrangling", D-0305), Q-028 (Test Lab uses `sample_id` when the join key is empty; recommendation b).
- Q-017 b, several chosen places shown: D-0804, D-0890 (HOME-CHOSEN-SEVERAL-1).
- Q-017 l, short tag "= A + B + meta" for a joined table: D-0813 (HOME-JOIN-TAG-1).
- Q-018 j, one sentence for values computed earlier in the tier: D-0820 (HOME-VALUE-SENTENCE-1).
- Q-018 k, one sentence for a removal after head, sample or unique: D-0821 (HOME-REMOVAL-AFTER-HEAD-1).
- Q-018 e follow-up: a full join followed by "remove from all" and the study of full joins: D-0844, D-0887, D-0897 (H-2, a study first; maybe after the demo).
- Q-019, release versioning and a format number for export bundles: D-0824 (RELEASE-FORMAT-NUMBER-1).
- Q-020, the taxonomy study and the axes: D-0830, D-0858 (GALLERY-AXES-STUDY-1).
- Q-021, chart type words: D-0831 (GALLERY-CHART-TYPE-1).
- Q-024, the index file for a read-only folder and its test: D-0834 (GALLERY-INDEX-FILE-TEST-1).
- Q-034, the tag on an earlier session whose data was changed by hand: D-0826 (HOME-TAG-EARLIER-SESSION-1).
- Every session restorable, a session on the recipe's own data: D-0836 (SESSION-DEFAULT-DATA-RESTORABLE-STUDY). Status 2026-12-03: its premise (a session on the recipe's own data, not copied) changes under D-1034, where every session holds its own copy of its data; to be re-read before it is built.
- Q-044, HOME reopens the last session by itself after a reload: D-0849 (after the demo).
- Source table read-only from the lineage: D-0842 (after the demo; built earlier if the work finishes earlier, D-0860).
- Plots as a place that is not selectable yet: D-0853.
- A legend in "Path of the data": D-0854 (the legend itself is built, D-0916).
- Better selecting and showing on the lineage map: D-0855; the Show buttons stay for the demo: D-0868.
- Engine specificity and the Gallery engine choice: D-0856; BLUEPRINT engine specificity and its study: D-0857.
- The colour meaning and symbols of the lineage map, reviewed after the demo: D-0862.
- Virulence genes (Q-043 d): D-0797.
- D-3 publishing the demo data: her fork first, then the Norwegian Veterinary Institute, public afterwards: D-0912.
- D-4 contributing guide, issue templates and tests: D-0913.
- Q-020 and Q-021 (Gallery axes and chart type words): D-0830, D-0831.
- update to the current recipe, reconsider later: D-0958 (item 29; W3 has no update button; S7 has no update part).
- Q-049 and D-0878: a column drop at the table, the wording of the chooser; the drop at T1 and T2 is built before the demo, the rest after.

## Answered index

One line per answer, newest first. Her words are in git and in the ledger.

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
