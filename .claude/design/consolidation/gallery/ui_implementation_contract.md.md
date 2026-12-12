# Checklist: `.claude/rules/ui_implementation_contract.md`, the Gallery parts

**Complete: yes** (for the Gallery parts). Method: the file (very long) was searched for Gallery, gallery and `gallery_`; every hit was read in its section: section 1 area (the Gallery send-to-T3 button gone), section 2 (frame, the widths), section 9 and the lineage notes (no Gallery text), section 11d (the three gallery panel rows and `gallery_main`/`gallery_right_info`), section 11e (freestanding panels), section 12e (REMOVED clone), section 13 (HOME returns after a visit to GALLERY: HOME's), the line about the right panel. GL = `.claude/design/spaces/GALLERY.md`.

| Where | Element | Disposition and state |
|---|---|---|
| 2, frame text | the four user spaces share the frame (left panel, centre, right panel); widths and the drag handle (`rules_css_style_spec.md` section 12) | GL section 5.5 (DECIDED D-0375, D-0381, D-0385; the widths are the frame's, owner `rules_css_style_spec.md` section 12 and HOME's page) |
| 11d table, `gallery_info` | the Info panel of the example shown, same place and renderer as HOME's `data_analysis_recipe_info` (`app/modules/info_view.py`), content output `gallery_info_ui` | GL section 4 (DECIDED D-0902, D-0917, D-0937; built); the shared renderer: HOME's page (pointer) |
| 11d table, `gallery_main` | freestanding panel: the taxonomy/search accordion (`gallery_viewer.build_sidebar_ui()`) | GL section 5 (built) |
| 11d table, `gallery_right_info` | static "Gallery Explorer" card | GL section 5.4 (built; UX-GALLEXP-1 open: PLANNED, GL section 12) |
| 11d table, `notification_log` | alert log moved to the left in every workspace (issue #33) | GL section 5 |
| 11d, note "Superseded (2026-11-08, issue #42)" | Gallery's and Blueprint's sidebars go through the registry; the content stays bespoke | GL section 5, 9 (DECIDED D-0011) |
| 11e | freestanding panels (left only): `_left_freestanding_renderers` holds `gallery_main`, `blueprint_main` | GL section 10 (code as built); the mechanism: the scoping guide and the registry (pointer) |
| 11e | the HOME left-panel memory after a visit to another space | HOME's page (D-0938, D-0991); GL section 5.5 points |
| 12e | "Gallery to T3 Transplant Rules": REMOVED (ADR-093) | history; GL section 1 (the rule it ended in) |
| 1 (the Removing... part) and the T3 notes | `t3_sandbox_enabled` no longer has a "Gallery Send to T3" control (ADR-093 point 5) | GL section 1 (carried) |
| 13 | HOME comes back as it was after a visit to GALLERY: the test is `test_home_return_state_browser.py` (Gallery and Blueprint) | HOME's page; GL section 5.5 points |

Counts: 11 rows, all with a disposition.
