> Replaced on 2026-12-24 in `.claude/rules/rules_gallery_standards.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

The name of the example is the `ui_label` of the plot entry; `info` holds `label`, `description` and `submission_date`:

---

Correct:
```yaml

---

          - name: geom_point
```

Wrong (both errors):
```yaml

---

          - geom: geom_point        # ← wrong key
