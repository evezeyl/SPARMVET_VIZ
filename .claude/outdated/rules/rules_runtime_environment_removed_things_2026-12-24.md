> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_runtime_environment.md`. The lines below are the old lines that changed; they are not rules.

toolbox that composes other domain libraries (`id_reconciliation`, `ingestion`) as a
one-directional consumer — no domain library imports `test_lab` back, so this does not
`test_lab` has no actual runtime import of either library (a stale, unused
`id_reconciliation` import was removed, finding F-17) — the
