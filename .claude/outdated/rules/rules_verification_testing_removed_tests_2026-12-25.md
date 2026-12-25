> Removed on 2026-12-25 from `.claude/rules/rules_verification_testing.md` section 8: the list of tests deleted on 2026-11-06 is history. Nothing here is a rule.

---

Removed on 2026-11-06 because they were broken and superseded:
`app/tests/test_reactive_shell.py` (app features switching is gone, ADR-053), the app features
benchmark scripts, and the `libs/test_lab/tests` demos that imported the old `test_lab.reconciler` and the
old `AquaSynthesizer` API (the current tests are the files of `libs/test_lab/tests/`). The UI-level Apply gate test, AUDIT-GATE-UI-1, exists
(`app/tests/test_shiny_smoke.py`, class `TestAuditGate`).
