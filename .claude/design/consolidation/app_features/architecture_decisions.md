# Checklist: `.claude/knowledge/architecture_decisions.md` (the ADRs about deployment and app features)

**Complete: yes, for the points that belong to this topic. ADR-048, 053, 054, 070, 071, 077, 088, 091, 092 and 107 were read point by point; for ADR-031, 052, 073, 076, 078, 081, 094 and 096 I read the headings, the numbered points and the first lines of each, which is enough for the rows below; rows marked "belongs to" were not read in depth.** The ADR log is a record: entries are NOT changed or deleted by this task (D-1259 removes the log in a later step, after its content is in the design documents). "The page" is `.claude/design/app_features_scoping_guide.md`. HOME's checklist (`../home/architecture_decisions.md`) already covers the screen parts of ADR-038, 044, 052, 053, 071, 073, 077, 094 and 107; the app features parts are here.

## ADR-031 Data tier, session persistence and path authority (lines 410-424)

| Line(s) | Element | Disposition |
|---|---|---|
| 412-413 | Stale notes: Location 5 gets no cloned recipes (ADR-093); `decision_hash` deprecated (ADR-101) | dropped: history |
| 417-419 | Path Authority: connection paths, script agency and runtime environments live in connector configuration, never in code | the page section 2.4 (paths from the deployment through the connector, `get_location`); the words "connector configuration" are replaced by "deployment" (D-0006) |
| 420-424 | Five locations: Raw, Manifests, Tiers 1 and 2, User and Tier 3, Gallery | replaced by the three locations of D-0731, D-1055, D-1102: the page section 2.3; Tiers 1 and 2 are stored in `SPARMVET-VIZ_APP/tables` (data_engine.md) |

## ADR-038 Contextual sidebar masking, focus mode (lines 512-521)

| Line(s) | Element | Disposition |
|---|---|---|
| 512-521 | The Gallery left sidebar shows only its own panel (focus mode, no Import or Session) | the page section 4 (a slot list; `gallery_info`, `gallery_main`); HOME checklist rows cover the rest |

## ADR-044 Right sidebar visibility (lines 811-851): the flag part only

| Line(s) | Element | Disposition |
|---|---|---|
| 821-829 | The right sidebar hidden entirely for the two lowest sets; the layout column removed, not CSS-hidden | the page section 4 (`visible: false`; as built also demo-vetinst and web-demo) |
| other lines | audit stack contents | belongs to HOME (HOME checklist) |

## ADR-048 Multi-system deployment architecture (lines 1041-1256)

| Line(s) | Element | Disposition |
|---|---|---|
| 1043-1046 | Status, context: four contexts, one Docker image | the page section 9 |
| 1050-1056 | 1. `config/connectors/` renamed `config/deployment/` | built (`config/deployment/` exists): the page section 2.1 |
| 1060-1069 | 2. Four deployment contexts, how config is communicated, "all contexts run the same image"; env var `SPARMVET_PROFILE`, `profile.yaml` | the page section 9 and 2.2; the names are replaced (`SPARMVET_DEPLOYMENT`, `deployment.yaml`: ADR-091); Posit Connect added later (section 9) |
| 1073-1110 | 3. Deployment profile schema: `deployment_type`, `deployment_name`, `default_manifest`, `default_persona`, `project_root`, five `locations`, `irida` block, `runtime.python_interpreter`; required and optional fields | the page section 2.3, with replaced names: `deployment_name` removed (D-0479), `default_manifest` is `default_data_analysis_recipe`, `default_persona` is `default_app_features`, three locations (D-0731, D-1102), `python_interpreter` removed by D-0263 (Built differs 1) |
| 1114-1137 | 4. The four-level resolution chain; logged at start | the page section 2.2 (built; the file names `deployment.yaml`) |
| 1141-1163 | 5. The connector library: `base.py`, `filesystem.py`, `irida.py`, `galaxy.py`; interface `resolve_paths`, `fetch_data`, `get_manifest_path`, `get_default_persona`; "after `fetch_data()` every path is local" | the page sections 2.3 and 5 (`libs/connector`: `get_connector`, `fetch_data`, `resolve_paths`; the two getters are not in the interface now: not verified); IRIDA fetch not built |
| 1167-1173 | 6. Multiple pipelines, one image: one deployment per pipeline, or a shared server with the selector | the page section 9 (institutional server) |
| 1177-1185 | 7. Manifest selection table: dedicated deployment hides the selector; general server shows it; lower sets never see it | replaced by ADR-091 point 3 and D-0765/D-0767: the page section 2.2; the selector is a flag of the app features file |
| 1189-1197 | 8. IRIDA: REST only; token in `SPARMVET_IRIDA_TOKEN`; fetch into `local_cache`; optional POST back | the page section 9 (not built; token assumption unchecked, task CONFIG-IRIDA-CHECK-1) |
| 1201-1208 | 9. Deferred Phase 23 scope: rename, libs, Galaxy XML wrappers, IRIDA, template, admin docs | renamed and libs done; Galaxy wrapper templates and IRIDA: not found (not checked); admin docs: `docs/deployment/` |
| 1212-1217 | 10. Relationship to ADR-031, 004, 003 and the persona templates | dropped: relations; "persona = who the user is, deployment = where it runs" is the page section 2.1 |
| 1221-1235 | 11. Amendment: the connector lifecycle at start (`get_connector`, `fetch_data`, `resolve_paths`), `get_location` reads the resolved output, class-level cache | the page section 5 (built) |
| 1237-1253 | 12. Amendment: `prefer_discovery` strips `source` blocks and finds files by name | replaced by D-0967, D-0968 (no data path in a recipe, no lookup by name) and D-1007 (`pipeline_data`): `prefer_discovery` is refused with its replacement (`renamed_keys.py:20`) |

## ADR-052 Left sidebar restructure and persona template extensions (lines 1479-1592): the app features parts

| Line(s) | Element | Disposition |
|---|---|---|
| 1481-1507 | Status table, deviations (Quarto, `audit_report_enabled`, Export buttons), open work 25-L and 25-M | dropped: implementation record; `audit_report_enabled` does not exist now |
| 1513-1517 | 52-1: the right sidebar container excluded at build time | the page section 4 (ADR-073 rule 5) |
| 1519-1531 | 52-2: `manifest_selector.visible` and `fixed_manifest`; the persona validator checks that a hidden selector has a fixed manifest | the page sections 2.2 and 3.1: `data_analysis_recipe_selector.visible`; `fixed_manifest` left the app features files (ADR-091 point 3); the check "hidden selector needs a named recipe" is a start error in the bootloader (`bootloader.py:791-866`) |
| 1533-1542 | 52-3: `testing_mode`; pipeline sets always production mode | the page section 3.1 |
| 1544-1556 | 52-4: left accordion restructure | belongs to HOME (HOME checklist) |
| 1558-1560 | 52-5: Gallery enabled for the independent set | the page section 3.2 (standalone has Gallery) |
| 1562-1564 | 52-6: "Dev Studio" renamed "Test Lab" | belongs to TEST_LAB |
| 1566-1568 | 52-7: Quarto rendering | belongs to the export format |
| 1570-1578 | 52-8: capability columns `passive_exploration`, `t3_audit` | replaced by D-0016, D-0018 (the page section 3.1; HOME.md section 22) |
| 1586-1592 | Implementation reference | dropped: file list of a finished phase |

## ADR-053 Flag-only gating (lines 1593-1616)

| Line(s) | Element | Disposition |
|---|---|---|
| 1599-1610 | No code compares an app features name; `bootloader.is_enabled(flag)`; the flag `t3_sandbox_enabled`; cascade from `interactivity_enabled`; add a flag before a name check | the page section 3.1; the agent rule stays in `rules_app_features_flags.md:200-222` |

## ADR-054 Bootloader: component architecture and startup contract (lines 1617-1721)

| Line(s) | Element | Disposition |
|---|---|---|
| 1619-1621 | Status; the bootloader is the single authority for deployment resolution, flags, paths | the page section 5 |
| 1625-1634 | 1. Startup sequence (profile resolution, load, connector lifecycle, persona resolution, load and cascade, project discovery) | the page section 5 (names updated; "project discovery" is now the recipe gate: HOME.md section 3) |
| 1636-1647 | 2. Public API table: `is_enabled`, `get_location`, `get_manifest_selector`, `get_testing_mode`, `get_automation_setting`, `persona`, `deployment_level`, `available_projects` | the page section 5 names the stable ones now (`is_enabled`, `get_location`, `get_sidebar_config`, `get_session_import_limits`, `get_session_growth_limits`); the others are renamed or removed (not enumerated here: `bootloader.py` is the source) |
| 1649-1656 | 3. Caching: class-level, keyed by persona and profile path, no invalidation | the page section 5 |
| 1658-1668 | 4. Persona id and file path coupling (known limitation) | replaced: ADR-054 amendment (7) and ADR-091 point 2 (a name is a file in the folder, a path is a path) |
| 1670-1676 | 5. Flag cascade: Group B and C soft; deployment override | the page section 3.1 (`audit_report_enabled` and `export_enabled` are no longer forced: export is independent) |
| 1678-1687 | 6. Startup print contract: two lines at start | the page sections 2.2 and 5; the lines are now `[Bootloader] Deployment resolved ...` and `[Bootloader] App features: ...` (`docs/reference/environment_variables.qmd:12-13`) |
| 1689-1718 | 7. Amendment: the persona may be a file path | the page section 2.2 (a value with `/` or `.yaml` is a path) |

## ADR-055 CSS theme architecture (lines 1722-1746): the deployment part

| Line(s) | Element | Disposition |
|---|---|---|
| 1722-1746 | Externalised stylesheet `config/ui/theme.css`; a per-deployment override layer | the page section 4 (branding belongs to the deployment, `branding.theme_css`); the style rules: `rules_css_style_spec.md` (belongs to HOME) |

## ADR-070 Functionality-first deployment model (lines 2223-2254)

| Line(s) | Element | Disposition |
|---|---|---|
| 2227-2243 | Context: personas read as the primary concept caused confusion; decision: functionality first; consequences for docs | the page section 1 |
| 2245-2251 | Canonical references; the rule going forward: start from the user functionality question | the page section 1 |

## ADR-071 Deployment hardening (lines 2255-2376)

| Line(s) | Element | Disposition |
|---|---|---|
| 2257 | Security in two layers (Eve, 2026-11-15) | the page section 1 |
| 2259-2266 | Status (CDN done; modules and libs pending) and the two principles: air-gap and positive inclusion | the page section 6; status: `server.py` gates the modules (built), `scripts/install_libs.sh` and `VENDOR_MANIFEST.md` exist; the tasks DEPLOY-MODULES-1, DEPLOY-LIBS-1, VENDOR-MANIFEST-1 are not in `tasks.md` (done in effect) |
| 2269-2290 | Rule 1: no CDN; vendored under `app/src/www/vendor/`; the five steps to add an asset; the manifest table | the page section 6 |
| 2292-2318 | Rule 2: no unconditional `define_*_server()` or studio; the forbidden and required patterns | the page section 6 (`server.py:126-127, 200-210, 277, 294, 310`) |
| 2320-2328 | Rule 3: one command installs every library; wheels in production | the page section 6; wheels: the Connect bundle (section 9) |
| 2330-2334 | Rule 4: `VENDOR_MANIFEST.md` kept current | the page section 6 |
| 2336-2358 | Rule 5: cross-panel prohibition and the corollary for cross-module UX | the page section 6 |
| 2360-2373 | Consequences and tasks | dropped: tasks of 2026-05 (see row 2259) |

## ADR-073 Configurable sidebar slot registry (lines 2385-2606)

| Line(s) | Element | Disposition |
|---|---|---|
| 2389-2397 | Context: no per-workspace config; no reorder; right sidebar excluded by a persona name comparison | dropped: history; fixed |
| 2401-2410 | Rule 1: two layers | the page section 4 |
| 2412-2456 | Rule 2: per-workspace configuration | the page section 4 |
| 2458-2484 | Rule 3: `!include` of shared sidebar configs | the page section 4 (eight files) |
| 2486-2549 | Rule 4: `PANEL_REGISTRY`; the panel types; the two amendments of 2026-11-08 (alerts left, all workspaces, freestanding panels) | the page section 4 |
| 2551-2559 | Rule 5: visibility and auto-hide | the page section 4 |
| 2561-2586 | Rule 6: `SidebarValidator` and the CLI script; severities (unknown panel type is an ERROR) | the page section 4; Built differs 3 (a warning only) |
| 2588-2590 | Rule 7: default templates keep the old behaviour | dropped: history |
| 2592-2606 | Consequences and tasks | dropped: tasks of 2026-05 |

## ADR-076 BLUEPRINT AI agent helper (lines 2916-3237): the configuration and gating parts only

| Line(s) | Element | Disposition |
|---|---|---|
| 2932-2955 | 1. Three adapter backends, one protocol | belongs to the BLUEPRINT design (not yet consolidated) |
| 2957-2981 | 2. The `blueprint_agent:` block: `backend` (`claude_cli`, `claude_api`, `local`, `disabled`), `model`, `api_key_env`, `endpoint`, `instructions_file`, `gallery_awareness` | the page section 3.1 (other keys); only `claude_cli` and `disabled` are built (`ui_app_features.qmd:295-299`: the other keys reserved, task CONFIG-AGENT-BACKENDS-1) |
| 2982-3029 | 3. Knowledge architecture (system prompt, dynamic tools, per-turn context) | belongs to the BLUEPRINT design |
| 3030-3062 | 4 and 5. Data visibility toggle; propose-before-apply UI | belongs to the BLUEPRINT design (and D-1143: data is sent only when a test needs it) |
| 3063-3075 | 6. The flag `blueprint_agent_enabled` (Group D), its cascade, default off for scientist sets | the page sections 3.1 and 7; the "forces to false" wording is replaced by the fatal cascade of ADR-077; D-1146 adds the deployment gate |
| 3077-3237 | 7 to 11 and consequences: the creation report, Two-Category Law, deferred points, tool-call mechanism, subprocess isolation | belongs to the BLUEPRINT design |

## ADR-077 Configuration validation discipline (lines 3238-3302)

| Line(s) | Element | Disposition |
|---|---|---|
| 3240-3244 | Notes: partly stale (the audit cascade of D-0018); scope: deployment configuration only, recipe errors are ADR-087 | the page section 3.1 |
| 3246-3252 | Context and decision: silent suppression is the wrong default for new cascades; contradictions are fatal | the page sections 1 and 3.1 |
| 3256-3263 | The rule table: Group B and C soft (legacy); Group D fatal | the page section 3.1 |
| 3265-3279 | Implementation: `_CASCADE_GATES` and `_FATAL_CASCADE_GATES`; Rule 7 error text; the CLI exits non-zero | the page section 3.1 and 5 (the validator is now `AppFeaturesValidator`, `app_features_validator.py:155`); the CLI is `scripts/validate_app_features_config.py` |
| 3281-3286 | Consequences: backward compatible; the soft cascades may be promoted later in a separate ADR | the page section 3.1 (not decided) |
| 3288-3300 | The general principle: halt with a clear error, never guess | the page sections 1 and 5 |

## ADR-078 Diagnostic error discipline (lines 3303-3458)

| Line(s) | Element | Disposition |
|---|---|---|
| 3305-3317 | Status and context: Phase B delivered, Phase C scheduled; the example bare `ValueError` | the page section 5 |
| 3321-3333 | The principle and the three commitments (no bare exceptions at a user boundary; every error names its audience; every error proposes a fix) | the page section 5 |
| 3335-3390 | The `DeploymentError` dataclass fields and the output format | the page section 5 (`app/modules/deployment_error.py`) |
| 3392-3420 | Phasing: Phase B built; Phase C, the sweep of every startup error, `DIAG-*` tasks | the page section 5 (Phase C not found in `tasks.md`; its state is not checked) |
| 3421-3431 | Out of scope: runtime errors go to ADR-079 | belongs to HOME (HOME checklist) |
| 3433-3458 | Consequences and files governed | dropped: file list |

## ADR-081 Deployment palette registry (lines 3730-3800 and following)

| Line(s) | Element | Disposition |
|---|---|---|
| 3742-3766 | The registry file `config/palettes.yaml`; the Bootloader is the only reader (`get_palettes`); the library never reads the file | belongs to `plot_config_cascade.md` (line 154 holds it: the Bootloader reads `config/palettes.yaml`, `bootloader.py:1165`); the page names the file as a deployment-level file in section 8 |
| 3770-3800+ | Construction of the VizFactory, the `plot_defaults.palette` key, scale injection | belongs to `plot_config_cascade.md` |

## ADR-088 Configuration vocabulary, manifest selection and data location (lines 4261-4302)

| Line(s) | Element | Disposition |
|---|---|---|
| 4263-4266 | Status: accepted; amends ADR-048 and ADR-052; not implemented (history; replaced by ADR-091) | dropped: history |
| 4268-4272 | Context: four mismatches (persona word, ignored `default_manifest`, a non-existent startup error, undocumented `prefer_discovery`) | dropped: history; fixed by ADR-091 |
| 4274-4283 | Point 1: the three kinds and the rename; point 2: automated rename | replaced by ADR-091 points 1 and 7: the page section 2.1 |
| 4284-4290 | Points 3 and 4: manifest identity; which manifest opens at start | replaced by ADR-091 point 3: the page section 2.2 |
| 4291 | Point 5: `source.path` is the default data; `prefer_discovery` ignores it | replaced by D-0967, D-0968, D-1007 (the page section 2.5) |
| 4292 | Point 6: the Tier 1 parquet is rebuilt when the manifest or data change | belongs to the data engine (`data_engine.md`) |
| 4293 | Point 7: history is kept; a vocabulary note at the top of the log | dropped: replaced by D-1259 (the ADR log is removed after its content is here) |
| 4295-4302 | Consequences | dropped: history |

## ADR-091 Final configuration names, launch variables, and where each setting lives (lines 4401-4516)

| Line(s) | Element | Disposition |
|---|---|---|
| 4403-4406 | Status: accepted; open points parked; amends ADR-048, ADR-052, ADR-088; implemented on a branch | the page section 2 |
| 4408-4420 | Context: settings in the wrong file; "profile" and "persona" ambiguous; "manifest" overloaded | dropped: history of the names study |
| 4424-4432 | Point 1: the three names and the table | the page section 2.1 |
| 4433 | Point 2: variable values (a bare name is a file; a path has `/` or `.yaml`); one constant prefix; an old variable stops the app | the page sections 2.1 and 2.2 |
| 4434-4442 | Point 3: where each setting lives; the three orders; `fixed_manifest` left; `default_data_analysis_recipe` takes effect | the page section 2.2 |
| 4443 | Point 4: paths accept `~` and `${VAR}`; an unset variable stops the app naming it | the page section 2.4 |
| 4444 | Point 5: "persona" retired | the page section 2.1 |
| 4445 | Point 6: dead and vestigial keys are deleted (`logic_access`, `persona_name`, `data_import_panel_visible`) | the page Built differs 13 (the vestigial flag is gone; the rules text is stale) |
| 4446-4452 | Points 7 and 8: one pass, no hybrid; mechanics (a script, a mapping table approved by Eve) | dropped: the mechanics of a finished pass |
| 4454-4464 | Names considered and rejected | dropped: history of the names study |
| 4466 | External checks (twelve-factor, Hydra, Galaxy) | dropped: the sources behind the decision, kept in the ADR text until the log is removed (a reference, not a rule) |
| 4468-4473 | Open points 1 to 5 (key renames, launcher, general operator lock, agent role, IRIDA assumption) | key renames and the operator lock: decided at the review (row 4484) and built (`app_features_override`); the launcher: not built (D-1031 study); "agent role": belongs to the agent files; the IRIDA assumption: the page section 9 |
| 4475-4480 | Consequences | dropped: history |
| 4481-4487 | Review decisions (Eve, 2026-11-07): the rename scope; "connector" names two things; key renames accepted; unused keys become tasks (`ghost_save.frequency_minutes` deleted, agent keys reserved); stale settings; design files | the page sections 2.1, 3.1 (the connector library keeps its name: section 2.3); the rest: history |
| 4489-4492 | Gaps 1 to 3: recipes folder write access; resources relative to the working directory; branding in the deployment | 1: decided and built (D-1098, section 2.4); 2: open (task CONFIG-APP-RESOURCES-1, the page Open for Eve 8); 3: built (the `branding` block, section 2.3) |
| 4494-4502 | Implementation notes | dropped: history |
| 4504-4513 | Follow-up: the word "project" (`data_analysis_recipe_id`, `data_analysis_recipe_info` panel, `type:` removed, "Deployment palette", `standalone`) | the page sections 2.1 and 4 (the panel name); the rest: history |

## ADR-092 One flag for BLUEPRINT, one identifier for a recipe (lines 4517-4535)

| Line(s) | Element | Disposition |
|---|---|---|
| 4521-4528 | Decision 1: `blueprint_enabled` alone controls the tab, panels, handlers and state; `WrangleStudio` exists when `blueprint_enabled` or `t3_sandbox_enabled`; `developer_mode_enabled` and `wrangle_studio_enabled` retired; tests start every shipped set | the page sections 3.1 and 6 |
| 4530-4532 | Context 2 and decision 2: the file name is the recipe id; `id:` must equal it | belongs to the recipe format document |
| 4534 | Not done: BLUEPRINT selector lists paths; `complex_template` | dropped: tasks of 2026-11 |

## ADR-094 and ADR-107 The recipe gate (lines 4585-4755, 5407-5438)

| Line(s) | Element | Disposition |
|---|---|---|
| 4585-4755 | ADR-094 HOME gates on load; BLUEPRINT manual; runtime failures | replaced in part by ADR-107; the HOME checklist covers it; the page section 5 holds only the pointer |
| 5407-5438 | ADR-107 the gate: structure at start, data when chosen; a wrong file is refused; no periodic check; named default with a bug | belongs to HOME (HOME.md section 3); the page section 5 holds the pointer |

## ADR-096 Ship the full Quarto book with the app (lines 4756-4800 and following)

| Line(s) | Element | Disposition |
|---|---|---|
| 4756-4800+ | One book, one link; two buttons; built at release time, not at runtime; the output directory fixed | the page section 9 (the release builds the book: `docs/deployment/release_howto.qmd`); the buttons belong to HOME |
