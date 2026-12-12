# Checklist: `.claude/rules/ui_implementation_contract.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` on the file (96 lines). Every hit is accounted for below by line number. "Not about sessions" means the word is used for the audit sandbox (the flag `t3_sandbox_enabled`), an export zip, or a general use of "register"; the line belongs to the document named.

| Lines | Element | Disposition |
|---|---|---|
| 1 | status line ("sidebar slot registry") | not about sessions |
| 24, 31, 100, 504-506, 510, 609 | "sandbox" as the audit flag, T3 sandbox, Gallery clone | not about sessions: belongs to the audit and Gallery documents |
| 39, 55, 57, 59, 61, 63, 65, 67, 73, 86, 90 | header strip, shown item, Try, audit entry, one plot area, follow-ups, one way to create a step, defaults, metadata not an audit place, what HOME reads | HOME and audit documents. Session parts inside them: steps set aside and the saved steps = Sessions section 7; the session file "format number 6" in line 90 is stale (format is 10, section 3.2) |
| 122, 147, 149 | event table, strip, Compare (word "sandbox" or "session" only as the flag) | not about sessions |
| 170 | heading "Session Management vs. Global Export" | Sessions sections 9, 10; export in the export document |
| 174, 176, 178 | panel, gate, function (resume work, separate sessions) | section 9; the gate and panel are HOME |
| 180, 182, 185 | what is saved per session; "Reference to the active recipe and data source"; not saved (filters, mode, data choice, open tab) | sections 3.1, 7. Line 182 stale: the session holds its own copies (D-1034), not references |
| 187, 189 | audit log built 2026-12-01 | section 12 |
| 191-194 | session model: folder, many sessions, label | sections 1, 2.2, 9 |
| 197 | register `session.json` written when recipe and data load, "updated when the recipe hash or the metadata changes" | section 3.1. "Updated when the recipe hash changes" is stale (W2: no recipe-change event) |
| 198 | T3 ghost `audit_{timestamp}.json` | section 2.2, 7 |
| 199 | never restored or reopened by itself | sections 5.2, 8 (D-0950, D-1057) |
| 203-205 | UI controls; line 205 "Restore checks that the session's main data and recipe are the open ones" | sections 8, 10, 11. Line 205 STALE (W2, W4a, W1 refusals) |
| 225, 227 | export reads through the orchestrator with session keys; audit steps in export | export document |
| 238, 240 | audit recipe of an export (made from the session's flat copy); audit log and coverage in the bundle | sections 4, 12; export document |
| 244 | export filename | export document |
| 256 | `audit_steps.yaml` in the bundle | export document |
| 323 | filter value typed per session? ("map from text to real value") | not about sessions |
| 334 | metadata becomes the session's metadata, kept in the session folder | section 5.3, 6 |
| 344, 346, 349 | the check; all or none; copies kept, anchors dropped, refresh trigger | section 5.3 (the refresh and the stored anchors are now stated there) |
| 352 | provenance of an upload | sections 2.2, 3.1 |
| 354 | W4b example data (Replace it / Continue, `original_path`, not offered again, not followed) | sections 5.4, 3.1 |
| 356 | W6 pipeline data | section 5.5 |
| 358 | S7 metadata update | section 6 |
| 364 | status of Data Import | section 16 |
| 389 | Excel converter writes TSVs for the session's copy | not built; not about sessions (ingestion document) |
| 425, 468, 469 | sidebar slot `session_management`; `audit_stack` | HOME document |
| 518, 522, 524, 542, 544, 556 | audit node types, `drop_column` "within the session", node fields, removed fields, seed pin | audit document. Line 544: `audit_saves_count` and the old names removed (tombstone) |
| 558 | heading 12d | sections 1-3 |
| 560, 562 | session identity, register and sandbox | sections 1, 2.2 |
| 564, 566, 568 | register and saves; format number history; refusal of an older file | sections 3.1, 3.2 |
| 570, 572 | the view and the session; steps set aside; `home_state["session_id"]`; `_sync_session_provenance` | sections 7, 3.3 |
| 574, 576 | the session's copy of its template (W2) | section 4 |
| 578, 580 | the notice of a changed template (W7) | section 4.1 |
| 582, 584 | Restore and its refusals; metadata notice; session's own data; recipe refusal | section 8 |
| 586-595 | Session Management panel, list, cards, growth line | section 9, 11 |
| 597-602 | actions: Restore, Export, Import a zip, Import a bundle (D-1053), Delete | sections 8, 10, 11. Line 602 STALE: "a view that read a deleted copy reads the recipe's own data again" (D-0968: the table waits and is named, section 11). I did not find that phrase in current_limits.md (row 84 says a plain error) |
| 604 | "Restoring a T3 ghost triggers the T1/T2 restore logic first (steps 1 to 6 above)" | STALE: `restore_t1t2` was removed in S1 (section 8). Not carried |
| 624 | `report.qmd` in the bundle ZIP | export document |
| 652, 661, 731, 733 | 12g storage and ghost save of steps | section 7; step shape in the audit document |
| 684, 686, 720, 729, 737 | primary keys, primary key warning, no pending nodes, aesthetic override removed | audit document |
| 777, 780, 781 | state: `audit_saves_count`, `t3_ghost_file` ("the ghost file this session was restored from") | HOME state; the field name `t3_ghost_file` reads old (saves are `audit_<time>`): flagged for the HOME document |
| 795 | HOME comes back as it was (return to HOME) | HOME document (state, not sessions) |
| 845, 859-865 | reactive write discipline; result lines of the panels (cleared on a change of session) | HOME document; the clearing on a change of session is noted in Sessions section 18 |
| 873-880 | the id warning, one id log per session, the read click | section 12 |
| 912 | flag list incl. `session_management_enabled` | HOME document |
