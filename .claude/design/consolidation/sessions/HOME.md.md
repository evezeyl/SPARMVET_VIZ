# Checklist: `.claude/design/spaces/HOME.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` (13 hits). The page is the HOME user space design and stays.

| Line | Element | Disposition |
|---|---|---|
| 6 | status: "sessions" built | section 16 |
| 9 | where the detail is (reading guide) | not about sessions |
| 41 | Audit mode switched on only by the "sandbox" flag; "requires export, Compare and sessions" | not about session content: HOME's gating (section 18). The flag fatal rule D-0018 stays in the flags document |
| 49 | audit steps registered in a copy of the recipe | audit document; for the session's copy, section 4 |
| 57 | heading "Export, import, sessions" | structure |
| 60 | import: invalid recipe blocks | not about sessions |
| 61 | "the session holds the recipe and data references ... a warning on restore, kept only for the same recipe with another data batch"; "restoring recomputes" | STALE and conflicting: replaced by D-0716, D-0711, D-0712 (refused, not warned) and D-1034 (a session holds its own copies, not references). The rest of the line (other recipe refused D-0317, older file refused D-0312, the log) is in sections 3.2, 8, 12 |
| 62 | hashes per node; the data hash | not about sessions (keys document) |
| 77 | table row: Session = save, restore, import, export, delete: built | section 16 |
| 85 | HOME adds steps to a copy | audit document |
| 99 | gating: audit mode needs sandbox flag plus export, comparison and sessions | HOME flags |
| 108, 113 | code module map: `session_handlers.py`, `session_manager.py` | section 15 |
| 119, 120 | built list and rebuild note | not about sessions |
