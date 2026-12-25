> Replaced on 2026-12-24 in `.claude/rules/rules_agent_role_bioscientist.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

wrangling block structure (`tier1:`/`tier2:` mandatory)

---

      na: remove
    - action: polars_cast
      columns: [Year]
      dtype: String
tier2:
  steps: []   # Optional; omit if empty
```

---

A tier is its own key, with an optional `data_engine` and `steps` (D-0250); in a file it is included as `tier1: !include <file>`.

---

explicit `geom_*` layer first, all aesthetics under `mapping:`.

---

target_dataset: AMR_Profile_Joint
mapping:

---

theme: theme_light
layers:
  - name: geom_bar
    params: {}
  - name: position_dodge
    params: {}
  - name: labs

---

**`position` and `labels` as flat keys are NOT supported.** They must appear as named layers.

---

`target_dataset` must match a `joins` key in the master data analysis recipe exactly (case-sensitive).
