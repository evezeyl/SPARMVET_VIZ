# Deployment and app features

Status: consolidated 2026-12-12 (task CONSOL-APP-FEATURES; ledger D-1255 to D-1262). This is the ONE page of the configuration of the app: the deployment (where and how it runs), the app features (what the user may do), the startup checks, the sidebars, the gating of optional parts and what the release builds decide. The file keeps its old name `app_features_scoping_guide.md` (D-0605: the existing file of a topic is rewritten in place; this was the one whose scope was widest). Where it differs from an older text, this page wins (D-1259).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where file:line evidence from `dev` at 6e3dfa07 is given. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code, a shipped file or a text is not what is decided. A real conflict between records, with no ledger line that answers it, is under "Open for Eve" with its sources side by side (D-1262); an item that waits for a study, a task or an order of work is under "Planned or waiting". The agent rules that keep the flag matrix and the sidebars honest stay in `.claude/rules/rules_app_features_flags.md` (the rules split of D-1260 is done: the rule file keeps the rules, this page the design).

## Not in this page

| Topic | Where it is |
|---|---|
| What HOME shows for each flag | `.claude/design/spaces/HOME.md` section 22 |
| The recipe gate of HOME (structure at start, data when chosen, a wrong file) | `HOME.md` section 3 (ADR-107); here only the pointer in section 5 |
| Sessions, the register, the copy of the template, `pipeline_data` reading in HOME | `.claude/design/session_register.md` |
| The export bundle and its provenance | `.claude/design/export_specification.md` |
| The plot palettes of a deployment (`config/palettes.yaml`, ADR-081) | `.claude/design/plot_config_cascade.md` |
| The Claude helper of BLUEPRINT: its conversation, prompt layers, tools, propose-before-apply, creation report, subprocess isolation (ADR-076 sections 3, 5, 7 to 11) and BLUEPRINT sessions | BLUEPRINT design (task CONSOL-BLUEPRINT); the configuration block, the backends, `DisabledAdapter`, the data visibility and the gating are here (section 7) |
| TEST_LAB tools | `.claude/rules/rules_test_lab.md`, `.claude/design/spaces/TEST_LAB.md`; only its gating is here (section 7) |
| How to install, start, build and publish a release, the container commands, the register of dependencies | the user book: `docs/deployment/*.qmd`, `docs/reference/environment_variables.qmd` (they stay); only the design statements are in section 9 |

## 1. What the configuration is for

- **A configuration file switches things on or off for the user; it never changes what the app does with the data** (the old guide's principle, ADR-070: ask "what must the user be able to do?" first, then pick the functions, then check the dependencies, then name the set). Named app features files are reusable starting points; a deployer may compose their own within the cascade rules (section 4).
- **The configuration is checked at start and a contradiction stops the app with a plain message** (ADR-077, ADR-078; D-0018; section 5). A flag is never rewritten silently where the new rules apply.
- **Nothing is chosen for the user by the app on the data side**: a recipe names no data file, the user or the pipeline provides the files (D-0967, D-0968; section 2.5).
- **A part that is not enabled does not exist**: its modules are not created and its screen elements are not mounted (ADR-071; section 6).
- **Security has two layers** (Eve, 2026-11-15, ADR-071 note; D-0064, D-0273): (1) in the app, nobody may misuse it to run anything but data science: the allow-list and the checks of formulas, paths and `!include` confinement; (2) in the deployment, who may deposit new recipes, and which options the user has, is gated by the system where the app runs. The app's checks do not replace control of who may add recipes. The user book states both layers plainly (task `DOCS-SECURITY-1`, open); a review by a viewpoint that tries to find holes is for the end of the work (task `SECURITY-REVIEW-END-1`, open).
- **No secrets in source** (CLAUDE.md section 8 rule 3): credentials come from environment variables or the KDE Wallet; a deployment file holds no token or password (the IRIDA token is `SPARMVET_IRIDA_TOKEN`, section 2.3).

## 2. Three kinds of configuration, and the deployment file

### 2.1 The three names (D-0006; ADR-091)

| What it answers | Name | Launch variable | Folder (file = `<name>.yaml`) |
|---|---|---|---|
| Where and how it runs: folders, how data arrives, the operator's defaults | **deployment** | `SPARMVET_DEPLOYMENT` | `config/deployment/` (templates, `connect/`), the development fallback `testing/deployments/local.yaml` (D-0870) |
| What the user may do | **app features** (a named set of **feature flags**) | `SPARMVET_APP_FEATURES` | `config/app_features/` (eight files; the release adds one, section 8) |
| The data-to-plots definition | **data analysis recipe** | `SPARMVET_DATA_ANALYSIS_RECIPE` | the recipes folder of the deployment |

"Persona", "profile" and "manifest" are retired; an old name is refused with the new name (`app/modules/renamed_keys.py:10-99`, one table per kind of key), never accepted as an alias. A bare launch value is a file of that concept's folder; a value with `/` or ending `.yaml` is a path (ADR-091 point 2). A deployment has no name key and an app features file has no `name` key (D-0479, D-0481): the id is the file name, hyphens and underscores both allowed; the name the user sees is `ui_label` (D-0480; D-0497: the export writes both). <!-- audit:allow-old-word -->

### 2.2 Where each setting lives, and the order (D-0006, ADR-091 point 3; built)

| Choice | Order, first match wins |
|---|---|
| Deployment file | `SPARMVET_DEPLOYMENT` (a missing file is a hard error), then `~/.sparmvet/deployment.yaml`, then `/etc/sparmvet/deployment.yaml`, then `testing/deployments/local.yaml` (`bootloader.py:362-430`; the level used is printed at start) |
| App features | the argument of the Bootloader (tests only), then `SPARMVET_APP_FEATURES`, then `default_app_features` of the deployment, otherwise a fatal startup error (`bootloader.py:217-233`) |
| Data analysis recipe | `SPARMVET_DATA_ANALYSIS_RECIPE`, then `default_data_analysis_recipe`, then the selector when the app features show it, then the empty state; with the selector hidden and nothing named the app stops and names both places (`bootloader.py:791-866`; HOME.md section 3) |

The value of `SPARMVET_APP_FEATURES` (and `default_app_features`) is a bare name (a file of `config/app_features/`) or a path, absolute or relative; a custom file may live anywhere and its `ui_label` is its name for people (`docs/reference/environment_variables.qmd:75-118`; ADR-054 amendment 7). A Galaxy wrapper may set `SPARMVET_DEPLOYMENT` and `SPARMVET_APP_FEATURES` per pipeline. A launch variable overrides the file default for that one choice only, so the three choices stay independent. An app features file names no recipe (`fixed_manifest` left it, ADR-091). The app features and the deployment answer different questions: what can this user do (app features) versus which data and where (deployment). The one jointly controlled thing is data ingestion: the deployment can lock a flag with `app_features_override:` (below). <!-- audit:allow-old-word -->

### 2.3 The keys of a deployment file (what is built)

| Key | Meaning | State |
|---|---|---|
| `deployment_type` | `filesystem`, `galaxy` or `irida` (the connector, `libs/connector`); required by the specification, and the Bootloader reads a missing value as `filesystem` | built (`bootloader.py:155`; `docs/workflows/connector.qmd:63-76`) |
| `default_app_features` | the app features file; required unless a launch variable names it | built (`bootloader.py:149, 217-233`) |
| `default_data_analysis_recipe` | the recipe that opens first (file name without `.yaml`); with the selector hidden it must be named | built (`bootloader.py:148, 791-866`) |
| `listed_data_analysis_recipes` | narrows what HOME offers (D-0872; PROVISIONAL name); an unknown name stops the app; a default must be listed | built (`bootloader.py:549`) |
| `project_root` | base for relative `locations` (ADR-048); required by the specification, optional in the code (`bootloader.py:145-146`) | built |
| `locations` | exactly three keys, all three required (a missing key stops the app: `bootloader.py:470-482`; the filesystem connector requires `data_analysis_recipes` and `gallery` to exist on disk, `libs/connector/src/connector/filesystem.py:53-62`): `data_analysis_recipes` (must be writable, an uploaded recipe is kept there, D-1098), `user_data` (everything the app stores), `gallery` (the shipped examples, read-only). Only the variable that moves the Gallery folder and its lock are optional (D-1101, D-1118) | built; `raw_data` removed and refused (D-1055, D-1102), `cache` removed (D-0731), `curated_data`, `user_sessions`, `manifests` refused (`renamed_keys.py:40-52`) <!-- audit:allow-old-word --> |
| `locked_locations` | a list of folder names a launch variable may not change | built (`docs/reference/environment_variables.qmd:188-197`, `location_overrides.py`; D-1118) |
| `app_features_override` | an operator lock: flags set whatever the app features file says (generalises the one-off `data_ingestion_enabled`, ADR-091 review) | built (`bootloader.py:516`) |
| `branding` | `contact`, `theme_css`, `banner{logo_url, ui_label, description}`, `show_recipe_name` (default true), `tab_icon` | built (`bootloader.py:133, 1096-1111, 788`; D-0411, D-0474, D-1113) |
| `session_import` | `max_zip_mb` (default 500), `max_unpacked_mb` (default 2048); a wrong value stops the app | built (`bootloader.py:776`; D-0283 replaced in its values by D-0972, D-0973) |
| `session_growth` | `folder_limit_gb` (default 10), `sessions_limit` (default 20); one warning, never a refusal; the old four names are refused. D-0994 and D-0997 are replaced in part by D-1034: the 10 GB counts the session folders with their own data copies, the shared Parquet cache stays outside; the numbers stand | built (`bootloader.py:781`; D-0994, D-0997, D-1034, D-1172; the key names are provisional) |
| `pipeline_data` | the file a pipeline writes to hand its data; `SPARMVET_PIPELINE_DATA` overrides it for one run | built (`bootloader.py:150-154`; D-0974, D-0976, D-1007; PROVISIONAL name) |
| `irida` | `base_url`, `project_id`, `auth`, `local_cache`; required for `irida`. The connector reads `project_id` (`libs/connector/src/connector/irida.py:72-74`) and ADR-048 section 3 writes it; the template, `deployment_guide.qmd:75`, `connector.qmd:104` and the troubleshooting page write `data_analysis_recipe_id`, which nothing reads (Built differs 15) | the keys are read; the fetch is not built (section 9) <!-- audit:allow-old-word --> |
| `users`, `backends` | `users: one` or `many` (missing means `many`); the allowed helper backends (D-1157) | built on branch task/bp-s16c, not on dev (`app/shared/helper_deployment.py`, validator Rule 8, which refuses a wrong value but only switches the helper off without `users: one`, D-1300; Built differs 9) |
| `runtime.python_interpreter` | the interpreter path | still in the shipped files and read by `get_python_path()`, which has no caller; D-0263 removes it (Built differs 1) |

**What does not belong in a deployment:** tokens and passwords (they are environment variables only, `SPARMVET_IRIDA_TOKEN`), feature flags (the app features file), recipe logic, user preferences (deferred: `user_data/user-preferences.yaml`, not built). Old keys are refused with the new name: `default_manifest`, `default_persona`, `deployment_name`, `prefer_discovery` (now `pipeline_data`), `data_lookup`, `raw_data`, `SPARMVET_CONNECTOR`, `SPARMVET_PROFILE`, `SPARMVET_PERSONA` (`renamed_keys.py:10-70`). <!-- audit:allow-old-word -->

### 2.4 Folders, variables and paths

- **Three settable folders** and the address and port: `SPARMVET_USER_DATA`, `SPARMVET_RECIPES_DIR`, `SPARMVET_GALLERY_DIR`, `SPARMVET_HOST`, `SPARMVET_PORT` (D-1096, D-1101). The order is: a start option (`--host`, `--port`), then the variable, then the settings file (D-1118); an empty variable counts as not set; a deployment may lock any of the three folders and a locked folder's variable is refused with a plain sentence (D-1118; built, `utils/location_overrides.py`). The start text prints where each value came from.
- **The development deployment** `testing/deployments/local.yaml` sets `user_data: "USER_DIRECTORY/"` (line 21): the simulated user place of a development checkout, git-ignored; an agent may read it and never writes it (`rules_runtime_environment.md` section 2, D-0882). A production deployment names its own `user_data`.
- **Paths accept `~` and `${VAR}`** (ADR-091 point 4); a reference left unset stops the app naming the variable (`utils/path_expansion.py`). This gives each person their own folders from one deployment file; it does not give each web user of a shared server a folder of their own.
- **Absolute paths** (D-1225, the table in `.claude/rules/workspace_standard.md`): code, recipes and documents hold no machine path; a deployment file may (`locations` as given, `project_root`); the example-data file and the pipeline-data file may too, but the data file a path names must end in the project folder, a `locations` folder or the folder of the pipeline data file (D-1596). `docs/workflows/connector.qmd:117` says an absolute path in `locations` is forbidden: that line is older (Built differs 4).
- **The app builds ONE folder in `user_data`, `SPARMVET-VIZ_APP`** (`app/modules/app_root.py`): `sessions/`, `exports/` (every export is also written there, D-1095, D-1100: no separate exports setting), `logs/` (audit logs and id logs always here, no `locations.logs`: D-0894, which replaces D-0685), `tables/`, `blueprint/sessions/` (D-1144). The tables are safe to delete (rebuilt); sessions are written only by the app and move only by export and import (user book). The recipes folder must be writable and the app stops at start when it is not (D-1098, with its words PROVISIONAL).
- **Names and the Windows path budget** (D-1115, D-1117, D-1120, D-1126, D-1165): the structure check refuses a recipe whose stored names, with room for the audit suffix, exceed the budget; guidelines for names made elsewhere are decided, not checked as built (`rules_data_analysis_recipe_structure.md` section 11a).

### 2.5 How data reaches the app (D-0439, D-0967, D-0968, D-1007; built except the upload place)

How data reaches the app is basically defined by the deployment (D-0439). The three cases that exist: (1) the user uploads files into a session (Data Import, flags); (2) a template's example-data file lists files (`<template id>.data.yaml`, D-1022); (3) a pipeline writes its own listing and the deployment names it (`pipeline_data`, W6: all or none, no question, origin recorded; reading in HOME: `session_register.md`). A recipe names no data file (D-0967) and nothing is found by a table name (D-0968). **Decided and not built:** a place declared by the deployment that receives the browser upload, with the browser upload OFF unless the deployment declares it (D-0439, D-0440); the write test at start with its off switch (D-0440, D-0441). The demo deployment file lists both under "NOT BUILT" (`testing/deployments/202612_demo_deployment.yaml:14-19`).

## 3. The app features files

### 3.1 The flags and their groups (built; `rules_app_features_flags.md` stays the rule file)

| Group | Flags | Rule |
|---|---|---|
| A, viewing | `export_enabled` | independent of interactivity: even a read-only set can export |
| A, import of a finished result (D-1334) | `bundle_import_enabled`, `session_zip_import_enabled` | one switch per kind; off means the control is not created and the server refuses the import; not written counts as on; both off in `static`, `simple`, `web-demo`, `demo-vetinst` (PROVISIONAL) |
| B, interaction | `interactivity_enabled` (master), `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled` | with the master off, `t3_sandbox_enabled` and `session_management_enabled` are set off with a printed warning (soft), and `comparison_mode_enabled` on is refused at start (fatal, D-1535); the audit needs comparison, sessions and export, and comparison needs the audit: fatal (D-0018) |
| C, ingestion | `import_helper_enabled` (master of `data_ingestion_enabled`), `metadata_ingestion_enabled` (semi-independent) | `import_helper_enabled: false` sets `data_ingestion_enabled` off with a warning (soft); `app_features_override: {data_ingestion_enabled: false}` is an absolute lock and does not touch the metadata upload; data upload with metadata upload off refuses the start (D-1880, fatal) |
| D, user spaces and developer | `gallery_enabled` (independent), `test_lab_enabled`, `blueprint_enabled` (one flag for the Blueprint tab, panels and handlers: D-0007, ADR-092), `data_analysis_recipe_edit_enabled`, `blueprint_agent_enabled` | the last two require `blueprint_enabled`: fatal, never rewritten (ADR-077) |
| other keys | `show_app_features_badge` (default true), `data_analysis_recipe_selector.visible` (mirrored as `data_analysis_recipe_selector_visible`), `testing_mode`, `automation.ghost_save.enabled`, the `blueprint_agent:` block (section 7; `backends`: a list of `claude_cli` and `claude_api`), `ui_label`, `workspaces` (section 4) | `ghost_save` has no cascade; `ghost_save.frequency_minutes` was deleted (it was never built); a pipeline set is always production mode (`testing_mode` false) |

**The shape of an app features file** (`bootloader.py:1013`, `renamed_keys.py:57` refuses a top-level `features`): `ui_label`; `flags:` (the feature flags of this section sit under this key); `data_analysis_recipe_selector:` (`visible`); `automation:` (`ghost_save`); `blueprint_agent:` (section 7); `workspaces:` (section 4); `testing_mode`. **`testing_mode`** today pre-fills the data of the Data Import panel (`app/handlers/data_import_handlers.py:154`; HOME.md section 22: it pre-fills the data from the template's example data, PROVISIONAL); the older texts (ADR-052 point 3, `rules_app_features_flags.md`) say "from the recipe's default paths", which D-0967 overtook, and the code reads a missing value as true (`bootloader.py:1135-1137`).

**`interactivity_enabled` stays the master gate of Group B** as built: it gates "Table to view", the Filters panel and the column chooser (HOME.md section 22). The old guide asked "retire it, or keep it as an alias?" and no later record answers; no record conflicts with the built state, so a NEW ledger line is proposed (Proposed ledger marks).

The validator knows 13 flags (`app/modules/app_features_validator.py:15`); the soft cascades are in `bootloader._load_app_features_config` (`bootloader.py:937-1055`; `show_app_features_badge` default `bootloader.py:1087`); the fatal rules are Rule 6 (D-0018, `app_features_validator.py`), Rule 6c (ADR-099 Consequences: the audit flag requires the `audit_stack` slot in the right panel of HOME, shown; built) and Rule 7 (ADR-077, `:155`). Why soft stays for B and C and fatal for D and the audit: the older templates carried inherited inconsistencies; new cascades are fatal. A future audit that finds none may promote B and C (ADR-077; not decided).

**No code compares an app features name** (ADR-053): `bootloader.is_enabled(flag)` is the only flag check; a behaviour that needs gating without a flag gets a flag in every file, never a name check. ADR-053, ADR-071, ADR-073 and ADR-077 are rules that Eve accepted as ADRs; no ledger line states them (the ledger has D-0011 for the sidebars and D-0018 for the audit cascade only), so they stand here as ADR rules and a NEW ledger line is proposed for each (Proposed ledger marks). The names `tier_toggle_*`, `passive_filter_enabled`, `audit_report_enabled`, `default_tier`, `ui_title`, `ui_subtitle`, `sidebar_deployment` and `show_navigation` of the old guide are not keys of any shipped file (a text search of `config/app_features/` finds none); `ui_title` is refused with a message (`renamed_keys.py:67`). Navigation is built by the user spaces whose flag is on.

### 3.2 The matrix as shipped (computed from `config/app_features/*.yaml` on 2026-12-12)

`Y` on, `-` off. Columns: static = `pipeline-static`, simple = `pipeline-exploration-simple`, adv = `pipeline-exploration-advanced`, stand = `standalone`, dev = `developer`, qa, demo = `demo-vetinst`, web = `web-demo`.

| Flag | static | simple | adv | stand | dev | qa | demo | web |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `interactivity_enabled` | - | Y | Y | Y | Y | Y | - | Y |
| `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled` | - | - | Y | Y | Y | Y | - | - |
| `export_enabled` | Y | Y | Y | Y | Y | Y | - | - |
| `bundle_import_enabled`, `session_zip_import_enabled` (D-1334) | - | - | Y | Y | Y | Y | - | - |
| `metadata_ingestion_enabled` | - | - | Y | Y | Y | Y | - | - |
| `import_helper_enabled`, `data_ingestion_enabled` | - | - | - | Y | Y | Y | - | - |
| `gallery_enabled` | - | - | - | Y | Y | Y | - | - |
| `blueprint_enabled` | - | - | - | Y | Y | Y | - | - |
| `test_lab_enabled` | - | - | - | - | Y | Y | - | - |
| `data_analysis_recipe_edit_enabled`, `blueprint_agent_enabled` | - | - | - | - | Y | Y | - | - |
| `show_app_features_badge` | Y | Y | Y | Y | Y | Y | - | - |
| `data_analysis_recipe_selector.visible`, `testing_mode` | - | - | Y | Y | Y | Y | - | - |
| `ghost_save.enabled` | - | - | Y | Y | Y | - | - | - |

`qa` is `developer` with `ghost_save` off for deterministic browser runs (and `blueprint_agent.enabled: false`, `developer` has `backends: [claude_cli]`). A test on `qa` therefore does not cover ghost save (D-0303 asks that a test run says which flags it needs and checks them). The matrix of `rules_app_features_flags.md` equals this table (`app/tests/test_flag_matrix_doc.py`); the matrix of `rules_ui_dashboard.md` section 3 equals it for six files and omits `demo-vetinst` and `web-demo`; its column "Export Graph" is a feature that was removed (D-0292). The intended use of the shipped sets (`ui_app_features.qmd`, user book): `pipeline-static` a fixed pipeline page; `pipeline-exploration-simple` exploration, no audit; `pipeline-exploration-advanced` exploration and audit, no Test Lab, Blueprint or Gallery; `standalone` a researcher's own data (has Blueprint and Gallery, no Test Lab); `developer` everything; `demo-vetinst` and `web-demo` read-only and minimal demonstrations; `qa` automation.

### 3.3 The targets Eve gave for the sets (2026-11-12; not a ledger line)

`home_audit_reading_guide.md` section 0c records her targets: `pipeline-static` unchanged; `pipeline-exploration-simple` renamed `pipeline-simple-exploration` (audit and compare off); `pipeline-exploration-advanced` exploration and audit, no Test Lab, Blueprint or Gallery; `developer` everything; `demo-vetinst` renamed `web-demo-vetinst`; `web-demo` renamed once it is decided whether it is static or exploration only; `standalone` and `qa` are test sets, replaceable. They wait for the configuration review (D-0303; task `CONFIG-REVIEW-1`; Planned or waiting 1). Today the files have the old names and `pipeline-exploration-advanced` meets the target (Built differs 8).

## 4. Sidebars: the slot registry (ADR-073; built)

- **Two layers.** The slot list of the app features file (`workspaces.<ws>.<side>_sidebar.{visible, panels}`) says which panels appear and in what order; each panel type has a gate flag, and a panel whose flag is off is skipped silently. The two layers are independent.
- **One mechanism for every user space (SIDEBAR-UNIFY-1, issue #42, 2026-11-08).** Every user space, both sides, reaches its sidebar through the registry; the content of Gallery's and Blueprint's sidebars stays bespoke (`gallery_main` and `blueprint_main` are freestanding panels), only how it is reached is unified.
- **The left sidebar follows the user space.** Switching user spaces physically replaces the left sidebar DOM (not CSS-hide); the panel content of each is declared in `workspaces.<ws>.left_sidebar.panels` (ADR-073; from the rules file `rules_ui_dashboard.md` before D-1260).
- **Per workspace** (`home`, `blueprint`, `gallery`, `test_lab`, each left and right), shared fragments by `!include` from `config/ui/sidebars/` (eight files: `home_standard_left/right`, `blueprint_standard_left/right`, `gallery_focus_left/right`, `testlab_standard_left/right`). `visible: false` removes the sidebar from the DOM; with `visible` unset and every panel skipped it is treated as hidden; `visible: true` with no panel gives an empty container. `get_sidebar_config` defaults: left visible, right not (`bootloader.py:1117`). Right panel of HOME exists for `developer`, `pipeline-exploration-advanced`, `qa` and `standalone`; the other four set it `visible: false`.
- **TEST_LAB's right panel comes with `test_lab_enabled`** (D-1888): none written or `visible: false` gives the standard one, a written one is kept and gets the decisions slot; where HOME has no right panel, the panel is there for TEST_LAB only. No shipped file with the lab off says anything about that panel.
- **Every workspace goes through the registry**, both sides (D-0011; the Gallery's and Blueprint's own left blocks are "freestanding" panel types). Alerts (`notification_log`) sit in the left panel of every workspace; each workspace's panel shows only its own lines (D-1412).
- **The panel types and their gate flags** are in `app/modules/sidebar_registry.py:22` (`PANEL_REGISTRY`; `is_panel_active` asks `bootloader.is_enabled(gate_flag)`): HOME: `data_analysis_recipe_info`, `deployment_info`, `data_analysis_recipe_choice` (`data_analysis_recipe_selector_visible`), `filters` (`interactivity_enabled`), `data_import` (`metadata_ingestion_enabled` or `data_ingestion_enabled`), `export`, `session_management`, `processing_issues`, `audit_stack` (`t3_sandbox_enabled`); GALLERY: `gallery_info`, `gallery_main`, `gallery_right_info`; BLUEPRINT: `blueprint_main`, `blueprint_surgeon`, `blueprint_action_help`, `blueprint_plot_defaults`, `blueprint_branch_node`, `blueprint_agent_chat`; TEST_LAB: `test_lab_decisions` (TL9b); and the entry `test_lab`, which no slot list uses. A panel of HOME's left list reads by flag, not by name.
- **Validation at start** (`SidebarValidator`, `scripts/validate_app_features_config.py --all --strict` for CI; ADR-073 rule 6). The severities decided: a panel type not in the registry is an ERROR that blocks the start; an `!include` target that is missing or cannot be read is an ERROR; a panel in a slot list whose gate flag is off is a WARNING (the panel is skipped at run time); a workspace listed with its workspace flag off is a WARNING; `right_sidebar.visible: true` with `t3_sandbox_enabled` false (the audit panel is the only one) is a WARNING (the right sidebar is empty); a cascade violation is an ERROR as before; `--strict` upgrades every warning to an error, recommended for CI. When run interactively without `--strict` the script may ask for a choice on an ambiguous panel and flag combination (not checked as built). **As built:** a wrong shape or a renamed panel type stops the app, **an unknown panel type is only a printed warning** (`sidebar_validator.py:167`) and **a missing `!include` target is a printed warning that returns an empty config** (`bootloader.py:986-988`), both against the decided ERROR (Built differs 3, 17). `_WORKSPACE_GATE_FLAGS` (`sidebar_validator.py:24`) is defined and read by nothing (text search).
- **Branding belongs to the deployment** (ADR-091 gap 3, built): the base `config/ui/theme.css` always loads, a `branding.theme_css` is layered over it holding only differences. A `branding.theme_css` that is not found stops the start.
- **The files of the app are found from the app's own folder** (built, `app_file` in `app/src/bootloader.py`; ADR-031, D-1225), never from the folder it is started from: that folder may hold no such file, or another one, and a figure would change its colours. `NEEDED_APP_FILES` lists those without which the app does not start, `TOLD_APP_FILES` those it only says; the palettes have their own line (`get_palettes`), a script of the page has its line in `app/src/ui.py`. A new file of the app is found with `app_file` and gets a line in one of the two lists. The paths a deployment writes keep their meaning: `docs/reference/environment_variables.qmd`, "Where a relative path starts". Not decided: whether `branding` paths should start at `project_root` as `locations` do. Test: `app/tests/test_app_files_from_any_folder.py`.

## 5. Start: what is checked and what the message must say

- **Order** (ADR-054, names updated by ADR-091; built): the deployment file is resolved and printed with its level; the connector lifecycle runs (`get_connector`, `fetch_data()` which is a no-op for the filesystem, then `resolve_paths()` whose output is the only source of `get_location`; cached per deployment path so it runs once per process); the app features file is resolved, loaded and its cascades applied, and the resolved path printed; the BLUEPRINT folder is checked against HOME's recipe folder (section 7); the app folder is built; the structure of every recipe is checked once (the gate, HOME.md section 3, ADR-107; `Bootloader._apply_gate`, `bootloader.py:600`). `bootloader.is_enabled`, `get_location`, `get_sidebar_config`, `get_session_import_limits`, `get_session_growth_limits`, `get_testing_mode` (`bootloader.py:1135`), `get_automation_setting` (`:1139`, used by `audit_stack.py:179` and `blueprint_handlers.py:346`), `get_data_analysis_recipe_selector` (`:1113`), `get_palettes` and `get_contact` are the accessors that exist (ADR-054 point 2 lists the first group; the old accessors `persona`, `deployment_level` and `available_projects` are renamed or removed); a flag read through `bootloader.app_features` is a read-only label, never a branch. <!-- audit:allow-old-word -->
- **Caches** are class-level and keyed by path; there is no invalidation (a changed file needs a restart for the files read at start; HOME's recipe recheck is explicit).
- **A configuration contradiction halts with a message that lets the person closest to the fix act** (ADR-077, ADR-078): the structured `DeploymentError` has five fields: what broke, where, why, how to fix, who (plus a reference and related items), and `exit_if_errors` prints them as one block (`app/modules/deployment_error.py`; Phase B built for the validators; Phase C, the sweep of every startup error, is a task list `DIAG-*` that was not found in `tasks.md`, so its state is not checked). A message names the key or the variable, never only a Python traceback.
- **The checks of the files at start:** a renamed or removed key (name and replacement), an unset `${VAR}`, a locked folder's variable, a bad limit value, `listed_data_analysis_recipes` problems, a default recipe not found or not listed, an app features file with a contradiction (the fatal Rules 6 and 7; Rule 3, a flag missing from a file, only warns and reads it as False, `app_features_validator.py:83-88`, Built differs 18), a sidebar shape problem, the BLUEPRINT folder inside HOME's recipe folder (fatal, D-1144; `bootloader.py:192`), the recipes folder not writable, a name too long for the Windows budget (structure check). **A silent shim exists:** `_load_app_features_config` maps the old flags `export_bundle_enabled` and `export_graph_enabled` to `export_enabled` without a refusal (`bootloader.py:1015-1024`), against the rule of ADR-091 point 7, `rules_legacy_management.md` and D-0407 (an old name is refused with the new name; Built differs 16). Decided and not found in code: the write test at start (D-0440, D-0441); allowed-key lists for the deployment and app features files that refuse any unknown key (D-0412: only retired names are refused, `renamed_keys.py`) (Built differs 5, 6).

## 6. Positive inclusion and air-gap (ADR-071; CLAUDE.md section 8 keeps the short form)

ADR-071 is an ADR with no ledger line of its own (Settled by Eve, "Proposed ledger marks"). Two principles: **air-gap safety** (the app must function identically with no outbound network access) and **positive inclusion** (only modules enabled by the configuration are registered, initialised and reachable: "not intended to be used" is not "impossible to access").

- **Rule 1, no external network dependency, no CDN anywhere:** every frontend asset is vendored under `app/src/www/vendor/`, served by the static assets of `main.py` and referenced as `/vendor/<file>`. To add one: download a pinned version (never `@latest`), place it there, record name, version, source and licence in `VENDOR_MANIFEST.md`, reference it by `/vendor/`, and never add a CDN fallback (built; the register of the release: `docs/deployment/dependencies.qmd`).
- **Rule 2, positive inclusion:** a module is never instantiated and a `define_*_server()` is never called unless its flag is on; a module that is off is never initialised, never registered as a reactive endpoint and never reachable by any UI path, query parameter or reactive chain. It applies to: the instantiation of `WrangleStudio` and `TestLabStudio`; `define_blueprint_server`, `define_gallery_server`, `define_ingestion_server`; any handler, reactive output or module of an optional capability. Built: the Blueprint and Test Lab studios, `define_blueprint_server`, `define_gallery_server`, `define_audit_server` and the Test Lab handlers are all inside `if bootloader.is_enabled(...)` (`app/src/server.py:126-127, 200-210, 277, 294, 310`); `WrangleStudio` exists when `blueprint_enabled` or `t3_sandbox_enabled` is on (ADR-092).
- **Rule 3, a clean deployment path for the libraries:** one command installs every library (`scripts/install_libs.sh`, the single source of which libraries exist and in which order, built); a deployment that did not run it fails at once with an import error, not silently at run time. In production the libraries are non-editable: wheels built from each library and declared in the deployment bundle (the Connect bundle, section 9); an editable install is for development only.
- **Rule 4, the vendor manifest** `app/src/www/vendor/VENDOR_MANIFEST.md` is the audit trail of the frontend assets and is updated whenever one is added, upgraded or removed.
- **Rule 5, no cross-panel reference:** a UI element that reads an output of module X lives inside X's own gated panel or is gated by the same flag, so a disabled module never leaves a dangling output (a spinner that never ends). **Corollary:** when a feature must show information of module X in another panel (a "View in Blueprint" button in HOME), the information travels by a shared reactive value or an event bus owned by the core app, and the button is gated on the same flag.

## 7. Gating of optional parts

- **The Claude helper of BLUEPRINT: the configuration and the gating** (ADR-076 sections 1, 2, 4 and 6, D-1143, D-1146, D-1151, D-1152, D-1157; DECIDED 2026-12-10; the helper's own behaviour belongs to the BLUEPRINT design, task CONSOL-BLUEPRINT).
  - **The block `blueprint_agent:` of an app features file.** Keys: `enabled`, `backends` (a list of `claude_cli` and `claude_api`), `model`. There is no key in the file (D-1857): a deployment never gives an API key that others use, each person gives their own in the Claude tab; the removed `key` and `api_key_env` are refused at start. Only `developer` and `qa` carry the block; with no block or no `backends` the helper is off; `developer` allows `claude_cli`, `qa` has `enabled: false`. The older key `backend` is removed: a file that has it is refused at start. A model on the user's own computer is a written wish, not planned; its address and a Gallery setting are not keys of the file (D-1782).
  - **Off and unavailable.** With the flag off no helper is made. A backend that cannot be used (the `claude` program not installed or not answering, no API key typed yet, the `anthropic` package missing) is said in the Claude tab with the reason (`app/blueprint/helper_adapters.py` `available`, `helper_access.py`); the start of the app is never blocked.
  - **What the helper may see (ADR-076 section 4).** The data visibility is `off`, `schema_summary` (the default) or `full_sample` (the first 5 rows); the decision is that `full_sample` is set only by a developer's deployment and never by a scientist's, and D-1143 says data is sent only when a test needs it. Built: the parameter `data_visibility` exists (`libs/blueprint_arch/src/blueprint_arch/agent_context.py:229-242`); a gate that limits `full_sample` to the developer sets was not found in `app/` or `libs/` by a text search (Built differs 19).
  - **The flag** `blueprint_agent_enabled` is Group D: with `blueprint_enabled` off it is a fatal error, never rewritten to false (ADR-077; the wording "forced to false" of ADR-076 section 6 is replaced); it is off in every scientist set.
  - **The deployment decides** whether the helper exists at all and which backends, API or CLI, are allowed (D-1146); off at that level, nothing of it is created (ADR-071, ADR-076); inside a deployment that allows it the user's own on/off and the API/CLI toggle apply (D-1143); off at either level never affects building recipes through the screens. A deployment declares `users: one` or `users: many` (missing counts as `many`), and the allowed backends in `backends` (D-1157); with the command line allowed and no `users: one` the app starts with the helper off and says why, in the start text and in BLUEPRINT (D-1300); the `keyring` package for the user's key is offered only on one-user deployments and declared in the app's requirements (D-1152); a study of multi-user deployments starts when there is capacity (D-1157, D-1151).
- **TEST_LAB** (D-1158, D-1185): one switch `test_lab_enabled` covers all its tools; on in the release for scientists and developers; off in `web-demo` and in the pipeline sets; a deployment may decide not to offer it.
- **BLUEPRINT and the deployments** (D-0942, D-1166): D-0942 says only the developer deployment loads BLUEPRINT (reading PROVISIONAL, no change to the deployment files for now); D-1166 (2026-12-10) says a first version of BLUEPRINT and TEST_LAB goes into the app now, replacing in part the earlier deferrals (D-1098, D-0896, D-1104, D-1133). How BLUEPRINT and TEST_LAB are configured per deployment and in the release after D-1166 is not in a ledger line: D-0942 and D-1166 do not conflict, and which files carry BLUEPRINT is planning work that the configuration review answers (Planned or waiting 6; Built differs 7).
- **BLUEPRINT's folder and HOME's** (D-1144): BLUEPRINT sessions live in `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; the BLUEPRINT folder is never inside the folder HOME reads recipes from and the app refuses to start when it is (built: `bootloader.py:192`, `app_root.blueprint_folder_inside_home`; the test of every shipped deployment checks only the pure function, task `BP-S12C-DEPLOY-TEST`).

## 8. The sets and files that ship

- **Eight app features files** in `config/app_features/` (section 3.2) and **a ninth for the release**, `release/app_features_release.yaml`, installed by the build as the file `release.yaml` in the app features folder (`release/profile.toml:153-154`): the demo configuration, with `blueprint_enabled`, the edit flag, the agent flag and `test_lab_enabled` all false (`release/app_features_release.yaml:10-13`) and the Blueprint sidebars left out of the zip (`release/profile.toml`). The TEST_LAB library and its two sidebar files ship (D-1158, D-1185), so that a deployment can switch TEST_LAB on. BLUEPRINT's part is the state before D-1166 (Built differs 7).
- **Deployment files:** `config/deployment/templates/deployment_template.yaml` (the schema template), `config/deployment/connect/connect_template.yaml` (Posit Connect), `config/deployment/README.md`; the development and test files `testing/deployments/*.yaml` (`local`, `retest`, `web-demo`, `demo-vetinst`, `demo-vetinst-figshare`, `pipeline_test`, `cgmlst_full_default`, `202612_demo_deployment`); the release settings `release/sparmvet_settings.yaml` and `release/container_settings.yaml`.
- **Testing layout** (D-0801, D-0870 to D-0874, D-0875): one set of recipes, data and deployments in `testing/`; a production image does not ship `testing/` (the recommendation on leaving it out waits, D-0875); test-only recipes are hidden from HOME by `listed_data_analysis_recipes` for now (D-0872).
- **The demo deployment** (`202612_demo_deployment.yaml`, D-0884): HOME and GALLERY only; its `app_features_override` locks Blueprint, the edit and agent flags and Test Lab off (`:31-37`); this stays a statement of the demo and is older than D-1166.

## 9. Where it runs, and what the release builds decide

| Context | Design statement | State |
|---|---|---|
| Local machine | the development fallback needs no setup; `~/.sparmvet/deployment.yaml` for a scientist; the portable release for testers | built |
| Galaxy | an interactive tool on its own sub-address (D-1099); a wrapper sets `SPARMVET_DEPLOYMENT` and may set `SPARMVET_PIPELINE_DATA` per run; where the pipeline's file lives in a Galaxy job and whether its paths may be absolute is to be studied (D-0976) | the file and variables built; the Galaxy study open |
| IRIDA | IRIDA starts the app container with `SPARMVET_DEPLOYMENT` pointing to an IRIDA deployment and the OAuth2 token in `SPARMVET_IRIDA_TOKEN` (never in a file); the app downloads the project's files over the REST API into `local_cache` and then runs as a filesystem deployment; optionally results may be sent back to IRIDA with the same token (a later phase, ADR-048 section 8 point 5; not built) | **not built**: `IridaConnector.fetch_data()` raises `NotImplementedError` (task 23-D); the token assumption is unchecked (task `CONFIG-IRIDA-CHECK-1`, issue 28) |
| Institutional server | the contexts that an institution runs (Galaxy, IRIDA, a server) run the same container image, and the deployment file decides what differs (ADR-048 section 2); one image, one deployment per pipeline, or one deployment with the selector; per-pipeline isolation (own `project_root`, recipe, app features, `user_data`) | built |
| Posit Connect | the wheels of the libraries are built into `pkgs/`, `requirements-connect.txt` pins from PyPI, the entry point is `app/src/main:app`, `SPARMVET_DEPLOYMENT` and `SPARMVET_APP_FEATURES` are set on the server (`config/deployment/README.md:88-122`, template `config/deployment/connect/connect_template.yaml`) | the bundle script exists (`assets/scripts/bundle_connect.sh`); a deployment on Connect was not checked here |
| Container | a read-only, temporary box; two mounted folders (`my_data`, `recipes`); Python in the box runs isolated (`-I`), no package of the user's home is loaded; the image on two registries; `linux/amd64` | built (user book) |

### 9.1 What the release builds decide (D-1064 to D-1131; all taken by Eve, 2026-12-07 to 2026-12-10; the how-to stays in `docs/deployment/release_howto.qmd`)

Where a later line replaced one in part, the replacing line is named.

| Subject | Decision | D-number |
|---|---|---|
| Install | installs on a tester's own PC without administrator rights in at most three steps, with no hand installs; no internal server for now; no frozen executable | D-1064, D-1065, D-1066 |
| Ways to run | two ways, a zip with everything and the uv way, plus the container; running examples ship inside all three | D-1067, D-1076, D-1078 |
| What the release holds | HOME, GALLERY, the demo configuration, the recipes (replaced in part by D-1158 and D-1166: TEST_LAB and a first BLUEPRINT go in); the cgMLST recipe ships without data (replaced in part by D-1207: its example data ships from the next release); the ST22 demo data may ship; the contact of the shipped demo recipes is set | D-1068, D-1077, D-1088, D-1121, D-1125 |
| Folders | storage defaults to the folder where the app is, with a simple way to choose others; three settable folders and the address and port by variables; `raw_data` removed; exports also written to a server folder inside user data; the start option wins over the variable, which wins over the file, and any of the three folders can be locked | D-1069, D-1096, D-1101, D-1102, D-1095, D-1100, D-1118 |
| Short paths (Windows) | test folders left out of the zip, a short top folder; runtime data files named by a short part of a hash; recipe names and the path budget (room for the audit suffix) | D-1110, D-1115, D-1120, D-1126 |
| Quarto | in every build, the official archive pinned with its hash; the uv way fetches it at the first start, checked against the same hash, and says plainly that it needs the internet | D-1082, D-1093 |
| LaTeX | TinyTeX in every build, so the PDF form of the report works with no TeX on the computer | D-1091 |
| Headless browser | Chromium (`chrome-headless-shell`) in every build, for the diagrams of the PDF and Word forms; finding a solution that needs no browser is for the next release; the Linux zip bundles the system libraries it needs (about 40 MB); the FFmpeg (LGPL) inside Chromium ships as built | D-1106, D-1112, D-1128 |
| Other bundled files | one free font (DejaVu) so the figures draw the same everywhere; a stand-in for `which` in a private folder; the Microsoft runtime files stay in the Windows zip; the tab icon from the institute logo (for demonstration only); the presentation picture removed | D-1123, D-1124, D-1131, D-1113, D-1129, D-1130 |
| Dependencies | bundled for now; attaching them without shipping them is studied at the refactor; a dependency that was missed is registered; every pinned dependency has a line in `docs/deployment/dependencies.qmd` (a test fails otherwise) | D-1109, D-1092 |
| Downloads | `curl` first, then PowerShell (Windows), then Python (IPv4 first, a time limit for each step, no keyboard input, the proxy of the computer); every file has one source, the maker's own site, with a pinned hash and no mirror of ours (D-1119's second source is replaced by D-1127); on failure one plain message names the file, the address and where to put it by hand | D-1119, D-1127 |
| Licences and credit | copyright of the Norwegian Veterinary Institute 2026; the licence texts of every bundled third-party component in every build (`THIRD_PARTY_LICENSES/`); the LaTeX and Chromium licences checked; the recorded source of every shipped dataset and credit for third-party data | D-1085, D-1086, D-1107, D-1087, D-1090 |
| Container | configuration and folders come from outside; the image on Docker Hub and GHCR with plain instructions (rootless, Apptainer, Windows, macOS, Linux); it runs only its own Python (isolated, `-I`); Apptainer by conversion; automated tests of the container builds. The image is built from the same list of files and the same locked libraries as the zip, the base image is pinned by its digest, the process runs as a user that is not root, it listens on `0.0.0.0` inside the box and the person who runs it keeps it private by publishing on `127.0.0.1` of the host, and it adds the missing demo recipe files at start without overwriting any; under Apptainer the box uses the computer's network, so the start command says `--host 127.0.0.1` | D-1075, D-1079, D-1080, D-1081, D-1084, D-1083 |
| Repository and documentation | building and testing on GitHub Actions of the public fork; document links point to the owner's fork (task `REPO-LINKS-MIGRATE-1`); the documentation book is built at each merge into main and published on GitHub Pages of the fork; changes are brought to the institute repository (task `UPSTREAM-SYNC-1`); the GitHub workflow only after local tests; packaging may start | D-1070, D-1072, D-1073, D-1074, D-1094, D-1071 |
| The book inside the app | one book, one "Full Documentation" link opening its root in a new tab, beside the short per-workspace help (two independent buttons); the book is rendered at release time, never at run time (`docs/_site`, `output-dir: _site`), and a deployment that skipped the render shows no link (fails closed); the book works offline | ADR-096 |
| Galaxy and a proxy | Galaxy runs the app as an interactive tool on its own sub-address; running under a sub-path is not needed now (built later if cheap); the documentation link works behind a proxy (bundled book linked relatively, the online book linked as well) | D-1099, D-1097 |
| Names, paths and messages | Info panels keep their keys as written; the lineage diagram fits; `[WARN]` lines go to the log file only | D-1114, D-1116, D-1117 |
| How it is tested | a stage is a small tested deployment; fixes come from the sandbox tests; one system is tested at a time and questions to Eve go by push and calendar; issue 90 is closed only when the tests pass and the deployment is proven | D-1103, D-1108, D-1111, D-1089 |

**How the tester's way is shaped** (`release_howto.qmd`; user book, not a decision of its own): the build lays out the zip from `release/profile.toml` and the locked libraries `uv.lock`; the documentation is shipped as HTML and served at `/docs/`; Python runs isolated and the smoke tests start the release on a computer made hostile on purpose (decoy libraries and decoy browsers first on the path) and fail on any file outside the release; the CI workflow builds and smoke-tests both zips and the image and publishes nothing by itself; sandbox tests on clean Windows and Linux machines test what a colleague meets before a release goes out. A session refuses another polars or plotnine version, so a new library version is a decision to test again. The install tests cannot test AppLocker, WDAC, antivirus, SmartScreen or a proxy; macOS is not built or tested; the full zip is large and starts slowly the first time (those are statements of the how-to, not decisions).

## 10. The deployment specification (decided; the key list is not built)

Eve ordered one written deployment specification that covers every case, with a machine-readable list of keys like the recipe specification: for each key its meaning, allowed values, default, who sets it, which code reads it, which screen shows it, and the options per use case (D-0413, D-0417); it is built on the named places with an access word (D-0418). The table below is what the decided lines say; none of it replaces the keys of section 2.3. The state is "decided" unless a file says "built".

| Point | Decision | Built state |
|---|---|---|
| Where the page lives | a deployment specification next to the recipe specification, its keys beside `recipe_spec.yaml` in `libs/utils` (reading of the review session, D-0418) | not built: `libs/utils/src/utils/recipe_spec.yaml` exists, no deployment key list found; task `DEPLOYMENT-STANDARD` is on HOLD for D-0413, D-0418, D-0425 |
| The same recipe name in two places | identical content is one entry listing both places; different content under one name is refused naming both places (D-0424) | the check of two recipes with one id exists as a script (`assets/scripts/check_recipe_ids.py`, `rules_toolchain.md`); not verified in the app |
| Default data paths of shipped recipes | examples only; a deployment without that place lets the user select the data; where the user cannot select data and the declared data is absent the opening stops with a plain reason (D-0425, D-0426, D-0427) | overtaken in practice by D-0967 (a recipe names no data file); not marked in the ledger (Proposed ledger marks) |
| "Mine" without a login | what is saved is user associated; a shared place exists only if the administrator allows a shared folder; one copy of the app per person is sufficient for now, with a warning in the documentation (D-0429, D-0430); private recipes are the user's own responsibility (D-0431) | the user place is `user_data`; the documentation warning was not checked |
| Replacing a data file | **replaced in form.** Standing of D-0434: the data the user analyses is the user's own business and the app writes only where the user can write. The confirmation and the dated copy of D-0432 were withdrawn as decided (D-0433) and the "no copy" part of D-0434 is replaced by D-0720 (the app keeps a copy of an upload) and D-1034 (the copy lives in the session's own folder) | built as sessions with their own data copies (`session_register.md`); not re-checked here |
| Bundle import | the user saves under a new name; what the app does is separated from the user's own file system (D-0435) | an imported bundle is its own session (HOME.md, session_register.md) |
| Order of the change to the named places | one pass per file kind, no reader that accepts old and new keys together (D-0436) | done for the three locations; old keys refused |
| Access words | read, or read and write; no separate word for a replacement; read protects the consortium recipes; write is in the user directory; a warning when a file name exists, the user deletes the file or chooses a new name (D-0437) | not found as a key (the names `read`/`write` are not in the deployment keys) |
| Upload and write test | the browser upload is OFF unless the deployment declares a place; the write test at start is off by default and has a security check (the test file may not be tampered with, is not executable) (D-0439, D-0440, D-0441) | not built (Built differs 6, `202612_demo_deployment.yaml:14-19`) |
| The naming convention of recipes | DROPPED (D-1552, 2026-12-19; was: applied at load, D-0441, D-0437); nothing is checked | not applicable |
| When a place is listed again | when a recipe is selected; a normal interactive user decides with the dates (D-0442) | the recipe list is read at start; HOME's recheck is explicit (ADR-107) |
| Fonts | the specification holds an optional list of the font family names a deployment needs, checked at start (D-0443, option A as the review session reports it) | not found in code (text search of `bootloader.py`, `connector`) |
| PyPI | maybe, deferred (D-0441) | not built |
| Static deployments with several data files fetched every week | a study order (D-0428) | the `pipeline_data` file is the built answer for a pipeline (D-1007); the weekly-refresh case is not stated |
| Use cases are options | container, GitHub install, later PyPI, Galaxy and IRIDA, Posit Connect, local; where recipes and data are read and written (D-0413) | sections 2.5 and 9 |

The deployment launch model (the launch command decides what runs; a way to test an installed app on a new system before production) is a study: D-1031, task `DEPLOYMENT-MODEL-REVIEW`; D-1041 (a template list for the other deployments) is an agent reading and PROVISIONAL.

## Settled by Eve

| # | Point | Decided in | Where it is here |
|---|---|---|---|
| 1a | The three names, one rename pass; `blueprint_enabled` alone | D-0006, D-0007 (ADR-091, ADR-092) | 2.1, 3.1 |
| 1b | No code compares an app features name; positive inclusion; the slot registry; the fatal cascades of Group D | **no ledger line** (ADR-053, ADR-071, ADR-073, ADR-077; D-0011 and D-0018 cover the sidebars and the audit cascade only): a proposed mark below | 3.1, 4, 6 |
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

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Slot list (rules line 405): `workspaces.<ws>.<side>_sidebar.panels`
- Right sidebar structural exclusion (rules line 455): `bootloader.get_sidebar_config("home", "right").visible`
- audit_stack | t3_sandbox_enabled | home right | T3 audit trail panel + (rules line 469): `ui.TagList`
- Freestanding (rules line 471): `gallery_viewer.build_sidebar_ui()`
- Freestanding (rules line 473): `WrangleStudio.build_sidebar_ui()`
- test_lab_decisions | test_lab_enabled | test_lab right | The decisions of the open tool, with Undo (TL9b) - (rules line 479): `panels: [{type: test_lab_decisions}]`
- Superseded (2026-11-08, issue #42) (rules line 482): `_build_left_sidebar`, `_build_right_sidebar`
- Bootloader: get_sidebar_config(workspace, side) reads workspaces.<ws> (rules line 487): `get_sidebar_config(workspace, side)`
- home_theater.py: _build_left_sidebar(workspace_key, open_panels) and _ (rules line 488): `_build_left_sidebar(workspace_key, open_panels)`, `_build_right_sidebar(workspace_key)`, `right_sidebar_content_ui()`, `sidebar_tools_ui()`
- Freestanding panels (left side only, issue #42) (rules line 489): `_build_left_sidebar`, `_left_freestanding_renderers`, `nav_accordion`, `sidebar_tools_ui()`, `ui.accordion_panel()`
- The app's own redraw of the HOME left sidebar keeps what the user has (rules line 490): D-0502, `_active_space`, `_build_left_sidebar`, `_left_memory`, `app/modules/sidebar_open_panels.py`, `input.nav_accordion`, `open_panels_after_redraw`
- Each workspace keeps its own outer wrapper class and empty-state fallb (rules line 491): `_build_right_sidebar`
- ui.py: reads bootloader.get_sidebar_config("home", "right").visible fo (rules line 492): `bootloader.get_sidebar_config("home", "right").visible`
- Mandatory (rules line 514): `{column, op, value}`
- Gatekeeper rule (rules line 520): `audit_add.can_add`
- Defined in app features files: config/app_features/<app_features_id>.y (rules line 910): `Web Demo (web-demo)`, `config/app_features/<app_features_id>.yaml`

**From `rules_ui_dashboard.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Left Sidebar (rules line 24): `workspaces.<ws>.left_sidebar.panels`
- Filter behavior unchanged (rules line 28): `workspaces.home.left_sidebar.panels`
- Right Sidebar (rules line 30): `workspaces.<ws>.right_sidebar.visible`
- App features file flags (rules line 54): `config/app_features/<app features>.yaml`
- Pipeline app features files are always production-mode (rules line 63): `data_analysis_recipe_selector.visible=false`, `testing_mode=false`

**From `rules_app_features_flags.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- no app code calls is_enabled("data_import_panel_visible") (rules line 152): `is_enabled("data_import_panel_visible")`
- Exploration and Audit (D-0016, D-0019, D-0179, D-0310, D-0327; built 2 (rules line 45): `home_theater._applied_for_view`
- Filters accordion absent (rules line 53): `bootloader.is_enabled("interactivity_enabled")`
- Column selector absent (rules line 55): `home_col_selector_ui`, `ui.div()`

## Open for Eve

Checked under D-1262: for each point, the ledger (relation fields and the superseded section), `tasks.md`, the archive files, the commit messages of the design files, the handoffs, `tmpAI/agent_channel.md` and the design and study files. Only a real conflict between records that no ledger line answers is listed here; what waits for a study, a task or an order of work is under "Planned or waiting".

None.

## Planned or waiting

Items that Eve has scheduled or that wait for a study; none of them is a decision to take now.

| # | Item | Waits for | Source |
|---|---|---|---|
| 1 | Her targets for the sets (renames, which sets have which parts; section 3.3) | the configuration review just before her own testing of HOME and BLUEPRINT | `home_audit_reading_guide.md` section 0c (her targets, not a ledger line); D-0303; task `CONFIG-REVIEW-1` (`tasks.md:277, 919`) |
| 2 | The write test at start and the upload place a deployment declares | the order of work: `WRITE-TEST-AT-START` (`tasks.md:1063`, not started; its security check is done: safe to offer with conditions); `DEPLOYMENT-STANDARD` (HOLD) | D-0439 to D-0441 (decided); `202612_demo_deployment.yaml:14-19` |
| 3 | How a deployment says it is shared (`users`, `backends`) | the deployment and configuration study; the multi-user study when there is capacity | D-0686, D-1157 |
| 4 | The deployment specification and its machine-readable key list (section 10) | the build of it: the specification itself is decided, the key list lives with the recipe specification (D-0418) | D-0413, D-0417, D-0418; task `DEPLOYMENT-STANDARD` |
| 5 | The audit policy block (threshold, minimum group size, minimum reason, initials required) | HOME's open question of the same name | `home_audit_steps.md:659` D7; HOME.md "Open for Eve 5" (trimmed list D1 to D14, D-1264); HOME.md section 23 says it would belong here |
| 6 | Which app features files carry BLUEPRINT, its edit flag and its helper flag, now that a first version goes into the app | the configuration review, which is planning work: D-0942 (only the developer deployment loads BLUEPRINT, PROVISIONAL) and D-1166 (a first version goes into the app) are both decided and do not conflict; the release file has it off (`release/app_features_release.yaml:10-13`), `standalone`, `developer` and `qa` have it on; TEST_LAB is settled (D-1158, D-1185) | task `CONFIG-REVIEW-1` (`tasks.md:919`) |
| 7 | Where a relative `branding` path starts (`theme_css`, the logo, the tab icon): the folder the app is started from, as built, or `project_root`, as `locations` do | a decision | the files of the app itself are found from the app's own folder (section 4, built 2026-12-30; ADR-091 gap 2) |

## Built differs

| # | Where | Decided or documented | Built |
|---|---|---|---|
| 1 | `runtime.python_interpreter` | D-0263: removed from the five files and from `rules_runtime_environment.md` section 5 | still in `local.yaml`, `web-demo.yaml`, `demo-vetinst*.yaml`, `retest.yaml`, `pipeline_test.yaml`, `cgmlst_full_default.yaml`, `202612_demo_deployment.yaml`, both templates; `bootloader.py:1143-1149` `get_python_path()` has no caller; `utils/path_expansion.py:16` lists the key; the rules file section 5 still says the path "MUST be defined in the deployment file" |
| 2 | `default_app_features` absent | `deployment_guide.qmd:87`, `connector.qmd:90`, `ui_app_features.qmd:340-348`: an app features selector or a fallback to `pipeline-static` | fatal error at start (`bootloader.py:217-233`; ADR-091 point 3) |
| 3 | Unknown panel type | ADR-073 rule 6: error | printed warning only (`sidebar_validator.py:167`); `_WORKSPACE_GATE_FLAGS` unused (`:24`) |
| 4 | Absolute `locations` path | `connector.qmd:117`: forbidden, all sub-paths relative to `project_root` | a path under `locations` that is absolute is used as it is (D-1225 table of `workspace_standard.md`; `libs/connector/src/connector/filesystem.py`) |
| 5 | Allowed-key lists | D-0412: deployment and app features files get a list of allowed keys and an unknown or old key is refused | only retired and renamed keys are refused (`renamed_keys.py`); no unknown-key check found by text search |
| 6 | Write test at start | D-0440, D-0441 | not found in `bootloader.py`, `app_root.py` or `libs/connector/src` (text search); the demo file says NOT built; task `WRITE-TEST-AT-START` (`tasks.md:1063`) is not started |
| 7 | The release set | D-1158, D-1166: TEST_LAB and a first BLUEPRINT go in | `release/app_features_release.yaml:10-13` all four off; `release/profile.toml` excludes the BLUEPRINT sidebars (TEST_LAB's library and sidebars ship); `202612_demo_deployment.yaml:31-37` locks them off |
| 8 | Names of the sets | targets of 2026-11-12 (section 3.3) | old names; not a decision |
| 9 | `users`, `backends` | D-1157: declared by a deployment | built on branch task/bp-s16c, not on dev (`app/shared/helper_deployment.py`) |
| 10 | Stale records | `CONFIG-CACHE-LOCATION-1` (tasks.md:280) asks to decide `cache`; D-0731 removed it | the task is open |
| 11 | Docs that still say the older thing | `ui_app_features.qmd:86-92` the 3-way export scope (removed by D-0292); `:380, :386` "export individual graphs" and "cloning examples" (the Gallery clone is removed, ADR-093); `:453-460` sidebar file names (`home_static_left`, `home_advanced_left`, ... are not the files: the eight real names are in section 4); `:233-244` lists five files; `deployment_guide.qmd:17, 266` "four" contexts and locations; `:236-242` five sets; section 1.3 has the `irida` row after a paragraph | user-book text, updated by a docs task, not here |
| 12 | IRIDA | `deployment_guide.qmd:80`, `connector.qmd:207-218` describe a download | `fetch_data()` raises `NotImplementedError` (stated in `deployment_guide.qmd:141-145`) |
| 13 | The vestigial flag `data_import_panel_visible` | `rules_app_features_flags.md` at dev 4122f00f, lines 150-154 (the passage is moved to this page): all eight files declare it and `_FEATURES_DEFAULT_TRUE` lists it; task `LEGACY-DATAIMPORT-FLAG-1` | no yaml file and no code holds it (text search of `config/`, `app/`, `libs/`); `_FEATURES_DEFAULT_TRUE` is `{"show_app_features_badge"}` (`bootloader.py:1087`): the rule text was stale and is removed from the rule file (D-1260) |
| 14 | Panel names in the rules and the docs | `rules_ui_dashboard.md:29` right panel types `notification_log`, `blueprint_logic`; `:33` `gallery_search`; `ui_app_features.qmd:476-490` also `blueprint_nav`, `export` "with scope toggle" | none of `blueprint_logic`, `blueprint_nav`, `gallery_search` is a key of `PANEL_REGISTRY` (`sidebar_registry.py:22-130`, text search); `notification_log` sits in the left list of every workspace (D-0011), each panel with its own lines only (D-1412) |
| 15 | IRIDA key | ADR-048 section 3 and the connector: `irida.project_id` | the template (`config/deployment/templates/deployment_template.yaml:92`), `deployment_guide.qmd:75`, `connector.qmd:104` and `docs/troubleshooting/index.qmd:497` write `data_analysis_recipe_id` (a blind word rename); nothing reads it. The text is stale; no choice for Eve unless she wants the other name <!-- audit:allow-old-word --> |
| 16 | Old export flags | ADR-091 point 7, `rules_legacy_management.md`, D-0407: an old name is refused with the new name; no shim without a removal plan | `bootloader.py:1015-1024` maps `export_bundle_enabled` and `export_graph_enabled` to `export_enabled` silently (`renamed_keys.py:70-73` refuses the other old flags) |
| 17 | Missing `!include` target of a sidebar file | ADR-073 rule 6: ERROR, blocks the start | a printed warning and an empty config (`bootloader.py:986-988`) |
| 18 | A flag missing from an app features file | validator Rule 3 | only a printed warning, and the flag is read as False (`app_features_validator.py:83-88`); `show_app_features_badge` defaults to true |
| 19 | The helper's `full_sample` gate | ADR-076 section 4: `full_sample` set only by a developer's deployment | the parameter exists (`agent_context.py:229-242`); no gate that limits it to the developer sets found in `app/` or `libs/` (text search) |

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
| `interactivity_enabled` is the master gate of Group B (it gates "Table to view", the Filters panel and the column chooser); the old question "retire it or keep it as an alias" is answered by the built state | the old guide's open question; D-0016, D-0310 name the data choice and the audit, not the flag |
| No code compares an app features name; `bootloader.is_enabled(flag)` is the only flag check (ADR-053) | no ledger line states ADR-053 |
| The air-gap and positive-inclusion rules: no external network dependency, a module that is off is never created (ADR-071, rules 1 to 5) | no ledger line states ADR-071 (the security note of its header is Eve's, 2026-11-15, D-0064, D-0273) |
| The sidebar slot registry: two layers, per workspace, `!include` of shared files, the validator severities (ADR-073 rules 1 to 6) | D-0011 covers only the unification of the sidebars; no line states the registry rules |
| The fatal cascades of Group D: a flag that needs `blueprint_enabled` is refused at start, never rewritten (ADR-077) | D-0018 covers only the audit cascade |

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
| `.claude/rules/ui_implementation_contract.md` section 11 (old; now sections 2 to 4 of this page) | `ui_implementation_contract.md` |
| `CLAUDE.md` section 8 | `CLAUDE.md` |
| `.claude/rules/rules_runtime_environment.md` sections 2 and 5 | `rules_runtime_environment.md` |
| `.claude/knowledge/architecture_decisions.md` (ADR-031, 048, 052, 053, 054, 070, 071, 073, 077, 078, 081, 088, 091, 092, 094, 096, 107, 076) | `architecture_decisions.md` |
| `docs/deployment/deployment_guide.qmd`, `release_howto.qmd`, `portable_release.qmd`, `container.qmd`, `dependencies.qmd`, `_tester_guide.md` | `docs_deployment.md` |
| `docs/reference/environment_variables.qmd`, `docs/workflows/connector.qmd`, `docs/workflows/ui_app_features.qmd`, `config/deployment/README.md` | `docs_reference_and_workflows.md` |
