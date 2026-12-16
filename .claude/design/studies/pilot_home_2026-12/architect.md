# Pilot HOME: architect viewpoint (panel-architect, 2026-12-16)
Side effect: the agent ran `uv run`, which deleted and recreated `.venv` (08:59); repair dispatched by the coordinator.

Flag: both options reconsider D-0327, D-0311 and the export rule "exploration never exported" (D-0005; rules_verification_testing.md:180) for that deployment.

## Big view
1. Possible. The engine exists and is tested: the audit copy (`app/modules/audit_view.py`, `audit_places.py`); `app/tests/test_audit_view.py:78-125` (filter at T1 and T2, plots beside unchanged, stored tables byte-identical, removal leaves no file; ran: 19 passed). Date range exists (`between`, `t3_translator.py:78-93`, `t3_audit_engine.py` compose_date, between_ends).
2. Recommendation B: a flag on the current HOME; new logic in pure modules + its own handler; one hook in HOME. A (separate module) is cleaner as a rule but needs the theater core taken out of `home_theater.py` (3578 lines) first, else ~1500 copied lines (breaks D-1014).
3. Do not relax "a step needs a reason" (`audit_copy.py:215`); do not store view filters in `home_state["audit_pipeline"]`: a separate view-filter store and copy builder.
4. Real risk: screen and export differ (principle 2).

| Option | Pro | Con | Cost (Sonnet h, reasoned) | Evidence |
|---|---|---|---|---|
| A separate HOME module chosen in server.py | own rules, audit code untouched | output ids clash, choice in server.py; duplicates tabs, preview, error figures, seeds, dialogs unless extracted first; D-1014 | 70-115 (30-50 extraction) | server.py:246; home_theater.py:3440-3578; ui.py:412-448 |
| B flag on current HOME (positive inclusion) | one reader `_resolve_active_lf`, same plot/table code, engine reused | another state in a big file; needs a new word ("view filters"), many hides (strip, mode row, Compare, audit panels) | 40-65 | home_theater.py:820-880, :1570, :404-410 |
| C audit mode with reason-less temporary steps | least code | removes the audit gatekeeper; written into session and audit log. Reject | n/a | audit_comment -> require_reason |

B slices: S1 engine (view copy builder, PlaceAudit takes the builder, own folder) 6-9 h; S2 state + handler (place picker by plain names, filter dialog reuse, active list with remove, cleared on recipe change) 12-18 h; S3 config (flag, fatal dependency: requires t3_sandbox_enabled false, validator, matrix, banner, affected list) 6-10 h; S4 export (bundle and single exports read the same view, provenance lists filters and rows kept of total) 12-18 h; S5 browser tests and docs 6-10 h.

## Detail
- Shared: PlaceAudit.table_lazy, plot_lazy, affected_plots; nodes_reaching_node/plot (audit_places.py:81-89), plots_below; dialog helpers; viz_factory. New pure: view node + view copy builder (fixed truthful comment "view filter (temporary, not audited)"); new handler `app/handlers/view_filter_handlers.py`, registered only under the flag.
- Warts: step ids `audit_<id>_<n>` and `is_audit_id` used by remove_step (naming decision); folder `audit_tables` and name_budget use "audit"; second folder registered in the bootloader.
- Old "My view" (5d89c451^, home_theater.py:506-560): T3 only, no places, no upstream recompute: reuse nothing.
- Decided lines for that deployment: D-0327 replaced by "view filters change what is built from their place" (do not call it Exploration; require t3_sandbox_enabled false); D-0311 meaningless (filter belongs to a place; keep clear on recipe change); D-0361 not applicable; D-0310 strip hidden (new hide, today gated only on interactivity_enabled, home_theater.py:1570); D-0005 export holds filtered tables and plots and must say so; D-0179 supported; ADR-099 audit, D-1014 unchanged.
- Three stores could disagree: applied_filters (home_theater.py:306), audit_pipeline, the new list; under the flag the first must not exist in parallel. View nodes out of home_state (not session-saved, not in audit_steps.yaml); tell the user a reload loses them.
- One engine, not one path: screen `_resolve_active_lf` vs export `_read_plot_table` (export_handlers.py:~1388). Required test: screen and exported file built from the same lazy frame for every plot and table.
- Repeated ids: id completion runs at read time, before filters: safe. Export must say "rows kept of total", never "samples removed" (export_handlers.py:2087; audit_log_use.py:25).
- Individual export: tables TSV (as bundle, export_handlers.py:1501, :1524); plots SVG by default (D-0294) or chosen format (:1411-1426) with provenance embedded; new panel type in PANEL_REGISTRY (sidebar_registry.py:22), gate export_enabled, listed in the deployment's sidebar yaml; Shiny downloads need static ids: drop-down + one button (CONFIRM) or one button per item with a fixed recipe; same handler can serve the current HOME by listing the panel; static deployments (pipeline-static: interactivity off, export on) export originals, no filters; one render function for bundle and single exports.
- User must be told: where a date range is placed changes the numbers (per-entry table vs aggregated table; say what one row is; rows before/after); which tables and plots a filter reaches (and which beside it are unchanged); filters are temporary and written into every exported file; a table must keep the column to filter on (not checked by any rule, OPEN); a date stored as text cannot use between (filter_values.py:250).
- OPEN for Eve: the name; whether the bundle under the flag exports the filtered view; id naming of view steps; drop-down or one button per item.
