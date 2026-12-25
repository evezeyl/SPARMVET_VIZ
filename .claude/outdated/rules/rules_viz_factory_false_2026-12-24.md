> Replaced on 2026-12-24 in `.claude/rules/rules_viz_factory.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

### 1a. Names of the plot components (DECIDED, not built yet)

Status: the rule is DECIDED (D-0091, D-0210, D-0218). The rename is NOT built. Today the registered names have no prefix. The examples in this file and in the recipes still show the old names until the rename task is done.

---

The old unprefixed names are refused with "did you mean" once the rename is built (D-0091).

---

1. **A YAML Data Analysis Recipe**: Located in `tests/test_data/` demonstrating the component usage.
2. **A TSV Dataset**: Providing the minimum required aesthetics for that component.
3. **A Rendered PNG**: Materialized during the `viz_factory_integrity_suite.py` execution.

---

(for example `position_jitter` with `random_state: 123`)
