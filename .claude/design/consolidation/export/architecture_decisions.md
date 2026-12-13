# Checklist: .claude/knowledge/architecture_decisions.md (ADR-047, ADR-069, ADR-089, ADR-097, ADR-099 point 8, ADR-090 point 2)

**Complete: yes.** The ADR log is a record: entries are NOT changed or deleted by this task (D-1259 moves the content into the design documents first; the entries are then removed by a later step). Below, "carried" means the content is in the new page.

| Element of the source | Where it went |
|---|---|
| ADR-047 §1 Bundle structure: zip name, `plots/`, `data/`, `recipes/<proj>/`, `FILTERS.txt`, `report.qmd`, `README.txt` | section 3 (the names are replaced by the built ones); `FILTERS.txt` dropped (D-0327) |
| ADR-047 §2 No Trace No Export (filters in `FILTERS.txt`) | replaced: the amendment (2026-11-06) holds: only audited steps with a reason are exported; section 1 |
| ADR-047 §3 Tier-aware data policy (T1 and T2 always; T3 for advanced personas with the T3 tier active) | replaced by the Result model (D-0179, D-0343): section 5 |
| ADR-047 §4 Preset policy `web` SVG / `publication` PNG at least 600 DPI | replaced by the plot format and quality fields (D-0294): section 2; the DPI meaning of "quality": built state not checked |
| ADR-047 §5 Deferred elements (ghost save to `user_sessions`, per-plot checkbox) | section 14 (deferred); the ghost save is the sessions document |
| ADR-047 §6 Implementation location | section 14 |
| ADR-047 §7 Scope toggle 3-way | replaced by D-0292: section 2 |
| ADR-069 Rule 1: all provenance fields in every export, no flag, no opt-out | section 6 (with its own note that the rule was not re-checked for both modes) |
| ADR-069 Rule 2: the provenance fields table (`data_batch_hash`, `manifest_sha256`, `decision_hash`, `git_commit`, `release_version`, `created_at`, `manifest_name`, `persona_id`, `active_tier`, `software_versions`, `data_source_paths`, `t3_recipe`, `plot_id` + `group_id`) | section 6, paragraph "The full provenance set in README and report" (every field named; `decision_hash` retired by D-0345; `persona_id` and `manifest_*` are old names: built field names not checked) and the run-file table | <!-- audit:allow-old-word -->
| ADR-069 note: passive (exploration) filter state is not in the audit trail | section 1 |
| ADR-069 Rule 3: image and binary metadata (PNG iTXt, SVG metadata, PDF XMP, prefix `sparmvet:`, eight minimum fields) | section 5 |
| ADR-069 export surfaces table; implementation tasks EXPORT-HASH-2, EXPORT-VERSION-1, EXPORT-IMG-META-1, EXPORT-AUDIT-COMPLETE-1; `build_export_provenance()` | section 6 and section 14 (tasks are records, not format) |
| ADR-069 Amendment 2026-05-09: per-source-file hash table in README and report | section 6 |
| ADR-089 point: the export reads T1 and T2 through the key-checked orchestrator; the "reuse the anchor" shortcut is gone | section 5 |
| ADR-089 `manifest_sha256`: hash of the file set | section 6 (`data_analysis_recipe_sha256`) | <!-- audit:allow-old-word -->
| ADR-090 point 2 and the 2026-11-15 note: the seed is fixed at 0, written in the recipe or audit recipe; the seed pin carried into the exported recipe | section 1 (rule 3) and section 6 (seeds); whether a seed field per jitter step carries the audit pin into the exported recipe: not decided (stated in ADR-090), not carried as a rule |
| ADR-097 status notes (D-0350: decision 2 replaced, decision 4 to be replaced) | section 4 (the fork is gone), section 1 (rule 3) |
| ADR-097 decision 1: two export modes, combinable into one zip | section 2 (D-0298) |
| ADR-097 decision 2: the seed per plot via `aesthetic_override` and `last_drawn_seeds` | replaced by D-0056: section 6 (seeds) |
| ADR-097 decision 3: four hash legs (recipe, data, engine, T3 steps) in a consolidated record; the engine leg branches (container: image name, tag, digest; source: git commit, `uv.lock`, Python version); RO-Crate Provenance Run Crate vocabulary where it overlaps; the steps check also at ordinary session Restore | section 6 (paragraph "The engine leg") and section 13 (the legs); the Restore check: the sessions document |
| ADR-097 decision 4: T3 steps reach the engine only through a forked export-time copy of the join | replaced by D-0324 (audit recipe) and contract 7.2 rule 8: section 4 |
| ADR-097 decision 5: no crossing of ADR-082 §4 and ADR-093 | not about export format: stays as architecture (cross-space rule) |
| ADR-097 decision 6: import is file-based only | section 13 |
| ADR-097 decision 7: verification warns, it never blocks | section 13 |
| ADR-097 decision 8: sensitive data is a documentation concern; one non-blocking notice | section 4 |
| ADR-097 "#45" correction: Mode 1 never holds the recipe or raw data; the two modes are complements, repeats minimised; `effective_run.yaml` identical in both modes; Mode 2 adds the frozen recipe and the data files, never plots or report | section 6 (paragraph "The modes are complements") and section 3; the recipe is always in the export, once in the reproducibility part when both are exported: D-1267 (settled) |
| ADR-097 Open items: option A vs B for #47 (a per-plot tier 3); the marker convention `_t3_origin`; the consolidated record's filename and fields; data copied or referenced; import UI placement | option A became the way (steps baked at their place, D-0324); `_t3_origin` is gone with the fork; filename `effective_run.yaml`: section 6; data copied: section 4; import placement: section 13 |
| ADR-099 point 8 and point 15: the export carries steps with reasons, original and audit data, an attrition table, the coverage check, the audit keys, the forked recipe; `exclusions.tsv` | section 6 (attrition and exclusion tables: target only), section 7 (the coverage check, built); the forked recipe: replaced (section 4) |
| ADR-099 point 11 (flags): audit requires export, comparison and sessions | section 2 (D-0018) |
