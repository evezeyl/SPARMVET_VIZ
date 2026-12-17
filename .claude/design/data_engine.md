# Data engine

Status: consolidated 2026-12-12 (task CONSOL-DATA-ENGINE; ledger D-1255 to D-1260). This is the ONE page of the data engine: how the data of a recipe become tables, how those tables are stored and keyed, and how a recipe is opened. Where it differs from an older text, this page wins; the older text is listed in "Sources consolidated" with the place each element went (`.claude/design/consolidation/data_engine/`).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where a source or I have file:line evidence. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code is not what the decision says. "Open for Eve" lists real conflicts and unanswered points; nothing in them is chosen here.

## Not in this page

| Topic | Where it is |
|---|---|
| Recipe keys, steps, the `completion` block as it is written in a recipe, `source`, `data_engine` keys, the checker | `recipe_format_spec.md` |
| Sessions, the session copy of a template and of its data, the register, the id log and audit log as session files | `session_register.md` |
| Export bundle, run file, README, what the export holds | `export_specification.md` |
| What HOME shows (modes, Path of the data, step bar, panels, notices, texts) | `spaces/HOME.md` (being rewritten on task/consol-home) |
| Plot drawing, plot cascade, seeds of random layers, themes | planned CONSOL-PLOT-ENGINE (`plot_config_cascade.md` until then) |
| Look-alike ids and encodings | planned CONSOL-DATA-MATCHING |
| The list of places that name an engine, and the engine marks | `engine_boundary_map.md` (stays its own page; a test compares its table) |

## 1. Purpose and rules that hold everywhere

The data engine turns a recipe and its data files into tables that a plot can read, and keeps those tables so that the same recipe and the same data give the same result.

| Rule | Source |
|---|---|
| The same data and the same recipe give the same rows in the same order (see 5.3) | D-0004, ADR-090 |
| A stored table is served only while its key equals the key wanted now; a stale table is never served; every step after a change is recalculated | D-0003, D-0560, ADR-089 point 7 |
| Nothing is trusted that was stored before the engine it was stored by; old results are removed and rebuilt from the raw data | D-0090 |
| No silent error. A step that cannot run is an error, never skipped; no join is skipped without a word | D-0050, D-0102, ADR-102 point 4, ADR-104 point 1 |
| The engine never changes the user's data or ids and does no data cleaning. A read problem refuses the FILE, never the recipe | D-0593, D-0595, D-0596, D-0597, D-0763 |
| The missing-value words and the trim of values are the recipe's, not the app's; a user who does not follow the guidelines of the app has been warned | D-0594, D-0583 |

Words. A **table** is one table of the recipe. A **collection** is a join, a table that a plot reads directly, or a source table with tier-2 steps (D-1365: tier 2 runs on any table): the engine builds tiers per collection (`app/modules/orchestrator.py:709-715`, `app/modules/opening_build.py:65-72`). A **place** is a table at tier 1, tier 2 or tier 3 (the places of the audit are in section 10). **Stored table** is a Parquet file of the engine in its folder (section 6). **Key** is the text that says what a stored table was built from (section 7).

## 2. The read of a source table

Code: `app/shared/build.py:74-135` (`SourceFile`, `ReadMemo`, `read_plain`, `read_table`), `libs/ingestion/src/ingestion/ingestor.py`. HOME and BLUEPRINT use the same code (D-1137).

| Point | What it is | Source |
|---|---|---|
| Strict import | A declared field is found by its exact `original_name` (the slug when there is none). A declared field that is not in the file refuses the file, naming it | D-0034 (DEC24) |
| Declared type | `type` is a Polars dtype a text file can hold; the declared dtype is given to the reader, which fails strictly and names the value. `Categorical` and `String` are both usable | D-0035 (DEC27), D-0057 |
| `strip`, `null_values` | Stated in the recipe, no default (DEC28). The missing-value words and the trim are the recipe's, never the app's | D-0035, D-0594 |
| Full read | The whole file is read once as the check (`validate_read`): a row with more or fewer fields than the header (D-0965), a quote never closed, a byte that is not UTF-8 (D-1190) and a value that does not fit its type refuse the file with a plain line and the line number. The read errors of the engine are wrapped as a SPARMVET error with a tip, never a raw Polars error | ADR-034, D-0941, D-0965, D-1190 |
| The file is refused, not the recipe | A missing or refused data file never removes a recipe from HOME's list (what HOME says: `spaces/HOME.md`) | D-0763, D-0764, ADR-107 |
| A table with no rows | Valid (a file with only the column names). A table whose file is not given waits for it | D-0745, D-0764, D-0970 |
| Format | The format of the file is the `source.type` of its schema: `local_tsv` takes a `.tsv` file, `local_parquet` a `.parquet` one | D-1000 |
| Where the file is | A recipe names no data file. The engine reads the file the session gives (`locate_dataset_file`, `app/modules/orchestrator.py:328`); there is no fall-back to another path and no search by similar name | D-0967, D-0968 |
| Memo | `ReadMemo` keeps a read for the same file content and declarations, so the plan, the check and the build read once | `build.py:86` |
| Metadata file | A metadata file that repeats an entity id is refused as a FILE, naming each id and its lines | D-0775, D-0828 |

## 3. The completion of the ids

Process, code and checks. The `completion` block as it is written in a recipe (marker, meaning, required) is in `recipe_format_spec.md`. Code: `libs/utils/src/utils/id_completion.py`, `id_log.py`, `app/modules/id_check_run.py`; the read is `build.read_table`.

When. At the read of the files, before the steps of tier 1. There is no tier 0 and no place before the completion: the user cannot choose a place before it and no audit step runs before it (D-0613).

Who takes part. The metadata table and every table of `data_schemas` that declares an `is_entity_id`. Tables of `additional_datasets_schemas` (look-ups, databases) never take part. The cgMLST pair table `cgmlst_hamming` declares no entity id on purpose: an id key on a table with two id columns would give incorrect results (D-0702, D-1063). With no metadata the data tables complete each other (`rules_data_analysis_recipe_structure.md` section 13). The metadata must not contain errors at the id level: a metadata file whose id column is wrong is refused (D-0573, D-0775).

What it does. It takes the union of the usable ids of the tables that take part (as read: strip, missing-value words and declared type applied, no step). Each table gets a line for every id it lacks, and a yes/no marker column that is true on an added line. Nothing is removed or changed (D-0597). A line with no usable id (missing, empty, only spaces) stays, is not completed and is listed. The mechanism exists so that data can always be joined to the metadata with a left join (D-0584). The marker is kept as a column (D-0586); a `polars_select` that lists fixed columns drops it unless it lists it.

What it never does. It never changes an id: ids may be trimmed of spaces at the left and right, by the recipe's own `strip`, and nothing more (D-0946, D-0951, D-0996). The app does no data cleaning in HOME; cleaning tools are on the user's side, in TEST_LAB (D-0593, D-0595, D-0596, D-1176, D-1178).

The three checks. All are warnings and nothing blocks (D-0581):

| Check | What it finds |
|---|---|
| 1 | ids of a result table that are not in the metadata |
| 2 | ids of the metadata that are in no result table |
| 3 | equality of all the id sets after the completion; a difference here is a bug of the app (`rules_data_analysis_recipe_structure.md` section 13) |

The checks also look at ids that differ only by capitals or spaces and warn (D-0951). A static deployment needs a person who reads the log (D-0585).

The id log. One file per session: `<app folder>/SPARMVET-VIZ_APP/logs/id_logs/<session id>.id_log.yaml`, with entries `checks` and `read`; written by the app, "automatic, no user"; the export carries a copy as `id_log.yaml`; the session zip carries a copy and deleting the session deletes the log (D-0725, D-0748, D-0894, D-0982, D-0983; the session side: `session_register.md`). What HOME shows of the log (the red block and the "I have read this" button): `spaces/HOME.md`.

The key. The key of a table that reads a table that takes part holds the id declarations and the data files of ALL of them (`libs/utils/src/utils/table_keys.py`; section 6).

Built differs. `rules_data_analysis_recipe_structure.md` section 13 gives the log path with `<recipe id>`; the log is per session (`recipe_format_spec.md` section 21 O6).

## 4. The three tiers

### 4.1 What the tiers are for, and how the lineage branches (D-1417 to D-1420)

**Purpose (D-1417).** T1, T2 and T3 are a convention, not three kinds of data. A recipe is a kind of code; the tiers exist so that the same steps are not written twice and not computed twice. What is common to several results goes in the lowest tier possible; the steps after it are the ones that differ. T3 is usually the format a plot needs (for example the data in long form, or in wide form). The same reason was given before (D-0539: avoid costly recalculation and branch to steps unique to results), and the relational assembly of several tables is the heavy part that is done once and stored (ADR-024).

**The lineage may branch at every tier (D-1418).** T1 may feed several T2; a T2 may feed several T3 (for example a "T3 long" and a "T3 wide"); a T3 may feed several plots.

**A shared T3 is a named branch, and each plot says what it reads (D-1419).** Several plots that need the same table read one T3. That T3 has a name, and each plot names what it reads: a T2 or a T3. A plot that needs the wide form reads the wide T3 and is never forced through the long one. A T3 exists only when steps are written there. D-1419 changes D-0539 (where only T3 could hold nothing used by different results) and D-0063 (where T3 was the data step of one plot).

**Tables and plots are places, chosen independently (D-1420).** A table is a place at T1, at T2 and, when steps are written there, at T3; with no T3 steps its T3 equals its T2 and is no separate place. A plot is its own place: its own steps if it has some, its mapping and its layers.

The model, on one example (a table read by three plots and one table result):

```
T1 table --+-- T2 table --+-- T3 "long" --+-- plot A
           |              |               +-- plot B (its own steps: a filter)
           |              +-- T3 "wide" ----- plot C
           +-- T2 of a second branch of the table ... (T1 into several T2)
```

| Part of the model | Built today | Where (verified) |
|---|---|---|
| T1 of a table, T2 of a table, one each; T2 runs for every table, read by a plot or not | Built | D-1365; `recipe_graph.py:668-675`, `_collection_nodes` |
| A plot's own steps (its place) | Built, written as the plot's `tier3` | `recipe_graph.py:680-681` (node `T3:<plot>`, parent `T2:<target>`) |
| T1 into several T2 | Built only from a SOURCE table, written as a join with one ingredient (the table itself) whose tier 1 continues from the table's T1; BLUEPRINT can write it ("New join" with no other table) | `testing/recipes/1_test_data_ST22_dummy.yaml:327-339` (`QA_ST_with_NA`, `QA_L50_integer`); `recipe_branch.py:218-246`; a join reads the tier 1 of source tables only (J04, D-0344), so a joined table cannot branch this way |
| T2 into several T3, a T3 shared by several plots, a plot that names what it reads | NOT built. Each plot has one private T3; sharing is possible only by repeating the steps in each plot (`copy_steps`, which says the copy is repeated work) | `recipe_graph.py:680`; `recipe_spec.yaml:159-161` (`tier3` only in a plot entry) |
| Where the recipe writes a named T3 | OPEN: the recipe form is studied in `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md` | D-1410, D-1419 |

Until the form is decided, the as-built rules below hold: a plot reads the end of its table (its T2, or its T1 when there are no tier 2 steps) plus its own `tier3` steps (D-0024, D-0179, D-0343).

### 4.2 The tiers as built

| Tier | Name | What it is, as built | Source |
|---|---|---|---|
| Tier 1 | Trunk | The relational anchor: cleaning, renaming, joining; one table per collection; every join and every T2 of the table reads it | ADR-024, D-0003, D-1365 |
| Tier 2 | Branch | The table after the `tier2` steps of the collection; runs for every table and join, read by a plot or not | ADR-024, D-0003, D-1365 |
| Tier 3 | Leaf, the Result data | The table a plot reads: the T2 of its table plus the plot's own `tier3` steps (one private T3 per plot; the shared, named T3 of D-1419 is not built) | D-0024, D-0179, D-0343, D-1419 |

A plot reads a stored table, so a plot and a view need no new assembly (ADR-024; the old 22-minute render for more than 200,000 rows). The table a plot reads is T1, T2 or T3 depending on which tiers have steps (D-0179, D-0343). The Bifurcation Point Rule of ADR-024 is the purpose of D-1417 applied to tier 1 and tier 2.

Identity. A tier with no steps is the identity: T2 equals T1 when there are no tier 2 steps, T3 equals T2 when the plot has no tier 3 steps (D-0024, D-0343, ADR-014). A tier is written as its own key (`tier1`, `tier2`, in a plot entry `tier3`), a mapping with an optional `data_engine` and `steps` (D-0250; the keys: `recipe_format_spec.md`). A flat list or the old container `wrangling` is refused.

Only tier 1 joins. The join actions are tier-1 only (check ST05; `utils.action_names.TIER1_ONLY`). A joined table takes only source tables as ingredients, not another named join (D-0344).

Who reads tier 3. `DataOrchestrator.materialize_tier3` (`app/modules/orchestrator.py:803-890`) is the one reader of the data of a plot. HOME's plot, its Result data, the export and the pictures read through it, so a plot equals the table it reads (D-0343). It returns a lazy frame. Only the leaf is collected into memory before it goes to the plot engine.

Persistence by tier. Tier 1: one Parquet per table. Tier 2: one Parquet per collection with a non-empty `tier2`, read back while its key matches and otherwise recomputed from the valid Tier 1 (`materialize_tier2`; ADR-089 point 6); with no tier 2 steps, T2 equals T1 and nothing extra is stored. Tier 3: one Parquet per plot that has its own tier 3 steps; a plot without them reads its Tier 2 and adds no file; the stored file of a plot that lost its steps is removed when found (D-0343; `orchestrator.py:839`, `if not steps`). The T3 table of an audit copy handed in as a recipe is stored nowhere (`orchestrator.py:849`, `store = handed is None`; PROVISIONAL).

Advice: logic that all plots of a source share is put in tier 1 as early as possible, so that recalculation is minimal (`rules_data_engine.md` section 1, Instruction; the advice to recipe makers on names and identity columns is `recipe_format_spec.md` 13.1).

Advice to a recipe maker: while a recipe is tested, new steps may be put in tier 2, because an edit then recomputes only tier 2 and keeps the tier 1 table; when they are stable they move to tier 1 (the Bifurcation Point Rule), so they are computed once.

Tier 2 and filtering. The older text (`protocol_tiered_data.md` line 15, `rules_data_engine.md` line 65) says tier 2 does not filter; tier 2 may filter (D-0818, D-0022, D-0535, D-0541; agent-only, settled; the old texts are to be corrected, task DOC-FIXES-2026-12-12 point a).

The published columns of a collection are the last `polars_select` (or `polars_drop`) of its tier 1; `output_fields` and `final_contract` are removed (D-0034). Identity columns (ids, original metadata keys) are kept through tiers 1 and 2 and are dropped only by that last step (rule `rules_data_engine.md` section 7, kept here as the engine rule; naming and renaming advice belongs to `recipe_format_spec.md`).

## 5. Engines, actions and order

### 5.1 The engine of a tier and the registry

| Point | What it is | Source |
|---|---|---|
| Effective engine | `data_engine` at the top of the recipe is the default; a tier may name its own. The code chooses (the engine of a tier is an argument of that tier's key) | D-0219, D-0240 |
| Registry | Each registered action or plot component has an `engine` field. `python-polars` for the actions, `python-plotnine` for the plot components today (`libs/utils/src/utils/engines.py` `ENGINE_TABLE`; the data entry `libs/transformer/src/transformer/engine_python_polars.py`; the choice `app/shared/engines.py`: `REGISTRY`, `data_entry`, `PlotEngines`) | D-0238, D-0247 |
| An engine the app has no library for | Refused with "no library for this engine in this app". The list of engine names is open; a new name ships with an app release | D-0239 |
| Engine marks | A source file that imports an engine library or holds an engine's own names carries a mark and is listed in `engine_boundary.py`; a test fails otherwise. New code reads action names from `utils.action_names` and join kinds from `utils.step_effects` | D-0455, D-0458; `engine_boundary_map.md` |

The plot engine (what `plot_engine` of a plot or recipe does) belongs to the plot document (planned CONSOL-PLOT-ENGINE). It is in no table key (D-0240).

### 5.2 Actions: names, parity, signature

| Point | What it is | Source |
|---|---|---|
| Names | `polars_<name>` is exactly the Polars call (tested against the direct call); `modif_<name>` is a Polars idea with a documented change; `step_<name>` is several calls. An old name without a prefix is refused with the new name. No hidden choice: a parameter that changes the result is required, or its default is the Polars default | D-0036 (DEC31 to 42), D-0037 |
| One registry | `DataWrangler` (one input to one cleaned output, no joins; layer 1) and `DataAssembler` (the relational assembly of several tables; layer 2) pull from the same registry, so every action is available in both (ADR-012, ADR-018) | ADR-018 |
| Registration | `@register_action("name")`; the signature is exactly `(lf: pl.LazyFrame, spec: dict)`; an action takes its parameters from `spec` only | `rules_data_engine.md` section 2 |
| Documentation | Every action carries `description` and `yaml_example` in its `ui_schema`; a 1:1 Polars wrapper also carries `wraps` | ADR-075 sections 1 and 4 |
| Parity | Every significant high-level Polars transformation has a registered action. On a major Polars release an inventory audit finds the gaps | D-0036 (the rule files cite ADR-035 for this; ADR-106 corrects it: ADR-035 is the gallery taxonomy) |
| 1:1:1 | Each action has a recipe and a data file in `libs/transformer/tests/data/`, checked by `test_action_recipe_pairs.py` | `rules_data_engine.md` section 2 |
| Engine-internal | Reading and writing Parquet (scan and sink) are done by the engine only; not written in a recipe | D-0036 |

The recipe side (how a step names its action, the arguments, the catalogue of actions) is in `recipe_format_spec.md` 7.5.1 and 8. Tests of the anchor: `libs/transformer/tests/test_anchor_atomic.py`, `test_anchor_version_sweep.py`, `test_anchor_windows_fsync.py`; of a join: `test_join_key_types.py`, `test_join_validate_diagnosis.py`, `test_self_join_build.py`.

The list of the registered actions as it stands is the registry itself (68 on 2026-11-20 per `rules_agent_role_bioscientist.md` section 8, a count that goes out of date: read the registry, `app/shared/catalogues.py`).

### 5.3 Determinism and row order

The same input gives the same rows in the same order (ADR-090, D-0004). Polars promises no row order unless asked, so an action that can reorder rows (grouping, deduplication, joins, sorting, sampling) states its order rule in its description and has a test of that rule (`libs/transformer/tests/test_deterministic_order.py`). The order parameter is required (`maintain_order`, `keep="first"`, `maintain_order="left_right"` for joins; ADR-090 as amended by ADR-100 DEC34). The stored anchor is tested for determinism (`app/tests/test_anchor_determinism.py`). The seed of random plot layers (default 0, seeds written in the recipe, D-0004, D-0052, D-0056) belongs to the plot engine (CONSOL-PLOT-ENGINE). The user-facing explanation page is `docs/foundations/reproducibility_same_input_same_output.qmd`.

### 5.4 Joins and filters in the engine

| Point | What it is | Source |
|---|---|---|
| A join keeps the declared key types | The hidden cast of the join keys to String is removed; a change of type is a step written in the recipe (`polars_cast`, which before a join changes only the left table) | D-0044, ADR-102 point 1 |
| Differing key types fail | The build refuses differing key types, a key column missing on one side and `left_on` / `right_on` of unequal length; the checker refuses them at load (J09 to J11); a non-key column in both tables of a join is an error (J08, needs the recipe graph; partly built) | ADR-102 points 2 and 3 |
| One join-key rule | One pure join-key rule in `libs/utils`, called by the build, BLUEPRINT's preview and the checker | D-0065 |
| No join step is skipped silently | A self-join runs as written with a warning that gives the row numbers when it can; the anti-join of a table with itself on the same key is a warning too, never an error. A float join key is not silent either | D-0066, D-0183 (replaces in part D-0078), ADR-102 points 4 and 5 |
| Joins the app follows | The kinds the lineage follows are `step_effects.FOLLOWED_JOINS` (left, inner, semi); the other kinds run and are not followed YET (the audit consequences: HOME) | D-0452, D-0486 |
| Missing values in a filter | The engine follows Polars: `==`, `!=`, "in", "not in", `>`, `<`, between all remove rows with a missing value unless the step says otherwise; every filter step states `na: keep` or `na: remove`, required, no default (`modif_filter`); NaN is its own count and is treated by explicit steps (`polars_fill_nan`, `polars_drop_nans`); an old step without `na` is read as `remove` | D-0042, D-0043, ADR-103 |
| A filter value has the type of its column | The value is kept in the type of the column and never converted silently; a value of another type is a plain error. One condition builder (`utils.filter_values.filter_condition`) serves the HOME table, the plot and the recipe action | D-0202, ADR-104 point 7 |
| Every operator the engine has is usable | `between` is kept as the Polars `is_between` with `closed`; the screens offer every operator the engine has (what HOME offers: HOME) | ADR-104 point 4 |

## 6. Stored tables

Code: `app/shared/build.py:230-272` (`STORED_SEPARATOR`, `stored_stem`, `tier1_path_for`, `tier2_path_for`, `tier3_path_for`, `store_table`), `libs/transformer/src/transformer/anchor.py:162` (`write_anchor`). Every writer and reader asks the helper; no other code spells the name.

Names (PROVISIONAL form, D-0771):

| Table | File name |
|---|---|
| Tier 1 | `<recipe id>@<table>.parquet` |
| Tier 2 | `<recipe id>@<table>__T2.parquet` |
| Tier 3 of a plot | `<recipe id>@<target>__T3_<plot>.parquet` |

The recipe id is in the name so that two recipes that use the same table id or plot id never share a file (D-0771). A recipe id or table id that holds `@`, or an empty one, is refused in plain words (`stored_stem`).

Folders. The app's own folder is `SPARMVET-VIZ_APP` inside the user's place (D-0739). In it: `tables` (the stored tables of HOME, one folder; HOME and BLUEPRINT each keep a folder of their own), `audit_tables` (the tables of an audit copy, section 10), `audit_trial/<token>` (the trial folder, section 10) (`app/modules/app_root.py`, `FOLDERS`). The unused location key `cache` is removed (D-0731).

How a table is written. `store_table` writes through `write_anchor`: a temporary file, an atomic rename, a flush to disk, a check of the path length (`utils.path_length`; D-1115, D-1120, D-1126). A table built while its inputs changed is returned to the caller and not stored (the `still_valid` check, `inputs_changed_during_build_notice`; STALE-KEY-STORE-1, test `test_stale_key_store.py`). The key is written into the Parquet footer (section 7). A table is read back only when the footer key equals the key wanted (`read_anchor_if_key`); an anchor is never reused by file name alone (D-0003, ADR-089 point 7).

Clean-up. A stored table that cannot be served is removed when the change is detected, not when it is next read (`rules_verification_testing.md` section 9):

| When | What is removed | Where |
|---|---|---|
| App start | Tables of another cache version; tables of the older naming (no `@`), in `tables` AND in `audit_tables` | The functions are defined in `libs/transformer/src/transformer/anchor.py` (`remove_orphan_temporaries` :42, `remove_tables_of_other_version` :70, `remove_tables_without_separator` :102); `app/src/bootloader.py:264-301` calls them (step 6b loops over `tables` and `audit_tables`); notice `STORED_TABLES_REBUILT_NOTICE` (PROVISIONAL words) |
| App start | Orphan temporary files | `remove_orphan_temporaries` |
| Opening of a recipe | Tables of the older naming, again (`opening_build.py:230-231`, `remove_tables_without_separator`) | D-0771; `rules_data_engine.md` at dev 4122f00f, line 24 (the passage is now section 6 of this page) |
| Opening of a recipe | Tier 3 files of THIS recipe whose plot no longer has own tier 3 steps | `opening_build.py:150-178` (`sweep_orphan_tier3`) |
| Read of a plot | The stored tier 3 file of a plot that lost its steps | D-0343 |
| Engine change | Old results, saved sessions and ghost files before the new engine | D-0090 |

Built differs. The footer key `sparmvet_decision_hash` is still written and read (`anchor.py:198`, read at 91, 122, 230). It is retired in design (D-0025, D-0345): it goes with the export of an audit, when what reads it is replaced and a test fails if anything still reads it (task DECISION-HASH-REMOVE-1).

## 7. Keys

Code: `libs/utils/src/utils/table_keys.py`. Decided in D-0025 (ADR-101 supersedes points 1 and 2 of ADR-089 on the form of the key); `ENGINE_CACHE_VERSION = "6"` (line 81).

### 7.1 The series key

A key is a series of labelled parts joined with dots, never hashed again. An empty part is left out. Each part is 32 hex characters (`KEY_PART_LENGTH`, 128 bits). The hash behind a part and behind `R` and `D` is SHA-256 (64 hex characters); lists keep their order and dictionary keys are sorted before hashing (hash model of 2026-11-12, verified there by running).

```
T1 key = E . rC . dC . [a1]
T2 key = T1 key . [s2] . [a2]
T3 key = T2 key . [s3] . [a3]
```

| Part | What it holds | Source |
|---|---|---|
| `E` | The engine cache version (`ENGINE_CACHE_VERSION`), the polars and transformer versions, and the effective data engine of the table and of everything upstream (`engine_fingerprint`, `tier1_engines`) | D-0025, D-0240 |
| `rC` | The definition of the table and of everything upstream, from the recipe graph (`utils.recipe_graph`), plus the shared parts that are not a table, plus the completion material | D-0025 |
| `dC` | The hash of the data files the table reads, the full content (`dataset_file_hashes`) | D-0025 |
| `s2`, `s3` | The tier 2 and tier 3 steps of the collection or plot (their own parts, downstream of tier 1) | D-0025; issue #77 |
| `a1`, `a2`, `a3` | The operations of the `audit_steps` list of the tier, in list order, without id, reason, comment or initials. The list is the audit steps of the tier (D-0332 named it `audit_steps`; replaced by D-1280: one form, plain steps marked by the audit id) | D-0025, D-1280 |

Rules of the series key:

- The definition goes into `rC` from the RESOLVED recipe, so spacing and comments of the file do not matter (`table_keys.py:52`).
- Precise parts per table come from the recipe graph. When the graph cannot say what a table depends on, a fail-safe COARSE part holds all that is not known to be downstream (`tier1_material`, ADR-101 point 3). Fail-safe means unknown parts stay in the key.
- The audit parts are not part of `rC`, `s2` or `s3`. A copy with no audit step therefore has the keys of its original and its tables are the original's tables (ADR-101 point 6; D-0332 replaced by D-1280).
- The engine of a tier is an argument of that tier's key. The plot engine is in no table key. The key of the plot input was dropped (D-0240, D-0025).
- A table whose source has no data file has NO key (`TableWithoutFile`, `table_keys.py:292`; D-0970).
- The data hash is the full content of the files, once per session; it is not checked again at every read (D-0025, D-0744; `batch_hash_of`, `table_keys.py:151`). A cheaper size-and-time option for very large deployments is named as a possible later setting, never the default (ADR-089 point 8; not decided).
- The loaded recipe is revalidated by a content digest of its files, not by size and modification time (`files_signature`, ADR-089 point 5).
- Where the key is stored: the Parquet footer keys `sparmvet_tier1_key`, `sparmvet_tier2_key`, `sparmvet_tier3_key` and `sparmvet_cache_version`; the key names are `TIER1_KEY_META`, `TIER2_KEY_META`, `TIER3_KEY_META` and `CACHE_VERSION_META` (`app/shared/build.py`, `table_keys.py:97`).

The cache version changes when the meaning of a key or the form of a stored table changes: 2 deterministic row order; 3 `final_contract` key order; 4 recipe format 1; 5 the engine as an argument, the plot engine in no key; 6 one key per table (comment in `table_keys.py`).

Properties of the series (D-0025, the hash model of 2026-11-12):

- The key of a node is a prefix of the keys of its descendants, so ancestry can be read from the key. The first differing part of two keys is where two runs diverge: the original and an audit copy share their parts up to the first audit part, so the audit T1 is the original T1 plus `a1`.
- An empty T2 gives the key of T1 and an empty T3 the key of T2: the same key, nothing stored twice.
- Where the time goes. Only reading files costs time: the data files (once per session) and the recipe files (small). Everything else hashes a few short strings, so the engine does not multiply hashes of files and does not hash a hash again when a concatenation is enough. Measured at 150 ms for the 4.6 MB of test data (2026-11-12); there is no stat cache now; a later "pre-hash automation" that hashes new data when it arrives is mentioned and not decided.
- A file that is imported or replaced changes its hash: the nodes of the collections that use it are rebuilt and the others are kept.
- The engine part `E` holds the declared data engine (and its version) of the table and what is upstream. The plot engine is NOT in a table key (D-0240, later than the hash model of 2026-11-12, which also listed it).
- Two phases of precision were planned (a coarse part first, precise parts later). Decided: the target is the precise parts from the recipe graph, built first, with the coarse part as the fail-safe for a collection whose inputs cannot be listed safely (D-0025; built).

Invariants, each a property test: the same inputs give the same key; any upstream change changes a part; two nodes with different data never share a key; an empty list adds no part; a different order gives a different key; equal keys on two runs give equal content; a stored file with a different key is recomputed and the stale file is removed (`app/tests/test_table_keys.py`, `test_cache_keys.py`, `test_stale_key_store.py`, `test_audit_keys.py`).

### 7.2 The identity hashes

Three hashes say "the same project state" and are written in the export. They never decide what is rebuilt; the series keys decide that (D-0025, ADR-101 point 1). They are built under the names below. Eve decided the model on 2026-11-12 and D-1276 records it: `R` (recipe file set), `D` (data) and `E` (engine) are the identity hashes; the series of labelled parts (128 bits), the data hash as the full content once per session, the record hash `Rec` and the retirement of `decision_hash` with the plot input key are decided (D-1276 refines D-0025 and replaces in part D-0643 and D-0660, which say "not decided" for `R`, `D`, `E` and `Rec`; the ADR-101 note of 2026-11-26 is stale on this, task DOC-FIXES-2026-12-12 point d).

| Hash | What it is | Where |
|---|---|---|
| `R` | The hash of the recipe file set (`data_analysis_recipe_sha256`); can be checked with `sha256sum` | export run file, session register |
| `D` | The hash of the data batch (`data_batch_hash`, `batch_hash_of`) | export run file, session register |
| `E` | The engine fingerprint (`engine_fingerprint`): the cache version and the polars and transformer versions; ADR-101 point 1 adds the declared engines (data and plot) for this identity value; the TABLE key holds the data engine only (D-0240); the export adds the git commit, image reference and `uv.lock` hash (hash model, not re-verified) | export run file |

Which hash decides what:

| Question | Answer from |
|---|---|
| Is this stored node valid, can it be reused? | the series keys, in every deployment mode, at every read |
| Is this the same recipe, data and engine as before or as in a bundle? | `R`, `D`, `E`: sessions, the key check of the export, the verification of an import. Each part of a key is a leg of the import verification (engine, data, recipe, steps); the result of a leg is match, mismatch or not checked, and it never blocks (ADR-101, ADR-097 point 7; the import: `export_specification.md`) |
| Where did the audit change things? | the first differing part of the keys; a content hash `c` of the frame would verify it (not decided) |

Verify outside the app: `R` is the hash of the sorted `path:sha256(file)` pairs of the recipe file set (checkable with `sha256sum`); `D` is the hash of the sorted `dataset_id:sha256(file)`; the keys of a stored table are read from the Parquet footer (`sparmvet_tier1_key` and the others). The commands are in `docs/foundations/reproducibility_hash_schema.qmd` ("How to verify independently").

The session key (`recipe hash` + `data hash`) is gone: a session has a stable id and a register (D-0716). What the export writes of these hashes and of the keys per table: `export_specification.md` section 6.

Hashes of the audit. Decided: a hand edit of the audit steps is detected by the checksum of the steps (`audit_steps_sha256`, one function `utils.table_keys.audit_steps_hash`, D-1330) at Restore and at every import, and by the fingerprints of the files of an export in `effective_run.yaml` (D-1296, D-1324; built). The hash of an audit recipe `AR` has no object, because no audit recipe file is exported (D-1311, C14; D-0331 and D-0333 are replaced). Decided by D-1276, **not built**: the record hash `Rec` (the steps with their reasons, initials and dates, for tamper evidence; task HASH-REC-BUILD; `AR` is dropped). Not decided, and shown as "not decided" (D-1276 keeps the "not decided" of D-0643 and D-0660 for them): a content hash `c` of a frame and a hash `A` of the ordered audit operations; they were not asked on their own. Built and unrelated: `t3_audit_steps_sha256`, the hash of the audit steps of a session or an export.

### 7.3 Built differs and not decided

- The `comment` of an author's step enters the table key although a comment is not data (`recipe_format_spec.md` 7.5 and "Known gaps"; task COMMENT-KEY-ENTERS-THE-TABLE-KEY). Verified by reading the code (not run): `table_definition_for_key` (`table_keys.py:190-206`, used at :280) removes only the tier 2 list, the tier 1 `data_engine` and `audit_steps`, so a `comment` inside an ordinary step stays in the definition; the line `table_keys.py:161` named by the spec is the docstring of `tier1_material`, not the place. The audit parts `a1` to `a3` do leave `comment` out (:226).
- Labels and descriptions stay in the definition of a table, so a change of a label rebuilds the table (`table_keys.py:190-206`). This is an efficiency choice with no effect on any result, so it is agent-only (section "Agent readings that need no decision", item 2): the display labels were decided later (D-0406: a display text never changes a row of any table; D-0468: the field `label` becomes `ui_label`), so the condition in the ledger note at line 699 (Q-A1 waits for the display-label decision) is met. Leave as built until a real recipe shows a cost; the change would be `table_definition_for_key` only.

## 8. The shared build

Code: `app/shared/build.py`. HOME's `DataOrchestrator` and BLUEPRINT use the same parts, so there is one code for the build (D-1137, BP-S8a to S8c). `app/shared` imports no `app.modules` (`app/tests/test_import_boundary.py`).

| Part | What it does |
|---|---|
| `read_plain`, `read_table`, `id_report`, `duplicate_ids_of`, `ReadMemo` | The read of a source table and the completion (sections 2 and 3). The caller hands in the file and its shown name (`SourceFile`) and a function that locates the other tables |
| `ingredient_parts`, `join_parts` (`JoinParts`), `tier2_parts`, `tier3_parts`, `schemas_of` | What runs in tier 1, tier 2 and tier 3: the engine and the steps of a tier, the assembler of a join |
| `tier3_frames` | Runs the steps of a tier 3 one at a time and checks each, so a failure names its step |
| `store_table`, `tier1_path_for`, `tier2_path_for`, `tier3_path_for`, the key names | The store and the naming of stored tables (section 6) |
| `explain_table_failure`, `explain_join_failure`, `explain_tier2_failure`, `explain_tier3_failure`, `inputs_changed_during_build_notice` | The plain error of a failed build (section 9) |
| `draw_plot`, `draw_plot_proof` | The checked draw of a plot (returns the figure) and the draw once as the proof at opening (draws and closes the figure; D-0335). Their rule is in the plot document |

What stays HOME's: the choice of which file each table is read from (`locate_dataset_file`, `_source_file`, `locator`), the keys and the cache of its view, the audit copies and the `materialize_tier3` that calls the shared parts (`app/modules/orchestrator.py`). No HOME module defines these functions again or calls `draw_checked`, `first_failing_step` or `table_failure_error` itself (`app/tests/test_shared_build_parts.py`).

How tier 1 of a collection is built (`materialize_tier1`, `app/modules/orchestrator.py:640-700`; ADR-050, in part superseded by ADR-102):

| Case | What happens |
|---|---|
| Which tables are read | Only the tables the collection reads (the ingredients of a join, or the table itself); a build used to read every source table of the recipe for every table (SPEED-TABLE-BUILD-READS-ALL-SOURCES) |
| An ingredient that cannot be loaded | The build fails with an `IngestionError` that names the dataset and the reason; it is never dropped (issue #18) |
| A bare source table (a plot's `target_dataset` points to a data schema) | Its tier 1 is its table, stored directly; its own tier 2 list is its tier 2 |
| A join | The ingredients are an ordered dictionary in the declared order; the FIRST declared ingredient is the base frame of the assembly (the ordering law of `DataAssembler`); the steps are those of its `tier1` |
| An id that is neither a join nor a schema | An error naming the known ids; no other collection is built in its place (the old fall-back to the first join is removed) |

The plan of every place (what each place is made of, its columns, what is built from it) is made once per recipe and data by `app/modules/plan_composer.py` and the plan book `libs/utils/src/utils/plan_book.py` (D-0325); the graph of the recipe is `libs/utils/src/utils/recipe_graph.py`. HOME's lineage reads them (`spaces/HOME.md`).

Also shared, in `app/shared/`: `engines.py` (the choice of the engine), `failure_kind.py` (whose fault a failure is), `catalogues.py` (the registries as plain data), `gate.py` (the verdict on a recipe, its data check), `file_check.py` (the check of one file as the data of a table: format by name, the ingestion's full read, the repeated id of the metadata; shared by HOME's Data Import and TEST_LAB, D-1137, D-1162), `notices.py`.

## 9. Plain errors of a failed build

| Point | What it is | Source |
|---|---|---|
| Plain message | A failure says which table or plot, which tier, which step, which column, and a way out, in words; never a raw engine error | D-0176, ADR-104 point 1 |
| Where | `explain_table_failure`, `explain_join_failure`, `explain_tier2_failure`, `explain_tier3_failure` (`build.py:401-435`); `utils/build_failure.py` | D-0326 |
| Whose fault | `failure_kind` returns RECIPE (a fault of the recipe or its data), MACHINE (not the recipe) or UNKNOWN (neither: the opening says it could not finish); the recipe's own faults are listed in `RECIPE_FAULT_TYPES` | `app/shared/failure_kind.py` |
| The error class | A library raises a SPARMVET error that carries a `tip`; a missing column suggests the closest name in the schema (ADR-034) | ADR-034 |
| A recipe error never exits the app | `ConfigManager` still ends the process (`exit_if_errors`) on a broken recipe, but HOME and the gate never hand it one: the shape problems (missing `analysis_groups`, a missing include, a YAML error) raise `DeploymentFailure`, which `validate_data_analysis_recipe` catches and turns into a reported problem; command-line scripts and audits print the block and exit themselves. A dataset the collection needs that cannot be loaded makes `materialize_tier1` raise `IngestionError` naming it | ADR-087, ADR-107; `rules_data_analysis_recipe_structure.md` 11, 11b |
| Polars panics | A Polars `PanicException` is caught and explained | ADR-104 |
| A step that cannot run | An error that names the step; never skipped. No join is skipped without a word | D-0102, ADR-102 point 4 |
| A self-join | Allowed and warned about (no error in Polars, then none here) | D-0183 |
| The file and line of a failure | One function turns the place of a problem (table or join, tier, step) into the file and line where it is written, also inside an included file, and every error that names a place uses it. DECIDED, not built; the form of the sentence is built as an agent's proposal, PROVISIONAL, and Eve judges the text on screen (D-0330); task RECIPE-FAIL-PLACE-SENTENCE-1 | D-0342, D-0338 |

Limit: a recipe bug and a file problem cannot yet be told apart in every case; a step that cannot run on the data is told as a problem of the file. D-0765 decided the need; the way to tell them apart is the task RECIPE-PRODUCTION-TESTING-STUDY (D-0761) and the limit is in `current_limits.md` (agent-only, already recorded).

The opening and HOME use `failure_kind` to tell a recipe or data fault (the recipe stays listed; a notice) from a machine failure (the opening stops; section 11).

## 10. The audit copy, the audit tables and the trial (engine side)

What the engine does for an audit. What HOME shows (the places, the step bar, the cards, the notices, the words) is in `spaces/HOME.md`. The decisions on what an audit is are in `home_audit_what_is_true_now.md` (to be consolidated into HOME's page).

### 10.1 The audit copy

| Point | What it is | Source |
|---|---|---|
| The audit only adds steps | An audit recipe is a copy of the original that carries the audit steps; the original is never edited in the audit; a step added can be removed again, from the copy only | D-0021, D-0102 |
| The copy | `libs/utils/src/utils/audit_copy.py` adds each audit step as a plain step at the end of the `steps` of its tier, with the id `audit_<8 hex>_<k>` and the reason in `comment` (D-1280, built 2026-12-12, task AUDIT-ONE-FORM). The engine runs `steps` as written; the key of a table reads the author's steps and the audit operations apart (`table_keys.py`) | D-0332 and D-0354 (replaced in part by D-1280) |
| Allowed steps | A filter, a column drop or a removal by key; any other step is refused with a plain line; the list is kept in one place so it can be widened (`AUDIT_ACTIONS`) | D-0322 |
| Integrity | The copy minus its audit steps equals the original (`integrity_errors`) | D-0102 |
| Key drops | A drop of a column that a later join still uses as a key is refused by place; a recipe's own steps are never refused (`libs/utils/src/utils/key_drop.py`) | D-0297, D-0358, D-0371 |
| The metadata is not a place | No audit step is written at the metadata, and a step stored there is refused at its first read with one plain line | D-0632 |
| Where a step is written | At the end of the list of its tier: a tier-1 audit step comes after the table's last `polars_select` (the published columns), and a step is written only at tier 1, tier 2 or tier 3 of a table or plot (DEC23; stage 2 spec, historical). A filter is `modif_filter` (`column`, `op`, `value`, `na`), a drop is `polars_drop` | D-0034 (DEC37, DEC39) |
| A step on a join with no tier 2 steps | May create its tier 2 (the step is written in that tier 2): her reason is that a filter may need to be in tier 2 while it is not possible in tier 1 | D-0818 |
| An empty tier is not a place, with one exception | A join without tier 2 steps is the same table as its tier 1, a plot without tier 3 steps reads the same table as its tier 2; the place is the lowest level of the lineage that really has steps (D-0346, for the dialog tick lines; the dialog is gone, D-0675). **Exception decided later (D-0818, 2026-11-29, later than D-0346, replaces it in part): the T2 of a JOIN with no tier-2 steps is a place, and a step there writes its tier 2.** **Built differs:** the lineage draws a T2 node only when the table has tier-2 steps and the trial refuses a table with no tier 2 (`lineage_data.py:10-12`, `audit_try.py`; test `test_audit_drop_at_tables.py:79`); task HOME-EMPTY-T2-PLACE-1 | D-0346, D-0818 |
| Keys of the copy | The audit parts `a1`, `a2`, `a3` of the series key (section 7.1) | D-0025, ADR-101 point 6 (D-0332 replaced by D-1280) |
| Every step after a place is recalculated | A stale table is never served | D-0545, D-0560 |
| The form of the audit recipe | One form: plain steps at their place with the reason in `comment` and the audit id (D-1280; replaces D-0332 and D-0329). Built (task AUDIT-ONE-FORM, 2026-12-12) | D-1280 |

### 10.2 The audit tables

`app/modules/audit_run.py`. A table whose key equals the original's is read from the original's stored table; any other is built into the audit folder `audit_tables`. A stored audited table is read only when the footer key equals the key wanted now, otherwise it is built again for the steps of the reader; if it still cannot be read there is a plain `AuditRunError` naming the step (`AuditRun._stored_scan`, `read_anchor_if_key`; test `test_audit_shared_folder.py`, because two browser tabs on one recipe and data share the folder). A plot is an "affected plot" when its tier 3 content differs from the original (D-0023, ADR-101 point 6). The audit steps run in the order tier 1, tier 2, tier 3 and, inside a tier, in the order written. The Result data of a plot of an audit copy is stored nowhere and is computed when read (PROVISIONAL).

### 10.3 The trial

`app/modules/audit_trial.py`, `PlaceTrial`. A trial is the effect of a step computed before the step is applied (D-0656, D-0662, D-0669).

| Point | What it is |
|---|---|
| Folder | `<app folder>/audit_trial/<token>`, one per browser session, never inside the audit folder or the original's folder, so a table only tried can never be read by an audited view or by the export |
| The tried step | Carries a placeholder reason (`TRIAL_REASON`) inside the trial copy only; it is in no key, no stored file, no session, no export |
| A trial is "the same" | When recipe hash, data hash, the applied steps and the tried steps (id, place, kind, parameters) are the same; any change discards it and empties its folder |
| Apply | `apply_trial` reuses the trial's tables: a table moves from the trial folder to the audit folder only when the footer key equals the key now wanted for the stored list (never by name); all or nothing (`TrialRefused`); the applied step gets `applied_at` |
| Clean-up | `clean_trials` empties the trial folder at discard, apply, every change of the trial, leaving Audit mode, restore, change of recipe, and every folder at app start |
| Try is never recorded | Nothing of a try goes into the session, the export, a stored table or the audit copy (D-0837) |

Tests: `app/tests/test_audit_keys.py`, `test_audit_run.py`, `test_audit_trial.py`, `test_audit_shared_folder.py`, `libs/utils/tests/test_audit_copy.py`.

## 11. The opening of a recipe

Code: `app/modules/opening_build.py` (`collections_of` line 65, `plan_places` 75, `build_plan` 90, `check_store` 140, `orphan_tier3_files` 150, `sweep_orphan_tier3` 171, `stopped_text` 180, `run_opening` 203), `app/handlers/opening_handlers.py` (the HOME side). Decided: D-0326, D-0335, D-0343, D-0766, ADR-107.

| Point | What it is | Source |
|---|---|---|
| What is built | The tier 1 of every collection, then the tier 2 of every collection that has tier 2 steps, then the tier 3 of every plot that has its own tier 3 steps, in this order (`plan_places`) | D-0326, D-0343 |
| The proof | Every plot is drawn once as the proof that it draws (`draw_plot_proof`); no picture is stored, a plot is drawn again when it is selected | D-0335 |
| A second open | A later open with equal keys rebuilds nothing | D-0326, D-0343 |
| Progress | The first open shows a progress line in plain words ("tables 12 of 24, plots 5 of 17"; `progress_text`) | D-0334 |
| Large plots | A warning in plain words when a plot receives more than 1,000,000 rows (`LARGE_PLOT_ROWS`, line 45; `large_plot_warning`); nothing is refused | D-0336, D-0363 |
| A table or plot that fails because of the recipe or its data | Does NOT refuse the recipe: the opening goes on with the others; `OpeningResult.problems` names the plot or table and the reason and says it may be a problem of the data file; the plot shows its own error | D-0766, ADR-107 |
| A machine failure | STOPS the opening and refuses nothing (`stopped_text`, `check_store`) | `failure_kind` |
| An error that is neither a recipe fault nor the machine's (`failure_kind` UNKNOWN, a type not in `RECIPE_FAULT_TYPES`) | The opening says it could not finish and refuses nothing (`app/shared/failure_kind.py:33`; the list of fault types is PROVISIONAL, no ledger line states it) | `failure_kind` |
| Data not usable | A recipe whose data file is missing or refused is not opened; HOME says which file (the gate and its words: `spaces/HOME.md`; the gate itself: `app/shared/gate.py`) | D-0763, D-0764, ADR-107 |
| Words | The wording of the messages is PROVISIONAL | |

Tests: `app/tests/test_opening_build.py`, `test_opening_failures.py`, `test_opening_handler.py`, `test_opening_browser.py`, `test_plan_composer.py`.

Parked, not decided: whether pictures are stored and whether plots are drawn in the background (D-0335, D-0336, "consider later"); the recipe maker counts or aggregates first when there is a lot of data (D-0336).

## 12. Evidence and debug tools

| Tool | What it is |
|---|---|
| Scientific audit protocol (development of a new lineage) | During development all intermediate tiers are materialized for review: tier 1 with `debug_wrangler.py`, tier 2 with `debug_assembler.py` (`libs/transformer/tests/`; tests `test_debug_*.py`). Both are controlled by the command line (`argparse`), write to `tmpAI/` first and to `tmp/` for `@verify` (`rules_verification_testing.md` sections 3 and 6) |
| The test files of the engine | `test_polars_actions_equal_polars.py` (an action equals the direct Polars call and what it refuses), `test_modif_filter.py`, `test_top_n_other.py`, `test_action_recipe_pairs.py`, `test_actions_must_act.py`, `test_deterministic_order.py`, `test_action_schema_examples.py`, `test_ui_schemas.py` (transformer); `app/tests/test_table_keys.py`, `test_cache_keys.py`, `test_tier2_store.py`, `test_tier3_store.py`, `test_tier3_reader.py`, `test_stale_key_store.py`, `test_anchor_determinism.py` (stored tables and keys); `libs/utils/tests/test_id_completion.py`, `test_duplicate_ids.py`, `app/tests/test_id_checks_log.py`, `test_id_completion_in_the_app.py`, `test_id_completion_robust.py` (ids); `libs/ingestion/tests/test_strict_import.py`, `test_validate_read.py` (the read) |
| Edge cases | Every test set includes empty input, nothing to do, the thing removed, a corrupt or missing stored file, a change that touches only one stage, two items that must stay separate; a test must be shown to fail once (`rules_verification_testing.md` section 9) |
| Failure test | Every component has a malformed-recipe test that triggers the specific error and its tip (ADR-034, `rules_verification_testing.md` section 7) |

## 13. Where it lives

| What | File |
|---|---|
| Keys | `libs/utils/src/utils/table_keys.py`, `recipe_graph.py`, `recipe_tiers.py` |
| Completion and log | `libs/utils/src/utils/id_completion.py`, `id_log.py`; `app/modules/id_check_run.py` |
| Read | `libs/ingestion/src/ingestion/ingestor.py`; `app/shared/build.py` |
| Actions and engine | `libs/transformer/src/transformer/` (`actions/`, `registry.py`, `engine_python_polars.py`, `anchor.py`); `libs/utils/src/utils/action_names.py`, `engines.py`, `step_effects.py` |
| Execution of the steps | `data_wrangler.py` (a tier's steps on one table, atomic), `data_assembler.py` (the relational assembly of a join: `polars_join` and its keys, `maintain_order`), `join_diagnosis.py` (the plain diagnosis of a failed join) in `libs/transformer/src/transformer/` |
| Shared build | `app/shared/build.py`, `engines.py`, `failure_kind.py`, `gate.py`, `file_check.py` |
| HOME's build | `app/modules/orchestrator.py`, `opening_build.py`, `plan_composer.py` |
| Audit | `libs/utils/src/utils/audit_copy.py`, `key_drop.py`; `app/modules/audit_run.py`, `audit_trial.py`, `audit_places.py`, `audit_view.py` |
| Folders | `app/modules/app_root.py` (`FOLDERS`); start sweeps `app/src/bootloader.py:264-301` |

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- The ids after a replacement (D-0572 to D-0599, D-0613; built 2026-11-2 (rules line 360): `<user_data>/SPARMVET-VIZ_APP/logs/id_logs`
- Both true primary keys (sample_id) and secondary/accessory keys used i (rules line 684): `gene_id`
- DECIDED, not built as described here (D-0313, D-0082) (rules line 686): D-0082, D-0313, `session_manager.extract_primary_keys`
- "Remove from all the data": DECIDED, built as a library step; no scree (rules line 688): D-0499, `app/tests/test_remove_from_all_demo.py`, `utils.remove_from_all.apply(..., ticked=...)`

**From `rules_data_engine.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Persistence (rules line 24): `<recipe id>@<table>__T3_<plot>.parquet`
- Persistence (rules line 31): `<recipe id>@<name>__T2.parquet`, `DataOrchestrator.materialize_tier2()`
- Where the build lives (BP-S8b, BP-S8c, D-1137) (rules line 32): `utils.plot_render_recipe`
- Execution (built) (rules line 38): `DataAnalysisRecipeKeys.plot_key_of(plot_id)`, `DataOrchestrator.materialize_tier3()`, `app/modules/orchestrator.py:808-855`, `libs/utils/src/utils/table_keys.py:224-231`, `orchestrator.py:816-818`
- The trial of an audit step (built 2026-11-26 as the engine, wired into (rules line 41): `trial_handlers._add`
- Applying (FLOW-2) (rules line 43): `AuditRun.audited_table_lazy`, `app/tests/test_audit_shared_folder.py`, `audit_trial.clean_trials`, `home_theater._the_trial`, `session.on_ended`, `trial_handlers._add`, `trial_state`
- At the opening of a recipe the app builds and stores by key every tier (rules line 47): `opening_problems_ui`

**From `rules_data_analysis_recipe_structure.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- check_data_analysis_recipe_data, through Bootloader.data_status) when (rules line 352): `Bootloader.data_status`
- the recipe from the list (section 11a, ADR-107). BLUEPRINT's Validate (rules line 354): `CheckService.data_check`
- app/tests/test_data_analysis_recipe_data_check.py runs it on every shi (rules line 355): `app/tests/test_data_analysis_recipe_data_check.py`
- recipe; app/tests/test_data_analysis_recipe_load_gate.py and app/tests (rules line 356): `app/tests/test_data_analysis_recipe_load_gate.py`
- Before anything else the app makes the ids equal. When it reads the fi (rules line 373): `app.shared.build.read_table`
- Who takes part (rules line 375): D-0610
- The one exception: a metadata file does not repeat an entity id (D-077 (rules line 378): `duplicate_ids_refusal`, `libs/utils/tests/test_duplicate_ids.py`, `utils.id_completion.duplicate_ids`, `wrong_file`
- Nothing blocks (D-0581) (rules line 379): `<user_data>/SPARMVET-VIZ_APP/logs/id_logs/<recipe id>.id_log.yaml`

## Open for Eve

Nothing is open on this page (2026-12-12). The items O1 to O8 that stood here were checked against the ledger, the tasks, the transcripts and the code (verification `tmpAI/reports/verify_questions_E.md` and `verify_questions_F.md`, questions 181 to 185 and 176): each is settled, revised, a build task or an agent choice that needs no decision.

### Settled or agent-only

| No. | Was | Now |
|---|---|---|
| O1 (176) | May tier 2 filter rows? | Agent-only, settled by D-0818, D-0022, D-0535, D-0541: yes, tier 2 may filter. The checker restricts only the joins to tier 1 (ST05). The old texts are to be corrected (task DOC-FIXES-2026-12-12 point a) |
| O2 (181) | Do labels and descriptions stay in the key of a table? | Agent-only, a premise gone stale: D-0406 (a display text never changes a row of any table) and D-0468 (`ui_label`) are the display-label decision that the ledger note at line 699 waited for. It is an efficiency choice with no effect on a result: leave as built (labels stay in the key, `table_keys.py:190-206`, test `test_table_keys.py:320`); take them out in `table_definition_for_key` only if a real recipe shows a cost. NOTE: the earlier citation "D-0699" was wrong: line 699 is a note of the ledger, not a decision line (D-0699 is the upload record) |
| O3 (182) | How does the sentence that says where a recipe fails read? | Agent-only (low stakes, no later record): build the one function and the form proposed in D-0342 (plain words first, then "File <name>, line <n>" and "(included from <file>)"), marked PROVISIONAL; Eve judges the text on screen (D-0330). Task RECIPE-FAIL-PLACE-SENTENCE-1 |
| O4 (175) | The form of the audit recipe (HOME's copy; an export writes none, ES-6) | Settled by Eve: D-1280, one form (replaces D-0329 and D-0332). Built, task AUDIT-ONE-FORM (2026-12-12) |
| O5 (183) | Which identity hashes are named values? | Settled by Eve on 2026-11-12, recorded as D-1276: `R`, `D`, `E` and the record hash `Rec` are decided (`Rec` is decided and not built); D-0643 and D-0660 are wrong on these four. `AR` is decided (D-0331, D-0333), not built. `c` and `A` stay not decided as values of their own. Section 7.2 is fixed |
| O7 (184) | The Result data (T3) of an audit copy is recomputed at every read | Agent-only: efficiency, no effect on a result; it is the safest form of D-0560 (a stale stored table is never served). Keep (PROVISIONAL, `orchestrator.py:849`); if a measurement shows it slow, store it by the key `a3` with the footer check as the other tiers do. D-0343 covers only the recipe's own T3 |
| O8 (185) | A recipe bug and a file problem are not always told apart | Agent-only and already recorded: D-0765 decides the need; the way to tell them apart is the task RECIPE-PRODUCTION-TESTING-STUDY (D-0761); the limit is in `current_limits.md`. Nothing for her to choose |

Parked (not a question now): whether the pictures of plots are stored and whether plots are drawn in the background, "consider later" (D-0335, D-0336). This was O6.

### Agent readings that need no decision

1. Tier 2 may filter (O1). 2. Labels in the key stay as built until a cost is shown (O2). 3. The T3 table of an audit copy is recomputed (O7). 4. The sentence of "where a recipe fails" (O3) is built as proposed and judged on screen.

## Built differs

| Where | Text says | Code or other source says | Evidence |
|---|---|---|---|
| Footer key `decision_hash` | Retired (D-0025, D-0345) | Still written and read | `libs/transformer/src/transformer/anchor.py:198` (read at 91, 122, 230); task DECISION-HASH-REMOVE-1 |
| Tier 2 stored "per join" | `rules_data_engine.md` section 1 | Per collection: a join or a table a plot reads directly | `orchestrator.py:709-715`; `opening_build.py:65-72` |
| Log path with `<recipe id>` | `rules_data_analysis_recipe_structure.md` section 13 | Per session | `recipe_format_spec.md` section 21 O6; D-0894 |
| Hash schema page: the T3 table is "not stored: provisional" | `docs/foundations/reproducibility_hash_schema.qmd` | Stored when the plot has own tier 3 steps | D-0343; `orchestrator.py:839` |
| The `comment` of a step enters the key | `recipe_format_spec.md` 7.5 (a note must not rebuild a table) | Built so: `table_definition_for_key` keeps it | `table_keys.py:190-206` (read, not run); task COMMENT-KEY-ENTERS-THE-TABLE-KEY |

## Sources consolidated

The checklists are in `.claude/design/consolidation/data_engine/`. Each says whether the source is complete here.

| Source | Checklist |
|---|---|
| `.claude/rules/rules_data_engine.md` | `rules_data_engine.md.md` |
| `.claude/rules/rules_data_analysis_recipe_structure.md` (sections 11, 11a, 11b, 13, 14: the engine parts) | `rules_data_analysis_recipe_structure.md.md` |
| `.claude/rules/rules_app_structure.md` | `rules_app_structure.md.md` |
| `.claude/rules/rules_verification_testing.md` (engine tests, sections 7, 9) | `rules_verification_testing.md.md` |
| `.claude/knowledge/protocol_tiered_data.md` | `protocol_tiered_data.md.md` |
| `.claude/knowledge/project_conventions.md` (engine parts) | `project_conventions.md.md` |
| `.claude/knowledge/architecture_decisions.md` (ADR-011, 012, 013, 014, 016, 018, 021, 024, 031, 034, 040, 042, 045, 050, 051, 069, 084, 087, 089, 090, 094, 097, 098, 099, 100, 101, 102, 103, 104, 106, 107, engine parts) | `architecture_decisions.md.md` |
| `.claude/design/home_evidence/home_hash_model_2026-11-12.md` | `home_hash_model_2026-11-12.md.md` |
| `.claude/design/home_stage2_mechanism_spec.md` | `home_stage2_mechanism_spec.md.md` |
| `docs/foundations/data_tiering_adr.qmd`, `reproducibility_hash_schema.qmd`, `reproducibility_same_input_same_output.qmd` | `docs_foundations_pages.md` |

Items that the checklists of the earlier consolidations (`consolidation/recipe_format/`, `consolidation/export/`, `consolidation/sessions/`) sent to this page: the tier lifecycle, caches, opening and trial of `rules_data_engine.md` (sections 4, 6, 7, 10, 11); the decorator standards (5.2, 5.3); the scientific audit protocol (12); the process of the completion of the ids and the key of a table that reads a participant (3, 7.1); the T3 table "how it is keyed and stored" named by `recipe_format_spec.md` 7.7 (4, 6, 7.1); the series key, the parts, the 128 bits, the two phases, the invariants and "T1 per table" of the hash model (7); and the hashes per node and the data hash (7.1, 7.2). Pointers that still name `rules_data_engine.md` for these (for example in `recipe_format_spec.md` 7.7) should name `data_engine.md`.
