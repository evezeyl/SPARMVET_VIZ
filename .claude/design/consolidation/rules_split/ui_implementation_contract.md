# Checklist: `.claude/rules/ui_implementation_contract.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (920 lines, 190 KB) was read in full. Each passage is class A (a rule for agents; stays, byte for byte), B (design text, what the app does, how a screen works, what was built; moved) or C (both; the rule is kept, the design part moved). For every B passage the owning page was checked: the prose is in the page (the earlier checklists `consolidation/home/ui_implementation_contract.md`, `consolidation/sessions/...`, `consolidation/export/...`, `consolidation/data_matching/...`, `consolidation/gallery/...` map each section to its page section, and spot greps of distinctive phrases confirmed it). What the pages did NOT hold was code names, test names, file references, branch names and some decision numbers; those were extracted mechanically (every backticked name, D-number and ADR-number of the removed lines that is in no design page) and carried to the section "Code names and carried statements from the rules files (D-1260)" of the owning page, with the old line number; the state object and the dependency graph of old section 13 were carried verbatim. Limit of this check: prose was verified by the earlier checklists and spot checks, not statement by statement.

Rows keep the old line numbers of the file at dev 4122f00f.

| Lines | Starts with | Class | Destination | Where / why |
|---|---|---|---|---|
| 1-3 | Status: FINALIZED / ARCHITECTURAL LOCK — Phase 25 complete. Last update: 2026-05 | C | .claude/design/spaces/HOME.md |  |
| 4-4 | 1. The Tier 3 "Branching & Blueprint" Logic | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 5-32 | 1. The Tier 3 "Branching & Blueprint" Logic | C | .claude/design/spaces/HOME.md | HOME.md sections 8 and 13 (audit steps as nodes at places; removing a step; a tier with no steps); HOME.md sections 2, 4, 5 (shell, three zones) |
| 33-33 | Data analysis recipe-Driven Tab Rule (Exploration; Audit mode draws no tabs, sli | A | rules file | recipe-driven tab rule (ADR-003/ADR-004): stays |
| 34-94 | Header strip: the mode and the data choice (D-0016, D-0019, D-0310, D-0311, D-03 | B | .claude/design/spaces/HOME.md | HOME.md sections 4 to 11 and 14 (header strip, mode row, shown item, Try, audit entry, one plot area, follow-ups, the one way, step bar, form in the Filters panel, defaults, lineage panel, metadata as no place, what HOME reads, T1/T2 views, preview facts); identifiers in HOME.md appendix |
| 95-100 | Collapsibility Rules: | A | rules file | collapsibility rules (MUST persist; column picker MUST span): stay |
| 101-105 | 3. The Mandatory Audit Gatekeeper (The Gate) | C | .claude/design/spaces/HOME.md | rule kept: the gatekeeper (a step is never added without a reason) |
| 106-107 | - Logic: Every audit step (a filter, a column drop) is added with a reason, and  | A | rules file | gatekeeper rule: stays |
| 108-110 | - Calculation Scope: "Add to audit pipeline" applies the trial (the tables it co | B | .claude/design/spaces/HOME.md | HOME.md section 12 (the gatekeeper at "Confirm and add"; the trial) |
| 111-124 | 4. Interaction & Event Mapping | C | .claude/design/spaces/HOME.md | HOME.md sections 5, 6, 11, 12 (event table; the brush is removed) |
| 125-125 | Exploration filters and audit steps (D-0016, D-0178, D-0311, D-0327; built 2026- | A | rules file | the two lists and their gates (a new render function MUST apply the same gates): stays |
| 126-168 | 5. The Theater Layout Model (Updated ADR-043, 2026-04-23; ADR-085, 2026-08-10) | B | .claude/design/spaces/HOME.md | HOME.md sections 4, 5, 7, 10, 12, 13, 14 (theater layout, data area, Compare, component matrix) |
| 169-208 | 7. Session Management vs. Global Export | B | .claude/design/session_register.md | session_register.md (7.1 session management, sessions, ghost save, audit log, actions) |
| 209-301 | 7.2 Export Results Bundle (Export Panel — Left Sidebar, ADR-047, updated 2026-05 | C | .claude/design/export_specification.md | export_specification.md (7.2 export rules 1 to 11, bundle, report spec; 7.3 superseded); the one rule kept: exploration is never exported |
| 302-302 | 8. Filter builder (Phase 21-F — Left Sidebar, 2026-04-23; ADR-085, 2026-08-10) | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 303-329 | 8. Filter builder (Phase 21-F — Left Sidebar, 2026-04-23; ADR-085, 2026-08-10) | B | .claude/design/spaces/HOME.md | HOME.md section 6 (filter builder) |
| 330-331 | VizFactory predicate pushdown: HOME does not inject applied_filters into plot_co | B | .claude/design/plot_config_cascade.md | plot_config_cascade.md section 7.2 (predicate pushdown) |
| 332-343 | 9. Metadata Ingestion (Data Import Panel — Left Sidebar) | B | .claude/design/spaces/HOME.md | HOME.md section 16 (Data Import) |
| 344-345 | 2. The check (as built; D-0034, DEC24, DEC25). On Apply, every file is checked B | B | .claude/design/data_matching.md | data_matching.md sections 6 and 7 (the file check) |
| 346-359 | 4. All files or none. If any file of the Apply is refused, none is written and e | B | .claude/design/session_register.md | session_register.md sections 5 and 6 (copies kept, provenance, W4b, W6, S7) |
| 360-366 | The ids after a replacement (D-0572 to D-0599, D-0613; built 2026-11-24): the fi | B | .claude/design/data_engine.md | data_engine.md section 3 (the ids after a replacement) |
| 367-396 | 10. Data Ingestion & Excel Converter (Data Import Panel — Left Sidebar) | B | .claude/design/spaces/HOME.md | HOME.md sections 16 and 25 (data ingestion, Excel converter: deferred); TEST_LAB.md |
| 397-525 | 11. Sidebar Configuration — Slot Registry (ADR-073, 2026-05-09) | B | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md section 4 (slot registry) and sections 2, 3; HOME.md sections 2, 22; the old 12a to 12c audit text: HOME.md 8, 11, 12, 13 |
| 526-543 | 12b. AuditStep Schema | B | .claude/design/session_register.md | session_register.md (saved form of an audit step) |
| 544-544 | REMOVED (FLOW-3, 2026-11-27; D-0665): the field plot_scope of a step, the bucket | A | rules file | tombstone with its own expiry (Phase 40): stays |
| 545-557 | reason is a free-text string, written in the panel of the trial before the step  | B | .claude/design/spaces/HOME.md | HOME.md section 13 |
| 558-605 | 12d. The session: a register with a stable id, and the saves of its audit (S1, b | B | .claude/design/session_register.md | session_register.md sections 1 to 4, 7 to 11 |
| 606-620 | 12e. Gallery → T3 Transplant Rules | B (expired tombstone, deleted) | .claude/design/spaces/GALLERY.md | GALLERY.md section 1 (the clone was removed by ADR-093); tombstone expired |
| 621-654 | 12f. Export Report Spec | B | .claude/design/export_specification.md | export_specification.md section 11 (report) |
| 655-665 | 12g.1. Storage shape | B | .claude/design/spaces/HOME.md | HOME.md sections 8, 13 (storage of steps at places) |
| 666-689 | 12g.2. Primary-key set | B | .claude/design/data_engine.md | data_engine.md section 7 (key sets); HOME.md section 13 |
| 690-722 | 12g.3. Authoring rules — column targeting | B | .claude/design/spaces/HOME.md | HOME.md sections 11, 13 (column targeting, where a step is written, fields) |
| 723-730 | 12g.6. Right-sidebar audit panel (D-0779; AUDIT-ENTRY-REDESIGN, HOME-RIGHT-PANEL | B | .claude/design/spaces/HOME.md | HOME.md sections 11, 13 |
| 731-734 | 12g.8. Ghost save & restore | B | .claude/design/session_register.md | session_register.md section 8 |
| 735-742 | 12g.9. Aesthetic propagation: removed | B | .claude/design/spaces/HOME.md | HOME.md sections 13, 14 |
| 743-754 | 12g.11. Export report — primary-key warning persistence | B | .claude/design/export_specification.md | export_specification.md section 11 |
| 755-792 | 13. Home Module State Object | B (verbatim) | .claude/design/spaces/HOME.md | state object of HOME: carried verbatim to the HOME.md appendix |
| 793-794 | Panel independence rule: Every top-level panel (Home, Gallery, Blueprint Archite | A | rules file | panel independence rule: stays |
| 795-795 | HOME comes back as it was (HOME-RETURN-STATE; Eve, 2026-12-02, FOR_EVE/QUESTIONS | B | .claude/design/spaces/HOME.md | HOME.md section 21 |
| 796-796 | - Why it was lost, and the rule that keeps it (section 14, R4 applied to a retur | A | rules file | the rule that keeps HOME state on return: stays |
| 797-800 | - What a switch of user space does NOT do: it ends no trial and clears no filter | B | .claude/design/spaces/HOME.md | HOME.md sections 21, 17 |
| 801-813 | Reactive dependency graph: | B (verbatim) | .claude/design/spaces/HOME.md | dependency graph: carried verbatim to the HOME.md appendix |
| 814-870 | --- | A | rules file | section 14 Reactive Write Discipline (R1 to R4 and their lessons) and the Result lines of the panels rule: rules for agents, stay |
| 871-883 | 15. The id warning (HOME; D-0582, D-0585, D-0613; built 2026-11-24, step 6) | B | .claude/design/spaces/HOME.md | HOME.md section 19 (id warning) |
| 884-888 | CSS & Styling Rules (ADR-055, 2026-05-02) | A | rules file | CSS and styling rules (ADR-055): rules for agents, stay |
| 889-889 | - The banners (names pass, D-0410, D-0411, D-0470, D-0474, D-0482). The deployme | B | .claude/design/spaces/HOME.md | HOME.md section 2, app_features_scoping_guide.md section 2.3 (banners) |
| 890-905 | --- | C | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md section 2 (deployment resolution chain); the rule "UI code calls bootloader.get_location" stays |
| 906-906 | Path resolution (2026-05-02, ADR-048 §11): bootloader.get_location(key) returns  | A | rules file | path resolution rule (UI code calls bootloader.get_location): stays |
| 907-921 | App features | B | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md section 3 (flags, ids); HOME.md section 25 (user preferences, deferred) |
