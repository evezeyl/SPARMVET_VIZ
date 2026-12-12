# Checklist: .claude/design/current_limits.md (Export section and the export rows elsewhere)

**Complete: yes.** The file is a living register and is NOT changed by this task; its export rows keep their "what the user sees" and "workaround" columns; the format is pointed to the new page.

| Element of the source | Where it went |
|---|---|
| Row: the export takes 60 to 85 seconds, no progress line (EXPORT-PROGRESS) | section 14 (deferred task); stays in current limits as a user-facing limit |
| Row: the export is refused when an audit step cannot be written, or when the data or recipe changed (`EXPORT_NOT_CREATED.txt`, `audit_recipe/ERROR.txt`); the re-base decided, not built | section 9; the re-base: no re-base, D-1270 (settled) |
| Row: a bundle exported before FLOW-3 has the steps checksum under the old name | section 6 and section 13 (the leg) |
| Row: the bundle does not hold the original recipe beside the audit recipe nor the hash of the audit recipe in the run file; the audit log is in the bundle | section 4, section 8 |
| Row: PDF and Word forms need Quarto, a headless Chromium, system libraries, a font; time to render; `report_RENDER_FAILED.txt` | section 9 (dependencies) and section 11 |
| Row: the Data Lineage diagrams are cut by an estimate of their height (PROVISIONAL, D-1117) | section 11 |
| Row: path budget (`stored_name_limit`) and room for the audit suffix (D-1126) | not about export format: recipe-format document; the audit suffix: section 4 |
| Row 45: the audit recipe of an export names no data file; `<id>_audit.data.yaml`; "tick the reproducibility box" | section 4 (D-1051: the export writes the listing, after the demo); the one tick: settled by D-0298 (documentation fix D3) |
| Rows 73 to 76, 82 to 88: session zip, hand-touched session folders, session format number, versions, own copy of the template, a session that cannot run | not about export: sessions document; for the bundle: the version refusal in section 13 and the refused export in section 9 |
| Row 74 (a bundle import into the session folder "not built") | stale: D-1053 decided, contract 12d and the importer say built; documentation fix D4 |
| Row 75: zip limits 500 MB and 2 GB; the export warns above 500 MB | section 9 (warning), section 13 (import limits) |
| Row 77: stored sessions and data growing (a line in the Session Management panel) | not about export: sessions document |
| Row 79: example data question, Row 86: upload | not about export: HOME document |
| Row 135: the id logs live in the app folder; deleting a session deletes its id log; the zip carries a copy | section 10 and the sessions document |
| Row 18: a pipeline data file that is also the metadata: the register and the export show the metadata's path (D-1056 REGISTER-OWN-LISTED-PATH) | section 6 (paragraph "Which file a table was read from", with code task candidate C6); stays in current limits |
