# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

## HOME, not blocking

### 161. Table ids with Nordic letters (asked 2026-12-12)

A table id with æ, ø or å passes the recipe check. But the default marker column `<table id>_not_in_original_data` must be ASCII (check E06), so the refusal's suggested example is refused again. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 2.
Records checked: no ledger line, task or answer decides table ids. Recipe ids and plot ids already have an ASCII form in the check (`libs/utils/src/utils/recipe_check.py:63,65`, agent code); D-0771 and D-1120 concern length and plot-id uniqueness only.
Options: (a) table ids must be ASCII, refused at the recipe check with a plain message; (b) the default marker is built from an ASCII form of the id (å to aa, ø to oe, æ to ae).
Recommendation: (a). Table ids reach file names, stored tables and Windows paths; the visible name (`ui_label`) keeps the letters. Alternative: (b).
Your answer:

### 162. Export bundle name with Nordic letters (asked 2026-12-12)

The bundle label keeps only A-Z, 0-9, `_` and `-`. So "Åse" and "Øse" both become "_se". The time stamp keeps the bundles apart, but the label does not tell them apart. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 3.
Records checked: the rule is in the contract only (`ui_implementation_contract.md:216`, agent text) and in the code. D-0296 (the label is not remembered) and D-1177 (test Norwegian letters) do not decide the filter. The rule was never put to her.
Options: (a) keep the rule; (b) transliterate (Åse to Aase); (c) keep the letters (UTF-8 zip names, a risk with old Windows tools).
Recommendation: (b) transliterate. Alternative: (a) or (c).
Your answer:

## Design consolidation: export (asked 2026-12-12)

### 164. The original recipe in a Publication-only export (asked 2026-12-12)

Her records, side by side:
- D-0192 (2026-11-16, Eve): the recipe is removed from mode 1 (the publication part). Line 221 of the ledger.
- D-0389 (2026-11-20, Eve): "The export always contains the original recipe", with one line saying why. It replaces "may" by "must" in D-0324. Line 423.
- D-0490 (2026-11-22, Eve): the reproducibility bundle has two parts; the baseline is added to the reproducibility bundle, "at usage it may have to be removed, but for now it is ok". Line 524. D-0490 names the reproducibility part only.
- Records of agents (not hers): task EXPORT-ORIGINAL-RECIPE-ALWAYS (`tasks.md:1010`) reads D-0389 as "always"; `tasks.md:1412` says wait for Eve; `.claude/design/export_specification.md`, Open for Eve item 1.
Today the code writes no recipe folder in the publication part.
Options: (a) always, in both parts (the reading of D-0389); (b) only in the reproducibility bundle, as `original/` (the reading of D-0192 and D-0490).
Recommendation: (a). D-0389 is her later word for the publication part, and D-0490 does not speak about it. The reader of a publication bundle should see which recipe produced the figures. Question for her: does D-0490 mean the publication part is left out?
Your answer:

### 165. Layout of the bundle and the recipe with the audit steps (asked 2026-12-12)

Already fixed by D-0492 (2026-11-22, her answer "B"): the data is stored once in `data/`; each part holds its recipe; `original/` is the recipe without the steps; `final_audited/` is the recipe with the steps, with the audit record and the log. Still open: the folder names ("something like that" in her words, D-0492), which part opens at import, what a bundle in today's layout does at import, and whether `audit_recipe/` stays (`tasks.md:1241` lists these as still open).
Today the bundle holds `data_analysis_recipes_reproducibility/` and `audit_recipe/`, each with the audit steps written as plain steps (`audit_places.py:253-265`). The version check (W8) refuses another app, polars or plotnine version; it does not refuse another layout of the same version.
Options: (a) one recipe with the steps baked in, in `final_audited/` (as D-0492 says); (b) two files: the audit recipe stays in `audit_recipe/`. Also: a bundle in today's layout at import: refused, or read as an older form?
Recommendation: (a), tied to question 175: two files holding the same steps would be two sources. For an old layout, a plain refusal with the reason. Alternative: (b).
Your answer:

### 166. The `T3_data_<plot>.tsv` file for every plot? (asked 2026-12-12)

The code writes `<table>/T3_data_<plot>.tsv` for a plot with its own tier-3 steps or with audit steps (`handoff_active.md` and the export spec, built behaviour). D-0343 and D-0485 make the plot read its T3. D-0487(1) and D-0485 say that a table that is a result should also be exported (about table results). D-0490 gives the result file the name of the entry id; folder and extension are not decided. Nothing else decides a file for every plot.
Options: (a) as built; (b) a file for every plot.
Recommendation: (b) a file for every plot: the reader gets the table behind every figure, consistent with tables as results (D-0485); the cost is a few small files. Alternative: (a).
Your answer:

### 167. Re-base before an audit export (D-0088) (asked 2026-12-12)

Her records, side by side:
- D-0088 (2026-11-15, Eve, "S2-3: a"): the audit export is refused until the user re-bases; a broken step blocks the export. Line 117.
- Ledger note line 714 (2026-11-26, a note, not a decision): the re-base "waits for the owner: does the re-base still apply".
- Ledger scribe note line 1421 (2026-11-29, not hers): the re-base part is replaced in part by D-0712 and D-0662.
- D-0712 (2026-11-28, Eve): other data means a new audit session, started from the original recipe; steps are never carried to other data. Line 858.
- D-0954 (2026-12-02, Eve): a session works on its own copy of the recipe. Line 1109.
- D-0958 (2026-12-02, Eve): there is no "update to the current recipe" act; the user has "Keep my copy" or "Start a new session on the new template". Line 1113.
- D-1060 (2026-12-06, Eve): a changed template is never used for the session; the notice comes first. Line 1215.
- Task S2-3 still open (`tasks.md:460-462`).
Together, D-0712, D-0954, D-0958 and D-1060 mean that a recipe change cannot reach a session. The other half of D-0088 (a broken step blocks the export) is built.
Question: before an audit export, must the user re-base when the recipe or the data changed? (a) no: other data means a new session (D-0712), and the key check already refuses an export from changed files; (b) yes, as D-0088 says.
Recommendation: (a). Then line 714 is corrected, and line 1421 is marked as a scribe note.
Your answer:

### 168. Acknowledgment at import (asked 2026-12-12)

Her records, side by side:
- D-0013 (2026-11-09, Eve, ADR-097 point 7): import verification warns, never blocks. Line 42.
- `.claude/design/spaces/HOME.md:129` and `.claude/design/home_audit_reading_guide.md:115` (O11): from "Eve's review of HOME.md, 2026-11-13", the class "a bundle that differs from its own recorded hashes needs an acknowledgment" is written as DECIDED in principle, "to confirm at export build". Commit de05eaab wrote "decided"; commit 30facf26 (same day) first wrote "Proposed, to confirm". Her own words of 2026-11-13 are not in the repository.
- `.claude/design/home_stage2_mechanism_spec.md:127`: event type `ack_warning`, marked as a proposal.
- No ledger line records the 2026-11-13 review.
Also: the question as first written did not say that the 2026-11-13 record reads as option (b).
Options: (a) warn only, the import goes on (as built, D-0013); (b) ask the user to acknowledge before the import goes on (the 2026-11-13 record).
Recommendation: (a), as built: D-0013 and ADR-097 say verification never blocks, and the user still sees the warning. If she confirms her 2026-11-13 review, the ledger gets the line then.
Your answer:

### 169. `lineage/lineage_graph.json` (asked 2026-12-12)

The bundle holds `lineage/lineage_graph.json` (built). The only record that says it is to be replaced is `design_t3_export_threading.md:16` ("the recipe graph replaces it") and ADR-074; both are agent records. D-0643 asks only to draw the file in the model. No decision of hers covers the file. The current rule is an agent's choice only.
Options: (a) keep it in the bundle; (b) replace it by a file made from the recipe graph; (c) both for now.
Recommendation: (c) keep it now and replace it by a file made from the recipe graph when that file is built, so the bundle never loses the lineage.
Your answer:

## Design consolidation: sessions (asked 2026-12-12)

### 170. The readings of D-1036 that Eve has not yet confirmed (Q-A, asked 2026-12-12)

D-1036 (AGENT, PROVISIONAL) lists nine readings that follow from D-1034 (the session folder). Most of them are already backed by her lines:
3. One file read by two tables is copied once: D-1054 and D-1056 (identical bytes, one copy).
4. The identical-upload check compares within the session: D-1020, D-1021 ("the metadata the session reads now").
5. A data file is hashed when copied, not at each read: D-0744.
6. Deleting a session deletes its folder: D-1034. The words of the delete question: D-1008 (names what goes; says that the template and the user's own files stay). Line 1163.
7. The growth warning counts the folders as they are: D-0994, D-0997 (the total of everything) and D-1034.
8. Sessions made between W2 and W4 are deleted: D-1024 and D-1045.
9. The Parquet cache is rebuilt on another machine: D-1034 and D-0981.
Still agent-only: point 1 (metadata versions inside the folder) and point 2 (every path in the register is relative to the session folder).
Note: the relation text of D-1036 that says point 5 conflicts with D-0744 is wrong (task CONSOL-LEDGER-MARKS, `tasks.md:1414`).
Options: (a) confirm points 1 and 2; (b) confirm them, and confirm the delete words of D-1008 (content already decided there); (c) change one or more points (name them).
Recommendation: (b). Points 3 to 9 are backed by her lines listed above, so they are not asked again. Until she answers, points 1 and 2 stay PROVISIONAL in the text.
Your answer:

### 171. The audit folder inside the session (Q-B, asked 2026-12-12)

Her records, side by side:
- D-0340 and D-0423 (Eve; D-0423 answer "A", with the folder explained in the documentation and help): an `audit/` folder with a "do not edit" text file inside the session folder, holding the audit recipe and its record. Task AUDIT-FOLDER-WARNING-AND-DOCS (`tasks.md:1066`) is not started.
- D-0823 (2026-11-29, Eve): the save becomes `audits/<id>/audit_<time>.json`. This is a different folder, for the saves, and it is also named by her.
- D-1034 (sandbox): places the audit tables and trial folders in the app folder; no `audit/` folder.
Built today: the saves are in `audits/`; the audit tables and the trial folders are in the app folder (`audit_tables/`, `audit_trial/`).
Options: (a) built layout only: the saves in `audits/` are enough; drop the `audit/` folder and its text file; (b) build `audit/` as decided (D-0340, D-0423); (c) both: the audit tables stay in the app folder, the audit recipe and its record go to the session folder.
Recommendation: (c). The audit tables are a rebuildable cache and stay in the app folder; the audit recipe and its record live in the session folder, so a session zip carries them.
Your answer:

### 172. When BLUEPRINT writes a draft (Q-C, asked 2026-12-12)

The premise of the first text is out of date: D-0896 and D-1104 deferred BLUEPRINT, but D-1166 (2026-12-10, Eve) goes ahead with it in part. BP-S12 is built: a change is written when a field is committed (`tasks.md:49`, "each change written on commit"; about 210 ms measured, `tmpAI/reports/bp-s12_builder.md:22-23`). D-1144 (Eve, 2026-12-10): each change can be written at once; the cost is to be evaluated. The evaluation was made by an agent, not shown to her. The undo scope is open too. The choice is an agent's choice only.
Options: (a) on commit (built); (b) on every key; (c) on commit, plus a timed save.
Recommendation: confirm (a), or ask her to choose (a) or (b) after she has seen the measured cost. The undo scope is asked with it.
Your answer:

## Design consolidation: recipe format (asked 2026-12-12)

### 173. `column` or `columns` for one input column (O1, asked 2026-12-12)

The ledger says the input column of a `modif_` or `step_` action is `columns`, a list (D-0034, DEC15). D-0036 (DEC39) gives `modif_filter` the parameter `column`, and the code uses `column` (`libs/transformer/src/transformer/actions/composite.py:46`). The ledger notes that the two lines contradict each other. ADR-100 point 8 is marked OPEN (`architecture_decisions.md:5231, 5239`). No answer by her is on record.
Options: (a) `column` for one column, `columns` for several (as built, the least change); (b) always `columns`; (c) the action's own schema says which.
Recommendation: (a), because it changes no code. Alternative: (b).
Your answer:

### 174. `derive_categories`: confirm its removal (O2, asked 2026-12-12)

An agent removed `derive_categories` from the code as dead. A lookup is now done with a `polars_join`. The current rule is an agent's choice only: D-0038 is AGENT and PROVISIONAL (line 67), and D-0037 says the removal is not her decision. Nothing uses the action.
Source: `.claude/design/recipe_format_spec.md` section 21, O2; `libs/utils/src/utils/step_migration.py`.
Options: (a) confirm the removal; (b) bring back a lookup action.
Recommendation: (a), a lookup is a `polars_join`. Alternative: (b).
Your answer:

### 175. The form of the audit recipe an export writes (O4, asked 2026-12-12)

Her records, side by side:
- D-0329 (2026-11-20, Eve): the reason of an audit step is a separate key, `audit_comment`. Line 363.
- D-0332 (2026-11-20, Eve): in an audit recipe each tier has the author's `steps` and a second list `audit_steps`. Line 366.
- D-0354: these keys are legal only in an audit recipe. D-0541 (2026-11-23, Eve): audit steps in the `audit_steps` block of each tier.
- D-0782 point 1 (2026-11-29, Eve): one decision has one reason; the reason is the `comment` of the step at each place. Line 928.
- D-0790 (2026-11-29, Eve, answering Q-007 point c with "yes to the proposal"): the reason stays the step's `comment`; no `audit_comment` field. Line 936. This does not mark D-0329 and D-0332 as replaced.
- D-0977 (2026-12-02, Eve): the audit recipe is a copy of the flat recipe with the steps added (ledger, Superseded section not involved; found by search of `D-0977`).
The question she answered (Q-007) said that the `comment` was built "as built", not a separate key in a separate list. That is not the built state: the audit copy still builds `audit_steps` and `audit_comment` (`libs/utils/src/utils/audit_copy.py:1-12`, `libs/utils/src/utils/recipe_tiers.py:42-44`, merge 40d391f6). Only the export writes plain steps with the `comment` (`audit_places.py:253-265`). `home_audit_steps.md:337` and `export_specification.md:86,98` still say `audit_comment` is decided.
Question, part 1: D-0790 decided no `audit_comment` field, on a wrong description of the built state. Does she confirm D-0790 with the facts above?
Question, part 2: the two-list form `audit_steps`. No decision after D-0541. Open.
Options: (a) build the two-list form; the engine must run `audit_steps`; (b) keep plain steps, and retire the two-list form and AU01 to AU04 by a ledger line that replaces D-0332; (c) both.
Recommendation: (b). The two-list form is more work and gives the user nothing new. Decide it together with item 165. Alternative: (a).
Your answer:

### 176. May tier 2 filter rows? (O5, asked 2026-12-12)

Records, side by side: the protocol text (`protocol_tiered_data.md:15`, April 2026) says tier 2 is not filtering or selection; `rules_data_engine.md:65` (agent, May 2026) says "specific subsetting". The checker restricts a join to tier 1 only (`utils.action_names.TIER1_ONLY`, check ST05). Her line D-0818 (2026-11-29): "it might eg need to had filters in T2 while they would not be possible to write in T1". D-0535 and D-0541 put audit steps at each tier, so audit filters at tier 2 are normal. Option (b) would collide with them. No ledger line decides tier 2 filters.
Options: (a) yes, tier 2 may filter; (b) no, and the checker enforces it; (c) advice only: the checker warns, the recipe maker decides.
Recommendation: (c). A hard rule needs a ledger line first. Alternative: (a) or (b).
Your answer:

### 177. Recommendations R7 and R10 of the form design (O9, asked 2026-12-12)

Section 2.3 of the recipe format document holds recommendations that no ledger line decides. Reduced by the verification:
- R2 (`modif_over`): dissolved by D-0037 (her line leaves only `step_top_n_other`) and by the evidence file `home_evidence/actions_and_polars_2026-11-13.md:305` ("R2 falls"). Nothing to ask.
- R3 (conditional parameters): built (`libs/utils/src/utils/ui_schema.py:257,296`). Nothing to ask.
- R7 (examine every `step_` action): partly decided by D-0037; the rest is an agent's choice.
- R10 (a column dry run): no record at all.
Options: for R7, keep it as a later task or drop it; for R10, keep it as a later task or drop it.
Recommendation: R7 as a later task; R10 dropped (no need seen). Alternative: keep both open.
Your answer:

### 179. The group id: free text or snake_case? (O11, asked 2026-12-12)

The rules file for the data analysis recipe (section 8) and the code (`_safe_id`, `app/handlers/home_theater.py:131`) say a group id is free text: spaces and emoji are allowed, the internal id is sanitised, and the emoji stays in `ui_label`. The bioscientist rules (3-D) and the appendix yaml say snake_case. The checker judges only plot ids (P03). No ledger line records the conflict. The free text came in commits 7adc48ae and d9d34063 (2026-04-30, before the ledger); whether she asked for it is not on record.
Options: (a) free text, sanitised (as built): fix the role file and the appendix; (b) snake_case, with a new check for group ids.
Recommendation: (a), because it is what is built. Alternative: (b).
Your answer:

## Design consolidation: data engine (asked 2026-12-12)

### 181. Do labels and descriptions of a table stay in its key? (O2)

Her records: the display labels are not decided; the ledger note at line 699 says the question (Q-A1) waits for the display-label decision. The first version of the data engine document cited "D-0699" for this; D-0699 is the record of the upload (2026-11-27), so that cite is wrong. The rule "labels stay in the key" was written by an agent (commit 711bb40f, "the owner's open point").
Options: (a) yes, as now: safe, a label edit rebuilds the table; (b) take them out (change `table_definition_for_key` only; the property test then learns it).
Recommendation: (a) until the display labels are final; reconsider after.
Evidence: `libs/utils/src/utils/table_keys.py:190-206`.
Your answer:

### 182. How the sentence that says where a recipe fails reads (O3)

D-0342 (Eve, "A") decided the function that turns the place of a problem into a file and line. She did not read the form of the sentence; ledger note: the form is hers to read. Not built.
Options: (a) plain words first, then "File <name>, line <n>" and "(included from <file>)" (the coordinator's proposal in D-0342); (b) also the path of keys.
Recommendation: (a).
Evidence: D-0342; `rules_data_analysis_recipe_structure.md` section 11b.
Your answer:

### 183. Which identity hashes are named values? (O5)

`R`, `D` and `E` are built and in every export; `c`, `A` and `Rec` are not built. D-0643 and D-0660 say "not decided" until she says so (ADR-101 note, `architecture_decisions.md:5276`). `AR` is decided (D-0331, D-0333), only not built.
Options: (a) record `R`, `D`, `E` in a ledger line and keep `c`, `A`, `Rec` "not decided" (D-0643); (b) leave all as they are.
Recommendation: (a): they are built and in every export.
Your answer:

### 184. The Result data (T3) of an audit copy is recomputed at every read (O7)

No ledger line decides it; the choice is the builder's (PROVISIONAL, `app/modules/orchestrator.py:849`). D-0343 covers only the recipe's own T3. Asked so that the choice is hers if the case is slow.
Options: (a) keep it lazy: few steps, no stale risk; (b) store it by the key `a3` in `audit_tables`.
Recommendation: (a); revisit if a real recipe is slow.
Your answer:

### 185. A recipe bug and a file problem are not always told apart (O8)

She decided the need (D-0765: a recipe bug and a file problem must be told apart). ADR-107 lists the "how" as open. A step that cannot run on the data is told as a problem of the file. More a build task than a question.
Options: (a) accept for the demo and list it as a known limit (`current_limits.md`); (b) later, a check "does this step fail on the recipe's own example data" at recipe check time.
Recommendation: (a) now, (b) later.
Your answer:

## Design consolidation: HOME (asked 2026-12-12)

Source: `.claude/design/spaces/HOME.md`, section "Open for Eve" (merged at da29d18b). Each item gives the records side by side (ledger line, date, who, meaning), the options, the recommendation of the document and the reason. The verification of these records is `tmpAI/reports/verify_open_items_C_home.md` (D-1262).

### 186. The right panel per tier, and the sample counts per table (OPEN)

The tier panels of the right panel show no counts today. Built: one accordion per tier, no counts, no check line (contract section 12g.6).

Records, side by side:
- D-0097 (2026-11-15, Eve, answer "a)"): each table's accordion shows its name with the Raw and Result sample counts, its recipe steps, the audit steps that reach it with their status, and a check line.
- D-0084 and D-0085 (Eve): the recipe overview accordions in the right panel, with one layout switch to a pop-up.
- D-0779 (2026-11-29, Eve): one accordion per tier that follows the place shown. It says nothing about counts or a check line. D-0807 (Eve) refines it.
- Task RECIPE-OVERVIEW-1 (`tasks.md`, line 430) is still open as "DECIDED 2026-11-15". D-0097 is not in the superseded section of the ledger.

Options:
- (a) Add the counts and the check line to the tier panels of D-0779.
- (b) Drop them: the trial and the counter of the entry already show the rows per place.
- (c) Keep D-0097 for later.

Recommendation: (b) for now, because the counts are shown where a step is applied (D-0501). Record that D-0779 replaces D-0097.

Your answer:

### 187. Headings of the lineage map (CONFLICTING RECORDS)

A map column is a level, and one column can hold more than one tier (contract section 2). Built: "Original tables" or "Level N" (`libs/utils/src/utils/lineage_layout.py:239`).

Records, side by side:
- D-0859 (2026-11-30, Eve): "can we have T1, T2, T3 instead of Level 1 ...", which can come after the demo if time is short. Nobody replaced it in her words.
- D-0810 (Eve, "yes" to a proposal that read "Level T<x>"): built as "Level N".
- D-0891 (2026-12-01, Eve): her answer to the question of a column that mixes tiers was "use case please". The scribe recorded it as "withdrawn, already decided by D-0810".
- Task LINEAGE-TIER-NAMES-T1-T2-T3-1 (`tasks.md`, line 751) carries the T1/T2/T3 name, but its text says "heading as D-0810".

Options:
- (a) Keep "Level N" as built.
- (b) Label by tier where a column holds one tier only, and "Level N" elsewhere.
- (c) Label by tier everywhere; this needs a layout by tier.

Recommendation: (b). It follows D-0859 where that can be true, and keeps "Level N" for the mixed case that D-0891 left open.

Your answer:

### 188. A recheck drops the open template (OPEN, deferred in part)

Built: when a recheck drops the open template, the selector moves to the first available template, with a notice (`follow_gate`, `app/handlers/recipe_gate_handlers.py:40`; test `app/tests/test_recipe_gate_handlers.py:17`). ADR-107 lists this case as open (`.claude/knowledge/architecture_decisions.md`, line 5437). `app/handlers/blueprint_handlers.py:280` still calls the recheck.

Records, side by side:
- D-0767 (Eve): covers only a named default at the start (the empty choice).
- D-0765 (Eve): the empty choice is always offered.
- D-0762 (Eve): HOME never opens a template by itself.
- D-0846 (2026-11-30, Eve): "where HOME goes after a BLUEPRINT save" is deferred to the BLUEPRINT design ("not our problem yet").
- D-0847 (Eve): BLUEPRINT recipes stay apart from HOME's.
- D-1144 (2026-12-10, Eve): the BLUEPRINT folder is separate, and the app refuses to start when it sits inside HOME's recipe folder.

The HOME document cites none of D-0846, D-0847 and D-1144. With D-0847 and D-1144, the usual trigger (a BLUEPRINT save) should no longer touch HOME's templates.

Options:
- (a) Go to the empty choice, with a notice that names the template and its problem.
- (b) Go to the first available template (as built).
- (c) Leave it to the BLUEPRINT design (D-0846).

Recommendation: (a), because HOME never opens a template the user did not choose (D-0762, D-0767).

Your answer:

### 189. An empty tier as a place (CONFLICTING RECORDS)

An empty tier is not a separate place in the lineage today. The two Eve lines pull in opposite directions for the new flow.

Records, side by side:
- D-0346 (Eve; the line says "which she confirmed"; her words "only the lowest tier should be possible to tick"): an empty tier is not a place. The superseded section of the ledger says "not yet confirmed by Eve" for the flow after D-0675.
- D-0818 (2026-11-29, Eve): a step on a join with no tier-2 steps may create its tier 2 ("it might eg need to add filters in T2 while they would not be possible to write in T1").
- Built and tested: hidden (`libs/utils/src/utils/lineage_data.py:10-12`; `app/modules/audit_try.py:60`; `app/tests/test_audit_drop_at_tables.py:79`). D-0818 is not built.

Options:
- (a) Hidden, as built (D-0346).
- (b) Shown and choosable when the step cannot be written at T1 (D-0818).
- (c) Hidden in general, offered only for the case of D-0818.

Recommendation: (c). It keeps the lineage simple (D-0346) and gives the case Eve named (D-0818).

Your answer:

### 190. The list D1 to D14 of the audit review (CONFLICTING RECORDS)

The HOME document has four proposals taken from this list: honest checks (D8), "N audit steps active" in Exploration (D10), a review gate before an audit export (D5), an `audit_policy` block (D7). They sit in section 25 "Proposals and design intent". None is built.

Records, side by side:
- `home_audit_reading_guide.md`: the items D1 to D14 of the agent review (`home_audit_steps.md`, lines 651 to 666) are marked "accepted (Eve)" in a trimmed form.
- D-1264 (Eve, 2026-11-12, "O7 ok- you need to add the definition but fine"): accepts O7, which names "D1-D14 (trimmed)", with a condition. The trimmed text was found neither in the transcript nor in the design files.

Options:
- (a) Name the accepted items now.
- (b) Treat all four as proposals until a design asks for them.

Recommendation: (b), because the trimmed text is recorded nowhere.

Your answer:

### 191. The checks that were not all approved, and their order (OPEN in part)

Built: the signals of section 11 of the HOME document (pending counter, repeat at the same place). Most of the checks are not built (section 25).

Records, side by side:
- D-1266 (Eve, from her turn of 2026-11-12): approves the first version, with counts, reach, large removal, used column, no effect or empty, later steps that summarise rows, incomplete removal (C3), and the technical block.
- In the list she saw, two items were named "later": a group under 3 entities (W3) and the census (I3). W2 (a plot losing a level) was never put to her.
- D-0501 (Eve, 2026-11-22): no warnings about the natural downstream consequences of a step.
- D-0095 (Eve): the signals of section 11 of the HOME document.
- D-0820: "Not built (after the demo)".

Options:
- (a) Build the approved checks after the demo, and drop W2, W3 and I3 under D-0501.
- (b) Build all of them, with W3 and I3 later.

Recommendation: (a).

Your answer:

## Asked, not decided (other)

### 163. The archive folder `.claude/outdated/` and the rule that git history is the record (asked 2026-12-12)

D-0769 and D-0770 move the old wording of an overwritten rule into `.claude/outdated/` (in the repository; `rules_legacy_management.md` section 2b). Her answer to item 157 (D-1255, D-1256) says obsolete documents are removed from the repository and kept only in the git history. D-1258 says a file is deleted only when its information is kept in the single source of truth.
Question: does `.claude/outdated/` stay, or is its content removed too (after checking that it is pushed), so that old wording is found through git history only?
Recommendation: remove `.claude/outdated/` the same way after checking it is pushed, and change rule 2b so that the old wording is simply deleted (the commit message names what replaced it). Agents then cannot read old rules by mistake.
Alternative: keep the archive folder as it is.
Your answer:

## Counts

2026-12-12: open items 29: 161, 162 and 163 (names, archive); 186 to 191 (HOME, consolidation); 164 to 169 (export); 170 to 172 (sessions); 173 to 177 and 179 (recipe format); 181 to 185 (data engine). Items 178 and 180 are removed: settled by D-0046 and D-1261. Items 154, 157, 158, 159, 160 are answered and in the ledger (D-1250 to D-1256). The verification of 2026-12-12 added D-1261 (the Polars line) and D-1262 (the verification rule). D-1257 and D-1258 come from the coordinator chat of 2026-12-12. D-1259 and D-1260 come from her chat answer of 2026-12-12. The verification of 2026-12-12 (D-1262) added D-1263 to D-1266 from her turns of 2026-11-12 (the filter notice, O7, the reason-box tags, the first list of checks); the open items count is unchanged.
