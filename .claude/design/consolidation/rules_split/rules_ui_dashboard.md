# Checklist: `.claude/rules/rules_ui_dashboard.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (207 lines, 25 KB) was read in full; class A / B / C as in `ui_implementation_contract.md`. The earlier checklists `consolidation/app_features/rules_ui_dashboard.md`, `consolidation/home/rules_ui_dashboard.md`, `consolidation/gallery/rules_ui_dashboard.md.md`, `consolidation/sessions/rules_ui_dashboard.md.md` and `consolidation/blueprint/rules_and_contract.md` map each passage to its page section; they were relied on for the prose. Names, tests, file references and decision numbers that no page held were carried to the section "Code names and carried statements from the rules files (D-1260)" of the owning page. Stale text found and not carried: the matrix omits `demo-vetinst` and `web-demo` and lists a removed "Export Graph" column; `gallery_search` is not a panel any more; `blueprint_logic` is not in the registry; "BLUEPRINT never authors T3" is replaced by D-0063; "development deferred" is replaced by D-1166.

| Lines | Starts with | Class | Destination | Where / why |
|---|---|---|---|---|
| 1-13 | --- | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 14-16 | - audit steps IS the Audit Trace: There is no separate FILTERS.txt for T3. The T | B | .claude/design/spaces/HOME.md | HOME.md sections 13, 14, 20; session_register.md |
| 17-17 | 2. Left vs Right Panel Behaviors (ADR-073) | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 18-33 | 2. Left vs Right Panel Behaviors (ADR-073) | C | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md section 4; HOME.md sections 2, 21, 22 |
| 34-35 | - The Focus Mode (ADR-038): Gallery workspace left sidebar shows only gallery_se | B | .claude/design/spaces/GALLERY.md | GALLERY.md section 5 (the name gallery_search is stale: the registry has gallery_info, gallery_main) |
| 36-37 | - The Gatekeeper: the button on screen is "Confirm and add", one per place (tria | B | .claude/design/spaces/HOME.md | HOME.md section 12 |
| 38-56 | 3. App features Reactivity Matrix (Component Masking) | C | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md section 3 (the matrix there equals the files; this one omitted demo-vetinst and web-demo and listed a removed Export Graph column) |
| 57-57 | qa app features: Mirrors developer flags but sets automation.ghost_save: false f | A | rules file | the CI recommendation (qa for automated runs): stays |
| 58-66 | New flags (Phase 25 / ADR-052): | B | .claude/design/app_features_scoping_guide.md | app_features_scoping_guide.md sections 2 to 4 |
| 67-68 | 4. Coding Standards & Execution | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 69-69 | - Home Module State Object (home_state): A single reactive.Value dict holding na | B | .claude/design/spaces/HOME.md | HOME.md appendix (state object) |
| 70-70 | - The Pipeline Builder Scope: an audit step is only a filter, a column drop or a | B | .claude/design/recipe_format_spec.md | HOME.md section 8; recipe_format_spec.md |
| 71-73 | - Unified Home Theater (ADR-043): The "Analysis Theater / Viz" nav mode is elimi | B | .claude/design/spaces/HOME.md | HOME.md sections 4, 5, 10 |
| 74-74 | - Hierarchical Visualization: Home MUST organize data analysis recipe-defined pl | B | .claude/design/spaces/HOME.md | HOME.md section 5 |
| 75-176 | - CSS Layer (The High-Density Shell): | A | rules file | CSS layer: rules for agents, stay |
| 177-206 | The Blueprint Architect provides a "Flight Deck" for data analysis recipe design | B | .claude/design/spaces/BLUEPRINT.md | BLUEPRINT.md sections 0 to 4, 8, 13, 16; stale text: "deferred" (replaced by D-1166) and "BLUEPRINT never authors T3" (D-0063) |
| 207-208 | - A BLUEPRINT output reads HOME state only while BLUEPRINT is open (as built, 20 | A | rules file | stays in the rules file |
