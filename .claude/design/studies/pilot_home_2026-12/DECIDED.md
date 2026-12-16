# Scout report: DECIDED lines for the pilot-user HOME study

Tags: DECIDED = EVE ledger line, not superseded. CONFIRM = agent reading, provisional, or conflict. OPEN = not decided.
Labels: verified = read at file:line; reasoned = inference from what was read.
Tools: this scout had Read, Grep, Glob and Write only (no git or shell). `git log -S` was NOT run. Git evidence is the reflog `.git/logs/HEAD` only.

## 1. Decided lines that the pilot HOME would touch

| Line | Text (one sentence) | Per-deployment exception? |
|---|---|---|
| D-0327 (ledger :361, DECIDED) | In Exploration a filter changes no plot and no stored table, the opening plots or the export; only audit steps applied with a reason change results. | Not stated |
| D-0179 (ledger :208, DECIDED) | No "My view"; T1 feeds T2 feeds T3 feeds the plot, so any change that affects T3 changes the plot. | Not stated. Conflicts in part with D-0327 for filters (CONFIRM). |
| D-0016 (DECIDED) | Exploration and audit are separate; audit mode replaces My view and Compare; original T1/T2 never changed. Replaced in part by D-0672 and D-0782 (per the ledger's own notes). | Not stated |
| D-0019 (DECIDED) | Exploration has one plot (Result, immutable); refined by D-0180 and D-0802, not replaced. | Not stated |
| D-0310 (ledger :344, DECIDED) | Data choice in Exploration is Source, T1, T2 or T3; a plot with its own tier-3 steps is drawn from the table shown under T3. | Not stated |
| D-0311 (ledger :345, DECIDED) | Exploration filters are cleared when the viewed tier changes; not kept, not checked, not carried. | Not stated. CONFLICTS with the pilot wish that a filter at a place is kept and recomputed. |
| D-0361 (ledger :395, DECIDED) | Exploration filters are cleared on a switch between Exploration and Audit; only applied audit steps are kept and written in the recipe. | Not stated |
| D-0505 / D-0506 (ledger :539-540, DECIDED) | A typed filter value is kept across a plot-tab change only while the viewed table is the same; the filter belongs to the table, not the plot. Not built. | Not stated |
| D-0622 (ledger :768, DECIDED) | In Audit mode the T1 and T2 views show the audited tables; its second sentence (full recipe export and rerun) is replaced by D-1311 (ledger :1558). | Not stated |
| D-1014 (ledger :1169, DECIDED) | A component shared by HOME and GALLERY is tested once. | Not stated |
| D-0005 (ledger :34, DECIDED) | Export = Result + audited steps with reason; exploration never exported; export refuses when files changed since the view. | Not stated |
| "Export holds what the user validated" | `.claude/rules/rules_verification_testing.md:180`: the export is the Result plus the steps sent to audit; exploration never changes a plot and is never exported (cites D-0327). Any new view needs the same source in the bundle. | Not stated |
| ADR-071 (`.claude/knowledge/architecture_decisions.md:2257-2263`) | Deployment hardening, air-gap safety and positive inclusion; status DECIDED, partly implemented. The positive-inclusion text itself was not read further. | Not stated |
| ADR-085 (:4095-4100) | SUPERSEDED: My View replaced by Exploration and audit mode (D-0350, D-0179). | n/a |
| ADR-098 (:5041-5054) | Exploration filters preview on every view; superseded for exploration filters by slice B (2026-11-20, D-0350). Points 7-8 superseded by ADR-105. | n/a |
| ADR-108 (:5448-5459) | One format for export, import and session; export holds the session (original recipe, data, audit steps). DECIDED 2026-12-13, NOT BUILT. | Not stated |
| ADR-093 / user spaces independent | Cited as D-0008 in `.claude/design/studies/whole_picture_2026-11/GOALS_REVIEW.md:54`; the ledger line D-0008 itself was not read. | Not stated |
| App features flags (`.claude/rules/rules_app_features_flags.md:79`) | A deployment can lock a flag in `app_features_override` (the file's example is `data_ingestion_enabled: false`); `metadata_ingestion_enabled` is not overridable. No per-deployment switch for a replacement HOME was found. | Flags only; a replacement HOME is not a flag in what was read |

Note (reasoned): the pilot wish (a filter at T1/T2/T3 recomputes everything built from it) matches D-0178 and D-0179 for what changes T3, but not D-0327 (exploration changes nothing), D-0311 (cleared on tier change) or D-0361 (cleared on mode switch). These are the conflicts to put to Eve, not resolved here.

## 2. What HOME did before 2026-11-20 (My view, ADR-098)

- The model was removed in slice B. Reflog: merge `a43ddd4c` "merge task/slice-b-home" (`.git/logs/HEAD:176`, 2026-11-20); docs `3bfb0050` "slice B ... done" (`.git/logs/HEAD:177`).
- The earlier removal of My view as a decided model: merge `bb90db5c` "Eve's model for filters ... no My view" (`.git/logs/HEAD:43`, 2026-11-16).
- Code commit that removed My view: NOT identified (no git log -S run). Files named by the docs: `app/handlers/home_theater.py` ("strip -> Exploration, mode switch, panel dispatch, plot and table data sources, My view/Compare removed", `.claude/design/home_audit_steps.md:402`, source of the claim: that doc); ledger D-0179 cites `home_theater.py:932-1019` for the old My view (as of 2026-11-16, not re-read).
- Reusable? Not assessed. The ADR-098 text says the old model is "to be amended", and D-0350 has the new code. Reusing the old code would be reasoned, not verified.

## 3. Engine that recomputes downstream from a T1/T2 audit step

- `PlaceAudit.table_lazy(recipe_id, table, tier, nodes, plans, told)`: `app/modules/audit_view.py:89-109` (verified). It returns None when no committed step reaches the table, else `run.audited_table_lazy(table, tier)`.
- `PlaceAudit.run_of`: `app/modules/audit_view.py:56-73`. Memo keyed by recipe hash, data hash and node signature; builds the copy (`audit_copy_for`) and runs `run_audit`.
- `PlaceAudit.plot_lazy`: `app/modules/audit_view.py:75-87`; `_some_step_reaches`: `:111`.
- `AuditRun.audited_table_lazy(table, tier)`: `app/modules/audit_run.py:157-168` (T2 with no own steps reads T1; stored scan).
- `nodes_reaching_node(graph, nodes, node_id)`: `app/modules/audit_places.py:81-89`: a node reaches a table when its place is the table's place or is above it (`graph.below(place)`).
- `build_graph`: `libs/utils/src/utils/recipe_graph.py:643`.
- Lineage "built from" logic: `libs/utils/src/utils/lineage_walk.py` (`walk` at `:883`; downstream plot tables at `:712`; key/drop facts at `:686-694`). `audit_trial.py` exists under `app/modules/`; its functions were not read.
- Reuse for a filter at a place (reasoned): `nodes_reaching_node` gives the "place or above" rule a filter needs. `table_lazy` takes audit nodes with a reason, so a filter would need its own node kind or a separate path. No code was found that accepts a non-audit filter in these functions.

## 4. What assumes samples (one line per entity)

- ID completion: `libs/utils/src/utils/id_completion.py:1-14` (verified). It takes the union of ids from metadata and from every table with `is_entity_id`, and adds a line for each id a table lacks, with a marker column. For repeated ids in a data table this adds lines only for absent ids; it does not de-duplicate (reasoned from the docstring). A completed table with repeated ids is not checked here.
- `is_entity_id` read: `id_completion.py:79-83`; checker: `libs/utils/src/utils/recipe_check.py:412-413` (E02: a population needs an `is_entity_id` field), `:518-521` (only `is_entity_id` columns judged), `:576-577` (FD05).
- Duplicate ids: `libs/utils/src/utils/id_completion.py:462-527` (`DuplicateId`, `duplicate_ids`). The refusal text (`:527-539`) is written for the METADATA file only and says: "Repeats that are real (time points, isolates, runs, several sources) belong in a data table with its own id, not in the metadata." This suggests the rule is one row per id in metadata; for a data table with repeated ids, no refusal was found in this file (verified by reading; the wider check not run).
- Metadata join rules: `.claude/rules/rules_data_analysis_recipe_structure.md:240` (J16, D-0586, D-0633) and `:244` (J17, D-0637; S10; S11, D-0773). They apply only when the recipe has `metadata_schema`. A log study without metadata is not touched; the code of J16/J17/S10/S11 was not located by grep in `libs/utils/src` (the rule text is the only source read).
- Wording: "Sample" in the app handlers: `app/handlers/export_handlers.py:2087` (table column "Samples removed"); `app/handlers/blueprint_handlers.py:2206-2230` ("Sample left-only" / "Sample right-only"); `app/handlers/export_handlers.py:1612` comment. The sample-of-rows uses at `filter_and_audit_handlers.py:297`, `:792` mean a sample of rows, not samples.
- Audit log: `app/modules/audit_log_use.py:25` (the `is_entity_id` columns whose values the audit log writes for removed entities).
- Data Import notice counts: not located in this scout (not checked).
- Would break or mislead for repeated ids (reasoned): the "Samples removed" column in the export (`export_handlers.py:2087`) and the entity-based audit log (`audit_log_use.py:25`) count entities, not rows; the completion adds lines per id, which is wrong for logs where the id is not the unit.

## 5. Export per table/plot, formats, panels, date filter, static deployments

- Export bundle: `app/handlers/export_handlers.py:1004-1005` (`plots/` one picture per plot, SVG by default per D-0294; `data/` T1 TSV for each dataset read by active plots and for each table no plot reads, D-0457). `:1228` one folder per table key (D-1286). `:1344` plot warnings per plot (D-0269). `:1467` one T3 file per plot with audited or tier-3 steps.
- Per-table / per-plot export from the left panel: the export writes all tables and all plots (verified at the lines above); a single-table or single-plot export button was not found by grep (`export_handlers.py`).
- Left panel slots: `app/modules/sidebar_registry.py:22-...` `PANEL_REGISTRY`: Info, Deployment Info, Data analysis templates, Filters (`interactivity_enabled`, `:39-42`), Data Import (`metadata_ingestion_enabled`, `:43-46`), Export (`export_enabled`, `:47-50`), Session (`:51-54`), Pipeline Audit (`t3_sandbox_enabled`, `:55-58`), Blueprint Agent (`:59-61`). Validation: `app/modules/sidebar_validator.py:125-169`.
- Date filters in the filter builder: a `date_range` / `between` value kind is referenced by tests (`app/tests/test_filter_dialog_values.py:195`, `app/tests/test_filter_value_kept.py:58`, `app/tests/test_filter_between_both_values.py:76`). The implementation was not located: no `date_range` or `between` match in `app/handlers/filter_and_audit_handlers.py`. `modif_filter` and `filter_values` were not found by name.
- Static deployments: no rule or ADR text on static deployments was found in `.claude/rules` (grep). The deployment override is in `rules_app_features_flags.md:79`.

## 6. Design notes

- `.claude/design/spaces/FUTURE_SPACES.md`: searched for HOME2, dashboard and static; no match (verified).
- `.claude/design/feature_extension/composite_dashboard_home2.md`: "HOME2" = a composite dashboard user space, a new UI over existing renders, a panel grid (`:1`, `:12`, `:117`); not a second HOME replacing the first. `dashboard_frontend_topology.md` is in the same folder.
- No design note on a configuration-level replacement of HOME was found.

## Not done / limits
- No git log search (no git tool). Commit hashes only from the reflog.
- Several ledger lines were read from truncated grep output and re-read by offset; the text is verbatim from the file.
- No code was changed. Only this file was written.

## Added by the coordinator (git, 2026-12-16)
- The "My view" exploration that changed plots was removed by commit 5d89c451 "feat(home): two modes and a four-value data choice; Exploration is clean" (found with `git log -S "My view" -- app/handlers/home_theater.py`). Its parent 5d89c451^ holds the last code where exploration filters changed plots.
