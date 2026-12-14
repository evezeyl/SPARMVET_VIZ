Replaced on 2026-12-14 by D-1292, D-1311 and ADR-108 (live file: `.claude/design/home_guardrails.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- | An audit step that cannot be written as a recipe step being lost silently | No audit recipe; `audit_recipe/ERROR.txt` and a notice; the rest of the bundle is complete | `app/modules/audit_places.py` (`audit_recipe_of`); `app/handlers/export_handlers.py:1639` (writes `audit_recipe/ERROR.txt`); old section 7.2 rule 10 (export_specification.md) | `test_audit_recipe_runs_alone.py`; `test_audit_places_export.py` | D-0622, D-0535 | built |
