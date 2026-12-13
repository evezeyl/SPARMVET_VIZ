Replaced on 2026-12-13 by D-1311 (live file: `.claude/design/session_workspace.md`, the test list of the flat copy, item (d)): no export holds an audit recipe that must run alone; an import applies the steps again (D-1292, D-1311).

Old text (item (d) of "Tests that must fail first", as it stood before 2026-12-13):

(d) The export's audit recipe is byte-equal to the flat copy plus the step lines, named `<id>_audit`, and runs alone (`test_audit_recipe_runs_alone.py`).
