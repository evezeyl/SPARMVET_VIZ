# Checklist: `.claude/design/home_guardrails.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` (18 hits). The page is its own register of guardrails (D-0696) and stays.

| Line | Element | Disposition |
|---|---|---|
| 12 | a stale or foreign table; "changed by another session on the same recipe and data" | not about session content (keys); the two-tab case is in section 2.2 |
| 20 | export from other files than looked at; zip of `EXPORT_NOT_CREATED.txt` | export document |
| 42 | a removal in a form the engine does not know: "recipe or session is refused" | audit document |
| 49 | a tried step leaking into the session, export, audit folder or key | section 7 (a trial is never saved) |
| 55 | heading "6. Sessions" | structure |
| 59 | steps set aside under the session's id | section 7 |
| 60 | session of another recipe restored | section 8 |
| 61 | session file of another format; "the current format is 8" | section 3.2. STALE: format is 10 |
| 63 | Restore on other data refused, names files | section 8 |
| 82 | an upload is read in full; all or none; kept as a copy | section 5.3 |
| 84 | Restore reading a kept copy deleted or changed | section 8 |
| 98 | G1b: closed by S1; steps no longer follow a data change; remaining edge | section 3.3 |
| 99 | G2: upload kept as a copy; "LEFT: it still makes a new session by itself without asking (the dialog before Apply is slice S8)" | section 5.3. The "LEFT" part is STALE: S8 is built (2026-11-30) |
| 100 | G3 CR-only file reads as zero rows | not about sessions |
| 108 | G11: who marked "User verified": initials typed once per session | section 3.1 |
| 109 | G12: the audit log | section 12 |
