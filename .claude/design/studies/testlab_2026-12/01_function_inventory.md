# TEST_LAB step 1: inventory of the intended functions, what HOME needs, what runs, the gaps

Date 2026-12-10. Read-only study; no repository file was edited. No recommendation. `tmp.md` not read. `USER_DIRECTORY/` not used. `.claude/outdated/` was not needed (the history of the plan is in the live `lab_revision/` pages).

**Labels.** run = I ran it now (scripts under `tmpAI/panel/testlab_study/scratch/inventory/`, `./.venv/bin/python`); read = read at file:line; cited = from an earlier page of this study (`scientist.md` = SCI, `architect.md` = ARC, `user.md` = USR, `review_sonnet.md` = REV, `00_scout_decided_state.md` = SCOUT) or from `.claude/design/lab_revision/` (`02_planned_vs_existing.md` = LR02, `04_what_test_lab_must_be.md` = LR04); not re-run here. DECIDED = ledger line taken by EVE.

Short names: `H` = `app/handlers/test_lab_handlers.py`; `SC` = `libs/test_lab/src/test_lab/scaffolder.py`; `BS` = `bootstrapper.py`; `AQ` = `aqua_synthesizer.py`; `AN` = `anonymiser.py`; `RF` = `reformatter.py`; `EX` = `extractor.py`; `CORE` = `libs/id_reconciliation/src/id_reconciliation/core.py`.

---

## 1. Intended functions (planned, and what exists)

Sources: `.claude/design/spaces/TEST_LAB.md` (TL), ADR-084, `rules_test_lab.md`, `developer_workflow.md`, ledger (DECIDED lines), `tasks.md`, `docs/workflows/test_lab_sdk.qmd`, `docs/appendix/test_lab_rationale.qmd`, git log (first commit of the space: `34ef9d3c` "Add test lab for synthetic data generation and reconciliation"; ID library `308b2621`; anonymiser `0fb96493`; Test Lab UI `2316b42d`; format-1 adaptation `0a2b56df`, `d3adf592`, `dd4d7125`). The full planned-vs-existing table with 100+ rows is LR02; this table keeps one row per function and the facts that matter for a data-preparation judgement.

"Reach" = reachable in the app (flag `test_lab_enabled`: true only in `developer` and `qa`, `config/app_features/developer.yaml:16`, `qa.yaml:30`; D-0884 and D-1098: the demo and the release load neither BLUEPRINT nor TEST_LAB).

### 1.1 Tools in `libs/test_lab/`, `libs/id_reconciliation/`

| Tool | Meant for (data-preparation problem solved) | Planned in | State | Reach | Works? (evidence) | Spec gap | Decisions |
|---|---|---|---|---|---|---|---|
| File reformatter (`RF`: `convert_xlsx`, `convert_csv`, `convert_folder`) | Files from collaborators or pipelines are Excel or comma/semicolon files; HOME's Data Import accepts only `.tsv`/`.parquet` (`app/modules/data_import_check.py:123-135`) | TL "Data Reformatting"; D-0602; D-0707; task TESTLAB-REFORMAT-CONVERSION (`tasks.md:831`) | built; UI exists (`H:880-992`) although `RF:21` still says "UI not yet built" | developer/qa | run: comma file with BOM and a quoted comma gives a correct TSV (BOM dropped by the reader). Semicolon Latin-1 file: crash `ComputeError: invalid utf-8 sequence` (raw Polars error, no encoding option). Cited: all columns read as text (`RF:114`); empty line becomes a null row, NBSP kept, no counts (SCI F6) | D-0707 (cleaning, counts: UTF-8, BOM, CRLF, NBSP, trim, empty lines) NOT built (SCOUT B7). Note run below (section 3.3): HOME's read already copes with BOM, CRLF, NBSP (with `strip: true`) | D-0602, D-0707, D-0595/0596/0597 |
| Excel extractor (`EX.XlsxExtractor.extract(excel, config, out_dir)`) | Multi-sheet workbook to one TSV per sheet with a config | TL "XLSX to TSV"; `docs/workflows/test_lab_sdk.qmd` stage A | library + tests only; no caller in `app/` (SCOUT 3) | script/library only | not run (needs a config file; no app path) | the reformatter's `convert_xlsx` does the same job without a config: two mechanisms | D-0602 (Excel converter is LAB, developer for now) |
| ID reconciliation (`CORE.IDReconciliationEngine`; UI `H:58-315`) | Two files hold the same sample written differently; find the transformation that makes the join key match; a person confirms | TL "ID Reconciliation Engine", ADR-084, Eve's plain words 2026-11-08 (TL) | built for TWO files, one key each | developer/qa | run (section 3.2): pairwise only; no check across a set; duplicates and trailing spaces not reported; fuzzy pairs unrelated ids at 0.75. Cited: global step breaks matches (SCI F1), defects xfail (`libs/id_reconciliation/tests/test_suggested_steps.py:87,96,105`) | TL promises 2-6 files, certainty per pair with per-pair confirmation, chunked review, recode workflow, many-to-many reason, saved/reusable transformation: none of these are on screen (LR02 section C) | D-0589..D-0594, D-0946, D-0951 (the app does not modify ids; it warns), task TESTLAB-ID-SCRIPT-UPDATE (`tasks.md:1150`) |
| Id transformation file (`IdTransformation.to_yaml`) | Reusable, reviewable record of the id cleaning | TL "id transformation storage" | built (download only) | developer/qa | cited: no file names, date, counts, audit log (LR02 C); from run: written step is one global step (SCI F1) | `save_transformation`/`load_transformation` exist, not on screen; the YAML is not a recipe | - |
| Recipe scaffold (`SC.scaffold`; UI `H:319-531`; glue `app/modules/test_lab_studio.py:29-76`) | Start a recipe from the user's data files: table blocks, field types, a join | TL "Data analysis recipe Scaffolding", ADR-084 point 6, `rules_test_lab.md` section 4 | built; output does NOT load | developer/qa | run: with clean String ids and 2 files the checker `build` profile answers `cannot load ... missing the required 'analysis_groups:' block`; profile `run`: `T09 needs at least one group with one plot` (scratch `scaf/`). Cited: `001` ids typed Int64 -> E03; late text crashes; CSV read as TSV; upload temp path absolute (SCOUT B1-B5; ARC) | Rule 4 forbids generating `analysis_groups`; the loader refuses an empty block (SCOUT B12) | D-0225, D-0637, D-1133; ADR-084 |
| Bootstrapper (`BS.bootstrap`) | Same as the scaffold, written to a folder | rules section 4 | library only; the scaffold uses its type guess; no UI caller (LR02 B) | none | cited: `BS:79` types from 100 rows | duplicates `SC` (SCOUT B13, ARC: four type inferences) | - |
| Synthetic data (`AQ.AquaSynthesizer`; UI `H:540-682`) | Demo data and stress data (planted errors) to test a recipe and the app | TL "Synthetic / Test Data Generation"; D-0396 (Eve: "testing from synthetic data") | built | developer/qa | run (section 3.1) | TL: "PK Anchor Pool" so analysis tables reference existing samples (also `docs/workflows/test_lab_sdk.qmd` stage C): no such mechanism in the code (`grep -i anchor aqua_synthesizer.py`: no hit); named scenarios and seed not on the screen (LR02 D) | none (SCOUT: no ledger line decides the synthetic tool) |
| Anonymiser (`AN.Anonymiser`; UI `H:685-880`) | Replace ids by synthetic ids before sharing; a mapping file; strip personal columns | TL "Anonymisation"; D-0632 ("anonymisation is done before the data enters the app") | built; one file on screen | developer/qa | cited, not re-run: `S1` and `S1 ` become two codes; codes depend on row order; missing id crashes (`KeyError None`); hash unsalted 8 hex (SCI F5, LR02 E) | `anonymise_batch` (several files, one mapping) is not on screen; `build_deanon_steps` writes the old action name `join` (LR02 E) | D-0632 |
| Named synthetic scenarios (`save_config`, `load_config`, `list_scenarios`) | Regression suite of reproducible stress data | TL; `rules_test_lab.md` 3d, 9 | library only | none | run: `save_config`/`load_config` exist; no UI | - | - |
| id patterns (`libs/utils/src/utils/id_patterns.py`: `detect_patterns`, `apply_pattern`) | Pattern suggestions shared with BLUEPRINT's join designer | ADR-084 point 3 | built; used by reconciliation | - | cited: sharing with `join_designer.py` not built (LR02 C) | the `pattern_detector.py` shim (11 lines; task PATTERN-DETECTOR-SHIM-1) | - |
| Test Lab shell and panels (`app/modules/test_lab_studio.py:79-128`, 5 accordion panels; left Info text "instructions coming soon") | One place for the tools | TL | built | developer/qa | cited (LR02 A) | stateless rule vs results kept (LR02 A) | D-0381 (panel widths) |

### 1.2 Scripts that do TEST_LAB jobs outside the library (`assets/scripts/`, `scripts/`)

| Script | Meant for | State | Works? (evidence) | Notes |
|---|---|---|---|---|
| `assets/scripts/generate_demo_data.py` | Synthetic three-table demo set (metadata, MLST, ResFinder) from ONE common set of ids (D-0205), planted messy values and id-less metadata lines (D-0167) | built, argparse, no UI, no `test_lab` import | run: same arguments twice give byte-identical files (3 of 3 `cmp`); `--seed`, `--n-samples`, `--mlst-share`, `--resfinder-share`, `--max-genes-per-sample`, `--metadata-lines-without-id`, `--messy-fraction` | Hard-wired to the three demo tables and their ground-truth files (`generate_demo_data.py:45-60`). Default run: metadata 27 ids (+3 id-less lines), MLST 15, ResFinder 22 ids; ids common to all three files: 12 (not all samples are in all files by design). With `--mlst-share 1 --resfinder-share 1`: 27 in all three. Tested by `app/tests/test_demo_data_generator.py` (named in its `@deps`) |
| `assets/scripts/gallery_synthetic_data.py` | Regenerate the invented data of 10 Gallery examples, fixed seeds | built, argparse (`--out`, `--only`, `--list`) | run: two runs byte-identical (`point_simple`, `ecdf`) | For Gallery examples only, not user data |
| `assets/scripts/create_import_test_files.py` | Valid and deliberately broken upload files for the Data Import panel tests (HOM-34..36), from the ST22 demo data | built, argparse | not run | Test fixtures for the app, not a user tool |
| `assets/scripts/create_data_analysis_recipe.py` | Scaffold a recipe from TSV files, WITH a first plot, through `utils.recipe_factory`, checks and refuses (`:223`) | built, argparse | cited: refuses `001`-type ids (E03) too (ARC) | A second scaffolder; imports from `app/` (`:209`) (SCOUT B14) |
| `assets/scripts/SF_create_data_analysis_recipe.py` | Simpler scaffold of one file, no plot, types from 10 rows | built | cited (ARC) | Third inference rule |
| `assets/scripts/declare_missing_values.py` | Migration helper: moves the blanket `null_values` into per-field declarations after reading the data | built, argparse | not run | A recipe-maker aid ("which texts really occur as missing in each column"); not in TEST_LAB; it reads data only through the example-data file |
| `assets/scripts/check_recipe_ids.py` | Refuse two recipes with the same id in the folders given (D-0923 option a) | built, argparse | not run (scout lists it; `SCOUT B8`) | D-0923: "the same check later from TEST_LAB": not in the TEST_LAB scaffold |
| `assets/scripts/move_data_paths.py` | Moved data paths out of recipes into `<id>.data.yaml` (W5) | built, one-time migration | not run | not a TEST_LAB tool |
| `assets/scripts/debug_bootstrap_viz_yamls.py` | Bootstraps VizFactory test recipes | built | not run | developer test scaffolding |
| (not found) | The "id script in the lab" of D-0946 ("the user verifies the consistency of the ids ... script in the LAB") | none identified (SCOUT B9; `tasks.md:1150`) | - | The nearest candidate is the reconciliation engine (two files only) |
| (not found) | `make_complex_template_data.py`, `make_left_join_lesson_data.py` named in LR04 section 3.7 | `find` finds neither file now | - | `LR04` cites them as "small synthetic tables for one recipe" |

### 1.3 Planned but never built (from TL, ledger, tasks), one line each

| Planned function | For the user | Where planned |
|---|---|---|
| Multi-file ID alignment, 2-6 files, suggested matching order | Check ids across a SET of files | TL "ID Reconciliation Engine"; LR02 C: "not built (two id lists only)" |
| Per-pair confirm / reject / manual pick, chunked review, bulk accept | "There is a manual step where people have to confirm or not" (Eve, 2026-11-08, quoted in TL) | TL; LR02 C |
| Key uniqueness check and `drop_duplicates`/`null_if`/`drop_nulls` on join keys in the scaffold | A scaffold whose key is checked | TL:38, 331-347; LR02 B |
| Cleaning report with counts (UTF-8, BOM, CRLF, NBSP, trim, empty lines) | Prepare a file and be told what changed | D-0707; `reformatter.py` does not |
| Recipe-id uniqueness check from TEST_LAB | No two recipes with one id | D-0923 |
| Config proposal reviewed per column, "extend values", date and normal distributions in synthetic data | Realistic synthetic data | TL "Control synthetic distributions per column" |
| Anonymise several files with one consistent mapping | Joins keep working after anonymising | TL; `AN.anonymise_batch` is library only |
| Guide for the LAB / "what Test Lab must be" | A plan | D-0396 (planning only): `.claude/design/lab_revision/` (GUIDE.md, 04, 06_proposal_*.md exist) |

---

## 2. What HOME needs from prepared data, and what a user can get wrong

"User can get wrong" = a user preparing files by hand can write a file that fails this requirement. "Helps" = the TEST_LAB tool, existing or planned, that addresses it; "none" where no tool does.

| # | HOME requirement | Where (file:line) | Decision | What HOME does when it is not met | User can get it wrong? | TEST_LAB help |
|---|---|---|---|---|---|---|
| R1 | Tab-separated text (`local_tsv`) or Parquet; the format of a table is the `source.type` of its schema; other formats are refused with "convert it first" | `app/modules/data_import_check.py:119-135` (`table_kind`, `_format_refusal`); `libs/ingestion/src/ingestion/ingestor.py:156-161` (`scan_csv(separator="\t")`) | D-1000, D-0597 | Refused as a file (plain line); comma file: `column(s) ... not found` (run) | Yes (comma, semicolon, Excel) | Reformatter (comma, Excel -> TSV); no encoding option; no check that a file is the right format before upload |
| R2 | UTF-8 text; the whole file is read once at upload | `ingestor.py:117-130, 146-190` (`_unreadable`, `ingest_file`) | D-0034 | Refused: `invalid utf-8 sequence` (run: Latin-1 file) | Yes (Windows exports) | None (the reformatter crashes on the same file: run) |
| R3 | BOM, CRLF, NBSP at the ends of a value | `ingestor.py:86-100`; `libs/ingestion/src/ingestion/declared.py` (`strip` then `null_values` then type) | D-0597, D-0707 | Run: BOM file read correctly; CRLF read correctly; NBSP at the end of an id removed when `strip: true`, kept when `false` (the run used `strip: true`) | BOM/CRLF no (handled); NBSP only matters when the recipe has `strip: false` | D-0707 plans a report with counts for these: not built, and parts already done by the read |
| R4 | Header names equal the recipe's `original_name` (or slug), exact spelling and case; extra columns are ignored, missing ones refuse the file | `ingestor.py:86-100` (`import_declared_columns`); message in run | D-0034 DEC24 | Refused, with the expected headers | Yes | Scaffold (writes the recipe from the file's headers, so they match by construction); no tool checks a file against an existing recipe before upload (the Data Import panel does it at upload: `data_import_check.py:check_candidates`) |
| R5 | Each declared value fits its declared Polars type; a number column does not hold `2023.0` for `Int64` | `ingestor.py:86-100`; run: `year` `2023.0` refused as Int64 | D-0035, D-0057 | Refused, names the value | Yes (Excel writes `2023.0`) | None; scaffold would guess the type from 100 rows (SCOUT B3) |
| R6 | Rows have as many fields as the header: a row with MORE fields is refused by the reader; a row with FEWER is refused with its line number | `ingestor.py:164-185` (`check_row_widths`), `:193+` | D-0965 | Refused | Yes | None |
| R7 | The entity id (marked `is_entity_id`) is a String or a Categorical, never a number: `001`, `1`, `1.0` would collapse | `libs/utils/src/utils/recipe_check.py:465-476` (E03) | D-0225, D-0067 | E03 on the recipe (not the data); the data are read as declared | Yes: the recipe maker must declare String; the scaffold declares Int64 for `001` (SCOUT B2) | Scaffold is wrong here; none otherwise |
| R8 | No repeated entity id in the METADATA table (judged on the id as read) | `libs/utils/src/utils/id_completion.py:434-470` (`duplicate_ids`, `duplicate_ids_refusal`); `app/modules/data_import_check.py:173-186` | D-0775, D-0828 | The metadata FILE is refused: each repeated id with its lines, whether the rows are identical; run: a repeated id in a data table (not metadata) reads fine | Yes | None (reconciliation counts rows, not repeats: run) |
| R9 | Completion of the ids: every table that declares an entity id gets a line for each id of the union it lacks plus a yes/no marker; a line with no usable id stays and is listed; nothing is removed | `id_completion.py:272` (`complete_table`), `:264` (`union_of`); `rules_data_analysis_recipe_structure.md:371-381` (section 13); recipe block E04..E07 `recipe_check.py:440-445` | D-0572..D-0599, D-0613, D-0951 | Not a refusal: added lines and a warning (id log) | The user cannot refuse it; what they get wrong is files with different id writing (R10) | Reconciliation (two files); nothing for the set |
| R10 | Ids are compared as text, as read (trimmed if the recipe says `strip: true`; case and punctuation matter); the app does not modify ids, it warns | `id_completion.py` module text; `rules_..._structure.md:371-381`; `libs/utils/src/utils/id_log.py:73-95` (the three checks: id not in the metadata, id of the metadata not in a table, equality after completion) | D-0946 (trim, nothing more), D-0951 | Warning block and `id_log.yaml` in every export | Yes: `S1` vs `s1` vs `S-1` vs `S1 ` | Reconciliation (pairwise, with the defects listed in section 3.2) |
| R11 | Every table of a recipe has a data file in the session; a file with the header and no rows is valid | D-0968..D-0970; `app/modules/data_import_check.py` | D-0968, D-0970 | The table "waits", named | Yes (forgotten file) | The scaffold writes `<id>.data.yaml` (but with absolute upload paths: SCOUT B5) |
| R12 | Example-data file `<template id>.data.yaml`: `recipe_id` and, per table, a relative path and an optional comment; no absolute path, no parent folder, no URL (PA01) | `libs/utils/src/utils/example_data.py:44-110`; `recipe_check.py` comment at :18 | D-1022, D-0967 | The listed file is refused (named) | Yes | Scaffold writes one (absolute temp paths from the UI, SCOUT B5; ARC: base mismatch with BLUEPRINT's session) |
| R13 | `null_values` and `strip` are stated for every table (required keys; the recipe maker says what means "missing") | `recipe_check.py:480-491` (S09); `libs/ingestion/src/ingestion/declared.py:37-45` | D-0033, D-0034 | Recipe check problem | Yes (the recipe maker) | Scaffold writes `null_values` and `strip` blocks (cited LR02 B2: yes); `declare_missing_values.py` is a migration helper to find the missing-value texts that really occur |
| R14 | Metadata update rule: a metadata update may correct or add information, not add or remove ids of the session; ids of the main tables the file does not describe are accepted with a "NOT complete" warning | `app/modules/metadata_update.py:69-120` (`check_id_set`, `id_set_refusal`, `not_complete_words`) | D-0713..D-0715, D-0985..D-0987 | The new file is refused naming the ids | Yes | None |
| R15 | Joined tables bring in the metadata by a left join from a data table; a recipe has at least one data table before it has metadata | `recipe_check.py` J16, S10, S11 (`rules_..._structure.md:383-386`) | D-0633, D-0637, D-0773 | Recipe check problem | Yes (recipe maker) | Scaffold writes inner joins, not left (ARC flag 1; REV) |
| R16 | The recipe loads: at least one group and one plot | `config_loader.py:193-199`; `recipe_check.py:1206-1207` (T09 in profile `run`) | engine | Not opened | Yes | Scaffold output does not load (run) |

### 2.1 In plain terms (what a user can get wrong in their OWN files, against what a TEST_LAB tool covers)

| Mistake in the user's files | HOME reaction | TEST_LAB tool that helps | Gap |
|---|---|---|---|
| Comma, semicolon or Excel format | file refused with "convert first" | reformatter (comma ok, Excel ok; Latin-1 crash) | encoding |
| Latin-1 / Windows-1252 text | refused (`invalid utf-8`) | none | yes |
| `2023.0` in a year column, numbers with decimal commas, `001` written as `1` | refused or ids merge | none | yes |
| A row with a missing tab | refused with the line | none | yes |
| Same sample written differently in two tables | warning only; the sample appears as two (added lines) | reconciliation, two files | not for a set; global step defect |
| Repeated id in the metadata | metadata file refused | none | yes |
| One file holds samples that another lacks, or a different number of samples | warning ("N ids not in the metadata") | none (pairwise overlap only) | yes |
| A field written in several ways (`Norway`/`norway`/`NO`) | nothing (it is data; the filter lists three values) | none | yes |
| Headers misspelt against a recipe | refused at upload with the expected headers | none before upload; scaffold derives headers from files | yes |

---

## 3. Runs

All scratch under `tmpAI/panel/testlab_study/scratch/inventory/` (syn/, demo/, gal/, rec/, home/, ref/, scaf/). Scripts: `syn/run_syn.py`, `syn/run_syn2.py`, `rec/run_rec.py`, `home/run_home.py`.

### 3.1 Synthetic data

**AquaSynthesizer (library), no error option, three files `meta`, `mlst`, `amr`, each from a list of column names, 20 rows, seed 42** (run `syn/run_syn.py`):

| Question | Result |
|---|---|
| Same set of samples across files? | Yes, but by construction, not by design: the id column is generated as `<column name>_<4-digit counter>` (`sample_id_0000 ... sample_id_0019`), so any two files with the same id column name and the same `n_rows` hold exactly the same ids (run: 20 ids in each, 20 common to all). Different `n_rows`: nested sets (n=20 vs n=30: 20 common, 10 only in the larger). A different id column name (`isolate_id`, `Sample`): ids `isolate_id_0000`, `Sample_0000`: 0 common with `sample_id_*` |
| Resampled or duplicated? | No, in demo mode: the ids are a counter, unique. No sampling of a shared pool; no share of samples per file (the planned "PK Anchor Pool", `docs/workflows/test_lab_sdk.qmd` stage C, is not in the code) |
| Reproducible? | Values: same seed gives equal frames, different seed differs (run). Ids do not depend on the seed (counter). The library takes `seed`; the UI call passes none (cited SCI F8, LR02 D: `H:639`) |
| Column values | Text columns (even `year`, `st`, `scheme`, `gene`, `country`, `host`) become `value_A/B/C` categorical when generated from a list of names; a TSV source gives real categories/types (run: from the demo metadata, `Source`, `Year` as `i64`, `Country` from the source's values, ids `sample_id_0000...`). Generating from a TSV reads only 100 rows (`AQ:136`) |
| Delimiter | Tab only on output (`AQ` write). Cited: a comma source reads as one column (LR02 D case E) |

**Deliberate-error options** (stress mode; config `error_injection`, `AQ:223-302`; UI exposes only `missing_values` and `duplicate_ids` sliders, `H:592-607`). Run (`syn/run_syn.py`, `syn/run_syn2.py`), 20 rows:

| Option | What it does (run) | Cross-file side effect |
|---|---|---|
| `missing_values` rate | NaN in non-key columns (9 nulls at 0.2 over 3 columns) | none on ids |
| `wrong_type` rate | injects the text `ERROR` into integer/float columns; 0 on a column typed categorical; 86 `ERROR` cells at 0.3 on the FastP-derived config | none |
| `duplicate_ids` rate | the whole id column is REBUILT as `<col>_<6 digits>` with `round(rate*n)` repeated ids (unique ids 16 of 20 at 0.2): demo ids `sample_id_0000` become `sample_id_000010` | the ids of the file no longer match any other file (different format and different numbers) |
| `pk_mismatches` rate | 4 of 20 ids replaced by `ORPHAN_<8 digits>`, the others kept (16 of 20 kept) | the orphan ids are in no other file (the intended effect) |
| `schema_errors` rate | adds a column `EXTRA_COL_DO_NOT_USE` | none |
| `malformed_fields` rate | replaces values of text columns with garbled strings (`99.99.99`, `---`, `N/A`) | none |

Not offered: a missing column, a value of the wrong case or in a variant spelling (the "same thing written in different ways"), a number with a decimal comma, an encoding error, a short row.

**generate_demo_data.py** (section 1.2): real-looking, three tables, one id set, byte-reproducible, planted messy values and id-less lines; fixed to the demo tables. **gallery_synthetic_data.py**: byte-reproducible; Gallery only.

### 3.2 Id reconciliation on a SET of files (`rec/run_rec.py`)

Test sets: A = `S001..S008, "S009 " (trailing space), s010, S011, S011 (repeated)`; B = `S001..S008, S-009, S010, S013`; C = `001, 002, 3, ..., 10` (numbers as text).

| Question | Result |
|---|---|
| Can it check a SET (3 or more files)? | No. The engine and the UI take two lists (`reconcile(ref_ids, target_ids)`, `precheck_compatibility(ref_ids, target_ids)`); a set needs six pairwise runs (run: A->B, A->C, B->A, B->C, C->A, C->B). TL promises 2-6 files and "suggests matching sequence": not built (LR02 C) |
| Are ids written the same way in all files? | Not stated: only pairwise overlap counts. Run: A->B overlap 8 of 12; B->C overlap 0 and a suggestion "Removing first 3 character(s) from ref IDs" |
| Does each file hold the same ids? Same number? | Pairwise counts only (`overlap_count`, `unmatched_count`, `total_ref`, `total_target`). No statement that file X lacks id Y of file Z; the unmatched ids of the TARGET side are not listed (cited USR 3) |
| Repeated ids in a file | Not reported: A has `S011` twice: `total_ref` 12 (rows), overlap computed on the set; `reconcile` returns two results for `S011` (both fuzzy to `S001`) |
| Whitespace and case | `"S009 "` is not reported as a trailing-space id; it is matched fuzzily (0.75) to `S001`, not to `S-009`; `s010` fuzzily to `S010` (0.75) although the pre-check suggested "Lowercasing ref IDs matches target IDs" for the pair |
| Unrelated ids paired | `S011` -> `S001` fuzzy 0.75 (default cutoff 70): a sample not in B is matched to another sample; `S013` -> `3` by the pattern "remove prefix" (pattern, 0.95). Cited SCI F1/F2 |
| Homogeneity of a FIELD (the same thing written in several ways, `Norway`/`norway`/`NO`, `2023`/`2023.0`) | No tool. `grep -i "homogen\|value_counts\|inconsisten\|distinct values"` over `libs/test_lab/src`, `libs/id_reconciliation/src`, `H`: no hit besides a comment in `BS:52` about suggesting `Categorical` for a column with few distinct values. The ID tool reads only the key column |
| Output | A match table and one id transformation YAML; for a pair only |

### 3.3 What HOME's own read does with common file faults (`home/run_home.py`, `ingest_file` on a schema with `strip: true`, `null_values: [NA, -]`)

| File | Result |
|---|---|
| UTF-8 with BOM | read correctly (header recognised) |
| CRLF line ends | read correctly |
| NBSP at the end of an id | trimmed (because `strip: true`) |
| `2023.0` in an `Int64` column | refused, names the value |
| comma-separated | refused, header not found (available column `sample_id,country,year`) |
| Latin-1 | refused (`invalid utf-8 sequence`) |
| repeated id in a data table | read, no complaint (the metadata table has its own check) |
| blank line in the middle | read as an all-missing row (becomes a "line with no usable id") |
| `001` and `1` as ids, `String` declared | two different ids (correct under D-0225) |
| `Norway` vs `norway` | two different values, no complaint |

### 3.4 The other tools, one line each (nothing new run; cited)

- **Reformatter** (run, section 1.1): comma + BOM correct; Latin-1 crashes with a raw Polars error. Cited: empty line becomes a null row, NBSP kept (SCI F6).
- **Anonymiser** (cited SCI F5): `S1`/`S1 ` two codes; sequential mapping depends on row order; custom pattern `{original}` leaks the id; missing id crashes; key column renamed `anon_<column>`; mapping in the same ZIP.
- **Excel extractor**: library only; not run.
- **Scaffold** (run, section 1.1): does not load; `<id>.data.yaml` written (paths relative here because the files were inside the project; absolute from the UI, cited SCOUT B5).

---

## 4. Gaps: what a user preparing data for HOME needs that no tool offers

| # | Function | HOME requirement it serves | Planned? | Evidence |
|---|---|---|---|---|
| G1 | Check that the ids of a SET of files are written the same way, that each file holds the same ids and the same number of ids, and list which id is missing from which file, in both directions | R9, R10 (HOME only warns after the fact) | Partly: TL promises 2-6 file alignment | section 3.2 |
| G2 | Detect repeated ids, trailing spaces, case variants and numeric-looking ids inside ONE file before upload | R7, R8, R10 | Partly: D-0946 "script in the LAB" (not found); D-0707 | section 3.2, 3.3 |
| G3 | Homogeneity of a field: the same thing written in different ways (case, spelling, `2023` vs `2023.0`, `NO`/`Norway`) listed with counts | the filter dialog and plots show each variant as a different value (section 3.3); recipe `null_values` only handles the missing words | No | `grep` of the code: no function; not in TL |
| G4 | Encoding handling (Windows-1252/Latin-1 to UTF-8) in the reformatter | R2 | Partly: D-0707 names UTF-8 | section 1.1, 3.3 |
| G5 | Decimal comma and Excel `.0` numbers detection | R5 | No | section 3.3 (`2023.0` refused at upload) |
| G6 | Check a file against an existing recipe BEFORE the session (headers, types, ids), with the same words HOME uses | R4, R5, R6, R14 | Partly: the Data Import panel does it at upload (`data_import_check.py:check_candidates`) | read |
| G7 | A cleaning report with counts (D-0707) | R3, R10 | Planned (DECIDED), not built | SCOUT B7 |
| G8 | Synthetic data that follows a recipe's columns and types, with ONE set of samples across files and a share per file, and error options that touch only the chosen file or a chosen field (case variants, short row, decimal comma, repeated metadata id) | testing HOME's refusals and warnings (R1-R14) | Partly: TL ("PK mismatches across files"); demo script does one fixed set | section 3.1 |
| G9 | A scaffold that loads, with an entity id typed String, a join key asked (not defaulted), and relative example-data paths | R7, R11, R12, R15, R16 | Planned; defects listed | section 1.1; SCOUT B1-B6; USR |
| G10 | A unique recipe id check from TEST_LAB | D-0923 | Planned | SCOUT B8 |
| G11 | A saved, reusable, per-id verified id transformation (the "manual step: confirm or not") | R10 | Planned; not on screen | LR02 C; SCI F1, F2 |

---

## 5. Facts the panel must know

1. **Reach.** TEST_LAB is mounted only with `test_lab_enabled` (developer, qa). The demo and the release do not load it (D-0884, D-1098). BLUEPRINT and TEST_LAB are "deferred" (D-0896); the study is D-1104; Eve's 2026-12-10 request is "review the intended functions, then adjust the scripts to the current specifications, then propose the open questions again" (D-1147, as given in the brief).
2. **Eve's own descriptions of the tools** (as recorded): TEST_LAB is "a set of utilities for the user to help user eg. testing from synthetic data, preparing data files in the correct format" (`lab_revision/ORDER.md`, M422); on conversion: "That is LAB job - we had a script for this ... adapt when necessary" (`tasks.md:831`); ids: "the user verifies the consistency of ids ... script (that will need to be updated) in the LAB" (D-0946); "Anonymisation is done before the data enters the app" (D-0632); cleaning is the user's job, "not HOME" (D-0593..D-0597); the app does not modify ids, it warns (D-0951).
3. **HOME already handles in its read**: BOM, CRLF, trimming with `strip: true`, declared types (fail with the value named), short rows (line named), invalid UTF-8 (refused). It does not handle encoding conversion, decimal commas, `2023.0` for an integer, case variants, repeated ids outside the metadata, or ids written differently across files (warning only).
4. **The id tool is pairwise and global**: one step for a whole column, fuzzy matches by default threshold 0.7, no per-pair accept in the UI. Its reports count rows, not repeats. It does not look at any column except the key.
5. **Synthetic tool facts**: ids are a counter named after the id column; the same set across files only when the id column name and `n_rows` are equal; the seed is not exposed in the UI; `duplicate_ids` rewrites the id format (breaks the match to other files); the planned "PK Anchor Pool" does not exist. The demo script has the one-set-of-ids property by design but only for the three demo tables. The Gallery script is for Gallery only.
6. **The scaffold never loads** (even with String ids and two files): empty `analysis_groups` is refused by the loader; the rule file forbids writing one; a plot stub exists in the script scaffolder (`create_data_analysis_recipe.py:176-177`). Three scaffolders (`SC`, `BS`, the two scripts) infer types from 100, 100, whole-file and 10 rows.
7. **Records that disagree with the code**: `TEST_LAB.md` header (status, date 2026-05-05, "94 tests", multi-file), the SDK doc stage C (PK anchor pool), `rules_test_lab.md` section 4b (bugs "known" that the code no longer has), `RF:21` ("UI not built"); `LR04` names two scripts that do not exist.
8. **Tests do not catch the defects**: the TEST_LAB and id-reconciliation suites pass (ARC: 198 passed, 3 xfailed) because no fixture has numeric-looking ids, more than 100 rows, a CSV, a trailing space, or a repeated id.
9. **Tools that are not user tools**: `create_import_test_files.py`, `gallery_synthetic_data.py`, `debug_bootstrap_viz_yamls.py`, `move_data_paths.py`, `declare_missing_values.py` and `check_recipe_ids.py` serve development or migration; their scope against TEST_LAB is not decided.
10. **Hand-over**: between spaces files only, no in-app handoff (ADR-093, `developer_workflow.md`); HOME's example-data file expects project-root-relative paths (`example_data.py`), BLUEPRINT reads relative to its session (ARC, REV).
11. **Open dependency**: the id transformation / consistency script of D-0946 is "to be updated" but is not identified in the repository (SCOUT B9).
