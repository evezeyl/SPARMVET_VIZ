# Test Lab Library (test_lab)

**Authority:** ADR-011

Data utility toolkit. Provides synthetic data generation, data analysis recipe scaffolding, and format extraction. Used by the Test Lab user space and by asset scripts for headless data preparation. Primary-key reconciliation is handled by `libs/id_reconciliation/`.

## Purpose

Scientists often receive Excel workbooks, need anonymised shareable datasets, or want to test a data analysis recipe against controlled edge cases. `test_lab` handles all of these without touching the main ingestion pipeline.

## Key Components

- **AquaSynthesizer (aqua_synthesizer.py)**: Reads a real TSV and emits a structurally identical synthetic TSV — same column names, same value distributions and levels, different values. Safe to share. Also generates controlled-error datasets for pipeline testing. Primary API is the class (`propose_config()` + `generate()`, wired into `app/handlers/test_lab_handlers.py`); the module also has a standalone legacy `main()` CLI with its own `--data_dir`/`--out_dir`-style flags (see CLI Usage below) — its own docstring points callers at the class API instead.
- **DataAnalysisRecipeBootstrapper (bootstrapper.py)**: Infers column types and cardinalities from a TSV and writes a boilerplate `input_fields` YAML fragment — eliminates manual schema typing when onboarding a new data source. The type and name suggestion itself is `utils.field_suggest` (`suggest_type`, `sanitize_name`, `infer_fields`: every row read as text, no id marked by a name, BP-S12d), shared with BLUEPRINT (BP-S11c, D-1153, D-1163); TEST_LAB imports it from there. This old scaffold keeps its own mark of the columns named like an id until TL10. Class API only, no CLI. Not wired into any handler yet — integration is pending known-bug fixes (`rules_test_lab.md §4b`, task TL-BOOTSTRAP-FIX-1).
- **XlsxExtractor (extractor.py)**: Reads multi-sheet XLSX workbooks (given a config mapping sheet → primary key) and writes one normalised TSV per sheet via `extract()`. Class API only, no CLI. Not wired into any handler — exercised only by its own tests. The Data Import panel's planned Excel→TSV conversion path uses `ExcelHandler` from `libs/ingestion/` instead (status: deferred, `.claude/design/spaces/HOME.md section 16`).
- **DataReformatter (reformatter.py)**: Converts XLSX/CSV files to TSV with bulk folder processing. Class API only, no CLI — wired into `app/handlers/test_lab_handlers.py`.
- **Anonymiser (anonymiser.py)**: pseudonymises an id column of a set of prepared copies (TL8, design round4 section 9). `anonymise()`/`anonymise_batch()` read UTF-8 files strictly, trim the ids, refuse an empty id with its file and line (`MissingId`), give codes in the SORTED order of the distinct ids over ALL files (one mapping, so joins keep working), refuse two ids with one code (`CodeCollision`), strip the personal columns and write the mapping file. Patterns: `sequential`, `hash` (HMAC-SHA-256, 12 hex characters; the secret is made at random for the run and written only in the mapping file as the line `# pseudonymisation_secret: ...`; give the mapping file back with `mapping_file=` to get the same codes), or a custom format with `{i}` or `{}` (a format with `{original}` is refused). The words are `PSEUDONYMISATION_WORDS` and `MAPPING_FILE_WORDS`. `restore_ids()` puts the real ids back from the mapping file, with `changes.tsv` and `id_changes.tsv` in the SAME columns as the assistant's (one writer, `change_tables.py`; `by` is `user`, the decision number is empty; the rename of the code column to the id column is not a row of the table), and lists a code that is not in the mapping as an item (leave it or type the id); it replaces `build_deanon_steps` and writes no recipe step. Class API only, no CLI.
- **DataAnalysisRecipeScaffolder (scaffolder.py)**: Turns prepared TSVs (plus optional recipe steps per dataset, e.g. the ID cleaning steps that `id_reconciliation.recipe_steps` writes) into a boilerplate data analysis recipe ZIP — structure, inferred types, PK hints, `tier1` wrangling stubs only. The steps are written as they are, keyed by `dataset_id(path)`; steps for a dataset that is not scaffolded are refused, never dropped. No analysis groups, plots, or join strategy (that is BLUEPRINT's job, see `rules_test_lab.md §4`). Class API only, no CLI.
- **ID Reconciliation**: Primary-key matching (exact, pattern-based, fuzzy), step list generation, and recode workflows are now in `libs/id_reconciliation/`. See that library's README for usage.

- **Reading (reading.py)**: `read_text(path, encoding, separator)` and `read_workbook(path)` read a text file, an `.xlsx`/`.xlsm` or an old `.xls` into TEXT cells with the original line of every row; `automatic(read)` applies the automatic tier (byte-order mark, line ends, trim, empty rows) with counts and a `Change` for each cell and row; `header_items` lists the headers the trim or an invisible character would change; `proposal(path)` is `utils.text_encoding.propose` (the one detector). The encoding is named by the user and applied strictly. Excel: shown and stored values, damage items, `.xls` whole-number columns (`xls_items`). Pure, writes nothing. Design: `.claude/design/studies/testlab_2026-12/round4/design.md` sections 4 and 5. The `.xls` fixture `tests/fixtures/tricky.xls` was made with LibreOffice from a workbook written with openpyxl (sheets `prøver` and an empty `tom`, a number format `000`, an 18-digit number, dates).

- **Findings (cleaning.py)**: `findings(tables)` is the set check of TL5a over the cells of `reading` (a `Table` is an `Automatic` with its id column named by the user, `is_metadata` and `marked`). It returns facts and suggestions and nothing else: it writes no file, applies no decision and keeps no state (the decisions, the Undo log and the copies are TL5b). `Findings` holds the kinds of unusual spaces and invisible characters of design 5.8 with counts and their default tick (`inside_values`, `fix_value`), the groups of ids across ALL the files and of the values of each column inside its own file (`groups`, made by `utils.value_variants`, never merged, with suggestions that are always cleaned forms), single values with a problem (`singles`: another Unicode form, a line break inside a cell), whole-column problems (`column_items`: text decoded twice, decimal comma), the repeats a trim or a ticked fix creates in the metadata (`repeats`), the similar spellings (`similar`, a guess with its risk, never preselected, never in bulk), the ids each file lacks (`set_check`), the information of each table and the headers to decide (`tables`), and `items`, the things to decide in the order of `CATEGORY_ORDER`. The id findings are made after the trim and after the TICKED fixes (`ticked`, default the default ticks), so an unticked fix shows its look-alikes as a group; calling `findings` again on changed cells is the re-check before Write. Run: `PYTHONPATH=<lib src folders> ./.venv/bin/python -m pytest libs/test_lab/tests/test_cleaning.py -q`.

- **Change tables (change_tables.py)**: the one form of `changes.tsv` and `id_changes.tsv` (columns, quoting, spelled invisibles), used by the assistant and by `restore_ids()`; `tests/test_change_tables.py` checks that both write the same header.
- **Cleaning assistant (assistant.py)**: `Run(sources)` holds one set check (TL5b) as its sources and a LOG; everything else is derived from them, so an Undo is exact and the same sources and log give the same bytes. `accept_fixes(ticked)` is the one click "Accept the ticked fixes" (an unticked kind is kept as written and recorded); `decide(item, choice, ...)` takes a choice of `CHOICES` (use a form offered, type a value, keep separate, leave, convert, keep one line, clean or rename a header, shown or stored, not the same); `decide_kind(kind, scope, choice)` decides every open group of one kind at once (one log entry; never for similar spellings); `undo(number)` reverts one entry and, with an entry each, the later decisions whose values are then gone; `open_count()` and `refusal()` say what is still open. `write(folder)` is the ONE pass: it writes nothing while an item or a kind is open, and then writes into a new or empty folder the copies (UTF-8, tab, LF, no byte-order mark, a quote only where a cell needs it), `changes.tsv` (every changed cell and every removed row, by the reader, the automatic tier or the user, with the decision number), `id_changes.tsv` (from the id as read to the id written), `report.txt` (no time) and `decisions.yaml` (the record: inputs and outputs with SHA-256, the log; every invisible character written as an escape). `reuse_plan(record)` says what an earlier record would do here without doing it, and `reuse(plan)` applies it: on the same files every choice, on a changed file only the choices whose item has the same values. The user's files are only read. `tests/independent_applier.py` re-applies `changes.tsv` to the originals without this module and must give every copy byte for byte. Run: `PYTHONPATH=<lib src folders> ./.venv/bin/python -m pytest libs/test_lab/tests/test_assistant.py -q`.

## CLI Usage

Only `aqua_synthesizer.py` exposes an `argparse` CLI (a legacy standalone entry point —
the class API `AquaSynthesizer().propose_config()` + `.generate()` is what the app actually
uses). The other five components (Bootstrapper, Extractor, Reformatter, Anonymiser,
Scaffolder) are class-only APIs with no CLI; four of them are wired directly into
`app/handlers/test_lab_handlers.py` (Bootstrapper is not yet wired in — see Key Components).

```bash
# Legacy quick-generate mode: fabricate n_rows of dummy data for the given headers
.venv/bin/python -m test_lab.aqua_synthesizer --generate_only sample_id value --n_rows 50 --out_dir tmp/

# Legacy real-data-shaped synthesis: fabricate IDs/values from real TSV(s) in a directory
.venv/bin/python -m test_lab.aqua_synthesizer --data_dir path/to/real_data/ \
  --primary_key_data sample_id --out_dir tmp/

# Bootstrap data analysis recipe fields from a TSV — class API only
# from test_lab.bootstrapper import DataAnalysisRecipeBootstrapper
# DataAnalysisRecipeBootstrapper().bootstrap(...)

# Extract XLSX sheets to TSV — class API only
# from test_lab.extractor import XlsxExtractor
# XlsxExtractor().extract(excel_path, config_path, out_dir)

# Reconcile primary keys across two files — use libs/id_reconciliation/ directly
# from id_reconciliation import IDReconciliationEngine
```

## Design Constraints

- **No Shiny imports** — fully headless-safe.
- **No cross-lib imports** — does not import from `transformer`, `ingestion`, or other `libs/`.
- Output always goes to an explicit output path argument (`out_dir` on the class APIs, `--out_dir` on the `aqua_synthesizer` CLI); never hardcoded.

## Installation

```bash
pip install -e libs/test_lab
```

## Tests

```bash
PYTHONPATH=. .venv/bin/python -m pytest libs/test_lab/tests/ -v
```
