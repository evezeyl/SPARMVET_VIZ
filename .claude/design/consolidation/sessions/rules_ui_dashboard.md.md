# Checklist: `.claude/rules/rules_ui_dashboard.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` (19 hits), each accounted for.

| Line | Element | Disposition |
|---|---|---|
| 5 | `@deps documents:` list incl. `session_handlers.py` | not about content |
| 13, 70, 72, 82 | T3, audit steps, mode switch, "sandbox rows" colours | not about sessions: audit and HOME documents |
| 15 | "Two kinds of file in a session": the folder, the register, the saves `audit_{timestamp}.json` | Sessions section 2.2. The file name agrees with D-0823 (not stale). The line is stale only in "updated when the recipe or the metadata changes": the recipe-change event is gone since W2 (section 3.1) |
| 24, 26, 30, 34 | sidebar slot registry; panel types incl. `session_management`; "Import/Session" controls | HOME document |
| 42, 55 | app features matrix column "Sessions"; flag `session_management_enabled` | HOME document and the flags rule |
| 107, 109 | handler map: `session_handlers.py` (`_restore_session`) | section 15 |
| 161 | test of the Apply gate in `test_session_manager.py` | not about sessions |
| 200, 203 | BLUEPRINT `@register_action`; "20-step session undo deque" | BLUEPRINT document |
