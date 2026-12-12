# Deployment and app features

Status: consolidated 2026-12-12 (task CONSOL-APP-FEATURES; ledger D-1255 to D-1262). This is the ONE page of the configuration of the app: the deployment (where and how it runs), the app features (what the user may do), the startup checks, the sidebars, the gating of optional parts and what the release builds decide. The file keeps its old name `app_features_scoping_guide.md` (D-0605: the existing file of a topic is rewritten in place; this was the one whose scope was widest). Where it differs from an older text, this page wins (D-1259).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where I have file:line evidence from `dev` at 6e3dfa07. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code, a shipped file or a text is not what is decided. A question that no ledger line answers is under "Open for Eve" with its sources side by side (D-1262). The agent rules that keep the flag matrix and the sidebars honest stay in `.claude/rules/rules_app_features_flags.md` (not edited here: the rules split is task CONSOL-RULES-SPLIT).

## Not in this page

| Topic | Where it is |
|---|---|
| What HOME shows for each flag | `.claude/design/spaces/HOME.md` section 22 |
| The recipe gate of HOME (structure at start, data when chosen, a wrong file) | `HOME.md` section 3 (ADR-107); here only the pointer in section 5 |
| Sessions, the register, the copy of the template, `pipeline_data` reading in HOME | `.claude/design/session_register.md` |
| The export bundle and its provenance | `.claude/design/export_specification.md` |
| The plot palettes of a deployment (`config/palettes.yaml`, ADR-081) | `.claude/design/plot_config_cascade.md` |
| The Claude helper of BLUEPRINT (adapters, chat, instructions: ADR-076) and BLUEPRINT sessions | BLUEPRINT design (not yet consolidated); only its gating is here (section 7) |
| TEST_LAB tools | `.claude/rules/rules_test_lab.md`, `.claude/design/spaces/TEST_LAB.md`; only its gating is here (section 7) |
| How to install, start, build and publish a release, the container commands, the register of dependencies | the user book: `docs/deployment/*.qmd`, `docs/reference/environment_variables.qmd` (they stay); only the design statements are in section 9 |

## 1. What the configuration is for

- **A configuration file switches things on or off for the user; it never changes what the app does with the data** (the old guide's principle, ADR-070: ask "what must the user be able to do?" first, then pick the functions, then check the dependencies, then name the set). Named app features files are reusable starting points; a deployer may compose their own within the cascade rules (section 4).
- **The configuration is checked at start and a contradiction stops the app with a plain message** (ADR-077, ADR-078; D-0018; section 5). A flag is never rewritten silently where the new rules apply.
- **Nothing is chosen for the user by the app on the data side**: a recipe names no data file, the user or the pipeline provides the files (D-0967, D-0968; section 2.5).
- **A part that is not enabled does not exist**: its modules are not created and its screen elements are not mounted (ADR-071; section 6).
- **Security has two layers** (Eve, 2026-11-15, ADR-071 note; D-0064, D-0273): in the app, nobody may misuse it to run anything but data science (no code is executed from recipe text, with the formula allow-list as built); in the deployment, who may deposit recipes is gated.

## 2. Three kinds of configuration, and the deployment file

### 2.1 The three names (D-0006; ADR-091)

| What it answers | Name | Launch variable | Folder (file = `<name>.yaml`) |
|---|---|---|---|
| Where and how it runs: folders, how data arrives, the operator's defaults | **deployment** | `SPARMVET_DEPLOYMENT` | `config/deployment/` (templates, `connect/`), the development fallback `testing/deployments/local.yaml` (D-0870) |
| What the user may do | **app features** (a named set of **feature flags**) | `SPARMVET_APP_FEATURES` | `config/app_features/` (eight files; the release adds one, section 8) |
| The data-to-plots definition | **data analysis recipe** | `SPARMVET_DATA_ANALYSIS_RECIPE` | the recipes folder of the deployment |

"Persona", "profile" and "manifest" are retired; an old name is refused with the new name (`app/modules/renamed_keys.py:10-99`, one table per kind of key), never accepted as an alias. A bare launch value is a file of that concept's folder; a value with `/` or ending `.yaml` is a path (ADR-091 point 2). A deployment has no name key and an app features file has no `name` key (D-0479, D-0481): the id is the file name, hyphens and underscores both allowed; the name the user sees is `ui_label` (D-0480; D-0497: the export writes both).

### 2.2 Where each setting lives, and the order (D-0006, ADR-091 point 3; built)

| Choice | Order, first match wins |
|---|---|
| Deployment file | `SPARMVET_DEPLOYMENT` (a missing file is a hard error), then `~/.sparmvet/deployment.yaml`, then `/etc/sparmvet/deployment.yaml`, then `testing/deployments/local.yaml` (`bootloader.py:362-430`; the level used is printed at start) |
| App features | the argument of the Bootloader (tests only), then `SPARMVET_APP_FEATURES`, then `default_app_features` of the deployment, otherwise a fatal startup error (`bootloader.py:217-233`) |
| Data analysis recipe | `SPARMVET_DATA_ANALYSIS_RECIPE`, then `default_data_analysis_recipe`, then the selector when the app features show it, then the empty state; with the selector hidden and nothing named the app stops and names both places (`bootloader.py:791-866`; HOME.md section 3) |

The value of `SPARMVET_APP_FEATURES` (and `default_app_features`) is a bare name (a file of `config/app_features/`) or a path, absolute or relative; a custom file may live anywhere and its `ui_label` is its name for people (`docs/reference/environment_variables.qmd:75-118`; ADR-054 amendment 7). A Galaxy wrapper may set `SPARMVET_DEPLOYMENT` and `SPARMVET_APP_FEATURES` per pipeline. A launch variable overrides the file default for that one choice only, so the three choices stay independent. An app features file names no recipe (`fixed_manifest` left it, ADR-091). The app features and the deployment answer different questions: what can this user do (app features) versus which data and where (deployment). The one jointly controlled thing is data ingestion: the deployment can lock a flag with `app_features_override:` (below).

### 2.3 The keys of a deployment file (what is built)

| Key | Meaning | State |
|---|---|---|
| `deployment_type` | `filesystem`, `galaxy` or `irida` (the connector, `libs/connector`) | built (`bootloader.py:155`) |
| `default_app_features` | the app features file; required unless a launch variable names it | built (`bootloader.py:149, 217-233`) |
| `default_data_analysis_recipe` | the recipe that opens first (file name without `.yaml`); with the selector hidden it must be named | built (`bootloader.py:148, 791-866`) |
| `listed_data_analysis_recipes` | narrows what HOME offers (D-0872; PROVISIONAL name); an unknown name stops the app; a default must be listed | built (`bootloader.py:549`) |
| `project_root` | base for relative `locations` (ADR-048) | built (`bootloader.py:146`) |
| `locations` | exactly three keys: `data_analysis_recipes` (must be writable, an uploaded recipe is kept there, D-1098), `user_data` (everything the app stores), `gallery` (read-only, optional) | built; `raw_data` removed and refused (D-1055, D-1102), `cache` removed (D-0731), `curated_data`, `user_sessions`, `manifests` refused (`renamed_keys.py:40-52`) |
| `locked_locations` | a list of folder names a launch variable may not change | built (`docs/reference/environment_variables.qmd:188-197`, `location_overrides.py`; D-1118) |
| `app_features_override` | an operator lock: flags set whatever the app features file says (generalises the one-off `data_ingestion_enabled`, ADR-091 review) | built (`bootloader.py:516`) |
| `branding` | `contact`, `theme_css`, `banner{logo_url, ui_label, description}`, `show_recipe_name` (default true), `tab_icon` | built (`bootloader.py:133, 1096-1111, 788`; D-0411, D-0474, D-1113) |
| `session_import` | `max_zip_mb` (default 500), `max_unpacked_mb` (default 2048); a wrong value stops the app | built (`bootloader.py:776`; D-0283 replaced in its values by D-0972, D-0973) |
| `session_growth` | `folder_limit_gb` (default 10), `sessions_limit` (default 20); one warning, never a refusal; the old four names are refused | built (`bootloader.py:781`; D-0994, D-0997, D-1172; the key names are provisional) |
| `pipeline_data` | the file a pipeline writes to hand its data; `SPARMVET_PIPELINE_DATA` overrides it for one run | built (`bootloader.py:150-154`; D-0974, D-0976, D-1007; PROVISIONAL name) |
| `irida` | `base_url`, `data_analysis_recipe_id`, `auth`, `local_cache`; required for `irida` | the keys are read; the fetch is not built (section 9) |
| `users`, `backends` | `users: one` or `many` (missing means `many`); the allowed helper backends (D-1157) | not found in `app/` or `libs/` by a text search (Built differs 9) |
| `runtime.python_interpreter` | the interpreter path | still in the shipped files and read by `get_python_path()`, which has no caller; D-0263 removes it (Built differs 1) |

**What does not belong in a deployment:** tokens and passwords (they are environment variables only, `SPARMVET_IRIDA_TOKEN`), feature flags (the app features file), recipe logic, user preferences (deferred: `user_data/user-preferences.yaml`, not built). Old keys are refused with the new name: `default_manifest`, `default_persona`, `deployment_name`, `prefer_discovery` (now `pipeline_data`), `data_lookup`, `raw_data`, `SPARMVET_CONNECTOR`, `SPARMVET_PROFILE`, `SPARMVET_PERSONA` (`renamed_keys.py:10-70`).

### 2.4 Folders, variables and paths

- **Three settable folders** and the address and port: `SPARMVET_USER_DATA`, `SPARMVET_RECIPES_DIR`, `SPARMVET_GALLERY_DIR`, `SPARMVET_HOST`, `SPARMVET_PORT` (D-1096, D-1101). The order is: a start option (`--host`, `--port`), then the variable, then the settings file (D-1118); an empty variable counts as not set; a deployment may lock any of the three folders and a locked folder's variable is refused with a plain sentence (D-1118; built, `utils/location_overrides.py`). The start text prints where each value came from.
- **Paths accept `~` and `${VAR}`** (ADR-091 point 4); a reference left unset stops the app naming the variable (`utils/path_expansion.py`). This gives each person their own folders from one deployment file; it does not give each web user of a shared server a folder of their own.
- **Absolute paths** (D-1225, the table in `.claude/rules/workspace_standard.md`): code, recipes and documents hold no machine path; a deployment file may (`locations` as given, `project_root`); the example-data file and the pipeline-data file may too. `docs/workflows/connector.qmd:117` says an absolute path in `locations` is forbidden: that line is older (Built differs 4).
- **The app builds ONE folder in `user_data`, `SPARMVET-VIZ_APP`** (`app/modules/app_root.py`): `sessions/`, `exports/` (every export is also written there, D-1095, D-1100: no separate exports setting), `logs/` (audit logs and id logs always here, no `locations.logs`: D-0894, which replaces D-0685), `tables/`, `blueprint/sessions/` (D-1144). The tables are safe to delete (rebuilt); sessions are written only by the app and move only by export and import (user book). The recipes folder must be writable and the app stops at start when it is not (D-1098, with its words PROVISIONAL).
- **Names and the Windows path budget** (D-1115, D-1117, D-1120, D-1126, D-1165): the structure check refuses a recipe whose stored names, with room for the audit suffix, exceed the budget; guidelines for names made elsewhere are decided, not checked as built (`rules_data_analysis_recipe_structure.md` section 11a).

### 2.5 How data reaches the app (D-0439, D-0967, D-0968, D-1007; built except the upload place)

How data reaches the app is basically defined by the deployment (D-0439). The three cases that exist: (1) the user uploads files into a session (Data Import, flags); (2) a template's example-data file lists files (`<template id>.data.yaml`, D-1022); (3) a pipeline writes its own listing and the deployment names it (`pipeline_data`, W6: all or none, no question, origin recorded; reading in HOME: `session_register.md`). A recipe names no data file (D-0967) and nothing is found by a table name (D-0968). **Decided and not built:** a place declared by the deployment that receives the browser upload, with the browser upload OFF unless the deployment declares it (D-0439, D-0440); the write test at start with its off switch (D-0440, D-0441). The demo deployment file lists both under "NOT BUILT" (`testing/deployments/202612_demo_deployment.yaml:14-19`).

## 3. The app features files

### 3.1 The flags and their groups (built; `rules_app_features_flags.md` stays the rule file)

| Group | Flags | Rule |
|---|---|---|
| A, viewing | `export_enabled` | independent of interactivity: even a read-only set can export |
| B, interaction | `interactivity_enabled` (master), `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled` | with the master off, the three children are silently set off with a printed warning (soft); the audit needs comparison, sessions and export, and comparison needs the audit: fatal (D-0018) |
| C, ingestion | `import_helper_enabled` (master of `data_ingestion_enabled`), `metadata_ingestion_enabled` (semi-independent) | `import_helper_enabled: false` sets `data_ingestion_enabled` off with a warning (soft); `app_features_override: {data_ingestion_enabled: false}` is an absolute lock and does not touch the metadata upload |
| D, user spaces and developer | `gallery_enabled` (independent), `test_lab_enabled`, `blueprint_enabled` (one flag for the Blueprint tab, panels and handlers: D-0007, ADR-092), `data_analysis_recipe_edit_enabled`, `blueprint_agent_enabled` | the last two require `blueprint_enabled`: fatal, never rewritten (ADR-077) |
| other keys | `show_app_features_badge` (default true), `data_analysis_recipe_selector.visible` (mirrored as `data_analysis_recipe_selector_visible`), `testing_mode`, `automation.ghost_save.enabled`, the `blueprint_agent:` block (`backend`: `claude_cli`, `claude_api`, `disabled`; only `claude_cli` runs), `ui_label`, `workspaces` (section 4) | `ghost_save` has no cascade; `ghost_save.frequency_minutes` was deleted (it was never built); a pipeline set is always production mode (`testing_mode` false) |

The validator knows 13 flags (`app/modules/app_features_validator.py:15`); the soft cascades are in `bootloader._load_app_features_config` (`bootloader.py:937-1055`; `show_app_features_badge` default `bootloader.py:1087`); the fatal rules are Rule 6 (D-0018, `app_features_validator.py:93`) and Rule 7 (ADR-077, `:155`). Why soft stays for B and C and fatal for D and the audit: the older templates carried inherited inconsistencies; new cascades are fatal. A future audit that finds none may promote B and C (ADR-077; not decided).

**No code compares an app features name** (ADR-053): `bootloader.is_enabled(flag)` is the only flag check; a behaviour that needs gating without a flag gets a flag in every file, never a name check. The names `tier_toggle_*`, `passive_filter_enabled`, `audit_report_enabled`, `default_tier`, `ui_title`, `ui_subtitle`, `sidebar_deployment` and `show_navigation` of the old guide are not keys of any shipped file (a text search of `config/app_features/` finds none); `ui_title` is refused with a message (`renamed_keys.py:67`). Navigation is built by the user spaces whose flag is on.

### 3.2 The matrix as shipped (computed from `config/app_features/*.yaml` on 2026-12-12)

`Y` on, `-` off. Columns: static = `pipeline-static`, simple = `pipeline-exploration-simple`, adv = `pipeline-exploration-advanced`, stand = `standalone`, dev = `developer`, qa, demo = `demo-vetinst`, web = `web-demo`.

| Flag | static | simple | adv | stand | dev | qa | demo | web |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `interactivity_enabled` | - | Y | Y | Y | Y | Y | - | Y |
| `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled` | - | - | Y | Y | Y | Y | - | - |
| `export_enabled` | Y | Y | Y | Y | Y | Y | - | - |
| `metadata_ingestion_enabled` | - | - | Y | Y | Y | Y | - | - |
| `import_helper_enabled`, `data_ingestion_enabled` | - | - | - | Y | Y | Y | - | - |
| `gallery_enabled` | - | - | - | Y | Y | Y | - | - |
| `blueprint_enabled` | - | - | - | Y | Y | Y | - | - |
| `test_lab_enabled` | - | - | - | - | Y | Y | - | - |
| `data_analysis_recipe_edit_enabled`, `blueprint_agent_enabled` | - | - | - | - | Y | Y | - | - |
| `show_app_features_badge` | Y | Y | Y | Y | Y | Y | - | - |
| `data_analysis_recipe_selector.visible`, `testing_mode` | - | - | Y | Y | Y | Y | - | - |
| `ghost_save.enabled` | - | - | Y | Y | Y | - | - | - |

`qa` is `developer` with `ghost_save` off for deterministic browser runs (and `blueprint_agent.backend: disabled`, `developer` has `claude_cli`). A test on `qa` therefore does not cover ghost save (D-0303 asks that a test run says which flags it needs and checks them). The matrix of `rules_app_features_flags.md` equals this table (`app/tests/test_flag_matrix_doc.py`); the matrix of `rules_ui_dashboard.md` section 3 equals it for six files and omits `demo-vetinst` and `web-demo`; its column "Export Graph" is a feature that was removed (D-0292). The intended use of the shipped sets (`ui_app_features.qmd`, user book): `pipeline-static` a fixed pipeline page; `pipeline-exploration-simple` exploration, no audit; `pipeline-exploration-advanced` exploration and audit, no Test Lab, Blueprint or Gallery; `standalone` a researcher's own data (has Blueprint and Gallery, no Test Lab); `developer` everything; `demo-vetinst` and `web-demo` read-only and minimal demonstrations; `qa` automation.

### 3.3 The targets Eve gave for the sets (2026-11-12; not a ledger line)

`home_audit_reading_guide.md` section 0c records her targets: `pipeline-static` unchanged; `pipeline-exploration-simple` renamed `pipeline-simple-exploration` (audit and compare off); `pipeline-exploration-advanced` exploration and audit, no Test Lab, Blueprint or Gallery; `developer` everything; `demo-vetinst` renamed `web-demo-vetinst`; `web-demo` renamed once it is decided whether it is static or exploration only; `standalone` and `qa` are test sets, replaceable. They wait for the configuration review (D-0303; task `CONFIG-REVIEW-1`). Today the files have the old names and `pipeline-exploration-advanced` meets the target (Built differs 8).

## 4. Sidebars: the slot registry (ADR-073; built)

- **Two layers.** The slot list of the app features file (`workspaces.<ws>.<side>_sidebar.{visible, panels}`) says which panels appear and in what order; each panel type has a gate flag, and a panel whose flag is off is skipped silently. The two layers are independent.
- **Per workspace** (`home`, `blueprint`, `gallery`, `test_lab`, each left and right), shared fragments by `!include` from `config/ui/sidebars/` (eight files: `home_standard_left/right`, `blueprint_standard_left/right`, `gallery_focus_left/right`, `testlab_standard_left/right`). `visible: false` removes the sidebar from the DOM; with `visible` unset and every panel skipped it is treated as hidden; `visible: true` with no panel gives an empty container. `get_sidebar_config` defaults: left visible, right not (`bootloader.py:1117`). Right panel of HOME exists for `developer`, `pipeline-exploration-advanced`, `qa` and `standalone`; the other four set it `visible: false`.
- **Every workspace goes through the registry**, both sides (D-0011; the Gallery's and Blueprint's own left blocks are "freestanding" panel types). Alerts (`notification_log`) sit in the left panel of every workspace.
- **The panel types and their gate flags** are in `app/modules/sidebar_registry.py:22` (`PANEL_REGISTRY`; `is_panel_active` asks `bootloader.is_enabled(gate_flag)`): HOME: `data_analysis_recipe_info`, `deployment_info`, `data_analysis_recipe_choice` (`data_analysis_recipe_selector_visible`), `filters` (`interactivity_enabled`), `data_import` (`metadata_ingestion_enabled`), `export`, `session_management`, `processing_issues`, `audit_stack` (`t3_sandbox_enabled`); GALLERY: `gallery_info`, `gallery_main`, `gallery_right_info`; BLUEPRINT: `blueprint_main`, `blueprint_surgeon`, `blueprint_action_help`, `blueprint_plot_defaults`, `blueprint_branch_node`, `blueprint_agent_chat`; TEST_LAB: `test_lab_info`, `test_lab_right_info`; and the entry `test_lab`, which no slot list uses. A panel of HOME's left list reads by flag, not by name.
- **Validation at start** (`SidebarValidator`, `scripts/validate_app_features_config.py --all --strict` for CI): a wrong shape or a renamed panel type is an error that stops the app; **an unknown panel type is only a printed warning** (`sidebar_validator.py:167`), although ADR-073 rule 6 says error (Built differs 3). `_WORKSPACE_GATE_FLAGS` (`sidebar_validator.py:24`) is defined and read by nothing (text search).
- **Branding belongs to the deployment** (ADR-091 gap 3, built): the base `config/ui/theme.css` always loads, a `branding.theme_css` is layered over it holding only differences.

## 5. Start: what is checked and what the message must say

- **Order** (ADR-054, names updated by ADR-091; built): the deployment file is resolved and printed with its level; the connector lifecycle runs (`get_connector`, `fetch_data()` which is a no-op for the filesystem, then `resolve_paths()` whose output is the only source of `get_location`; cached per deployment path so it runs once per process); the app features file is resolved, loaded and its cascades applied, and the resolved path printed; the BLUEPRINT folder is checked against HOME's recipe folder (section 7); the app folder is built; the structure of every recipe is checked once (the gate, HOME.md section 3, ADR-107; `Bootloader._apply_gate`, `bootloader.py:600`). `bootloader.is_enabled`, `get_location`, `get_sidebar_config`, `get_session_import_limits`, `get_session_growth_limits` are the stable surface; a flag read through `bootloader.app_features` is a read-only label, never a branch.
- **Caches** are class-level and keyed by path; there is no invalidation (a changed file needs a restart for the files read at start; HOME's recipe recheck is explicit).
- **A configuration contradiction halts with a message that lets the person closest to the fix act** (ADR-077, ADR-078): the structured `DeploymentError` has five fields: what broke, where, why, how to fix, who (plus a reference and related items), and `exit_if_errors` prints them as one block (`app/modules/deployment_error.py`; Phase B built for the validators; Phase C, the sweep of every startup error, is a task list `DIAG-*` that I could not find in `tasks.md`, so its state is not checked). A message names the key or the variable, never only a Python traceback.
- **The checks of the files at start:** a renamed or removed key (name and replacement), an unset `${VAR}`, a locked folder's variable, a bad limit value, `listed_data_analysis_recipes` problems, a default recipe not found or not listed, an app features file with a contradiction (Rules 3 to 7), a sidebar shape problem, the BLUEPRINT folder inside HOME's recipe folder (fatal, D-1144; `bootloader.py:192`), the recipes folder not writable, a name too long for the Windows budget (structure check). Decided and not found in code: the write test at start (D-0440, D-0441); allowed-key lists for the deployment and app features files that refuse any unknown key (D-0412: only retired names are refused, `renamed_keys.py`) (Built differs 5, 6).

## 6. Positive inclusion and air-gap (ADR-071; CLAUDE.md section 8 keeps the short form)

- **Rule 1, no CDN anywhere:** every frontend asset is vendored under `app/src/www/vendor/` with its version, source and licence recorded in `VENDOR_MANIFEST.md` (built; the register of the release: `docs/deployment/dependencies.qmd`).
- **Rule 2, positive inclusion:** `server.py` creates and registers a module only when its flag is on: the Blueprint and Test Lab studios, `define_blueprint_server`, `define_gallery_server`, `define_audit_server` and the Test Lab handlers are all inside `if bootloader.is_enabled(...)` (`app/src/server.py:126-127, 200-210, 277, 294, 310`). `WrangleStudio` exists when `blueprint_enabled` or `t3_sandbox_enabled` is on (ADR-092).
- **Rule 3, one command installs the libraries** (`scripts/install_libs.sh`, built); a missing library fails at import, not silently later.
- **Rule 4, the vendor manifest is updated with every asset.**
- **Rule 5, no cross-panel reference:** a UI element that reads an output of module X lives inside X's own gated panel, so a disabled module never leaves a dangling output.

## 7. Gating of optional parts

- **The Claude helper of BLUEPRINT** (D-1143, D-1146, D-1151, D-1152, D-1157; DECIDED 2026-12-10; whether each is built is not checked): the deployment and its app features decide whether the helper exists at all and which backends, API or CLI, are allowed; off at that level, nothing of it is created (ADR-071, ADR-076); inside a deployment that allows it the user's own on/off and the API/CLI toggle apply; off at either level never affects building recipes through the screens. A deployment declares `users: one` or `users: many` (missing counts as `many`); the allowed backends are listed in `backends`; the `keyring` package for the user's key is offered only on one-user deployments and declared in the app's requirements; a study of multi-user deployments starts when there is capacity (D-1157, D-1151). The helper's instruction texts are `config/ui/agents/*.md`.
- **TEST_LAB** (D-1158, D-1185): one switch `test_lab_enabled` covers all its tools; on in the release for scientists and developers; off in `web-demo` and in the pipeline sets; a deployment may decide not to offer it.
- **BLUEPRINT and the deployments** (D-0942, D-1166): D-0942 says only the developer deployment loads BLUEPRINT (reading PROVISIONAL, no change to the deployment files for now); D-1166 (2026-12-10) says a first version of BLUEPRINT and TEST_LAB goes into the app now, replacing in part the earlier deferrals (D-1098, D-0896, D-1104, D-1133). How BLUEPRINT and TEST_LAB are configured per deployment and in the release after D-1166 is not in a ledger line (Open for Eve 2; Built differs 7).
- **BLUEPRINT's folder and HOME's** (D-1144): BLUEPRINT sessions live in `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; the BLUEPRINT folder is never inside the folder HOME reads recipes from and the app refuses to start when it is (built: `bootloader.py:192`, `app_root.blueprint_folder_inside_home`; the test of every shipped deployment checks only the pure function, task `BP-S12C-DEPLOY-TEST`).

## 8. The sets and files that ship

- **Eight app features files** in `config/app_features/` (section 3.2) and **a ninth for the release**, `release/app_features_release.yaml`, installed by the build as `config/app_features/release.yaml` (`release/profile.toml:153-154`): the demo configuration, with `blueprint_enabled`, the edit flag, the agent flag and `test_lab_enabled` all false (`release/app_features_release.yaml:10-13`) and the Blueprint and Test Lab sidebars left out of the zip (`release/profile.toml:25`). This is the state before D-1158 and D-1166 (Built differs 7).
- **Deployment files:** `config/deployment/templates/deployment_template.yaml` (the schema template), `config/deployment/connect/connect_template.yaml` (Posit Connect), `config/deployment/README.md`; the development and test files `testing/deployments/*.yaml` (`local`, `retest`, `web-demo`, `demo-vetinst`, `demo-vetinst-figshare`, `pipeline_test`, `cgmlst_full_default`, `202612_demo_deployment`); the release settings `release/sparmvet_settings.yaml` and `release/container_settings.yaml`.
- **Testing layout** (D-0801, D-0870 to D-0874, D-0875): one set of recipes, data and deployments in `testing/`; a production image does not ship `testing/` (the recommendation on leaving it out waits, D-0875); test-only recipes are hidden from HOME by `listed_data_analysis_recipes` for now (D-0872).
- **The demo deployment** (`202612_demo_deployment.yaml`, D-0884): HOME and GALLERY only; its `app_features_override` locks Blueprint, the edit and agent flags and Test Lab off (`:31-37`); this stays a statement of the demo and is older than D-1166.

## 9. Where it runs, and what the release builds decide

| Context | Design statement | State |
|---|---|---|
| Local machine | the development fallback needs no setup; `~/.sparmvet/deployment.yaml` for a scientist; the portable release for testers | built |
| Galaxy | an interactive tool on its own sub-address (D-1099); a wrapper sets `SPARMVET_DEPLOYMENT` and may set `SPARMVET_PIPELINE_DATA` per run; where the pipeline's file lives in a Galaxy job and whether its paths may be absolute is studied after the demo (D-0976) | the file and variables built; the Galaxy study open |
| IRIDA | the app downloads project files into `local_cache` with the token from `SPARMVET_IRIDA_TOKEN` (never in a file), then runs as a filesystem deployment | **not built**: `IridaConnector.fetch_data()` raises `NotImplementedError` (task 23-D); the token assumption is unchecked (task `CONFIG-IRIDA-CHECK-1`, issue 28) |
| Institutional server | one image, one deployment per pipeline, or one deployment with the selector; per-pipeline isolation (own `project_root`, recipe, app features, `user_data`) | built |
| Posit Connect | the wheels of the libraries are built into `pkgs/`, `requirements-connect.txt` pins from PyPI, the entry point is `app/src/main:app`, `SPARMVET_DEPLOYMENT` and `SPARMVET_APP_FEATURES` are set on the server (`config/deployment/README.md:88-122`, template `config/deployment/connect/connect_template.yaml`) | the bundle script exists (`assets/scripts/bundle_connect.sh`); a deployment on Connect was not checked here |
| Container | a read-only, temporary box; two mounted folders (`my_data`, `recipes`); Python in the box runs isolated (`-I`), no package of the user's home is loaded; the image on two registries; `linux/amd64` | built (user book) |

**The release** (D-1064 to D-1070, 2026-12-07, and later lines; the how-to stays in `docs/deployment/release_howto.qmd`): installs on a tester's own PC without administrator rights in at most three steps (D-1064); no internal server for now, no frozen executable (D-1065, D-1066); two ways, a zip with everything and the uv way, plus the container (D-1067); storage defaults to the folder where the app is, with a simple way to choose others (D-1069); building and testing on GitHub Actions of the public fork is acceptable (D-1070). Later lines: short runtime paths (D-1115), a mirror release removed and one source per file with its hash (D-1127), the Microsoft runtime files kept in the Windows zip (D-1131), the cgMLST example data ships from the next release (D-1207, replaces D-1077 in part). The documentation book is built at release time and shipped with the app (ADR-096). The other lines of the series D-1064 to D-1131 are in the ledger; I did not read each one, so none is claimed here beyond those named.

## 10. The deployment specification (decided; the key list is not built)

Eve ordered one written deployment specification that covers every case, with a machine-readable list of keys like the recipe specification: for each key its meaning, allowed values, default, who sets it, which code reads it, which screen shows it, and the options per use case (D-0413, D-0417); it is built on the named places with an access word (D-0418). The table below is what the decided lines say; none of it replaces the keys of section 2.3. The state is "decided" unless a file says "built".

| Point | Decision | Built state |
|---|---|---|
| Where the page lives | a deployment specification next to the recipe specification, its keys beside `recipe_spec.yaml` in `libs/utils` (reading of the review session, D-0418) | not built: `libs/utils/src/utils/recipe_spec.yaml` exists, no deployment key list found; task `DEPLOYMENT-STANDARD` is on HOLD for D-0413, D-0418, D-0425 |
| The same recipe name in two places | identical content is one entry listing both places; different content under one name is refused naming both places (D-0424) | the check of two recipes with one id exists as a script (`assets/scripts/check_recipe_ids.py`, `rules_toolchain.md`); not verified in the app |
| Default data paths of shipped recipes | examples only; a deployment without that place lets the user select the data; where the user cannot select data and the declared data is absent the opening stops with a plain reason (D-0425, D-0426, D-0427) | overtaken in practice by D-0967 (a recipe names no data file); not marked in the ledger (Proposed ledger marks) |
| "Mine" without a login | what is saved is user associated; a shared place exists only if the administrator allows a shared folder; one copy of the app per person is sufficient for now, with a warning in the documentation (D-0429, D-0430); private recipes are the user's own responsibility (D-0431) | the user place is `user_data`; the documentation warning was not checked |
| Replacing a data file | Data Import writes only into the user's own writable place after a plain confirmation; no archive copy is needed (D-0432, D-0433, D-0434, D-0438) | replaced in form by sessions with their own data copies (D-1034); not re-checked here |
| Bundle import | the user saves under a new name; what the app does is separated from the user's own file system (D-0435) | an imported bundle is its own session (HOME.md, session_register.md) |
| Order of the change to the named places | one pass per file kind, no reader that accepts old and new keys together (D-0436) | done for the three locations; old keys refused |
| Access words | read, or read and write; no separate word for a replacement; read protects the consortium recipes; write is in the user directory; a warning when a file name exists, the user deletes the file or chooses a new name (D-0437) | not found as a key (the names `read`/`write` are not in the deployment keys) |
| Upload and write test | the browser upload is OFF unless the deployment declares a place; the write test at start is off by default and has a security check (the test file may not be tampered with, is not executable) (D-0439, D-0440, D-0441) | not built (Built differs 6, `202612_demo_deployment.yaml:14-19`) |
| The naming convention of recipes | applied at load; in the worst case recipes are renamed automatically (D-0441, D-0437) | not checked |
| When a place is listed again | when a recipe is selected; a normal interactive user decides with the dates (D-0442) | the recipe list is read at start; HOME's recheck is explicit (ADR-107) |
| Fonts | the specification holds an optional list of the font family names a deployment needs, checked at start (D-0443, option A as the review session reports it) | not found in code (text search of `bootloader.py`, `connector`) |
| PyPI | maybe, deferred (D-0441) | not built |
| Static deployments with several data files fetched every week | a study order (D-0428) | the `pipeline_data` file is the built answer for a pipeline (D-1007); the weekly-refresh case is not stated |
| Use cases are options | container, GitHub install, later PyPI, Galaxy and IRIDA, Posit Connect, local; where recipes and data are read and written (D-0413) | sections 2.5 and 9 |

The deployment launch model (the launch command decides what runs; a way to test an installed app on a new system before production) is a study after the demo: D-1031, task `DEPLOYMENT-MODEL-REVIEW`; D-1041 (a template list for the other deployments) is an agent reading and PROVISIONAL.

## Settled by Eve

| # | Point | Decided in | Where it is here |
|---|---|---|---|
| 1 | The three names, one rename pass; `blueprint_enabled` alone; no name comparisons | D-0006, D-0007 (ADR-053, ADR-091, ADR-092) | 2.1, 3.1 |
| 2 | The audit needs comparison, sessions and export; comparison needs the audit; fatal | D-0018 | 3.1 |
| 3 | One cell of the flag table: `comparison_mode_enabled` of the simple set is false | D-0323 | 3.2 |
| 4 | The deployment and app features files have no name key; the banner and recipe-name switch | D-0411, D-0474, D-0479, D-0480, D-0481, D-0497 | 2.1, 2.3 |
| 5 | The interpreter: the app is the only interpreter; the unused `python_interpreter` key is removed from the five files | D-0263 | 2.3, Built differs 1 |
| 6 | Where data comes from: no data path in a recipe, no hidden fallback, a pipeline file | D-0967, D-0968, D-1007, D-1022 | 2.5 |
| 7 | One deployment specification covering all cases, on the named places with an access word | D-0417, D-0418 | 10 (decided, not built) |
| 8 | Folders and variables: three settable folders, the order, locks, exports inside user data, `raw_data` and `cache` removed, logs always in the app folder | D-1096, D-1101, D-1118, D-1095, D-1100, D-1102, D-1055, D-0731, D-0894 | 2.3, 2.4 |
| 9 | Limits in the deployment file: zip 500 MB and unpacked 2 GB; growth 10 GB and 20 sessions | D-0972, D-0973, D-0994, D-0997 | 2.3 |
| 10 | The recipes folder must be writable; the release path rules | D-1098, D-1115, D-1120, D-1126 | 2.4 |
| 11 | Which recipes HOME lists, the testing layout | D-0872, D-0801, D-0870 to D-0874 | 8 |
| 12 | The Claude helper gated by the deployment; TEST_LAB one switch; users and backends; keyring | D-1146, D-1158, D-1185, D-1157, D-1152, D-1151, D-1143 | 7 |
| 13 | The BLUEPRINT folder is separate from HOME's recipe folder; fatal at start | D-1144 | 7 |
| 14 | The demo deployment loads neither Blueprint nor Test Lab | D-0884 | 8 |
| 15 | Galaxy on its own sub-address | D-1099 | 9 |
| 16 | Security in two layers | D-0064, D-0273 | 1 |

## Open for Eve

Checked under D-1262: for each point, the ledger (relation fields and the superseded section), `tasks.md` and the archive files, the commit messages of the design files, the handoffs, `tmpAI/agent_channel.md` and the design and study files; a later answer would be in "Settled".

| # | Question | Records side by side | Agent reading |
|---|---|---|---|
| 1 | Is `interactivity_enabled` kept as the one master gate of Group B? | The old guide asks "retire it and replace by passive filter and tier toggle flags, or keep it?" (`app_features_scoping_guide.md` old line 189). The flags it names do not exist (D-0350). `rules_app_features_flags.md` and the bootloader keep it as the master (`bootloader.py:937-1055`). No ledger line and no task answers it. | Keep as built; confirm or say what to split |
| 2 | How are BLUEPRINT and TEST_LAB configured per deployment and in the release now? | D-0942: only the developer deployment loads Blueprint, no file change now (PROVISIONAL). D-1166: a first version of both goes into the app now. D-1158/D-1185: TEST_LAB on in the release, off in `web-demo` and the pipeline sets. The release file has both off (`release/app_features_release.yaml:10-13`); `standalone` has Blueprint and no Test Lab | State per set: which of the nine files turn Blueprint, the edit flag, the agent flag and Test Lab on |
| 3 | Does Eve's target list for the sets of 2026-11-12 (renames, which sets have which parts) stand? | `home_audit_reading_guide.md` section 0c and task `CONFIG-REVIEW-1` give the targets; no ledger line; D-0303 says the review waits until just before her own testing of HOME and BLUEPRINT | Ask when the review starts; nothing changes before |
| 4 | When is the write test at start built, and which upload place does a deployment declare? | D-0439 to D-0441 decided; the demo file says NOT built (`202612_demo_deployment.yaml:14-19`); task `DEPLOYMENT-STANDARD` HOLD for D-0413, D-0418, D-0425; task `WRITE-TEST-AT-START` not started (its security check is done: verdict safe to offer with conditions) | Order of work, not a decision on the content |
| 5 | How does a deployment say it is shared? | D-0686: decided with the deployment and configuration study after the demo; D-1157: a study of multi-user starts when there is capacity | Waits for the study |
| 6 | Where does the specification live and is the key list the machine-readable one? | D-0413, D-0418 say a deployment specification next to the recipe specification, keys beside `recipe_spec.yaml`; `libs/utils/src/utils/recipe_spec.yaml` exists, no deployment key list found | Needs her go to build it (task `DEPLOYMENT-STANDARD`) |
| 7 | The audit policy block (threshold, minimum group size, minimum reason, initials required) | `home_audit_steps.md:659` D7, CONFLICTING records: HOME.md "Open for Eve 5" (trimmed list D1-D14, D-1264); HOME.md section 23 says it would belong here | Waits for HOME's answer; nothing here |
| 8 | Application resources found from the code root, not the working directory | ADR-091 gap 2; task `CONFIG-APP-RESOURCES-1` open; `bootloader.py` holds no code-root lookup (text search); the release start moves into its own folder | Design first, as the task says |

## Built differs

| # | Where | Decided or documented | Built |
|---|---|---|---|
| 1 | `runtime.python_interpreter` | D-0263: removed from the five files and from `rules_runtime_environment.md` section 5 | still in `local.yaml`, `web-demo.yaml`, `demo-vetinst*.yaml`, `retest.yaml`, `pipeline_test.yaml`, `cgmlst_full_default.yaml`, `202612_demo_deployment.yaml`, both templates; `bootloader.py:1143-1149` `get_python_path()` has no caller; `utils/path_expansion.py:16` lists the key; the rules file section 5 still says the path "MUST be defined in the deployment file" |
| 2 | `default_app_features` absent | `deployment_guide.qmd:87`, `connector.qmd:90`, `ui_app_features.qmd:340-348`: an app features selector or a fallback to `pipeline-static` | fatal error at start (`bootloader.py:217-233`; ADR-091 point 3) |
| 3 | Unknown panel type | ADR-073 rule 6: error | printed warning only (`sidebar_validator.py:167`); `_WORKSPACE_GATE_FLAGS` unused (`:24`) |
| 4 | Absolute `locations` path | `connector.qmd:117`: forbidden, all sub-paths relative to `project_root` | a path under `locations` that is absolute is used as it is (D-1225 table of `workspace_standard.md`; `libs/connector/src/connector/filesystem.py`) |
| 5 | Allowed-key lists | D-0412: deployment and app features files get a list of allowed keys and an unknown or old key is refused | only retired and renamed keys are refused (`renamed_keys.py`); no unknown-key check found by text search |
| 6 | Write test at start | D-0440, D-0441 | not found in `bootloader.py`, `app_root.py` or `libs/connector/src` (text search); the demo file says NOT built; task `WRITE-TEST-AT-START` (`tasks.md:1063`) is not started |
| 7 | The release set | D-1158, D-1166: TEST_LAB and a first BLUEPRINT go in | `release/app_features_release.yaml:10-13` all four off; `release/profile.toml:25` excludes their sidebars; `release_howto.qmd:34` says "not checked"; `202612_demo_deployment.yaml:31-37` locks them off |
| 8 | Names of the sets | targets of 2026-11-12 (section 3.3) | old names; not a decision |
| 9 | `users`, `backends` | D-1157: declared by a deployment | no reader found in `app/` or `libs/` by a text search |
| 10 | Stale records | `CONFIG-CACHE-LOCATION-1` (tasks.md:280) asks to decide `cache`; D-0731 removed it | the task is open |
| 11 | Docs that still say the older thing | `ui_app_features.qmd:86-92` the 3-way export scope (removed by D-0292); `:380, :386` "export individual graphs" and "cloning examples" (the Gallery clone is removed, ADR-093); `:453-460` sidebar file names (`home_static_left`, `home_advanced_left`, ... are not the files: the eight real names are in section 4); `:233-244` lists five files; `deployment_guide.qmd:17, 266` "four" contexts and locations; `:236-242` five sets; section 1.3 has the `irida` row after a paragraph | user-book text, updated by a docs task, not here |
| 12 | IRIDA | `deployment_guide.qmd:80`, `connector.qmd:207-218` describe a download | `fetch_data()` raises `NotImplementedError` (stated in `deployment_guide.qmd:141-145`) |
| 13 | The vestigial flag `data_import_panel_visible` | `rules_app_features_flags.md:150-154`: all eight files declare it and `_FEATURES_DEFAULT_TRUE` lists it; task `LEGACY-DATAIMPORT-FLAG-1` | no yaml file and no code holds it (text search of `config/`, `app/`, `libs/`); `_FEATURES_DEFAULT_TRUE` is `{"show_app_features_badge"}` (`bootloader.py:1087`): the rule text is stale |
| 14 | Panel names in the rules and the docs | `rules_ui_dashboard.md:29` right panel types `notification_log`, `blueprint_logic`; `:33` `gallery_search`; `ui_app_features.qmd:476-490` also `blueprint_nav`, `export` "with scope toggle" | none of `blueprint_logic`, `blueprint_nav`, `gallery_search` is a key of `PANEL_REGISTRY` (`sidebar_registry.py:22-130`, text search); `notification_log` sits in the left list of every workspace (D-0011) |

## Proposed ledger marks

For the later task CONSOL-LEDGER-MARKS; each is a NEW line that names the old numbers, for Eve to take.

| New line (proposed) | Old lines it marks |
|---|---|
| The configuration page is `.claude/design/app_features_scoping_guide.md` (title "Deployment and app features"); `app_features_capability_matrix.md` and `functionality_dependency_map.md` are sources, not documents | D-0413 asks whether the app features file gets a document of its own or a second part (rows 21, 22 of the study); this page holds both parts in one file; the machine-readable key list is still not built |
| `raw_data` and `cache` are gone and the three locations are `data_analysis_recipes`, `user_data`, `gallery` | the five-location text of ADR-031, ADR-048 point 3 and the connector docs; D-0731, D-1055, D-1102 already say it |
| `prefer_discovery` and `data_lookup` are replaced by `pipeline_data` | ADR-048 section 12, ADR-088 point 5, ADR-091 point 3 (D-0968, D-1007 already) |
| `python_interpreter`: a statement that the key is removed and a task to remove it from the files | D-0263 (decided, not carried out) |
| D-0425, D-0426 and D-0427 are replaced in part by D-0967 and D-0968 (a recipe names no data file, no hidden fallback) | D-0425, D-0426, D-0427 |
| The names of the sets (`pipeline-simple-exploration`, `web-demo-vetinst`) are targets, not decisions, until CONFIG-REVIEW-1 runs | the reading guide section 0c |

## Sources consolidated

Each source has a checklist under `.claude/design/consolidation/app_features/`. The source files are not changed or deleted by this task (D-1259 removes the ADR log in a later step, after its content is here).

| Source | Checklist |
|---|---|
| `.claude/design/app_features_scoping_guide.md` (old text) | `app_features_scoping_guide.md.md` |
| `.claude/design/app_features_capability_matrix.md` | `app_features_capability_matrix.md` |
| `.claude/design/functionality_dependency_map.md` | `functionality_dependency_map.md` |
| `.claude/rules/rules_app_features_flags.md` | `rules_app_features_flags.md` |
| `.claude/knowledge/app_features_traceability_matrix.md` | `app_features_traceability_matrix.md` |
| `.claude/rules/rules_ui_dashboard.md` sections 2 and 3 | `rules_ui_dashboard.md` |
| `.claude/rules/ui_implementation_contract.md` section 11 | `ui_implementation_contract.md` |
| `CLAUDE.md` section 8 | `CLAUDE.md` |
| `.claude/rules/rules_runtime_environment.md` sections 2 and 5 | `rules_runtime_environment.md` |
| `.claude/knowledge/architecture_decisions.md` (ADR-031, 048, 052, 053, 054, 070, 071, 073, 077, 078, 081, 088, 091, 092, 094, 096, 107, 076) | `architecture_decisions.md` |
| `docs/deployment/deployment_guide.qmd`, `release_howto.qmd`, `portable_release.qmd`, `container.qmd`, `dependencies.qmd`, `_tester_guide.md` | `docs_deployment.md` |
| `docs/reference/environment_variables.qmd`, `docs/workflows/connector.qmd`, `docs/workflows/ui_app_features.qmd`, `config/deployment/README.md` | `docs_reference_and_workflows.md` |
