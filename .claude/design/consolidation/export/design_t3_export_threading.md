# Checklist: design_t3_export_threading.md

**Complete: yes.** After the new page is read and accepted, this file holds no unique content (candidate for removal by Eve; D-1258: delete only what its source of truth holds).

| Element of the source | Where it went |
|---|---|
| Banner: partly superseded by ADR-099 (steps at T1, T2 or T3 into a copy of the recipe) | section 4 (the audit recipe replaces the per-plot fork, D-0324) |
| Row: audited filters, exclusions, column drops applied to the plot and to `T3_data_<plot>.tsv`; recorded in `audit_steps.yaml` (`steps_by_place`) and the report; the audit copy `PlaceAudit` | section 5 and section 7 |
| Row: exploration filters never exported (ADR-098, D-0327); test `test_export_view_consistency.py` | section 1 (rule 2) and section 14 (tests) |
| Row: `t3_plot_overrides` recorded in `audit_steps.yaml` as `t3_aesthetic_overrides`; not applied to the rendered plot; REMOVED since FLOW-3 (D-0665); only the Reshuffle seed pin stays | section 7 (`plot_seeds`; the aesthetic overrides are removed; the code still writes `t3_aesthetic_overrides`: section "Where the built code differs", C2). The plot cascade tier L5 (`VIZFAC-T3-OVERRIDE-1`) is the plot-engine document |
| Row: no new T3 node types (rename, derive, pivot); only filter and drop | section 7 (step kinds): the allowed list of audit steps is the HOME audit document (D-0322) |
| The lineage trail: `lineage/lineage_graph.json` (shared-node graph of every plot in scope), recipe files under `data_analysis_recipes/<recipe>/`, built from `build_plot_lineage` (ADR-074) | section 3 and section 10; the file's future (the recipe graph `utils.recipe_graph` replaces it) is decided by D-1273 (the file stays now, the recipe graph replaces it when built); the PURPOSE of the recipe files and the lineage (follow a plot from its schema through the joins to the plot spec) is in section 3 (row `data_analysis_recipes/<recipe>/`) |
| Not built, kept in the plan: the audit-recipe copy, the hash legs, the exclusion and attrition tables (`home_stage2_mechanism_spec.md` section 4, package P10) | section 4 (audit recipe: built since) and section 6 (exclusion and attrition tables, the legs: target only) |
| Evidence class: read of `export_handlers.py` on 2026-11-13, not re-run | not carried: evidence statements of a past check are not rules |
| The lines `audited_frame` and `plot_content_rules` are gone (stated here) | section 7 (stale source lines): contract 7.2 rules 3 and 4 still name both; documentation fix D2 |
