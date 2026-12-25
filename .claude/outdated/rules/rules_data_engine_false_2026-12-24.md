> Replaced on 2026-12-24 in `.claude/rules/rules_data_engine.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

(`tier1`, `tier2`; `tier3` in a plot entry), each a mapping with an optional `data_engine` (first key) and `steps` (D-0250; built).

---

- **`tier2`**: Optional. Contains plot-specific transformations (aggregations, reshaping to long format, specific subsetting). This is the "Branch". Its `steps` MUST be a Sequential List of actions.

---

- **`data_engine`**: Optional, the first key of a tier. The engine that runs the tier;

---

```yaml
tier1:
  steps: [ ...ordered actions... ]
tier2:                               # Optional: skipped via Identity Logic if omitted
  steps: [ ...ordered actions... ]
```

---

2. `tier1` (and optionally `tier2`): the tiers, each with its ordered `steps` (section 3).
