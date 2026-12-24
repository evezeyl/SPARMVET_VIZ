Replaced on 2026-12-24 (FOR_EVE item 487) by `.claude/rules/rules_verification_testing.md` section 3. Not current.

---
description: Instructions to trigger manual verification by the user
---

# Workflow: Manual Data Verification (@verify)

## 1. Logic Authority

This workflow is now centrally managed in the modular rule system.

**See**: [rules_verification_testing.md](../rules/rules_verification_testing.md)

## 2. Trigger

Triggered for any **Polars** transformation (Wrangling) or **Plotnine** factory implementation.

## 3. The Evidence Loop

All implementation work MUST follow the **Evidence Loop** defined in [rules_verification_testing.md](../rules/rules_verification_testing.md):

1. **Contract Pre-definition** (Test data & data analysis recipe).
2. **CLI Execution** via `argparse`.
3. **Materialization** to `tmp/`.
4. **Terminal Glimpse** via `.glimpse()`.
5. **Mandatory Halt** for `@verify`.

## 4. Completion

No task is marked [DONE] in `./.claude/tasks/tasks.md` without the @verify confirmation.
