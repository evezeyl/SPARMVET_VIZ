# Checklist: `.claude/rules/rules_ui_dashboard.md` (the HOME parts)

**Complete: yes, for HOME.** Method: the whole file (207 lines, 17 headings at lines 9, 18, 38, 67, 85, 97, 103, 117, 125, 132, 135, 138, 141, 145, 151, 166, 176) read. It is a RULE file and STAYS; HOME.md describes the HOME screen and links this file for the handler map (HOME.md section 24). Section 7 (BLUEPRINT) and the Gallery and caching invariants of section 5 are not HOME.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-8 | Front matter | stays in the rule file |
| 11 | Library sovereignty: the UI calls `libs/` | stays in the rule file (`rules_app_structure.md` holds the boundary) |
| 12 | Dynamic discovery: tabs and filter columns from the recipe and the schema | HOME.md sections 5, 6 |
| 13 | T3 = publication finisher: steps are filters, drops, removals by key, each with a reason; no action picker; no import from elsewhere | HOME.md sections 1, 8 (D-0665, ADR-093) |
| 14 | The audit steps are the audit trace; seed pins kept apart | HOME.md sections 14, 15 |
| 15 | Two kinds of file in a session (the register, the saves) | belongs to sessions (session_register.md) |
| 16 | State feedback: dimming overlay with "recalculating" | HOME.md section 20 ("Built differs": no such overlay after an upload) |
| 18-26 | Section 2: sidebars from the app features file, two-layer resolution, left panel types and gates | HOME.md sections 2, 22; the registry belongs to app features document |
| 26 | Filter state kept across user spaces | HOME.md section 21 |
| 28 | Right panel types and visibility by the app features file | HOME.md sections 2, 22 |
| 30 | Sidebar visibility and auto-hide | HOME.md section 2 (ADR-073 rule 5) |
| 32 | Focus mode of GALLERY | dropped: GALLERY, not HOME |
| 34 | The gatekeeper "Confirm and add" | HOME.md section 12 |
| 38-65 | Section 3: reactivity matrix by app features file; `passive_exploration`, `t3_audit`; flags; `qa`; selector visible; `testing_mode`; pipeline files production-mode; right panel exclusion | HOME.md section 22; the matrix belongs to app features document (`rules_app_features_flags.md` today) |
| 69 | The state object `home_state` | stays in the rule file and the contract section 13, linked from HOME.md |
| 70 | The pipeline builder scope (D-0322, DECIDED, not built as a check) | HOME.md section 8 (kinds of step); the check of an audit recipe belongs to `recipe_format_spec.md` |
| 71 | Unified Home Theater (ADR-043), group tabs and sub-tabs in accordions | HOME.md sections 2, 5 |
| 72-73 | Mode and data choice; the built note (D-0652 to D-0657, D-0663) | HOME.md sections 4, 5, 10 |
| 74 | Hierarchical visualization: sub-tabs | HOME.md section 5 |
| 75-84 | CSS layer: backgrounds, gaps, density, alignment, buttons, node colours, id sanitation | stays in `rules_css_style_spec.md` (sections 1, 3, 4, 9); HOME.md links it per section |
| 85-95 | Section 5: Gallery isolation, caching, taxonomy index | dropped from HOME.md: GALLERY and the Bootloader; HOME.md section 1 keeps "GALLERY hands nothing into HOME" (D-0008, ADR-093) |
| 97-174 | Section 6: Playwright smoke testing, handler map, infrastructure, tiers, commands, critical patterns, decision table | handler map linked from HOME.md section 24; the testing rules stay in the rule file and `rules_verification_testing.md` |
| 176-207 | Section 7: BLUEPRINT invariants | dropped from HOME.md: BLUEPRINT; HOME.md section 1 (BLUEPRINT builds recipes, D-0048) |
