# Checklist: `.claude/rules/rules_app_structure.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (262 lines) was read in full with the earlier checklist `consolidation/data_engine/rules_app_structure.md.md`. Sections 1 to 6 (law, directory map, server.py content, public API of the navigator, handler contract, ownership matrix) are rules for agents who change `app/` and stay (HOME.md section 24 points at the maps). Section 8 (Home Theater key reactive components) is design of HOME and moved: the shell stability pattern (a rule) stays. Section 7 (the record of the behaviour-neutral refactor of 2026-04-23, three checks passed) is a history record and is archived in `.claude/outdated/rules/rules_app_structure_refactor_verification_2026-04-23.md`.

| Lines | Starts with | Class | Destination | Where / why |
|---|---|---|---|---|
| 1-216 | --- | A | rules file | sections 1 to 6: the Two-Category Law, the directory map, server.py content, the navigator API, the handler contract, the ownership matrix: rules for agents who change app/, stay (HOME.md section 24 relies on the maps) |
| 217-229 | 8. Home Theater Handler — Key Reactive Components (Phase 21, 2026-04-23) | C | .claude/design/spaces/HOME.md |  |
| 230-234 | Shell stability pattern (mandatory — see project_conventions.md §3a): | A | rules file | stays in the rules file (a rule for agents or a marker that must stay) |
| 235-253 | Type coercion (_apply_filter_rows): auto-promotes eq→in / ne→not_in when value i | B | .claude/design/spaces/HOME.md | Design (type coercion of `_apply_filter_rows`, the data preview outputs, the export bundle symbols): `.claude/design/spaces/HOME.md` sections 8 and 24, `.claude/design/export_specification.md`.  |
| 254-263 | --- | A | rules file | stays in the rules file |
