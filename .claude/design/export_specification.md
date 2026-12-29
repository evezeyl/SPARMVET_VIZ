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
3. The same data and the same recipe give the same bundle content: random layers are seeded; every seed that is used is recorded in `effective_run.yaml` (`seeds_per_plot`, `seeds_per_layer`) and a Reshuffle pin in the saves of the session part, never written into a recipe (D-0056, D-1330, ADR-090, ADR-108).
4. Nothing changes a result silently. A change of recipe or data since the view was built, audit steps in the view that differ from the newest save of the session, audit steps that cannot run in their recorded order, or a session part that cannot be built stops the export with a plain note; the export never carries on in silence (section 9).
5. The software informs; the user decides (D-0544). Where a bundle holds raw data, the user is told before the export (section 2, D-0301).
6. Any new view of the data needs the same source in the bundle, and the keys and hashes it used must be recorded in it (`rules_verification_testing.md` section 9).

| Word | Meaning |
|---|---|
| **Bundle** | The zip the Export panel makes: `YYYYMMDD_HHMMSS_<label>_results.zip`. |
| **Results** | What lets a reader check the result: plots, tables, steps, report, records, beside the session part (D-1315: there is no Publication tick any more). |
| **Session part** | `session/<session id>/` of the bundle: the session as the app keeps it, byte for byte (the register, the copy of the original recipe, the data copies, every save of the audit steps) and the copies of the audit log and the id log (D-1292, D-1315). It replaces the Reproducibility part. |
| **Original recipe** | The recipe as the session's copy of the template holds it, with no audit step (the baseline). |
| **Audit recipe** | The recipe HOME builds IN MEMORY: the session's flat recipe copy plus the audit steps as plain steps at their place, each with the reason in its comment (D-0102, D-0977, D-1280). It is never written as a file or exported (D-1292, D-1311; ES-6); the name budget still counts `<id>_audit` for it. |
| **Audit log** | The history of the session (steps added and removed, the export): `audit_log.jsonl` and its view `audit_log.md`. |
| **Id log** | The record of the completion and the checks of the ids: `id_log.yaml`. |
| **`effective_run.yaml`** | The verification record: hashes, versions, seeds, engines, contact. |
| **Session zip** | A session as a folder, exported and imported by the Session panel. Not a bundle: see the sessions document. |

---

## 2. What the user chooses

| Choice | Rule | State |
|---|---|---|
| Scope | **None.** An export always holds ALL plots of the loaded recipe. The old 3-way scope (all / group / plot) is removed (D-0292, D-0290 moot). | built |
| Parts | **No tick (D-1315, replaces D-0298).** One Export button; every bundle holds the results and the whole session (the session folder, data included) and can be reimported. A separate selection export (D-1316) is not reimportable and its audited files would be named `_audited`; **it is NOT built.** Old two-tick wording: `git show 1582817ac:.claude/outdated/design/export_specification_tick_and_reproducibility_part_2026-12-13.md`. | built (ES-2: one button, no tick box; test `app/tests/test_session_part_writer.py`); D-1316 not built |
| Formats | Plot format PNG, SVG or PDF; default SVG (was PNG). Report format HTML, PDF or DOCX; default HTML. Quality and plot width and height stay (D-0294). | built (the defaults: built state not checked) |
| Label | The bundle label is not remembered; it starts fresh on every load of a recipe (D-0296). It is sanitised to letters, digits, `_` and `-`, at most 40 characters (this page). | built |
| Raw-data warning | One short line: "The raw data files go into the zip. Check that they may be shared." The user decides; no confirmation box (D-0301; wording PROVISIONAL). Shown always, beside the bundle export button, because every bundle holds the raw data (D-1315). | built (`export_handlers.py`, `raw_data_warning`; PROVISIONAL words and place) |
| Filter reminder | Under the Filters buttons in Exploration and in the Export panel: "Exploration: filters change this table only, never a plot. Nothing here is exported." | built (this page, old rule 4) |
| Other fields (kept per recipe and session while the app runs, never written to disk, back to defaults for new data, kept across Home to Blueprint and back) | D-0288, D-0289, D-0291, D-0296, D-0299, D-0300: these are the screen, see the HOME document. | pointer only |

The Export panel is gated by `export_enabled` only (`rules_app_features_flags.md`). The audit requires the export flag (D-0018).

---

## 3. What a bundle holds

Paths are as the sources state them (this page, the user guide `understanding_your_export.qmd`, `rules_app_structure.md` section 8). "Part" says where a file belongs: **P** Publication, **R** Reproducibility, **B** both (always in the bundle).

| Path | Holds | Part | State |
|---|---|---|---|
| `plots/<plot_id>.<fmt>` | One picture per plot, drawn from the table the plot reads: the place its `from:` names (section 5). The format follows the user's choice. | P | built |
| `plots/<plot_id>_notes.txt` | Beside each picture, also of a figure that was refused (D-2027): the recipe and version, the picture or why it was not drawn, the caption and remarks of the recipe and the app's own remarks, the audit steps that change the figure with their reason and what they removed, the drawing warnings and the random seeds. A first line says it holds the reasons of audit steps and to check before sharing (D-1964), only when such a step reaches the figure. Plain text, so nothing in it runs. One list of remarks (`app/modules/figure_notes.py`) serves HOME, the report and this file; the report shows the caption and remarks under the figure. Words PROVISIONAL (D-1948). | P | built |
| Lines under a figure (HOME, report, notes file) | The audit steps that change the figure and the entities they removed or left with fewer rows (`figure_audit_line`), the rows not drawn with their cause (D-1965) and the warnings of the drawing, among them a colour scale of numbers whose range differs from the original. A count that cannot be made says why. HOME builds them with the picture, so a line never outlives its figure. Words PROVISIONAL. | P | built |
| `<table>/T1.tsv` | Tier 1 of every table of the recipe, also tables no plot reads (section 5). No `_data` in any file name (D-1516, answer 265). | P | built in slice S6 (from: change) |
| `<table>/T2_<id>.tsv`, `<table>/T3_<id>.tsv` | One file per NAMED T2 and NAMED T3 that has steps; a named place with no steps has no file (it equals the place it reads, and the README and report say which). No per-plot T3 file any more: a plot reads a place and the README and the report give the file of that place. | P | built in slice S6 |
| `<table>/T1_audited.tsv`, `T2_<id>_audited.tsv`, `T3_<id>_audited.tsv`, `PS_<id>_audited.tsv` | The audited table beside the original, for every place an audit step changes or reaches, ALWAYS, whatever the view the export is made from (D-1622, 280.5; it replaces in part D-0619, D-0622). `PS_<id>` is the node "steps for this plot" (D-1612): it has no original, only the audited file, and the README and report say which place it comes from. A trial never reaches the export. | P | built in slice S6 |
| `<table>/T1_ERROR.txt`, `T2_<id>_ERROR.txt`, `T3_<id>_ERROR.txt` (and `_audited_ERROR.txt`) | A table that cannot be built: its reason; the rest is made. | P | built in slice S6 |
| `audit_recipe/`, `data_analysis_recipes_reproducibility/`, `data_reproducibility/` | Removed: no audited recipe file and no baked recipe are written (D-1311, D-1292), the bundle has no tick (D-1315). Old wording: `git show 1582817ac:.claude/outdated/design/session_identity_and_export_rows_2026-12-13.md`. | - | removed (ES-2 stopped writing them, ES-6 removed the code; test `app/tests/test_no_writer_of_removed_export_folders.py`) |
| `session/<session id>/` | The session part: the session folder byte for byte (the register, the copy of the original recipe, the data copies, every save of the audit steps) and, beside them, the copies of the id log and the audit log (D-1292, D-1315, D-1318). Built at export in a temporary place when no session was saved (D-1321). | S (session part) | built (ES-2; `app/modules/session_part.py`) |
| `data_analysis_recipes/audit_steps.yaml` | The steps by place, the decisions and their coverage, the seed pins (section 7). | P | name since D-0823 (before: `t3_steps.yaml`). Design (this page): this path. **Built differs:** written at the bundle ROOT, `audit_steps.yaml` (`app/handlers/export_handlers.py:1753`) (code task candidate C1) |
| `data_analysis_recipes/<recipe>/` (the recipe files) | Purpose (design_t3_export_threading): a reader follows a plot from its data schema through the join steps to the plot spec. The original recipe is always in the export (D-1267): since ES-2 it is the copy in the session part, `session/<session id>/`. | S | **Built differs:** the code writes no `data_analysis_recipes/<recipe>/` folder. The lineage is served by `lineage/lineage_graph.json` and the report diagram |
| `<recipe id>_guide.md` | The guide of the recipe as its author wrote it, byte for byte, at the bundle root beside `audit_steps.yaml`; no line is added (D-1634, D-1639, D-1660). It is the guide HOME shows, with the same notices, which are in `README.txt` and in the report. A recipe with no guide: no file, and `README.txt` and the report say so. The session part holds the session's own copy too | B | built (2026-12-20, `app/modules/recipe_guide_view.py`; `app/tests/test_recipe_guide_export.py`) |
| `audit_log.jsonl`, `audit_log.md` | The audit log and its view (section 8). Always, also with no audit step. | B | built (2026-12-01) |
| `id_log.yaml` | The log of the ids (section 10). | B | built (D-0575, D-0576) |
| `effective_run.yaml` | The verification record (section 10). Identical content in both parts. | B | built |
| `README.txt` | The manifest: timestamp, recipe, app features (written as `ui_label (id)`, D-0497), mode, tiers, contact, every hash and key, the per-file hash table, plot warnings, the log hash, what each file is. A text of several lines (a reason) is written on one line, so that it cannot look like another line of the file; `audit_steps.yaml` keeps a reason as typed. | B | built <!-- audit:allow-old-word --> |
| `report.qmd` and the rendered `report.<html|pdf|docx>` | The report (section 11). | P | built |
| `report_RENDER_FAILED.txt` | When Quarto could not render the chosen format; `report.qmd` stays. | P | built |
| `lineage/lineage_graph.json` | The lineage of every plot as a shared-node graph (`lineage_per_plot` maps a plot to its chain). | P | built (`export_handlers.py`, nodes and edges from `app/modules/export_lineage.py`: every place of the recipe is a node, also one that no plot reads, and the edges are the edges of the recipe graph, so a named place has its parents and children; test `app/tests/test_export_lineage_graph.py`). **Decided (D-1273):** the bundle keeps this file now; when a file made from the recipe graph is built, it replaces this file, so the bundle never loses the lineage (task EXPORT-LINEAGE-GRAPH-KEEP) |
| `EXPORT_NOT_CREATED.txt` | The ONLY file of a refused export: what changed and what to do. A fault of the recipe or its data has its own plain line (not "unexpected"); a failing audit step that an earlier step made fail names that step. | - | built (section 9); the two lines: `task/from-export-fix`, commits 28d0241a3 and f2d86b3de (`export_fault.py`, `audit_run.py`) |

The size of the zip is watched: above 500 MB the export warns, never blocks (D-1004, D-0972; the limit is a deployment setting).

---

## 4. Original recipe, audit steps, session part

**The audit recipe is not exported (D-1292, D-1311, ADR-108; built ES-2 to ES-6).** Old section (the audit recipe file, the baked reproducibility recipe, the hash of the audit recipe, the re-check with `audit_recipe/ERROR.txt`): `git show 1582817ac:.claude/outdated/design/export_specification_audit_recipe_file_2026-12-14.md`.
- The bundle holds no `audit_recipe/`, no `data_analysis_recipes_reproducibility/` and no `data_reproducibility/`; no code writes them (test `app/tests/test_no_writer_of_removed_export_folders.py`). The import refuses a zip of the older layout in one plain line (D-1298).
- What was done is listed for a reader in `audit_steps.yaml` (`steps_by_place`), the README and the report, and held for the app in the saves of the session part. HOME builds the audited tables and plots in memory from the copy of the original recipe plus the saves, and an import applies the same steps again (D-1311; the audit recipe does not run alone).
- A recipe that holds audit steps or `info.audit_of` exists only inside a session; the recipes folder and BLUEPRINT refuse it (check AU05) and the import refuses a session whose recipe copy holds one (D-1290).
- **Tampering (D-0331, D-1296, D-1324):** a save whose audit steps do not match their checksum, or that has none, is refused at Restore and at import; so is an export file that no longer matches its fingerprint in `effective_run.yaml`. The checksum shows a change by hand; it cannot stop someone who recomputes it (C13). The README and the user guide say not to edit the files by hand.

**The explore-only case (D-0187, D-0188, D-0192, D-0190; changed by D-1292, D-1315):** the app distinguishes the user who only explored from the user who added audit steps. Explore only: no audit-steps file is made (it would only say "no modification"); the bundle holds the original tables, plots and records and the session part, with no audit step in it. With audit steps: `audit_steps.yaml` lists them and the session part holds their saves. The export is always of the dataset the user actually worked with (D-0191). The original recipe is always in the export, in the session part (D-1267, D-1315).


**One form of the audit recipe (D-1280, 2026-12-12; replaces D-0332 and D-0329, in part D-0541 and D-0354):** the audit recipe has ONE form: the audit steps are plain steps at their place, each with the reason in `comment` and the audit id. The two-list form (`audit_steps` beside `steps`, with `audit_comment`) and its checks AU01 to AU04 are gone (built, task AUDIT-ONE-FORM, 2026-12-12: the checker, `audit_copy.py`, `recipe_tiers.py` and the recipe spec). This form lives in the copy HOME builds in memory (`audit_places.audit_copy_for`: each step with its audit id `audit_<8 hex>_<k>`, as its `comment` "<reason>; Note at this place: <note>; <day>", D-1291, D-1312: the note part is left out when the place has no note, the day is the local day of "User verified" and is left out for a step with none); no export writes it as a file (ES-6). The mark "User verified" and the node records stay in `audit_steps.yaml` and the saves; HOME runs without that file. What the user sees does not change: the right panel shows the recipe steps and the audit steps apart, per tier, told apart by the audit id (`audit_tiers.recipe_lines`, `file_audit_lines`). **PROVISIONAL:** (a) which recipe counts as an audit recipe for the checker (`info.audit_of`, questions 198 to 201); (d) an audit step written before one of the recipe's own steps (only in a hand-made file) runs in the order written and its key keeps the position.

**"N of M places user verified" (D-0670; section 7):** for a step that carries the mark, README and report say in one plain sentence "N of M places user verified" and which places were not marked (`audit_add.verification_sentences`); a step of the old way carries no mark and no sentence.

**Original recipe (baseline) (D-1292, D-0389, D-0490, D-0492, D-1267, D-1315):** it is always in the export, once, in the session part: the copy the session works on, unchanged, with no audit step (built, ES-2). The README says so in the paragraph "The session (session/<session id>/)".

**Session part of every bundle (D-1315, D-1292, D-1317, D-1321; built ES-2; replaces the Reproducibility part of D-0013, D-0490, D-0492):** `session/<session id>/` holds the session folder byte for byte, the data files included, and the copies of the audit log and the id log, written by ONE writer shared with the session zip of the Session panel (`app/modules/session_part.py`, `SessionManager.write_session_part`). When no session was saved, or it holds no save while the view has audit steps, the export builds the session in a temporary place at export time and removes it afterwards (`build_temporary_session`, D-1321); the README says "built at export". The export is refused when the newest save differs from the steps the view shows (`steps_check`, C4) and when the session part cannot be built. No recipe listing in the report (D-1320): the audit table gives, per step, what, where, why, the rows removed, the samples removed (from the audit log; after a metadata update the earlier samples count with a note), the plots by name and the date (D-1335; `app/modules/audit_steps_table.py`).
- **The fork is gone:** a plot's audit steps are no longer written into a copy of a join's tier 2 (D-0324 replaces it; ADR-097 point 4 is replaced; this page, old rule 8: a step is baked into its own place: the tier 1 or tier 2 of a table, or the own steps of a plot).
- Sensitive data is a documentation matter, not enforced by code: the app cannot know what is sensitive; one non-blocking notice when real data is copied; the user guide recommends anonymising before data reaches the app (ADR-097 point 8; D-0301).

The bundle never replaces what the session zip carries: for that, see the sessions document (D-0981: the session zip carries the recipe and the TSV data files with no tick).

---

## 5. Tables, results, plots

**Which table a plot reads (D-0024, D-0179, D-0343).** A plot reads one place with `from:`: the T1 of a table, a named T2 (made from a T1 or another place) or a named T3 (made from a named T2); a place with no steps equals the place before it. A plot holds no steps. Plots and tables are read through the key-checked orchestrator (`materialize_tier1/2/3`, `materialize_plot_table`), the same base as HOME; an anchor is never reused by file name (ADR-089).

**Audit steps in tables and plots (this page, old rules 3, 4, 8, 9; D-0005, D-0622).** The audited filters, exclusions and column drops are the user's decision for the publication: they are ALWAYS applied to the exported plot of the plots built from their place, whatever the screen shows, and are recorded. The audited table of a plot is the table of the place it reads plus the audit steps, from the audit copy HOME reads (`PlaceAudit`), so the file equals the table of HOME's audited plot. The files of a place are the original (`<table>/T1.tsv`, `T2_<id>.tsv`, `T3_<id>.tsv`) and, beside it, `_audited` when a committed audit step changes that table (D-1622, 280.5: written always, whatever the view the export is made from; a trial never reaches the export). A step written for one plot alone is a place of its own made by the audit (a named T3 `audit_for_<plot>`, or `PS_<id>` "steps for this plot" when the plot reads a shared named T3; D-1612, D-1614): its file is `_audited` only, it has no original, and the README and the report say in one plain line which place it comes from. The other plots keep their tables.

**README section "Open the tables in Excel" (D-1285; built, words PROVISIONAL):** the bundle README says that the tables are UTF-8 text with no byte-order mark, that Excel may show Æ, Ø and Å wrongly on a double-click, and how to open one (Data, From Text/CSV, File origin UTF-8, Load) (`export_handlers.EXCEL_UTF8_LINES`; the test that held it was removed with the per-plot T3 file on the from: change; it is held again by `app/tests/test_export_readme_names_the_files.py::test_the_readme_says_how_to_open_the_tables_in_excel_and_no_table_starts_with_a_byte_order_mark` (the real export; broken once, it fails)).

**README line "Tiers" (PROVISIONAL words):** it lists T1, T2 when a table has tier-2 steps, and T3 only when a step changes the table of a plot, and lists the files of each table folder (one line per file with what it is). It is not a list of plots; a plot has no table file of its own since the `from:` form (D-1426, D-1516).

**Tables no plot reads (D-0457, this page, old rule 7; built, the reading PROVISIONAL).** The export writes the Tier 1 file of every table of the recipe that no plot reads (every source table and every join that no plot targets directly, `tables_no_plot_reads`). Tier 1 exists for every such table; its named T2 and named T3 files (`<table>/T2_<id>.tsv`, `<table>/T3_<id>.tsv`) are written too when they have steps, since a named place can be written on any table (D-1365; the checks S07 and J14 are removed). It is read like every other table, so the key check applies. README and report say in one line that no plot reads it. A table that cannot be loaded gives `T1_ERROR.txt` and an error notice. An audit step never changes these files. Not decided: how the user reaches such a table in HOME's preview.

**Tables as results (D-0485, D-0487, D-0490; DECIDED, not built).** A result entry is a plot or a table. The final table that is the result is exported by name as part of a result, not only as an intermediate step; the file is named from the entry's id, never from its label (the label is written beside it in the README and the report); the place `results/<id>.tsv` is NOT decided; the original result file is not added to the Publication part (reading of the review session, to be confirmed). Not decided: the key that says what the result is.

**Plots.** Every plot is drawn through the app's own path (`VizFactory`, the plot engine the recipe names). A figure whose table has no row carries the sentence that there is nothing to draw, in the picture below the drawing (after the recipe's caption; place PROVISIONAL) and in the report; an audit step that took every row is named by its column and place in the picture and in full in the report. The picture is the figure of the screen with that one line added (`with_sentence_below`). Picture metadata is embedded so that provenance survives extraction (ADR-069 rule 3; PNG iTXt, SVG `<metadata>`, PDF XMP; prefix `sparmvet:`): at least the data batch hash, the recipe hash, the git commit, the release, the creation time, the plot id, the app features and the tier keys (`sparmvet:tier1_key`, `sparmvet:tier2_key`, a tier-3 key for a plot with own tier-3 steps; `decision_hash` is retired, D-0345; the names of the fields: built state not checked). **The original and the modified plot:** the user must be able to see both in the export (D-0147: decided; HOME.md names the original Result plot for each really affected plot; built state not stated in the sources). The export collects the **warnings of the pictures it draws** (a missing font, points left out of a curve, any plot warning), whether or not the plot was shown in HOME first, and writes them into its record (README, report or run file) (D-0269; built state not checked).

---

## 6. Keys, hashes and the run file

**`effective_run.yaml` is written in every bundle with identical content** (ADR-097; D-0013, D-0248, D-0208, D-0961). Two bundles of the same analysis can be compared field by field. It holds:

| Field | Meaning |
|---|---|
| `data_analysis_recipe_sha256` | Hash of the recipe file set (the file and every file it includes). |
| `data_batch_hash` and the per-source-file hash table (also in README and report, ADR-069 amendment 2026-05-09) | Hash of the raw source files, combined in sorted order; and each file's own hash. |
| `audit_steps_sha256` | Hash of the audit steps: `audit_pipeline` plus the Reshuffle seed pins (`t3_plot_overrides`) as the session file stores them, one function `utils.table_keys.audit_steps_hash` for save, export and restore (D-1330) (renamed from `t3_audit_steps_sha256` in FLOW-3; an older bundle has the old name and the steps leg of its import is not compared and says so). |
| `engine_fingerprint`, `git_commit`, `release_version`, `containerized`, `image_ref` | The software that produced the bundle. Since W1 the app version, the polars and plotnine versions and the exact git commit are recorded (D-0961). The release numbering is deferred (D-0824). |
| `seeds_per_plot`, `seed_source_per_plot` (audit, recipe, default or mixed), `seeds_per_layer` | The seeds really used and where each comes from. No seed is written into a recipe any more (`seeds_added_to_recipe` is gone, ES-6); a Reshuffle pin is in the saves of the session part. |
| `engines` | The engine of each table tier and each plot, the library versions behind each engine, and the theme as applied per plot (D-0248). |
| `contact`, `contact_source` | `info.contact` of the recipe, else the deployment's contact; also one `Contact` line in the README; nothing is invented when neither exists (D-0208). |
| `audit_log` block | The hash of the last record of the log (section 8). |
| `session` block | Session id, audit id, metadata version, the events so far (a block of its own, not a compared field). |
| `session_part` | The folder of the session part (`session/<id>`) and whether it was built at export. When it was built at export it also holds `recipe_sha256` and `main_data_hash` of that session. |
| `fingerprints` | sha256 of `audit_steps.yaml`, of every output file and of every file of the session part, written last (D-1324); the import compares them and refuses a mismatch. |
| `recipe_run` | Which recipe copy the figures ran on (D-0954; named in `current_limits.md`). |

**Which file a table was read from (D-1056, session_register.md W6):** the export names each table's source. A table of a pipeline deployment is named "delivered by the pipeline" with the path it was copied from (`read_from` `app_copy_of_pipeline_data`). D-1056 (option b): the register records for each table the path its data file was LISTED under, also when two tables share one copy because their bytes are identical. This holds too when the pipeline file lists one file for a table and for the metadata (`metadata_versions[].table_files`).

**The engine leg (ADR-097 decision 3, `reproducible_export_design.md` 6b):** it branches on how the instance runs, detected automatically, never asked of the user. Containerised: the image name, the tag and the DIGEST (tags are mutable; the digest is the only real pin). Source install: `git_commit`, the `uv.lock` and the Python version. Release-based pinning is deferred until there is a release process (D-0824). As built (item 465, D-1879; words PROVISIONAL): a release holds `VERSION.txt` and `uv.lock`; a copy that is neither a release nor a git checkout writes `not a release, no git history` for `git_commit` and `release_version`; an image records the name and tag given to its build (not the digest); a value that should be there and is not is listed in `not_recorded`. A snapshot of `uv.lock` in the session part, and the container as a stronger pin, are plans for later, not decided (`reproducible_export_design.md` 6f). Field names reuse the vocabulary of RO-Crate's Provenance Run Crate profile (W3C PROV aligned, arXiv:2312.07852) where they overlap, with the source cited inline; not a full adoption (ADR-097 decision 3). The steps leg also applies at an ordinary session Restore (a changed step list is a warning there too, ADR-097 decision 3; the sessions document).

**The full provenance set in README and report (ADR-069 rule 2):** `data_batch_hash`, the recipe hash (`manifest_sha256`, now `data_analysis_recipe_sha256`), `git_commit`, `release_version`, `created_at` (the time form of D-0928), the recipe name, the app features (`ui_label (id)`, D-0497), the active tier, `software_versions` (Python, plotnine, polars, SPARMVET, Shiny, and Pillow, which writes the pictures), `data_source_paths` (relative paths of every raw file loaded), the audit steps when there are any, the tier keys, and the per-source-file hash table. The names of some fields are older than the code (`persona_id`, `manifest_*`; `decision_hash` is removed, D-0345: no export writes it): the field names as built are not checked. <!-- audit:allow-old-word -->

**What each hash answers (hash model 2026-11-12, Eve's decisions (1) to (5), recorded as D-1276, which replaces in part D-0643 and D-0660 for `R`, `D`, `E` and `Rec`; `c` and `A` were not asked on their own and stay not decided; the items marked target are NOT built):** the whole-recipe hashes (`R` recipe file set, `D` data batch, `E` engine) say "is this the same project state" and NEVER decide what to rebuild; the series keys decide what to rebuild. On demand or at export only (target): `c` the content hash of a frame in a fixed order (a plot is really affected; the attrition snapshot is true), `A` the hash of the ordered audit operations with their node (the steps leg), `Rec` the hash of the steps WITH reasons, initials, dates and the event log (tamper evidence), `AR` the hash of the generated audit recipe file (no object since no audit recipe file is exported, C14 of the export-as-session design). The import no longer verifies by legs: it checks the steps checksum of every save, the fingerprints of the files and the recipe copy, and refuses a mismatch (section 13; ADR-108 replaces the legs of ADR-097). The data hash stays the full content once per session (no stat cache). The legs recorded by the stage 2 spec (section 4): engine, data (with per-file hashes), recipe, audit recipe, steps, record (with reasons and the event log), the series key of every exported node, the format versions, the file hashes and content hashes of the exported frames, `na` and `closed` of every filter step, the seed of every random layer (the recipe's or 0), the plot engine and its version. The event log has the types `created`, `removed`, `reverted`, `ack_warning` in that design (a proposal of its author, not decided; the built log of section 8 has its own closed list).

**Where the hashes appear (`docs/foundations/reproducibility_hash_schema.qmd`):** the recipe hash, the data batch hash and the tier keys are written in full in README.txt, the QMD provenance table and the plot metadata (`sparmvet:tier1_key` and `sparmvet:table_key`, the key of the table the plot was drawn from, at the place it reads: `export_handlers.py:529-530`). **To check a bundle without the app:** the recipe hash is the sha256 of the sorted lines `relative path:sha256 of the file` of the entry file and every included file; the data batch hash is the sha256 of the sorted lines `dataset_id:sha256 of the file`; the stage keys are read from the Parquet file metadata (`sparmvet_tier1_key`, `sparmvet_tier2_key`, `sparmvet_tier3_key`; `app/shared/build.py:226-228`). The schema page keeps the commands.

**One bundle, results and session (ADR-108, D-1315; replaces "the modes are complements", ADR-097 #45):** every bundle holds the results (plots, tables, report, records) and the session part (the raw data, the copy of the original recipe and every save of the audit steps); `effective_run.yaml` is written the same way in every bundle, which lets two separately exported bundles be proven to correspond. The reader of a paper checks the results and the hashes; a person who works on the analysis again imports the zip as a session.

**Keys.** Every stored table has its own key, a series of labelled parts (ADR-089, ADR-101, `rules_data_engine.md` section 1): the tier 1 key of a table, and the key of each named T2 and named T3 (parts of the key of the place before it plus the steps of the place; the README lists them as `<table>: place <id>: key=...`); the audit steps of a copy take part as the parts `a1`, `a2`, `a3`. The keys are written in the README, the report, the picture metadata and the stored files. The four-leg provenance record (recipe, data, engine, and the audit steps by `audit_steps_sha256`, which covers the audit steps and the Reshuffle seed pins, D-1330; before D-1330 the fourth leg was called the T3 steps) is ADR-097 point 3; the attrition table, the exclusion table and a key of every node are TARGET only (ADR-099 point 8, HOME.md; D-0026 decides an attrition count per step and the caption count; D-1276 decides the record hash `Rec` and it is not built; D-0643: what is only proposed, such as a sha256 per file, is "not decided", never built).

**ADR-069 (binding as an ADR; whether rule 1 still holds for both modes was not checked by its own note):** the full provenance set is in every export, with no flag and no opt-out.

---

## 7. Audit steps in the bundle

**`audit_steps.yaml`** (this page; D-0823; names PROVISIONAL): `steps_by_place` (each step: id, `written_at` and its words (the place named as HOME names it, "T2: <label> (of <table>)", "T1: <table>": one function, `audit_places.place_namer` over `place_path.place_text_with_table`, also in the report text, the README and the coverage sentences; a place the recipe does not have, or a table linked to nothing, is named by its id; D-1704), `started_from_plot`, the action and its parameters, `reason`, `committed_at`, `plots_built_from_it`, `user_verified`, `verified_at`, and since ES-5 `what`, `rows_removed`, `samples_removed`, `samples_removed_note` and `date`, D-1320, D-1335), `plot_seeds` (the Reshuffle pins, not steps on data), `decisions`, `steps_set_aside`. A step set aside is listed there, counted as set aside in the coverage of its decision, and given the rows measured again (S7, HOME.md section 16). After a metadata update `rows_removed` AND `samples_removed` are the ones measured again on the new data (`remeasured`, D-1338; no "counted before the metadata update" note); a record re-measured by an older app has no samples count and says "not given". Order: the steps run in the order recorded in the table, the plot, the bundle and the saves of the session part, one function (D-0096).

**Names of what a step removed** (D-2064; built, words PROVISIONAL). `removed_ids` of a step in `steps_by_place` is the list of the ids that lost ALL their rows at its place, complete, as they are in the data: the list written when the step was added (audit log) or measured again after a metadata update or a removal of an earlier step, never counted again at export (`audit_steps_table.removed_of`). Under the audit table of the report one line per step gives the names, at most 20 (`audit_log.ID_DISPLAY`), then "and N more" and the file that holds all; a column drop has no line. A step whose names are not known says why (no id column at the place, no log record, measured again by an older version) and has no `removed_ids` key; an empty list means that no one lost all its rows. An entity that only loses some rows is not named here (D-2066: the trial and the "Samples" box count it). Figures, their pictures and lines, the notes files and the README hold numbers only. The exported tables hold the names as data.

**Names of places in messages and in the export** (D-1704, D-1766; built, words PROVISIONAL): one function, `utils.place_names.place_name`, names a place in every message and in the export: "T1: <table>", "T2: <ui_label> (of <table>)", "T3: <ui_label> (of <table>)", "T3: steps for this plot (<plot>) (of <table>)". Two places of one tier and one table with one label get the id in brackets (the plot id for a place the audit made). HOME's data choice and the plot badge, which stand under their table, leave "(of <table>)" out. Ids stay in keys, session files, recipe text, the audit recipe and file names. Not covered: the checks of a recipe FILE (the recipe check, the check of an audit recipe) name ids and YAML paths, and the lineage list, map and band of HOME keep "<name>: Table, T1" (D-0645).

**Coverage of each decision (this page, old rule 11; D-0782 point 5; built 2026-12-01):** for each decision (the nodes that share an id) `decisions` lists the places the decision was tried at, written, not written, `partial`, and the rows before and after at each written place. README and report say it in a sentence; a decision applied at only some places is flagged **PARTIAL DECISION**, because the figures built from the other places still hold the rows removed elsewhere.

**Words (D-0806, D-0651):** the three state words are "Original Recipe", "Audited: Steps applied to Recipe" and "TRIAL: Nothing applied, saved, nor exported."; a filter step reads "rows with no <column> records are removed" or "kept" (D-0811 PROVISIONAL), a whole number without ".0"; one function writes the words for the Filters panel, the audit cards and the export.

**Source lines that are stale (documentation fix D2):** old rules section 7.2 (now this page) rule 3 still names `audited_frame` and rule 4 `plot_content_rules`; `design_t3_export_threading.md` says both are gone (the audit copy reads the table). The old text needs the fix.

**Removed:** the per-plot scope of a step, the `t3_steps.yaml` per-plot list, `FILTERS.txt`, `t3_translation_skipped` of `effective_run.yaml` (no code reads or writes it; the import refuses a bundle of the old layout, `session_import.py:299`).

---

## 8. The audit log in the bundle

Every bundle holds at its top level `audit_log.jsonl` and `audit_log.md` (D-0478, D-0673: not optional, with or without an audit step; D-0679, D-0681 to D-0689, D-0748, D-0894, D-0928, D-0929; this page, old rule 11; built 2026-12-01).

- **The file:** one history file per session, one record per line, chained by hash, so an edit in the middle is found. It lives in the app folder (`SPARMVET-VIZ_APP/logs/audit_logs/<session id>.audit_log.jsonl`); there is no `locations.logs` (D-0894 replaces D-0685).
- **Records (closed list of events):** the log is opened, a step is added at a place, a step is removed at a place, the session is restored, steps are set aside or come back (D-1019), an export is made. A step only tried has no record. A step record holds who, when, the reason, the place and the "user verified" mark per place (D-0673), and the ids of the removed rows: ALL of them, one list per place, inside the record (D-0687 to D-0689). The step itself also records the rows or columns before and after that the user saw (contract 12). A removal needs no reason and carries a short record (D-0684, D-0817).
- **Who:** the initials typed once per session, not checked; else "not recorded" (D-0677).
- **Times:** local time with the UTC offset, to the second (D-0928).
- **The view `audit_log.md`:** made from the file at each export, never edited: a summary, the steps with their state, the events in order; with no step it opens "NO AUDIT STEP WAS APPLIED in this session ...". It says what the log cannot prove (D-0681).
- **Carried at import (D-1318, ES-4):** the copy of the log in the session part is restored under the stored session's key after its chain is checked (a broken chain refuses the import) and goes on with ONE record of the kind `imported` (from which session id, how many records were carried and their last hash; for a bundle also the export's name and hashes). A zip with no log copy imports without a made-up log, and a replaced session's old log does not continue under the new content.
- **The last hash** of the log is written in the README, the view and `effective_run.yaml`. The bundle's copy ends just before its own `export_made` record, because that record is written after the bundle is complete; README, view and run file say so; the record in the log of the session names the same hash (D-0929).
- **A warning** is shown when a record or the file passes a limit; nothing is cut or blocked. The limits and the words of that size warning, and how many removed ids the human view shows, are not decided (D-0689; a proposal is in the audit-log design study). The log goes with its session; deleting a session deletes its log and the confirmation says so; exports made before keep their copy (D-0683).
- A step is added, removed or pinned only when its line is in the log (item 577; `home_guardrails.md` section 5). The records of an export, a metadata update, a Restore and the steps applied again are written after the work and never stop it; one plain warning says so.

---

## 9. What is checked when the export is made, and what refuses it

| Check | Rule | State |
|---|---|---|
| **Key check** (this page, old rule 1; D-0005) | The keys the open view was built on are compared with the keys computed now. If the recipe file set or the data changed on disk, NOTHING is exported: a notice, and a download that holds only `EXPORT_NOT_CREATED.txt` (what changed, what it means, reload with F5, check, export again, both sets of keys). | built |
| **Integrity of the audit steps** (D-0784, D-1324) | The export refuses (nothing exported) when the audit steps cannot run in their recorded order (`blocked_audit_notice`: the reason, the step and its place), and when the audit steps the view shows differ from the newest save of the session (C4, `steps_check`). | built (`app/handlers/export_handlers.py`, `app/modules/session_part.py`) |
| **Steps of another recipe** | Just after the recipe is changed the view still holds the audit steps and Reshuffle pins of the recipe before. The server refuses an export made then (nothing exported); the page greys the button too (`export_ready.js`). | built (`app/handlers/export_handlers.py`) |
| **Session part** (D-1315, D-1321) | Every bundle holds it; a session part that cannot be built refuses the export with one plain line. | built (ES-2) |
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
- **The lineage** (a place an audit made is a node too, read from the audit copy when there is one; branch `task/from-export-fix`, commit 11ac447f5, D-1514): `lineage/lineage_graph.json` and the Data Lineage diagram in the report (shapes: cylinder source, rounded rectangle wrangling, rhombus join, rectangle plot; a shared dataset appears once, with an arrow to each plot that uses it).

---

## 11. The report (`report.qmd`)

The report is written from one source with the recipe and the audit steps, with different purposes: the steps for the user are short; the recipe with audit steps is for a computer (D-0193). Wording of the bundle texts is the builder's and PROVISIONAL until they are rewritten with the export of an audit (D-0330).

**Front-matter:** title "SPARMVET Audit Report", date, recipe id, `data_analysis_recipe_sha256`, `audit_steps_sha256` (this page; the older sample is stale in its names). Quarto is the only render engine; the format selector drives `quarto render --to html|pdf|docx`.

**Under each figure** the report says how many rows of its table the figure does not draw and why (the sentences of `app/shared/plot_rows_line.py`; D-1508, D-1512; words PROVISIONAL, D-1513). A layer with `na_rm: true` has no sentence; Methods names it instead, also when there is no audit step (D-1509). A group name is made of the values plotnine splits the layer by (never a number or a date) and, with facets, the panel. When the rows cannot be counted the figure is saved all the same, the line says so, and `effective_run.yaml` holds the reason under `rows_not_counted`. Built 2026-12-26.

**Built (the report is written by `export_handlers.py`; the template file `app/assets/report_template.qmd` was removed in ES-6, nothing read it):** Study Context, Data Summary, Methods (written from the ACTIVE audit steps: filter, exclusion, column drop, random seed), Figures, Appendix "Decisions Considered and Discarded" (only when a deactivated step exists, which no control sets today), Raw audit steps. The section "Audit steps" is one table: Step, What, Where, Why, Rows removed, Samples removed, Plots affected, Date (D-1320, D-1335); it is present when an audit step or a seed pin exists. The names of what each step removed follow the table (section 7). A node with `primary_key_warning` is marked "[Primary key affected]" in the Methods text. The sections of the built report are listed by D-0491 as Overview, Dataset to Plot Mapping, Provenance, About the data, Methods, Data files, Audit Trail, Processing Issues, Data Lineage and the seeds; the Data Lineage diagram is cut into parts by an estimated height (PROVISIONAL, D-1117). The report lists the warnings of the recipe (D-0079, decided; built state not checked). It carries no recipe listing (D-1320).

**The guide of the recipe** (built 2026-12-20): one paragraph at the start of `# Results` names the file and gives the notices about it. The text of the guide is not printed in the report. [As built; whether it should be is not decided.]

**Decided, NOT built (D-0484, D-0491):** two level-1 parts, `# Results` first, then `# Technical`. Under Results one `##` per group (its `ui_label`), under it one `###` for each result: a plot (its picture) or a table result (its `###` shows the name or id of its file, with the link where the format allows; the table is not embedded). Under Technical the present sections stay `##`. The plot `ui_title` is removed; a plot with no `labs` title is a recipe matter. Not decided: an intro line under Results; a group with no result; the five places that show a plot's id instead of its label; the audit trail grouped or flat. The report names a plot and a group with the `ui_label` the user saw in HOME (D-0409).

**Formats:** HTML (default), PDF, DOCX, rendered by Quarto. With PDF figures, an HTML report shows PNG copies at the chosen resolution and a DOCX report shows SVG copies; the export panel says so beside the formats and the report says so in its text (words PROVISIONAL). With SVG figures, a PDF report made where the tool `rsvg-convert` is not installed shows PNG copies at the chosen resolution; README.txt and a message at the end of the export say so, only then (words PROVISIONAL). The theme file `report_theme.scss`, written beside the report, switches off the web fonts of the HTML theme, so a report names no other computer. Two steps of making one can still reach out: Quarto may download a missing TeX package for a PDF on an installation that is not a release (the download is switched off only in the release builds, `app/modules/report_render.py`), and a system Google Chrome started to draw the diagram contacts Google (`docs/deployment/security.qmd`). The PDF form uses the layout filter `report_pdf_layout.lua` written beside the report (long hashes wrap inside the page; the text is unchanged).

---

## 12. Where the bundle goes

The browser download stays. When an export is complete (the results bundle and the session zip) the same file is also written on the server in `SPARMVET-VIZ_APP/exports` inside the user data folder; there is no setting of its own (D-1095, D-1100; confirmed 2026-12-07; built, `docs/deployment/container.qmd`). If the name of this automatic copy is already taken, the copy takes `_2` (then `_3`) before the extension and nothing is overwritten (D-1673, her answer 286 N10; built, `app/modules/export_copy.py`); the use case is two exports of one session within the same second, which give the same file name (the name holds the second of the export). The rule 'say that the name exists and write nothing' (D-1646) stays for every name the user chooses. The Export panel is bound to the loaded recipe and session (D-0288, D-0289).

---

## 13. Importing a bundle

**What the import is (ADR-108; D-1317, D-1324, D-1325; `app/modules/session_import.py`, built in ES-3).**
- ONE reader, `session_import.import_zip`, reads every import: the session zip of the Session panel and the export bundle of the Reproducibility bundle panel (each control hands it the file with the kind it accepts, `expect`; a zip of the other kind is refused, D-1342; `session_handlers.py` handles both). `bundle_importer.py` and its four verification legs (data, engine, recipe, t3_steps) were removed.
- **What an import does with what it finds (D-2112):** it refuses what is broken or would differ from the recipe; anything else it finds is only shown, and no confirmation is asked. (The one question the import asks, what to do with a stored session of the same key, is a choice between outcomes before a stored session is written over, D-0281.)
- **What is only shown (PROVISIONAL words; `session_import._shown_findings`)**, one sentence each after the line of the import, kept in the event `imported` (`shown`), no question asked:
  - a session zip without an audit log, when the session had audit steps (a save holds one, or the register names a save the zip does not hold): "The zip holds no audit log, so the history of who did what before is not there."
  - a bundle with files that the export did not record, wherever they are: they are not read and not brought in: "N files in the zip were not recorded by the export and were not brought in: a, b, c and 2 more."
  - A file name in these sentences comes from somebody else: no folders, at most three names, each cut, a character that is not printable shown as "?".
- The import is all or nothing: every check runs before anything is written, and a refusal writes nothing. An export bundle holds the session part (`session/<session id>/`, D-1315, D-1321), so the import writes that session into `SPARMVET-VIZ_APP/sessions/`; nothing is written into the templates folder.
- Checks that refuse (rows of `session_import.py`): the file is a readable zip within the size limits (`session_import.max_zip_mb`, `max_unpacked_mb`); safe member names; one session folder (a zip with none, or a zip of the older layout `data_analysis_recipes_reproducibility/`, is refused in plain words, D-1298); the format number of the register and of every save; the app, polars and plotnine versions (D-0961); every save equals the checksum of its audit steps (D-1296); every copy the register names is present with its recorded content; the recipe copy passes the original check, the recipe check with the profile `audit` and HOME's gate (D-1313); every save was made on that recipe copy and on the data of the register; the register passes the checks Restore would always make of it, whatever data is loaded: it names a copy of the template that is the recipe its record names, and its record of the main data is there and agrees with itself.
- **A dropped key (D-2112):** the import refuses the newest save when it drops a column that a later join reads as its key, with the sentence of the rule, because Restore would take that step away and the result would differ from the recorded steps. The import judges on the names the recipe copy declares (no data plan is built); a drop that only the engine's plan can judge, and a drop refused because a later step or a plot reads the column, is not judged at import: Restore says it. A session already stored keeps the warning of Restore.
- "The newest save" (the versions check, row 9, the duplicate rule) is the save Restore reads: of the current audit, the last one the register names, whatever the time written in the file says (`session_register.save_order`).
- For a bundle (it holds `effective_run.yaml`): row 9 (C8, D-1324) compares the run record's `session.recipe_sha256`, `session.main_data_hash` and `audit_steps_sha256` with the session part, and the output fingerprints of the run record are checked for `audit_steps.yaml`, every output file and every file of the session part; a mismatch refuses the import and names what differs. For a session built at export the run record holds the recipe and data hashes under `session_part`, and the import compares those; `session` then holds only what was read of the open session. Files of an export must not be edited by hand.
- The same recipe, data and audit steps as a stored session is refused as a duplicate (D-1325); the same session id with other content asks the user (rows 12 and 12b).
- The imported register gets the event `imported`; for a bundle it also holds `from_export` and `export_run` (the run record's hashes; field names PROVISIONAL). The import never opens the session; the user sees one line and opens it with Restore.

---

## 14. Where it lives (as the sources state it)

| Component | Place |
|---|---|
| Export UI and bundle builder | `app/handlers/export_handlers.py` (`system_tools_ui`, `export_bundle_download`) |
| Import (one reader for the session zip and the bundle) | `app/modules/session_import.py` |
| The audit steps and the audit copy | `app/modules/audit_places.py`, `audit_view.py`, `audit_add.py` |
| The audit log | `app/modules/audit_log.py`, `audit_log_use.py` |
| The report | written by `app/handlers/export_handlers.py` (no template file; the layout filter for the PDF: `app/modules/report_pdf_layout.py`) |
| The lineage diagrams | `app/modules/lineage_diagrams.py` |
| Session size and zip limits | `app/modules/session_manager.py`, `session_growth.py` |
| Tests named by the sources | `test_export_provenance.py`, `test_export_view_consistency.py`, `test_export_download.py`, `test_export_unread_tables.py`, `test_audit_places_export.py`, `test_export_audited_tables.py`, `test_audit_log.py`, `test_export_audit_coverage.py`, `test_session_part_writer.py`, `test_no_writer_of_removed_export_folders.py`, `test_session_import_one_reader.py`, `test_session_import_audit_log.py`, `test_zip_limits.py` |

---

**Deferred, not decided (old spec section 7, this page):** per-plot height and width control before bundling (EXPORT-4; D-0294 keeps plot width and height as format fields), selective per-tier tick boxes (EXPORT-2, explicitly not built: the content follows the state), a choice of plots to export (removed, D-0292), a server-side write to the user's own place (done differently: section 12), and a configurable content of the export per app features file (deferred pending funding or new use cases). A progress line during the 60 to 85 seconds the build takes is a task (EXPORT-PROGRESS). The TubeMap picture (EXPORT-TUBEMAP) is moot: TubeMap is retired.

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
- Audit steps, at any tier (built for the demo, 2026-11-24, PROVISIONAL) (rules line 234): `_audited_t3_lf`, `app/tests/test_audit_places_export.py`, `audit_view.PlaceAudit`, `test_audit_places_browser.py`, `written_at_words` (`audit_places.bake_place_steps` was removed in ES-6)
- 9. Audited table files, written whenever a committed step changes the table (D-1622) (rules line 236): `<table>/T2_<id>_audited.tsv`, `AuditRun.audited_frames`
- 10. No independent run of the audit recipe (D-1311, 2026-12-13: the export is applied again by import into the app, on the same or another computer; no headless or automatic rerun of an audit; D-0622 second sentence dropped in part). Built: `app/tests/test_audit_recipe_runs_alone.py` is removed (ES-6); the round trip is tested by `app/tests/test_session_import_one_reader.py`. Old wording: `git show 1582817ac:.claude/outdated/design/export_specification_rule10_2026-12-13.md`
- 11. The audit log and the coverage of each decision (AUDIT-LOG-DESIGN- (rules line 240): `coverage_sentences`
- Scope (as built) (rules line 242): `:1091`, `export_handlers.py:744`
- data/<ds>_T1.tsv | T1 (Assembled) — always. As built the file is <ds>/ (rules line 251): `<ds>/T1.tsv`
- <ds>/T2_<id>.tsv | a named T2 with steps (D-1516) (rules line 252): `<ds>/T2_<id>.tsv`
- <ds>/T3_<id>.tsv | the named T3 with steps (D-1516) (rules line 253): `<ds>/T3_<id>.tsv`
- The earlier "Active plot" scope option (§7.2) is not built: there is n (rules line 301): `export_handlers.py:744`
- generate_methods_text renders nodes with primary_key_warning: true wit (rules line 745): `generate_methods_text`

## Open for Eve

Nothing is open on this page (2026-12-12). The six items that stood here (original recipe, one file or two, T3 file of every plot, re-base, acknowledgment at import, lineage file) were answered by Eve on 2026-12-12 and are written as rules above (D-1267 to D-1273).

### Settled by Eve, 2026-12-12 (FOR_EVE items 164 to 169)

| Earlier item | Decided | Where it is written above |
|---|---|---|
| 164 The original recipe in a Publication-only export | D-1267: the export always contains the original recipe; since D-1315 it is the copy in the session part, written once. Replaces in part D-0192; refines D-0389 and D-0490. | section 3, section 4 (explore-only case, original recipe) |
| 165 One file or two for the audit recipe | D-1268: one file, in `final_audited/`. **Replaced by D-1292 and D-1311: no audited recipe file at all.** | section 4 |
| 166 `T3_data_<plot>.tsv` for every plot | D-1269 (replaced by D-1516 and D-1612: a plot has no file of its own; the files are those of the named places). Was: a file for every plot. | section 3 (T3 row), section 5 |
| 167 Re-base before an audit export | D-1270: no re-base; other data or a changed recipe is a new session (D-0712) and the key check refuses an export from changed files. Task S2-3 is superseded. | section 9 |
| 168 Acknowledgment at import | No acknowledgment is asked (D-2112). | section 13 |
| 169 `lineage/lineage_graph.json` | D-1273: kept in the bundle now; replaced by a file made from the recipe graph when that is built. | section 3 (lineage row) |

### Other settled points (text to fix)

| Earlier item | What settles it |
|---|---|
| One tick or two | D-1315 (DECIDED 2026-12-13): no tick; one bundle always whole (replaces D-0298, which replaced in part D-0295 and D-0013: two ticks, Publication and Reproducibility, old wording in git history). Built in ES-2: one Export button, no tick box. |
| Data of an imported bundle | D-1053 (decided); session_register.md and the importer header say built 2026-12-06. `current_limits.md` row 74 is the stale line: documentation fix D4. |
| Words "mode 1 and mode 2" for moving sessions (D-0742) | D-0981 made the session zip its own artefact with no tick: a wording fix in the sessions document. |

---

## Where the built code differs from this design

Code task candidates (the design is written above as the rule; the code file:line is the reviewer's or read by the builder):

| No. | Difference | Where |
|---|---|---|
| C1 | `audit_steps.yaml` is written at the bundle root, the design (this page) says `data_analysis_recipes/audit_steps.yaml` | `app/handlers/export_handlers.py:1753` |
| C3 | RESOLVED: the original recipe is in the session part (ES-2), no audit recipe file exists, so there is no hash of it (D-0333 replaced, C14). The line of D-0389 that said to upload the recipe again is gone (FOR_EVE item 697): a bundle is imported as it is, and the README paragraph "The session (session/<session id>/)" says so (built, ES-5); the recipe stays in the export | `export_handlers.py` (README) |
| C4 | The two-list form of the audit recipe is replaced by one form (D-1280): built 2026-12-12; the choices D-1280 leaves open are PROVISIONAL (questions 198 to 202) | task AUDIT-ONE-FORM (built); HOME.md sections 8, 11, 13 |
| C5 | The report structure `# Results` / `# Technical` (D-0491) and tables as results exported by name (D-0485, D-0490) are not built; the `<id>_audit.data.yaml` listing (D-1051) is closed (nothing to write) | `export_handlers.py` (the report text); current limits |
| C6 | The register and the export show the metadata's path for a table that shares its file (D-1056) | `current_limits.md` row 18 |
| C9 | REPLACED by the from: change (slice S6, D-1516, D-1612, D-1614): there is no `T3_data_<plot>.tsv` per plot any more; a plot reads a place, and the place has its file (`T3_<id>.tsv`, or `PS_<id>_audited.tsv` for the node made by the audit for one plot); README and report give the file of the place each plot reads. Tests: `app/tests/test_export_places.py` | done |
| C10 | REPLACED by ES-3: there are no import legs and no `legs` field; the `imported` event holds `from_export` and `export_run` (field names PROVISIONAL) and a failed check refuses the import | `app/modules/session_import.py` (`_note_import`); `session_register.md` section on the bundle as a session |
| C11 | The bundle keeps `lineage/lineage_graph.json` (D-1273). Its edges are the edges of the recipe graph; the data of its nodes comes from `utils.recipe_structure` (`app/modules/export_lineage.py`) | `app/tests/test_export_lineage_graph.py` |
| C12 | The separate selection export of D-1316 (a second export that is not reimportable, audited files named `_audited`) is not built; the Import control of the Export panel is now labelled "Import bundle (.zip)" in the panel "Reproducibility bundle" (D-1340, D-1342) | `app/handlers/export_handlers.py:822` |

Documentation fixes (not code): D1 (a recipe folder in the bundle table) is fixed by the session part row of section 3; D2 this page, old rules 3 and 4 name `audited_frame` and `plot_content_rules`, which are gone (not yet fixed in the "Code names" list below); D4 `current_limits.md` row 74 (already refreshed by commit 341ce4a5); the T3 rule "audited plots only" (fixed by D-1269).

---

## Sources consolidated

Checklists, one row for each export element of each source: `.claude/design/consolidation/export/`.

`export_specification.md` (old), `design_t3_export_threading.md`, `ui_implementation_contract.md` (old sections 7.2, 7.3, 12f, 12g.11; now this page and `spaces/HOME.md`), `rules_app_structure.md` (section 8 Export Bundle), `rules_verification_testing.md` (section 9), `home_audit_what_is_true_now.md` (export and audit log parts), `spaces/HOME.md` (the Export, import, sessions part), `current_limits.md` (Export rows), `architecture_decisions.md` (ADR-047, ADR-069, ADR-089, ADR-097, ADR-099 point 8), `home_stage2_mechanism_spec.md` (section 4), `home_evidence/home_hash_model_2026-11-12.md`, `reproducible_export_design.md`, `docs/foundations/reproducibility_hash_schema.qmd` (stays as user documentation), `docs/user_guide/understanding_your_export.qmd` (stays as user documentation; it must follow this page).

Ledger lines used (in the order they appear): D-0004, D-0005, D-0013, D-0018, D-0024, D-0026, D-0030, D-0056, D-0079, D-0083, D-0088, D-0096, D-0102, D-0120, D-0147, D-0148, D-0179, D-0187, D-0188, D-0189, D-0192, D-0193, D-0207, D-0208, D-0248, D-0269, D-0288 to D-0301, D-0315, D-0324, D-0327, D-0328, D-0330, D-0331, D-0332 (replaced by D-1280), D-0333, D-0339, D-0343, D-0345, D-0354, D-0363, D-0389, D-0409, D-0435, D-0457, D-0478, D-0484, D-0485, D-0487, D-0490, D-0491, D-0492, D-0497, D-0544, D-0575, D-0576, D-0582, D-0613, D-0619, D-0622, D-0643, D-0651, D-0673, D-0677, D-0679, D-0681 to D-0689, D-0742, D-0746, D-0782, D-0784, D-0806, D-0811, D-0817, D-0823, D-0824, D-0837, D-0894, D-0928, D-0929, D-0960, D-0961, D-0967, D-0972, D-0973, D-0977, D-0981, D-0982, D-0983, D-1002, D-1004, D-1019, D-1051, D-1053, D-1091, D-1095, D-1100, D-1106, D-1109, D-1112, D-1117, D-1123, D-1126, D-1267 to D-1273, D-1280.
