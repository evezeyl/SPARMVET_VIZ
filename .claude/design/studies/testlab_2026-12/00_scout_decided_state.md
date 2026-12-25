# Scout: decided state, built state, broken items and the BLUEPRINT link for TEST_LAB

Task: TEST_LAB adaptation study (after BLUEPRINT, D-1133; Eve 2026-12-10 asked to start it in parallel with the BLUEPRINT design).
Scout, read only. No recommendation is made here: open options are named, Eve decides.
Repo: the repository root (main checkout). `tmp.md` was not read.

**How this was checked.** The scout had no shell tool, so NO Python run was made (no checker run, no scaffold run, no test run).
Labels: "verified (read)" = read by the scout at file:line; "round-1 run" = run by the round-1 reviewer, cited from `tmpAI/panel/blueprint_testlab_study/review_sonnet.md`, not re-run here; "reasoned" = from code reading, not run.

**Tags.** DECIDED = a ledger line taken by EVE (number given). CONFIRM = a rule, an ADR, a design file, a record, or an ambiguous reading, not an Eve decision. OPEN = no decision yet. MINE = the scout's own proposal or reading.

---

## 1. Decided by Eve about TEST_LAB or its pieces (ledger lines, status DECIDED, taken by EVE)

| # | Tag | Line | What it decides | Where |
|---|---|---|---|---|
| 1 | DECIDED | D-0048 | Order of work: HOME, then Gallery, BLUEPRINT and TEST_LAB last | ledger:77 (verified) |
| 2 | DECIDED | D-0271 | HOME and GALLERY first; BLUEPRINT and TEST_LAB only where the big recipe change forces it, kept minimal | ledger:303 (verified) |
| 3 | DECIDED | D-0286 | HOLD: "Blueprint and Test Lab beyond what the big build forces" | ledger:320 (verified) |
| 4 | DECIDED | D-0396 | TEST_LAB: a planning-only review; a guide for the LAB (utilities such as testing from synthetic data and preparing files in the correct format); folder `.claude/design/lab_revision/`; builds and decides nothing | ledger:430 (verified) |
| 5 | DECIDED | D-0595, D-0596 | No data cleaning "at least not HOME"; cleaning tools "live in LAB or other tools on the user side" (LAB read as Test Lab by the review session, ledger:742 reading note) | ledger:741-742 (verified) |
| 6 | DECIDED | D-0597 | The completion changes or removes nothing; HOME accepts TSV; conversion is done in Excel; the meaning of "-" and trimming are the recipe's and the user's job | ledger:743 (verified) |
| 7 | DECIDED | D-0602 | Excel converter is LAB; "for now I keep in developer"; the import accepts TSV; Parquet kept | ledger:748 (verified) |
| 8 | DECIDED | D-0604 | The three id-less metadata lines of the demo stay ("ok b"); a record of the demo's particularities is kept | ledger:750 (verified) |
| 9 | DECIDED | D-0589 to D-0594 | Ids completed where a metadata file is attached (D-0589); a third check of unique ids (D-0590); the union of unique ids (D-0591); a simple log of unmatched ids, "some cleaning here would need to be done ... before entering our system (eg. lab)" (D-0592); cleaning is the user's job (D-0593); the app is not for cleaning (D-0594) | ledger:735-740 (verified) |
| 10 | DECIDED | D-0603 | T0 (the file with added ids) is a suggestion of an option, NOT a decision | ledger:749 (verified) |
| 11 | DECIDED | D-0632 | Metadata is not an audit place; "Anonymisation is done before the data enters the app" | ledger:778 (verified) |
| 12 | DECIDED | D-0637 | A recipe always has at least one data table; a metadata table that no joined table joins is refused; "Test Lab is left alone" (the scope of the work now) | ledger:783 (verified) |
| 13 | DECIDED | D-0707 | "The LAB conversion script that prepares the data cleans automatically and REPORTS counts": UTF-8, BOM removed, CRLF and CR-only to LF, non-breaking and odd spaces converted, cells trimmed where the recipe asks, empty lines dropped. NOT built in `reformatter.py` (B7) | ledger:853 (verified) |
| 14 | DECIDED | D-0225 | The sample id is a String or a Categorical, never a number | ledger:254 (verified) |
| 15 | DECIDED | D-0884 | The demo deployment loads neither BLUEPRINT nor TEST_LAB | ledger:1036 (verified) |
| 16 | DECIDED | D-0896 | Build scope: HOME and GALLERY; "BLUEPRINT and TEST_LAB stay deferred" | ledger:1050 (verified) |
| 17 | DECIDED | D-0923 | Unique recipe id check, option a now. "The same check later from TEST_LAB and at save in BLUEPRINT" (later; not built, B8) | ledger:1078 (verified) |
| 18 | DECIDED | D-0942 | Option b: only the developer deployment loads BLUEPRINT; no deployment file changed now | ledger:1097 (verified) |
| 19 | DECIDED | D-0946 | Ids may be trimmed of spaces at left and right, and nothing more; "the user is supposed to verify the consistency of ids ... script (that will need to be updated) in the LAB". READING PROVISIONAL: whether the recipe trims or the app always trims | ledger:1101 (verified) |
| 20 | DECIDED | D-0951 | The app does not modify ids; it warns (refines D-0946) | ledger:1106 (verified) |
| 21 | DECIDED | D-0966 | Every data file a session uses is imported into the session (all work in the session) | ledger:1121 (verified) |
| 22 | DECIDED | D-0967 | A recipe holds no data path; the example data of a recipe is named in an optional separate file, paired by recipe id; the original TSV files enter at the start; Parquet keeps its mechanism. Reconsiders D-0762 | ledger:1122 (verified) |
| 23 | DECIDED | D-0968, D-0969, D-0970 | No fallback on a path unseen (D-0968); table identity and joins do not depend on the data path (D-0969); every table of a recipe has a data file; a file with column names and no rows is valid (D-0970) | ledger:1123-1125 (verified) |
| 24 | DECIDED | D-0976 | The pipeline handoff uses the same data file as the example data ("Yes the 'demo data' yaml would also work for pipelines"); format and location NOT decided | ledger:1131 (verified) |
| 25 | DECIDED | D-1022 | The example-data file is `<template id>.data.yaml` next to the template; holds `recipe_id` and, per table, the file path and an optional comment saying where it came from; a pipeline writes the same file | ledger:1177 (verified) |
| 26 | DECIDED | D-1027 | Every template, test fixture and test-data folder works under the new mechanism: "all of Eve's templates must work" | ledger:1182 (verified) |
| 27 | DECIDED | D-1098 | The release uses only HOME and GALLERY; BLUEPRINT and TEST_LAB are not used | ledger:1253 (verified) |
| 28 | DECIDED | D-1104 | After the deployment work: a multi-agent study of how to refactor BLUEPRINT, then TEST_LAB, so both can be used and tested before the refactored version exists | ledger:1259 (verified) |
| 29 | DECIDED | D-1105 | What BLUEPRINT must do (places, preview, actions, undo, every element of the spec, import and export of a recipe and a session, Claude via API and CLI) | ledger:1260 (verified) |
| 30 | DECIDED | D-1133 | BLUEPRINT builds recipes for HOME; reuses HOME's code (checker, build, data map, place model), never HOME's state; HOME's rules never block the building; "TEST_LAB comes after BLUEPRINT" | ledger:1288 (verified) |
| 31 | DECIDED | D-1134 | Hand-over BLUEPRINT to HOME: the user moves the exported file by hand; no in-app copy into HOME's recipes | ledger:1289 (verified) |
| 32 | DECIDED | D-1135 | BLUEPRINT is driven by the recipe spec (`recipe_spec.yaml`, registries, checker, "the one writer of recipe text"); it adds no rule of its own | ledger:1290 (verified) |
| 33 | DECIDED | D-1136 | BLUEPRINT reuses the recipe spec and the shared libraries, NOT HOME's code; built without importing HOME; shared pieces go into a library both import; a test fails when BLUEPRINT imports HOME's modules. Refines D-1133 in part | ledger:1291 (verified) |
| 34 | DECIDED | D-1137 | The shared build of tables and plots becomes a shared app package (`app/shared/`), used by HOME and BLUEPRINT. Refines D-1136 | ledger:1292 (verified) |
| 35 | DECIDED | D-1139 | BLUEPRINT saves by changing only the edited lines of the recipe text; comments kept; no new YAML library | ledger:1294 (verified) |
| 36 | DECIDED | D-1140 | BLUEPRINT forms come from the spec: a `keys:` block per element and a `help` per parameter; the checker is the only judge of where a step may go (option a) | ledger:1295 (verified) |
| 37 | DECIDED | D-1138, D-1141 | The Claude helper of BLUEPRINT is a specialised recipe agent; its instructions are concise and clear | ledger:1293, 1296 (verified) |
| 38 | DECIDED | D-1025 | BLUEPRINT edits templates and gets sessions; a validated recipe is exported to a production template (direction; details open). Replaces in part D-0848 | ledger:1180 (verified) |
| 39 | DECIDED | D-1029, D-1030 | Template version = `info.version` label, part of the session identity (built after the demo); BLUEPRINT's sessions and draft recipes deferred until BLUEPRINT is redesigned | ledger:1184-1185 (verified) |
| 40 | DECIDED | D-0846, D-0847, D-0848 | BLUEPRINT must not disturb HOME's work: its recipes are separate from the recipes HOME uses (D-0847); BLUEPRINT visible and loads, not used to make recipes until designed (D-0848) | ledger:996-998 (verified) |

**Superseded or partly replaced lines relevant to TEST_LAB:**
- D-0494 (BLUEPRINT and TEST_LAB build now) is replaced in part by D-0896 and D-1104: ledger:1335 (verified).
- D-0848 is replaced in part by D-1025: ledger:1324 (verified).
- D-0914 (recipe id in the stored name; mechanism open) is replaced in part by D-0923 (the mechanism part): ledger:1069, 1078 (verified).
- D-1133 is replaced in part by D-1136 (the "reuses HOME's code" part): ledger:1334 (verified).
- D-0946 is refined by D-0951: ledger:1106 (verified).

**Ledger gaps.** No ledger line decides the synthetic tool (AquaSynthesizer), the anonymiser's future, or where the scaffold lives. "Synthetic" occurs in the ledger at ledger:430 only (D-0396, a quoted wish of Eve). Anonymisation: D-0632 only.

---

## 2. Rules, ADRs and design files (CONFIRM unless stated)

| # | Tag | Source | Fact | Where |
|---|---|---|---|---|
| C1 | CONFIRM | rules_test_lab.md, prohibition 4 | "NEVER generate `analysis_groups:`, plot specs, or analysis wrangling from DataAnalysisRecipeBootstrapper." Table 4a: `analysis_groups:` = No | `.claude/rules/rules_test_lab.md:15, 140` (verified) |
| C2 | CONFIRM | ADR-084 §6 | Boilerplate includes `analysis_groups: {}` (empty stub). ADR banner: "Partly stale (2026-11-14)", bootstrapper output is format 0 | `.claude/knowledge/architecture_decisions.md:4011, 4070-4071` (verified) |
| C3 | CONFIRM | ADR-084 vs rules | ADR §4 header comment: "# NOT a pipeline manifest. NOT processed by the SPARMVET data engine." Rules 3b: "# NOT a pipeline data analysis recipe. NOT processed by the SPARMVET data engine." The two texts differ | ADR:4058 vs rules:105 (verified) <!-- audit:allow-old-word --> |
| C4 | CONFIRM | rules §4b | Lists three bugs of the bootstrapper ("plotting" key, hardcoded `metadata_schema`, missing `joins: {}`). The current code does not have them: `analysis_groups` written at `bootstrapper.py:218`, metadata only when supplied at `:209`, `joins` written at `:217`. The rule text is stale | rules:145-151 (verified) |
| C5 | CONFIRM | spaces/TEST_LAB.md | Header: "Status: Code exists (checked 2026-11-07)", "94 passing tests", "Last updated 2026-05-05"; not updated after D-0896 | `.claude/design/spaces/TEST_LAB.md:4-8` (verified) |
| C6 | CONFIRM | reformatter.py header | Says the UI "TL-UI-REFORMAT-1 — not yet built"; the UI exists in the handler | `libs/test_lab/src/test_lab/reformatter.py:21` vs `app/handlers/test_lab_handlers.py:880-992` (verified) |
| C7 | CONFIRM | developer_workflow.md §5 and §7 | Hand-over between spaces is file-based (export, then choose there). No in-app handoff of any kind (ADR-093) | `.claude/design/developer_workflow.md:124-135, 157-185` (verified) |
| C8 | CONFIRM | developer_workflow.md §7 table | "TEST_LAB Scaffolding → BLUEPRINT: export the boilerplate ZIP; open it in BLUEPRINT via BLUEPRINT's normal data analysis recipe load." Written before D-1134 and D-1136 | `developer_workflow.md:180` (verified) |
| C9 | CONFIRM | developer_workflow.md §5 | One in-space convenience: the scaffold can bake the reconciliation steps of the same session | `developer_workflow.md:136-142` (verified); the handler reads a reactive calc at `test_lab_handlers.py:369-398` (verified) |
| C10 | CONFIRM | rules §1 (stateless) | "Tools hold no state between runs"; handlers must not accumulate state. See C9 | `rules_test_lab.md:23-32` (verified) |
| C11 | CONFIRM | rules §2b, §5 | id_reconciliation imports only utils, polars, rapidfuzz; no peer domain import. grep of `libs/id_reconciliation/src` for transformer, blueprint_arch, viz_factory, ingestion, connector: no hit. Imports of utils at `core.py:7-8`, `recipe_steps.py:30` | verified (grep and read) |
| C12 | CONFIRM | rules §1, §6, §7 | No Shiny in `libs/test_lab` and `libs/id_reconciliation`; no ConfigManager in `libs/test_lab/src`. grep: no hit | verified (grep) |
| C13 | CONFIRM | rules §8, pyproject | `libs/test_lab/pyproject.toml` lists polars and openpyxl (lines 10, 12) and does NOT declare `utils`, which `bootstrapper.py:14-16` and `scaffolder.py:19-21` import. Tracked as TESTLAB-PYPROJECT-UTILS (tasks.md:285; the owner writes pyproject) | verified (read) |
| C14 | CONFIRM | rules §7 gate | `test_lab_enabled`: developer true (`config/app_features/developer.yaml:16`), qa true (`qa.yaml:30`); demo-vetinst, pipeline-*, standalone, web-demo false | verified (read) |
| C15 | CONFIRM | id transformation YAML | `core.py:170-180` writes the suggested steps with old action names ("lowercase", "strip_whitespace", "regex_replace"); the scaffold converts them to prefixed `polars_*` names (`recipe_steps.py:44-83`; `action_names.py:24-34`) | verified (read) |
| C16 | CONFIRM | decision_compliance.md rule G | "a default is never a decision". Relevant to the join key default (B6) | `.claude/workflows/decision_compliance.md:21` (verified) |
| C17 | CONFIRM | ADR-084 §1-§6 | Still the ADR of TEST_LAB: stateless toolbox; id_reconciliation lib; id_patterns in utils; synthetic config firewall; single-key boundary; boilerplate scope | `architecture_decisions.md:4009-4083` (verified) |
| C18 | CONFIRM | spec and scaffold | The scaffold writes a `completion` block for entity-id tables (marker and meaning). The completion form in the spec is PROVISIONAL (an agent's choice, built 2026-11-24) | `bootstrapper.py:134-136`; `recipe_spec.yaml:74-76` (verified) |

---

## 3. What is built and what runs (code read by the scout)

| Tool | Entry | What it does | Writes | Runs today? |
|---|---|---|---|---|
| ID Reconciliation | UI `app/handlers/test_lab_handlers.py:58-315`; library `libs/id_reconciliation/src/id_reconciliation/` (core.py, matcher.py, recipe_steps.py) | Two files, one key each; exact, pattern and fuzzy (rapidfuzz) matches; many-to-many flag; download of an id transformation YAML (`tl_recon_download`, handler:283-313) | YAML id transformation | Yes by code, not run. Strict-xfail defects: `libs/id_reconciliation/tests/test_suggested_steps.py:87, 96, 105` (verified) |
| Scaffold (data analysis recipe) | UI `handler:319-531` → `app/modules/test_lab_studio.py:29-76` (`scaffold_from_uploads`) → `libs/test_lab/src/test_lab/scaffolder.py:43-85` (`scaffold`) | Writes a ZIP: `<id>/<id>.yaml` (master), input_fields and tier1 fragments, a joins fragment, `<id>.data.yaml` (example data) | ZIP download | Runs; the output is NOT loadable (B1, B2). Round-1 run: review_sonnet.md:11-13 |
| Scaffold script | `assets/scripts/create_data_analysis_recipe.py` (argparse, no UI) | A second scaffolder: writes with `utils.recipe_factory` (write_recipe, write_fragment, minimal_*), runs `check_recipe(..., "run")` and writes nothing when the recipe is invalid (`:223`); adds a group "First look" with a plot (`:176-177`) | files in `--out_file` | Not run here. Consumer test named in its header: `app/tests/test_writers_emit_format_one.py` (`:40`) |
| Bootstrapper | `libs/test_lab/src/test_lab/bootstrapper.py` | Used by the scaffolder (`self._bs`, `scaffolder.py:102-153`); its `bootstrap()` (`:141-224`) writes files to a folder; no UI caller found | files | Used as a library by the scaffolder; no separate UI (reasoned from the call graph) |
| Synthetic (AquaSynthesizer) | UI `handler:540-682`; library `aqua_synthesizer.py` (propose_config, generate, save_config, load_config, list_scenarios: lines 50-125) | Demo or stress-test TSV; named scenarios saved as YAML with root `synthetic_data_config:` (`aqua_synthesizer.py:112`); reads the source with `n_rows=100` (`:137`) | TSV download; scenario YAML | Yes by code, not run. Header comment at `aqua_synthesizer.py:46` (verified) |
| Anonymiser | UI `handler:685-~880`; library `anonymiser.py` | Replaces ids by `ANON_`, sha256 hex prefix, or a custom pattern; the key column is renamed `anon_<id column>` (`anonymiser.py:120`); hash prefix 8 hex characters, uppercase (`:40`, `:48`); writes anonymised TSVs, a mapping TSV, and an audit YAML with the NOT-a-recipe header (`:36`) | TSVs, mapping, audit YAML | Yes by code, not run. Reported defects, not re-checked: `.claude/design/lab_revision/03_parked_items_and_known_gaps.md`, section 2 (items 25 to 30) |
| Reformatter | UI `handler:880-992` (`tl_reformat_*`, calls `DataReformatter` at :970-992); library `reformatter.py` (convert_xlsx, convert_csv, convert_folder) | XLSX and CSV to TSV; reads all columns as text (`reformatter.py:114`, infer_schema_length=0) | TSV | Yes by code, not run. No BOM, CRLF, non-breaking space or count handling (B7) |
| XLSX extractor | `test_lab/extractor.py` (removed 2026-12-24, commit 25900b762) (XlsxExtractor, `:13-22`) | Excel to TSV per sheet, with a config | TSV | Library and tests only: no caller in `app/` (grep), verified by grep |
| Shell and accordion | `app/modules/test_lab_studio.py:79-128` (TestLabStudio: five accordion panels) | Shell; imports `shiny.ui` only (`:23`); tools imported inside functions | none | Yes by code |

**Round-1 checks of the scaffold output (cited, not re-run):**
- E03: an id `001` is typed Int64 with is_entity_id: true (`bootstrapper.py:55-56, 90`; `scaffolder.py:161, 166`). E03 refuses it (`recipe_check.py:465-475`; D-0225). Round-1 run: review_sonnet.md:12.
- Loader: `analysis_groups: {}` is refused as "missing the required 'analysis_groups:' block" (`config_loader.py:193-199`; `if not self.raw_config.get("analysis_groups")`, so `{}` and absent are both refused). Round-1 run: review_sonnet.md:11.
- Profile run: T09 "profile run needs at least one group with one plot" (`recipe_check.py:1206-1207`, only for the profiles run, gallery, audit). Round-1 run: review_sonnet.md:11.
- Type inference from 100 rows: text after row 100 in a number-looking column crashes the scaffold (`scaffolder.py:110, 119`; `bootstrapper.py:79`). Round-1 run: review_sonnet.md:13.

**Format 1 check by reading (not run):**
- OK by reading: `spec_version: 1`, `data_engine`, `plot_engine`, `info` with `ui_label`, `version`, `description` (`scaffolder.py:205-216`); table keys `ui_label`, `source: {type: local_tsv}`, `null_values`, `strip`, `input_fields`, `tier1` (`bootstrapper.py:127-138`); no `output_fields`, no `final_contract`, no table-level `type:` (grep: none); no `source.path` (W5, `bootstrapper.py:129`; spec check S05 at `recipe_check.py:449-462`); prefixed action names from `action_names` (`scaffolder.py:188` `polars_join`; `action_names.py:24-34`); joins with `ingredients` and `tier1` (`scaffolder.py:133-140`); `is_entity_id` and `original_name` are spec keys (`recipe_spec.yaml:33`, `:125`).
- NOT OK by reading: `analysis_groups: {}` (B1); Int64 entity id (B2).
- Not checked: the parameter names of `polars_join` (`right_ingredient`, `on`, `how`, `maintain_order`, `scaffolder.py:189-193`) against the spec; the exact keys of the `completion` block against the spec.
- The example-data file is written with every scaffold (`scaffolder.py:153`; `bootstrapper.py:223-224`).

---

## 4. Broken items (B)

| # | Tag | Defect | Evidence |
|---|---|---|---|
| B1 | DECIDED (rule G and D-0225 do not apply here; this is a bug) | The scaffold master has `analysis_groups: {}`; the loader refuses it; a profile run refuses it | round-1 run (review_sonnet.md:11); `scaffolder.py:224`; `bootstrapper.py:218`; `config_loader.py:193-199`; `recipe_check.py:1206-1207` |
| B2 | DECIDED (D-0225) and broken | A numeric-looking id column (`001`, `002`) is typed Int64 with is_entity_id: true; E03 refuses it; leading zeros are lost | round-1 run (review_sonnet.md:12); `bootstrapper.py:55-56, 90`; `scaffolder.py:161, 166`; `recipe_check.py:465-475` |
| B3 | CONFIRM (bug) | Types are inferred from the first 100 rows (`n_rows=100`); a text value after row 100 of a number-looking column crashes the scaffold | round-1 run (review_sonnet.md:13); `scaffolder.py:110, 119`; `bootstrapper.py:79`. The reformatter reads all columns as text (`reformatter.py:114`) |
| B4 | CONFIRM (reasoned, not run) | The scaffold reads uploads as TSV whatever the extension (`separator='\t'`, `scaffolder.py:96, 110, 119`), but the upload accepts `.csv` (`handler:329-335`); a CSV would be read wrongly | reasoned from code; to verify by run |
| B5 | CONFIRM (reasoned, not run) | The example-data file names each data file by `source_path`: relative to the working folder, else ABSOLUTE (`bootstrapper.py:104-111`). The UI passes the Shiny upload's temp path (`handler:416-418`, the `datapath`), outside the working folder, so the listed paths would be absolute; the docstring says the example-data file refuses an absolute path (PA01) | reasoned from code and docstring; to verify by run |
| B6 | OPEN decision, silent default in the code | The join key defaults to `sample_id` silently, in the form (`handler:341`, `:423-425`) and in the class (`scaffolder.py:39`); the default is filled in without being chosen. Rule G (C16) says a default is never a decision | `test_lab_handlers.py:341, 423-425`; `scaffolder.py:39`; tasks.md:830 (TESTLAB-EMPTY-KEY-DEFAULT, waits for Eve); FOR_EVE/QUESTIONS.md:91 (Q-028, recommendation b, in "Deferred") |
| B7 | DECIDED (D-0707), not built | The "LAB conversion script" cleaning with counts is not in `reformatter.py`: no CRLF or CR-only handling, no non-breaking space conversion, no count report | `reformatter.py`: the writes are `write_csv(..., separator="\t")` at :84 and :119; the only BOM mention is the docstring at :98 (verified by read) |
| B8 | DECIDED (D-0923), not built | The unique recipe id check "later from TEST_LAB" is not in the scaffold: the scaffold takes the id the user types and does not check it against other recipes | `test_lab_studio.py:29-76`; `test_lab_handlers.py:405-425` (verified by read). The check script for folders exists: `assets/scripts/check_recipe_ids.py` (Glob) |
| B9 | DECIDED (D-0946), not found | The "Test Lab id script" that D-0946 says is to be updated is not identified by name in `assets/scripts/` (Glob for reconcile, id, lab, csv, extract: no such script) | Glob (verified); tasks.md:1150 TESTLAB-ID-SCRIPT-UPDATE |
| B10 | CONFIRM (defect) | Strict-xfail defects of the ID suggestions (the test reasons: the delimiter step is always `_` to `-`; a step keeps an ID not longer than a bound; a pattern applies only to the IDs that match) | `libs/id_reconciliation/tests/test_suggested_steps.py:87, 96, 105` (verified; reasons read at those lines) |
| B11 | CONFIRM (reported, not re-checked) | Anonymiser: a missing id crashes; the hash is unsalted, 8 hex characters, with no collision report; the mapping is written in the same ZIP with no warning | `anonymiser.py:40, 48` (verified, hash); the other points only reported: `lab_revision/03_...` section 2 items 25-30 |
| B12 | CONFIRM (rule vs code) | The scaffolder and the bootstrapper write `analysis_groups` although rules §4 says never. The engine refuses an empty block (B1). The rule and the loader contradict each other: without a plot the scaffold does not load, and the rule forbids the plot | rules:15, 140; `scaffolder.py:224`; `config_loader.py:193-199` |
| B13 | CONFIRM | Two scaffolders with different output: `scaffolder.py` (UI) and `create_data_analysis_recipe.py` (script, which checks and refuses) | round-1 (review_sonnet.md:16); `create_data_analysis_recipe.py:176-177, 223, 235` (verified) |
| B14 | CONFIRM | `create_data_analysis_recipe.py` imports `app.modules.data_analysis_recipe_validator` (`:209`): a script under `assets/` reaches into the app | `create_data_analysis_recipe.py:209` (verified) |
| B15 | CONFIRM | The bootstrapper and the scaffolder write recipe YAML with `yaml.safe_dump` and their own `IncludeRef` representer (`bootstrapper.py:31-36`; `scaffolder.py:26`; dumps at `scaffolder.py:147, 172, 197`). They do not use `utils.recipe_factory`, "the one way to write recipe text" (`recipe_factory.py:2-9`). grep: no `recipe_factory` in `libs/test_lab/src` | verified by grep and read |

---

## 5. Open questions (OPEN)

| # | Tag | Question | Where |
|---|---|---|---|
| O1 | OPEN | How a scaffold becomes loadable: a plot stub (the script's "First look" group, `create_data_analysis_recipe.py:176-177`), an empty group, or a loader change? The rule (C1) forbids generating analysis_groups; the loader (`config_loader.py:193-199`) refuses the empty block. Eve decides | B1, B12 |
| O2 | OPEN | The join key: asked, or a default? Today a silent `sample_id` (B6). Q-028 recommendation b is deferred, not answered | FOR_EVE/QUESTIONS.md:91; tasks.md:830 |
| O3 | OPEN | Does the scaffold stay in TEST_LAB (after BLUEPRINT, D-1133) or move into BLUEPRINT as "New recipe from my data files" (this changes ADR-084 and rule 4)? Round 1 asked it as question 7 | `round2/design.md:597` (states the scaffold is TEST_LAB's); `review_sonnet.md:82` (round-1 question 7, open) |
| O4 | OPEN | Which scaffolder survives (three exist: the UI scaffolder, the bootstrapper, the script) | B13; round-1 finding f (review_sonnet.md:16) |
| O5 | OPEN | Should TEST_LAB write recipe text through `utils.recipe_factory` (the one writer) and the text store of D-1139, as BLUEPRINT does (D-1135)? | B15; `libs/utils/src/utils/recipe_factory.py:2-16`; ledger:1290 |
| O6 | OPEN | The recipe trims or the app trims? D-0946 reading is PROVISIONAL; D-0951 says the app does not modify ids; the id cleaning steps TEST_LAB writes into tier1 (strip, replace, lower) are recipe content | ledger:1101, 1106; `recipe_steps.py:44-83` |
| O7 | OPEN | The case of a metadata table that no joined table lists is not decided | ledger:783 (verified) |
| O8 | OPEN | T0 (the file with added ids) as a place: not decided (D-0603) | ledger:749 |
| O9 | OPEN | What TEST_LAB must be (purpose, the five journeys, file hand-overs, reproducibility of synthetic data) and the "larger decisions" of the LAB guide | `lab_revision/04_what_test_lab_must_be.md:5-16` (reported by the review session, not re-read here); `.claude/design/lab_revision/` (GUIDE.md, ORDER.md, SUBTASKS.md exist) |
| O10 | OPEN | Synthetic tool: keep, adapt or retire. No ledger line decides it (only D-0396 asks for the guide) | ledger:430; rules §3 |
| O11 | OPEN | Anonymiser: the hash design and the mapping file (B11) are not decided | ledger:778 (D-0632: done before the data enter the app) |
| O12 | OPEN | The Excel converter: "later on open lab to user - but it needs to be perfected"; developer only for now (D-0602). When and how it opens to the user is not decided | ledger:748 |
| O13 | OPEN | Whether TEST_LAB's reconciliation carry-over into the scaffold (C9) stays, given the stateless rule (C10) | developer_workflow.md:136-142; rules §1 |
| O14 | OPEN (records) | Records to fix when Eve decides: TEST_LAB.md "Built" (C5), ADR-084 format 0 text (C2, C3), rules §4b (C4), the reformatter header (C6) | CONFIRM records |
| O15 | OPEN | TESTLAB-REVIEW-1 (done) listed 15 fixes waiting for Eve's reading; which are still open is not checked | tasks.md:847; `.claude/design/exploration/2026-11-18_test_lab_review.md` (exists, not read) |

---

## 6. How BLUEPRINT's 2026-12-10 design touches TEST_LAB

**Every place where TEST_LAB is named in `tmpAI/panel/blueprint_testlab_study/round2/design.md`:**
- `design.md:192`: a list of layers from the earlier study V (L2 "scaffold"); the text says "old TEST_LAB bootstrapper, easy" for the layer, cited from the workbench study `STUDIES/B_engine/EVALUATION_PLAN_DATA_DRIVEN_CORE.md:189-199` (the scout's page `00_scout_decided_state.md` cites it). Not a decision.
- `design.md:597`: "the scaffold from data files is TEST_LAB's, after BLUEPRINT (D-1133)". This is the design's reading; the move (O3) is open.
- No other line of `design.md` names TEST_LAB (grep, verified).

**What BLUEPRINT reuses (design lines as cited; the design is not built):**
- `libs/utils`: `recipe_factory` ("the one writer", `design.md:42`), `recipe_edit` (new), `lineage_layout`, `table_keys`, `recipe_forms` (`design.md:40-47, 142`). TEST_LAB already uses utils: `utils.engines`, `utils.example_data`, `utils.recipe_check.spec`, `utils.action_names` (`bootstrapper.py:14-16, 21`; `scaffolder.py:19-21`).
- The recipe spec and registries: `recipe_spec.yaml` (D-1135; D-1140 `keys:` block and `help`).
- `app/shared/` (Tier 3, D-1137): catalogues, engine registry, build core, HOME gate, data check, notices (`design.md:53, 143-145`). TEST_LAB does not draw a plot and does not need the build; its checks are `utils.recipe_check` (`check_recipe`).
- The text store and edit with a re-read (D-1139; `design.md:132`): BLUEPRINT edits text, it does not reload and rewrite. TEST_LAB writes new text (a scaffold), which the design routes through `recipe_factory` (`design.md:42`).
- The example-data file and the import of a recipe with its data copies (`design.md:315-317`): BLUEPRINT's import copies the listed files into the session folder and keeps the original paths as the `comment` of each entry. This is the same file TEST_LAB writes (`scaffolder.py:153`).

**What BLUEPRINT replaces or changes for TEST_LAB (MINE, to be decided by Eve):**
- The writer (`yaml.safe_dump` in TEST_LAB, B15) → `recipe_factory` (the same writer for both, as D-1135 asks for BLUEPRINT).
- The scaffold's checks (none in the UI scaffolder; only the script runs `check_recipe`, `create_data_analysis_recipe.py:223`) → the BLUEPRINT "HOME would say" verdict (`design.md:340-344`).
- The export gate (`design.md:359`, OPEN Q4): "export for HOME only when HOME would open the recipe".

**Hand-over TEST_LAB to BLUEPRINT (MINE, a proposal only; nothing decided):**
- File-based, as ADR-093 and developer_workflow §7 require (`developer_workflow.md:157-185`). TEST_LAB writes a folder `<id>/` holding `<id>.yaml`, its fragments at relative paths, and `<id>.data.yaml`: the same layout as BLUEPRINT's export (`design.md:356-358`) and as the scaffold ZIP today (`scaffolder.py:81-153`). BLUEPRINT's import then reads it (`design.md:315-317`).
- The import needs the example-data paths to be relative (B5). A scaffold from the UI lists temp paths today: this must be fixed before any hand-over.
- No in-app link between the two spaces (`developer_workflow.md:171-176`; the flags `test_lab_enabled` and `blueprint_enabled` are separate). A recipe made in TEST_LAB opens in BLUEPRINT only after the user chooses the file.
- A recipe made in BLUEPRINT reaches HOME only by the user's manual move (D-1134, ledger:1289).

**Scope rules that bind the adaptation (DECIDED):** D-0597, D-0595/0596 (cleaning in LAB, not in HOME), D-0632, D-0637 ("Test Lab is left alone" for the work of now), D-1027 (templates and fixtures work under the new mechanism), D-0225 (sample id), D-0966, D-0968, D-0970 (no fallback; a file per table), D-0923 (unique id check later from TEST_LAB).

---

## 7. Counts

- DECIDED: 40 points in section 1; the broken items B1, B2, B7, B8, B9 have a DECIDED source (5 of section 4).
- CONFIRM: 18 points in section 2 (C1 to C18); 9 items in section 4 (B3, B4, B5, B10, B11, B12, B13, B14, B15).
- OPEN: 15 points in section 5 (O1 to O15); B6 is an open decision with a silent default (1 item in section 4).
- MINE: 3 points in section 6 (the writer, the file hand-over layout, the relative-path rule). The hand-over layout is a proposal only.

Counts are of the points in the tables, not of ledger lines.

## 8. Broken, in short (for the panel)

1. The scaffold's master has `analysis_groups: {}`: refused by the loader and by a profile run (B1; round-1 run).
2. Numeric-looking ids are typed Int64 with is_entity_id, which E03 refuses (B2; round-1 run; D-0225).
3. Types are inferred from 100 rows: a late text value crashes the scaffold (B3; round-1 run).
4. Uploads are read as TSV whatever the extension; `.csv` is accepted by the upload (B4; reasoned).
5. Example-data paths from the upload temp folder are absolute and would be refused (B5; reasoned).
6. A silent default join key `sample_id` (B6; Q-028 deferred).
7. D-0707 (cleaning and counts of the LAB conversion) is not built (B7).
8. D-0923 (unique id check from TEST_LAB) is not built (B8).
9. The id test script to update (D-0946) is not identified (B9).
10. Strict-xfail defects in the id suggestions (B10).
11. Anonymiser: reported defects (B11, not re-checked).
12. `libs/test_lab/pyproject.toml` does not declare `utils` (C13).

## 9. Points for the panel to decide (Eve decides; not the scout)

- O1: how a scaffold is made loadable (plot stub, or loader change).
- O2: the join key asked, not defaulted.
- O3: scaffold in TEST_LAB or in BLUEPRINT (changes ADR-084 and rule 4).
- O4: which scaffolder survives.
- O5: TEST_LAB writes through `recipe_factory`.
- O6: trim rule (recipe or app).
- O10, O11, O12: synthetic tool, anonymiser, Excel converter.

## 10. Not found

- No ledger line decides the synthetic tool, the anonymiser's future, or the TEST_LAB UI redesign.
- No ledger line states a TEST_LAB hand-over format.
- `XlsxExtractor` has no caller in `app/` (grep).
- No open GitHub issue checked (`gh` not available to the scout).
- No test, checker or scaffold was run by the scout (no shell tool).
