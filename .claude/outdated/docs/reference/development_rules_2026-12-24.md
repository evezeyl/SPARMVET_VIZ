> Replaced on 2026-12-24 (D-1892) by the live text of `docs/reference/development_rules.qmd`. Below is the old wording of the sections that changed; it is not a rule.

### 2. The Automatic Test Mandate (`rules_verification_testing.md`)
**Scope:** The `./libs/` ecosystem.
**Mandate:** Every component of a library has an automatic test in `libs/{lib}/tests/test_*.py`, run by pytest: a new action, plot component or public function without a test fails the suite. A test must be able to fail: break the code once and see a test fail.
Some libraries also have an optional command-line report, `libs/{lib}/tests/{lib}_integrity_suite.py` (today `viz_factory` and `ingestion`). It is not the gate.
