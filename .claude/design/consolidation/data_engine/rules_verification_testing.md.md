# Checklist: `.claude/rules/rules_verification_testing.md, engine parts only`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes (engine parts)**

The file is the testing protocol. Only the test names and the edge-case rules that bear on the engine are carried; the protocol itself stays.

| Element of the source (lines) | Where it went |
|---|---|
| 13-26 section 1: test naming, what tests what: transformer test files, engine boundary tests, lint gate, every recipe follows the spec | DE section 12 (test files of the engine); `engine_boundary_map.md` for the engine boundary test; the rest stays here |
| 35-49 section 3: the @verify protocol, evidence in `tmp/` (data and plots) | Stays here (testing protocol). DE section 12 names the tools that produce the evidence (`debug_wrangler.py`, `debug_assembler.py`) |
| 80-86 section 7: failure test mandate (ADR-034) | DE section 12 (failure test row) and section 9 |
| 168-182 section 9: edge cases in every test set, tests must be able to fail, do not leave things that should be gone (stale stored artifact removed when the change is detected), the export holds what the user validated, a shared component is tested once | DE section 12 (edge cases) and section 6 (clean-up table, "removed when the change is detected"); the export rule: `export_specification.md` |
| 27-34, 50-79, 87-167 CLI mandate, visibility protocol, guardrails, output directories, Playwright, headless baseline, browser selection, /tmp, timers | Not engine: stay in this rule file |
