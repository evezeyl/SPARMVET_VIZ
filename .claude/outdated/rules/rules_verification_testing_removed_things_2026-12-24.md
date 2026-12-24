> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_verification_testing.md`. The lines below are the old lines that changed; they are not rules.

- **Library integrity suite (optional CLI report):** `libs/{lib}/tests/{lib}_integrity_suite.py` is a command-line runner that discovers the components of a library and writes a text report for a person to read (today: `viz_factory`, `ingestion`, `id_reconciliation`). It is not a pytest wrapper and it is not the gate. The transformer no longer has one: its integrity suite and four of its debug runners stopped working with recipe format 1 and were replaced by the pytest files above (ACTION-RECIPES-1, Eve 2026-11-14).
old `AquaSynthesizer` API (the current tests are `libs/test_lab/tests/test_synthesizer.py`,
and `test_extractor.py`). The UI-level Apply gate test, AUDIT-GATE-UI-1, exists
