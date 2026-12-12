# Checklist: the Gallery lines of the other design files and records

**Complete: yes** for the Gallery lines (found by search, each read in its table or paragraph); the files are not Gallery sources apart from these lines. GL = `.claude/design/spaces/GALLERY.md`.

| File and lines | Element | Disposition and state |
|---|---|---|
| `developer_workflow.md` 6, 27, 71, 95, 160-183, 207, 222-234 | GALLERY in the producer journey (Gallery for inspiration); row "GALLERY to anywhere": copy the YAML text by hand; the "machine-assisted path" would duplicate manual copy | GL section 1 (DECIDED ADR-093, D-0008); the file is the owner of the cross-space handoff rule: GL points to it |
| `functionality_dependency_map.md` 105-111, 139, 164, 179 | section 6 GALLERY: one flag `gallery_enabled`; navigation derived | GL section 9; the map stays the owner of the flag cascade |
| `ui_panel_map_current.md` VIEW 4 (237-293) | the Gallery wireframe: "select + clone btn", a "Steps" panel; the CSS selector table | stale (the clone is gone, the sidebar is the six filter groups): GL section 14; the selector table is evidence for GL section 5 (ids as built) |
| `current_limits.md` 61 | default axis and legend titles with spaces: "built on branch `task/gallery-review`, not merged" | merged in 707a564a (`d17e28a4`): stale; GL section 14 |
| `current_limits.md` 136 | "The Gallery has no handoff into HOME or BLUEPRINT": by design | GL section 1 |
| `current_limits.md` 114 | after a visit to Gallery, HOME is as it was, except a value typed and not yet added | HOME's page; D-0993 (built: a typed text or number is kept) disagrees with this line: reported to the HOME page owner, not Gallery's |
| `app_features_scoping_guide.md` 60, 75, 95, 117, 134-136, 174, 195, 294, 297 | `locations.gallery`; `gallery_enabled` matrix; per-workspace sidebar files; panel registry; docs that still say the older thing; panel names in rules (`gallery_search`) | GL section 9 (pointer; owner of the matrix); row 14 (the rules still name `gallery_search`) is GL section 14 |
| `uml_model_plan.md` 71-76 | UC-GALLERY, UI-GALLERY, C4-COMP-GALLERY, COM-REACTIVE-GALLERY, GALLERY-BUNDLE | GL section 12 (GALLERY-STUDY part b: the UML is actualised from this page, PLANNED); the model is `docs/UML/app.mdj` |
| `plot_config_cascade.md` 15, 297 | the Gallery picture, its key and its tag checks go to the GALLERY document | GL section 7 (the picture, the key, the checks) |
| `recipe_format_spec.md` 40, 152, 211, 250, 260, 392, 525, 600-640, 786-788, 997 | the Gallery as recipes: profile, GP01 to GP08, taxonomy, `info`, the spec data file, tests | shared: GL section 3 points to section 9 of the spec; nothing copied |
| `home_guardrails.md` 72 | GP07: a Gallery example carries no `info.audit_of` | the spec owns it; GL section 3 points |
| `session_register.md` 324 | the Gallery index is a write outside user data | GL section 2 (the index is written only at the start check and by `refresh_gallery.py`, into the Gallery folder) |
| `export_specification.md` | no Gallery text | none (named in the brief; checked by search: nothing) |
| `data_engine.md` 126 | cites ADR-035 for Polars parity (wrong citation, ADR-106) | not Gallery; reported in GL section 14 as a record defect |
| `docs/UML/risks_and_technical_debt.md` 48 | a row on `submission_modal_ui` | stale (removed by D-0046): reported, GL section 14 |
| ledger | the Gallery decisions D-0008 to D-1174 | GL section 11 (each line checked in the ledger file; superseded ones are named, never cited as current) |

Counts: 16 rows, all with a disposition.
