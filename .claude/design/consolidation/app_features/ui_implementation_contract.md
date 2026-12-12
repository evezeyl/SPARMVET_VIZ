# Checklist: `.claude/rules/ui_implementation_contract.md` section 11 (lines 397-495; NOT edited)

**Complete: yes, for section 11.** Method: lines 397-495 read. The rest of the file belongs to HOME, the export, the sessions and the other user spaces (the HOME checklist covers it); only the slot-registry section is the app features design.

| Line(s) | Element | Disposition |
|---|---|---|
| 397-399 | Section 11 supersedes the Phase 25-E hardcoded accordion spec; the layout is declarative and configurable per app features file and workspace | design: copied to section 4 |
| 401-408 | 11a: two-layer resolution table (slot list from `workspaces.<ws>.<side>_sidebar.panels`; feature flag from `is_enabled`); a gated-off panel is skipped silently; flags and cascades independent of the slot list | design: copied to section 4 |
| 410-448 | 11b: per-workspace config in the app features file (the yaml example for home, blueprint, gallery, test_lab, `!include sidebars/...`); shared configs in `config/ui/sidebars/` | design: copied to section 4 (the eight shared files named there) |
| 450-455 | 11c: `visible: false` excludes from the DOM; `visible: true` with no active panel renders an empty container; auto-hide when unset and every panel skipped; right-sidebar exclusion by `get_sidebar_config`, no name checks | design: copied to section 4 |
| 457-480 | 11d: the table of built-in panel types with gate flag, workspace and description (20 rows) | design: copied to section 4 as the list of types and gates; descriptions of the HOME panels belong to HOME.md section 2; the BLUEPRINT and Gallery panel contents belong to their documents; `gallery_info`: Gallery document (D-0902, D-0917, D-0937) |
| 482 | The note "Superseded (2026-11-08, issue #42)": every workspace goes through the registry, both sides | design: copied to section 4 (D-0011) |
| 484-490 | 11e: the registry is headless-safe; `get_sidebar_config`; `_build_left_sidebar` / `_build_right_sidebar` dispatchers; freestanding panels (`gallery_main`, `blueprint_main`); the app's redraw keeps open panels (D-0502); return from another user space keeps the panels (HOME-RETURN-STATE) | design: registry, `get_sidebar_config` and freestanding panels in section 4; the redraw and return rules belong to HOME (HOME.md section 2, contract section 13); the code locations: agent rule: stays |
| 491 | Per-workspace wrapper class and empty-state fallback on the right side | agent rule: stays (code detail) |
| 492-495 | `ui.py` reads the right-sidebar visibility; `SidebarValidator` at start and the CLI gate `scripts/validate_app_features_config.py --all --strict`; implementation tasks SIDEBAR-CONFIGS-1, SIDEBAR-REGISTRY-1, SIDEBAR-VALIDATE-1, SIDEBAR-UNIFY-1 | design: validation copied to section 4 (with the Built differs about unknown panel types); the task names: dropped (history of finished tasks; not found in `tasks.md`) |
