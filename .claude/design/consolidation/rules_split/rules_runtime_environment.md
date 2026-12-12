# Checklist: `.claude/rules/rules_runtime_environment.md` (CONSOL-RULES-SPLIT, D-1260)

Method. The file (103 lines) was read in full. Class A for every section except section 5. Environment, directory governance, monorepo and Clear Lines library policy, engine marks, interpreter authority. The earlier checklist `consolidation/app_features/rules_runtime_environment.md` says the parts about deployment design are only the standing permit (rule) and section 5 Section 5 was rewritten to D-0263 (the ledger line says the key leaves the file and this rule file); the old wording is archived in `.claude/outdated/rules/rules_runtime_environment_interpreter_key_2026-12-12.md`; the `python_interpreter` key is still in four deployment files and the connect template (not mine to change, reported).

| Line | Section | Class | Destination |
|---|---|---|---|
| 9 | Runtime & Environment Authority (rules_runtime_environment.md) | A | stays in the rules file |
| 13 | 1. System & IDE Truths (Pinned Lifecycle) | A | stays in the rules file |
| 23 | 2. Directory Governance (The Master Root) | A | stays in the rules file |
| 41 | 3. Modular Monorepo & Editable Packages (ADR-011 / ADR-016) | A | stays in the rules file |
| 49 | 4. The "Clear Lines" Library Policy — Two-Tier Dependency Model | A | stays in the rules file |
| 53 | Tier 1 — Base layer: `libs/utils/` | A | stays in the rules file |
| 59 | Tier 2 — Domain layers: all other `libs/` | A | stays in the rules file |
| 76 | Tier 3 — Orchestration layer: `app/` and `assets/scripts/` | A | stays in the rules file |
| 92 | Engine marks (stage 0, ledger D-0458) | A | stays in the rules file |
| 99 | 5. Python Interpreter Authority | C (replaced by D-0263) | rewritten in place; old wording archived (.claude/outdated/rules/rules_runtime_environment_interpreter_key_2026-12-12.md) |
