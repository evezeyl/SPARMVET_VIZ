# Checklist: plot-engine items that earlier consolidations sent to this page

Task CONSOL-PLOT-ENGINE (2026-12-12). Method: `grep -rn -i "CONSOL-PLOT-ENGINE\|plot engine document\|plot_config_cascade\|PLOT-ENGINE"` over `.claude/design/consolidation/*/*.md` found the lines listed below (the lines of this task's own checklists excluded). Every one is a row below. "PE" = `.claude/design/plot_config_cascade.md`. All sources are left unchanged.

**Complete: yes.**

| From (checklist and row) | Element | Where it went |
|---|---|---|
| `home/rules_viz_factory.md` 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19 | Parity, names (1a), aesthetics law, 1:1:1, pushdown and axis text and titles, theme sovereignty, palette, cascade, engines, seed, new random component | `plot_engine/rules_viz_factory.md.md` (row by row) |
| `recipe_format/rules_viz_factory.md.md` 7, 11 to 15 | The same sections, format side in spec | `plot_engine/rules_viz_factory.md.md`; PE 2.2 to 2.4, 3, 4, 5 |
| `recipe_format/plot_config_cascade.md.md` 7, 16, 17 | Tiers, L5 schema, `plot_scope` | `plot_engine/plot_config_cascade.md.md`; PE 3 |
| `recipe_format/rules_data_analysis_recipe_structure.md.md` 7, 14, 18 | Section 10 behaviour, palette resolution, theme default, the discrete-plot typing | `plot_engine/rules_data_analysis_recipe_structure.md.md`; PE 5, 6.2 |
| `data_engine/architecture_decisions.md.md` 19 (ADR-034 viz pre-validation), 31 (ADR-090 point 2 seeds), 52 (ADR-106) | Diagnostic layer for viz, seeded plots, the visualisation library follows the recipe standard | `plot_engine/architecture_decisions.md.md`; PE 7.3, 4, 2 |
| `data_engine/project_conventions.md.md` 18 | `debug_gallery.py` | PE 8 (a command-line runner; it needs the old test recipes: Built differs 4) |
| `home/HOME.md.md` 94, 99 | Engines declared; the axis-text adjustment | PE 2.1 (engine keys; the recipe keys are in spec 7.2); PE 6.1 |
| `home/architecture_decisions.md` 247, 248, 337, 342, 385 | Seeded plots, seed fixed at 0 and written, a seed fixed in the recipe holds, the seed default, ADR-106 | PE 4.1 and 4.2 |
| `home/ui_implementation_contract.md` 47 | Pushdown in the filter builder section | PE 7.2 |
| `home/current_limits.md` 62 | Plot title from the mapped column "NOT merged" | PE 6.3 (built, D-0892; the "not merged" text is stale) |
| `home/home_audit_steps.md` 165; `home/home_audit_reading_guide.md` 41 | The engines declared in the recipe, required (D-0029, D-0034, D-0239, D-0240) | PE 2.1 |
| `home/home_guardrails.md` 16 | Reproducibility rows | PE 1 and 4 |
| `home/docs_pages.md` 28, 112 | `reproducible_plots.qmd`, the reproducibility foundations page | `docs_viz_pages.md` |
| `export/design_t3_export_threading.md` 10 | `t3_plot_overrides` recorded as `t3_aesthetic_overrides`, not applied; removed by D-0665; only the seed pin stays | PE 3.4. The export's wording: `export_specification.md` (the code still writes `t3_aesthetic_overrides`: noted by the export checklist) |
| `home/exploration.md` 14, 15, 16, 17 (`2026-11-17_engine_fields_plan.md`, `_engines_default_and_override.md`, `_recipe_arguments_without_code.md`, `_theme_snippets_design_note.md`) | Engine fields, overrides, dead keys, named themes; a default engine that a tier or plot may override; arguments without code; theme snippets | The decided parts are PE 2.1, 2.3, 5.1, 6.2 (D-0236 to D-0249, D-0256, D-0277). The notes stay as working records. A default engine overridden by a tier or plot (the data side is `data_engine.md` 5.1) is decided as a key `plot_engine` of the entry, else of the recipe (PE 2.1) |
| `home/decisions_2026-11-14.md` 22, 29, 30, 37 | `viz_plan_for_eve.md` (cited by code comments: stays), `evidence/plot_text_code_execution_2026-11-16.md` (cited by `plot_text_check.py`: stays), the viz surveys (working record), `rule_file_proposals/rules_viz_factory_seed.proposal.md` and `rules_viz_factory.md.proposal.md` (the seed default and the parity mandate) | PE 7.1 (the study's rule), PE 2.4 and 4. The S3 question of the seed proposal is answered by D-1275 (the key name PROVISIONAL) |
| `home/studies.md` 72 | `panel/engines/`, `engine_boundary/`, `viz/`, `viz_rename/` | Not opened (working records); the decided parts are in the ledger lines PE cites; `engine_boundary_map.md` stays its own page |
| `home/home_observations_and_future.md` 12, 13 | The future table (another plot engine, maps, interactive plots) and the small engine registry sketch | Not decided; `app/shared/engines.py` `REGISTRY` is the built form (PE 2.1). The feature-extension records (`.claude/design/feature_extension/`: `r_backend.md`, `sankey_flow_geoms.md`, ...) stay as exploration, nothing scheduled |
