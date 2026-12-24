> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_ui_dashboard.md`. The lines below are the old lines that changed; they are not rules.

| `app/handlers/filter_and_audit_handlers.py` | Filter UI + T3 audit: `sidebar_filters` shell, `filter_rows_ui`, `filter_form_ui`, `filter_controls_ui`, all filter effects (the form is mounted once, here, in both modes; the one button Try of Audit mode is the step bar's, `app/handlers/step_bar_handlers.py`), `_make_remove_handler` factory; the audit step itself is made in `trial_handlers.py` (FLOW-3). | `define_filter_audit_server(...)` |

## Further old sections

### Commands

```bash
# Core unit tests (fast, ~2 s) — run first
PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_filter_operators.py libs/connector/tests/ libs/viz_factory/tests/test_deco2_components.py -q

# Playwright smoke tests (qa app features — deterministic, ~35 s)
PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_shiny_smoke.py -v

# App import must stay clean
python -c "from app.src.main import app; print('OK')"
```

### Decision table

| Test scope | Command |
|---|---|
| Fast regression only | `pytest app/tests/test_filter_operators.py libs/connector/tests/ libs/viz_factory/tests/test_deco2_components.py -q` |
| Full gate (required before merge) | Add `SPARMVET_APP_FEATURES=qa pytest app/tests/test_shiny_smoke.py -v` |
| Home Theater change (Phase 24+) | Both above + `python -c "from app.src.main import app; print('OK')"` |

---
