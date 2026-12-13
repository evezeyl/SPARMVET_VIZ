# Checklist: `.claude/knowledge/architecture_decisions.md` (the HOME ADRs)

**Complete: yes for the HOME ADRs listed; the other ADRs are named at the end with the document that holds them.** Method: read the 5,438-line log by headings (`grep -n '^## ADR'`), then each HOME ADR in full (line ranges below are the entry ranges); one row per decision point. A point that an inline "SUPERSEDED" note already replaces is checked against the ledger (a later DECIDED line taken by EVE wins). The ADR entries are NOT edited by this task (D-1259: removed later, after the content is in the design documents). Every row that was "MISSING" at the first pass now names the HOME.md section that holds it (after the review of 2026-12-12).

Some ADR entries are marked by an agent only ("Authority: @dasharch"); a point with no ledger line behind it is not an Eve decision. Such a point is marked "no ledger line" below.

## ADR-021 Reactive state, anchor vs filter (lines 226-237)

| Line(s) | Element | Disposition |
|---|---|---|
| 226-237 | Anchor stays unmodified; "filtered view" as a temporary lazy frame; the viz factory re-renders the same recipe against either state. Status PROPOSED, never accepted | replaced by D-0016, D-0179, D-0327 (Exploration changes only the table viewed; audit works on a copy of the recipe): HOME.md sections 4, 5, 8 |

## ADR-026 Reactive state, persona logic, reporting (lines 307-318)

| Line(s) | Element | Disposition |
|---|---|---|
| 313 | Persona isolation: templates toggle visibility, never paths | belongs to app features document (flags and slot list; HOME.md section 22 states what HOME shows) |
| 314 | Identity rule: T3 starts as the identity of T2 | HOME.md section 0 (an empty tier equals the one before, D-0179, D-0343); the tier rules belong to data engine document |
| 314 | "Sidebar filters modify the Leaf view via predicate pushdown" | replaced by D-0327, D-0310 (an exploration filter changes only the table viewed): HOME.md section 5 |
| 315 | Immutable audit, "No Trace, No Export", manual exclusion needs a mandatory user note | HOME.md section 12 (the reason is required; D-0782); the export rule belongs to export format (export_specification.md section 1) |
| 316 | YAML is the authoritative saved format | belongs to recipe format (recipe_format_spec.md) |

## ADR-027 Multi-module UI orchestration and aesthetics (lines 320-335)

| Line(s) | Element | Disposition |
|---|---|---|
| 322-331 | A five-module UI stack (DataConnector, WrangleStudio, VizViewer, AuditEngine, GalleryViewer), thin frontend | history: PROPOSED 2026-04-08; the built module map is `rules_app_structure.md` section 2 and HOME.md section 24 |
| 332 | Sidebars Light Grey `#f8f9fa`; tooltips light yellow or green | replaced by `rules_css_style_spec.md` section 1a (sidebars `#c0c0c0`); a rule file |
| 333 | No Deep Violet in the UI (documentation only) | belongs to `rules_documentation_aesthetics.md` (a rule file); not a HOME element |

## ADR-029a Dashboard theater and panel layout (lines 346-383; the entry says SUPERSEDED by ADR-043)

| Line(s) | Element | Disposition |
|---|---|---|
| 346-349 | State variables `ref_tier_switch`, `view_toggle`, `is_comparison` removed | history: the entry itself says so; replaced by D-0016, D-0310 |
| 355-356 | Dynamic tab discovery from the recipe's plot ids; automatic column discovery from the schema | HOME.md section 5 (tabs from `analysis_groups`), section 7 (column chooser) |
| 358 | Left navigation: Group > Plot, "Global Export" toggle, persona selector deactivatable | replaced: no scope toggle (D-0292, HOME.md section 18); the persona selector is gone (ADR-091, HOME.md section 22 "no code compares app feature names") |
| 360 | Central theater: top 60 % plot, bottom 40 % table, adjustable, maximize and minimize controls | replaced: the controls were removed (`ui_implementation_contract.md` section 5); HOME.md section 2 (two accordions, both open by default) |
| 361-370 | Comparison theater: reference sandbox left (immutable T2 plot, ref tier switch, read-only table), active pane right with Apply | replaced by D-0018, D-0147, D-0671 (Compare switch, two labelled panes): HOME.md section 14 |
| 372-380 | Position-aware pipeline: steps above or below the inherited T2 nodes decide the stage; removing an inherited node asks a confirmation | replaced by D-0662, D-0675 (the place decides): HOME.md section 8; the recipe's own steps are never removed in the audit copy (D-0102, HOME.md section 8) |
| 382 | Right sidebar colours (violet inherited, yellow user), mandatory comment, trash icon, Reset Sync button blue | HOME.md section 13 (recipe steps then audit steps, reason, bin per place); "Reset Sync" gone (D-0314, D-0780); colours: `rules_css_style_spec.md` section 9e |

## ADR-029b and ADR-029c Dynamic discovery, interaction, visibility (lines 384-401)

| Line(s) | Element | Disposition |
|---|---|---|
| 388 | Dynamic tabs from plot ids; optional plot title and subtitle in the recipe | HOME.md section 5 (tabs; `ui_label` is the one name key, D-0253); the subtitle key belongs to recipe format (recipe_format_spec.md) |
| 389 | Every column except the primary key is hideable by a picker; filter boxes at the top of every column | HOME.md section 7 (column chooser hides columns in the preview only). The exception for the primary key and the per-column filter boxes: dropped, PROPOSED 2026-04-08, no ledger line; the Filters panel (HOME.md section 6) replaced the boxes (D-0178, D-0310) |
| 390, 399 | Sidebars open by default and collapsible so the theater can use 100 % of the width | now HOME.md section 2 "Folding a side panel" (ADR-062): the collapse toggle of the side panels is built (ADR-062, `rules_css_style_spec.md` section 12 "toggle strip"); HOME.md names only the drag handle and the widths. No ledger line states it |
| 395-398 | Table interactivity affects the Tier 3 leaf view | replaced by D-0310 (the filter belongs to the table viewed): HOME.md section 5 |

## ADR-036 Persistent UI integrity, ID sanitation pivot (lines 479-489)

| Line(s) | Element | Disposition |
|---|---|---|
| 484-488 | The id of the main `navset_card_tab` follows the active sidebar selection so a context switch clears the DOM | belongs to the contract (`ui_implementation_contract.md` section 14 and `rules_ui_dashboard.md` section 4 "ID Sanitation"): a code rule, not a screen element; HOME.md section 21 states the visible result |

## ADR-038 Contextual sidebar masking, focus mode (lines 512-521)

| Line(s) | Element | Disposition |
|---|---|---|
| 516-520 | Global tools (filters, session) removed from the DOM in Gallery; a global navigation header; reactive reification | HOME part: the left sidebar is rebuilt per user space (HOME.md section 2 "Left panel", slot list). The Gallery focus mode belongs to GALLERY document |

## ADR-043 Unified Home Theater (lines 747-809)

| Line(s) | Element | Disposition |
|---|---|---|
| 749 | Note: tabs stay in Exploration, Audit mode shows one item at a time (D-0657) | HOME.md section 5 and section 10 (D-0657, D-0802) |
| 751 | Partly stale: tier toggle and comparison model replaced by ADR-086, then ADR-099/105 | replaced by D-0016, D-0310, D-0018: HOME.md sections 4, 5, 14 |
| 754-756 | The "Analysis Theater / Viz" nav item is removed; Home is the one results mode | HOME.md section 1 (HOME is the one space for running analyses), section 5 |
| 757-766 | Navigation tree: group tabs, plot sub-tabs (collapsible), plus an "Inspector" tab (flat full-data view) | group and plot tabs: HOME.md section 5. "Inspector": history, removed (`rules_ui_dashboard.md` and the contract say no hard-coded tab, ADR-003/004); the preview with "Table to view" does its job (HOME.md section 7) |
| 768-783 | Tier toggle T1 Raw, T2 Reference, T3 Wrangling, T3 Plot, persona gated; for static personas T3 hidden | replaced by D-0310 (Table to view: Source, T1, T2, T3) and D-0851/D-0852 (position of the strip and the mode row): HOME.md sections 4, 5 |
| 784-790 | Comparison mode as a separate persona-gated toggle, two-column when on | replaced by D-0018, D-0147: HOME.md section 14 |
| 791-797 | Context-reactive left filters: the active plot tab drives the filter widgets; the left panel regenerates to the plot's aesthetics columns | replaced by D-0178, D-0310, D-0505, D-0506 (the filter belongs to the table viewed; the form is built on that table): HOME.md sections 5, 6 |
| 799-805 | Plot sub-tabs and data preview in separate collapsible accordions, default expanded, state not reset on sub-tab navigation; the column picker spans the full width and does not wrap | HOME.md section 2 "Accordions in the centre", section 7 (column chooser); the width rule is a CSS rule: `rules_css_style_spec.md` section 14 |
| 807-809 | Supersedes the Analysis Theater text of the rule files; affected files | history: the rule files were rewritten |

## ADR-044 Persona-gated audit stack and right sidebar visibility (lines 811-851)

| Line(s) | Element | Disposition |
|---|---|---|
| 813-817 | Notes: content replaced by ADR-099/105; the visibility gate stays | content replaced by D-0779, D-0662, D-0672: HOME.md section 13 |
| 821-829 | Right sidebar hidden entirely for pipeline-static and pipeline-exploration-simple; the theater fills the width; the sidebar is removed from the layout, not display:none | HOME.md section 2 (right panel only with the audit flag), section 22; the flag cascade and `visible: false` belong to app features document |
| 831-839 | Audit stack sections: T2 blueprint (violet), T3 wrangling nodes (yellow), plot override nodes, `btn_apply` gatekeeper with pending badge, `btn_revert` full wipe | replaced: one accordion per tier (D-0779); no Apply, no pending, no revert (D-0672, D-0314, D-0780); plot override nodes removed (D-0665): HOME.md sections 13, 14 |
| 841-846 | T3 pre-fill: T3 always starts as a silent copy of T2, invisible for static personas | HOME.md section 0 (an empty tier equals the one before); data engine document |

## ADR-047 Tier-aware export bundle (lines 958-1040): screen part only

| Line(s) | Element | Disposition |
|---|---|---|
| 958-1040 | The whole entry (bundle structure, No Trace No Export, tier policy, presets, deferrals, scope toggle) | the export consolidation already carried it: `.claude/design/consolidation/export/architecture_decisions.md`. The Export panel as the screen shows it: HOME.md section 18 (fields, no scope toggle D-0292, two ticks). The HOME-side presets (web SVG, publication PNG 600 DPI): replaced by the plot format and quality fields (D-0294): HOME.md section 18 |

## ADR-049 and ADR-049a Per-plot T3 audit scoping, key propagation (lines 1257-1334)

| Line(s) | Element | Disposition |
|---|---|---|
| 1259 | Note: SUPERSEDED by D-0662 (scope = the place) | replaced by D-0662: HOME.md section 8 |
| 1272-1276 | Storage per plot `t3_recipe_by_plot` | replaced by D-0662, D-0675 (every step is a node with its place in one flat list): HOME.md section 8; the stored form belongs to sessions (session_register.md) |
| 1278-1283 | Propagation dialog: this plot only, all plots, all plots except | replaced by D-0662, D-0672, D-0782: HOME.md sections 8, 11 |
| 1284 | Linked-id propagation: one id, N copies, linked deletion | replaced by D-0780, D-0782 (removal per place): HOME.md section 13 |
| 1285-1289 | Primary-key set; drop of a PK column blocked; PK filter converted to exclusion | key drop: HOME.md section 11 (a drop of a join key that a later join needs is refused; D-0358, D-0371, D-0861). Conversion to exclusion: replaced by ADR-049a below |
| 1291 | No automatic inheritance for plots added later | replaced by D-0662 (a place, not a plot list) |
| 1293 | Legacy flat ghost loaded to an orphan bucket | history: old session files are refused as a whole (D-0312); sessions document |
| 1320-1334 | ADR-049a: a filter on a PK column is allowed, the operator is the truth, the warning stays; drop on a PK column stays blocked | HOME.md section 11 (Try refuses a join-key drop). The "primary key affected" mark and the warning on the card: `primary_key_warning` is built (contract 12g.5), but HOME.md does not mention the mark: now HOME.md section 13 (the key warning on the card, ADR-049 as amended) |

## ADR-051 `home_theater.py` decomposition (lines 1383-1478)

| Line(s) | Element | Disposition |
|---|---|---|
| 1383-1478 | Split into a coordinator and handlers (Two-Category Law); file list; shared state protocol; verification and line counts | belongs to the code documents: HOME.md section 24 (modules) and `rules_app_structure.md` sections 2 and 6; the line counts are history |

## ADR-052 Left sidebar restructure and persona template extensions (lines 1479-1592) <!-- audit:allow-old-word -->

| Line(s) | Element | Disposition |
|---|---|---|
| 1481-1503 | Status table, deviations (Quarto instead of Pandoc, `audit_report_enabled`, per-session export buttons removed) | history: implementation record. Quarto: export format |
| 1508-1514 | 52-1: the right sidebar container excluded at build time (read from an environment variable) | replaced by ADR-073 rule 5 (the slot config `visible`, no persona name check): HOME.md section 22; app features document |
| 1516-1527 | 52-2: `manifest_selector.visible` and `fixed_manifest` | HOME.md section 3 and section 22 (`data_analysis_recipe_selector.visible`; hidden means the deployment names the template); the names were changed by ADR-091 | <!-- audit:allow-old-word -->
| 1529-1535 | 52-3: `testing_mode`; pipeline personas always production mode | HOME.md section 22 (`testing_mode`, PROVISIONAL use under D-1057); app features document |
| 1537-1547 | 52-4: left accordion split into Manifest Choice, Data Import, Global Export, Session Management, Single Graph Export | HOME.md section 2 (left panel list), sections 16, 17, 18; Single Graph Export was removed (D-0292, contract section 7.3) |
| 1549-1551 | 52-5: Gallery enabled for project-independent persona | belongs to app features document | <!-- audit:allow-old-word -->
| 1553-1555 | 52-6: "Dev Studio" renamed "Test Lab" | belongs to TEST_LAB document |
| 1557-1559 | 52-7: Quarto report rendering | belongs to export format document |
| 1561-1573 | 52-8: capability columns `passive_exploration` and `t3_audit` per persona | replaced by D-0016, D-0019, D-0018 (Exploration and Audit modes, flags): HOME.md sections 4, 22 |

## ADR-053 Flag-only persona gating (lines 1593-1616)

| Line(s) | Element | Disposition |
|---|---|---|
| 1599-1610 | No code compares a persona or app feature name; behaviour is gated by `bootloader.is_enabled(flag)`; the new flag `t3_sandbox_enabled` controls the audit UI; cascade from `interactivity_enabled`; add a flag before a name check | HOME.md section 22 (last paragraph and the flag table); the rule itself: `rules_app_features_flags.md`; belongs to app features document |

## ADR-055 CSS theme architecture (lines 1722-1746)

| Line(s) | Element | Disposition |
|---|---|---|
| 1726-1737 | The stylesheet is `config/ui/theme.css`; the deployment may point to another; branding needs no Python | belongs to app features document (deployment `branding.theme_css`); `rules_css_style_spec.md` is the style authority; HOME.md section 2 names the banner |
| 1741-1743 | Governance: read the CSS spec before writing CSS; weekly audit script | belongs to `rules_css_style_spec.md` and the audit registry (rule files), not a HOME element |

## ADR-056 View title banner pattern (lines 1747-1773)

| Line(s) | Element | Disposition |
|---|---|---|
| 1751-1766 | `.view-title-banner` for Blueprint, Test Lab, Gallery; the rename to Test Lab; the banner texts | HOME part: the recipe banner in the mode row (D-0852; HOME.md section 2 and section 4). The three other banners belong to BLUEPRINT, TEST_LAB and GALLERY documents |

## ADR-058 Data Import explicit assignment table (lines 1799-1827)

| Line(s) | Element | Disposition |
|---|---|---|
| 1803-1808 | Option B: explicit file-to-table assignment, not by file name | HOME.md section 16 ("assigns each to a table") |
| 1812-1819 | Apply: validate per file, show errors inline, copy to the source path, delete the cache, `data_refresh_trigger` | replaced by D-0720, D-0729, D-1034 (the app keeps a copy in the session's own folder, never writes the user's file) and D-0763 (the check): HOME.md section 16; the trigger is a code detail (`ui_implementation_contract.md` section 13) |
| 1821-1825 | Failure path: nothing written; consequences | HOME.md section 16 ("All files or none") |

## ADR-060 Notification log pattern (lines 1869-1893)

| Line(s) | Element | Disposition |
|---|---|---|
| 1871 | Partly stale: the log moved from the right to the left sidebar | replaced by D-0011: HOME.md section 20 ("Alerts", left side), section 2 |
| 1876-1882 | One notifier wraps `ui.notification_show` and appends a timestamped entry; the log is a collapsed accordion "Alerts (N)", newest first, coloured by type; scope: user-facing handlers only | HOME.md section 20 ("Alerts"; result lines). The scope rule (developer handlers use plain toasts) is a code rule, `app/shared/notices.py` |
| 1886-1889 | The notification log is saved in the T3 ghost and restored; old ghosts return an empty list | belongs to sessions (session_register.md; the save holds `notification_log`, contract section 12d) |

## ADR-062 Sidebar toggle defers to bslib (lines 1929-1951)

| Line(s) | Element | Disposition |
|---|---|---|
| 1933-1950 | No position overrides on `.collapse-toggle`; only scale and z-index; the toggle sits at the sidebar border | dropped: a CSS implementation detail held in `rules_css_style_spec.md` section 12 and `theme.css`; the toggle itself: HOME.md section 2 "Folding a side panel" |

## ADR-064 Accordion-first UI (lines 1989-2030)

| Line(s) | Element | Disposition |
|---|---|---|
| 1993-2010 | `_collapsible_panel()` wraps any content in an accordion; CSS sections 18 and 18b; card look | HOME.md section 2 ("Accordions in the centre"); the CSS: `rules_css_style_spec.md` section 6 |
| 2012-2022 | Conventions: new collapsible panels use the helper; accordion items clip corners; no inline style on panel titles | belongs to `rules_css_style_spec.md` (rule file) |

## ADR-071 Deployment hardening, air-gap and positive inclusion (lines 2255-2376)

| Line(s) | Element | Disposition |
|---|---|---|
| 2257 | Security in two layers (the app allows only data science; the deployment gates who deposits recipes) | belongs to app features document and the recipe format (formula allow-list: D-0267, D-0273) |
| 2269-2290 | Rule 1: no CDN, assets vendored in `app/src/www/vendor/` with a manifest | not a HOME screen element: held by `rules_ui_dashboard.md` and CLAUDE.md section 8 |
| 2292-2370 | Rule 2: server modules are created only when their flag is on; no UI path to a disabled module | HOME.md section 2 ("Positive inclusion": a feature that is off is absent, never greyed); the rule belongs to app features document |

## ADR-073 Configurable sidebar slot registry (lines 2385-2606)

| Line(s) | Element | Disposition |
|---|---|---|
| 2401-2410 | Rule 1: two layers, the slot list and the gate flag; a gated-off panel is skipped | HOME.md section 2 (left panel) and section 22 (last paragraph); app features document |
| 2412-2456 | Rule 2: per-workspace config | HOME.md section 2 (slot list `workspaces.home`); the other workspaces: their documents |
| 2458-2484 | Rule 3: shared fragments by `!include` in `config/ui/sidebars/` | belongs to app features document |
| 2486-2516 | Rule 4: `PANEL_REGISTRY`; panel types with gate flags, `notification_log` slot | HOME.md section 22 (gate per flag) and section 2 (panel list); the notification slot moved left (D-0011) |
| 2518-2549 | Amendments 2026-11-08: alerts left; the registry covers every workspace; freestanding panels | replaced by D-0011 (every workspace through the registry): HOME.md section 2; the Gallery and Blueprint part belongs to their documents |
| 2551-2559 | Rule 5: `visible: false` removes the sidebar from the DOM; auto-hide when every panel is skipped; `visible: true` with no panel gives an empty container | now HOME.md section 2 "Positive inclusion" (ADR-073 rule 5); the behaviour is built (`rules_ui_dashboard.md` section 2). Belongs to app features document |
| 2561-2586 | Rule 6: `SidebarValidator` and the CLI script; severities | belongs to app features document (validation at start) |
| 2588-2590 | Rule 7: default templates keep the old behaviour | history |

## ADR-074 Lineage infrastructure as shared provision (lines 2607-2718): HOME part

| Line(s) | Element | Disposition |
|---|---|---|
| 2611-2640 | `build_plot_lineage` and `get_plot_ids_in_group` in the shared navigator for HOME export and BLUEPRINT | placement replaced by ADR-099 point 16(d) (the recipe graph in `libs/utils`, D-0662 era): the lineage panel of HOME reads `utils.lineage_data` (HOME.md section 9, section 24); the export use belongs to export format (export_specification.md section 3, `lineage/lineage_graph.json`) |
| 2645-2680 | The bundle's `lineage/lineage_graph.json`, the Mermaid flowchart and the step table in `report.qmd`, no SVG | belongs to export format document (already in export_specification.md sections 3 and 10) |

## ADR-077 Configuration validation, fail-fast (lines 3238-3302): HOME part

| Line(s) | Element | Disposition |
|---|---|---|
| 3240 | Note: new cascade rules for the audit (ADR-099 point 11) | HOME.md section 22 (audit requires comparison, sessions, export; comparison requires audit; fatal at start, D-0018) |
| 3260-3270 | Group B and C cascades stay soft; Group D (BLUEPRINT agent, edit) fatal | belongs to app features document (rules_app_features_flags.md); the audit cascade of D-0018 is fatal (HOME.md section 22) |
| 3280-3300 | The general principle: halt with a clear error, never guess; exceptions | belongs to app features document; HOME.md section 20 (plain messages) |

## ADR-079 Runtime error discipline (lines 3459-3692): HOME part

| Line(s) | Element | Disposition |
|---|---|---|
| 3469-3497 | Context and the general principle: what broke with evidence, who can fix it, how, where it shows; kept in the audit trail | partly: HOME.md section 3 (a plot that cannot be drawn shows its own error in its place; the notice names plot and reason), section 20 ("what happened and where, Suggestion", D-0176, D-0260). The fields `who`, `evidence`, `surface`, `category`: belong to data engine document (the error shape). No ledger line (agent authority) |
| 3567-3581 | Render surfaces: plot overlay (red card, "Inspect data", "How to fix", who chip), toast with detail modal, audit panel entry, data import inline, blueprint inline | partly in HOME.md section 3 and section 16 (errors beside the file). The red overlay with the "Inspect data" and "How to fix" parts, the who chip, and the toast with a detail modal: not in HOME.md; no ledger line: now HOME.md section 25, "Proposals and design intent" (the render surfaces of ADR-079, built in part) |
| 3595-3619 | `session_processing_issues`, the "Processing Issues" sub-section of the audit panel, a "Processing Issues During Session" section in `report.qmd` | export part: export_specification.md section 8 (the report lists Processing Issues, D-0491). The audit-panel sub-section: not in HOME.md; ADR-107 says there is no lasting list in the theater; OPEN, no ledger line |
| 3621-3654 | Phasing and the `to_pipeline_error()` adapter | history: ADR-094 point 8 says what was wired; the code is `libs/utils` |

## ADR-085 "My view" decoupled from audit; tier isolation (lines 4093-4178)

| Line(s) | Element | Disposition |
|---|---|---|
| 4095-4097 | Notes: SUPERSEDED, there is no "My view" (D-0179); built mode and data choice | replaced by D-0179, D-0016, D-0310, D-0327: HOME.md sections 4, 5 |
| 4134-4142 | Decision 1: T1 and T2 never show an exploration filter or an audit step | replaced by D-0310, D-0327 (exploration changes the table viewed on any view) and D-0622 (T1 and T2 show the audited table in Audit mode where a step changes it): HOME.md sections 5, 8 |
| 4144-4151 | Decision 2: "My view" without the audit capability, a scratchpad | replaced by D-0179, D-0016: HOME.md section 4 ("Without the audit flag there is no control") |
| 4153-4160 | Decision 3: Apply and Send to Audit are two actions | replaced by D-0672, D-0663 (one way to create a step): HOME.md section 11 |
| 4162-4164 | Decision 4: the word "Audit", tooltips | HOME.md section 11 and section 0 (words) |

## ADR-086 Plot to show vs data to show (lines 4179-4234)

| Line(s) | Element | Disposition |
|---|---|---|
| 4181-4185 | Notes: SUPERSEDED; built replacement | replaced by D-0016, D-0310, D-0019, D-0180: HOME.md sections 4, 5 |
| 4204-4225 | Decision 1 to 8: two header choices, plots never show T1, Compare as a third plot value, tier isolation, defaults, badge "identical to" lines, implementation | plots never show T1: HOME.md section 5 (D-0001); the badge with "identical to" lines: HOME.md section 7 (D-0488); the rest replaced as above |
| 4228-4234 | Consequences: static configurations show T2 only | HOME.md section 22 (`interactivity_enabled` off: the plots show the Result, the table shows T3) |

## ADR-087 Recipe errors raise, the app reports and skips (lines 4235-4260)

| Line(s) | Element | Disposition |
|---|---|---|
| 4244-4255 | Two kinds of errors (deployment fatal, recipe never fatal); the app reports and skips; zero valid recipes is a valid state; command lines catch and exit themselves | HOME.md section 3 (a recipe with a bug is listed beneath the selector; the empty state, D-0741); the load rules: recipe_format_spec.md and data engine document |

## ADR-090 Reproducibility (lines 4360-4400): HOME part

| Line(s) | Element | Disposition |
|---|---|---|
| 4372-4395 | Order rules per action; seeded plots; order and seed tests; cache version | belongs to data engine document (orders) and plot engine document (seeds); HOME.md section 14 (Reshuffle, seed pin) and section 1 point 5 |
| 4400 | Note: seed fixed at 0 by default; every seed used is written in the recipe or the audit recipe | HOME.md section 14 (the pin is kept per plot; D-0056); plot engine document |

## ADR-093 Gallery clone removed (lines 4536-4584): HOME part

| Line(s) | Element | Disposition |
|---|---|---|
| 4546-4562 | T3 is audited modifications of the user's own analysis, never a place to import recipe content | HOME.md section 1 ("What HOME does not do": no importing of recipe content; D-0143) |
| 4565-4578 | The clone button and its rules are removed; GALLERY has no handoff into any space | belongs to GALLERY document; HOME.md section 1 (point 3 names the other spaces) |

## ADR-094 HOME gates on load (lines 4585-4648)

| Line(s) | Element | Disposition |
|---|---|---|
| 4587-4589 | Notes: SUPERSEDED by ADR-107 on the HOME gate (points 1, 2 for data, 5) | replaced by D-0760 to D-0768: HOME.md section 3 |
| 4594-4604 | Context: HOME is the production place, BLUEPRINT is the IDE; a HOME user may have no BLUEPRINT | HOME.md section 1, section 3 (the contact) |
| 4609 | Point 1: the data check at start removes a recipe from the list | replaced by D-0760, D-0768 (ADR-107 point 1, 2) |
| 4610 | Point 2: never crashes, never silent | replaced in part by D-0760, D-0763 (ADR-107) |
| 4611 | Point 3: contact resolution, `info.contact` first, then the deployment, never invented | HOME.md section 3 (D-0079) |
| 4612 | Point 4: the contact is read from a broken recipe by a bare YAML read | belongs to recipe format (read of `info.contact`); the result is shown in HOME.md section 3 |
| 4613 | Point 5: a named default with a bug | replaced by D-0767: HOME.md section 3 (the hidden-selector half stands) |
| 4614-4627 | Point 6: no recipe at all; `get_default_data_analysis_recipe()` returns none; the empty-state messages; rescan needs a restart | HOME.md section 3 (the empty choice, D-0741; "New template files need a restart") |
| 4628 | Point 7: pre-release testing is the first line of defence | belongs to data engine document (D-0761: how a recipe is tested is a task to study); not in HOME.md. Reported as a small gap |
| 4629 | Point 8: the `PipelineError` renderers begin to be wired | see ADR-079 rows |

## ADR-098 Exploration filters preview on every view (lines 5037-5062)

| Line(s) | Element | Disposition |
|---|---|---|
| 5039-5041 | Notes: SUPERSEDED for exploration filters, replacement built; point 1 no longer holds | replaced by D-0178, D-0310, D-0311, D-0327: HOME.md section 5 |
| 5049 | Point 1: filters preview in the table on every view; in plots only on My view | replaced by D-0327, D-0179 (never a plot) |
| 5050 | Point 2: audit nodes apply on My view only; "Send to Audit" with a reason is the only permanent step | replaced by D-0662, D-0672: HOME.md sections 8, 11, 12 |
| 5051 | Point 3: Compare left pane never applies filters | replaced by D-0018, D-0671: HOME.md section 14 |
| 5052 | Point 4: a filter on a column absent from the view is skipped | replaced by ADR-104 point 1 (a filter that cannot run gives a plain error; D-0861 line, HOME.md section 11 "Try refuses") and D-0175, D-0196 (a filter only on a column of the table viewed): HOME.md section 5 |
| 5053 | Point 5: the data badge says "N preview filter(s) on, not saved" | HOME.md section 7 (badge), section 5 (notice "Exploration: filters change this table only..."). The words "not saved": see the notice |
| 5056 | Point 6: one operator vocabulary (`OP_WORDS`) | HOME.md section 6 (operators by type; D-0811: one function for the words) |
| 5054 | Point 7: a preview filter belongs to a dataset; an audited step belongs to one plot's T3 | replaced by D-0505, D-0506 (the filter belongs to the table) and D-0662: HOME.md sections 5, 8 |
| 5055 | Point 8: column drops follow the filter logic | HOME.md section 11 (a drop at every tier, D-0781, D-0878) |
| 5055 | Point 9: still to confirm (My view without audit; what Apply clears) | replaced by D-0179, D-0672 |

## ADR-099 Exploration and audit mode (lines 5063-5210)

| Line(s) | Element | Disposition |
|---|---|---|
| 5065-5085 | Notes and the reading guide (what holds now) | the guide is itself replaced by the later lines below; no HOME element |
| 5088-5100 | Context: the science problem (a step skipped on plots without the column); "My view" mixed three things | history: motivation; guardrails: home_guardrails.md (linked from HOME.md section 23) |
| 5103 | Point 1: Exploration changes the table only, cleared on a view or recipe change, never saved or exported | HOME.md sections 4, 5 (D-0016, D-0311, D-0327) |
| 5107 | Point 2: Audit mode replaces My view and Compare; the mode switch at the left of the group-tabs row; "Create audit step" button; dialog; Compare on/off; without the sandbox flag only Exploration | mode row replaced by D-0652, D-0852: HOME.md section 4; Compare: section 14; the single entry is the step bar (D-0663): section 11; the flag rule: section 22 |
| 5113 | Point 3: no draft; a dialog with chain, plots and datasets affected, rows before and after, warnings; reason; Apply; removing a step is the undo (statuses applied, not concerned, broken; a broken step blocks the export); Undo last, Revert to step N, Remove all | dialog replaced by D-0663, D-0672, D-0782: HOME.md sections 11, 12; undo controls replaced by D-0314, D-0780 (one "Remove step", per place): section 13; the "broken step blocks the export" part is replaced in part (D-0088 re-base part, built as a stop of one export part with ERROR.txt): export format document |
| 5117 | Point 4: reach and stage, four internal levels | replaced by D-0662, D-0675 (the entry says HISTORICAL; ADR-105): HOME.md section 8 |
| 5124 | Point 5: original and audit data; the audit cache with chained keys; N = 5 recent states; the step list is the source of truth | keys and cache: data engine document; "source of truth" replaced by the copy of the recipe with its marked steps (ADR-105 point 6): HOME.md section 8 ("The audit copy"). The count of 5 recent states: belongs to data engine document (no HOME element) |
| 5129 | Point 6: keys are declared (`is_entity_id`), never guessed; a key exclusion; recipe practice | belongs to recipe format (recipe_format_spec.md) and data engine document; HOME.md section 0 (the word entity, key; D-0512) |
| 5136 | Point 7: consistency shown (chain drawing, affected list, project overview, coverage check); drops outside plot level not recommended; a warning lists the plots that use a column (#59) | lineage view: HOME.md section 9; drops at any level: section 11 (D-0781, D-0878); the "recipe overview" (D-0084, D-0085, D-0097): HOME.md section 13 (D-1277); the coverage check: export_specification.md (decisions coverage) |
| 5139 | Point 8: the export carries steps with reasons, original and audit data, attrition table, coverage check, keys, the forked recipe; exploration never exported | belongs to export format document (export_specification.md); HOME.md section 18 (reminders) |
| 5143 | Point 9: names kept (`t3_sandbox_enabled`, `T3_data_<plot>.tsv`) | HOME.md section 22 (flag name); file names: export format |
| 5145 | Point 10: intended use, publication-ready results with a justified "data not shown"; not exploration; help advises the lowest reach (historical) | HOME.md section 8 ("Purpose of the audit", D-0094, D-0199, D-0200) |
| 5147 | Point 11: audit requires comparison, sessions, export; comparison requires audit | HOME.md section 22 (D-0018) |
| 5148 | Point 12: where a step goes: the original recipe plus steps; every plot has a T3, every table a T2; T3 = T2 = T1 when empty; the recipe holds a T3 container with any registered action; a step at T1, T2 or T3; the lineage shown; the only automatic placement is "remove from all tables"; tick lines; missing values; reason | HOME.md sections 0, 8, 9 (the place model, D-0662); "remove from all": section 13; tick lines replaced by D-0662, D-0675; missing values replaced by ADR-103; the T3 container: recipe format |
| 5149 | Point 13: reason is free text, required, no fixed categories, hashtag convention | HOME.md section 12 (D-0026, D-0920) |
| 5150 | Point 14: import is its own function, on only by configuration; recipes come from a manager's directory; formulas only from an allowed list | belongs to app features document and recipe format (formula check, D-0267, D-0273); HOME.md section 1 (no raw code, D-0023) |
| 5152 | Point 15: small items: remove by attribute resolves to keys; a plot is affected when its data differs; step order follows the dataflow; named parameterised actions only; `exclusions.tsv`; attrition per step composes the figure caption (decided); the entity noun | named actions only: HOME.md section 1 (D-0023). Attrition per step and the figure caption count (D-0026): now HOME.md section 25, "Decided, not built" (D-0026: attrition, caption count and the first list of checks). `exclusions.tsv`: export format. Open items stay open |
| 5153 | Point 16: development rules (a) to (j): no shims, complete steps, tests first, the recipe graph in `libs/utils`, one mechanism for every removal, `developer_raw_yaml` removed, engines declared | development rules: `.claude/workflows/agent_principles.md`; the recipe graph: HOME.md section 24; `developer_raw_yaml` removed: HOME.md section 14 ("Removed"), contract 12a |
| 5155-5160 | Alternatives not chosen | history |
| 5162-5170 | Scientist and data-scientist review (missing-value rule, entities counted, post-condition check, warnings for downstream population statistics, census) | HOME.md section 11 (warnings of a trial: D-0816 to D-0821); the census and the post-condition check: no ledger line; reported as OPEN |
| 5172-5178 | The software's role: inform, warn, user decides; three levels; the guard-rail registry; a read-only lineage map | HOME.md section 1 point 4, section 20 (D-0149), section 9 |
| 5180-5190 | Developer review: one recipe graph, event log, step compiler, three-step dialog, pre-export review gate, policy block | recipe graph and step compiler: data engine document; the event log: HOME.md section 15; the three-step dialog replaced by D-0663, D-0782 |
| 5192-5196 | Atomic Apply; append-only event log exported | atomic Apply: HOME.md section 12 (a failed Add leaves nothing applied; guardrails row 5); the log: section 15 |
| 5198-5209 | Verified facts; consequences; the open list (reach wording, manual key mapping, where the project overview opens) | history; the overview: HOME.md section 13 (D-1277) |

## ADR-103 Missing values in filters (lines 5304-5329)

| Line(s) | Element | Disposition |
|---|---|---|
| 5313 | 1. The engine follows Polars (`==`, `!=`, in, not in, comparisons remove missing rows) | belongs to data engine document; HOME.md section 6 ("Missing values") |
| 5314 | 2. Every filter states `na: keep|remove`, no default | HOME.md section 6 (D-0042, D-0043) |
| 5315 | 3. HOME preselects the tick by operator; the tick replaces "NA (missing)" as a value | HOME.md section 6 |
| 5316 | 4. Counts and warnings at the step; the sentence "N rows have no value in <column>: they are kept / removed" | HOME.md section 6 (the dialog counts the missing values and the NaN; the step sentence, D-0811). The exact warning sentence for `!=` and not-in: not verbatim in HOME.md (the counts are): small gap, target section 6 |
| 5317 | 5. NaN reported on its own ("N rows have a failed calculation"), never folded into missing; explicit steps treat it; `na` does not touch NaN | HOME.md section 6 mentions the NaN count; the wording "failed calculation" and the rule that `na` does not touch NaN: now HOME.md section 6 (ADR-103 point 5) |
| 5318 | 6. Documentation states what an empty cell, NaN and "NA" mean | HOME.md section 6 ("The text 'NA' in a text column is a value") |
| 5324 | 7. Old steps without `na` are carried as `na: remove`, and the step says so | now HOME.md section 6 (ADR-103) |
| 5325 | 8. Every filter in HOME, exploration and audit, makes the user choose `na`; every audit step records it | HOME.md section 6 |
| 5326 | 9. The choice is offered for every operator | HOME.md section 6 ("Every filter states `na`") |
| 5327 | 10. The count is taken on the rows the filter acts on | HOME.md section 6 (counts of the table) |

## ADR-104 No silent error (lines 5330-5356)

| Line(s) | Element | Disposition |
|---|---|---|
| 5338 | 1. No silent error; the flags found are fixed | HOME.md section 1 point 4, section 11 (Try refuses and says why) |
| 5339 | 2. The recipe is the scientific document; the app makes it happen | HOME.md section 1 |
| 5340-5341 | 3. A seed fixed in the recipe holds; a seed pinned by an audit step is the same everywhere | HOME.md section 14 (Reshuffle hidden when the recipe fixes the seed; the pin is kept); plot engine document |
| 5342-5343 | 4. Every operator the engine has is usable from the screens; `between` with four `closed` values; all operators offered | HOME.md section 6 (operators by type; "between") |
| 5344 | 5. Reviewers break the code themselves | development rules: agent_principles.md; not a HOME element |
| 5345 | 6. The ADR log follows the latest decisions | replaced by D-1259 (the ADR log is not kept as a second source) |
| 5346 | 7. A filter value has the type of its column | HOME.md section 6 ("Values keep their type", ADR-104 point 7, D-0863) |
| 5349-5352 | Open: seed when the recipe writes none; date and Boolean comparisons; text greater/less not offered (decided 2026-11-15) | text greater/less, date picker, Boolean control: HOME.md section 6; the seed default: plot engine document |

## ADR-105 Audit acts along the lineage (lines 5357-5379)

| Line(s) | Element | Disposition |
|---|---|---|
| 5359-5361 | Notes: scope = the place (D-0662); the step bar is the single entry (D-0663); tick lines are not the target | replaced by D-0662, D-0663, D-0675: HOME.md sections 8, 11 |
| 5368 | 1. Exploration acts only on the data viewed; one plot, the Result | HOME.md sections 4, 5 |
| 5369 | 2. Audit is the original recipe plus steps; tick lines on every node; "remove from all tables"; a step is written at T1, T2 or T3 | replaced by D-0662, D-0675 (the place chosen in the lineage); "remove from all": HOME.md section 13 |
| 5370 | 3. Two kinds of step; the key is information | HOME.md section 8 ("Two kinds of step"), section 0 (words) |
| 5371 | 4. One candidate step at a time, previewed in a dialog; Apply with a reason; Cancel changes nothing | replaced by D-0672, D-0782 (Try, then "Confirm and add"): HOME.md sections 11, 12 |
| 5372 | 5. Every stage can be viewed, original and audit | HOME.md sections 8, 10 (D-0622) |
| 5373 | 6. The steps live in a copy of the recipe, with an append-only event log; the copy minus its marked steps equals the original | HOME.md section 8 ("The audit copy"), section 15 (the log); the equality check: export format document |
| 5374 | 7. A plot is affected when its T3 differs; the order of steps follows the dataflow; checks after Apply | HOME.md section 8 (steps run tier 1, 2, 3, then in the order added, D-0096, D-0146); the note on recorded order: ADR-105 note S2-1 (a step that cannot run is an error, never a skip: HOME.md section 8 "What HOME reads in Audit mode") |
| 5375 | 8. Flags: audit requires comparison, sessions, export | HOME.md section 22 |

## ADR-107 The recipe gate of HOME (lines 5407-5438)

| Line(s) | Element | Disposition |
|---|---|---|
| 5418 | 1. The structure is checked once at start; a recipe with a bug is not in the list, shown beneath the selector with problems and contact | HOME.md section 3 |
| 5419 | 2. The data is checked when the user chooses, never at start; never removes a recipe | HOME.md section 3 |
| 5420 | 3. A missing file waits and is named | HOME.md section 3 (table of cases) |
| 5421 | 4. A wrong file is refused as a FILE, with the reason and pointers | HOME.md section 3 |
| 5422 | 5. A plot that cannot be drawn at opening keeps the recipe listed and is reported | HOME.md section 3 ("The opening build") |
| 5423 | 6. The empty choice is always offered | HOME.md section 3 |
| 5424 | 7. The user chooses a recipe, then its data; a recipe that names its data opens on it (demo needs) | HOME.md section 3 ("Choosing a template loads nothing by itself" and "Example data"; D-1057 changes the demo rule: the user chooses sessions or data) |
| 5425 | 8. A named default with a bug | HOME.md section 3 |
| 5426 | 9. No periodic check | HOME.md section 3 |
| 5427 | 10. Two explicit rechecks of the structure of changed recipes (after a save in BLUEPRINT; when the user chooses a recipe or changes space) | HOME.md section 3 (last sentence of "A template with a bug") |
| 5429-5433 | Consequences: "available" means passed the structure check; a file added while a recipe is chosen is seen when the user chooses it again or reloads; pre-release testing stays | HOME.md section 3; pre-release testing: see ADR-094 point 7 row (small gap) |
| 5435-5438 | Open: a recipe bug and a file problem cannot always be told apart; after a recheck drops the open recipe the selector moves to the first available (not decided); no lasting list of opening problems in the theater | HOME.md section 3 (first open point; the notice that stays on the page, D-1002 era); the second open point (selector moves to the first available recipe after a recheck): now HOME.md section 3; the second point is settled by deferral (D-0846) |

## ADRs with HOME content checked and sent elsewhere

| ADR | Disposition |
|---|---|
| ADR-024 (tiered wrangling), 050 (orchestrator paths), 089 (cache chain), 100 to 102 (recipe format v1, node keys, joins) | belongs to data engine document and recipe format (recipe_format_spec.md); HOME.md section 0 states only the tier words |
| ADR-031 (data tier, session persistence, path authority) | belongs to sessions (session_register.md); `decision_hash` is retired (D-0345) |
| ADR-045 (server decomposition) | HOME.md section 24 (modules); rule file `rules_app_structure.md` |
| ADR-046 (scientific audit protocol and recipe precision) | belongs to recipe format and data engine documents; "materialize T1 and T2 during development" is a developer rule (`rules_data_engine.md` section 6) |
| ADR-069, 097 (export audit trail, reproducible export and import) | carried to export format by the export consolidation |
| ADR-091, 092 (configuration names, the banners) | HOME.md section 2 (the banner); belongs to app features document |
| ADR-106 (the visualisation library follows the recipe standard) | belongs to plot engine document |
| ADR-057, 061, 063 (Gallery), 039, 040, 075, 076, 082, 083 (BLUEPRINT), 084 (TEST_LAB), 059, 065 to 068, 070, 072, 078, 080, 081, 088, 095, 096 | not HOME screen content |

## ADR entries that need a "Superseded by" mark (for the later removal of the log)

| ADR, point | Replaced by |
|---|---|
| ADR-021 (whole entry, PROPOSED, has a note) | D-0016, D-0179, D-0327 |
| ADR-026 point "sidebar filters modify the Leaf view" | D-0327, D-0310 |
| ADR-027 point on sidebar colour `#f8f9fa` | `rules_css_style_spec.md` section 1a (rule file, not a ledger line) |
| ADR-029b and 029c (PROPOSED: filter boxes per column, PK exception) | D-0178, D-0310 (no ledger line states the old points) |
| ADR-043: tier toggle table, comparison mode, context-reactive filters, "Inspector" tab | D-0310, D-0851, D-0852, D-0018, D-0147, D-0178, D-0505, D-0506 |
| ADR-044: audit stack content table, `btn_revert`, `btn_apply` | D-0779, D-0672, D-0314, D-0780 |
| ADR-049: storage, propagation dialog, linked-id removal (already marked) | D-0662, D-0675, D-0780, D-0782 |
| ADR-052 52-1 (environment variable) and 52-8 (capability columns) | ADR-073 rule 5 and D-0011; D-0016, D-0019, D-0018 |
| ADR-058 point "copy to `source.path`" | D-0720, D-1034 |
| ADR-085 decisions 1 to 3 (marked) | D-0179, D-0310, D-0327, D-0622, D-0672 |
| ADR-098 points 1, 2, 7, 8, 9 (marked) | D-0327, D-0179, D-0505, D-0506, D-0662, D-0672 |
| ADR-099 points 2 (mode switch place), 3 (dialog, undo controls), 4 (marked), 5 (source of truth, marked) | D-0652, D-0852, D-0663, D-0672, D-0782, D-0314, D-0780, D-0662 |
| ADR-105 points 2, 4 (tick lines, dialog) | D-0662, D-0675, D-0672, D-0782 |
| ADR-094 points 1, 2 (data), 5 (marked) | D-0760 to D-0768 (ADR-107) |
