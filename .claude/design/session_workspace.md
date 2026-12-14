# A session works on its own copy of the recipe and its own data (design; Z, W1, W3, W2, W8, W7, W4a, W4b, W6 and W5 built)

**Status (2026-12-02, third version, with D-0959 to D-0977).** Design page of task SESSION-WORKSPACE-BUILD, written before the demo as Eve asked (D-0957). The build is after the demo (D-0954, D-0957). It builds on the sessions code of branch `task/session-d5` (slices S3, S6, S6b, S9, S10), which is merged into `dev` first (D-0957). Every `file:line` below was READ on `task/session-d5` at commit `029fcef9` unless it says `dev` (read at `a08be7aa`). It folds in the tasks RECIPE-NO-DATA-PATH, PIPELINE-DATA-HANDOFF, RECIPE-FLAT-COPY and ZIP-LIMIT-RAISE (section 5).
**Tags.** DECIDED (a ledger line taken by EVE), PROPOSED (the author's; Eve accepts or changes it; nothing is built from it before she does), OPEN (a question for Eve, section 6). **Evidence words:** READ (file:line), RAN (a command was run), REASONED.
**Read with:** `.claude/design/session_register.md` (the register, the store, the slices S1 to S11), `.claude/design/recipe_format_spec.md` (the `source` field, :387), ADR-107 (the recipe gate of HOME), ADR-089 and ADR-101 (keys by content), `.claude/design/home_audit_what_is_true_now.md` (the audit). Inputs: `tmpAI/reports/session_workspace_scout.md`, `tmpAI/reports/data_manifest_scout.md`, `tmpAI/panel/session_workspace/`, `tmpAI/panel/data_manifest/` (main checkout). <!-- audit:allow-old-word -->

## 1. The model in seven sentences

1. The list of recipes in HOME's left panel is a list of **templates**, named "data analysis templates" (D-0954, D-0955). A template is **method only: it names no data file** (D-0967).
2. Choosing a template **opens a session**, and the session keeps **its own copy** of the recipe as **one flat file**, made once, at that moment (D-0954, D-0975, D-0977).
3. HOME, the audit and the export **work on that flat copy**, from the first open; the audit recipe is the flat copy plus the audit steps, named `_audit`, and the export writes it without a second conversion (D-0954, D-0977).
4. A session is the **unit of work**: every data file it uses (the user's upload, the template's example data, a pipeline's data) is **imported** into the session's own folder and read from there (DECIDED, D-1034; built in W4a for uploads, W4b and W6 bring the example data and the pipeline data); there is no hidden fallback to a path, and every table has a file, perhaps only a header (D-0966, D-0968, D-0970).
5. A template's example data is named in a **separate optional file paired with the template by its id**; before the first run on it the screen says "example data, not your own: Replace it or continue". A pipeline hands its data to the app with the **same kind of file** (D-0967, D-0974, D-0976).
6. When the template changes later, the user **is told** and chooses "Keep my copy" or "Start a new session on the new template"; nothing is forced; no "update" act for now (D-0954, D-0958).
7. A session records the app version (from `pyproject.toml`), polars, plotnine and the git commit; a session made with another app, polars or plotnine version is **refused**, and during development the user deletes it (D-0956, D-0961, D-0962, D-0963).

What the user sees: the left panel says "Data analysis templates"; at the choice of a template, which example data is paired with it, if any; before the first run on example data, "This session uses example data from the template. It is not your own data. Replace it or continue." (PROPOSED words, from the user viewpoint); a line saying the session runs on its copy of the template (name, day taken); the data of the session with, per table, where it came from (example data, own upload, pipeline); when the template changed, a notice with the two choices; for a session of another version, one plain refusal naming both versions.

## 2. What is decided, what is not

### Decided (ledger lines taken by EVE, read in the main checkout at `a08be7aa`)

| Line | What it says, in one line |
|---|---|
| D-0954 | A session works on its own copy of the recipe; choosing a recipe opens a session; HOME, the audit and the export work on the copy; the list serves as templates; a changed template is told with "Keep my copy" / "Start a new session on the new template"; nothing forced. |
| D-0955 | The list and its panel title are named "data analysis templates". When the rename is built, and whether other places change, is NOT decided. |
| D-0956 | An imported session made with another app or engine version (polars, plotnine) is refused, for now. |
| D-0957 | This page before the demo; `task/session-d5` merged before the demo; the build after. |
| D-0958 | No "update to the current recipe" act for now. |
| D-0959 | The S6b button "Use the recipe on disk" is removed before the merge of `task/session-d5`. |
| D-0960 | A Restore whose kept recipe copy is missing or damaged is refused. |
| D-0961 | App version read from `pyproject.toml`; the session and the export record app version, polars, plotnine and the git commit; refused only on app, polars or plotnine; the commit is not compared. |
| D-0962 | During development a refused session is deleted by the user; no migration code. |
| D-0963 | A recipe is code specific to its engine; a session cannot run its recipe on another engine. |
| D-0966 | Every data file a session uses is imported into the session (D-1034: its own copy in the session folder; built in W4a for uploads). NOT decided: when; whether the zip carries data (item 22); size limits. |
| D-0967 | A recipe holds no data path (recipe spec; checker S05). Example or test data is named in an optional separate file paired with the recipe by id, imported like an upload; screen "Replace it or continue". Scope: how the ORIGINAL data files enter; the stored Parquet tables keep their mechanisms. Reconsiders D-0762. NOT decided: name and format of that file; whether `source.type` stays. |
| D-0968 | No hidden fallback: a file is found in the session or imported; `file_place`'s fallback to `raw_data/<table id>.tsv` goes. |
| D-0969 | Whether two tables read the same file, and the joins, do not depend on the data path; `recipe_graph.py:265` is adapted. |
| D-0970 | Every table has a data file; a header-only file is valid; no "no file" state while the app runs (`table_keys.py:294`). |
| D-0971, D-0972, D-0973 | The import limit of a session or bundle zip is a deployment setting; it starts at 500 MB for the zip and 2 GB unpacked (it replaces the 1 MB / 10 MB of D-0283; the mechanism of D-0283 stays). |
| D-0974, D-0976 | A pipeline passes data without user interaction; the data is imported like any import; it uses the same file as the example data. The format (TSV list or YAML) is decided later; the location given at start (deployment setting or environment variable) is the direction, details NOT decided; a Galaxy study. |
| D-0975, D-0977 | The session's recipe copy is ONE flat file, includes resolved, made once at the import of the template, reusing the one-file writer of the export (`audit_places.audit_recipe_of`); the export does not flatten again: the audit recipe is a copy of the flat recipe plus the steps, named `_audit`. |
| D-0947 | A restored session runs on its kept copy (S6b). |
| D-0721 | A session keeps a snapshot of the recipe by hash in the store. (D-1034, DECIDED: the snapshot is the session's own file named by the template id, in the session folder; built in W4a.) |
| D-0722, D-0931 | A stored file or snapshot is deleted only when no session refers to it. (D-1034, DECIDED: the store goes; deleting a session deletes its folder. The Parquet cache stays shared, keyed by content. Built in W4a.) |
| D-0723, D-0743 (D-0743 changed by D-1325, 2026-12-13; identity = template content + main data + audit steps, refining D-1062) | Same recipe, main data and audit steps reopen the same register; same recipe and data with other audit steps may be kept both; no "fresh session" button; an import equal to a stored session (same steps too) is refused, and the list shows who last changed a session and when. Old wording: `.claude/outdated/design/session_duplicate_rule_2026-12-13.md`. |
| D-0713 | One recipe plus one main dataset is one session; other main data starts again from the original recipe. |
| D-0720, D-0744, D-0764 | Uploads are copied into the session folder (D-1034; built in W4a); the hash is taken once; a missing file waits and is named. |
| D-0847, D-0848 | BLUEPRINT must not disturb HOME; it is not used to make recipes until designed. |
| D-0102, D-0120, D-0040 | The audit only adds steps; the audit recipe is a full copy plus the steps; copy minus steps = original. |
| D-0312, D-0823 | Older session files are refused, never converted; the format number is 8 since the audit files were renamed. |
| D-0771 | Stored tables are named `<recipe id>@<table>`. |
| ADR-107, ADR-089, ADR-101 | Structure checked at start, data at choice; keys by content. |

### Not decided (each is in section 6, or named here)

- The name, format and place of the example-data file (D-0967, D-0976): section 6, question 4.
- Whether `source.type` stays in the recipe (D-0967): section 6, question 5 (the coordinator and the scientist recommend yes).
- The pipeline location details (D-0976): section 6, question 6.
- Whether the session zip carries the data (item 22, D-0966): section 6, question 7.
- When the rename of D-0955 is built: PROPOSED in W3 (HOME's left panel; docs in the same change).
- Everything marked PROPOSED.

## 3. What this reconsiders or extends

| Decision or built work | Old rule (one line) | New rule (one line) | Record needed |
|---|---|---|---|
| D-0102 | The ORIGINAL recipe is "what HOME opens". | HOME opens the session's flat copy of a template; the audit recipe is that copy plus the steps (D-0977). The audit only adds steps, unchanged. | Covered by D-0954, D-0977; ADR-108 below. |
| D-0762 | The recipe names its default data, which opens for development and the demo. | The template names no data; its example data is in the paired file and is imported into the session, with "Replace it or continue" (D-0967). | Covered by D-0967 (it names D-0762). ADR-107 point 7 is amended by ADR-108. |
| D-0713 | Other main data "starts again from the original recipe". | Read as: the template as it is now (PROPOSED; question 2). | Ledger note after Eve's answer. |
| D-0723 | Same recipe + same main data = the same register. | "Start a new session on the new template" makes a second session on the same data (question 1). | A ledger line after Eve's answer. |
| D-0721 and S6 as built | A snapshot of the recipe's FILES (entry plus includes, relative paths) kept by hash (`recipe_snapshot.py:49-51`), written back as a folder with `_up` for `..` (`recipe_run.py:40`, `:62-79`). | ONE flat file made once at the import (D-0975); the multi-file snapshot, the folder of copies and the `_up` trick go. The recipe hash of a session is the hash of that flat file. | Covered by D-0975; S6/S6b code is replaced in W2. |
| Export audit recipe (old rules section 7.2 rule 10; now export_specification.md) | The export resolves the original and writes `audit_recipe/<id>_audited.yaml` (`audit_places.py:243-245`). | The audit recipe = the session's flat copy plus the steps, named `_audit`; no conversion at export (D-0977). | Covered by D-0977; the contract text is updated in W2. |
| D-0720, D-0836 | Only uploads are copied; a session on the recipe's own data is not copied and Restore refuses when that file changed. | Every data file is imported into the session (D-0966); no fallback (D-0968); the D-0836 refusal disappears for sessions made after W4. | Covered by D-0966, D-0968. |
| Recipe spec and checker | `source` with `type` and `path` is required (spec :387; S05 `recipe_check.py:449-463`). | No `path` (D-0967); `type` PROPOSED to stay (question 5). | Covered by D-0967; spec and checker change in W5. |
| `recipe_graph.py:265`, `table_keys.py:294` | Two schemas are the same table only with equal explicit paths; a table with no file is keyed "no file". | Sameness of the read file is the hash of the imported copy (D-0969); every table has a file, so "no file" goes (D-0970). | Covered by D-0969, D-0970. |
| D-0283 | 1 MB zip, 10 MB unpacked (session zip only). | 500 MB / 2 GB, deployment settings, for session and bundle zips (D-0972, D-0973). | Covered. |
| ADR-107 | The gate checks the recipe files on disk. | The gate checks the TEMPLATE at start and the session's flat copy before it runs (structure and data), as S6b already does after a Restore (`bootloader.py:533` `copy_gate`). | An "Extended by ADR-108" note when ADR-108 is accepted. |
| D-0947 | A RESTORED session runs on its copy. | EVERY session runs on its copy. | Covered by D-0954. |

### Draft ADR (PROPOSED, for Eve; NOT added to `architecture_decisions.md`)

> **ADR-108 (draft): A session works on its own flat copy of a template and on its own imported data; a template names no data (2026-12-02)**
>
> **Status:** PROPOSED. Decided in substance by Eve on 2026-12-02 (D-0954 to D-0977); this text is an agent's and waits for her yes. **Extends:** ADR-107 (the gate also checks a session's copy; its point 7 changes: the template names no default data, the example-data file does), D-0947. **Reconsiders:** D-0102 (what HOME opens), D-0762 (the default data), D-0723 (once question 1 is answered). **Replaces:** the multi-file snapshot of S6 (D-0975).
>
> **Decision.**
> 1. The recipes a deployment offers in HOME are **templates** ("data analysis templates", D-0955): method only, no data path (D-0967).
> 2. Choosing a template imports it into a session: the template is resolved ONCE into **one flat recipe file** (D-0975), kept in the session folder as one file named by the template id (DECIDED, D-1034; built in W4a); the register points to it. The audit recipe is that file plus the audit steps, named `_audit`, written by the export as it is (D-0977).
> 3. **Every reader of the recipe** in HOME, the audit and the export reads the flat copy, through one function (`DataOrchestrator.recipe_file`).
> 4. **Every data file** of a session is imported into the session folder and read from there through one function (`locate_dataset_file`) (DECIDED, D-1034; built in W4a for uploads); there is no fallback to a path; every table has a file, a header-only file is valid (D-0966, D-0968, D-0970). A template's example data, and a pipeline's data, come in through a separate file that lists the files per table and is paired by the recipe id (D-0967, D-0976).
> 5. Whether two tables read the same file is decided by the hash of the imported file, never by a path (D-0969).
> 6. The copy is checked like a recipe (structure and data, ADR-107) before it runs.
> 7. A changed template is told; "Keep my copy" or "Start a new session on the new template"; no update act (D-0958).
> 8. A session records the app version, polars, plotnine and the commit; another app, polars or plotnine version is refused; the commit is not compared (D-0956, D-0961, D-0963); during development a refused session is deleted (D-0962).
> 9. The same content gives the same table keys (ADR-089, ADR-101).
>
> **Consequences.** A fixed template reaches only a new session. A session is reproducible from its own flat recipe and its own data files, without any file outside it. BLUEPRINT edits templates, never a session's copy (D-0847). The disk recipe is read only to import it and to compare it with a session's copy.

## 4. The places that change (READ, grouped by slice)

Most readers of the recipe already go through `DataOrchestrator.recipe_file` (`orchestrator.py:218-225`; guarded by `app/tests/test_recipe_file_authority.py`) and most readers of data through `locate_dataset_file` (`orchestrator.py:276-300`; `dev` `:245`). They do not change: `opening_handlers.py:108`, `home_theater.py:391`, `:431`, `audit_view.py:69`, `:98`, `:115`, `audit_trial.py:270`, `:392`, `audit_run.py:463`, `export_handlers.py:1685`, `:1877`.

**Z (zip limits)**
- `app/modules/session_manager.py:1078-1079` (defaults 500 MB / 2048 MB, D-0972, D-0973), `:1127` (`session_import_limits_from`), `:1168` (`check_zip_limits`, shared by the session and the bundle import), `export_size_warning` (D-1004), `app/src/bootloader.py:692` (`get_session_import_limits`), `config/deployment/templates/deployment_template.yaml:88` (`session_import:`).
- `app/modules/session_import.py` (`import_zip`): the one reader of the session zip and the export bundle; it calls `check_zip_limits` of `session_manager.py` for both (the bundle importer, which had no limit, was removed in ES-3).

**W1 (versions recorded)**
- `app/modules/session_register.py:224-258` `new_register`; `app/modules/session_manager.py:477-531` `ensure_register`.
- `app/modules/audit_log_use.py:22-25` (`APP_VERSION`, RAN: "unknown"); `pyproject.toml:7` (`dev`, `0.1.0`).
- `libs/utils/src/utils/engines.py:60-73` `engine_versions` (`dev`); `app/handlers/export_handlers.py:180-194` (git describe, `sw_versions`), `:2609` `_session_record`; `app/modules/engine_record.py:86-96`.

**W2 (the flat copy; HOME, the audit and the export run on it)**
- The flat writer: `app/modules/audit_places.py:243` `audit_recipe_of` (takes the resolved recipe `raw` and writes one file); the resolved recipe comes from `table_keys.load_data_analysis_recipe` (`dev` `table_keys.py:492`). The part that writes one file becomes the import of a template; the audit part becomes "copy of the flat recipe + steps" (D-0977), id `<id>_audit` instead of `<id>_audited` (`audit_places.py:245`).
- Replaced: `app/modules/recipe_snapshot.py` (`take`, `keep`, `read_kept`, `difference` over files, `:49-51`), `app/modules/recipe_run.py:40`, `:62-79` (`_UP`, `_write_tree`), `:134` (`clean_copies`, the folder of copies).
- The recipe hash of a session: today `data_analysis_recipe_fileset_hash(files, dirname)` over the file set (`dev` `table_keys.py:518`); a flat file is one file, so its hash differs from the template's file-set hash even when the content is equal. PROPOSED: the session and W6 compare the CONTENT hash of the resolved recipe (`canonical_hash(raw)`, `dev` `table_keys.py:434`), which is the same for the template and its flat copy.
- `app/src/server.py:96-105` `active_cfg`; `app/handlers/recipe_gate_handlers.py:132-154` `usable_config` (`:152` builds the disk path itself); `app/modules/orchestrator.py:218-245`.
- `app/handlers/home_theater.py:2127-2200` `_sync_session_provenance` (reads `active_cfg()` at `:2150` before the register at `:2177`: the order becomes import, then session, then run, then read).
- `app/modules/session_manager.py:477-531` `ensure_register` (an existing session follows the disk recipe today: `note_recipe` `:523`, new snapshot `:530`); `app/modules/session_register.py:319` `note_recipe`, `:332` `snapshot_record`.
- `app/handlers/session_handlers.py:700-705`, `:780-816`, `:848`, `:900` (Restore sets the run); `app/modules/recipe_run.py:147-160` (banner and export record); `app/handlers/export_handlers.py:203`; `app/handlers/opening_handlers.py:102`; `app/modules/session_import.py` (the import writes the session, ES-3).
- Old section 7.2 rule 10 of `.claude/rules/ui_implementation_contract.md` (now `.claude/design/export_specification.md`): the audit recipe of an export.

**W3 (the rename, D-0955)**
- `app/handlers/home_theater.py:2766`, `app/modules/recipe_start.py:19-20`, `app/modules/sidebar_registry.py:37`, the tests that assert these words, `app_features_scoping_guide.md` sections 2 to 4 (old section 11d).

**W4 (data into the session; the example-data file)**
- (W4a: the module is now `app/modules/session_data.py`; the lines below were read before W4a) `app/modules/data_store.py:101` `put`, `:227` `session_files_of_register`, `:244` `stored_data_problem`, `:314` `session_intake`; `app/modules/session_register.py:121-142` `describe_files` (records `original_name`, `date`, `size`, `sha256`, `source`, `stored`, `store_path`; NOT the origin kind "example / own / pipeline" and NOT the original path); `:270` `note_stored`.
- `app/modules/orchestrator.py:262` `set_session_files`, `:276-300` `locate_dataset_file`; `app/modules/session_manager.py:335-340` `files_now`.
- `app/src/bootloader.py:545` `data_status` and `app/modules/data_analysis_recipe_validator.py:510` `data_paths_of`, `:568` `check_data_analysis_recipe_data` (`dev`): the data check of a choice reads the imported files.
- New: the reader of the example-data file and the screen "Replace it or continue".

**W5 (the recipe holds no data path; no fallback; identity by hash)**
- Spec and checker: `.claude/design/recipe_format_spec.md:387`; `libs/utils/src/utils/recipe_check.py:449-463` (S05), `:1374-1381` (GP06); `libs/utils/src/utils/recipe_paths.py:1-40` (PA01 moved to the example-data file; PA02 removed, D-1225); `libs/utils/src/utils/config_loader.py:226`, `:235` (`dev`).
- Readers: `app/modules/orchestrator.py:273-289` (`_declared_path`, `file_place` and its `raw_data/<id>.tsv` fallback, D-0968; branch `:304-320`), `:353` (`dev`, the production branch); `libs/utils/src/utils/recipe_graph.py:265`, `:280-281` (D-0969); `libs/utils/src/utils/table_keys.py:294` (`dev`, "NOFILE", D-0970), `:140-146`.
- Writers of a path: `libs/test_lab/src/test_lab/bootstrapper.py:103-128`, `libs/utils/src/utils/recipe_factory.py:87`, `libs/viz_gallery/src/viz_gallery/example_recipe.py:94`, `:113`, `libs/test_lab/src/test_lab/scaffolder.py`, `assets/scripts/convert_gallery_examples.py` (from the data-manifest scout, `dev`). <!-- audit:allow-old-word -->
- Data: 12 top-level recipes with 31 `source.path` lines (`data_manifest_scout.md` section 3), plus the Gallery examples (`example_data.tsv`, GP06) and the test recipes of the libraries (not counted). <!-- audit:allow-old-word -->

**W6 (pipeline data handoff)**
- `app/src/bootloader.py:137` (`data_lookup`), `:374-379`; `testing/deployments/pipeline_test.yaml:19-28`; `libs/ingestion/src/ingestion/ingestor.py:19-32` `find_dataset_file` (`dev`).

**W7 (template changed)**
- `app/modules/recipe_run.py:43` `disk_hash_of` (becomes the content hash of the template now); a new HOME output; `session_manager.ensure_register` and the duplicate check `:504-511` (question 1).

**W8 (refuse another version)**
- `app/modules/session_manager.py:797-860` `import_session_zip` (format check `:853`), `:926` `_note_import`; `app/handlers/session_handlers.py:335`, `:362`, `:721` (`_restore_session`).

## 5. The slices, one after another

Never in parallel: they share `session_manager.py`, `session_register.py`, `orchestrator.py`, `home_theater.py` and the export. The slices W1 to W8 replace the W1 to W5 of the first two versions of this page (the numbers moved: the old W5 is now W4, the old W3 is W7, the old W4 is W8).

**Order (PROPOSED).**
1. Merge `task/session-d5` into `dev` (before the demo, D-0957).
2. The demo (Monday 2026-12-07, D-1046).
3. The `testing/` folder move (D-0801, D-0870 to D-0876), when no branch is open. RECORD CONTRADICTION (rule H, not resolved here): D-0895 moves its timing to "before the demo", `tasks.md:635` says it "waits for Eve". If not done before the demo, it goes here: it moves the recipe and data folders that W4 and W5 migrate.
4. **Z** zip limits (ZIP-LIMIT-RAISE): small and independent; first, because W4's tests import zips with data.
5. **W1** versions.
6. **W2** the flat copy and the run on it (RECIPE-FLAT-COPY folded in).
7. **W3** the rename "data analysis templates".
8. **W4a** SESSION-SANDBOX (DECIDED, D-1034, D-1024; **BUILT 2026-12-03 on branch `task/w4a-session-sandbox`**, what was built: `.claude/design/session_register.md` section 9n): the session folder layout, the store removed, the zip is the folder, format 10; earlier sessions are not converted and are deleted (D-1024). PROVISIONAL, D-1036: sessions made between W2 and W4 are deleted at the W4 merge; the Parquet cache is rebuilt on another machine. **W4b** the example-data file (D-1022) and all data imported (D-0966) (**BUILT 2026-12-03 on branch `task/w4b-example-data`**, `.claude/design/session_register.md` section 9o).
9. **W6** pipeline handoff (PIPELINE-DATA-HANDOFF; needs questions 4 and 6). It comes BEFORE W5 because W5 removes the `raw_data/<id>.tsv` lookup that `pipeline_test.yaml` (`data_lookup: by_dataset_id`, :21) relies on today: removing it first would break that deployment.
10. **W5** no data path in a recipe, no fallback, identity by hash (RECIPE-NO-DATA-PATH folded in).
11. **W7** template changed; **W8** refuse another version.
12a. **Build order decided by the owner (D-1034, PROVISIONAL build order):** W8, W7, W4a, W4b, W6, W5. It replaces the order above for these slices.
12. Items 26 to 28 (S7, the metadata update) after W4: S7 re-runs the steps on the session's recipe and data, which W2 and W4 change; S7 has no update part (D-0958).

### Z: zip import limits as deployment settings (D-0971 to D-0973) `[sonnet/low]`

- **What changes.** The defaults of `session_import.max_zip_mb` and `max_unpacked_mb` become 500 and 2048 (D-0972, D-0973); the template documents them. The bundle import (now `session_import.py`, one reader for bundle and session zip) uses the same two limits, read from the same deployment keys (BUILT: the existing `session_import` block is read for bundle zips too, so no key is renamed; the export warns above the zip limit, D-1004). Built on branch `task/zip-limits`.
- **Tests that must fail first.** A 2 MB session zip is accepted with the defaults (fails today: 1 MB); a bundle zip over the limit is refused with the plain line naming the deployment key (fails today: no limit); a deployment value overrides the default; the unpacked check still refuses a small zip that unpacks too large.
- **Risk.** Low. **Must not touch.** The member-name checks (D-0281).

### W1: record the app version, polars, plotnine and the git commit (D-0961) `[sonnet/medium]`

- **What changes.** The register records, when it is made, the app version read from `pyproject.toml`, the polars and plotnine versions (PROPOSED: also python and the libraries `engine_versions` lists) read from the installed packages, and the git commit ("not recorded" when there is no git: PROPOSED). The export writes the register's versions beside the running app's (it already writes the running ones). The refusal is W8.
- **Format number.** PROPOSED: optional field, number stays 8 (question 3).
- **Tests that must fail first.** The app version equals the `pyproject.toml` version when the root package is not installed (fails today: "unknown"); versions are read, never typed (monkeypatched); the export's `session` block holds both sets; the commit is written and never compared.
- **Risk.** Low. **Must not touch.** Table keys (versions are not in a table key, ADR-101); the audit log format.

### W2: the session's flat copy of the template, and every run on it (D-0954, D-0975, D-0977) `[opus/high]`

**BUILT 2026-12-03 on branch `task/flat-copy`** (what was built and what differs: `.claude/design/session_register.md` section 9l). Points it rests on, checked in the ledger: question 1 is answered by D-0999 as changed by D-1062 (one session per template content and main data; "Start a new session on the new template" is W7, not W2); question 2 by D-1006; question 3 by D-0978 (format 9, raised in W2); question 9 by D-1002 (the copy checked at every opening). Differs from the plan below: (1) the run file is kept as a derived file `recipe_copies/<hash>/<recipe id>.yaml` (ONE file, no includes, no `_up`): the app knows a recipe by its file name (ADR-092) and the data check reads the id from it, so the store file itself cannot be run; (2) a register of format 8 is refused (D-0978), never flattened (no conversion code, D-0962); (3) the session's recipe hash is the hash the loader gives the one-file copy (`recipe_copy.recipe_sha256_of`), the comparison with the template by content hash belongs to W7 (D-0979); (4) the audit recipe is checked equal to the flat copy plus the steps as a recipe dictionary (the YAML writer writes the whole dictionary, so "byte-equal plus the step lines" is not how it is written); (5) the session zip still carries no copy (D-0981 not built here; with W4).

- **What changes.** At the choice of a template: (1) the app resolves it once (`load_data_analysis_recipe`) and writes ONE flat recipe file with the writer the export uses today (`audit_places.audit_recipe_of`, its one-file part split out as the import function); (2) the structure and data checks run on that file (`copy_gate`, `data_status`); (3) when the data is usable, the session is found or made and the flat file is kept in the store by hash (D-0721) with the register's pointer; (4) the run is set (`set_recipe_run`) and only then is anything built. Nothing reads the template file again for that session. The S6 multi-file snapshot, the copy folders and `_up` go (D-0975); a session of format 8 that holds a multi-file snapshot is refused and deleted (D-0962) or, PROPOSED, its snapshot is flattened once when it reproduces the recorded hash (one function, no migration code beyond it: question 3). The audit recipe of the export becomes the flat copy plus the audit steps, id `<id>_audit` (D-0977), written without a second conversion. The banner says "This session runs on its copy of the template '<name>' (taken <date>)." (PROPOSED words).
- **Same content, same key.** The table keys are made from the resolved definition and the data (ADR-101), not from the files, so the flat copy gives the same table keys as the template (REASONED; test c). The recipe HASH of a file set differs (one file instead of many): PROPOSED, compare templates and copies by the content hash `canonical_hash(raw)` (section 4, W2).
- **Tests that must fail first.** (a) A session opened from a template that is then edited keeps the same rows and picture (fails today, `note_recipe`). (b) The flat copy, loaded, equals the resolved template (`raw` equal) and holds no `!include`. (c) The flat copy gives the same table keys as the template and rebuilds nothing. (d) The export's audit recipe is byte-equal to the flat copy plus the step lines, named `<id>_audit` (D-1311, 2026-12-13: it need not run alone; an import applies the steps again; old wording `.claude/outdated/design/session_workspace_test_d_2026-12-13.md`). (e) Every reader reads the copy (`test_recipe_file_authority.py` extended). (f) Two sessions on one recipe id with different copies: no mixing of rows (D-0771 hazard test). (g) A copy that fails its check runs nothing and says why. Edge: a template with an include above its folder (the flat file has none); a template removed from disk after the session was made (the session still runs).
- **Risk.** High: it changes what every view runs and the export's audit recipe. Browser tests of the opening, the audit and the export must run (D-0798).
- **Must not touch.** BLUEPRINT (D-0847, D-0848); the audit engine (already through the seam); stored-table naming (D-0771); the data store.

### W3: the rename "data analysis templates" (D-0955) `[haiku/low]`

- **What changes.** The left panel's title and the selector label say "Data analysis templates"; the prompt says "Choose a data analysis template"; the line "No data analysis recipe is chosen yet..." names the list by its new name (PROPOSED words). Docs in the same change. PROPOSED: HOME's left panel only; Gallery and BLUEPRINT keep their words until Eve says otherwise.
- **Tests that must fail first.** The tests that read these texts, updated first. **Risk.** Low (browser tests select by text). **Must not touch.** The input id `data_analysis_recipe_id` (PROPOSED: ids stay, only words change).

### W4: every data file into the session; the example-data file (D-0966, D-0967, D-0970) `[opus/high]` (split, DECIDED D-1034: W4a SESSION-SANDBOX, then W4b the example-data file, D-1022)

**W4b BUILT 2026-12-03 on branch `task/w4b-example-data`** (what was built and the PROVISIONAL readings: `.claude/design/session_register.md` section 9o): question 4 is answered by D-1022 (the YAML file `<template id>.data.yaml` next to the template, `recipe_id` and per table the path and an optional comment), question 5 by D-1000 (`source.type` stays), question 8 by D-1001 (always copied). A template with an example-data file is read in HOME only from the session (no fallback on its `source.path`, D-0968); before the first run HOME asks "Replace it" or "Continue" (the sentence of this page); "Continue" copies the listed files into the session folder with the upload's copy function; the register records the origin `example` and the original path per table. Built as PROVISIONAL (the builder's readings): the question is not asked when a session already exists on exactly these example files (the view reads its copies, a reopening as D-0723); a pipeline deployment (`by_dataset_id`) and a recipe imported from a bundle are not offered the example data (W6, W5); "Replace it" holds while the template stays chosen. The browser tests answer "Continue" through their page fixture; the demo walk answers by hand.

**W4a BUILT 2026-12-03 on branch `task/w4a-session-sandbox`** (what was built and the PROVISIONAL readings: `.claude/design/session_register.md` section 9n): a session folder holds its register, its saves, its copy of its template (`<template id>.yaml`, the record and the file that runs) and its own copy of every uploaded data file and metadata version (`data/<sha256><suffix>`); the register names each copy by a path relative to the folder (`copy_path`); the store `data_hashed/` and the run folder `recipe_copies/` are gone; deleting a session deletes its folder; the session zip is the folder and its import checks every copy; format 10. Before a session exists its copies wait in the view's intake folder (`session_intake/<view>/`, PROVISIONAL). W7's "Start a new session on the new template" keeps the old session and carries no data over (D-1061, D-1057). NOT in W4a: the example-data file and the import of a template's own data (W4b), the pipeline's data (W6): a table with no upload is still read at its usual place. The text below is the design of W4 as a whole (the store words in it are the plan of 2026-12-02).

- **What changes (mechanism PROPOSED).** A template may have a paired example-data file (name and format: question 4), found by the template's id. At the choice, the app shows which example data is paired (or "This template has no example data. Provide a file for each table."). Before the first run on example data: "This session uses example data from the template. It is not your own data. Replace it or continue." "Continue" IMPORTS each listed file into the store with the upload's function (`data_store.put`: content hash, same bytes kept once, D-0720); "Replace it" opens Data Import for the tables. Every import, example or own, is recorded per table in the register: original file name, original path (new field), hash, size, date, and the origin kind (example, own upload, pipeline; new field) (scientist's condition, PROPOSED). The per-session mapping (`set_session_files`) names the copies, so every reader finds them through `locate_dataset_file`'s first branch; no reader changes. Every table has a file (D-0970): a table without one waits and is named (D-0764); a header-only file is valid. The flat recipe copy is not touched by any of this (it has no paths once W5 lands; until then its `source.path` is not read for a session that has imported data).
- **Restore.** A Restore reads the session's copies; the D-0836 refusal (recipe's own data changed) disappears for a session made after W4. A copy deleted outside the app is refused, naming the file (`stored_data_problem`, D-0744).
- **Cost.** (DECIDED, D-1034: the same file used by several sessions is stored once per session, in each session folder; the zip is the folder (D-0981, D-1023). PROVISIONAL, D-1036: a file read by two tables of one session is copied once. Built in W4a.) All test data is 4.3 MB (RAN `du -sh assets/test_data`). Large pipeline data is doubled on disk (question 8); the growth warning of `task/session-d5` applies (`session_growth.py`; DECIDED: one warning only, a warning and no refusal, 10 GB for the whole app folder and 20 sessions, settable in the deployment file as `session_growth.folder_limit_gb` and `session_growth.sessions_limit`, D-0994, D-0997, D-1015, D-1172; built on branch `task/growth-limits`: one level, the new defaults, `session_growth.py` `GrowthLimits`, `growth_limits_from`).
- **Session zip.** Question 7 (item 22).
- **Tests that must fail first.** The example data is imported into the store at "Continue" and the user's file is byte-equal with the same modification time afterwards; the warning appears before the first run on example data and not after "Replace it"; editing the template's data file after the session was made changes no row and Restore is not refused (fails today, D-0836); the register records origin kind and original path per table; two sessions on the same bytes share one stored file; deleting one keeps the other's file (D-0931); a header-only file gives an empty table, not an error; a listed file that is missing is named and nothing is imported for that table.
- **Risk.** Medium to high: the open order shares code with W2; the screen is new. **Must not touch.** The user's files (D-0720); table keys (by data content, ADR-089); the Parquet tiers (D-0967 scope).

### W6: pipeline data handoff (D-0974, D-0976) `[opus/high]` (design first, then build)

**W6 BUILT 2026-12-03 on branch `task/w6-pipeline-handoff`** (what was built and the PROVISIONAL readings: `.claude/design/session_register.md` section 9p): question 6 is answered by D-1007 (option c: a deployment setting that an environment variable overrides; built as `pipeline_data` and `SPARMVET_PIPELINE_DATA`, PROVISIONAL names), question 4 by D-1022 (the same YAML file as the example data, read by the same reader). `testing/deployments/pipeline_test.yaml` names `testing/data/by_dataset_id/pipeline_data.yaml` and no longer uses `data_lookup: by_dataset_id`. Built as PROVISIONAL (the builder's readings): no "Replace it or continue" for a pipeline's data; the origin kind "pipeline" in the register and the export; all or none (a missing listed file, a table not listed, the file for another recipe: nothing is imported, every reason named); in such a deployment every template reads only from the session and no example data is offered; the paths of the file are relative to the project root (open: a pipeline outside the project); `pipeline_data` with `data_lookup: by_dataset_id` stops the app. The code of the lookup by table name stays for W5 (no shipped deployment uses it; its tests and `DataOrchestrator(data_lookup=...)` do). The design text below is the plan of 2026-12-02.

- **What changes (direction decided, details PROPOSED).** A pipeline writes the same kind of file as the example data (question 4), listing table and file; the app finds it at a location given at start, by a deployment setting or an environment variable (question 6), and imports what it lists into a session without user interaction (no "Replace it or continue" screen for a pipeline: PROPOSED, the origin kind "pipeline" is recorded). This replaces `data_lookup: by_dataset_id` (the `raw_data/<id>.tsv` lookup) for `pipeline_test.yaml` before W5 removes that lookup. The Galaxy interactive-tool study (D-0976) and may refine the location.
- **Tests that must fail first.** `pipeline_test` opens on data handed by the file, with no lookup by table name; a listed file that is missing is named and nothing is imported; the origin kind is "pipeline" in the register and the export.
- **Risk.** Medium (deployments). **Must not touch.** The example-data screen for users.

### W5: the recipe holds no data path; no fallback; identity by hash (D-0967 to D-0970) `[opus/high]`

**W5 BUILT 2026-12-04 on branch `task/w5-no-data-path`** (what was built and the PROVISIONAL readings: `.claude/design/session_register.md` section 9q). The design text below is the plan of 2026-12-02. Built from it: S05 refuses a path, `source.type` stays (D-1000), the paths of every shipped recipe moved into example-data files (`assets/scripts/move_data_paths.py`), the writers write none, the fallback and the lookup by table name are removed (D-0968), the same file is told by content (D-0969), there is no "NOFILE" key part (D-0970), the join-identity test (`app/tests/test_join_identity.py`). Not built: the bundle's data imported into the session folder (still PROPOSED; the folder of an import is read as before).

- **What changes.** The spec and the checker drop `source.path` (S05 refuses a path, with the plain line "a recipe names no data file; put it in the example-data file", PROPOSED words); `source.type` stays (question 5, PROPOSED). A migration script moves the 31 paths of the 12 recipes (and the Gallery examples, and the test recipes) into example-data files, and the five writers write example-data files instead of paths. `file_place`'s fallback to `raw_data/<table id>.tsv` goes (D-0968). `recipe_graph` decides that two schemas read the same file by the hash of their imported files, not by their paths (D-0969: PROPOSED, the graph takes the session's table-to-hash mapping; without it, two schema ids are never the same). The key part "NOFILE" goes (D-0970).
- **Join identity (scientist's condition, PROPOSED).** A test runs every shipped recipe before and after W5 and shows the same joins, the same tables marked as reading the same file, the same rows and the same table keys.
- **Tests that must fail first.** A recipe with a `source.path` is refused by S05 (fails today: required); a recipe without one passes; no reader falls back on `raw_data/<id>.tsv` (a file placed there is not read); two tables whose imported files have the same hash are the same, two with different hashes are not; the join-identity test above; no key contains "NOFILE".
- **Risk.** High: format change across every recipe, Gallery example and test recipe. **Must not touch.** The Parquet tiers (D-0967 scope); the bundle's own data (the old `import_data_dir` folder was removed, D-1053) unless the import is rewritten to the session folder in the same slice (PROPOSED: yes, a bundle's data is imported like an upload; the store is replaced by the session folder, D-1034).

### W7: the template changed: "Keep my copy" / "Start a new session on the new template" `[sonnet/high]`

- **What changes.** When the content hash of the template now differs from the session's copy, HOME shows one notice: the template's name, the day it changed, a short difference (PROPOSED: which top-level parts differ, read from the two resolved recipes), and the two buttons. "Keep my copy" is recorded in the register so it is not asked again until the template changes again (PROPOSED). "Start a new session on the new template" makes a new session (question 1) without the old audit steps. No update button (D-0958). A template that now fails its gate: the notice says so and offers only "Keep my copy".
- **Tests that must fail first.** The notice only when the content hashes differ; "Keep my copy" changes no row; "Start a new session" leaves the first register byte-equal; it comes back after a second edit.
- **Risk.** Medium (the duplicate check, question 1).

**BUILT 2026-12-03 on branch `task/w7-template-notice`** (what was built: `.claude/design/session_register.md` section 9m). Rests on D-0954, D-0958, D-0979, D-0999 (as changed by D-1062: a session is template content plus main data), D-1028 (as changed by D-1061: "Start a new session" first asks, and the old session is kept; D-1060: the notice is answered before the changed template is used; question 1 is answered by D-1061 and D-1062). Since 2026-12-06 choosing a template lists its sessions and loads nothing (D-1057, D-1058; `.claude/design/session_register.md` section 9r). The three points the design marked PROPOSED are built as PROVISIONAL: the short difference is the list of top-level parts that differ; "Keep my copy" is an event in the register (`template_kept`), not shown again until the template changes again; the day is the modification time of the template's files. Template versioning (D-1029) is not built.

### W8: refuse a session of another app or engine version (D-0956, D-0961) `[sonnet/medium]`

- **What changes.** At import, before anything is written (beside the format check, `session_manager.py:853`), and when a local session is reopened or restored (REASONED reading of D-0961, which refuses "a session"): another app, polars or plotnine version is refused with one plain line naming both sides; a register without versions (before W1) is refused too (PROPOSED); the refused session shows Delete (D-0962). The commit is never compared.
- **Tests that must fail first.** Same versions: accepted; one differs: refused, nothing written (folders byte-equal before and after); a different commit with equal versions: accepted; a local session under polars X opened under polars Y: refused, Delete offered.
- **Risk.** Low in code; every engine upgrade makes earlier sessions unusable (decided, said so nobody is surprised).

## 6. Questions for Eve (checked against the ledger at `a08be7aa`, up to D-0977)

**Answered since the earlier versions, and dropped:** recording the versions and what the app version is (D-0961); a local session after an upgrade (D-0961, D-0962: refused and deleted; the local reading is REASONED); a session without its recipe copy (D-0960, D-0962); the audit recipe derived or a second file (D-0977: a copy of the flat recipe plus the steps); the data paths inside the session's recipe copy (D-0967: a recipe holds no data path, so there is nothing to rewrite, and D-0975: the copy is flat); the zip import limits (D-0971 to D-0973).

1. **ANSWERED 2026-12-06, no longer open:** D-1062 (a session is template content plus main data) and D-1061 (the old session is kept and can be reopened). Dropped from the open questions.
2. **Other main data (D-0713) starts "from the original recipe": which one?** Options: a. the template as it is now; b. the copy of the session the user leaves. **Recommendation a**, the plain reading of D-0713 and D-0954.
3. **The session format number, and the S6 sessions.** W1, W2 and W4 change what a session holds (versions, a flat copy instead of a file set, imported data). Options: a. stay at 8; a session made before (multi-file snapshot, no versions, data not imported) is refused and deleted (D-0962) unless its files still reproduce the recorded hashes, then it is converted once (flattened, data imported); b. raise to 9 and refuse every earlier session (D-0312), deleted by the user (D-0962). **Recommendation b now**: with D-0962 the user deletes refused sessions anyway, and b needs no conversion code at all ("not over-complicate", D-0962). This reverses the recommendation of the earlier versions (a), because W2 and W4 change the content of a session, not only add fields.
4. **The example-data file: name, format and place (D-0967, D-0976).** Options: a. a YAML file `<recipe id>.data.yaml` next to the template, holding `recipe_id`, and per table the file path (relative to the project root or the deployment's data place), and optionally a comment of origin; b. a two-column TSV (table, file). **Recommendation a**: it carries the recipe id for the pairing (the scientist's condition: paired by id, shown at choice), it is the same file a pipeline writes (D-0976), and the path rules PA01/PA02 move to it.
5. **Does `source.type` stay in the recipe (D-0967)?** Options: a. it stays (`local_tsv`, `local_parquet`): the recipe says how a table is read; b. the type comes from the file extension. **Recommendation a** (coordinator, scientist, architect): the reader is chosen by the method, not guessed from a name; a wrong extension is refused, not silently read another way.
6. **The pipeline location (D-0976).** Options: a. a deployment setting only; b. an environment variable only; c. a deployment setting that an environment variable can override for one run (as `SPARMVET_DATA_ANALYSIS_RECIPE` does for the default recipe). **Recommendation c**: one pattern the app already uses; Galaxy can set the variable per run.
7. **Item 22: does the data travel in a session zip (D-0966 leaves it open)?** Options: a. nothing travels; b. the recipe copy travels, the data does not; c. b plus a tick "include my data files", off by default, with a size warning. **Recommendation c**: the recipe copy must travel or an imported session cannot run (D-0960); the data may come from colleagues and may not be public, so it travels only by an explicit tick, said plainly ("check that you may share them"); without the tick the receiver imports the same files, checked by hash. The new limits (500 MB, 2 GB) allow it.
8. **Large data (W4, W6).** Every file is copied, so a pipeline deployment with large result files keeps a second copy of each. Options: a. copy always, the growth warning tells (one warning, 10 GB total or 20 sessions, D-0994, D-0997, D-1015); b. ask before copying a file above a size the deployment sets. **Recommendation a** for now (simple, nothing silent); b can come with the deployment study (D-0875, D-0964).
9. **The gate on a copy (ADR-107).** Options: a. the flat copy is checked at every open, cached by size and date (as S6b); b. once, when it is made. **Recommendation a**: a new app version may refuse an old copy, and the user must see it.
10. **Deleting the only copy of a template version or data file (D-0722, D-0931).** Options: a. as decided, the delete confirmation names them and says when one is the only copy; b. keep them apart from sessions. **Recommendation a** (PROPOSED words: "This is the only copy of the template '<name>' as it was on <date>." and "This is the only copy of <file> (<date>, <size>); your own file, if you still have it, is not touched.").

**Not asked (answered by the ledger):** which recipe BLUEPRINT edits (templates or its own drafts, never a session's copy: D-0847, D-0848, D-0954; CONFIRM only); what the export hashes (the session's flat copy and the imported data: D-0954, D-0966, D-0977; PROPOSED detail: the export also writes the template's content hash now and whether it differs); an update act (deferred, D-0958); running a recipe on another engine (not possible, D-0963).
