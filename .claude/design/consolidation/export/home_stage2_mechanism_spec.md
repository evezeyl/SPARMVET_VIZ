# Checklist: .claude/design/home_stage2_mechanism_spec.md (read in full; HISTORICAL record, 2026-11-15, draft v0.2; export elements only)

**Complete: yes** for the export elements. The file stays a dated record; it is not changed.

| Element of the source | Where it went |
|---|---|
| "Original recipe and audit recipe" paragraph (HOME opens the original; only Blueprint edits; the copy is the audit recipe; the steps of the original cannot be edited; point 7: the export is the audit recipe: the original steps plus the audit steps still in it) | section 1 (words), section 4 |
| Section 3: the audit copy (resolved single file, `plots` mirror removed; written by `build_mode2_recipe`), the audit folder in the session (D-0319, D-0340) | section 4 (the audit recipe is flattened once, D-0975, D-0977; the folder is the sessions document) |
| Section 3: series key `E . rC . dC . [a1] . [s2] . [a2] . [s3] . [a3]` (ADR-101) | section 6 (Keys) |
| Section 3: event `{ts, initials, type: created|removed|reverted|ack_warning, step id, payload}` `[MINE]`; replay gives the copy's steps; exported | section 6 (an undecided proposal; the built log of section 8) |
| Section 3, point 6: re-base `[MINE, S2-3]`; the export is refused until the user re-bases; each step applied, not concerned or broken | section 9 and D-1270 (no re-base; settled) |
| N7 point 2: the event log of the audit goes into the export | section 8 (decided and built since: D-0478, D-0673) |
| S2-1: steps run in the recorded order in the table, the plot, the bundle and the exported recipe; a step on a column dropped earlier is an error naming plot, step, column and fix | section 7 (D-0096) |
| Section 4 "Export and import legs": engine, data (per-file hashes), recipe, audit recipe, steps, record (with reasons and the event log), the series key of every exported node, format versions, file and content hashes of the frames; `na` and `closed` of every filter step; the seed of every random layer; the plot engine and its version; import: invalid recipe or unknown format version blocks; each leg match / mismatch / not checked; a bundle that differs from its own hashes needs an acknowledgment (replaced: D-1272, no acknowledgment) | section 6 ("What each hash answers"; target only unless stated), section 13, D-1272 |
| Section 5, P4 node keys, P5 walking skeleton, P6 counts and event log, P10 export and import with the legs, the exclusion table, the attrition table, the caption, sessions and re-base (all NOT BUILT in the record) | section 6 (exclusion and attrition tables: target only); the build plan is not about the format: stays in the task list |
| Section 1 table of other owners (recipe format, the checker, the T3 container) | not about export: recipe-format document |
| Open item: what happens when a bundle differs from its recorded hashes (P10) | section 13, D-1272 (no acknowledgment; settled) |
