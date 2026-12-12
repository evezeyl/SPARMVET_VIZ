# Checklist: `.claude/design/session_register.md` (the earlier text, now rewritten as "Sessions")

**Complete: yes.** Every numbered section of the earlier text is listed. The earlier text is in git (`git show f8767fec:.claude/design/session_register.md`).

| Element of the source | Where it went |
|---|---|
| Header status, "Replaces in the plans", tags | Sessions section 0 |
| Section 0 table, decisions 1 to 4 (register per main dataset, one audit on screen, steps never mix, metadata updatable) | sections 1, 6, 7 |
| Decision 5 (copy in the session's folder, hash once, user files never replaced) | section 2.2 |
| Decision 6 (one app-owned folder, built at start) | section 2.1 |
| Decision 7 (the session's copy of the template) | section 4 |
| Decision 8 (retention by hand, growth warning) | section 11 |
| Decision 9 (same recipe and data reopens the same session) | section 9 (changed by D-1062 and D-1057; noted) |
| Decision 10 (the label) | section 9 |
| Decision 11 (id log per session; delete and zip) | section 12, 10.1, 11 |
| Decision 12 (`who` reserved) | section 3.1 |
| Decision 13 (recipes written by the app go to the user's area) | section 17 |
| Decision 14 (`cache` key removed) | section 2.1 |
| 1 Overview (ten points) | sections 1, 3.2 |
| 2 The register file (the JSON example and the field table) | section 3.1 (the example is dropped: format 8 example, replaced by the field table) |
| 3 The index; 8b S3 built | section 11, 9 |
| 4 The audit link and the state table | sections 7, 8, 5.3, 9 |
| 5 The session folder (D-1034) | section 2.2 |
| 5b App root, layout, what moves (incl. `blueprint_drafts/`, `session_intake/`), writes outside `user_data` | section 2.1 (the `blueprint_drafts/` row is there); the writes outside `user_data` are summarised in section 17 (the survey file `WHERE_THE_APP_WRITES.md` has the file:line detail) |
| 5c Template copy | section 4 |
| 5d Retention and growth, D-1172, D-1173 | section 11 |
| 5e Label and reopening | section 9 |
| 5f Id log per session | section 12 |
| 5g Own recipes | section 17 |
| 5h `cache` key removed | section 2.1, 17 |
| 6 What stays unchanged | section 1 point 8 |
| 7 Migration: none | section 3.2 |
| 8 The slices table | section 16 |
| 9 What S1 built: retry; damaged record; unwritable register keeps the view (l.245); Add not refused when disk differs (l.247); first sync sets nothing aside, no-register session identified by hashes (l.248); set-aside steps in memory; review points; refuse or adopt; keep-both history | sections 3.3, 7, 9, 10.2 (all stated); "adopt" answered by D-0742 |
| 9b S2 built | section 2.1 |
| 9c S4 built: source and `recorded_at`; events restore/export/data_kept; `found_on_disk` and its notice; the small choice to write it also into the earlier session (not done) | section 3.1 (all stated, including `found_on_disk` with built state after W5 not checked) |
| 9d Import of a stored session (D-0743) | section 10.2 |
| 9e S5 built (replaced in part by W4a) | sections 2.2, 5.3, 8, 11; the store is dropped (replaced by D-1034) |
| 9f S6 (replaced by W2) | dropped: replaced by section 4 |
| 9g S10 built (zip; replaced in part) | sections 10.1, 10.2 |
| 10 What is left OPEN; 11 What I did not verify | nothing is open any more: items 170 to 172 are agent-only or built differently (session_register.md, "Open for Eve"); the unverified grep notes are dropped (history of S1) |
| 9h S9 built (id log per session; open questions 1 to 3 are answered by D-0982, D-0983) | section 12 |
| 9i S6b | dropped: replaced by W2 |
| 9j S7 built (rules of ids; second round D-1017 to D-1021; open points) | section 6; open points in O6 |
| 9k W1 | section 13, 8 |
| 9l W2 | section 4 |
| 9m W7 (day = latest mtime; template_kept key; click acts on the notice as drawn; on screen) | section 4.1 (the on-screen wording belongs to HOME, section 18) |
| 9n W4a (module, register, intake, run, delete, zip, growth; Restore of a session that holds no copy of its data, l.419) | sections 2.2, 2.3, 10, 11, 8 (the no-copy Restore row is there) |
| 9o W4b (question, Replace it, first run, register fields, `original_path` and BP-S15a, no-copy Restore) | sections 5.4, 3.1, 8 |
| 9p W6 (setting, file, read only from the session, handoff all or none, followed session, register, export wording, not watched, `data_lookup` refused) | section 5.5 |
| 9q W5 | section 5.1 |
| 9r 2026-12-05/06 changes (list on choice, identity, notice first, old session kept, bundle session, name saved; tables waiting for a template with no example-data file) | sections 4.1, 5.2, 9, 10.4 |
