# Checklist: `.claude/design/functionality_dependency_map.md` (189 lines)

**Complete: yes.** Method: the whole file read (headings at lines 1, 17, 27, 148, 174, 184). It stays as a source file.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-13 | Title, notes, companions; purpose: user function to code flag | the page section 1 (the principle), section 3 |
| 17-23 | Concept: user functionality vs code flag; non-negotiable dependencies are cascades checked at start, other flags are free | the page section 1 and 3.1 |
| 29-36 | 1 VIEW: `default_tier` always T2; `tier_toggle_t1t2_enabled` | dropped: the keys do not exist (D-0350); the view choice is HOME.md section 4 |
| 40-49 | 2 PASSIVE_INTERACT: `passive_filter_enabled`, `hashes_export` always on, ghost save off | replaced: `interactivity_enabled` (page 3.1); hashes always on: export_specification.md section 6 (ADR-069); ghost save has no cascade (page 3.1) |
| 53-70 | 3 ACTIVE_INTERACT: the T3 cascade list (comparison, `audit_report_enabled`, sessions, ghost save, export, two tier toggles) | replaced by D-0018: the audit requires comparison, sessions and export (fatal); the other five items are not required (page 3.1) |
| 74-88 | 4 EXPORT: one flag; scope toggle; startup error if T3 on and export off; ADR-069 field list; image metadata | `export_enabled`, D-0018 cascade: page 3.1; scope toggle removed (D-0292); the field list and image metadata: export_specification.md |
| 92-101 | 5 IMPORT: `metadata_ingestion_enabled`, `import_helper_enabled`; "superset rule"; unified panel; overwrite | page 3.1 Group C (no superset rule: wrong as built); the panel: HOME.md section 16 |
| 105-111 | 6 GALLERY: `gallery_enabled` | page 3.1 Group D |
| 115-121 | 7 BLUEPRINT: `blueprint_enabled`, sub-flags deferred | page 3.1 Group D (D-0007); the edit and agent flags are fatal cascades (ADR-077) |
| 125-131 | 8 TEST LAB: `test_lab_enabled`, sub-flags deferred | page 3.1 and section 7 (D-1158, D-1185) |
| 135-144 | 9 UI: `show_navigation` derived; selector visible true/false; badge; `ui_title`, `ui_subtitle`; `sidebar_deployment` | selector and badge: page 3.1; the others dropped (not read by code; `ui_title` refused, `renamed_keys.py:67`) |
| 148-170 | Cascade rules summary; `AppFeaturesConfigError` | page 3.1 (current cascades), section 5 (`DeploymentError`) |
| 174-182 | What deployers can freely configure | page section 1 and 3.1 (the free flags: export, import levels, user spaces, branding in the deployment) |
| 184-189 | What is NOT configurable: hashes always on; T3 cascade all or nothing; default tier T2; navigation derived | hashes: export_specification.md; cascade: page 3.1; default tier and derived navigation dropped (no such keys) |
