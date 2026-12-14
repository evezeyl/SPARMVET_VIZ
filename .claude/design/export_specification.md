# Export format

**Status:** consolidated 2026-12-12 (task CONSOL-EXPORT; D-1255 to D-1260). This is the ONE document for the export format: what a bundle holds, what each file means, what is checked when it is made, and how a bundle is imported. HOME and the bundle import both use it. It replaces the old `export_specification.md` (2026-05-04, with its scope toggle), which is in git history.
**Rule of this page:** what is DECIDED (ledger lines taken by Eve; a later line that replaces or refines an earlier one wins) is written as the rule. "Built" and "not built" are written only where a source states them with evidence; otherwise it says "built state not checked". PROVISIONAL means the source marks the form or the words as provisional. A real conflict between sources is NOT settled here: it is in "Open for Eve" at the end.
**Not in this page:** the screen of the Export panel (controls, when the button is ready, notices): that is the HOME document (`spaces/HOME.md`); the session zip (a session as a folder, its export and import): the sessions document (`.claude/design/session_register.md`, being consolidated on task/consol-sessions). Here there is only a pointer to each.

---

## 1. Purpose and words

The export hands out what the user validated, with what is needed to check it and, when asked, to redo it.

**Rules that hold for every export (D-0005, D-0327, D-0004, D-0056; `rules_verification_testing.md` section 9):**

1. The export is the **Result plus the audit steps the user added with a reason**. What is on screen is what is in the bundle.
2. **Exploration is never exported**: a filter built in Exploration (on Source, T1, T2 or T3) changes only the table viewed and never reaches a plot, a stored table or the bundle. A **Try** is never recorded or exported (D-0837).
3. The same data and the same recipe give the same bundle content: random layers are seeded; every seed that is used is written in the recipe or the audit recipe (D-0056, ADR-090).
4. Nothing changes a result silently. A step that cannot be written, or a change of recipe or data since the view was built, stops that part with a plain note; the export never carries on in silence (section 9).
5. The software informs; the user decides (D-0544). Where a bundle holds raw data, the user is told before the export (section 2, D-0301).
6. Any new view of the data needs the same source in the bundle, and the keys and hashes it used must be recorded in it (`rules_verification_testing.md` section 9).

| Word | Meaning |
|---|---|
| **Bundle** | The zip the Export panel makes: `YYYYMMDD_HHMMSS_<label>_results.zip`. |
| **Publication part** | What lets a reader check the result: plots, tables, steps, report, records. |
| **Reproducibility part** | What lets a person re-run it: the recipe the figures ran on and the data files. |
| **Original recipe** | The recipe as the session's copy of the template holds it, with no audit step (the baseline). |
| **Audit recipe** | A copy of the session's flat recipe with every audit step written as a plain step at its place, the reason in its comment, named `<id>_audit` (D-0102, D-0324, D-0977). |
| **Audit log** | The history of the session (steps added and removed, the export): `audit_log.jsonl` and its view `audit_log.md`. |
| **Id log** | The record of the completion and the checks of the ids: `id_log.yaml`. |
| **`effective_run.yaml`** | The verification record: hashes, versions, seeds, engines, contact. |
| **Session zip** | A session as a folder, exported and imported by the Session Management panel. Not a bundle: see the sessions document. |

---

## 2. What the user chooses

| Choice | Rule | State |
|---|---|---|
| Scope | **None.** An export always holds ALL plots of the loaded recipe. The old 3-way scope (all / group / plot) is removed (D-0292, D-0290 moot). | built |
| Parts | **No tick (D-1315, replaces D-0298).** One Export button; every bundle holds the whole session (the session folder, data included) and the results, and can be reimported. A separate selection export (D-1316) is not reimportable; its audited files are named `_audited`. Old two-tick wording: `.claude/outdated/design/export_specification_tick_and_reproducibility_part_2026-12-13.md`. | decided (D-1315, D-1316); built state not checked (the user guide and the limits page still describe ONE tick "Also include a reproducibility/reimport bundle") |
| Formats | Plot format PNG, SVG or PDF; default SVG (was PNG). Report format HTML, PDF or DOCX; default HTML. Quality and plot width and height stay (D-0294). | built (the defaults: built state not checked) |
| Label | The bundle label is not remembered; it starts fresh on every load of a recipe (D-0296). It is sanitised to letters, digits, `_` and `-`, at most 40 characters (this page). | built |
| Raw-data warning | One short line: "The raw data files go into the zip. Check that they may be shared." The user decides; no confirmation box (D-0301; wording to be approved by Eve, PROVISIONAL). Shown always, beside the bundle export button, because every bundle holds the raw data (D-1315). Applied by the coordinator under D-0301, PROVISIONAL; Eve may move it. | applied by the coordinator under D-0301 (PROVISIONAL); built state not checked |
| Filter reminder | Under the Filters buttons in Exploration and in the Export panel: "Exploration: filters change this table only, never a plot. Nothing here is exported." | built (this page, old rule 4) |
| Other fields (kept per recipe and session while the app runs, never written to disk, back to defaults for new data, kept across Home to Blueprint and back) | D-0288, D-0289, D-0291, D-0296, D-0299, D-0300: these are the screen, see the HOME document. | pointer only |

The Export panel is gated by `export_enabled` only (`rules_app_features_flags.md`). The audit requires the export flag (D-0018).

---

## 3. What a bundle holds

Paths are as the sources state them (this page, the user guide `understanding_your_export.qmd`, `rules_app_structure.md` section 8). "Part" says where a file belongs: **P** Publication, **R** Reproducibility, **B** both (always in the bundle).

| Path | Holds | Part | State |
|---|---|---|---|
| `plots/<plot_id>.<fmt>` | One picture per plot, drawn from the table the plot reads (T3, section 5). The format follows the user's choice. | P | built |
| `<table>/T1_data.tsv` | Tier 1 of every table of the recipe, also tables no plot reads (section 5). | P | built (this page: one folder per table; the old `data/<ds>_T1.tsv` is replaced) |
| `<table>/T2_data.tsv` | Tier 2, only when the join has tier-2 steps. | P | built |
| `<table>/T1_data_audited.tsv`, `T2_data_audited.tsv` | The audited table beside the original, only for tables an audit step changes, only for an export made in Audit mode (D-0619; names PROVISIONAL). | P | built |
| `<table>/T3_data_<plot>.tsv` | The Result data of a plot: the table it reads (T2 plus its own tier-3 steps, D-0343) plus the audited steps (section 5). **Decided (D-1269): written for EVERY plot**, not only for a plot with own tier-3 steps or audit steps; a plot without steps of its own gets the table it reads (T1, T2 or T3), and README and report say which table it is. | P | **Built (task EXPORT-T3-FILE-EVERY-PLOT):** the file is written for every plot (`export_handlers.py`, the T3 loop); a plot with no step gets the table it reads: the Result (T2) when its table has tier-2 steps, else the raw table (T1). README.txt ("Dataset -> Plots") and report.qmd say which table each file is (`audit_places.t3_file_sentence`; PROVISIONAL words). `exported_tiers` still lists T3 only when a plot has steps of its own (the tier list says which tiers are changed, not which files exist). The old rule "audited plots only" of the contract is gone (the contract no longer holds this text) |
| `<table>/T1_data_ERROR.txt` | A table that cannot be loaded: its reason; the rest is made. | P | built (this page, old rule 7) |
| `audit_recipe/<recipe id>_audit.yaml`, `audit_recipe/ERROR.txt` | Removed: no audit recipe file is written (D-1311, D-1292) and the bundle has no tick (D-1315). Old wording: `.claude/outdated/design/session_identity_and_export_rows_2026-12-13.md`. | - | removal to be built (ES-2, ES-6) |
| `data_analysis_recipes/audit_steps.yaml` | The steps by place, the decisions and their coverage, the seed pins (section 7). | P | name since D-0823 (before: `t3_steps.yaml`). Design (this page): this path. **Built differs:** written at the bundle ROOT, `audit_steps.yaml` (`app/handlers/export_handlers.py:1753`) (code task candidate C1) |
| `data_analysis_recipes/<recipe>/` (the recipe files) | Purpose (design_t3_export_threading): a reader follows a plot from its data schema through the join steps to the plot spec. The original recipe is always in the export (D-1267; written once, in the reproducibility part when both parts are exported). | P or R | this page lists it as always included. **Built differs:** the code writes no such folder; only `data_analysis_recipes_reproducibility/` (`export_handlers.py:1805`). The purpose is served today by `lineage/lineage_graph.json` and the report diagram. The contract line is stale (documentation fix D1) |
| `audit_log.jsonl`, `audit_log.md` | The audit log and its view (section 8). Always, also with no audit step. | B | built (2026-12-01) |
| `id_log.yaml` | The log of the ids (section 10). | B | built (D-0575, D-0576) |
| `effective_run.yaml` | The verification record (section 10). Identical content in both parts. | B | built |
| `README.txt` | The manifest: timestamp, recipe, app features (written as `ui_label (id)`, D-0497), mode, tiers, contact, every hash and key, the per-file hash table, plot warnings, the log hash, what each file is. | B | built <!-- audit:allow-old-word --> |
| `report.qmd` and the rendered `report.<html|pdf|docx>` | The report (section 11). | P | built |
| `report_RENDER_FAILED.txt` | When Quarto could not render the chosen format; `report.qmd` stays. | P | built |
| `lineage/lineage_graph.json` | The lineage of every plot as a shared-node graph (`lineage_per_plot` maps a plot to its chain). | P | built (`export_handlers.py:2043`). **Decided (D-1273):** the bundle keeps this file now; when a file made from the recipe graph is built, it replaces this file, so the bundle never loses the lineage (task EXPORT-LINEAGE-GRAPH-KEEP) |
| `data_analysis_recipes_reproducibility/<id>.yaml` | The recipe with every audit step baked in as a real step, so it can be run. | R | built per the user guide; layout to change (section 4) |
| `data_reproducibility/` | The data files the analysis read (the files themselves, not hashes). | R | built per the user guide; layout to change (section 4) |
| `EXPORT_NOT_CREATED.txt` | The ONLY file of a refused export: what changed and what to do. | - | built (section 9) |

The size of the zip is watched: above 500 MB the export warns, never blocks (D-1004, D-0972; the limit is a deployment setting).

---

## 4. Original recipe, audit recipe, reproducibility part

**Audit recipe (D-0102, D-0120, D-0324, D-0354 in part, D-0977 in part, D-1268, D-1280; this page, old rule 10; built, in a folder that D-1268 changes):**
- **One file (D-1268).** The audit recipe is ONE file: the recipe with the audit steps written in it, in the final audited part (`final_audited/`, D-0492). There is no second file with the same steps. **Built differs:** today the code writes two files with the same steps, `audit_recipe/<id>_audit.yaml` and `data_analysis_recipes_reproducibility/<id>.yaml` (task EXPORT-REPRODUCIBILITY-TWO-PARTS). D-1268 replaces in part D-0977 (the audit recipe written to its own folder `audit_recipe/`). Not decided by D-1268: the folder names, which part opens at import, and how a bundle in the old layout is read.
- With committed audit steps and an export made in Audit mode, the bundle holds `audit_recipe/<original id>_audit.yaml`: a copy of the session's flat recipe (flattened once when the session was made; the export does not flatten again, D-0977) with each step written as a plain step at the end of the tier of its place, its reason, audit id and day in its own `comment`. The `id` equals the file name; `info` says it is the audit of the original, with the date (`info.audit_of`: `original_recipe` and `original_content`, D-0328, D-0339).
- It is a recipe of format 1 like any other; the key `info.audit_of` is legal only in an audit recipe (D-0354 in part). The keys `audit_steps` and `audit_comment` no longer exist: the audit recipe has one form (D-1280, below).
- It names no data file (W5, D-0967). To run it alone a person writes `<id>_audit.data.yaml` (a copy of the original's example-data file with `recipe_id` changed). **Decided (D-1051; its demo timing is lifted, D-1293; its content may change with the audit-recipe decision of 2026-12-13):** the export writes that listing itself (paths inside the bundle when the data is carried). Not built.
- Running it alone gives the audited tables at every tier and the audited plot tables (tested: `test_audit_recipe_runs_alone`). The plot seeds of the export are written into it.
- The recipe is checked again at export before it is written; a step that fails is named and refused and this part stops with `audit_recipe/ERROR.txt` while the rest of the bundle is complete (D-0784, D-0088; this page, old rule 10; whether the re-check branch is merged: built state not checked).
- The room for the audit suffix in the name budget is in D-1126 (recipe document).
- **Tampering (D-0331):** a hand-edited audit recipe is detected at reopening by the hash of the audit recipe and refused; an instruction not to edit it by hand is written in the file and the documentation (DECIDED, not built).
- **Where the hash travels (D-0333):** an audit record with the hash of the audit recipe is written beside it in every audit bundle and in the run file; the README says in one sentence which file is the audit recipe, which the baseline, and that the record shows the recipe was not changed outside the app. Not built (current limits: no hash of the audit recipe in the run file).

**The explore-only case (D-0187, D-0188, D-0192, D-0190):** the app distinguishes the user who only explored from the user who added audit steps. Explore only: no audit recipe and no audit-steps file are made (an audit-steps file would only say "no modification"); the bundle holds the original tables, plots and records. With audit steps: both modes use the audit recipe and the data, hashed. D-0192 (2026-11-16): the recipe is in the zip for exploration only and, when the user audited, "added anyway" through the audit recipe; the recipe goes to the Reproducibility mode and is removed from the Publication mode; the audit-steps file, separate from the recipe, stays in the Publication mode. The export is always of the dataset the user actually worked with (D-0191). **D-1267 (2026-12-12) replaces in part D-0192:** the export ALWAYS contains the original recipe; when both parts are exported it is written only in the reproducibility part, not twice (it refines D-0389 and D-0490). The recipe is therefore also in a Publication-only export.

**The audit recipe reads as a sentence, not a hash (D-0328, D-0339):** the audit recipe carries, under `info.audit_of`, the original's name and a fingerprint of what the original does; the same plus the byte-exact hash is in the record beside it. The user reads a sentence: "a copy of the original as it was when the audit started; since then the original has not changed / has changed in what it does / has changed only in comments", never a hash. It is not a top-level key. Built state of the sentence: not checked.

**One form of the audit recipe (D-1280, 2026-12-12; replaces D-0332 and D-0329, in part D-0541 and D-0354):** the audit recipe has ONE form, the same in the copy HOME runs and in the exported audit recipe: the audit steps are plain steps at their place, each with the reason in `comment` and the audit id. The two-list form (`audit_steps` beside `steps`, with `audit_comment`) and its checks AU01 to AU04 go away. What the user sees does not change: the right panel still shows the recipe steps and the audit steps apart, per tier, told apart by the audit id. **Built (task AUDIT-ONE-FORM, 2026-12-12):** the checker, the audit copy (`audit_copy.py`, `recipe_tiers.py`) and the recipe spec have the one form; AU01 to AU04 are removed; the export writes the audit copy of HOME as one file (`audit_places.py` `audit_recipe_of`: each step with its audit id `audit_<8 hex>_<k>`, the same ids as HOME shows, and as its `comment` "<reason>; Note at this place: <note>; <day>" (D-1291, D-1312: the note part is left out when the place has no note, the day is the local day of "User verified" (for example 2026-12-13; the full moment stays in `audit_steps.yaml`), and is left out for a step that has none or an invalid moment; the same comment in HOME's copy; nothing reads it back into its parts); the mark "User verified" and the node records stay in `audit_steps.yaml`, and the recipe runs without that file; the comment of the tier links each audit id to its node of `audit_steps.yaml`). **PROVISIONAL (agent choices, not stated by D-1280; questions 198 to 201):** (a) which recipe counts as an audit recipe for the checker (`info.audit_of`); (b) the content of the exported `comment` (decided by D-1291: reason, note, date); (c) the reproducibility part of the export (`bake_place_steps`, written under the ORIGINAL id) carries the same steps WITHOUT audit ids, because a recipe that is not an audit recipe may hold none (ST08) and `info.audit_of` may not equal its own id (I04); this is the bridge until D-1268 (one audited file, task EXPORT-REPRODUCIBILITY-TWO-PARTS) is built; (d) an audit step written before one of the recipe's own steps (only in a hand-made file) runs in the order written and its key keeps the position. The right panel tells the recipe's own steps from the audit steps by the audit id (`audit_tiers.recipe_lines`, `file_audit_lines`).

**"N of M places user verified" (D-0670; the audit steps of this page, section 7):** for a step that carries the mark, README and report say in one plain sentence "N of M places user verified" and which places were not marked (`audit_add.verification_sentences`); a step of the old way carries no mark and no sentence. The audit recipe does NOT carry the mark (it is not a recipe matter).

**Original recipe (baseline) (D-0324, D-0389, D-0490, D-0492, D-1267):** decided to be in the export, with one line saying why ("to redo the analysis the recipe must be uploaded again"). It is always in the export (D-1267); the bundle holds it once, in the session part (D-1315). NOT built: the bundle does not hold the original recipe beside the audit recipe (current limits).

**Session part of every bundle (D-1315, D-1292; replaces the Reproducibility part of D-0013, D-0490, D-0492; old wording in the outdated file):** the bundle holds the session folder as it is, the data files included, and the results beside it (D-1292 layout). No recipe listing in the report (D-1320): the report's audit table gives what, where, why, the number of samples removed (to be checked in code), the plots by name and the date.
- **The fork is gone:** a plot's audit steps are no longer written into a copy of a join's tier 2 (D-0324 replaces it; ADR-097 point 4 is replaced; this page, old rule 8: a step is baked into its own place: the tier 1 or tier 2 of a table, or the own steps of a plot).
- Sensitive data is a documentation matter, not enforced by code: the app cannot know what is sensitive; one non-blocking notice when real data is copied; the user guide recommends anonymising before data reaches the app (ADR-097 point 8; D-0301).

The bundle never replaces what the session zip carries: for that, see the sessions document (D-0981: the session zip carries the recipe and the TSV data files with no tick).

---

## 5. Tables, results, plots

**Which table a plot reads (D-0024, D-0179, D-0343).** T1 feeds T2 feeds T3 feeds the plot; T3 equals T2 when the plot has no tier-3 steps of its own, T2 equals T1 when there are no tier-2 steps. Plots and tables are read through the key-checked orchestrator (`materialize_tier1/2/3`), the same base as HOME; an anchor is never reused by file name (ADR-089).

**Audit steps in tables and plots (this page, old rules 3, 4, 8, 9; D-0005, D-0622).** The audited filters, exclusions and column drops are the user's decision for the publication: they are ALWAYS applied to the exported plot of the plots built from their place and to its `T3_data_<plot>.tsv`, whatever the screen shows, and are recorded. The audited data of a plot is the table the plot reads plus the audit steps at its places, from the audit copy HOME reads (`PlaceAudit`), so the file equals the table of HOME's audited plot. The T1 and T2 files stay the original tables; for an export made in Audit mode the audited table is written beside each original that a step changes (README and report say, one sentence per table, which file is which and which steps made the difference, and say plainly when there is no audited file and why). An export made in Exploration mode keeps the original table files; the plots and `T3_data_<plot>.tsv` are audited in both modes.

**README section "Open the tables in Excel" (D-1285; built, words PROVISIONAL):** the bundle README says that the tables are UTF-8 text with no byte-order mark, that Excel may show Æ, Ø and Å wrongly on a double-click, and how to open one (Data, From Text/CSV, File origin UTF-8, Load) (`export_handlers.EXCEL_UTF8_LINES`; test `app/tests/test_export_t3_every_plot.py`).

**README line "Tiers" (PROVISIONAL words):** it lists T1, T2 when a table has tier-2 steps, and T3 only when a step changes the table of a plot, and says so after the list: "every plot has a T3 file" (D-1269). It is not a list of files.

**Tables no plot reads (D-0457, this page, old rule 7; built, the reading PROVISIONAL).** The export writes the Tier 1 file of every table of the recipe that no plot reads (every source table and every join that no plot targets directly, `tables_no_plot_reads`). Only Tier 1 exists for such a table (the recipe check refuses tier-2 steps there, S07 and J14). It is read like every other table, so the key check applies. README and report say in one line that no plot reads it. A table that cannot be loaded gives `T1_data_ERROR.txt` and an error notice. An audit step never changes these files. Not decided: which tiers of such a table are exported and shown; how the user reaches such a table in HOME's preview.

**Tables as results (D-0485, D-0487, D-0490; DECIDED, not built).** A result entry is a plot or a table. The final table that is the result is exported by name as part of a result, not only as an intermediate step; the file is named from the entry's id, never from its label (the label is written beside it in the README and the report); the place `results/<id>.tsv` is NOT decided; the original result file is not added to the Publication part (reading of the review session, to be confirmed). Not decided: the key that says what the result is.

**Plots.** Every plot is drawn through the app's own path (`VizFactory`, the plot engine the recipe names). Picture metadata is embedded so that provenance survives extraction (ADR-069 rule 3; PNG iTXt, SVG `<metadata>`, PDF XMP; prefix `sparmvet:`): at least the data batch hash, the recipe hash, the git commit, the release, the creation time, the plot id, the app features and the tier keys (`sparmvet:tier1_key`, `sparmvet:tier2_key`, a tier-3 key for a plot with own tier-3 steps; `decision_hash` is retired, D-0345; the names of the fields: built state not checked). **The original and the modified plot:** the user must be able to see both in the export (D-0147: decided; HOME.md names the original Result plot for each really affected plot; built state not stated in the sources). The export collects the **warnings of the pictures it draws** (a missing font, points left out of a curve, any plot warning), whether or not the plot was shown in HOME first, and writes them into its record (README, report or run file) (D-0269; built state not checked).

---

## 6. Keys, hashes and the run file

**`effective_run.yaml` is written in every bundle with identical content** (ADR-097; D-0013, D-0248, D-0208, D-0961). Two bundles of the same analysis can be compared field by field. It holds:

| Field | Meaning |
|---|---|
| `data_analysis_recipe_sha256` | Hash of the recipe file set (the file and every file it includes). |
| `data_batch_hash` and the per-source-file hash table (also in README and report, ADR-069 amendment 2026-05-09) | Hash of the raw source files, combined in sorted order; and each file's own hash. |
| `audit_steps_sha256` | Hash of the audit steps: `audit_pipeline` plus the Reshuffle seed pins (`t3_plot_overrides`) as the session file stores them, one function `utils.table_keys.audit_steps_hash` for save, export and restore (D-1330) (renamed from `t3_audit_steps_sha256` in FLOW-3; an older bundle has the old name and the steps leg of its import is not compared and says so). |
| `engine_fingerprint`, `git_commit`, `release_version`, `containerized`, `image_ref` | The software that produced the bundle. Since W1 the app version, the polars and plotnine versions and the exact git commit are recorded (D-0961). The release numbering is deferred (D-0824). |
| `seeds_per_plot`, `seed_source_per_plot` (audit, recipe, default or mixed), `seeds_per_layer`, `seeds_added_to_recipe` | The seeds really used, where each comes from, and which were written into the reproducibility recipe. |
| `engines` | The engine of each table tier and each plot, the library versions behind each engine, and the theme as applied per plot (D-0248). |
| `contact`, `contact_source` | `info.contact` of the recipe, else the deployment's contact; also one `Contact` line in the README; nothing is invented when neither exists (D-0208). |
| `audit_log` block | The hash of the last record of the log (section 8). |
| `session` block | Session id, audit id, metadata version, the events so far; the import records it in the event `bundle_imported`. |
| `recipe_run` | Which recipe copy the figures ran on (D-0954; named in `current_limits.md`). |

**Which file a table was read from (D-1056, session_register.md W6):** the export names each table's source. A table of a pipeline deployment is named "delivered by the pipeline" with the path it was copied from (`read_from` `app_copy_of_pipeline_data`). D-1056 (option b): the register records for each table the path its data file was LISTED under, also when two tables share one copy because their bytes are identical. **Built differs:** when a pipeline file lists the same file for a table and for the metadata, the register and the export show the metadata's path for that table (`current_limits.md` row 18; the bytes are the same, no result changes) (code task candidate C6, task REGISTER-OWN-LISTED-PATH).

**The engine leg (ADR-097 decision 3, `reproducible_export_design.md` 6b):** it branches on how the instance runs, detected automatically, never asked of the user. Containerised: the image name, the tag and the DIGEST (tags are mutable; the digest is the only real pin). Source install: `git_commit`, the `uv.lock` and the Python version. Release-based pinning is deferred until there is a release process (D-0824). A snapshot of `uv.lock` in the Reproducibility part, and the container as a stronger pin, are plans for later, not decided (`reproducible_export_design.md` 6f). Field names reuse the vocabulary of RO-Crate's Provenance Run Crate profile (W3C PROV aligned, arXiv:2312.07852) where they overlap, with the source cited inline; not a full adoption (ADR-097 decision 3). The steps leg also applies at an ordinary session Restore (a changed step list is a warning there too, ADR-097 decision 3; the sessions document).

**The full provenance set in README and report (ADR-069 rule 2):** `data_batch_hash`, the recipe hash (`manifest_sha256`, now `data_analysis_recipe_sha256`), `git_commit`, `release_version`, `created_at` (the time form of D-0928), the recipe name, the app features (`ui_label (id)`, D-0497), the active tier, `software_versions` (Python, plotnine, polars, SPARMVET), `data_source_paths` (relative paths of every raw file loaded), the audit steps when there are any, the tier keys, and the per-source-file hash table. The names of some fields are older than the code (`persona_id`, `manifest_*`; `decision_hash` retired by D-0345): the field names as built are not checked. <!-- audit:allow-old-word -->

**What each hash answers (hash model 2026-11-12, Eve's decisions (1) to (5), recorded as D-1276, which replaces in part D-0643 and D-0660 for `R`, `D`, `E` and `Rec`; `c` and `A` were not asked on their own and stay not decided; the items marked target are NOT built):** the whole-recipe hashes (`R` recipe file set, `D` data batch, `E` engine) say "is this the same project state" and NEVER decide what to rebuild; the series keys decide what to rebuild. On demand or at export only (target): `c` the content hash of a frame in a fixed order (a plot is really affected; the attrition snapshot is true), `A` the hash of the ordered audit operations with their node (the steps leg), `Rec` the hash of the steps WITH reasons, initials, dates and the event log (tamper evidence), `AR` the hash of the generated audit recipe file. An import verifies each part and `A`, `Rec` and `AR`, each leg match, mismatch or not checked, never blocking. The data hash stays the full content once per session (no stat cache). The legs recorded by the stage 2 spec (section 4): engine, data (with per-file hashes), recipe, audit recipe, steps, record (with reasons and the event log), the series key of every exported node, the format versions, the file hashes and content hashes of the exported frames, `na` and `closed` of every filter step, the seed of every random layer (the recipe's or 0), the plot engine and its version. The event log has the types `created`, `removed`, `reverted`, `ack_warning` in that design (a proposal of its author, not decided; the built log of section 8 has its own closed list).

**Where the hashes appear (`docs/foundations/reproducibility_hash_schema.qmd`):** the recipe hash, the data batch hash and the tier keys are written in full in README.txt, the QMD provenance table and the plot metadata (`sparmvet:tier1_key`, `sparmvet:tier2_key`, and `sparmvet:tier3_key` for a plot that writes tier-3 steps). **To check a bundle without the app:** the recipe hash is the sha256 of the sorted lines `relative path:sha256 of the file` of the entry file and every included file; the data batch hash is the sha256 of the sorted lines `dataset_id:sha256 of the file`; the stage keys are read from the Parquet file metadata (`sparmvet_tier1_key`, `sparmvet_tier2_key`). The schema page keeps the commands.

**The modes are complements (ADR-097 "#45", `reproducible_export_design.md` section 2):** the Publication part never holds the raw data; the Reproducibility part never holds plots or the report; repeats between them are minimised (`effective_run.yaml` is the same in both, which lets two separately exported bundles be proven to correspond). Mode 1 is for the reader of a paper (the audit steps as human prose in Methods); Mode 2 is for someone who needs to reconstruct and verify (the replayable steps). Both can be one zip.

**Keys.** Every stored table has its own key, a series of labelled parts (ADR-089, ADR-101, `rules_data_engine.md` section 1): the tier 1 key, the tier 2 key (parts of the tier 1 key plus the tier-2 steps), and a tier 3 key for a plot with own tier-3 steps; the audit steps of a copy take part as the parts `a1`, `a2`, `a3`. The keys are written in the README, the report, the picture metadata and the stored files. The old four-leg provenance record (recipe, data, engine, T3 steps) is ADR-097 point 3; the attrition table, the exclusion table and a key of every node are TARGET only (ADR-099 point 8, HOME.md; D-0026 decides an attrition count per step and the caption count; D-1276 decides the record hash `Rec` and it is not built; D-0643: what is only proposed, such as a sha256 per file, is "not decided", never built).

**ADR-069 (binding as an ADR; whether rule 1 still holds for both modes was not checked by its own note):** the full provenance set is in every export, with no flag and no opt-out.

---

## 7. Audit steps in the bundle

**`audit_steps.yaml`** (this page; D-0823; names PROVISIONAL): `steps_by_place` (each step: id, `written_at` and its words, `started_from_plot`, the action and its parameters, `reason`, `committed_at`, `plots_built_from_it`, `user_verified`, `verified_at`), `plot_seeds` (the Reshuffle pins, not steps on data), `decisions`, `steps_set_aside`. A step set aside is listed there, counted as set aside in the coverage of its decision, and given the rows measured again (S7, HOME.md section 16). Order: the steps run in the order recorded in the table, the plot, the bundle and the exported recipe, one function (D-0096).

**Coverage of each decision (this page, old rule 11; D-0782 point 5; built 2026-12-01):** for each decision (the nodes that share an id) `decisions` lists the places the decision was tried at, written, not written, `partial`, and the rows before and after at each written place. README and report say it in a sentence; a decision applied at only some places is flagged **PARTIAL DECISION**, because the figures built from the other places still hold the rows removed elsewhere.

**Words (D-0806, D-0651):** the three state words are "Original Recipe", "Audited: Steps applied to Recipe" and "TRIAL: Nothing applied, saved, nor exported."; a filter step reads "rows with no <column> records are removed" or "kept" (D-0811 PROVISIONAL), a whole number without ".0"; one function writes the words for the Filters panel, the audit cards and the export.

**Source lines that are stale (documentation fix D2):** old rules section 7.2 (now this page) rule 3 still names `audited_frame` and rule 4 `plot_content_rules`; `design_t3_export_threading.md` says both are gone (the audit copy reads the table). The old text needs the fix.

**Removed:** the per-plot scope of a step, the `t3_steps.yaml` per-plot list, `FILTERS.txt`, `t3_translation_skipped` of `effective_run.yaml` (older bundles may still hold it; the import still reads it).

---

## 8. The audit log in the bundle

Every bundle holds at its top level `audit_log.jsonl` and `audit_log.md` (D-0478, D-0673: not optional, with or without an audit step; D-0679, D-0681 to D-0689, D-0748, D-0894, D-0928, D-0929; this page, old rule 11; built 2026-12-01).

- **The file:** one history file per session, one record per line, chained by hash, so an edit in the middle is found. It lives in the app folder (`SPARMVET-VIZ_APP/logs/audit_logs/<session id>.audit_log.jsonl`); there is no `locations.logs` (D-0894 replaces D-0685).
- **Records (closed list of events):** the log is opened, a step is added at a place, a step is removed at a place, the session is restored, steps are set aside or come back (D-1019), an export is made. A step only tried has no record. A step record holds who, when, the reason, the place and the "user verified" mark per place (D-0673), and the ids of the removed rows: ALL of them, one list per place, inside the record (D-0687 to D-0689). The step itself also records the rows or columns before and after that the user saw (contract 12). A removal needs no reason and carries a short record (D-0684, D-0817).
- **Who:** the initials typed once per session, not checked; else "not recorded" (D-0677).
- **Times:** local time with the UTC offset, to the second (D-0928).
- **The view `audit_log.md`:** made from the file at each export, never edited: a summary, the steps with their state, the events in order; with no step it opens "NO AUDIT STEP WAS APPLIED in this session ...". It says what the log cannot prove (D-0681).
- **The last hash** of the log is written in the README, the view and `effective_run.yaml`. The bundle's copy ends just before its own `export_made` record, because that record is written after the bundle is complete; README, view and run file say so; the record in the log of the session names the same hash (D-0929).
- **A warning** is shown when a record or the file passes a limit; nothing is cut or blocked. The limits and the words of that size warning, and how many removed ids the human view shows, are not decided (D-0689; a proposal is in the audit-log design study). The log goes with its session; deleting a session deletes its log and the confirmation says so; exports made before keep their copy (D-0683).
- A log that cannot be written never stops a step; one plain warning says so.

---

## 9. What is checked when the export is made, and what refuses it

| Check | Rule | State |
|---|---|---|
| **Key check** (this page, old rule 1; D-0005) | The keys the open view was built on are compared with the keys computed now. If the recipe file set or the data changed on disk, NOTHING is exported: a notice, and a download that holds only `EXPORT_NOT_CREATED.txt` (what changed, what it means, reload with F5, check, export again, both sets of keys). | built |
| **Integrity of the audit steps** (D-0784) | The export checks every step again before it writes the audit recipe; a step that fails stops that part. | `ERROR.txt` built; the re-check branch: built state not checked |
| **Re-base** (D-0088 in part, D-1270) | **No re-base before an audit export (D-1270, 2026-12-12).** Another data file or a changed recipe means a new session (D-0712), and the key check (first row) refuses an export made from changed files; the task S2-3 (re-base before export) is superseded. The part of D-0088 that a broken step blocks the export stands. | decided; nothing to build for the re-base |
| **Session with no usable copy** | A session whose copy of its template cannot be used runs and exports NOTHING: `EXPORT_NOT_CREATED.txt` names the sessions (D-0960, D-1002). | built |
| **A plot that cannot be drawn** | The recipe stays; the report names the plot and the reason (a section "Processing Issues" is in the section list of D-0491). | built state not checked |
| **Report cannot be rendered** | `report_RENDER_FAILED.txt`; the rest of the bundle is complete. The export waits up to 15 minutes for a PDF (2 minutes for HTML and Word). | built |
| **Size** | A warning above 500 MB, never a block (D-1004). | built |

**Dependencies of the report:** Quarto, LaTeX (TinyTeX, for the PDF; D-1091) and a headless Chromium (for the Data Lineage diagram in PDF and Word; D-1106) are shipped in every build; the first two are pinned (D-1109 studies attaching them later). A bare Linux server needs the system libraries of the browser and a font (D-1112, D-1123). Release numbering of the bundle format: a format number for bundles and a release label in each file is the direction, deferred to before the release (D-0824; not built).

---

## 10. Provenance records beside the data

- **Id log (`id_log.yaml`):** in every export, with the completion record (ids added, count, marker, acceptance once per data batch), the three checks of the ids, and the read state of the warning; README and report say whether the warning was read in the app or the log is "automatic, no user"; the export is never refused because a warning was not read (D-0575, D-0576, D-0582, D-0613). Deleting a session deletes its id log; the session zip carries a copy (D-0982, D-0983; the sessions document). The lines added, in the words of the app: "missing in original table" with the recipe maker's sentence (`completion.meaning`).
- **Contact, version, engine, theme:** in `effective_run.yaml` and README (section 6).
- **Per-source-file hashes and keys:** README and report.
- **Metadata provenance:** when a custom metadata file was uploaded, its original file name is recorded in the README and in the report front-matter (this page).
- **The lineage:** `lineage/lineage_graph.json` and the Data Lineage diagram in the report (shapes: cylinder source, rounded rectangle wrangling, rhombus join, rectangle plot; a shared dataset appears once, with an arrow to each plot that uses it).

---

## 11. The report (`report.qmd`)

The report is written from one source with the recipe and the audit steps, with different purposes: the steps for the user are short; the recipe with audit steps is for a computer (D-0193). Wording of the bundle texts is the builder's and PROVISIONAL until they are rewritten with the export of an audit (D-0330).

**Front-matter:** title "SPARMVET Audit Report", date, recipe id, `data_analysis_recipe_sha256`, `audit_steps_sha256` (this page; the older sample is stale in its names). Quarto is the only render engine; the format selector drives `quarto render --to html|pdf|docx`.

**Built (the template):** Study Context, Data Summary, Methods (written from the ACTIVE audit steps: filter, exclusion, column drop, random seed), Figures, Appendix "Decisions Considered and Discarded" (only when a deactivated step exists, which no control sets today), Raw audit steps. The section "Audit steps" is one table: Step, Written at, Action, Details, Justification, Plots built from it; it is present when an audit step or a seed pin exists. A node with `primary_key_warning` is marked "[Primary key affected]" in the Methods text. The sections of the built report are listed by D-0491 as Overview, Dataset to Plot Mapping, Provenance, About the data, Methods, Data files, Audit Trail, Processing Issues, Data Lineage and the seeds; the Data Lineage diagram is cut into parts by an estimated height (PROVISIONAL, D-1117). The report lists the warnings of the recipe (D-0079, decided; built state not checked).

**Decided, NOT built (D-0484, D-0491):** two level-1 parts, `# Results` first, then `# Technical`. Under Results one `##` per group (its `ui_label`), under it one `###` for each result: a plot (its picture) or a table result (its `###` shows the name or id of its file, with the link where the format allows; the table is not embedded). Under Technical the present sections stay `##`. The plot `ui_title` is removed; a plot with no `labs` title is a recipe matter. Not decided: an intro line under Results; a group with no result; the five places that show a plot's id instead of its label; the audit trail grouped or flat. The report names a plot and a group with the `ui_label` the user saw in HOME (D-0409).

**Formats:** HTML (default), PDF, DOCX, rendered by Quarto. The PDF form uses the layout filter `report_pdf_layout.lua` written beside the report (long hashes wrap inside the page; the text is unchanged).

---

## 12. Where the bundle goes

The browser download stays. When an export is complete (the results bundle and the session zip) the same file is also written on the server in `SPARMVET-VIZ_APP/exports` inside the user data folder; there is no setting of its own (D-1095, D-1100; confirmed 2026-12-07; built, `docs/deployment/container.qmd`). The Export panel is bound to the loaded recipe and session (D-0288, D-0289).

---

## 13. Importing a bundle

**What the import is (ADR-097 decisions 6 and 7; D-0013, D-0030, D-0435, D-1053; `bundle_importer.py` header, built).**
- Import is its own function, on only by the configuration and for an authorised person (D-0030; the gating flag: built state not checked). It is file-based: it never injects bundle content into a live object.
- **An imported bundle becomes its OWN SESSION** of the template it was made from (same id), made the way an upload makes one: the session folder holds the bundle's recipe as its flat copy and the bundle's data files as its own copies (source "bundle", event `bundle_imported`). Nothing is written into the templates folder and no other folder is made. The data is copied into the session folder like an upload (D-1053; session_register.md states it built 2026-12-06; `current_limits.md` row 74 is the older, stale line).
- The same bundle imported twice, or into the app that exported it with no audit step, finds the session that holds that recipe copy and those files: none is made, and the message says "This bundle is already a session here ... Find it in the Session Management panel."
- A zip without a session folder is refused in plain words (D-1315; every export holds one, D-1321 builds it temporarily when no session was saved).

**Refusals (the import stops):** not a bundle; the recipe is invalid (the same validation as HOME's gate: a recipe made by another version, an unknown key or action, a name over the path budget (the importer calls the name check), blocks the import with the reason and the replacement; HOME.md "Import"); old plot component names: the app converts nothing, tells the bundle was made by another version, gives the two ways (use the updated recipe and reproduce the audit filters in the app, or use the old app version named in the export) and where to find the contact (D-0207); a bundle made with another app, polars or plotnine version, as for a session zip (D-0961, W8; the commit is never compared); a zip over 500 MB or 2 GB unpacked (D-0972, D-0973; deployment settings `session_import.max_zip_mb`, `max_unpacked_mb`; key names PROVISIONAL).

**Verification only informs (D-0013, ADR-097 decision 7, D-1272).** No acknowledgment is asked (D-1272, 2026-12-12; it replaces in part D-1271, the acknowledgment class of 2026-11-13): the imported recipe and data are recalculated in the bundle's own session, so an acknowledgment adds nothing the import does not show; the import goes on, as built. Each leg is reported `match`, `mismatch` or `not_checked`:

| Leg | Meaning |
|---|---|
| **data** | Always checkable: the files carried in `data_reproducibility/` are hashed and compared with the hash the bundle recorded; a file the recipe does not name is listed, not hashed; a dataset the recipe names and the bundle lacks is listed as missing. |
| **engine** | This machine's installed versions and commit against what the bundle recorded. |
| **recipe** | Checked only when the template of the same name is in this app: flattened the way the session's copy was (comments, layout of includes and the id do not count) and compared with the copy the figures ran on; else `not_checked`, never a false mismatch. |
| **t3_steps** (the audit steps) | Recorded for a field-by-field comparison with another `effective_run.yaml`; not re-derivable from one bundle. A bundle with the old name `t3_audit_steps_sha256` is not compared, and the leg says so. The refusal of D-1296 (a hash that does not match, or none) is built for a session file at Restore and for a session zip; it is NOT built for a bundle, which does not carry the hashed content (the stored list and the seed pins), only the records of `audit_steps.yaml`. The files of an export are not to be edited by hand (README and the user book say so). |

The mark of the user after import: "Imported as a session of '<template>': see Session Management"; open it with Restore, or choose the template and Continue. If the app has no template of that name, the session still runs on its own copy.

---

## 14. Where it lives (as the sources state it)

| Component | Place |
|---|---|
| Export UI and bundle builder | `app/handlers/export_handlers.py` (`system_tools_ui`, `export_bundle_download`) |
| Import and the verification legs | `app/modules/bundle_importer.py` |
| The audit steps and the audit copy | `app/modules/audit_places.py`, `audit_view.py`, `audit_add.py` |
| The audit log | `app/modules/audit_log.py`, `audit_log_use.py` |
| The report template | `app/assets/report_template.qmd` (the layout filter: `app/modules/report_pdf_layout.py`) |
| The lineage diagrams | `app/modules/lineage_diagrams.py` |
| Session size and zip limits | `app/modules/session_manager.py`, `session_growth.py` |
| Tests named by the sources | `test_export_provenance.py`, `test_export_view_consistency.py`, `test_export_download.py`, `test_export_unread_tables.py`, `test_audit_places_export.py`, `test_export_audited_tables.py`, `test_audit_log.py`, `test_export_audit_coverage.py`, `test_bundle_importer.py`, `test_zip_limits.py` |

---

**Deferred, not decided (old spec section 7, this page):** per-plot height and width control before bundling (EXPORT-4; D-0294 keeps plot width and height as format fields), the TubeMap picture in the report (EXPORT-TUBEMAP), selective per-tier tick boxes (EXPORT-2, explicitly not built: the content follows the state), a choice of plots to export (removed, D-0292), a server-side write to the user's own place (done differently: section 12), and a configurable content of the export per app features file (deferred pending funding or new use cases). A progress line during the 60 to 85 seconds the build takes is a task (EXPORT-PROGRESS).

---

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- export_bundle_label (text, sanitized — label is "Bundle label / name", (rules line 216): `export_bundle_label`, `re.sub(r"[^A-Za-z0-9_-]", "_", raw)[:40]`
- plot_format selector: PNG / SVG / PDF (rules line 217): `plot_format`
- No scope toggle (as built) (rules line 218): `:1091`, `app/tests/test_export_all_plots_and_defaults.py:80,110`, `export_handlers.py:744`
- Key check (rules line 224): `_data_analysis_recipe_keys`
- Data source (rules line 225): `DataOrchestrator.materialize_tier1/2/3`
- Build rule T3 > T2 > T1 (rules line 226): `export_handlers.audited_frame`
- The export is the Result plus the audited steps; exploration is never (rules line 227): `export_handlers.plot_content_rules(audited_rows, audited_drops)`
- Tests (rules line 231): `app/tests/test_export_provenance.py`
- Tables that no plot reads (D-0457; built, the reading is PROVISIONAL) (rules line 232): `DataOrchestrator.materialize_tier1`, `export_handlers.tables_no_plot_reads`
- Audit steps, at any tier (built for the demo, 2026-11-24, PROVISIONAL) (rules line 234): `_audited_t3_lf`, `app/tests/test_audit_places_export.py`, `audit_places.bake_place_steps`, `audit_view.PlaceAudit`, `test_audit_places_browser.py`, `written_at_words`
- 9. Audited table files of an export made in Audit mode (owner, 2026-11 (rules line 236): `<table>/T2_data_audited.tsv`, `AuditRun.audited_frames`
- 10. No independent run of the audit recipe (D-1311, 2026-12-13: the export is applied again by import into the app, on the same or another computer; no headless or automatic rerun of an audit; D-0622 second sentence dropped in part). Code pointers of the old rule still in place until the export-as-session slices: `app/tests/test_audit_recipe_runs_alone.py`, `flat_recipe.recipe_text`. Old wording: `.claude/outdated/design/export_specification_rule10_2026-12-13.md`
- 11. The audit log and the coverage of each decision (AUDIT-LOG-DESIGN- (rules line 240): `coverage_sentences`
- Scope (as built) (rules line 242): `:1091`, `export_handlers.py:744`
- data/<ds>_T1.tsv | T1 (Assembled) — always. As built the file is <ds>/ (rules line 251): `<ds>/T1_data.tsv`
- data/<ds>_T2.tsv | T2 (Analysis-ready) — only when the join has tier2 (rules line 252): `data/<ds>_T2.tsv`
- <ds>/T3_data_<plot>.tsv | Audited data of a plot (T3): stored T2 (T1 w (rules line 253): `<ds>/T3_data_<plot>.tsv`
- The earlier "Active plot" scope option (§7.2) is not built: there is n (rules line 301): `export_handlers.py:744`
- generate_methods_text renders nodes with primary_key_warning: true wit (rules line 745): `generate_methods_text`

## Open for Eve

Nothing is open on this page (2026-12-12). The six items that stood here (original recipe, one file or two, T3 file of every plot, re-base, acknowledgment at import, lineage file) were answered by Eve on 2026-12-12 and are written as rules above (D-1267 to D-1273).

### Settled by Eve, 2026-12-12 (FOR_EVE items 164 to 169)

| Earlier item | Decided | Where it is written above |
|---|---|---|
| 164 The original recipe in a Publication-only export | D-1267: the export always contains the original recipe; with both parts it is written once, in the reproducibility part. Replaces in part D-0192; refines D-0389 and D-0490. | section 3 (recipe folder row), section 4 (explore-only case, original recipe) |
| 165 One file or two for the audit recipe | D-1268: one file, in `final_audited/`. Refines D-0492; replaces in part D-0977. Folder names, which part opens at import and the reading of an old-layout bundle are NOT decided by it (task EXPORT-REPRODUCIBILITY-TWO-PARTS). | section 4 |
| 166 `T3_data_<plot>.tsv` for every plot | D-1269: a file for every plot. Refines D-0343 and D-0485; replaces in part the old rule "audited plots only". | section 3 (T3 row), section 5 |
| 167 Re-base before an audit export | D-1270: no re-base; other data or a changed recipe is a new session (D-0712) and the key check refuses an export from changed files. Task S2-3 is superseded. | section 9 |
| 168 Acknowledgment at import | D-1272: an import verification only informs; no acknowledgment. D-1271 (2026-11-13, recorded late) is replaced in part by it. | section 13 |
| 169 `lineage/lineage_graph.json` | D-1273: kept in the bundle now; replaced by a file made from the recipe graph when that is built. | section 3 (lineage row) |

### Other settled points (text to fix)

| Earlier item | What settles it |
|---|---|
| One tick or two | D-1315 (DECIDED 2026-12-13): no tick; one bundle always whole (replaces D-0298, which replaced in part D-0295 and D-0013: two ticks, Publication and Reproducibility, old wording in the outdated file). The user guide, `current_limits.md` row 45, `spaces/HOME.md` line 59 and contract rule 10 describe one tick; the code has one tick too: a code gap, Built differs C7. The audit recipe needs no tick (this page, old rule 10, D-0192). |
| Data of an imported bundle | D-1053 (decided); session_register.md and the importer header say built 2026-12-06. `current_limits.md` row 74 is the stale line: documentation fix D4. |
| Words "mode 1 and mode 2" for moving sessions (D-0742) | D-0981 made the session zip its own artefact with no tick: a wording fix in the sessions document. |

---

## Where the built code differs from this design

Code task candidates (the design is written above as the rule; the code file:line is the reviewer's or read by the builder):

| No. | Difference | Where |
|---|---|---|
| C1 | `audit_steps.yaml` is written at the bundle root, the design (this page) says `data_analysis_recipes/audit_steps.yaml` | `app/handlers/export_handlers.py:1753` |
| C3 | The original recipe (always, D-1267), the Reproducibility layout of D-0492 (`original/` and `final_audited/` with one audit recipe, D-1268), the hash of the audit recipe in the run file (D-0333), the explanatory line (D-0389) are not built | section 4 of this page (the audit recipe, "Not built"); `current_limits.md` export rows |
| C4 | The two-list form of the audit recipe is replaced by one form (D-1280): built 2026-12-12; the choices D-1280 leaves open are PROVISIONAL (questions 198 to 202) | task AUDIT-ONE-FORM (built); HOME.md sections 8, 11, 13 |
| C5 | The report structure `# Results` / `# Technical` (D-0491), tables as results exported by name (D-0485, D-0490), the `<id>_audit.data.yaml` listing (D-1051) | `app/assets/report_template.qmd`; contract; current limits |
| C6 | The register and the export show the metadata's path for a table that shares its file (D-1056) | `current_limits.md` row 18 |
| C7 | One tick, not two: the design has two ticks (Publication and Reproducibility, D-0298); the code has one tick, "Also include a reproducibility/reimport bundle". The user guide, `current_limits.md` row 45 and `HOME.md` line 59 describe the one tick, so they are right for the code (task EXPORT-TWO-TICKS-D0298) | `app/handlers/export_handlers.py:803`; D-0298 |
| C8 | The audit recipe is written twice (`audit_recipe/` and `data_analysis_recipes_reproducibility/`); D-1268 wants one file in `final_audited/` | `export_handlers.py:1805`; task EXPORT-REPRODUCIBILITY-TWO-PARTS |
| C9 | BUILT (EXPORT-T3-FILE-EVERY-PLOT): `T3_data_<plot>.tsv` for every plot (D-1269); test `app/tests/test_export_t3_every_plot.py` | done |
| C10 | BUILT 2026-12-13 (field names PROVISIONAL): the result of the four import checks is recorded in the field `legs` of the `bundle_imported` event of the session, beside the toast and the report (D-0435 point 1). Only when the bundle names the session it came from | `app/modules/bundle_importer.py` (`_legs_record`); `session_register.md` section on the bundle as a session |
| C11 | The bundle's lineage file stays as built (D-1273); the file made from the recipe graph is not built | task EXPORT-LINEAGE-GRAPH-KEEP (waits for P3) |

Documentation fixes (not code): D1 this page table lists a recipe folder the code does not write; D2 this page, old rules 3 and 4 name `audited_frame` and `plot_content_rules`, which are gone; D4 `current_limits.md` row 74 (already refreshed by commit 341ce4a5); the T3 rule "audited plots only" (fixed by D-1269).

---

## Sources consolidated

Checklists, one row for each export element of each source: `.claude/design/consolidation/export/`.

`export_specification.md` (old), `design_t3_export_threading.md`, `ui_implementation_contract.md` (old sections 7.2, 7.3, 12f, 12g.11; now this page and `spaces/HOME.md`), `rules_app_structure.md` (section 8 Export Bundle), `rules_verification_testing.md` (section 9), `home_audit_what_is_true_now.md` (export and audit log parts), `spaces/HOME.md` (the Export, import, sessions part), `current_limits.md` (Export rows), `architecture_decisions.md` (ADR-047, ADR-069, ADR-089, ADR-097, ADR-099 point 8), `home_stage2_mechanism_spec.md` (section 4), `home_evidence/home_hash_model_2026-11-12.md`, `reproducible_export_design.md`, `docs/foundations/reproducibility_hash_schema.qmd` (stays as user documentation), `docs/user_guide/understanding_your_export.qmd` (stays as user documentation; it must follow this page).

Ledger lines used (in the order they appear): D-0004, D-0005, D-0013, D-0018, D-0024, D-0026, D-0030, D-0056, D-0079, D-0083, D-0088, D-0096, D-0102, D-0120, D-0147, D-0148, D-0179, D-0187, D-0188, D-0189, D-0192, D-0193, D-0207, D-0208, D-0248, D-0269, D-0288 to D-0301, D-0315, D-0324, D-0327, D-0328, D-0330, D-0331, D-0332 (replaced by D-1280), D-0333, D-0339, D-0343, D-0345, D-0354, D-0363, D-0389, D-0409, D-0435, D-0457, D-0478, D-0484, D-0485, D-0487, D-0490, D-0491, D-0492, D-0497, D-0544, D-0575, D-0576, D-0582, D-0613, D-0619, D-0622, D-0643, D-0651, D-0673, D-0677, D-0679, D-0681 to D-0689, D-0742, D-0746, D-0782, D-0784, D-0806, D-0811, D-0817, D-0823, D-0824, D-0837, D-0894, D-0928, D-0929, D-0960, D-0961, D-0967, D-0972, D-0973, D-0977, D-0981, D-0982, D-0983, D-1002, D-1004, D-1019, D-1051, D-1053, D-1091, D-1095, D-1100, D-1106, D-1109, D-1112, D-1117, D-1123, D-1126, D-1267 to D-1273, D-1280.
