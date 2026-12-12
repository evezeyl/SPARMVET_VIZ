# Checklist: .claude/rules/ui_implementation_contract.md (export parts: 7.2 rules 1-11, 7.3, 12f, 12g.11, 12d bundle import, 14/15 for export notes)

**Complete: yes** for the export elements. The file is a rule file and is NOT changed by this task; after the new page is accepted its section 7.2 should keep a short pointer plus the screen controls. What stays in HOME (screen, not format) is marked "HOME doc".

| Element of the source | Where it went |
|---|---|
| 7.1 Session management panel, session model, ghost save, save location, UI controls, Export Active Session / Import session / Delete | not about export: belongs to the sessions document (`session_register.md`); the bundle only points to it (section 1, section 13) |
| 7.1 audit log of a session (D-0679 etc.), the log place | section 8 (the bundle's copy); the writing of the log: HOME audit document |
| 7.2 Panel name, gate `export_enabled`, implementation `export_bundle_download` | section 2 (gate), section 14 |
| 7.2 UI controls: label (sanitised), `plot_format` PNG/SVG/PDF, no scope toggle, filter warning, download button | label and formats: section 2; the controls and their readiness: HOME doc |
| 7.2 rule 1 Key check; `EXPORT_NOT_CREATED.txt` | section 9 |
| 7.2 rule 2 Data source through `materialize_tier1/2/3` with the session keys; plots from the table the plot reads | section 5 |
| 7.2 rule 3 Build rule T3 > T2 > T1, `audited_frame` | section 5 (the audit copy now reads it; `audited_frame` is gone per design_t3) |
| 7.2 rule 4 Export is the Result plus the audited steps; exploration never exported; reminders; `plot_content_rules` | section 1 (rules 1, 2), section 2 (reminders), section 5, section 7 |
| 7.2 rule 4 DECIDED not built paragraph (D-0324, D-0333, D-0315, D-0345, D-0478): the audit recipe as the recipe that produced the figures, the original as baseline, audit record with hash, log always, `decision_hash` retired | section 4 (audit recipe, original, hash), section 8 (log), section 6 (`decision_hash` retired) |
| 7.2 rule 5 Traceability: hashes and keys in README, `report.qmd`, PNG/SVG metadata | section 6, section 5 (picture metadata) |
| 7.2 rule 6 Tests | section 14 |
| 7.2 rule 7 Tables no plot reads (D-0457) | section 5 |
| 7.2 rule 8 Audit steps at any tier: `T3_data`, `audit_steps.yaml` `steps_by_place`, baked steps, checksum `t3_audit_steps_sha256`, no fork; the "N of M places user verified" sentence in README and report, and "the audit recipe does not carry the mark" | section 5, section 4 (no fork; the sentence and the mark: paragraph "N of M places user verified"), section 6 (checksum name), section 7 |
| 7.2 rule 9 Audited table files `T1_data_audited.tsv`, `T2_data_audited.tsv` (D-0619) | section 3, section 5 |
| 7.2 rule 10 The audit recipe; ERROR.txt; running it alone; "Not built" list (hash in run file, audit log beside it, original recipe baseline) | section 4 (the audit log is built since 2026-12-01: section 8) |
| 7.2 rule 11 Audit log and coverage of each decision | section 8, section 7 |
| 7.2 "Scope (as built)", "Filename", "Bundle contents" table | section 2, section 1, section 3. The table is partly stale: it lists `data_analysis_recipes/<proj>/` (the code writes no such folder), `audit_steps.yaml` under `data_analysis_recipes/` (the code writes it at the root: C1) and `T3_data` for audited plots only (the code also writes it for own tier-3 steps): documentation fixes D1, D2; the T3 file for every plot is D-1269 (settled) |
| 7.2 rules 3 and 4 name `audited_frame` and `plot_content_rules` | stale: both are gone (design_t3); documentation fix D2 |
| 12d "The data a pipeline hands to the app (W6)": the export names such a table "delivered by the pipeline" with the path it was copied from (`read_from` `app_copy_of_pipeline_data`); the lookup `data_lookup: by_dataset_id` removed | section 6 ("Which file a table was read from"); the hand-off itself is not about the export: HOME / deployment document |
| 7.2 "Audit steps in report.qmd" and the `audit_steps.yaml` format | section 11, section 7 |
| 7.2 "No separate Export Audit Report button"; "Single Graph Export accordion removed" | section 2 |
| 7.2 "Metadata provenance in bundle" | section 10 |
| 7.2 "Export location: browser download" and "Deferred" | section 12, section 14 (deferred) |
| 7.3 Export Active Graph superseded | section 2 (replaced by D-0292) |
| 12f Export Report Spec: location, format, front-matter, report sections, Methods text, render engine | section 11 |
| 12g.11 Primary-key warning in the Methods text and the appendix | section 11 |
| 12g.1 to 12g.10 (storage of steps at places, primary-key set, authoring rules, where a step is written) | not about export: belongs to the HOME audit document |
| 12d "Import a reproducibility bundle (D-1053, D-0435)" | section 13 |
| 12d Restore / session zip / Delete; size limits of an imported zip (as a session matter) | the sessions document; the limits for a bundle: section 13 and section 3 |
| Section 9 (metadata ingestion) "success notice", copy of the metadata | not about export: belongs to the HOME document (Data Import) |
| Section 15 id warning: "The export" paragraph (a line in the Export panel; README and report say whether read) | section 10 (the screen of the line: HOME doc) |
| Section 14 "Result lines of the panels", Export panel result line (`export` id) | not about export format: HOME doc |
