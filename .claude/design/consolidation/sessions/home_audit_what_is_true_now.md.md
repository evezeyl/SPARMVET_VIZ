# Checklist: `.claude/design/home_audit_what_is_true_now.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` (14 hits).

| Line | Element | Disposition |
|---|---|---|
| 3 | header: the merges checked | not about sessions |
| 5 | how to read this page ("a new session reads this first") | the word "session" is a working session: not about sessions |
| 34-36 | Try, Add to audit pipeline, the old way is out | audit document; saves per Add: section 7 |
| 38 | audit log per session | section 12 |
| 69-72 | removal and one rename; the audit log; D-0679; removing a step saves the session (D-0680) | sections 7, 12 |
| 73 | "A restored session runs on its kept copy of the recipe (S6b)... when the recipe on disk is not the version the session was saved on" | STALE: replaced by W2 (section 4: every session always runs its own copy, with no comparison with the recipe on disk) |
| 74 | log place superseded by D-0894 | section 12 |
