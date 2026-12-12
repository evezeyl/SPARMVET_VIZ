# Checklist: `.claude/rules/ui_implementation_contract.md` (the HOME parts)

**Complete: yes, for HOME.** Method: the whole file (920 lines) read; every section is listed with its line range. The file is a RULE file and STAYS (the brief: rule files are linked, not moved). Its HOME screen content is now described in HOME.md; the Shiny rules R1 to R4 and the state object stay in the rule file and HOME.md links them (HOME.md header table, section 21). Sessions and export parts point to their own documents. Grep counts: 67 headings and bold notes (`grep -c "^#\|^> \*\*"`), 15 numbered sections (`grep -c "^## [0-9]"`).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-3 | Status line (2026-05-09, updated 2026-11-20) | stays in the rule file |
| 5-10 | Section 1: Tier 3 nodes Violet and Yellow, dragging above or below violet nodes | replaced by D-0662 (the place model) and D-0146 (audit steps at the end of each tier list); the colours of recipe and audit steps: HOME.md section 13 |
| 11 | Disable (power icon, strikethrough), not implemented (F-07, STM-NODE) | HOME.md section 25 (not built) |
| 12 | Trash on a Violet (recipe) node with a CRITICAL modal | replaced by D-0102 (the audit copy cannot change the recipe's own steps); proposed in the report as a stale rule line |
| 14-15 | Removing a step: one control, no "remove last", no "remove all" (D-0314) | HOME.md section 13 (D-0780, D-0790) |
| 16 | Direct pass-through: T2 = T1 gives an empty stack | HOME.md section 13 (a tier with no steps shows none) |
| 20-30 | Section 2: the three columns, the left accordion, the centre, the right panel and its mode | HOME.md section 2 |
| 31-37 | Recipe-driven tabs; Exploration only; header strip; the two old choices gone | HOME.md sections 4, 5 (D-0179, D-0180) |
| 39 | The mode row and Compare switch (slice 1) | HOME.md sections 4, 14 |
| 41 | Implementation status of the strip; no strip without `interactivity_enabled` | HOME.md sections 4, 22 |
| 43-55 | Tables "Table to view" and "Mode" | HOME.md sections 4, 5, 8 |
| 57 | The shown item (slice 3a) | HOME.md section 10 |
| 59 | Try (FLOW-1), the trial, badges, Compare beside a trial | HOME.md sections 11, 14 |
| 61 | The audit entry one place at a time | HOME.md sections 12, 13 |
| 63 | One plot area, no plot tabs in Audit mode (slice 3b) | HOME.md section 10 |
| 65 | Follow-ups of the audit entry (8 points) | HOME.md sections 11 (refusals, D-0927, D-0781), 12 (leaving with places pending, note per place), 13 (folds kept, several places line), 15 (log, D-0929); times (D-0928): HOME.md section 15; D-0371 and D-0358 "reconsidered in part" by D-0782 point b: listed in the report (proposed mark) |
| 67 | The one way (FLOW-3) and what is gone | HOME.md section 11 |
| 69 | The step bar | HOME.md section 11 |
| 71 | The form stays in the Filters panel (D-0893) | HOME.md sections 6, 11 |
| 73-74 | Defaults: mode Exploration, data choice T3; restored session opens in Audit; Reshuffle Audit only | HOME.md sections 4, 14, 17 |
| 74 | Filters cleared on a view change; the filter belongs to the table; T1 to T2 | HOME.md section 5 (D-0311, D-0505, D-0506, D-0772) |
| 75 | The badge of each panel | HOME.md section 7 |
| 77-79 | Three tiers one mechanism; a decision at several places; the metadata | HOME.md section 8 |
| 81-87 | The lineage panel | HOME.md section 9 |
| 89 | The metadata is not an audit place (D-0632) | HOME.md section 8 |
| 91 | The lineage as data | HOME.md section 9; the data function belongs to data engine document |
| 93 | What HOME reads; session format 6 | HOME.md section 8; the session format belongs to sessions (session_register.md) |
| 95 | T1 and T2 views in Audit mode (D-0622) | HOME.md section 8 |
| 97 | The two facts of every data preview (D-0488) | HOME.md section 7 |
| 99-101 | Collapsibility rules; column picker width | HOME.md sections 2, 7 |
| 102-110 | Section 3: the gatekeeper (a reason, "Confirm and add") | HOME.md section 12 |
| 112-125 | Section 4: event table (no brush; drop and condition tried then added; Apply in Exploration; Ref table drop visual only) | HOME.md sections 5, 6, 11, 12; the brush is removed (built); "Ref table drop" dropped: no such control in HOME today |
| 125 | Exploration filters and audit steps, the gates | HOME.md sections 5, 8 |
| 127-160 | Section 5: plot area by mode, data area, Compare layout, removed controls | HOME.md sections 4, 5, 10, 14 |
| 162-168 | Section 6: component matrix (table ref visual only, table active, audit stack order) | HOME.md sections 7, 12, 13 |
| 170-207 | Section 7.1: sessions | belongs to sessions (session_register.md); HOME.md section 17 keeps what HOME shows |
| 199-202 | The audit log of a session | HOME.md section 15; belongs to sessions (session_register.md section 12) |
| 209-295 | Section 7.2: export bundle, rules 1 to 11, bundle contents, report section, `audit_steps.yaml` | belongs to export format (export_specification.md); HOME.md section 18 keeps the panel fields |
| 213-219 | The panel controls (label, plot format, no scope, filter warning, button) | HOME.md section 18 (two ticks decided, one checkbox built: "Built differs") |
| 297-301 | Section 7.3: single graph export superseded | dropped: superseded (D-0292) |
| 303-330 | Section 8: filter builder (state, the condition belongs to its table, two actions, rows, operators, value box, value types, range line, empty text, whole numbers, trimming, pushdown) | HOME.md section 6; the pushdown belongs to plot engine document |
| 332-366 | Section 9: Data Import, the check, the format, all or none, nothing written where the file came from, provenance, example data (W4b), pipeline data (W6), metadata update (S7), ids after a replacement | HOME.md sections 3, 16; the copy and the register belong to sessions (session_register.md); the file check belongs to data matching document |
| 368-395 | Section 10: data ingestion and the Excel converter, deferred | HOME.md section 16 ("Not built") |
| 397-497 | Section 11: slot registry, per-workspace configs, visibility, panel types, freestanding panels, sidebar redraw keeps panels | HOME.md sections 2, 21, 22; the registry belongs to app features document (`rules_app_features_flags.md` today); the non-HOME panel types (Gallery, Blueprint, Test Lab) dropped: other user spaces |
| 499-524 | Section 12a: scope lock, three node types, gatekeeper, drop is permanent, no action picker | HOME.md sections 8, 12; the two-list `audit_steps` / `audit_comment` form is replaced by D-1280 (D-0322, D-0354 stand; D-0329 and D-0332 replaced): belongs to `recipe_format_spec.md` |
| 526-546 | Section 12b: AuditStep schema, optional fields, REMOVED tombstone (plot_scope) | belongs to sessions (session_register.md, the save format); the tombstone stays in the rule file |
| 548-556 | Section 12c: the audit trail; deactivation design intent (STM-NODE); seed pins | HOME.md sections 14, 25 |
| 558-604 | Section 12d: the session register, the view and the session, template copy (W2), changed template notice (W7), Restore, the Session Management panel | belongs to sessions (session_register.md); HOME.md sections 3 (template copy line, notice), 17 (what HOME shows) |
| 606-619 | Section 12e: Gallery transplant, REMOVED | dropped: removed (ADR-093); HOME.md section 1 (no handoff from GALLERY, D-0008) |
| 621-650 | Section 12f: export report spec | belongs to export format (export_specification.md) |
| 652-664 | Section 12g.1: storage shape (one flat list, same id per decision) | HOME.md section 8; the stored form belongs to sessions (session_register.md) |
| 666-688 | Section 12g.2: primary-key set; entity key vs join columns (D-0313, D-0082); "remove from all the data" (library only) | HOME.md section 13; the key sets belong to data engine document |
| 690-700 | Section 12g.3: column targeting (drop a join key refused; filter on a key keeps the operator with a warning) | HOME.md sections 11, 13 |
| 702-704 | Section 12g.4: where a step is written | HOME.md sections 9, 11 |
| 706-721 | Section 12g.5: schema additions (`primary_key_warning`, `place`, `started_from`) | HOME.md section 13 (the warning on the card); the fields belong to sessions (session_register.md) |
| 723-725 | Section 12g.6: right panel per tier | HOME.md section 13 |
| 727-729 | Section 12g.7: pending nodes removed | HOME.md section 11 |
| 731-733 | Section 12g.8: ghost save and restore | belongs to sessions (session_register.md) |
| 735-737 | Section 12g.9: aesthetic propagation removed; `t3_plot_overrides` keeps the seed pin | HOME.md section 14 |
| 739-741 | Section 12g.10: undo by removing a step | HOME.md section 13 |
| 743-753 | Section 12g.11: key warning in the report | belongs to export format (export_specification.md); HOME.md section 13 |
| 755-814 | Section 13: the state object; panel independence; HOME comes back as it was; state persistence; dependency graph | HOME.md section 21 (what the user sees on return); the state object and the return mechanism stay in the rule file, linked from HOME.md (header table, section 21) |
| 816-856 | Section 14: rules R1 to R4 and their lessons | stays in the rule file, linked from HOME.md (header table) |
| 857-869 | Result lines of the panels | HOME.md section 20 (links the rule) |
| 871-882 | Section 15: the id warning | HOME.md section 19 |
| 884-891 | CSS and styling rules; banners (names pass) | HOME.md section 2 (the recipe banner, the deployment banner); the CSS rules stay in `rules_css_style_spec.md` |
| 893-914 | Deployment and app features resolution | belongs to app features document; HOME.md section 22 |
| 916-920 | User preferences, deferred | HOME.md section 25 |
