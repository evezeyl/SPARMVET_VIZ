# Checklist: `.claude/rules/ui_implementation_contract.md` (session parts only)

**Complete: yes for the sections listed.** Sections read: 7.1, 7.2 (the session record in the bundle), 9 (the session parts), 12c, 12d, 12g.1 and 12g.8, 13, 14 (result lines). The rest of the file is HOME and is not about sessions.

| Element | Where it went |
|---|---|
| 7.1 Session Management panel, gate, function (resume, several sessions) | Sessions sections 9, 11; the panel is HOME's screen (section 18) |
| 7.1 What is saved per session | section 7 |
| 7.1 "Not saved: exploration filters, mode..." | section 3.1 (not in the register) |
| 7.1 Session model (folder, label, many sessions) | sections 2.2, 9 |
| 7.1 Ghost save and "never restored by itself" | sections 7, 8 |
| 7.1 Save location (`user_data`, Location 4) | section 2.1 (the app folder). The text "Users have write access to Location 4 only" is about deployments, not sessions: belongs to the deployment document |
| 7.1 UI controls (Export, Restore, Delete) | sections 8, 10, 11; the buttons are HOME's |
| 7.1 Line 205 "Restore checks that the main data and recipe are the open ones" | stale: replaced by W2 and W4a (section 8) |
| 7.1 Audit log of a session (D-0679, D-0683, D-0748) | section 12 |
| 7.2 Bundle record of the session (rules 10 and 11 touch session id) | section 10.3; the rest of the export is the export document |
| 9 Metadata ingestion flow, steps 2 to 8 (the check, all or none, nothing written where the user's file is, copy in the session) | sections 5.3, 2.2 |
| 9 Provenance of an upload | sections 2.2, 3.1 |
| 9 W4b example data | section 5.4 |
| 9 W6 pipeline data | section 5.5 |
| 9 S7 metadata update | section 6 |
| 9 The ids after a replacement (D-0572 to D-0599) | not about sessions: belongs to the data and ids document |
| 12c audit trace "no separate file" | belongs to the audit document |
| 12d Session identity, the register and the saves (format numbers, fields, events) | sections 1, 2.2, 3 |
| 12d The view and the session (steps set aside and brought back) | section 7 |
| 12d The session's copy of its template (W2) | section 4 |
| 12d The notice of a changed template (W7) | section 4.1 |
| 12d Restore (refusals, metadata notice) | section 8 |
| 12d Session Management panel (list, cards, actions, Export, Import, Delete) | sections 9, 10, 11 |
| 12d Import a reproducibility bundle (D-1053) | section 10.4 |
| 12d Stale form `t3_<time>` of the saves | replaced by D-0823 (`audit_<time>`): section 2.2 |
| 12d "DECIDED, not built: audit folder inside the session's folder" (D-0319, D-0340, D-0333) | Open for Eve O4 |
| 12g.1 and 12g.8 storage and ghost format | section 7; the audit step shape belongs to the audit document |
| 13 State object and "HOME comes back as it was" | HOME's state, not sessions: belongs to the HOME document |
| 14 Result lines of the panels (replace at the next action, cleared on a change of session) | belongs to the HOME document; only the clearing on a session change touches sessions (mentioned in section 18) |
