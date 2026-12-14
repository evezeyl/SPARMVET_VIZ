# Export as a session: one format for export, import and session (design)

**Task:** EXPORT-AS-SESSION-DESIGN `[opus/high]`. **Written:** 2026-12-13, by the designer agent, for Eve. **Status:** the choices of section 8 are DECIDED by Eve on 2026-12-13 (D-1315 to D-1321, D-1324, D-1325, D-1330; O5 by D-1311), see section 0a. Nothing here is built yet. The build is section 10. Old wording of the open choices: `.claude/outdated/design/export_as_session_DESIGN_open_choices_2026-12-13.md`.

**The decisions it designs (all taken by Eve on 2026-12-13, DECIDED):** D-1292 (one format; the export holds the session as it is; import reads it as a session; no audited recipe file; the report and the steps list show what, where, why), D-1290 (audit ids and `info.audit_of` only inside a session), D-1296 (audit steps that do not match their hash are refused at restore and import; a file with no hash is refused; no exception for older files; documentation says not to edit by hand), D-1298 (no reader for the old bundle format; an import is a session import with its own checks), D-1291 (the comment of an audit step: "<reason>; Note at this place: <note>; <date>"; "User verified" stays in `audit_steps.yaml`; the recipe works without it).

**Tags used on every statement:** DECIDED (a ledger line taken by Eve, named), CONFIRM (follows from a decision, but Eve should see it before it is built), OPEN (a real choice: options, pros and cons, a recommendation; section 8). Evidence labels: **read** (code read at file:line on `dev` at 060b92d7), **ran** (run in a scratch command), **reasoned** (my reading, not checked by a run).

---

## 0. In short

1. Today the export writes the results, plus (with the tick) a recipe with the audit steps baked in and the data files. The import turns that baked recipe into a session: the audit steps are then hidden inside the recipe and no longer shown as audit steps (section 1, finding F1).
2. New: the export puts **the session folder itself** into the zip, byte for byte: the register, the copy of the original recipe, the data copies, every save of the audit steps. Beside it stay the results a reader needs (plots, tables, report, the steps list, the logs, README, run record).
3. No file in the zip, and no file in a session, is an "audited recipe". HOME builds the audited recipe in memory from the original copy plus the steps, as it already does today.
4. The import is the session import: it checks everything before it writes anything, refuses with one plain line, and makes the session. The user then presses Restore.
5. What is lost, said honestly: a single recipe file that runs the audited analysis without the app's audit machinery (section 6). Accepted by Eve (D-1311, O5 (a)): no such ability is kept.
6. Several older ledger lines still ask for an exported audit recipe and are not named by D-1292 (section 7). They need a mark after Eve has seen this page.

---

## 0a. Decided scope (Eve, 2026-12-13)

- **One bundle, always whole (D-1315, replaces D-0298):** every export holds the session part and the results; no tick boxes; every bundle can be reimported.
- **A separate selection export (D-1316):** a second export that is not reimportable; its audited files are named `_audited`, with the steps and their reasons.
- **One layout, one reader, four buttons (D-1317, O2):** one layout and one reader; four buttons, and each import accepts either zip.
- **Audit log carried (D-1318, O3):** the import carries the audit log and adds a record of the new kind "imported".
- **Audited tables kept (D-1319, O4).**
- **Report (D-1320, O6):** no recipe listing. The audit table shows what, where, why, the number of samples removed (to be checked in code), the plots by name and the date.
- **Every bundle holds the session part (D-1321, O7 b):** when no session was saved, the export builds a session folder in a temporary place at export time and removes it afterwards.
- **Per-setup switch (D-1322):** import and export are switched per setup, with a server-side refusal.
- **No automatic removal on a user's machine (D-1323):** server clean-up stays open (many-users study).
- **Checks (D-1324, C1 to C14 confirmed):** audit steps MUST be read and applied at import; fingerprints also cover `audit_steps.yaml` and the output files.
- **Duplicate rule (D-1325, replaces C9):** a duplicate is the same recipe, the same main data AND the same audit steps, and it is refused. Differing audit steps can be kept both. The session list shows who last changed a session and when (changes D-0743, refines D-1062).
- **Hash definition (D-1330):** the steps hash is the audit steps plus the stored Reshuffle seed pins (the save definition).
- Other decisions of the same day: D-1326 (plot group-order patch), D-1327 (figshare labels, known limitation in `current_limits.md`), D-1328 (ANT(3'') cleaning step), D-1329 (meaningful order as an ordered category), D-1331 (the bare word "recipe" is the accepted short form). These are not part of this export design.

## 1. What is true today (read on `dev` at 060b92d7)

**The export (Export panel, `app/handlers/export_handlers.py`).**
- One zip, one top folder `<YYYYMMDD_HHMMSS>_<label>/` (`export_handlers.py:1364`); file name `<ts>_<label>_results.zip` (`:2776`). (read)
- Results: per table a folder with `T1_data.tsv`, `T2_data.tsv` when the table has tier-2 steps, `T3_data_<plot>.tsv` for every plot, the plots in `<table>/plots/<plot>.<fmt>` (`:1556`; the design page says `plots/` at the root: an existing "built differs", not part of this task), and in an export made in Audit mode `T1_data_audited.tsv` / `T2_data_audited.tsv` beside each table an audit step changes (`:1482-1495`). (read)
- Records: `audit_steps.yaml` at the root (`:1760`), `audit_log.jsonl` and `audit_log.md` (`:2079-2080`), `id_log.yaml` (`:2069`), `lineage/lineage_graph.json` (`:2050`), `report.qmd`, the rendered report and `report_pdf_layout.lua` (`:2439-2473`), `README.txt` (`:2670`), `effective_run.yaml`. (read)
- Audit recipe: with committed steps and Audit mode, `audit_recipe/<id>_audit.yaml` (`:1771-1792`), made by `audit_places.audit_recipe_of` (`app/modules/audit_places.py:277-292`, which sets `info.audit_of`); its README sentence tells the user to "put the file in the recipes folder" (`audit_places.py:295-299`). (read)
- Reproducibility part (one tick, `export_include_reproducibility`, `:811-813`, `:1214`): `data_analysis_recipes_reproducibility/<id>.yaml`, the recipe with every audit step baked in WITHOUT audit ids (`bake_place_steps`, `:1808-1815`), and `data_reproducibility/<table><suffix>`, one file per table read (`:1819-1826`). (read)

**The bundle import (Export panel, `app/modules/bundle_importer.py`).**
- Reads `effective_run.yaml`, refuses an old `t3_steps.yaml`, finds `data_analysis_recipes_reproducibility/*.yaml` and `data_reproducibility/*` (`bundle_importer.py:270-320`). (read)
- Makes a session of the template id whose **copy is the baked recipe** (`:340-385`, `import_template(recipe_file, ...)`); the four legs (data, engine, recipe, t3_steps) only inform (`_verify`, D-1272), and are recorded in the event `bundle_imported` (`:388-392`). (read)
- **F1 (finding, reasoned from the read code):** the imported session holds no save of audit steps; its audit steps are plain steps of its recipe copy. HOME then shows them as the recipe's own steps, not as audit steps with their reasons and places. This hides the audit from the next user of the session. D-1292 removes this path.

**The session folder on disk (`SPARMVET-VIZ_APP/sessions/<session id>/`).**
- `session.json` (the register, format 10), `<template id>.yaml` (the flat copy of the original), `data/<12 hex><suffix>` (one copy per distinct file, D-1115), `audits/<audit id>/audit_<time>.json` (one save at each Add and each removal) (`session_register.md` 2.2; seen on a real folder in `USER_DIRECTORY/`, read only). (read)
- Each save holds `audit_pipeline` (the steps, each with `place`, `params`, `reason`, `user_verified`, `rows_before`, `rows_after` ...), `t3_plot_overrides` (the Reshuffle seed pins) and `audit_steps_sha256`, a hash of those two (`session_manager.py:700-724`). (read)
- The audit log and the id log live in the app folder, not in the session folder: `logs/audit_logs/<id>.audit_log.jsonl`, `logs/id_logs/<id>.id_log.yaml` (D-0748, D-0894). (read)

**The session zip (Session Management panel).**
- Export: the session folder plus a copy of the id log, at the zip root `<session id>/...` (`session_manager.py:871-886`). **It carries no copy of the audit log** (F2). (read)
- Import: one top folder only (`_checked_member_names`, `:1340-1370`); format number, versions (W8), id clash, every copy the register names present with its recorded sha256; same recipe content and main data as a stored session is refused (D-0743) (`:891-1030`). **It does not check the steps hash of the saves** (F3). (read)
- **Restore** recomputes the steps hash and only **warns** on a mismatch; an empty stored hash is not checked (`app/handlers/session_handlers.py:1100-1113`). D-1296 changes both. (read)

**The audited recipe in HOME.** HOME never writes an audited recipe file: `PlaceAudit.run_of` builds the audit copy in memory from the session's copy and the committed steps (`audit_copy_for`, `app/modules/audit_places.py:145`) and runs it into `audit_tables/`. (read)

**F4 (a second meaning of `audit_of`).** The register's `audits[].audit_of` holds a session id (seen in a real register), while `info.audit_of` in a recipe names an original recipe (D-0339). Same word, two meanings. For the names study (D-1307). (read)

---

## 2. The new zip, and the same session on disk

Example: the demo template `1_test_data_ST22_dummy` (12 data files, 15 joins, 20 plots), one session with two audit steps added one after the other (so two saves):
- **Step 1** at `FastP: Table, T1`: rows where `sample_id` is `S-0042` are removed; reason "Contaminated run, re-sequenced"; user verified.
- **Step 2** at the Result data (T3) of the plot `mlst_bar`: rows with no `ST` records are removed; reason "Unknown sequence type cannot be placed"; note at this place "MLST call failed for 3 samples"; user verified.

Ids, hashes, sample values and times below are invented. Which tables get an `_audited` file follows from what the steps reach (reasoned from the recipe's lineage: FastP feeds `FastP_with_metadata`, `QC_Reads_Anchor` and `ST22_Anchor`); the app computes it.

### 2.1 The zip (Export panel, both ticks on; see OPEN O1 for the other tick settings)

```
20261213_101500_st22_check_results.zip
└── 20261213_101500_st22_check/                  one top folder (as today)
    ├── README.txt                               what each file is; which tables are original, which audited; the session part; "do not edit by hand" (D-1296)
    ├── effective_run.yaml                       the run record: hashes of recipe copy, data, audit steps, versions, seeds, engines, session block
    ├── audit_steps.yaml                         the readable list of the steps: what, where, why, verified, rows before and after, plots built from it (section 4)
    ├── audit_log.jsonl                          the audit log of the session (history, chained by hash), ending before its export record (D-0929)
    ├── audit_log.md                             its human view
    ├── id_log.yaml                              the log of the ids
    ├── report.qmd                               the report source
    ├── report.html                              the report in the format chosen (or report_RENDER_FAILED.txt)
    ├── report_pdf_layout.lua                    the PDF layout filter (as today)
    ├── lineage/
    │   └── lineage_graph.json                   the lineage of every plot (D-1273)
    │
    │   ── results: one folder per table (as built today) ──
    ├── QC_Reads_Anchor/
    │   ├── T1_data.tsv                          original table
    │   ├── T1_data_audited.tsv                  the same table after step 1 (OPEN O4)
    │   ├── T3_data_qc_reads_horizontal_barplot.tsv   the table the plot reads, with the audit steps (audited)
    │   └── plots/qc_reads_horizontal_barplot.svg
    ├── Quast_with_metadata/
    │   ├── T1_data.tsv
    │   ├── T3_data_assembly_quality_dotplot.tsv
    │   ├── T3_data_miaou.tsv
    │   └── plots/assembly_quality_dotplot.svg, plots/miaou.svg
    ├── ResFinder_with_metadata/
    │   ├── T1_data.tsv
    │   ├── T3_data_multi_resistance_by_country.tsv
    │   ├── T3_data_multi_resistance_by_source.tsv
    │   └── plots/multi_resistance_by_country.svg, plots/multi_resistance_by_source.svg
    ├── PlasmidFinder_with_metadata/
    │   ├── T1_data.tsv
    │   ├── T3_data_plasmid_prevalence_by_country.tsv
    │   └── plots/plasmid_prevalence_by_country.svg
    ├── Summary_phenotype_length_fragmentation/
    │   ├── T1_data.tsv
    │   ├── T3_data_phenotype_genome_length_fragmentation.tsv
    │   └── plots/phenotype_genome_length_fragmentation.svg
    ├── ResFinder/
    │   ├── T1_data.tsv, T2_data.tsv
    │   ├── T3_data_amr_heatmap.tsv
    │   └── plots/amr_heatmap.svg
    ├── ST22_Anchor/
    │   ├── T1_data.tsv, T2_data.tsv
    │   ├── T1_data_audited.tsv, T2_data_audited.tsv     after step 1
    │   ├── T3_data_virulence_bar.tsv, T3_data_virulence_variants.tsv
    │   └── plots/virulence_bar.svg, plots/virulence_variants.svg
    ├── MLST_with_metadata/
    │   ├── T1_data.tsv, T2_data.tsv
    │   ├── T3_data_mlst_bar.tsv                 after step 2 (a T3 place has no "_audited" twin: T3 files are always the audited ones)
    │   ├── T3_data_year_distribution.tsv
    │   └── plots/mlst_bar.svg, plots/year_distribution.svg
    ├── QA_AMR_per_sample/        T1_data.tsv, T2_data.tsv, T3_data_qa_amr_genes_per_sample.tsv, plots/qa_amr_genes_per_sample.svg
    ├── QA_ST_with_NA/            T1_data.tsv, T3_data_qa_sequence_type_missing.tsv, plots/qa_sequence_type_missing.svg
    ├── QA_year_types/            T1_data.tsv, T3_data_qa_year_label.tsv, T3_data_qa_facet_by_mapping.tsv, plots/qa_year_label.svg, plots/qa_facet_by_mapping.svg
    ├── QA_L50_integer/           T1_data.tsv, T3_data_qa_l50_integer.tsv, plots/qa_l50_integer.svg
    ├── QA_fanout_exhibit/        T1_data.tsv, T2_data.tsv, T3_data_qa_fanout_rows_per_sample.tsv, plots/qa_fanout_rows_per_sample.svg
    ├── QA_aggregated_no_key/     T1_data.tsv, T2_data.tsv, T3_data_qa_aggregated_no_key.tsv, plots/qa_aggregated_no_key.svg
    ├── QA_population_zscore/     T1_data.tsv, T2_data.tsv, T3_data_qa_population_zscore.tsv, plots/qa_population_zscore.svg
    │   ── tables no plot reads: Tier 1 only (D-0457) ──
    ├── FastP/                    T1_data.tsv, T1_data_audited.tsv (after step 1)
    ├── FastP_with_metadata/      T1_data.tsv, T1_data_audited.tsv (after step 1)
    ├── Summary/  Summary_quality/  Quality_metrics/  Quast/  Bracken/  PlasmidFinder/  MLST/  VirulenceFinder/
    ├── APEC_STEC_virulence_genes/  AMR_phenotype_reference/  metadata_schema/
    ├── Bracken_with_metadata/  AR1_MLST_Serotype_Virulence/          each: T1_data.tsv
    │
    │   ── the session, as it is (NEW; replaces audit_recipe/, data_analysis_recipes_reproducibility/, data_reproducibility/) ──
    └── session/
        └── s_20261213T094512_3fa9c2/            the session folder, byte for byte
            ├── session.json                     the register: recipe copy, data files with their hashes and original names, metadata versions, audits, events
            ├── 1_test_data_ST22_dummy.yaml      the copy of the ORIGINAL recipe, flat, no audit step in it
            ├── audits/
            │   └── a1/
            │       ├── audit_20261213T100212104233.json   save after step 1 (1 step, its hash)
            │       └── audit_20261213T100845662190.json   save after step 2 (2 steps, its hash): the one Restore uses
            ├── data/
            │   ├── 3b1f0c9a2e47.tsv             Summary and Summary_quality (one file read by two tables, kept once)
            │   ├── 7c02d5e81a93.tsv             Quality_metrics
            │   ├── a94e6b0f3c11.tsv             FastP
            │   ├── 0d8c4a7e2b56.tsv             Quast
            │   ├── 5e3a91c0d7f2.tsv             Bracken
            │   ├── c6b2f8a04e19.tsv             ResFinder
            │   ├── 2f7d0e5b9a38.tsv             PlasmidFinder
            │   ├── 91a4c3e6f0b7.tsv             MLST
            │   ├── e08b7a2d5c64.tsv             VirulenceFinder
            │   ├── 4c9f1b6e3a20.tsv             APEC_STEC_virulence_genes
            │   ├── b7e2a0d9c815.tsv             AMR_phenotype_reference
            │   └── 68d3c5f1e9a4.tsv             metadata (metadata_schema, QA_year_types, QA_aggregated_no_key)
            ├── s_20261213T094512_3fa9c2.id_log.yaml      copy of the id log (as the session zip does today, D-0983)
            └── s_20261213T094512_3fa9c2.audit_log.jsonl  copy of the audit log, full (built, ES-4, D-1318)
```

What is gone from the zip: `audit_recipe/`, `data_analysis_recipes_reproducibility/`, `data_reproducibility/`. Nothing in the zip holds an audit id inside a recipe.

### 2.2 The same session on disk

```
<user data>/SPARMVET-VIZ_APP/
├── sessions/
│   ├── index.json                               summary of all sessions (never the truth; not exported)
│   └── s_20261213T094512_3fa9c2/                ← the SAME folder as session/s_20261213T094512_3fa9c2/ in the zip
│       ├── session.json
│       ├── 1_test_data_ST22_dummy.yaml
│       ├── audits/a1/audit_20261213T100212104233.json
│       ├── audits/a1/audit_20261213T100845662190.json
│       └── data/  (the same 12 files)
├── logs/
│   ├── audit_logs/s_20261213T094512_3fa9c2.audit_log.jsonl   ← copied into the zip's session folder (built, ES-4)
│   └── id_logs/s_20261213T094512_3fa9c2.id_log.yaml          ← copied into the zip's session folder (D-0983)
├── tables/  audit_tables/  audit_trial/         stored Parquet tables: rebuilt by key, never exported
└── exports/20261213_101500_st22_check_results.zip            the server copy of the export (D-1100)
```

"The export holds the session as it is" means: every file under `sessions/<id>/` goes into `session/<id>/` unchanged; the two logs are copied in beside them; nothing is added inside the session folder at export. CONFIRM (C1).

---

## 3. What the import does

**Where:** one layout, one reader, four buttons (export and import of the bundle, export and import of the session); each import accepts either zip (D-1317; OPEN O2). It reads only the session part. The results (plots, tables, report) are outputs: they are not read, only cross-checked through `effective_run.yaml` (step 9). CONFIRM (C6).

Every check runs **before anything is written**; the first refusal stops the import, writes nothing, and shows one plain line. The words are PROVISIONAL.

| # | Check | Refusal line (PROVISIONAL) | State |
|---|---|---|---|
| 1 | The file is a readable zip, under the size limits (500 MB zipped, 2 GB unpacked, D-0971 to D-0973); every member name is safe (no `..`, no absolute path, no link) | as today: "The file is not a readable zip (...)", "The zip is over ... MB", "... holds a link or a special file" | built for the session zip; reused |
| 2 | It holds exactly ONE session folder (`session/<id>/session.json`) | "This zip holds no session, so it cannot be imported. Nothing was written. " / "This zip holds two sessions; an export or a session zip holds one. Nothing was written." | new |
| 2b | A zip in the old bundle layout (`data_analysis_recipes_reproducibility/`, no session folder) is recognised, not read (D-1298) | "This zip was made by an older version of the app (it holds a reproducibility recipe, not a session). It cannot be imported. Nothing was written." | new (CONFIRM C10) |
| 3 | The register and every save carry this app's format number (10) | as today ("... was saved by an older version of the app and cannot be opened") | built |
| 4 | App, polars and plotnine versions of the register and the newest save equal this app's (W8, D-0961) | as today (`session_version_refusal`, names both versions) | built |
| 5 | The folder name equals the session id in the register and in every save; no screen-id clash | as today | built |
| 6 | Every copy the register names (the recipe copy, every data file, every metadata version) is inside the folder, present, with its recorded sha256 | as today: "... its copy of <file, date> is not the file the session recorded (its content changed after the zip was made)" | built |
| 7 | **Every save's steps match their hash**: `audit_steps_sha256` recomputed from `audit_pipeline` and `t3_plot_overrides`; a save with no hash, or an empty one, is refused the same way (D-1296, no exception for older files) | "The audit steps in <save file, date> do not match their recorded checksum: the file was changed after the app wrote it. Files of a session or an export must not be edited by hand. Nothing was written." / "... have no recorded checksum, so they cannot be checked. Nothing was written." | new (DECIDED, D-1296) |
| 8 | Every save belongs to this session and this copy: its recipe hash equals the copy's, its main data hash equals the register's | "The audit steps in <save> were made on another recipe copy (or other data) than the one in this session. Nothing was written." | checked at Restore today (`session_register.md` 8); moved forward to import (CONFIRM) |
| 9 | When the zip is an export (it holds `effective_run.yaml`): the session folder is the one the results were made from: the run record's `session.recipe_sha256` equals the hash of the session's recipe copy, its `session.main_data_hash` equals the register's main data hash, and its `audit_steps_sha256` equals the steps hash of the newest save (D-1324 names no fields; these are the fields as built) | "The session in this zip is not the one its results were made from (<which: recipe, data, audit steps> differs from effective_run.yaml). Nothing was written." | new (CONFIRM C8) |
| 10 | The recipe copy is an original: it holds no audit id, no `info.audit_of`, no old two-list key (D-1290, D-1280) | "The recipe copy of this session holds audit steps written into it. A session keeps the original recipe; its audit steps are kept apart, in audits/. Nothing was written." | new (DECIDED, D-1290) |
| 11 | The recipe copy passes HOME's gate (structure, names, actions; the same check the bundle import calls today, `engine_load_problems` with `name_check`) | "The recipe of this session could not be loaded: <reason>. Nothing was written." (D-0207 wording for old plot names) | built in the bundle import; moved |
| 12 | A stored session with the same recipe, the same main data AND the same audit steps exists (D-1325, which refines D-0743, D-1062) | as today: names the stored session; "use it, or delete it and import again" | built for recipe and data; the audit-steps part is new (D-1325) |
| 12b | A stored session with the same id but other content (differing audit steps can be kept both, D-1325) | as today: replace, keep both, or cancel | built |

**Then it writes (all or nothing):** unpack into a scratch folder; add the register event `imported` (from which session id; from which export name with the hashes of its run record, PROVISIONAL fields); restore the id log copy and the audit log copy into the app folder under the session's id (built, ES-4: the chain of the carried log is checked before any write, a broken chain refuses the whole import with check row 13; the restored log goes on with ONE record of the kind `imported`: `from_session_id`, `from_export`, `export_run`, `carried_records`, `carried_last_hash`, PROVISIONAL field names; a zip that holds no log copy is imported with no log made up, the next step opens a new one); move the folder into `sessions/`. A failure at any point removes everything it made (as the session zip import does today).

**What the user sees:** "Imported as a session of '<template label>' (<session label>). Find it in Session Management and press Restore." (PROVISIONAL). The import never opens the session (D-0950).

**Restore (the user presses it):** the checks of `session_register.md` section 8 run again (copies present and unchanged, D-0744; versions; the save's recipe and data), and **the steps hash is now a refusal, not a warning** (D-1296): `session_handlers.py:1100-1113` changes from `_notify(... warning)` to a refusal with the line of check 7, and an empty hash is refused too. A template that is not in this deployment: Restore runs on the session's own copy and says so (D-1252, built). After Restore, HOME builds the audited recipe in memory from the copy and the newest save, as it does for any session.

**What the hash proves, honestly (CONFIRM C13).** The steps hash is stored in the same file as the steps. It shows an edit made by hand or by accident; it does not stop a person who recomputes the hash. D-0331 says the same of the old audit recipe hash. Check 9 adds a second record (the run file of the export), and the chained audit log a third; together they make an undetected edit harder, not impossible.

---

## 4. What the report and the steps list show

D-1292: "The report and the audit steps list must show what was done, where and why." Today `audit_steps.yaml` has `steps_by_place` (id, written at, started from plot, action and parameters, reason, committed at, plots built from it, user verified, verified at), `decisions`, `steps_set_aside`, `plot_seeds`; the report has an "Audit steps" table (Step, Written at, Action, Details, Justification, Plots built from it) (`export_specification.md` 7 and 11). The design keeps both and adds what is missing for "what, where, why".

**`audit_steps.yaml`, one step (example; new fields marked, all names PROVISIONAL):**

```yaml
steps_by_place:
  - id: 9c4e2a71b0d84f6e8a13c5d27f90e1b4
    what: rows with no ST records are removed            # NEW: the one sentence of the filter-words function (D-0806, D-0811)
    written_at: MLST_with_metadata, Result data (T3) of the plot mlst_bar
    place: T3:mlst_bar
    action: modif_filter
    params: {column: ST, op: is_not_null, na: remove}
    reason: Unknown sequence type cannot be placed
    note_at_place: MLST call failed for 3 samples      # NEW (D-1291 names the note of the place)
    comment_in_recipe: "Unknown sequence type cannot be placed; Note at this place: MLST call failed for 3 samples; 2026-12-13"   # NEW: the comment the step carries in the audited recipe HOME runs (D-1291)
    who: EV                                              # NEW in this file (already in the audit log, D-0677)
    committed_at: 2026-12-13T10:08:45+01:00
    rows_before: 214                                     # NEW in this file (already in the save)
    rows_after: 211
    plots_built_from_it: [mlst_bar]
    user_verified: true
    verified_at: 2026-12-13T10:08:45+01:00
```

**`README.txt`, new paragraph (PROVISIONAL words):**

```
The session (session/s_20261213T094512_3fa9c2/)
  This folder is the session as the app kept it: the ORIGINAL recipe (1_test_data_ST22_dummy.yaml,
  unchanged), the data files (data/), and the audit steps (audits/), each save with its checksum.
  There is no audited recipe file: the app rebuilds the audited tables and plots from the original
  recipe and the audit steps. To work on this analysis again, import this zip in the Session
  Management panel and press Restore.
  Do not edit any file of this folder by hand: the app refuses a changed file at import and at Restore.
Original and audited tables
  <table>/T1_data.tsv and T2_data.tsv are the original tables. <table>/T1_data_audited.tsv and
  T2_data_audited.tsv are the same tables after the audit steps (only for a table a step changes).
  <table>/T3_data_<plot>.tsv is the table each plot was drawn from, with the audit steps applied.
```

**Report, Technical part, excerpt (PROVISIONAL words; the table exists, the paragraphs and the listing are new):**

> **Audit steps: what was done, where and why**
>
> 2 steps were added in this session (audit a1), both marked "user verified" (2 of 2 places).
>
> | # | What | Where | Why | Rows | Plots built from it |
> |---|---|---|---|---|---|
> | 1 | rows where sample_id is S-0042 are removed | FastP: Table, T1 | Contaminated run, re-sequenced | 96 → 95 | qc_reads_horizontal_barplot, virulence_bar, virulence_variants |
> | 2 | rows with no ST records are removed | Result data (T3) of mlst_bar | Unknown sequence type cannot be placed. Note at this place: MLST call failed for 3 samples | 214 → 211 | mlst_bar |
>
> **Recipe as run: not in the report (D-1320, O6).** The audit table above is the only listing of the steps; the old listing of the recipe as run is in `.claude/outdated/design/export_as_session_DESIGN_open_choices_2026-12-13.md`.

The words of a step come from the one filter-words function (D-0806, D-0811); the sentences above approximate them. The coverage of each decision and the PARTIAL DECISION flag (D-0782) stay as built.

---

## 5. What happens to each part

| Part | Today | New | Tag |
|---|---|---|---|
| `audit_recipe/<id>_audit.yaml`, `audit_recipe/ERROR.txt` | written in Audit mode (`export_handlers.py:1771-1792`) | not written | DECIDED (D-1292) |
| `data_analysis_recipes_reproducibility/<id>.yaml` (baked recipe) | with the tick (`:1808-1815`) | not written | DECIDED (D-1292) |
| `data_reproducibility/` | with the tick (`:1819-1826`) | replaced by `session/<id>/data/` (the session's own copies, stored once: the "data once" of D-0492 holds) | DECIDED (D-1292); data once: D-0492 part that stands |
| `original/`, `final_audited/` (D-0490, D-0492 layout) | never built | not built; the session folder is the "original" (the recipe copy) plus the steps; the results part shows original and audited tables side by side | DECIDED (D-1292 replaces D-0492 in part, D-1268) |
| The reproducibility part (the tick) | recipe + data | the data copies of the session part (D-1315: no tick; every bundle holds the session part, data included) | DECIDED (D-1315) |
| The key check (`EXPORT_NOT_CREATED.txt`) | compares the view's keys with the files now | stays; also checks that the newest save's steps hash equals the steps the view shows, else nothing is exported | CONFIRM (C4) |
| `bundle_importer.py` | reads the old bundle, makes a session from the baked recipe | removed; one session reader (section 3); its tests replaced | DECIDED (D-1298) |
| The four import legs (data, engine, recipe, t3_steps) and the field `legs` of the event `bundle_imported` (built 2026-12-13) | inform only | become refusals (checks 4, 6, 7, 9); the event becomes `imported` with the export's name and run hashes | DECIDED (D-1296, D-1298); fields PROVISIONAL |
| The `_audit` suffix (`AUDIT_RECIPE_SUFFIX`, `audit_places.py:269`; name budget measured with it, `name_budget.py:72-73`, D-1126) | the id of the exported audit recipe | no file carries it; the room in the name budget can be freed; the in-memory copy's id is for the names study | OPEN for NAMES-STUDY (D-1307), not here |
| `audit_recipe_of`, `audit_recipe_id`, `audit_recipe_sentence`, `bake_place_steps` (`audit_places.py`) | the export's writers | removed (the in-memory audit copy keeps `audit_copy_for`) | CONFIRM |
| `bake_plot_seeds`, `seeds_added_to_recipe` (run file) | the export's seeds written into the baked recipe | removed: the Reshuffle pins travel in the saves, the recipe's own seeds in the copy; `seeds_per_plot` and `seed_source_per_plot` stay | CONFIRM (C7) |
| `T1_data_audited.tsv`, `T2_data_audited.tsv` | in an export made in Audit mode (D-0619) | kept (D-1319, O4 a) | DECIDED (D-1319) |
| `T3_data_<plot>.tsv`, plots, report, `audit_steps.yaml`, logs, lineage, README, `effective_run.yaml` | built | stay; README and report get section 4's text | DECIDED (D-1269, D-1273, D-0679, D-0575) |
| The original recipe always in the export (D-1267) | not built as such | it is the session's copy in `session/<id>/` (also in a Publication-only export under OPEN O1 option b) | CONFIRM |
| D-0690, the recipe switch (HOME reads the original or the audit recipe) | parked direction; AGENT line, PROVISIONAL; D-0694 (Eve) says clashes are checked by a run "when it is reached" | no longer needed: there is no audit recipe file to read, templates are never read as sessions (D-1295), and Compare already shows original and audited in a session. Recommendation: close RECIPE-SWITCH-AUDIT-RECIPE as dissolved by D-1292 and D-1295 | CONFIRM (C5) |
| The audit log on import | not carried by the session zip; the bundle import starts a new log | carried; a record of the new kind "imported" (D-1318, O3 a) | DECIDED (D-1318) |
| `HASH-REC-BUILD` (D-1276): the hash `AR` of the generated audit recipe | not built | `AR` has no object any more; `Rec` (steps with reasons and the event log) stays | CONFIRM (C14) |

---

## 6. Guarantees: what stays, what is lost

**Stays (reasoned):**
- The same data and recipe give the same result: the zip holds the exact data copies, the exact recipe copy and the exact steps, each hashed; the import refuses any difference (section 3); the app rebuilds the audited results from them. The round-trip test of slice ES-3 proves it (export, import into an empty app folder, Restore, every rebuilt T3 and audited table equals the file in the zip).
- Nothing hides a step: the steps stay audit steps, with reason, place, who and verification. Today's bundle import hides them inside the recipe (F1); that ends.
- A reader without the app can still read everything: the original recipe (YAML), the data (TSV), the steps in words (`audit_steps.yaml`, report), the original and audited tables, and the plots.

**Lost (honest):**
- **A single recipe file that runs the audited analysis by itself: loss accepted (D-1311, 2026-12-13).** Today `audit_recipe/<id>_audit.yaml` (and the baked reproducibility recipe) can be run by the engine alone (`test_audit_recipe_runs_alone`), with no HOME audit machinery. After D-1292 the audited analysis is rebuilt only by the app's audit code (import, Restore). Her reason, reformulated: the export holds the audit steps, the original recipe and the original data, so everything can be applied again by an import into the app, on the same or another computer; there is no automatic rerun of an audit, because audit steps are added interactively and belong to one dataset; what should apply generally is changed in the recipe, not in the audit. This drops the second sentence of D-0622 (section 7). O5 is decided (a); no command-line rebuild is planned.
- **No rerun "without the app" at all, as before.** Neither the old nor the new zip can be rerun without SPARMVET: the recipe always needs its engine. And an import refuses another app, polars or plotnine version (W8, D-0961), as the old bundle import did. So years later, the audited results are rebuilt only with the version named in `effective_run.yaml`. This is not new; it is said here because the question was asked.
- **An exported file that opens in the recipes folder or in BLUEPRINT.** Intended: D-1290 refuses it there.

---

## 7. Records that still say otherwise (rule H: reported, not resolved here)

D-1292 replaces D-1268, and D-0977 and D-0492 where they ask for an audit recipe file. These lines, all DECIDED by Eve, also ask for an exported audit recipe or rest on one, and are **not named** by D-1292:

| Line | What it says | Effect of D-1292 (proposed mark, after Eve's yes) |
|---|---|---|
| D-0622 (2nd sentence) | "The full audit recipe can be exported and run independently." | contradicted; replaced in part. Settled by D-1311 (2026-12-13): the second sentence is dropped; O5 (a) |
| D-0148 | the audit export exports the audit recipe with the steps added | replaced in part |
| D-0187 | with an audit, both modes use the audit recipe and the data, hashed | replaced in part: both use the session (recipe copy + steps + data), hashed |
| D-0193 | the recipe with audit steps is "for a computer" | replaced in part: the computer form is the session; the report's listing is for reading |
| D-0324 | the export holds the audit recipe as the recipe that produced the figures | replaced in part |
| D-0102 (export part) | the AUDIT recipe is "the export" | replaced in part; the in-memory copy stays |
| D-0331 | a hand-edited audit recipe is detected by its hash at reopening | moves to the saves (D-1296 does it) |
| D-0333 | an audit record with the hash of the audit recipe beside it, the hash in the run file | the steps hash (already in the run file) takes its place |
| D-0328, D-0339 | `info.audit_of` in the audit recipe | lives only in the in-memory copy, if at all (D-1290) |
| D-1051 | the export writes `<id>_audit.data.yaml` | nothing to write; the task is closed |
| D-1126 | the name budget counts `<id>_audit` | no file needs the room; NAMES-STUDY |
| D-1291 | "The recipe must work on its own, without `audit_steps.yaml`" | reading (CONFIRM C2): "the recipe" is the audited recipe HOME builds in memory; it runs from the copy and the saves and never reads `audit_steps.yaml`. Its comment is visible only in the report listing (OPEN O6) |

Also found (not a contradiction of a decision, a gap): the session zip carries no audit log (F2), so an imported session today has its steps but not their history.

---

## 8. Choices (DECIDED 2026-12-13 where marked; the old options are kept for the reasons)

Science first: none of the recommended options changes a result; the ones marked ⚠ would hide something or lose a guarantee. The decided option is marked DECIDED in each header.

**O1. The two ticks (Publication, Reproducibility; D-0298) with a session part. DECIDED: option (a) in full, with a separate selection export (D-1315, D-1316).**
- (a) Every export holds the whole session, data included; the Reproducibility tick goes. Pro: every zip can be reimported; simplest. Con: raw data always leaves the app (D-0301 warns, but there is no way to share figures without data); changes D-0298.
- (b) **The session folder is always in the zip; its `data/` copies only with the Reproducibility tick.** A zip without them is refused at import with a plain line (check 2 words adapted). Pro: keeps D-0298 and D-0301; the original recipe and the steps are always in the zip (D-1267: written once, inside the session folder); one layout. Con: a Publication-only zip looks like a session but cannot be imported; the register lists the names, dates and hashes of the data files (already in README today).
- (c) The session folder only with the Reproducibility tick; a Publication-only zip writes the recipe copy and the steps list elsewhere. Con: two layouts for the same content.
- **Recommendation: (b).**

**O2. One reader: the Session Management zip and the place of the Import button. DECIDED: one layout, one reader, four buttons; each import accepts either zip (D-1317).**
- (a) **One layout: the Session Management "Export session" writes the same shape as an export with no results (`<name>/README.txt` + `<name>/session/<id>/`); one Import button, in Session Management; the Export panel's "Import a bundle" goes.** Pro: one writer, one reader, one place; the import makes a session, so it sits with sessions. Con: session zips made before the change are refused (the app is not in production; D-1298's line of thinking); the Session Management import is gated with sessions, not by its own flag (D-0030 asks import to be on only by configuration: to check in the build).
- (b) Two shapes, one reader: the reader accepts the session folder at the zip root (today's session zip) or under `<top>/session/` (export). Pro: old session zips still import. Con: two shapes to test and document.
- (c) Remove "Export session" from Session Management; the Export panel with only Reproducibility ticked is the session zip. Con: the Export panel needs a recipe open and builds plots and the report; exporting a session becomes slow and needs HOME open.
- **Recommendation: (a).**

**O3. The audit log of an imported session. DECIDED: option (a), with the record kind "imported" (D-1318).** (Today: not carried by the session zip, F2.)
- (a) **The session part carries a full copy of the audit log; the import restores it as the log of the new session and continues its chain with one new record kind "imported" (the list of record kinds is closed, D-0679: the new kind needs Eve's yes). A carried log whose chain is broken is refused like a changed file (the reading of D-1296).** Pro: the history (who, when, removed ids) follows the steps; the next export of the imported session has the whole story. Con: a new record kind; size (the log holds all removed ids, D-0688).
- (b) Carried for reading only; the imported session starts a new log whose first record names the carried log's last hash. Con: the history is split across two files.
- (c) As today: not carried. ⚠ The history of the steps is lost at import.
- **Recommendation: (a).**

**O4. `T1_data_audited.tsv` and `T2_data_audited.tsv` (D-0619 decided them; D-1292 does not name them). DECIDED: option (a), kept (D-1319).** They are the tables at T1 and T2 after the audit steps, for a reader who has no app: without them only the plot tables (T3) show the audited data.
- (a) **Keep them (D-0619 stands).** Pro: a reader sees where each step changed a table, without rebuilding. Con: size.
- (b) Drop them: the session rebuilds them. ⚠ A reader without the app no longer sees the audited intermediate tables.
- **Recommendation: (a).**

**O5. Rerunning the audited analysis without HOME (section 6). DECIDED (a), D-1311, 2026-12-13.** Her answer: the export is applied again by import; no automatic rerun of an audit. Options (b) and (c) below are not built.
- (a) Accept the loss: the audited results are rebuilt only by import and Restore. Con: no headless path for pipelines, Galaxy or a reviewer's script; D-0622's sentence is replaced.
- (b) **A command-line script (`assets/scripts/`, argparse) that takes an export zip or a session folder, runs the same checks as the import, builds the audited recipe in memory with the same function as HOME (`audit_copy_for`) and writes the audited tables and plots into a folder the user names. No recipe file is written into the zip or the session.** Pro: keeps D-1292 and the ability of D-0622; one code path with HOME; a test can compare its output with the zip. Con: one more tool to keep. Later slice (ES-8), not in the first build.
- (c) Write the audited recipe into the zip as a read-only file. ⚠ Contradicts D-1292. Not recommended.
- **Recommendation: (b), built after the main slices.**

**O6. The "Recipe as run" listing in the report (section 4). DECIDED: the report has no recipe listing; its audit table shows what, where, why, the number of samples removed (to be checked in code), the plots by name and the date (D-1320). Option (b) below, not (a).**
- (a) **Yes, in the Technical part: the tiers that hold an audit step, own steps then audit steps with their D-1291 comment; text, not a file.** Pro: shows where each step stands among the recipe's own steps; the only place D-1291's comment is visible after D-1292. Con: a longer report; a reader may take it for a recipe (the heading says it is not).
- (b) No; the steps table is enough. Con: the order relative to the recipe's own steps is not shown.
- **Recommendation: (a).**

**O7. An export when there is no saved session** (ghost save off, as in the `qa` app features; a user folder that cannot be written, D-0581). DECIDED: option (b), with the temporary build: the export builds a session folder at export time in a temporary place and removes it afterwards; every bundle holds the session part (D-1321).
- (a) **The export holds no session part, and README and one notice say so plainly ("This analysis has no saved session, so this export cannot be imported. Its results are complete.").** Pro: honest; one writer of registers. Con: tests under `qa` that need the session part must use a setup with saving on.
- (b) The export builds a session folder from the view at export time. Con: a second writer of registers; the zip would hold a "session" the app never had.
- (c) Refuse the whole export. Con: blocks a reader who only needs the results.
- **Recommendation: (a).**

---

## 9. CONFIRMED (D-1324, 2026-12-13; C9 replaced by D-1325)

Eve confirmed C1 to C14 on 2026-12-13 (D-1324). Addition of D-1324: audit steps MUST be read and applied at import, and the fingerprints cover `audit_steps.yaml` and the output files as well. Additions of D-1330: the steps hash is the audit steps plus the stored Reshuffle seed pins.

- **C1.** The session folder goes into the zip unchanged (every save, the copy, the data copies, the register), under `session/<id>/`; nothing inside it is written at export (D-1292 "as it is").
- **C2.** No audited recipe file exists anywhere. The only place an audit id or `info.audit_of` can exist is the audited recipe HOME builds in memory; a session's recipe copy that holds them is refused at import and Restore (D-1290, check 10). D-1291's "the recipe works on its own" is read as D-1311: the comments of the recipe are understandable without the audit steps file (`audit_steps.yaml`), which is the record of the audit. Restore and Import also run the recipe check with profile `audit` on the session's copy and refuse a copy that fails it (D-1313).
- **C3.** The lines of section 7 get a mark "replaced in part by D-1292" (a scribe, after Eve's yes).
- **C4.** The key check stays; the export also refuses (nothing exported) when the newest save's steps differ from the steps the view shows.
- **C5.** RECIPE-SWITCH-AUDIT-RECIPE is closed as dissolved (D-1292, D-1295); D-0690 (an agent line) and D-0694 lose their object.
- **C6.** The import reads only the session part; it is all or nothing; the results are not read.
- **C7.** Seeds: the Reshuffle pins travel in the saves, the recipe's own seeds in the copy; `bake_plot_seeds` and `seeds_added_to_recipe` go.
- **C8.** An export whose session folder does not match its own `effective_run.yaml` is refused at import (check 9; an extension of D-1296's "an altered file is refused").
- **C9 (replaced by D-1325, 2026-12-13).** A duplicate is the same recipe, the same main data AND the same audit steps: refused, and the stored session is named. Differing audit steps can be kept both. The session list shows who last changed a session and when (changes D-0743, refines D-1062). Old wording: `.claude/outdated/design/export_as_session_DESIGN_open_choices_2026-12-13.md`.
- **C10.** An old bundle is recognised and refused with one line (D-1298: not read).
- **C11.** A new ADR supersedes ADR-097 on the reproducibility add-on and the bundle import (its decisions 6 and 7 and point 4) and ADR-099 point 8 on the forked recipe; the UML model is checked (workspace standard, UML and ADR sync).
- **C12.** The register field `audits[].audit_of` (a session id) and the recipe key `info.audit_of` share a word with two meanings: given to NAMES-STUDY (F4).
- **C13.** The steps hash shows a hand or accidental edit; it cannot stop someone who recomputes it (as D-0331 says of the old hash). The documentation says so.
- **C14.** `AR` of D-1276 (the hash of the generated audit recipe) has no object; `Rec` stays for HASH-REC-BUILD.

---

## 10. The build (after Eve's answers)

Each slice: tests first, a test that can fail (break the code once), one worktree, reviewer before merge. Tags follow `CLAUDE.md` section 2.

| Slice | What it changes | Tests first | Tag | After |
|---|---|---|---|---|
| **ES-0** | The ADR (C11): ADR-108, being written on branch `task/es0-adr`; the supersede marks on ADR-097 and ADR-099 point 8 | review of the text against D-1290 to D-1298 | `[opus/high]` | Eve's answers |
| **ES-1** | (task AUDIT-STEPS-HASH-REFUSAL, now being built) Restore and today's session-zip import refuse a save whose steps do not match their hash, or have none (D-1296); `session_handlers.py:1100-1113` from warning to refusal | an altered reason in a save; a save without `audit_steps_sha256`; an empty hash; at Restore nothing is applied and the line is shown; at zip import nothing is written | `[sonnet/medium]` | nothing (can start now) |
| **ES-2** | One writer of the session part, used by the Export panel and by Session Management (O2); the export writes `session/<id>/` (data per O1), the log copies (O3), the steps check of C4, the line of O7; it stops writing `audit_recipe/`, `data_analysis_recipes_reproducibility/`, `data_reproducibility/` | every member of `session/<id>/` equals the file on disk byte for byte; no member under the three removed folders; a view whose steps differ from the newest save gives `EXPORT_NOT_CREATED.txt`; Publication-only has no `data/`; no saved session gives the O7 line | `[sonnet/high]` | ES-0 |
| **ES-3** | One reader (section 3, checks 1 to 12), replacing `bundle_importer.py` and the reader of `import_session_zip`; the event `imported` with the export's name and hashes; the four buttons per O2 (D-1317) | one test per refusal, each asserting nothing was written; the round trip: export the demo session with two steps, import into an empty app folder, Restore, every rebuilt `T3_data_<plot>.tsv` and `*_audited.tsv` equals the zip's file (replaces `test_audit_recipe_runs_alone`); an old bundle is refused with its line | `[sonnet/high]` | ES-2 |
| **ES-4** | The audit log carried and continued (O3 a): the copy restored on import, its chain checked, the record kind "imported" | the imported session's log is the carried log plus one record and its chain verifies; a carried log with a broken chain is refused; delete the session deletes the restored log | `[sonnet/medium]` | ES-3, Eve's yes to the record kind |
| **ES-5** | README, report and `audit_steps.yaml` (section 4): what, where, why; no "Recipe as run" listing (D-1320, O6); the README paragraph on the session folder with "do not edit by hand" (D-1296); the "recipes folder" sentence removed (D-1290) | README and report name every step's place, reason, rows and plots; no text names `audit_recipe` or the recipes folder; the report renders in HTML, PDF and Word | `[sonnet/medium]` | ES-2 |
| **ES-6** | Remove what lost its use: `audit_recipe_of`, `audit_recipe_id`, `audit_recipe_sentence`, `bake_place_steps`, `bake_plot_seeds`, `seeds_added_to_recipe`, `bundle_importer.py` and its tests (`test_bundle_importer.py`, `test_bundle_reimport.py`, `test_bundle_import_failures.py`, `test_bundle_import_session_browser.py`, `test_audit_recipe_runs_alone.py`), adapt `test_export_readme_reproducibility.py`, `test_export_download.py`, `test_audit_places_export.py`; the `_audit` room of the name budget waits for NAMES-STUDY | a test that no code writes the removed folders; the full headless suite and the selected browser tests | `[sonnet/medium]` | ES-3, ES-5 |
| **ES-7** | Documentation and records: `export_specification.md` (sections 1, 3, 4, 6, 9, 13, built-differs list), `session_register.md` (sections 10, 15, 16), the user guide (`understanding_your_export.qmd`, `audit_pipeline.qmd` sections at lines 25-33 and 132-134, `container.qmd:199`, the glossary), `current_limits.md`, `@deps`, the UML check; a scribe marks the ledger lines of section 7 | `check_doc_links.py`; the old-words audit | `[sonnet/medium]` | ES-6 |

Order: ES-1 can start at once (it is independent). Then ES-0, ES-2, ES-3 in a row; ES-4 and ES-5 after ES-3 and ES-2 (they touch different files and can run side by side); ES-6, then ES-7.

**Existing tasks this closes or changes:**

| Task | What happens |
|---|---|
| EXPORT-REPRODUCIBILITY-TWO-PARTS | closed: replaced by D-1292; the build is ES-2 and ES-3 |
| AUDIT-STEPS-HASH-REFUSAL | closed by ES-1 (Restore, session zip), ES-3 (the one import) and ES-5, ES-7 (the documentation) |
| AUDIT-IDS-ONLY-IN-SESSION | overlap: the import and Restore check of the copy (check 10) is in ES-3; the README text is in ES-5. Its own part (refusal in the recipes folder and in BLUEPRINT, profiles `run` and `build`) stays its own task and can start now |
| RECIPE-SWITCH-AUDIT-RECIPE | closed as dissolved (C5), after Eve's yes |
| AUDIT-FALSE-LINE-ORIGINAL-STEP-REMOVED | after ES-3 and ES-6: `integrity_errors` is then used only for the in-memory copy (`audit_run.py:466`, `table_keys.py:450`); the task checks with a test whether the false line can still come and fixes it or closes with the evidence |
| D-1051 task (`<id>_audit.data.yaml`) | closed: nothing to write |
| HASH-REC-BUILD | no longer waits for this design; `AR` dropped (C14) |
| IMPORT-LEGS-IN-SESSION-EVENT (done), BUNDLE-IMPORT-GAPS (done) | their code goes with `bundle_importer.py` in ES-6; the event `imported` of ES-3 carries what the legs recorded |
| EXPORT-TWO-TICKS-D0298 | meets O1: build it with ES-2 so the two ticks are made once |
| NAMES-STUDY | gets F4 and the `_audit` suffix question (the name budget room) |

---

## Sources

Read: `.claude/workflows/decision_compliance.md`, `.claude/workflows/agent_principles.md`, `.claude/design/export_specification.md`, `.claude/design/session_register.md`, `.claude/design/home_audit_what_is_true_now.md`, the ledger lines D-1290 to D-1310 and D-0005, D-0013, D-0030, D-0040, D-0050, D-0102, D-0120, D-0148, D-0187, D-0192, D-0193, D-0207, D-0298, D-0301, D-0324, D-0328, D-0331, D-0333, D-0339, D-0354, D-0389, D-0435, D-0490, D-0492, D-0535, D-0619, D-0622, D-0690, D-0694, D-0743, D-0950, D-0961, D-0975, D-0977, D-0981, D-0983, D-1051, D-1053, D-1062, D-1252, D-1267, D-1268, D-1269, D-1270, D-1272, D-1280; the scout report `tmpAI/reports/answers_2026-12-13_scout.md` (List 2).
Code read: `app/handlers/export_handlers.py` (104-117, 262-275, 803-860, 1355-1372, 1470-1560, 1735-1870, 2040-2085), `app/modules/bundle_importer.py` (1-130, 270-424), `app/modules/session_manager.py` (690-740, 860-1060, 1340-1370), `app/handlers/session_handlers.py` (228-240, 1085-1130), `app/modules/audit_places.py` (248-299), `app/modules/audit_view.py` (40-110), `app/modules/session_data.py` (209-220), `app/modules/name_budget.py` (8, 72-92), `app/modules/orchestrator.py` (80-90). Ran: `tables_no_plot_reads` on the demo recipe copy (scratch command, nothing written).
