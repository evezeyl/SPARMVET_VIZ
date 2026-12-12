# Checklist: `docs/reference/environment_variables.qmd`, `docs/workflows/connector.qmd`, `docs/workflows/ui_app_features.qmd`, `config/deployment/README.md`

**Complete: yes for `environment_variables.qmd`, `connector.qmd` and `config/deployment/README.md` (read in full); `ui_app_features.qmd` read at all headings and in these ranges: 15-148, 150-250, 251-294 (the shipped `developer.yaml` as an example, not re-compared), 324-473, 474-510; the section 511-521 (adding a panel type, developer guide) read as headings only.** None of the files is edited; the user book text stays. "The page" is `.claude/design/app_features_scoping_guide.md`.

## `docs/reference/environment_variables.qmd` (224 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 5-14 | Purpose; the two start lines the bootloader prints | design: copied to section 5; the text is user book, stays |
| 20-32 | Reference table: `SPARMVET_DEPLOYMENT`, `_APP_FEATURES`, `_DATA_ANALYSIS_RECIPE`, `_PIPELINE_DATA`, `_USER_DATA`, `_RECIPES_DIR`, `_GALLERY_DIR`, `_HOST`, `_PORT`, `_CONNECTOR` (removed), `_IRIDA_TOKEN` | design: copied to sections 2.1, 2.2, 2.4 and 2.5; the table stays in the user book |
| 36-53 | Deployment resolution chain and who uses each level | design: copied to section 2.2 |
| 57-71 | App features resolution: kwarg, variable, `default_app_features`, else `ValueError` and refuse to start; production sets `default_app_features`; CI sets `qa` | design: copied to section 2.2 (the error class is `DeploymentError`) |
| 75-118 | App features path resolution: a path or a shortname; a custom file may live anywhere; `ui_label` is the name; Galaxy per-pipeline wrappers | design: copied to section 2.2; the commands: user book, stays |
| 120-145 | Quick reference launch commands | user book, stays |
| 147-161 | `default_app_features`, `default_data_analysis_recipe`; each choice overridable; the empty choice always first; data checked when chosen | design: copied to section 2.2; the HOME behaviour: HOME.md section 3 |
| 163-170 | `listed_data_analysis_recipes` (D-0872): narrows the list; unknown name stops; default must be listed | design: copied to section 2.3 |
| 172-177 | `app_features_override` | design: copied to section 2.3 |
| 179-186 | `branding` (`theme_css`, `banner`, `show_recipe_name`) | design: copied to section 2.3 |
| 188-197 | Folders, address and port (D-1096, D-1101, D-1118): variable beats file; locks; `raw_data` removed | design: copied to section 2.4 |
| 198-200 | Paths with `~` and `${VAR}`; a variable not set stops the app; each person gets own folders, not each web user | design: copied to section 2.4 |
| 202-208 | `pipeline_data` (W6) | design: copied to section 2.5 |
| 210-216 | `data_lookup` removed (W5, D-0968) | design: copied to section 2.3 (refused key) |
| 218-224 | Related documentation links | user book, stays |

## `docs/workflows/connector.qmd` (269 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 19-23 | `config/deployment/` renamed from `config/connectors/` (Phase 23-A); the fallback `testing/deployments/local.yaml`; the template | design: copied to section 2.1 |
| 27-36 | What is a deployment: where, which recipe, who, what kind; one image plus one deployment is one instance | design: copied to sections 1 and 9 |
| 40-59 | The four-level resolution chain; the level logged | design: copied to section 2.2 |
| 63-76 | Required fields: `deployment_type`, `project_root` (absolute base), three `locations` | design: copied to section 2.3 |
| 78-97 | Optional fields: no name key; `default_data_analysis_recipe` ("if absent the selector appears when shown, else the app stops"); `default_app_features` ("if absent: selector (developer) or fall back to pipeline-static"); `runtime.python_interpreter` | design: copied to section 2.3; the `default_app_features` absent line and `python_interpreter` are stale (Built differs 2 and 1) |
| 99-107 | IRIDA block | design: copied to section 2.3 and 9 |
| 109-117 | What does not belong in a deployment (tokens, feature flags, wrangling logic, user preferences, absolute paths inside `locations`) | design: copied to section 2.3; the absolute-path row is stale (Built differs 4) |
| 121-133 | The three locations in detail; the permission model | design: copied to section 2.4 |
| 137-145 | Deployment type `filesystem`: no special behaviour, `fetch_data()` is a no-op | design: copied to section 9 and 5 |
| 147-160 | The connector lifecycle at start (ADR-048 section 11); `get_location` reads the resolved output; class-level cache | design: copied to section 5 |
| 165-195 | `pipeline_data` (W6): the file's form, the variable, copy into the session with no question, all or none, no fallback, sessions; the table of which deployment sets it | design: copied to section 2.5; the table of deployments: section 8 |
| 197-199 | `data_lookup` removed | design: copied to section 2.3 |
| 201-205 | `galaxy` type: a thin wrapper over the filesystem; env vars not consumed | design: copied to section 9 |
| 207-218 | `irida` type: token from the environment, download into `local_cache` | design: copied to section 9 (not built) |
| 220-235 | Data ingestion control at deployment level: `app_features_override: {data_ingestion_enabled: false}` | design: copied to sections 2.3 and 3.1 |
| 237-248 | Developer reference: components table (`Bootloader`, `FilesystemConnector`, `IridaConnector`, `GalaxyConnector`, `get_connector`) | design: copied to section 5 (the connector library); the file paths stay in the user book |
| 250-255 | Relationship to ADR-031, ADR-048 | dropped: relations |
| 257-269 | Dev fallback `local.yaml` (`testing/recipes/`, `USER_DIRECTORY/`, `assets/gallery_data/`) | design: copied to section 2.3 and 8; the example stays in the user book |

## `docs/workflows/ui_app_features.qmd` (521 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 15-21 | What is an app features: who is this user and what access; not which data; fully independent of the deployment | design: copied to sections 1 and 2.2 |
| 25-40 | The eight files: ids, display names, intended users; the five production sets are ordered, the demos are independent | design: copied to section 3.2 (the intended uses); the display names are in the files (`ui_label`) |
| 46-61 | Core UI access table by set | design: replaced by the matrix 3.2 (the table omits demo and qa; "Gallery browser" only developer is stale: standalone has it) |
| 63-73 | Right sidebar visibility by set | design: copied to section 4 (as built `standalone`, `qa` visible) |
| 75-92 | Left sidebar content by set; the note on the export scope (a 3-way toggle) | design: the panel gating is section 4; the 3-way scope is stale (D-0292; Built differs 11) |
| 96-108 | Feature flag dependencies, Group A | design: copied to section 3.1 |
| 109-148 | Group B: the mode and the data choice; the audit and comparison go together (D-0018); soft cascade when interactivity is off | design: copied to section 3.1; the screens: HOME.md section 22 |
| 150-159 | Group C: the right sidebar | design: copied to section 4 |
| 161-171 | Group D: ingestion; `metadata_ingestion_enabled` semi-independent | design: copied to section 3.1 |
| 173-187 | Group E: developer features; `blueprint_enabled` the one gate; edit and agent flags fatal | design: copied to section 3.1 and 7 |
| 189-209 | The `blueprint_agent:` block and the backends table; `qa` always disabled | design: copied to section 3.1; the backends: BLUEPRINT design |
| 211-229 | The dependency summary table (soft vs fatal) | design: copied to section 3.1 |
| 233-248 | App features configuration files (lists five files) | design: copied to section 3.2 (eight files; the list is stale) |
| 251-294 | The shipped `developer.yaml` as the example | user book, stays (the file itself is the source) |
| 295-322 | The `blueprint_agent` comment block (reserved keys, task CONFIG-AGENT-BACKENDS-1) | design: copied to section 3.1 |
| 324-336 | `theme_css` of a deployment | design: copied to sections 2.3 and 4 |
| 340-350 | How the active app features is selected: `default_app_features`, then a UI selector, then the fallback `pipeline-static` | stale: the bootloader's order is the variable, then `default_app_features`, then an error (Built differs 2) |
| 354-367 | What goes where: the table; ingestion is the jointly controlled feature | design: copied to section 2.2 |
| 371-395 | What each set means in practice | design: copied to section 3.2 (the intended uses); some sentences ("export individual graphs", cloning examples) are stale (Built differs 11) |
| 399-436 | Sidebar configuration (ADR-073): structure in the file | design: copied to section 4 |
| 437-447 | Two-layer resolution | design: copied to section 4 |
| 448-472 | Shared sidebar configs by `!include`; file names | design: copied to section 4 (the file names listed are not the real ones: Built differs 11) |
| 474-491 | Built-in panel types table | design: copied to section 4 (the table lists names not in the registry: Built differs 14) |
| 492-499 | Sidebar visibility; auto-hide | design: copied to section 4 |
| 500-510 | Validation: `scripts/validate_app_features_config.py --app-features ...` and `--all --strict` | design: copied to section 4 |
| 511-521 | Adding a new panel type (developer guide) | user book, stays (read as headings only) |

## `config/deployment/README.md` (126 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 1-5 | What a deployment is; one image plus one deployment | design: copied to section 9 |
| 7-25 | Directory layout; `testing/deployments/` files; the recipes, data and branding in `testing/` (D-0801); which recipes HOME offers; `listed_data_analysis_recipes` | design: copied to section 8 |
| 27-38 | Deployment resolution order and the log line | design: copied to section 2.2 |
| 40-51 | Creating a new deployment; the three required location keys; `cache` and `raw_data` removed and refused | design: copied to sections 2.3 and 2.4 |
| 53-61 | The demo deployment of December 2026; the start command; not built: upload place, write test; no `locations.logs` | design: copied to sections 2.5 and 8 |
| 63-78 | Branding and the name of a deployment; old banner keys refused | design: copied to section 2.3 |
| 80-86 | Deployment types table | design: copied to sections 2.3 and 9 |
| 88-122 | Posit Connect deployment: wheels into `pkgs/`, the template, the entry point `app/src/main:app`, the two variables, what `bundle_connect.sh` does, `requirements-connect.txt` | design: copied to section 9 (the design statement); the commands stay in the README (user book) |
| 124-126 | Full schema reference pointer | dropped: a pointer |
