# Checklist: pages of `docs/` that describe HOME

**Complete: yes (pass 4: every page the search hit was read in full, section L).** Pass 2 (2026-12-12) covered all 65 `.qmd` files under `docs/` (`find docs -name '*.qmd'`). Method: a grep over every page for HOME words (HOME, Exploration, Audit mode, Table to view, Path of the data, step bar, Confirm and add, Try, Data Import, Export panel, id warning, data preview, Compare, Reshuffle, Filters panel, sidebar, theater, T3, Tier 3, session); every page with a hit was then read at least at the hit lines (see below), and a page with no hit was not read. "Complete" means: every page that the grep ties to HOME is accounted for; section H lists what a grep cannot rule out.

**Read in full (line counts):** `user_guide/audit_pipeline.qmd` 306, `user_guide/system_transparency.qmd` 156, `user_guide/reproducible_plots.qmd` 85, `workflows/dashboard_app.qmd` 101, `appendix/data_lifecycle_theater.qmd` 86, `user_guide/glossary_and_feedback.qmd` 47 (pass 1); `workflows/ui_app_features.qmd` 521, `reference/ui_style_guide.qmd` 385, `troubleshooting/index.qmd` 655, `user_guide/understanding_your_export.qmd` 275, `appendix/FAQ.qmd` 139, `workflows/ingestion.qmd` 48, `foundations/data_tiering_adr.qmd` 39, `appendix/Terminology.qmd` 36, `workflows/user_preferences.qmd` 29 (pass 2).

**Pass 3 (2026-12-12), the remaining ~37 hit pages:** `deployment/container.qmd` 232, `release_howto.qmd` 226, `deployment_guide.qmd` 328, `foundations/reproducibility_hash_schema.qmd` 212, `workflows/blueprint_architect.qmd` 395, `user_guide/good_practice_recipes.qmd` 169, `workflows/developer_workflow.qmd` 104, `foundations/core_architecture.qmd` 120, `workflows/visualisation_factory.qmd` 200, `reference/environment_variables.qmd` 224, `workflows/connector.qmd` 269, `user_guide/blueprint_data_analysis_recipe_authoring.qmd` 471, `user_guide/viz_gallery.qmd` 72, `foundations/reproducibility_same_input_same_output.qmd` 83, `index.qmd` 63 (with `foundations/_sequence_data_flow.mmd`), `front_page.qmd` 20, `appendix/audit_benchmarks_st22.qmd` 75, `viz_factory_components.qmd` 532, `workflows/audit_scripts.qmd` 393, `reference/development_rules.qmd` 237, `deployment/dependencies.qmd` 66, `appendix/transformer_actions.qmd` 1027, `test_lab_rationale.qmd` 51, `workflows/wrangling.qmd` 284, `transformer_integrity.qmd` 202, `test_lab_sdk.qmd` 65, `user_guide/data_literacy.qmd` 62, `reference/testing.qmd` 82, `developer_how_to.qmd` 156, `decorator_testing.qmd` 78, `debugging_pipelines.qmd` 66, `foundations/data_contracts_adr.qmd` 220, `core_architecture_code.qmd` 83, `deployment/portable_release.qmd` 19, `appendix/Standards_yaml.qmd` 293, `Shiny_flavors.qmd` 6, `Libraries_choices.qmd` 10, `AI_and_development_process.qmd` 65. Every one of these pages was read in full, in parts, with the code blocks stripped from the large ones (`transformer_actions` 1027, `viz_factory_components` 532, `blueprint_data_analysis_recipe_authoring` 471, `blueprint_architect` 395, `audit_scripts` 393); the code blocks of those five were scanned with the HOME word list, with no hit. `appendix/AI_and_development_process.qmd` 65 and `reference/developer_how_to.qmd` 156 sit in other folders than first listed. Result: every page with a hit was read in full; the rows are in sections A, B, E, F and K.

**Checked and found to hold no HOME element (0 hits of the word list):** `vision/platform_evolution.qmd`, `user_guide/yaml_101.qmd`, `reference/wrangling_guide.qmd`, `foundations/verification_protocol.qmd`, `appendix/viz_factory_rationale.qmd`, `appendix/Unknowns_and_Expansion.qmd`, `appendix/running_helper_scripts.qmd`, `appendix/python_environment.qmd`, `appendix/External_ressources.qmd`, `appendix/data_types_philosophy.qmd`, `appendix/data_flow_analogy.qmd`, `appendix/DashBoard_Architect_v1.qmd`. Pages from the hit list that turned out to hold no HOME statement: see section F.

Pass 1 (older text of this line, kept for the record): the six main pages and the glossary pages were read in the lines named; the others only by grep. Pass 2 replaced that. 

Method: read `user_guide/audit_pipeline.qmd` (all lines), `system_transparency.qmd` (all), `reproducible_plots.qmd` (all), `workflows/dashboard_app.qmd` (all), `appendix/data_lifecycle_theater.qmd` (all), `user_guide/glossary_and_feedback.qmd` (all), `workflows/ui_app_features.qmd` (the HOME lines found by grep, 35-152 and 374-390), `appendix/FAQ.qmd` (59-90), `appendix/Terminology.qmd` (grep), `user_guide/understanding_your_export.qmd` (grep); then `grep -rn` over `docs/**/*.qmd` for the retired words (sandbox, Yellow node, Apply gate, Send to Audit, plot_scope, preset, aesthetic override, Plot Style). The docs pages STAY (D-1260: the user book follows the design documents). This lists each HOME statement and whether it agrees with `.claude/design/spaces/HOME.md`; a stale statement is a FINDING (page:line, what is stale, which D-number or HOME.md section says otherwise). The session lines of these pages are in `.claude/design/consolidation/sessions/docs_pages.md` and are not repeated, except that `audit_pipeline.qmd` 223 and 225 and `workflows/user_preferences.qmd` 29 are stale there. Only DECIDED lines taken by EVE count; where the code differs from HOME.md this is said.

## A. Statements that agree with HOME.md

| Page and lines | What it says | Disposition |
|---|---|---|
| `user_guide/audit_pipeline.qmd` 5-17 | Mode (Exploration, Audit); "Table to view" in Exploration only; one plot in Audit mode; the right panel follows the item shown | HOME.md section 4, 5, 10, 13 |
| `audit_pipeline.qmd` 25-34 | The audit copy; the original is never touched; steps only added, with a reason | HOME.md section 1, 8 (D-0102, D-0143) |
| `audit_pipeline.qmd` 46-57, 63-83 (one way: Show, stage, Try, reason, Confirm and add) | The one way to create a step | HOME.md section 11, 12 |
| `audit_pipeline.qmd` 59-61, 89-124 | Place as scope; one place on a path; what cannot be chosen; the legend of the map; the tag of a joined table; "built from" | HOME.md section 8, 9 |
| `audit_pipeline.qmd` 128-134 | Table files and audit recipe of an export made in Audit mode | `export_specification.md` (export document); HOME.md section 18 only points to it |
| `audit_pipeline.qmd` 135-153 | How to write a reason | HOME.md section 12 (D-0026: hashtags are a suggested convention) |
| `audit_pipeline.qmd` 155-186 | Join key: drop refused where a later join needs it; filter on a key allowed with a warning | HOME.md section 11 (D-0358, D-0371, D-0861) |
| `user_guide/system_transparency.qmd` 51-91 | Tabs from the recipe; the two tables of modes; "Table to view"; folds kept; the Filters panel | HOME.md section 4, 5, 6, 7 |
| `workflows/ui_app_features.qmd` 109-145 | Group B: mode switch, "Table to view", Compare, the flags and their fatal pairs | HOME.md section 22 (D-0018) |
| `user_guide/reproducible_plots.qmd` 1-81 | The seed, the order of rows, what the export records | plot engine document; HOME.md section 14 mentions the seed pin |
| `appendix/FAQ.qmd` 63, 85, 87 | Exploration filters change only the table viewed; audit steps are always exported; export refused when files changed | HOME.md section 5, 18 |
| `appendix/data_lifecycle_theater.qmd` 6-8, 25, 60, 77, 84-86 | Banner and current-flow box | HOME.md section 10 to 12 |

## B. Stale statements (findings)

| Page:line | What is stale | What says otherwise |
|---|---|---|
| `user_guide/audit_pipeline.qmd:51`, `:65` (the sentence "a drop only on the Result data of a plot"), `:85-87` ("Dropping columns": "With the Result data (T3) of a plot shown") | A column drop is tried only at a plot's Result data | HOME.md section 11 "A drop at every tier" (D-0878, built 2026-11-30): a drop is tried at T1, T2 or T3. Also the contract section 2 |
| `audit_pipeline.qmd:68` | "A small panel under the Filters buttons says, for each place, how many rows ..." | HOME.md section 11: the answer is the fold-out of the step bar above the data preview (D-0663, D-0893); the trial panel under the Filters buttons is gone |
| `audit_pipeline.qmd:196` | "SPARMVET's automatic conversion of primary-key filters to exclusions only triggers when you explicitly target the key column" | The same page (:169, :175) and the contract 12g.3 say the opposite: no silent conversion, the operator is the truth |
| `audit_pipeline.qmd:277` | "Set-membership comparisons cast both sides to string" | HOME.md section 6 "Values keep their type" (ADR-104 point 7, D-0863): values are compared typed; only Categorical and Datetime compare as text |
| `audit_pipeline.qmd:264` | "If the user enters lo > hi, SPARMVET auto-swaps them" | The contract section 8 says: put in order without a word, as built, not decided. HOME.md section 6 does not say it. Unverified, not clearly stale |
| `audit_pipeline.qmd:223`, `:225` | Sessions: see the sessions checklist | sessions checklist (stale there) |
| `user_guide/system_transparency.qmd:44` | "SPARMVET checks every data analysis recipe once at startup ... a column that doesn't match its declared contract ... is excluded from the selector" | HOME.md section 3 (D-0760, D-0763, D-0768, ADR-107): only the structure is checked at start; the data is checked when the user chooses; a template is never removed because of its data |
| `system_transparency.qmd:134-139` and `:55` of `dashboard_app.qmd` | "Violet nodes: T2 steps; Yellow nodes: your personal T3 additions" | HOME.md section 13 (D-0779): one accordion per tier; the recipe's steps and the audit steps (another colour) are listed under each tier; audit steps are written at any tier, not only T3 |
| `system_transparency.qmd:143` | "At the bottom of the right sidebar ... the Alerts accordion" | HOME.md section 2 and 20 (Alerts are in the left panel; contract section 11d, issue #33, 2026-11-08) |
| `system_transparency.qmd:37` | "tweaking a plot color in the T3 sandbox" | HOME.md section 14 "Removed: the Plot Style panel" (D-0665) |
| `system_transparency.qmd:9`, `:37` (also `:127`) | "T3 sandbox" for the audit; the export fields "Your name" and a preset | HOME.md section 1 (the audit is not a sandbox); the export field is labelled "Bundle label / name" (`app/handlers/export_handlers.py:862`). The preset radio exists in the code (`:867-872`), so the preset line is not stale against the code |
| `workflows/dashboard_app.qmd:45`, `:55`, `:99-101` | Yellow "T3 Sandbox (user)" and "Tier 3 Nodes (User): Light Yellow" | HOME.md section 13 (D-0779); see the line above |
| `dashboard_app.qmd:98` | "Sidebars use `#f8f9fa`" | `rules_css_style_spec.md` section 1a: sidebars use `#c0c0c0` (the page itself says `#c0c0c0` at :53 and :55) |
| `workflows/ui_app_features.qmd:53` | Row "T3 sandbox (wrangling)" | HOME.md section 1 and 22: the audit adds filters and drops, never wrangling; the flag is `t3_sandbox_enabled` (name only) |
| `ui_app_features.qmd:65`, `:71` | "T2 blueprint (Violet) and the user's T3 additions (Yellow)" | HOME.md section 13 (D-0779) |
| `ui_app_features.qmd:380` | "add your own processing steps in T3 ... export individual graphs" | HOME.md section 1, 18: the audit adds filters and drops; no scope choice, every export holds all plots (D-0292) |
| `ui_app_features.qmd:386` | "Gallery for browsing and cloning examples ... the full action registry in the audit panel" | HOME.md section 1 and 8: no cloning (ADR-093; `rules_ui_dashboard.md` section 5); the audit offers only filters, drops, removals by key (D-0322) |
| `user_guide/reproducible_plots.qmd:83` | Reshuffle button shown on plots with no seed written; "also when the audit trail is switched off in your app features" | HOME.md section 14 (D-0341): Reshuffle is offered only in Audit mode, so only with the audit on |
| `user_guide/glossary_and_feedback.qmd:16` | Tier 3: "scoped strictly to five node types ... aesthetic overrides, and a YAML escape hatch" | HOME.md section 8 (three kinds of step; D-0665 removed aesthetic overrides; the YAML step type was removed) |
| `glossary_and_feedback.qmd:14-15` | Tier 1 only converts to Parquet; Tier 2 combines Anchor and Ingredients | `rules_data_engine.md` section 1 and the page's own line 30: the join is made in tier 1 (data engine document) |
| `glossary_and_feedback.qmd:19-21` | "Terms of the audit redesign (planned, not built yet)" | HOME.md section 8 to 12: Audit mode is built; only the attrition table (:32) is not built: now HOME.md section 25, "Decided, not built" (D-0026: attrition, caption count and the first list of checks) |
| `appendix/Terminology.qmd:17`, `:19` | Leaf (Tier 3) as the view of filters and audit steps; "Audit steps: the Tier 3 decisions" | HOME.md section 8: steps are written at a place at T1, T2 or T3 (D-0535, D-0541) |
| `appendix/FAQ.qmd:77` | Table "Affects plots? Filter panel: Yes" | HOME.md section 5 (D-0327): an exploration filter never changes a plot. Most serious of the list: it says the opposite of the central rule |
| `appendix/FAQ.qmd:67` | "Filters ... are applied at render time via Polars predicate pushdown" | HOME.md section 5: an exploration filter reaches no plot and no stored table; it changes the table viewed only (`rules_viz_factory.md` section 4) |
| `user_guide/understanding_your_export.qmd:84`, `:147` | "your full T3 audit trail"; "every audited T3 step" | HOME.md section 8: audit steps are written at any tier |
| `workflows/blueprint_architect.qmd:133` | "mirrors HOME's T3 Apply gate" | HOME.md section 11, 12 (D-0672): HOME has no Apply gate; a step is added with "Confirm and add" |
| `blueprint_architect.qmd:150` | Audit nodes include "aesthetic overrides" | HOME.md section 14 (D-0665) |
| `foundations/data_tiering_adr.qmd:38` | Audit trail "pre-populated with a copy of Tier 2's audit trail (Violet nodes); user decisions as Yellow nodes (... aesthetic overrides)" | HOME.md section 13 and 14 (D-0779, D-0665) |
| `deployment/deployment_guide.qmd:239`, `:240` | "No T3 sandbox" / "Full T3 sandbox" | HOME.md section 22 (names only: "the audit") |
| `appendix/data_lifecycle_theater.qmd:12-79` | The earlier "Tier 3, Active Pane, Comparison Theater" design | The page is `draft: true` with a banner and a task DOC-TIER-PROSE-REFRESH-1; not published. Decide: refresh or archive |

## C. Where HOME.md and the code differ (not a docs finding)

| Place | Finding |
|---|---|
| HOME.md section 18 "Two ticks, Publication and Reproducibility (D-0298), built" | The code has ONE checkbox, "Also include a reproducibility/reimport bundle" (`app/handlers/export_handlers.py:801-805`), a "Quality" radio (Web / Presentation, Publication) at `:867-872` and the plot and report format radios. D-0298 (two ticks and one button) is decided; the docs pages (`understanding_your_export.qmd:145`, `system_transparency.qmd:127`, `FAQ.qmd:83`) describe what is built. "Built differs"; HOME.md section 18 needs that tag |

## D. Not found in the docs

| Missing statement | Source |
|---|---|
| The missing-values tick (`na` keep or remove) and the empty-text sentence in the filter text | HOME.md section 6 (D-0042, D-0043, D-0865): the operators appendix of `audit_pipeline.qmd` (241-298) lists only number and category columns; the date, time, duration and true/false operators are absent |
| The draft text "the node you tick expresses the intent" (D-0199, D-0200) | `studies/scratch_records_2026-11/panel/audit_docs/intent_text_draft.md`: HOME.md section 8 says the help says it; no docs page has the sentence |

## E. Pass 2: rows added (pages read after pass 1)

HOME.md section numbers: 2 screen, 3 templates, 4 modes and header, 5 Exploration, 6 Filters, 7 data preview, 8 audit model, 9 Path of the data, 10 shown in Audit mode, 11 step bar and Try, 12 Confirm and add, 13 right panel, 14 Compare and Reshuffle, 15 audit log, 16 Data Import, 17 sessions, 18 Export panel, 19 id warning, 20 messages, 21 coming back, 22 flags, 23 guardrails, 24 code modules.

### E1. Agree with HOME.md

| Page and lines | What it says | Disposition |
|---|---|---|
| `workflows/ui_app_features.qmd` 93-145 | Group A/B: Filters and header strip need `interactivity_enabled`; mode switch needs `t3_sandbox_enabled`; the audit, comparison, sessions and export go together (fatal) | HOME.md section 22 (D-0018); flag cascades: app features document |
| `ui_app_features.qmd` 146-152 | Right sidebar (Pipeline Audit), Confirm and add needs a reason, bin removes one step | HOME.md section 12, 13 (D-0672, D-0780) |
| `ui_app_features.qmd` 153-163, 449-520 | Data ingestion group, sidebar slot registry, panel types | app features document; HOME.md section 2 and 22 (panel list) |
| `ui_app_features.qmd` 383-389 | Per-app-features user text (sessions belong to the app, no hand copy, import of a session already held is refused) | `session_register.md`; HOME.md section 17 |
| `reference/ui_style_guide.qmd` 48-51 | Side panel widths, right panel closed in Exploration and open in Audit mode | HOME.md section 2 (D-0375, D-0381, D-0385) |
| `ui_style_guide.qmd` 107-110, 158-159 | Left panels (templates, Data Import, Filters, Export, Session Management); "Confirm and add" one per place, `place_add_<n>_<i>`; session delete amber | HOME.md section 2, 12 (D-0782) |
| `ui_style_guide.qmd` 123, 149-151, 353-376 | Data Preview accordion, `overflow: visible` for the column chooser | HOME.md section 7; CSS style spec (not HOME) |
| `troubleshooting/index.qmd` 235-258 | Fatal pairs of the audit flags (`t3_sandbox_enabled` with comparison, sessions, export) | HOME.md section 22 (D-0018); app features document |
| `troubleshooting/index.qmd` 432-435, 574 | Panel type names; HOME tabs are derived from `analysis_groups` | HOME.md section 2 and 4; app features document |
| `user_guide/understanding_your_export.qmd` 6-16, 141-152 | Export holds the Result and the audit steps; audit recipe in Audit mode; reproducibility add-on | HOME.md section 18; `export_specification.md` (D-0298 note in section C) |
| `understanding_your_export.qmd` 54-58, 62-137 | Contact, fingerprints, `effective_run.yaml`, engines | `export_specification.md`; recipe format document (not HOME) |
| `understanding_your_export.qmd` 100 | Export is refused when recipe or data changed after the view was opened | HOME.md section 18 (EXPORT-KEYCHECK-1) |
| `understanding_your_export.qmd` 156-167 | Import of a reproducibility bundle becomes its own session; no write into templates; "already a session here" | HOME.md section 17, 18; `session_register.md` |
| `understanding_your_export.qmd` 199-224 | `lineage/lineage_graph.json` and the flowchart in the report | `export_specification.md` (not HOME's Path of the data) |
| `understanding_your_export.qmd` 228-236 | The id warning: red block, "I have read this" blocks nothing, `id_log.yaml` in every export, "automatic, no user" | HOME.md section 19 (D-0582, D-0585, D-0613) |
| `understanding_your_export.qmd` 238-242 | Audit log in every bundle; per decision places written and not written; PARTIAL DECISION | HOME.md section 15; `export_specification.md` (D-0679, D-0782) |
| `appendix/FAQ.qmd` 69-71 | The column chooser hides columns in the preview only | HOME.md section 7 |
| `appendix/FAQ.qmd` 81-87 | Export Bundle in the Export panel; audit steps always exported; exploration never exported; refused when files changed | HOME.md section 18 |
| `workflows/ingestion.qmd` 9, 20-24, 28-37 | Data Import refuses Excel and CSV with a plain line; whole-file read; all or none; the app keeps its own copy; metadata update keeps the ids; example data of a template copied into the session; the check when a recipe is chosen | HOME.md section 3 and 16 (D-0720, D-0763, D-0775, D-0985, D-0986) |
| `workflows/ingestion.qmd` 16-21 | Extension check; `.yaml` routed to `data_analysis_recipes/`; `.zip` introspected | not in HOME.md section 16; belongs to the ingestion handler (`ingestion_handlers.py`); not verified here |
| `workflows/user_preferences.qmd` 23-29 | Ghost save written on every Confirm and add and on every removal; not on intermediate edits; `automation.ghost_save.enabled` | HOME.md section 12 and 17 (D-0302) |
| `user_guide/good_practice_recipes.qmd` 5-17, 61-64, 113-137 | Remove from all the data (library built, no screen); ids warnings block nothing; empty table warning; YET message; joins followed or not | HOME.md section 3, 11, 19, 25 (D-0499, D-0531, D-0763, D-0745) |
| `foundations/data_tiering_adr.qmd` 10-34 | Tier 1 and tier 2 stored by key | data engine document (not HOME) |
| `foundations/reproducibility_hash_schema.qmd` 38-82, 127-139 | Table keys, recipe hash, data hash; a session is a register with a stable id | data engine document; `session_register.md` |
| `foundations/reproducibility_same_input_same_output.qmd` 19, 41, 77 | Seed rule; Reshuffle button pins a seed in the plot's `t3_plot_overrides` and the seed is exported as `random_seed` | HOME.md section 14 (D-0341, D-0665); plot engine document |
| `deployment/container.qmd` 23, 145, 159, 189-214 | Folders kept by the app (sessions, uploads, logs, exports copy) | `session_register.md`; `export_specification.md`; deployment document |
| `deployment/deployment_guide.qmd` 89, 135, 255-259 | `branding.show_recipe_name`; pipeline data hand-off W6; session import limits and growth warning | HOME.md section 2, 3, 17 (D-0974, D-1172); deployment document |
| `reference/environment_variables.qmd` 24-26, 161-170, 185, 208 | Default recipe, empty choice always offered, recipe filter, pipeline data | HOME.md section 3 (D-0741, D-0765, D-0767) |
| `workflows/connector.qmd` 185-189 | Pipeline data copied into the session with no question; all or none; no fallback | HOME.md section 3 and 17 (W6) |
| `workflows/dashboard_app.qmd`, `data_lifecycle_theater.qmd` | See sections A and B | as above |
| `index.qmd` 55 | The Audit Pipeline page covers Exploration and Audit mode, Compare | HOME.md section 4, 14 |
| `user_guide/data_literacy.qmd` 37 | HOME's audit is not a wrangling sandbox | HOME.md section 1, 8 (D-0322) |
| `workflows/developer_workflow.qmd` 40, 88 | HOME is the "Run" stage; BLUEPRINT saves, HOME's selector picks it up | HOME.md section 1, 3 |
| `workflows/visualisation_factory.qmd` 12 | Compare: original left, audited right | HOME.md section 14 (D-0147) |
| `appendix/test_lab_rationale.qmd` 14-16 | The Audit Stack records row filters, exclusions, column drops with a mandatory reason; no link with Test Lab | HOME.md section 13 (the name "T3 right-sidebar panel" is old, see F) |
| `deployment/release_howto.qmd` 27, 34, 125 | Release holds HOME and GALLERY; D-1166 adds BLUEPRINT and TEST_LAB later | HOME.md section 22; deployment document |

## F. Pass 2: stale statements (findings for the docs owner; nothing changed in docs)

| Page:line | What is stale | What says otherwise |
|---|---|---|
| `workflows/ui_app_features.qmd:50` | Row "View plots (T1/T2)" | HOME.md section 5, 10: a plot is drawn from T3 (the Result); plots never show T1 (`rules_ui_dashboard.md` section 4, D-0179). The data preview, not a plot, shows T1 or T2 |
| `ui_app_features.qmd:35`, `:72`, `:73` | "full sandbox access", "full sandbox + audit", "full sandbox + action registry" | HOME.md section 1 and 8 (D-0322): the audit is not a sandbox and offers only filters, drops, removals by key; no action registry in the audit panel |
| `ui_app_features.qmd:86-92` | The Export panel "offers a 3-way scope toggle ... global, group, plot; selecting plot produces a single-graph export" | HOME.md section 18 (D-0292, `ui_implementation_contract.md` section 7.2/7.3): no scope toggle; every export holds all plots. The same box points to contract section 7.3 that says the opposite |
| `ui_app_features.qmd:275` | Comment "export results (bundle zip + scope toggle)" in the shown `developer.yaml` | D-0292. The page says the file is "unchanged", so the file or the page differs (not checked) |
| `ui_app_features.qmd:171` | "metadata upload appears as a standalone control in Export" | HOME.md section 16: it is in the Data Import panel (`rules_app_features_flags.md` Group C) |
| `ui_app_features.qmd:482` | Panel table: `export` "Export bundle with scope toggle" | D-0292 |
| `ui_app_features.qmd:485` | `audit_stack` "T3 audit trail panel" | HOME.md section 13 (D-0779): the panel is per tier; the name "T3 audit trail" is old |
| `reference/ui_style_guide.qmd:113-119` | Header strip holds Mode, Table to view, Source table and Compare in one strip above the groups | HOME.md section 4 and 14 (D-0851 for the strip; the mode row is its own row, built in slice 1, D-0852 centres its control): the mode row is its own row beside the recipe title; "Table to view" sits below the plots, above the Data Preview; Compare is a line above the group tabs, in Audit mode |
| `ui_style_guide.qmd:128-129` | Right panel: "Tier 2 h6, Tier 3 h6" | HOME.md section 13 (D-0779): one accordion per tier of the item shown (Tier 1, 2, 3) with the recipe steps and the audit steps |
| `ui_style_guide.qmd:156-157`, `:300-301` | `.audit-node-tier2` and `.audit-node-tier3` colours as T2 and T3 nodes | HOME.md section 13 (D-0779): audit steps are written at any tier and listed under that tier; the CSS classes exist but the meaning "T3 node" is old |
| `ui_style_guide.qmd:110` | Left panel list has no Alerts panel | HOME.md section 2 and 20: the Alerts accordion is in the left panel |
| `appendix/FAQ.qmd:63` (second half), `:67` | Filter result "applied at render time via Polars predicate pushdown" | HOME.md section 5 (D-0327): see pass 1 |
| `appendix/FAQ.qmd:77` | "Affects plots? Filter panel: Yes" | D-0327 (pass 1, repeated for the table line) |
| `foundations/data_tiering_adr.qmd:15` | "Tier 3 (The Garnish): the last-second filters you apply in the dashboard" | HOME.md section 5, 8 (D-0327, D-0535): an exploration filter never reaches T3 or a plot; T3 is the plot's own tier-3 steps plus audit steps |
| `data_tiering_adr.qmd:37` | Tier 3 "predicate pushdown unique to a single panel" | HOME.md section 5 (D-0327); `rules_viz_factory.md` section 4: HOME passes no exploration filter to the plot |
| `workflows/visualisation_factory.qmd:11`, `:30-59` | "UI-driven filters are applied ... at the VizFactory gate"; the operators are "the UI contract between the Filter builder (`home_theater.py`) and VizFactory" | D-0327; `rules_viz_factory.md` section 4: HOME injects no filter into a plot; the `filters` key stays a plot-entry feature. Also the operator list omits `between` (rules_viz_factory section 4) |
| `visualisation_factory.qmd:14` | "Mandatory justification modals for all Tier 3 transformations ... Soft Note aesthetic" | HOME.md section 12 (D-0672, D-0782): no modal; the reason is typed in the entry of the right panel and "Confirm and add" is locked without it |
| `foundations/core_architecture.qmd:80-82` | "When the user moves the Year slider, the Orchestrator creates a Filtered View ... the Viz Factory receives that Filtered View and redraws the plot" | HOME.md section 5 (D-0327): an exploration filter changes the table viewed only, never a plot. (The page is a workflow example, not a statement of HOME; still contradicts) |
| `workflows/wrangling.qmd:25` | "Phase 5: the VizFactory applies final filters. This is the Tier 3 Leaf, gated by the Audit Gatekeeper" | HOME.md section 8, 12 (D-0327, D-0782): the audit steps are applied, exploration filters are not; the gate is the reason at "Confirm and add" |
| `workflows/blueprint_architect.qmd:131-133` | Apply "mirrors HOME's T3 Apply gate so the two workspaces share one mental model" | HOME.md section 11, 12 (D-0672): HOME has no Apply gate (page already in section B for line 133; line 131 is the same sentence) |
| `blueprint_architect.qmd:146-153` | "BLUEPRINT never writes Tier 3 ... hard invariant" | D-0063 (2026-11-15): BLUEPRINT may author a plot entry's tier 3; HOME's audit steps at T3 stay HOME's (D-0665) (`rules_ui_dashboard.md` section 7). Not a HOME statement, but it says "T3 audit nodes ... authored exclusively in HOME" which HOME.md section 8 holds; only the first half is stale |
| `blueprint_architect.qmd:285-286` | "L5 HOME's session-only `aesthetic_override`" | HOME.md section 14 (D-0665): the authoring of `aesthetic_override` is removed; only the seed pin remains in `t3_plot_overrides` (the cascade tier L5 stays) |
| `workflows/user_preferences.qmd:12-14` | "The nearest shipped equivalent today is the T3 `aesthetic_override` audit node ... per-plot and audit-gated" | HOME.md section 14 (D-0665): the Plot Style panel and `aesthetic_override` authoring are removed |
| `user_guide/good_practice_recipes.qmd:23` | "Today HOME writes an audit step at the last stage of the plot's own table (tier 3). Choosing the place among the stages is decided but not built yet." | HOME.md section 8, 9, 11 (D-0535, D-0878): built; a step is written at a place T1, T2 or T3 chosen in Path of the data; a column drop at T1 and T2 too |
| `good_practice_recipes.qmd:117` | "HOME writes the drop at the plot's own table, after every join, so this message is rare today" | HOME.md section 11 (D-0878): a drop can be tried at T1 and T2, so the YET message can appear there |
| `good_practice_recipes.qmd:155` | "The audit folder, where an audit step is ticked by default, column drops and the Reshuffle: they are not covered here" | HOME.md section 12 (D-0782): there is no tick by default; "User verified" is part of "Confirm and add" (D-0815). The sentence uses the removed FLOW-2 words |
| `workflows/developer_workflow.qmd:93-95` | "T3 in HOME is for audited changes you make to your own running analysis" | HOME.md section 8: audited changes are written at a place at any tier. Small; the sentence about Gallery (ADR-093) stays right |
| `appendix/test_lab_rationale.qmd:14` | "The Audit Stack (the T3 right-sidebar panel in HOME ...)" | HOME.md section 13 (D-0779): the panel has one accordion per tier; "T3 right-sidebar panel" is old wording |
| `appendix/Terminology.qmd:31` | "the former Analysis Theater nav mode was eliminated by ADR-043" | agrees; but HOME.md section 10: in Audit mode there are no plot tabs (D-0657). Not stale; listed so the owner can add the Audit-mode line |
| `user_guide/understanding_your_export.qmd:177` | "not in `raw_data`" as a place to keep the mapping file | D-1102 (2026-12-07): the location `raw_data` is removed. Deployment/export, not HOME; listed for the docs owner |
| `workflows/ingestion.qmd:17`, `:19-21` | "All ingestion occurs via paths resolved from the Connector (local.yaml)"; `.yaml` routed to `data_analysis_recipes/` | HOME.md section 16 (D-0720, D-0967): a data file is never written to a path the recipe names; the recipe names no data file. The `.yaml` routing is the recipe ingestion handler, not Data Import; not verified, flagged |
| `workflows/ingestion.qmd:43` | `ExcelHandler` output "`.tsv` (Location 1)" | `raw_data` Location 1 is removed (D-1102); HOME Data Import does not convert Excel (the page says so at 9 and 22: the table at 43 is the library only) |
| `index.qmd:30-44` with `foundations/_sequence_data_flow.mmd` | "Filter Message Flow": the user moves a slider, the server appends the condition to the LazyFrame, Plotnine draws the updated plot | HOME.md section 5 (D-0327): an exploration filter never reaches a plot; it changes the table viewed only |
| `workflows/connector.qmd:233` | "the Data Ingestion section in System Tools is suppressed" | HOME.md section 2 and 16: the panel is Data Import in the left sidebar (no "System Tools" panel in the panel list, `rules_ui_dashboard.md` section 2) |
| `user_guide/data_literacy.qmd:37-39` | HOME's audit lets you "filter rows, exclude rows, drop columns, or override plot aesthetics" | HOME.md section 14 (D-0665): the authoring of aesthetic overrides is removed |
| `foundations/data_contracts_adr.qmd:171` | `labels` is "the display name shown in the audit dialog" | HOME.md section 11, 12 (D-0663, D-0672): the audit dialog is gone; the step bar and the entry of the right panel replace it. The display role of `labels` stays |
| `reference/development_rules.qmd:100` | "in case of manual upload: the user is responsible of ensuring that the uploaded data conforms to the data contract" | HOME.md section 16 (D-0763): Data Import checks the whole file against the recipe and refuses a file that does not fit; the user is told, not left responsible alone |
| `appendix/Standards_yaml.qmd:111` | "A plot entry may have a `tier3` ... (the steps of the audit; the app does not read it yet)" | `rules_data_engine.md` section 1 (D-0343, built): the plot's own `tier3` steps are read and stored; the audit steps are written at places, not in the recipe's `tier3` (recipe format document) |
| `config/app_features/developer.yaml:25` (and the copy in `ui_app_features.qmd:275`) | Comment "export results (bundle zip + scope toggle)" | D-0292: no scope toggle. A config comment, found while checking |

## G. Pass 2: pages from the hit list that hold no HOME statement

`troubleshooting/index.qmd` (only the flag and panel lines above), `deployment/dependencies.qmd`, `deployment/portable_release.qmd`, `appendix/viz_factory_components.qmd` (Gallery sidebar filters, GALLERY not HOME), `appendix/transformer_actions.qmd`, `workflows/audit_scripts.qmd`, `reference/development_rules.qmd`, `reference/testing.qmd`, `reference/developer_how_to.qmd`, `reference/decorator_testing.qmd`, `reference/debugging_pipelines.qmd`, `foundations/data_contracts_adr.qmd` (24: `info.ui_label` on the HOME banner, agrees with HOME.md section 2), `foundations/core_architecture_code.qmd`, `appendix/Standards_yaml.qmd`, `appendix/Shiny_flavors.qmd`, `appendix/Libraries_choices.qmd`, `appendix/AI_and_development_process.qmd`, `appendix/audit_benchmarks_st22.qmd` (69: Data Import runs the same read as the ingestion; agrees with HOME.md section 16), `user_guide/viz_gallery.qmd`, `workflows/transformer_integrity.qmd`, `workflows/test_lab_sdk.qmd`, `front_page.qmd`, `user_guide/blueprint_data_analysis_recipe_authoring.qmd` (HOME words only in "your new tab appears in HOME", agrees with section 3 and 4).

## H. Not resolved (real open points only)

| Point | Why |
|---|---|
| none | The full read of every hit page is done (header); the ingestion handler question is answered in section K |

**Resolved in pass 3:** the comment of `ui_app_features.qmd:275` is the same text as line 25 of the shipped `config/app_features/developer.yaml` ("export results (bundle zip + scope toggle)"), so the page is true to the file; the comment in the FILE is stale (D-0292) and is a finding for the owner of `config/app_features/`, not only for the docs.

## I. Pass 3: stale rows found in the full read (findings for the docs owner; nothing changed in docs)

| Page:line | What is stale | What says otherwise |
|---|---|---|
| `user_guide/blueprint_data_analysis_recipe_authoring.qmd` (glossary row `labels`) | `labels` "shown in the audit dialog" | The audit dialog is removed (D-0663, D-0672); the step is built in the step bar and the fold-out |
| `blueprint_data_analysis_recipe_authoring.qmd` (step 8) | "Switch to HOME and reload the data analysis recipe - your new tab appears" | HOME lists the recipe files found at start; a new recipe file needs a restart (`rules_data_analysis_recipe_structure.md` section 11a); HOME.md section 3 |
| `foundations/reproducibility_hash_schema.qmd` about 80 | The data hash keeps "a T3 session (audit trail, filter choices)" from being applied to other data | Exploration filters are never saved (D-0327); only the audit steps are saved. About 52, "Session identity" uses the old hash identity: belongs to `session_register.md`, HOME.md section 17 |
| `workflows/connector.qmd` (comment of `user_data`) | "T3 artifacts" | Sessions, saves, logs and exports live in the app folder (HOME.md section 17, 18) |
| `foundations/core_architecture.qmd` handler and module tables | Lists no session, data import or step-bar handler | HOME.md section 24 |

## K. Pass 3: pages read in full that hold no HOME element ("not HOME", one row each)

| Page (lines) | Disposition |
|---|---|
| `workflows/ingestion.qmd` 16-21 | not HOME's Data Import: the recipe-file ingestion (`app/handlers/ingestion_handlers.py`, `btn_ingest`, `rules_app_structure.md` section 6); HOME.md section 24 does not list it |
| `deployment/container.qmd` 232, `release_howto.qmd` 226, `portable_release.qmd` 19, `dependencies.qmd` 66 | not HOME: release and deployment |
| `deployment/deployment_guide.qmd` 328 | not HOME (except 239-240, listed in F) |
| `appendix/transformer_actions.qmd` 1027, `workflows/wrangling.qmd` 284, `transformer_integrity.qmd` 202, `decorator_testing.qmd` 78, `debugging_pipelines.qmd` 66, `appendix/Standards_yaml.qmd` 293 (except 111, in F) | not HOME: engine, actions, recipe format |
| `appendix/viz_factory_components.qmd` 532, `workflows/visualisation_factory.qmd` 200 | not HOME: plot engine (Gallery filters belong to GALLERY) |
| `workflows/audit_scripts.qmd` 393, `reference/testing.qmd` 82, `reference/developer_how_to.qmd` 156, `reference/development_rules.qmd` 237 (except 100, in F), `core_architecture_code.qmd` 83, `Shiny_flavors.qmd` 6, `Libraries_choices.qmd` 10, `front_page.qmd` 20, `appendix/AI_and_development_process.qmd` 65, `appendix/audit_benchmarks_st22.qmd` 75 | not HOME: developer tools, history |
| `workflows/blueprint_architect.qmd` 395, `user_guide/blueprint_data_analysis_recipe_authoring.qmd` 471 (sections other than the rows in I) | not HOME: BLUEPRINT |
| `test_lab_rationale.qmd` 51, `test_lab_sdk.qmd` 65 | not HOME: TEST_LAB |
| `user_guide/data_literacy.qmd` 62, `user_guide/viz_gallery.qmd` 72, `index.qmd` 63 | not HOME (data_literacy 37-39 and index 30-44 are in F) |

## L. Pass 4 (2026-12-12): literal full read of the 38 hit pages, two readers

Every page below was read end to end with the Read tool (not by search). Where a row of this section and an earlier row of sections A to K disagree, this section wins (it is the full read).

### L.1 Reader A

#### Docs full read A: HOME statements in 20 docs pages, compared with `.claude/design/spaces/HOME.md`

Method: each page read in full with the Read tool (long pages in parts of up to 400 lines; no grep used for the reading). HOME.md (614 lines) read first. D-numbers marked "verified" were found in `.claude/knowledge/decision_ledger.md` (D-0063, D-0327, D-0341, D-0665, D-0672, D-0675, D-0782, D-0958, D-1102, D-1166, D-1225). Others are cited as HOME.md or the page itself cites them (not re-verified).

Note on `index.qmd`: `find docs -name index.qmd` returns two files, `docs/index.qmd` and `docs/troubleshooting/index.qmd`. Both were read.

#### Pages (all read in full)

| Page | Lines | State |
|---|---|---|
| docs/deployment/container.qmd | 232 | read in full |
| docs/deployment/release_howto.qmd | 226 | read in full |
| docs/deployment/deployment_guide.qmd | 328 | read in full |
| docs/foundations/reproducibility_hash_schema.qmd | 212 | read in full |
| docs/workflows/blueprint_architect.qmd | 395 | read in full |
| docs/user_guide/good_practice_recipes.qmd | 169 | read in full |
| docs/workflows/developer_workflow.qmd | 104 | read in full |
| docs/foundations/core_architecture.qmd | 120 | read in full |
| docs/workflows/visualisation_factory.qmd | 200 | read in full |
| docs/reference/environment_variables.qmd | 224 | read in full |
| docs/workflows/connector.qmd | 269 | read in full |
| docs/user_guide/blueprint_data_analysis_recipe_authoring.qmd | 471 | read in full |
| docs/user_guide/viz_gallery.qmd | 72 | read in full |
| docs/foundations/reproducibility_same_input_same_output.qmd | 83 | read in full |
| docs/index.qmd | 63 | read in full |
| docs/troubleshooting/index.qmd (second match of `index.qmd`) | 655 | read in full |
| docs/front_page.qmd | 20 | read in full |
| docs/appendix/audit_benchmarks_st22.qmd | 75 | read in full |
| docs/appendix/viz_factory_components.qmd | 532 | read in full |
| docs/workflows/audit_scripts.qmd | 393 | read in full |

Pages with no HOME statement after the full read:

- docs/front_page.qmd (20 lines): read in full, no HOME statement.
- docs/workflows/audit_scripts.qmd (393 lines): read in full, no HOME statement.

#### The rows

Rows are `page:lines | what it says | verdict`. STALE rows name the HOME.md section and the D-number.

### container.qmd

| page:lines | what it says | verdict |
|---|---|---|
| container.qmd:40 | The app starts with the demo configuration (HOME and GALLERY, three recipes, the documentation) | belongs to app features (the `release` app features file) |
| container.qmd:19,216 | The report of an export is rendered as HTML, PDF and Word, with a Data Lineage diagram | belongs to export_specification.md |
| container.qmd:159,210 | Every export is also written to `SPARMVET-VIZ_APP/exports/` of the user data folder | belongs to export_specification.md (HOME.md section 18 does not mention the server copy; not a conflict) |
| container.qmd:192,209 | Logs `id_logs/` and `audit_logs/` are written per session when a recipe opens, a step is added or removed, or an export is made | HOME.md section 15 and 19 agree; belongs to session_register.md for the files |
| container.qmd:199 | A recipe with a problem is shown beneath the list of recipes with its reason | HOME.md section 3 agrees (D-0766) |
| container.qmd:199 | Example-data files listed in `<id>.data.yaml` must be inside `/sparmvet/app`, or be uploaded in Data Import | HOME.md section 3 (example data) agrees; the inside-`/sparmvet/app` limit is container-specific (D-1225 allows any path elsewhere) |
| container.qmd:207,211 | Sessions hold their own copies of template and data; uploads go to `session_intake` before they enter a session | HOME.md section 16 agrees (copies, never the user's file; D-0720, D-1034) |
| container.qmd:224 | A session made with another version of the app or libraries is refused with a plain message | HOME.md section 17 agrees (D-0961, D-0962); belongs to session_register.md |
| container.qmd:141-157 | Environment variables choose folders, host and port | belongs to the deployment document (not HOME) |

### release_howto.qmd

| page:lines | what it says | verdict |
|---|---|---|
| release_howto.qmd:27,34,125 | The release holds HOME and GALLERY, the demo configuration, three recipes, leaves out BLUEPRINT and TEST_LAB; line 34 says D-1166 changes this and "whether BLUEPRINT and TEST_LAB are in the release yet is not checked" | belongs to app features; internally uncertain (D-1166 verified: BLUEPRINT and TEST_LAB go into the app); line 125 still says "no BLUEPRINT, no Test Lab" without that caveat |
| release_howto.qmd:66 vs 188 | Line 66: LaTeX is in every build. Line 188 (not covered): "The PDF form of the report (needs LaTeX, not shipped)" | STALE inside the page (line 188 contradicts line 66); belongs to export_specification.md / release docs |
| release_howto.qmd:78 | Smoke test opens the demo recipe on its example data, looks at the Gallery, exports | HOME.md section 3 and 18 agree |
| release_howto.qmd:201 | The browser walk checks: HOME lists the three recipes; the demo on example data (plots, data preview, every group); Export; an audit step with its reason (Try, Confirm and add, Compare); after restart the session list, Continue, an Export that holds the audit step | HOME.md sections 3, 5, 7, 11, 12, 14, 17, 18 agree (words match: Try, Confirm and add, Compare) |
| release_howto.qmd:120 | The app builds all tables of a recipe once when it is opened | HOME.md section 3 (opening build) agrees |
| release_howto.qmd:72 | A recipe whose names are too long is refused (D-1120, D-1126) | HOME.md section 3 agrees (same decisions) |
| release_howto.qmd:111,114 | A session refuses another polars or plotnine version; the app version sessions record is the one in `pyproject.toml` | belongs to session_register.md (HOME.md section 17: refused session) |
| release_howto.qmd:213 | The walk exports the report as HTML, PDF and Word and looks at the Data Lineage page | belongs to export_specification.md |

### deployment_guide.qmd

| page:lines | what it says | verdict |
|---|---|---|
| deployment_guide.qmd:86 | Without `default_data_analysis_recipe`, the selector is shown if the app features show it; if hidden, the app stops with a message | HOME.md section 3 and 22 agree (D-0767) |
| deployment_guide.qmd:88-90 | `branding.banner {logo_url, ui_label, description}`; `branding.show_recipe_name: false` hides the open recipe's banner; `branding.contact` is shown when a recipe has a bug or a data file is missing or refused | HOME.md section 2 and 3 agree (D-0410, D-0474, D-0482, D-0079) |
| deployment_guide.qmd:135 | Pipeline data (W6): ONE file, copied into a session with no question, all or none, recorded as delivered by the pipeline in session and export; paths relative to the project root | HOME.md section 3 (pipeline data) agrees (D-0974, D-1007); belongs to session_register.md section 5.5 |
| deployment_guide.qmd:137 | "The scientist clicks SPARMVET Visualizer ... the app opens pre-loaded with the correct data analysis recipe and their pipeline results" | HOME.md section 3 agrees for a deployment with a named default and pipeline data; the general rule is that choosing a template loads nothing by itself (D-1057), so the sentence holds only for pipeline deployments |
| deployment_guide.qmd:236-242 | App features table: static = view plots and export; exploration-simple = filters, no T3 sandbox; advanced = full T3 sandbox, comparison, audit trail; standalone = select recipes and import data | belongs to app features (HOME.md section 22 agrees in substance; the words "T3 sandbox" are the flag name `t3_sandbox_enabled`, HOME.md says Audit mode) |
| deployment_guide.qmd:255 | Session import limits (`session_import:`), a session zip of the same recipe and data is refused, "session key already exists" asks replace / keep both / cancel | belongs to session_register.md (HOME.md section 17: Import session); "session key" is old wording for the stable session id |
| deployment_guide.qmd:257 | Session growth warning: one warning above 10 GB or 20 sessions, never blocks (D-1172) | HOME.md section 17 agrees |
| deployment_guide.qmd:259 | A session folder touched by hand stops working and shows as a refused session | HOME.md section 17 agrees (red card, only Delete) |
| deployment_guide.qmd:55 | "The app never uses absolute paths for data"; all paths under `locations` relative to `project_root` | belongs to the deployment document; STALE against `workspace_standard.md` (D-1225 verified: absolute paths allowed for data listings; an absolute `locations` path is used as it is); not a HOME statement |
| deployment_guide.qmd:216 vs 266 | Section 5 says three locations; section 7 says "create the four location paths" | internal contradiction; belongs to the deployment document (D-1102 verified removed raw_data) |
| deployment_guide.qmd:141-145 | IRIDA is not implemented | belongs to the deployment document |

### reproducibility_hash_schema.qmd

| page:lines | what it says | verdict |
|---|---|---|
| reproducibility_hash_schema.qmd:12 | Audit parts a1, a2, a3 of the keys; HOME builds the audit copy of the open recipe from committed steps and reads the audited tables through those keys | HOME.md section 8 agrees (audit copy, tables read in Audit mode); belongs to the data engine |
| reproducibility_hash_schema.qmd:102-106 | Diagram: "Your audited filters and drops (Audit mode, never stored)" feed the plot | possibly STALE: HOME.md section 8 and 12 say added steps are saved in the session, and the audit copy's T1 and T2 tables are stored in the audit folder (contract section 2); not verified in code; belongs to the data engine |
| reproducibility_hash_schema.qmd:80,137 | A session is a register with a stable id; changed raw data means another session (Restore compares hashes) | HOME.md section 17 agrees (Restore refusal); belongs to session_register.md |
| reproducibility_hash_schema.qmd:145 | Export refuses to run when the keys of the open view differ from the keys now | HOME.md section 18 agrees (EXPORT_NOT_CREATED.txt, D-0005) |
| reproducibility_hash_schema.qmd:147-151 | The hashes appear in README, QMD provenance table, PNG/SVG metadata | belongs to export_specification.md |

### blueprint_architect.qmd

| page:lines | what it says | verdict |
|---|---|---|
| blueprint_architect.qmd:3-8 | BLUEPRINT output is an ordinary recipe file that loads into HOME; "HOME users produce science from a pipeline" | HOME.md section 1 agrees |
| blueprint_architect.qmd:145-153 | BLUEPRINT never writes Tier 3; T3 audit nodes (filters, exclusions, column drops, aesthetic overrides) are authored in HOME only | partly STALE: "never writes Tier 3" contradicts D-0063 (verified: BLUEPRINT MAY author a plot entry's tier 3 recipe steps); "aesthetic overrides" authored in HOME contradicts HOME.md section 14 (D-0665 verified: authoring removed) |
| blueprint_architect.qmd:133 | "mirrors HOME's T3 Apply gate" | STALE: HOME.md section 11 and 12 (D-0672 verified: no separate Apply; "Confirm and add" at each place) |
| blueprint_architect.qmd:285 | L5 of the cascade is "HOME's session-only `aesthetic_override`" | STALE: HOME.md section 14 (D-0665: the Plot Style panel and authoring are removed; L5 stays only for the Reshuffle seed pin) |
| blueprint_architect.qmd:371 | BLUEPRINT's Validate gives "the same verdict as HOME's gate" | HOME.md section 3 agrees; belongs to BLUEPRINT.md |
| blueprint_architect.qmd:376 | Draft autosave "modelled on HOME's ghost-save", gated on `automation.ghost_save.enabled` | belongs to session_register.md / BLUEPRINT.md; "ghost save" is old wording for the saves `audit_<time>.json` (HOME.md section 12 says "saves") |

### good_practice_recipes.qmd

| page:lines | what it says | verdict |
|---|---|---|
| good_practice_recipes.qmd:5,15 | The user removes observations in the audit of HOME | HOME.md section 8 agrees |
| good_practice_recipes.qmd:17 | "Remove from all the data": library built, screen not built | HOME.md section 13 agrees (D-0695) |
| good_practice_recipes.qmd:21-23 | "Today HOME writes an audit step at the last stage of the plot's own table (tier 3). Choosing the place among the stages is decided but not built yet." | STALE: HOME.md section 8 and 9 (D-0662, D-0535, D-0675 verified): steps are written at T1, T2 or T3 places chosen in "Path of the data"; built |
| good_practice_recipes.qmd:117 | "HOME writes the drop at the plot's own table, after every join, so this message is rare today" | STALE: HOME.md section 11 (a drop at every tier, D-0781, D-0878) |
| good_practice_recipes.qmd:117 | The message "The app cannot YET follow this column through this kind of join"; "The list of places with such lines is not built yet" | partly STALE: HOME.md section 9 (red nodes for places not yet followable are built, D-0925, D-0844); the word YET matches HOME.md |
| good_practice_recipes.qmd:155 | "The audit folder, where an audit step is ticked by default, column drops and the Reshuffle: not covered" | STALE wording: HOME.md section 11 and 12 (no ticks since D-0669 / D-0675; "User verified" is recorded by "Confirm and add") |
| good_practice_recipes.qmd:31 | HOME's warning on a filter of a key column uses the join-key names | HOME.md section 13 agrees (key warning on the card) |
| good_practice_recipes.qmd:48 | A metadata file with a repeated id is refused as a file, naming ids and lines | HOME.md section 3 agrees (D-0775, D-0828) |
| good_practice_recipes.qmd:49,58 | Marker `<table>_not_in_original_data`; the app's own words "missing in original table" | HOME.md section 19 agrees |
| good_practice_recipes.qmd:61-63 | Red warning with "I have read this", blocks nothing; static deployments need a person to read the log | HOME.md section 19 agrees |
| good_practice_recipes.qmd:62 | The app does no data cleaning in HOME; cleaning in Test Lab | HOME.md section 1 agrees (D-0596) |
| good_practice_recipes.qmd:64 | A table with no rows: plain warning beneath the choice, recipe still opens | HOME.md section 3 agrees (D-0745) |
| good_practice_recipes.qmd:83 | An undeclared column is not read; a line goes to the server console, the user does not see it | HOME.md section 16 agrees (D-0374) |
| good_practice_recipes.qmd:91 | A recipe whose stored names are too long is refused, with the room for the audit suffix | HOME.md section 3 agrees (D-1120, D-1126) |
| good_practice_recipes.qmd:101,103 | The notes of the lineage ("You cannot see these notes on screen yet"); a table that does not hold the key is listed as not reached | HOME.md section 9 and 13 (text area, remove from all); not a conflict; belongs to the data engine |
| good_practice_recipes.qmd:111-135 | Followed steps and joins: left, inner, semi followed; anti, right, full, cross and self-join not followed; as-of and `modif_join_where` not read | HOME.md section 9 agrees (red = anti, right, full, cross; self-join in brackets) |
| good_practice_recipes.qmd:159 | See also `audit_pipeline.qmd` | link to a page not in this list (not read) |

### developer_workflow.qmd

| page:lines | what it says | verdict |
|---|---|---|
| developer_workflow.qmd:40 | Stage 4 Run (HOME): "explore and filter, send decisions to the audit trail with a reason, export with full provenance" | STALE wording: HOME.md section 11 and 12 (D-0672, D-0675 verified: no "Send to Audit"; the step is tried, then added with "Confirm and add") |
| developer_workflow.qmd:57-95 | No in-app "Send to"; every handoff between spaces is a file; GALLERY writes nothing into HOME or BLUEPRINT | HOME.md section 1 agrees (D-0008, ADR-093) |
| developer_workflow.qmd:93-95 | "T3 in HOME is for audited changes you make to your own running analysis" | HOME.md section 8 agrees in intent; wording "T3" is narrower than the place model (audit steps are at T1, T2 or T3) |
| developer_workflow.qmd:87-90 | BLUEPRINT to HOME: save the recipe to disk; HOME's selector picks it up | HOME.md section 3 agrees with the caveat that new template files need a restart or a recheck on change of user space |
| developer_workflow.qmd:99 | Link to `audit_pipeline.qmd` for Tiers 1-3, filtering and the audit trail | link to a page not in this list (not read) |

### core_architecture.qmd

| page:lines | what it says | verdict |
|---|---|---|
| core_architecture.qmd:62 | `audit_stack.py`: the cards of added audit steps and their bin (removal per place); no Apply, no Revert; the reason gate is at "Confirm and add" | HOME.md section 12 and 13 agree |
| core_architecture.qmd:61,66 | Handler concerns (`home_theater.py`, `export_handlers.py`) | HOME.md section 24 agrees; belongs to app features / architecture |
| core_architecture.qmd:80 | "When the user moves the 'Year' slider, the Orchestrator creates a 'Filtered View' ... The Viz Factory receives that Filtered View and redraws the plot" | STALE: HOME.md section 5 (D-0327 verified: an exploration filter changes only the table viewed, never a plot) |
| core_architecture.qmd:95 | The deployment names "the five `locations` paths (raw data, data analysis recipes, user data, etc.)" | STALE for HOME-adjacent text: three locations, `raw_data` removed (D-1102 verified); belongs to the deployment document |
| core_architecture.qmd:95 | Whether the UI shows an upload control, pre-selects data, or masks developer panels is a separate choice of the app features file | HOME.md section 22 agrees |
| core_architecture.qmd:99 | "When the user selects (or the pipeline pre-selects) a type of data" | HOME.md section 3 agrees for pipeline data (W6) and a named default |

### visualisation_factory.qmd

| page:lines | what it says | verdict |
|---|---|---|
| visualisation_factory.qmd:12 | Comparison: original plot (left, the Result, always pure) and audited plot (right) | HOME.md section 14 agrees |
| visualisation_factory.qmd:13 | Audit steps reach the plot only after "Confirm and add" at a place; no separate Apply | HOME.md section 12 agrees (D-0782, D-0672) |
| visualisation_factory.qmd:14 | "Annotation Gate (Phase 12-B): mandatory justification modals for all Tier 3 transformations", soft note aesthetic | STALE: HOME.md section 12 (D-0782 verified: the reason is typed once in the entry of the right panel; no modal) |
| visualisation_factory.qmd:11,30-59 | "UI-driven filters are applied as late as possible at the VizFactory gate"; "These operators are the UI contract between the Filter builder (`home_theater.py`) and VizFactory" | STALE: HOME.md section 5 (D-0327 verified: HOME passes no exploration filter to VizFactory); operator list also omits `between` (rules_viz_factory.md); belongs to the plot engine |
| visualisation_factory.qmd:17 | Link to `audit_pipeline.qmd` on Comparison Mode and tiers | link to a page not in this list (not read) |
| visualisation_factory.qmd:149-184 | Automatic axis label adjustment | belongs to the plot engine (HOME.md section 25: auto-label rules need a spec) |

### environment_variables.qmd

| page:lines | what it says | verdict |
|---|---|---|
| environment_variables.qmd:24 | With the selector visible and no recipe named, HOME opens on the empty choice "Choose a data analysis template"; a named recipe with a bug: selector visible = empty choice and the error shown; selector hidden = the app stops | HOME.md section 3 agrees (D-0765, D-0767) |
| environment_variables.qmd:25,202-208 | `SPARMVET_PIPELINE_DATA` / `pipeline_data`: HOME copies every listed file into the session with no question, all or none | HOME.md section 3 agrees (D-0974, D-1007) |
| environment_variables.qmd:26 | `SPARMVET_USER_DATA` holds sessions, data copies, logs and the copy of every export | belongs to the deployment / export documents |
| environment_variables.qmd:161 | The data of a recipe is checked when chosen, never by itself; missing file named; wrong file refused as a file; recipe never removed because of its data; a table with no rows is accepted with a warning | HOME.md section 3 agrees (D-0760, D-0763, D-0764, D-0745) |
| environment_variables.qmd:170 | `listed_data_analysis_recipes` narrows what HOME offers; a recipe added later is not offered until listed | HOME.md section 3 agrees (not stated there; compatible with "new template files need a restart") |
| environment_variables.qmd:185 | `show_recipe_name: false` hides the banner of the open recipe in HOME | HOME.md section 2 agrees |
| environment_variables.qmd:71 | `qa` app features: `ghost_save: false` | belongs to app features |

### connector.qmd

| page:lines | what it says | verdict |
|---|---|---|
| connector.qmd:117 | "Absolute paths inside `locations`: all sub-paths must be relative to `project_root`" | belongs to the deployment document; STALE against D-1225 / `workspace_standard.md` (an absolute `locations` path is used as it is) |
| connector.qmd:154 | The connector `resolve_paths()` "returns the five authoritative location paths" | belongs to the deployment document; STALE: three locations, `raw_data` removed (D-1102 verified) |
| connector.qmd:165-199 | `pipeline_data`: ONE file copied into a session with no question; all or none; HOME names every reason where the plots would be; no hidden fallback; a new page on the same run reads the session already made; a new run is another session; the example data is not offered in a pipeline deployment | HOME.md section 3 agrees (pipeline data, D-0974, D-1007, D-0968); belongs to session_register.md section 5.5 |
| connector.qmd:220-233 | The "Data Ingestion section in System Tools" is suppressed when `data_ingestion_enabled: false`; a standalone scientist can do everything except upload new data | STALE name: HOME.md section 16 and 22 call it the Data Import panel (multi-file part); also, metadata upload stays available, so "except upload new data" is not exact (HOME.md section 16, rules_app_features_flags.md Group C) |

### blueprint_data_analysis_recipe_authoring.qmd

| page:lines | what it says | verdict |
|---|---|---|
| blueprint_data_analysis_recipe_authoring.qmd:85,449 | A recipe names no data file; the files are listed in `<recipe id>.data.yaml` (path relative to the recipe's folder, may go up with `..`, may be absolute or start with `~`) | HOME.md section 3 (example data) agrees (D-1022, D-1225 verified) |
| blueprint_data_analysis_recipe_authoring.qmd:92 | "If your TSV has a header `Sample_ID` but your recipe says `sample_id`, the column will be silently skipped" | STALE: HOME.md section 3 and 16 (a declared column that is missing refuses the FILE, naming it; D-0763; strict import per rules_agent_role_bioscientist.md, D-0034) |
| blueprint_data_analysis_recipe_authoring.qmd:102,146 | The text `NA` is a plain value unless listed in `null_values`; `na` keeps or removes rows with no value; NaN counted apart and untouched by `na`; the count "N rows have no value in the column" is shown before choosing | HOME.md section 6 agrees (D-0042, D-0043, ADR-103; wording of the step is D-0811) |
| blueprint_data_analysis_recipe_authoring.qmd:435 | "Switch to HOME and reload the data analysis recipe: your new tab appears" | STALE: HOME.md section 3 "A changed template" (D-0954, D-0958 verified, D-1060): a session keeps its own copy; HOME shows an amber notice with "Keep my copy" and "Start a new session on the new template"; there is no update button |
| blueprint_data_analysis_recipe_authoring.qmd:464 | `labels` on a join: display name of columns, "shown in the audit dialog and as plot titles" | possibly STALE: the audit dialog with plot choices is gone (HOME.md section 11, D-0672); HOME.md does not say where join labels are shown; open |
| blueprint_data_analysis_recipe_authoring.qmd:227-231 | Join types `inner`, `left`, `full`, `semi`, `anti` offered; `full` and `anti` described without the limit that the lineage does not follow them yet | belongs to recipe_format_spec.md; HOME.md section 9 says anti, right, full and cross are not followed yet (the page does not warn) |
| blueprint_data_analysis_recipe_authoring.qmd:13-440 (rest) | Authoring in BLUEPRINT (TubeMap, forms, Apply, Save, branching, validation) | belongs to BLUEPRINT.md (not HOME) |

### viz_gallery.qmd

| page:lines | what it says | verdict |
|---|---|---|
| viz_gallery.qmd:11,17 | The Gallery is a static reference browser; the user copies the YAML by hand into their own recipe; no in-app upload | HOME.md section 1 agrees (no handoff; ADR-093) |
| viz_gallery.qmd:25 | The Gallery's per-example transformation chain is "separate from HOME's mandatory per-node `reason` field in the Tier 3 audit trail" | HOME.md section 12 agrees that a reason is mandatory; STALE wording "per-node" and "Tier 3 audit trail" (HOME.md section 8 and 12: one reason per decision, steps at T1, T2 or T3 places) |
| viz_gallery.qmd:35-51 | Gallery bundle files and commands (`libs/viz_gallery/assets/...`, six taxonomy fields in the recipe `info`) | belongs to GALLERY.md; looks STALE against `rules_gallery_standards.md` (previews by `assets/scripts/gallery_previews.py`; taxonomy in the plot entry; `info` holds five other keys); not HOME |

### reproducibility_same_input_same_output.qmd

| page:lines | what it says | verdict |
|---|---|---|
| reproducibility_same_input_same_output.qmd:19 | A different "first 100 rows" in the Data Preview is a symptom of unstable row order | HOME.md section 7 agrees (100 rows by default) |
| reproducibility_same_input_same_output.qmd:41 | "A seed fixed by an audit step wins over both ... HOME draws no seed" | partly STALE: HOME.md section 14 (D-0341 verified: how a reshuffle is written as an audit step is not decided; the pin is kept per plot in `t3_plot_overrides` and listed as a plot seed in the export) |
| reproducibility_same_input_same_output.qmd:77 | The Reshuffle arrangement button pins the seed into the plot's T3 `aesthetic_override`; exported and listed as a `random_seed` step | HOME.md section 14 agrees that a pinned seed is exported; wording `aesthetic_override` and "step" is STALE (D-0665 verified: authoring removed; HOME.md calls it a plot seed); the page does not say Reshuffle is only offered in Audit mode and hidden when the recipe fixes the seed (D-0341, D-0052) |
| reproducibility_same_input_same_output.qmd:22-30 | Order rules named by old action names (`join`, `summarize`, `drop_duplicates`, `value_counts`) | belongs to the data engine; old names (prefixed names `polars_...`, D-0036) |

### index.qmd (docs/index.qmd)

| page:lines | what it says | verdict |
|---|---|---|
| index.qmd:14,18 | Users upload results from a pipeline and associated metadata | HOME.md section 16 agrees (Data Import) |
| index.qmd:30-36 | "Filter Message Flow" sequence diagram, included from `foundations/_sequence_data_flow.mmd` | not verified: the included file was not part of the list; a filter flow diagram should match HOME.md section 5 and 6 (filters change only the table viewed) |
| index.qmd:55 | The Audit Pipeline page covers "Tiers 1-3 and Exploration and Audit mode, with Compare (the original and the audited plot)" | HOME.md section 4 and 14 agree |
| index.qmd:59-61 | Deployment Guide and UI app features pages | belongs to app features / deployment |

### troubleshooting/index.qmd (second `index.qmd`)

| page:lines | what it says | verdict |
|---|---|---|
| troubleshooting/index.qmd:139-140,447 | Three required locations; `cache` and `raw_data` removed; only `data_analysis_recipes` and `gallery` must pre-exist | belongs to the deployment document (agrees with D-1102 verified) |
| troubleshooting/index.qmd:193,209-210 | Valid app features IDs: six (static ... qa) | belongs to app features; incomplete: `web-demo`, `demo-vetinst` and the release file also exist (rules_app_features_flags.md) |
| troubleshooting/index.qmd:237-248 | The audit (`t3_sandbox_enabled`) requires comparison, sessions and export; comparison requires the audit | HOME.md section 22 agrees (D-0018) |
| troubleshooting/index.qmd:432-435 | Known panel types include `blueprint_nav`, `blueprint_logic`, `gallery_search` | belongs to app features; STALE names against `ui_implementation_contract.md` section 11d (`blueprint_main`, `gallery_main`, `blueprint_surgeon` and others); the HOME panels listed (`data_analysis_recipe_info`, `deployment_info`, `data_analysis_recipe_choice`, `filters`, `data_import`, `export`, `session_management`, `audit_stack`, `notification_log`) agree with HOME.md section 2 |
| troubleshooting/index.qmd:574 | "The app's Home Theater derives all tabs from `analysis_groups`" | HOME.md section 5 agrees for Exploration; in Audit mode there are no plot tabs (HOME.md section 10, D-0657) |
| troubleshooting/index.qmd:511 | The recipe is set by `default_data_analysis_recipe` "or the data analysis recipe selector dropdown"; recipes live under `testing/recipes/` | HOME.md section 3 agrees (selector); path is deployment-specific |

### audit_benchmarks_st22.qmd

| page:lines | what it says | verdict |
|---|---|---|
| audit_benchmarks_st22.qmd:39 | Runtime switching of app features was removed (ADR-053); an app features is chosen at launch | HOME.md section 22 agrees (only flags gate, ADR-053) |
| audit_benchmarks_st22.qmd:69-70 | The Data Import panel runs the ingestion's own read of an uploaded file before anything is written; a header typo raises an `IngestionError` naming the expected headers | HOME.md section 16 agrees (D-0763, check before anything is written) |
| audit_benchmarks_st22.qmd:60-64 | Cache keys (`tier1_key`, `tier2_key`) in Parquet metadata | belongs to the data engine |

### viz_factory_components.qmd

| page:lines | what it says | verdict |
|---|---|---|
| viz_factory_components.qmd:125 | `ui_label` is the plot name: the tab in HOME and the heading of the export report | HOME.md section 5 agrees |
| viz_factory_components.qmd:481-530 | Gallery taxonomy: six axes in the recipe `info` block (`info.family`, `info.pattern`, ...) | belongs to GALLERY.md; looks STALE against `rules_gallery_standards.md` (taxonomy is in the plot entry; `info` holds `ui_label`, `description`, `contact`, `submission_date`, `source_url`); not HOME |
| viz_factory_components.qmd:1-475 (rest) | Plot components, geoms, scales, themes, facets, the IDE catalog | belongs to the plot engine (no HOME statement) |

### front_page.qmd and audit_scripts.qmd

| page:lines | what it says | verdict |
|---|---|---|
| front_page.qmd (20 lines) | read in full, no HOME statement | (none) |
| audit_scripts.qmd (393 lines) | read in full, no HOME statement | (none) |

#### Counts

- Pages read in full: 20 (one name, `index.qmd`, matched two files, both read).
- Rows: 96 table rows with a verdict.
- STALE or partly STALE rows: 19 (blueprint_architect 3, good_practice_recipes 4, developer_workflow 1, core_architecture 2, visualisation_factory 2, connector 1 (System Tools) plus 2 deployment-only, blueprint_data_analysis_recipe_authoring 2 plus 1 possible, viz_gallery 1, reproducibility_same_input_same_output 2, release_howto 1 internal, hash_schema 1 possible, deployment_guide 1 plus 1 internal, troubleshooting 1 panel names). Of these, the ones that contradict HOME.md directly: blueprint_architect:133, :145-153, :285; good_practice_recipes:23, :117, :155; developer_workflow:40; core_architecture:80; visualisation_factory:11/30-59, :14; blueprint_data_analysis_recipe_authoring:92, :435; connector:220-233; viz_gallery:25; reproducibility_same_input_same_output:41, :77.
- Not verified: the pages `audit_pipeline.qmd`, `reproducible_plots.qmd`, `ui_app_features.qmd` that these pages link to (not in this list), and `foundations/_sequence_data_flow.mmd`.

### L.2 Reader B

#### Docs full read B: HOME statements in 19 docs pages, compared with .claude/design/spaces/HOME.md

Method: every page below was read end to end with the Read tool (long page in parts of 350 lines), HOME.md read first (614 lines). Ledger checked for D-0665, D-0672, D-0675 (all exist, taken by Eve).

#### Pages and line counts (all read in full)

| Page | Lines | Status |
|---|---|---|
| docs/reference/development_rules.qmd | 237 | read in full |
| docs/deployment/dependencies.qmd | 66 | read in full |
| docs/appendix/transformer_actions.qmd | 1027 | read in full |
| docs/appendix/test_lab_rationale.qmd | 51 | read in full |
| docs/workflows/wrangling.qmd | 284 | read in full |
| docs/workflows/transformer_integrity.qmd | 202 | read in full |
| docs/workflows/test_lab_sdk.qmd | 65 | read in full |
| docs/user_guide/data_literacy.qmd | 62 | read in full |
| docs/reference/testing.qmd | 82 | read in full |
| docs/reference/developer_how_to.qmd | 156 | read in full |
| docs/reference/decorator_testing.qmd | 78 | read in full |
| docs/reference/debugging_pipelines.qmd | 66 | read in full |
| docs/foundations/data_contracts_adr.qmd | 220 | read in full |
| docs/foundations/core_architecture_code.qmd | 83 | read in full |
| docs/deployment/portable_release.qmd | 19 | read in full (it includes `_tester_guide.md`, not in my list, not read) |
| docs/appendix/Standards_yaml.qmd | 293 | read in full |
| docs/appendix/Shiny_flavors.qmd | 6 | read in full |
| docs/appendix/Libraries_choices.qmd | 10 | read in full |
| docs/appendix/AI_and_development_process.qmd | 65 | read in full |

#### Rows: HOME statements

| page:lines | what it says | verdict |
|---|---|---|
| development_rules.qmd:173 | Global/E2E test: "If I pick a data analysis recipe in the UI, do I see its `analysis_groups` tabs and plots render?" | HOME.md section 3 and 5 (agrees: template choice, group tabs from `analysis_groups`) |
| development_rules.qmd:86 | Runtime errors in a handler are shown with `make_notifier()` and appended to the in-session Alerts log (`notification_log`, last 20 entries), no persisted log file | HOME.md section 20 (agrees on notice plus Alerts panel; the "last 20" and "no persisted file" are not in HOME.md, detail belongs to ui_implementation_contract / app/shared; note: the audit log and id log ARE persisted files, HOME.md sections 15, 19, so "no separate persisted log file" is true only for the Alerts log) |
| development_rules.qmd:100 | "In case of manual upload the user is responsible that the data conforms to the data contract" | HOME.md section 16 (partly stale: the Data Import check reads the whole file and refuses a non-conforming file before anything is written, D-0763; the sentence puts the burden on the user and omits the check) |
| development_rules.qmd:173 (same table) | "Component Tests: Does the UI layout load without crashing?" | belongs to testing docs (no HOME statement) |
| data_literacy.qmd:34-41 | HOME's audit mode (Tier 3) is not a wrangling sandbox, no action picker; "it only lets you filter rows, exclude rows, drop columns, or override plot aesthetics, each committed as a reason-gated audit decision" | HOME.md section 1 and 8 (agrees: not a wrangling sandbox, filter and drop steps, reason) BUT STALE: contradicts HOME.md section 14 and section 1: override of plot aesthetics removed (D-0665, ledger line verified: Plot Style pop-up removed; small aesthetic changes deferred D-0145); "exclude rows" is the third kind "removal by key" only in the check of an audit recipe (HOME.md section 8, D-0322), not a user control; the HOME steps are a condition on rows and a column drop (D-0672) |
| data_literacy.qmd:40 | Link text "The Audit Pipeline" to `audit_pipeline.qmd` | the target exists as docs/user_guide/audit_pipeline.qmd (the link path as written, relative to user_guide, resolves); that page is outside this read; belongs to docs_pages checklist |
| test_lab_rationale.qmd:14-16 | "The 'Audit Stack' (the T3 right-sidebar panel in HOME that records row filters, exclusions, and column drops with a mandatory reason)" | HOME.md section 13 (STALE wording: the panel is called "Pipeline Audit" and follows the item shown, one accordion per tier; steps are conditions on rows and column drops, "exclusions" is not a user step; "T3 right-sidebar panel" is wrong: steps are written at T1, T2 or T3 places, D-0662, D-0675; mandatory reason agrees, HOME.md section 12) |
| test_lab_rationale.qmd:47-48 | Gallery has no interactive handoff into any other space, Test Lab included (ADR-093) | HOME.md section 1 (agrees: no in-app handoff, GALLERY hands nothing into HOME) |
| test_lab_rationale.qmd:45-46 | Test Lab gated by `test_lab_enabled`, "developer/qa app features only" | belongs to app features (rules_app_features_flags.md: D-1185 says one switch, on in the release for scientists and developers; "developer/qa only" is likely STALE, not a HOME matter) |
| wrangling.qmd:24-26 | Tier 3 Leaf is "UI Reactivity & Audit", gated by the Audit Gatekeeper (ADR-026); "No filters can be materialized without a user-provided justification comment"; `VizFactory` "applies final filters" | HOME.md section 12 (partly agrees: no step without a reason; STALE: VizFactory applies no final filters from HOME since exploration filters never reach a plot, D-0327, and audit steps are applied in the data, not in the plot, HOME.md section 1 and 8, D-0662; "Tier 3 Leaf" as "UI reactivity" mixes exploration with T3) |
| wrangling.qmd:16 | "Wide-to-Long Guard: if a transformation results in an empty dataset the system triggers a 'Null State' UI notification" | HOME.md section 3 (a table with no rows is valid, with a plain warning beneath the selector, D-0745) STALE or unverified: the WrangleStudio guard is BLUEPRINT; for HOME the rule is a warning, not a "Null State" notification; belongs to data engine / BLUEPRINT |
| data_contracts_adr.qmd:24 | `info.ui_label` is the name of the recipe: "HOME banner and lists; optional: without it the file name is shown"; `info` is free-form "any key you want shown in HOME" | HOME.md section 2 (recipe banner): agrees on ui_label and file-name fallback; STALE on "any key you want shown in HOME": HOME.md section 2 says nothing else of `info` is read in the banner (D-0410, D-0470); the left-panel Info panel shows more (HOME.md section 2 lists Info) so partly true |
| data_contracts_adr.qmd:171 | `labels` maps a column to the display name "shown in the audit dialog and as plot titles" | HOME.md sections 8, 11 (STALE: the audit dialog is gone since D-0672/D-0675; steps are tried in the step bar and fold-out; `labels` in HOME now appears in the filter and step text per the contract, and as default axis title per Standards_yaml) |
| data_contracts_adr.qmd:111 (via Standards_yaml.qmd:111) | A plot entry may have a `tier3` "the steps of the audit; the app does not read it yet" | belongs to recipe_format_spec.md / data engine (HOME.md section 8: an audit step at a T3 place is written into the audit copy; the plot's own tier 3 steps ARE read by the opening build and by `materialize_tier3`, rules_data_engine.md, D-0343; so "the app does not read it yet" is STALE) |
| data_contracts_adr.qmd:98-100 | Optional metadata; missing ingredient stops the build with an error that names the dataset | HOME.md section 3 (partly: HOME shows a missing file as a named waiting table, D-0764, and does not stop; the "stops the build" is the engine's behaviour; ADR-107 says a table that cannot be built does not refuse the template at opening, HOME.md section 3 "The opening build"; note) |
| data_contracts_adr.qmd:138 | An entity id table states a `completion` block; the app adds a line for each entity id the table lacks before tier 1 | HOME.md section 19 (agrees in principle: id warning, "missing in original table"); detail belongs to data engine / recipe_format_spec |
| Standards_yaml.qmd:5 | "You can request it through the **Request Implementation** button in the app!" | not in HOME.md (no such button listed in any HOME panel). The string exists in app/modules/help_registry.py:38, but HOME.md says nothing; unverified whether it is shown in HOME, probably BLUEPRINT help; flag to the HOME owner: either add or the doc is stale |
| Standards_yaml.qmd:276 | An included fragment that repeats its key is refused by the recipe check (F01), "so HOME does not accept such a data analysis recipe" | HOME.md section 3 (agrees: a template with a structure bug is not in the list, with the reason shown beneath the selector) |
| Standards_yaml.qmd:47 | `label` "Human-readable label for UI filters and plot axes" | HOME.md section 6 (the Filters panel uses column labels; not stated in HOME.md; belongs to recipe_format_spec; also inconsistent inside the page: lines 17 and 31 use `ui_label` for the same thing) |
| Standards_yaml.qmd:48 | `is_entity_id` "used to join a table with the metadata and to find the entity's rows, for example to remove an entity from the analysis"; "Informational: join keys are written in the join step" | HOME.md section 8 and "Remove from all the data" (section 13): contradicts itself inside the sentence; belongs to recipe_format_spec (D-0313, D-0082: the entity key drives the key warning and "remove from all tables"; so "Informational" is only about the join, not about HOME's key warning) |
| core_architecture_code.qmd:9 | "Apply the 3-Tier lifecycle" ... Gallery, Blueprint, Test Lab library roles | belongs to data engine / architecture (no HOME statement; line 11 `libs/viz_gallery` link and line 12 text are not HOME) |
| core_architecture_code.qmd:14-15 | `app/src/server.py` "Thin Shiny server that wires libraries", `ui.py` "Static HTML/CSS shell and widget layout. No data logic." | HOME.md section 24 (code modules): agrees at coarse level; HOME.md names `home_theater.py` and its handlers; belongs to rules_app_structure.md |
| debugging_pipelines.qmd:7 | `IDReconciliationEngine` "from the TEST_LAB user space or directly in Python" | HOME.md section 1 and 19 (agrees: cleaning ids lives in TEST_LAB; HOME never changes an id, D-0596, D-1178) |
| debugging_pipelines.qmd:49 | Many-to-many: "refine your `wrangling` recipe with a more specific `regex_extract` or `filter`" | STALE (belongs to recipe_format_spec: no `wrangling` key, no `regex_extract`/`filter` actions; HOME.md section 1: HOME does not clean ids) |
| dependencies.qmd:15,46 | "If the first start cannot fetch Quarto or LaTeX the app still starts and says so; the report of an export is then not rendered" | HOME.md section 18 (Export panel: not stated; belongs to export_specification.md and release docs; no conflict) |
| testing.qmd:64 | Test that "the data analysis recipe selector and the `analysis_groups`-driven tabs populate correctly based on the loaded recipe" | HOME.md section 3, 5 (agrees) |
| testing.qmd:65 | Test that a library error is caught and shown as a UI notification instead of crashing the app | HOME.md section 20 (agrees: errors shown plainly; also section 3, a plot error shows in its place) |
| testing.qmd:44-50 | Ingestion check = Data Import panel check, `app/tests/test_import_test_files.py` | HOME.md section 16 (agrees: the check of Data Import is the ingestion's own read); test mapping belongs to testing |
| developer_how_to.qmd:11 | Issue template: "What app features were you in? What UI tab were you using?" | HOME.md section 22 (the app features file switches HOME panels on or off): agrees; "UI tab" is vague (HOME has group tabs in Exploration and none in Audit mode, HOME.md sections 5, 10) |
| decorator_testing.qmd, wrangling.qmd:34-80,136-237, transformer_integrity.qmd, transformer_actions.qmd (all 1027 lines), development_rules.qmd:124-241, core registry sections | Transformer actions, decorators, registry, debug scripts, 1:1:1 pairs, Polars order rules, join rules | belongs to data engine / transformer docs; no HOME statement |
| transformer_actions.qmd:3-5,7-101 | Every action is surfaced in the Blueprint Architect IDE picker; form generation from `ui_schema`; widget `color` "Fill / colour overrides" (line 50) | belongs to BLUEPRINT design; line 50 "Fill / colour overrides" echoes the removed HOME colour override (D-0665; HOME.md section 14) and is stale wording, though the widget itself belongs to BLUEPRINT |
| transformer_actions.qmd:1.2 (196-208) and wrangling.qmd:175 | `modif_filter`: `na` says what happens to a missing value; `remove` drops, `keep` keeps; a NaN is not a missing value and `na` does not touch it | HOME.md section 6 "Missing values" (agrees: the same rule, ADR-103 point 5; the action is the recipe step an audit step is written as, HOME.md section 8) |
| transformer_actions.qmd:701-731 (top_k, bottom_k) | Suggestion to use `polars_rank` and `modif_filter` to keep ties | belongs to data engine (no HOME statement); relates to HOME.md section 11 warning "a removal after head, sample or unique" only in spirit |

#### Pages with no HOME statement after the full read

- docs/deployment/dependencies.qmd (66 lines): read in full, no HOME statement (the two lines on the export report belong to export_specification.md / release docs; listed above for completeness).
- docs/appendix/Shiny_flavors.qmd (6 lines): read in full, no HOME statement.
- docs/appendix/Libraries_choices.qmd (10 lines): read in full, no HOME statement.
- docs/appendix/AI_and_development_process.qmd (65 lines): read in full, no HOME statement.
- docs/deployment/portable_release.qmd (19 lines): read in full, no HOME statement in the page itself; it includes `_tester_guide.md` (not in my list, not read; probably has HOME text, to be read by whoever has docs/deployment).
- docs/workflows/test_lab_sdk.qmd (65 lines): read in full, no HOME statement.
- docs/reference/decorator_testing.qmd (78 lines): read in full, no HOME statement.
- docs/workflows/transformer_integrity.qmd (202 lines): read in full, no HOME statement.
- docs/appendix/transformer_actions.qmd (1027 lines): read in full, no HOME statement (one stale echo of the colour override widget, listed above).

#### Summary of stale rows (for the HOME owner)

1. data_literacy.qmd:36-41: "override plot aesthetics" and "exclude rows" as HOME audit controls (HOME.md sections 1, 8, 14; D-0665, D-0672).
2. test_lab_rationale.qmd:14-16: "Audit Stack ... T3 right-sidebar panel" (HOME.md section 13: Pipeline Audit, per-tier accordions, places T1/T2/T3).
3. wrangling.qmd:24-26: Tier 3 as "UI reactivity" and "VizFactory applies final filters" (HOME.md sections 1, 5, 8; D-0327, D-0662).
4. data_contracts_adr.qmd:171: `labels` "shown in the audit dialog" (the dialog is removed, D-0672, D-0675).
5. data_contracts_adr.qmd:111 / Standards_yaml.qmd:111: plot `tier3` "the app does not read it yet" (belongs to recipe/data engine; rules_data_engine.md says the plot's own tier 3 steps are read, D-0343).
6. development_rules.qmd:100: only the user is responsible for uploaded data (HOME.md section 16: the Data Import check refuses a non-conforming file).
7. development_rules.qmd:86: "no separate persisted log file" is true only of the Alerts log; HOME.md sections 15 and 19 describe persisted audit and id logs.
8. Standards_yaml.qmd:5: "Request Implementation" button, not in HOME.md (exists in help_registry.py; not verified where it shows).
9. wrangling.qmd:16: "Null State" notification for an empty result (HOME.md section 3: a table with no rows is valid with a plain warning, D-0745).
10. test_lab_rationale.qmd:45: "developer/qa only" for Test Lab (app features, not HOME).

### L.3 Included files read in full by the HOME builder

| Page and lines | What it says | Disposition |
|---|---|---|
| `deployment/_tester_guide.md` (147 lines, included by `portable_release.qmd`) | Release and install guide; HOME statements: choose the recipe in the list on the left of HOME (line 115); a recipe with a problem is listed beneath the list with its reason and contact, or HOME names the missing data file (117); the demo data is copied into the session after one question (100); a session keeps its own copies of its recipe and data (101); a session made with another app or library version is refused with a plain message (131); cgMLST ships without data, upload in Data Import (58) | agrees: HOME.md sections 3 (list, gate, example data), 16 (Data Import), 17 (sessions); the rest is release, not HOME |
| `foundations/_sequence_data_flow.mmd` (16 lines, included by `index.qmd`) | A user moves a slider (Year > 2002), the filter goes to the server, Polars filters, Plotnine draws, the updated plot is shown | STALE: an exploration filter never changes a plot (HOME.md section 5, D-0327) |
