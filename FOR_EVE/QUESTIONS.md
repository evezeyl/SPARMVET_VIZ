# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

## HOME, not blocking

### 161. Table ids with Nordic letters (asked 2026-12-12)

A table id with æ, ø or å passes the recipe check. But the default marker column `<table id>_not_in_original_data` must be ASCII (check E06), so the refusal's suggested example is refused again. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 2.
Options: (a) table ids must be ASCII, refused at the recipe check with a plain message; (b) the default marker is built from an ASCII form of the id (å to aa, ø to oe, æ to ae).
Recommendation: (a). Table ids reach file names, stored tables and Windows paths; the visible name (`ui_label`) keeps the letters. Alternative: (b).
Your answer:

### 162. Export bundle name with Nordic letters (asked 2026-12-12)

The bundle label keeps only A-Z, 0-9, `_` and `-`. So "Åse" and "Øse" both become "_se". The time stamp keeps the bundles apart, but the label does not tell them apart. Source: `tmpAI/reports/nordic_chars_builder.md`, defect 3.
Options: (a) keep the rule; (b) transliterate (Åse to Aase); (c) keep the letters (UTF-8 zip names, a risk with old Windows tools).
Recommendation: (b) transliterate. Alternative: (a) or (c).
Your answer:

## Design consolidation: export (asked 2026-12-12)

### 164. The original recipe in a Publication-only export (asked 2026-12-12)

D-0389 (2026-11-20) says the export always contains the original recipe, with one line saying why. D-0192 (2026-11-16) took the recipe out of the Publication mode. Today the code writes no recipe folder in the Publication part. Source: `.claude/design/export_specification.md`, Open for Eve item 1.
Options: (a) always, in both parts; (b) only with the Reproducibility tick, as `original/`.
Recommendation: (a) always, in both parts: D-0389 is the later decision, and the reader of a publication bundle should see which recipe produced the figures.
Your answer:

### 165. One file or two for the recipe with the audit steps, and the bundle layout (asked 2026-12-12)

D-0492 (decided, not built) names `reproducibility/`, `data/`, `original/` and `final_audited/`. Today the bundle holds `data_analysis_recipes_reproducibility/` and `audit_recipe/`, each with the recipe with its audit steps written as plain steps. Source: `.claude/design/export_specification.md`, Open for Eve item 2.
Options: (a) one recipe with the steps baked in, in `final_audited/`; (b) two files, the audit recipe stays in `audit_recipe/`. Also: what happens to a bundle in today's layout at import?
Recommendation: (a) one recipe with the steps baked in, in `final_audited/` (D-0492): two files holding the same steps would be two sources. A bundle in today's layout comes from an older app version, which the version check already refuses at import (W8), so no special reading is needed.
Your answer:

### 166. The `T3_data_<plot>.tsv` file for every plot? (asked 2026-12-12)

The code writes `<table>/T3_data_<plot>.tsv` for a plot with its own tier-3 steps or with audit steps. D-0343 and D-0485 make the plot read its T3. Source: `.claude/design/export_specification.md`, Open for Eve item 3.
Options: (a) as built; (b) a file for every plot.
Recommendation: (b) a file for every plot: the reader gets the table behind every figure, consistent with tables as results (D-0485); the cost is a few small files.
Your answer:

### 167. Re-base before an audit export (D-0088) (asked 2026-12-12)

D-0088 says the audit export is refused until the user re-bases, and a broken step blocks. The re-base is not built. The ledger contradicts itself: line 714 says the re-base "waits for the owner", and line 1421 says the re-base part is replaced in part by D-0712 and D-0662. Source: `.claude/design/export_specification.md`, Open for Eve item 4.
Question: before an audit export, must the user re-base when the recipe or the data changed? (a) no: other data means a new session (D-0712), and the key check already refuses the export; (b) yes, as D-0088 says. Whichever is right, one of the two ledger lines is corrected.
Recommendation: (a) no re-base: other data is a new session (D-0712) and the key check already refuses an export from changed files; line 714 is then corrected.
Your answer:

### 168. Acknowledgment at import (asked 2026-12-12)

`spaces/HOME.md` says "decided in principle", and the stage 2 spec says "to confirm at build". D-0013 and ADR-097 say verification never blocks. No ledger line decides it, and the importer never blocks today. Source: `.claude/design/export_specification.md`, Open for Eve item 5.
Options: (a) warn only, the import goes on (as built, D-0013); (b) ask the user to acknowledge before the import goes on.
Recommendation: (a) warn only, as built: D-0013 and ADR-097 say verification never blocks, and the user still sees the warning.
Your answer:

### 169. `lineage/lineage_graph.json` (asked 2026-12-12)

The bundle holds `lineage/lineage_graph.json` (built). `design_t3_export_threading.md` says the recipe graph of the redesign replaces it. No ledger line decides it. Source: `.claude/design/export_specification.md`, Open for Eve item 6.
Options: (a) keep it in the bundle; (b) replace it by a file made from the recipe graph; (c) both for now.
Recommendation: (c) keep it now and replace it by a file made from the recipe graph when that file is built, so the bundle never loses the lineage.
Your answer:

## Design consolidation: sessions (asked 2026-12-12)

### 170. The nine readings of D-1036 (Q-A, asked 2026-12-12)

D-1036 (AGENT, PROVISIONAL) lists nine readings that follow from D-1034 (the session folder). Point 5 repeats D-0744 (a data file is hashed when copied, not at each read). Points 1 to 4, 6 to 9 are not yet decided by you. Source: `.claude/design/session_register.md`, Open for Eve (Q-A); `tmpAI/reports/consol_sessions_review.md`.
The nine points, one by one:
1. The metadata versions live inside the session folder.
2. Every path in the register is relative to the session folder, so a moved or unzipped session still restores.
3. One file read by two tables of one session is copied once.
4. The identical-upload check compares within the session.
5. A data file is hashed when copied and not checked at each read (as D-0744).
6. Deleting a session deletes its folder; the confirmation names the number of data files and their size.
7. The growth warning counts the disk use of the folders as it is, duplicates included.
8. Sessions made between W2 and W4 are deleted at the W4 merge (D-1024).
9. The shared Parquet cache is rebuilt on another machine (D-0981).
Options: (a) confirm all nine; (b) confirm, and change the words of point 6 (the delete question: D-0378 says "Delete this session? It cannot be undone."; D-1036 adds the counts); (c) change one or more points (name them).
Recommendation: (b) confirm the nine, and settle the words of point 6 in the same answer, because that question is what a user reads before data is lost. Until then the points stay PROVISIONAL in the text.
Your answer:

### 171. The audit folder inside the session (Q-B, asked 2026-12-12)

D-0340 and D-0423 (decided, not built) put an `audit/` folder with a "do not edit" text file inside the session folder, holding the audit recipe and its record. Built today: the saves are in `audits/` in the session folder; the audit tables and the trial folders are in the app folder (`audit_tables/`, `audit_trial/`), as D-1034 places the sessions. Source: `.claude/design/session_register.md`, Open for Eve (Q-B); `tmpAI/reports/consol_sessions_review.md`.
Options: (a) built layout only: the saves in `audits/` are enough; drop the `audit/` folder and its text file; (b) build `audit/` as decided (D-0340, D-0423); (c) both: the audit tables stay in the app folder, the audit recipe and its record go to the session folder.
Recommendation: (c). The audit tables are a rebuildable cache and stay in the app folder; the audit recipe and its record live in the session folder, so a session zip carries them.
Your answer:

### 172. When BLUEPRINT writes a draft (Q-C, asked 2026-12-12)

BLUEPRINT writes a change when a field is committed (about 0.2 s, measured about 210 ms), not on every key. D-1144 says each change can be written at once and the cost is to be evaluated. BLUEPRINT development is deferred (D-0896, D-1104), so this waits. The undo scope is open too. Source: `.claude/design/session_register.md`, Open for Eve (Q-C); `tmpAI/reports/consol_sessions_review.md`.
Options: (a) on commit; (b) on every key; (c) on commit, plus a timed save.
Recommendation: decide when BLUEPRINT returns (D-0896, D-1104). Keep (a) on commit as the design's reading until then; it is not decided.
Your answer:

## Design consolidation: recipe format (asked 2026-12-12)

### 173. `column` or `columns` for one input column (O1, asked 2026-12-12)

The ledger says the input column of a `modif_` or `step_` action is `columns`, a list (D-0034, DEC15). D-0036 (DEC39) gives `modif_filter` the parameter `column`, and the code uses `column` (`libs/transformer/src/transformer/actions/composite.py:46`). The two lines contradict each other. Source: `.claude/design/recipe_format_spec.md` section 21, O1.
Options: (a) `column` for one column, `columns` for several (as built, the least change); (b) always `columns`; (c) the action's own schema says which.
Recommendation: (a), because it changes no code. Alternative: (b).
Your answer:

### 174. `derive_categories`: confirm its removal (O2, asked 2026-12-12)

An agent removed `derive_categories` from the code as dead. A lookup is now done with a `polars_join`. Nothing uses the action, and your decision is not written in the ledger (D-0038 is AGENT, PROVISIONAL). Source: `.claude/design/recipe_format_spec.md` section 21, O2; `libs/utils/src/utils/step_migration.py`.
Options: (a) confirm the removal; (b) bring back a lookup action.
Recommendation: (a), a lookup is a `polars_join`. Alternative: (b).
Your answer:

### 175. The form of the audit recipe an export writes (O4, asked 2026-12-12)

The ledger and the checker accept a second list `audit_steps` with the key `audit_comment` (D-0329, D-0332, D-0354; the checks AU01 to AU04 are built). The built export writes each audit step as a plain step with the reason in `comment` (`audit_places.py:253-265`). The export document marks the two-list form as decided, not built. The plain form runs alone and is tested (`test_audit_recipe_runs_alone`). Source: `.claude/design/recipe_format_spec.md` section 21, O4; `.claude/design/export_specification.md`. Item 165 (one file or two) is the same question for the export.
Options: (a) build the two-list form; the engine must run `audit_steps`; (b) keep plain steps, and retire the two-list form and AU01 to AU04 by a ledger line that replaces D-0332; (c) both.
Recommendation: (b). The two-list form is more work and gives the user nothing new. Decide it together with item 165. Alternative: (a).
Your answer:

### 176. May tier 2 filter rows? (O5, asked 2026-12-12)

The protocol text (ADR-024, April 2026) says tier 2 is not filtering or selection. The rules file for the data engine says tier 2 holds "specific subsetting". No ledger line decides it. The checker only restricts a join to tier 1 (`utils.action_names.TIER1_ONLY`, check ST05). Source: `.claude/design/recipe_format_spec.md` section 21, O5.
Options: (a) yes, tier 2 may filter; (b) no, and the checker enforces it; (c) advice only: the checker warns, the recipe maker decides.
Recommendation: (c). A hard rule needs a ledger line first. Alternative: (a) or (b).
Your answer:

### 177. Recommendations R2, R3, R7 and R10 of the form design (O9, asked 2026-12-12)

Section 2.3 of the recipe format document holds four recommendations that no ledger line decides: R2 (`modif_over`), R3 (conditional parameters), R7 (examine every `step_` action) and R10 (a column dry run). Source: `.claude/design/recipe_format_spec.md` section 21, O9.
Options: for each, keep it as a later task, or drop it.
Recommendation: drop R2 and R10 (not built, no need seen); keep R3 as a later task only if a form needs it; show all four as "not decided" in section 2.3. Alternative: keep all four open.
Your answer:

### 178. Is `NA` a missing value in the shipped test data? (O10, asked 2026-12-12)

Measured on 2026-11-13: 2856 of 176162 cells in 33 test files match one of 14 texts that count as missing. Almost all are `NA` in `metadata_isolation_method` of the VirulenceFinder files. Only the owner of the data knows what `NA` means there. This is not a question of the format. Source: `.claude/design/recipe_format_spec.md` section 21, O10.
Options: (a) `NA` is a missing value, as the recipe reads it now; (b) `NA` is a text value (the recipe then says so for that column).
Recommendation: check it with the data owner before results use those files. The format does not need to change.
Your answer:

### 179. The group id: free text or snake_case? (O11, asked 2026-12-12)

The rules file for the data analysis recipe (section 8) and the code (`_safe_id`, `app/handlers/home_theater.py:131`) say a group id is free text: spaces and emoji are allowed, the internal id is sanitised, and the emoji stays in `ui_label`. The bioscientist rules (3-D) and the appendix yaml say snake_case, no spaces, no emoji. The checker judges only plot ids (P03). No ledger line records the conflict. Source: `.claude/design/recipe_format_spec.md` section 21, O11.
Options: (a) free text, sanitised (as built): fix the role file and the appendix; (b) snake_case, with a new check for group ids.
Recommendation: (a), because it is what is built. Alternative: (b).
Your answer:

### 180. The change of DEC41 on 2026-11-14 (O12, asked 2026-12-12)

The ledger has no line for a change you made on 2026-11-14 to DEC41 ("other Polars methods deferred"). The sources say what happened, but no ledger line holds it. The note in the ledger line D-0036 says DEC41 was replaced by you on 2026-11-14, citing the ADR-100 note and meeting M77, point 4: "start now". The text of DEC41 in the recipe format document rests on that note. Source: `.claude/knowledge/decision_ledger.md` D-0036; ADR-100 (note); `.claude/design/recipe_format_spec.md` section 21, O12.
Question: what was the change? The sources read it as: the other Polars methods start now and are no longer deferred. Is that right?
Options: (a) yes, that is the change; (b) it was something else (please say what).
Recommendation: confirm (a), and then the coordinator writes a ledger line from your answer. The D-0036 mark waits for that line.
Your answer:

## Other (records, documents, process)

### 163. The archive folder `.claude/outdated/` and the rule that git history is the record (asked 2026-12-12)

D-0769 and D-0770 move the old wording of an overwritten rule into `.claude/outdated/` (in the repository; `rules_legacy_management.md` section 2b). The answer to item 157 (ledger D-1255, D-1256) says obsolete documents are removed from the repository and kept only in the git history.
Question: does `.claude/outdated/` stay, or is its content removed too (after checking that it is pushed), so that old wording is found through git history only?
Recommendation: remove `.claude/outdated/` the same way after checking it is pushed, and change rule 2b so that the old wording is simply deleted (the commit message names what replaced it). Agents then cannot read old rules by mistake.
Alternative: keep the archive folder as it is.
Your answer:

## Counts

2026-12-12: open items 20 (161 to 180; 164 to 169 are the export questions of the design consolidation, 170 to 172 the sessions questions, 173 to 180 the recipe format questions). Items 154, 157, 158, 159 and 160 are answered and in the ledger (D-1250 to D-1256). Ledger total 1260: EVE 1237, AGENT 16, NOT STATED 3, REVIEW SESSION 4 (the same split as the header of the ledger). D-1257 and D-1258 come from the coordinator chat of 2026-12-12, not from an item of this file. D-1259 and D-1260 (the ADR log folded into the design documents; the structure of the design consolidation) come from her chat answer of 2026-12-12, not from an item of this file.
