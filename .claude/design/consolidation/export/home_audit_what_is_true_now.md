# Checklist: .claude/design/home_audit_what_is_true_now.md (export and audit-log parts)

**Complete: yes.** The file belongs to the HOME document group; only its export elements are listed. It is NOT changed by this task.

| Element of the source | Where it went |
|---|---|
| Model sentence 6: what the user verifies is the table at the place; exploration never changes a plot and is never exported; the export holds the Result plus the applied steps | section 1 |
| Built: "the export writes the audited tables, the audit recipe and the per-place list of steps" | section 3, section 4, section 5, section 7 |
| Built: the audit log (2026-12-01, merge 801bd68c): `audit_log.jsonl` and `audit_log.md` in every export; code `audit_log.py`, `audit_log_use.py`, `audit_add.py`; logs in the app folder, no `locations.logs` (D-0894) | section 8 |
| Trial: a trial is never saved and never exported (D-0302, D-0327) | section 1 (rule 2, D-0837) |
| Superseded 2026-12-01 (D-0782): "Add" at ALL places | not about export: HOME audit document; the coverage consequence: section 7 |
| Decided: the audit log (D-0673 to D-0689): the mark per place, "who" initials, structure readable, part of EVERY export, the design accepted, last hash in the exports, "user verified - marked", the build waits, one log per session and goes with it, no reason on removal, the ids of the removed rows all written, in the step's record | section 8 |
| A restored session runs on its kept copy; the export names the recipe the figures ran on | section 6 (`recipe_run`) |
| The log place (D-0685, D-0686): superseded by D-0894; how a deployment says it is shared: open with the deployment study | section 8 (D-0894); the shared-deployment question: the deployment document |
| Open item 1: the limits and the words of the size warning of the audit log | section 8 (not decided) |
| Words and state of Compare, Try, Add, step bar, shown item, lineage panel | not about export: HOME audit document |
