> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_app_structure.md`. The lines below are the old lines that changed; they are not rules.

│   ├── step_bar_handlers.py    # The step bar (Audit mode): the band, the switch Condition | Drop columns, the step in words, the ONE button Try; mounts the fold-out. Words: app/modules/step_bar.py.
│   ├── trial_handlers.py       # The effects of the ONE way to create an audit step: Try (a condition, or a column drop), the marks, the reason, Add to audit pipeline; the fold-out of the step bar.
│   └── test_lab_handlers.py    # Test Lab tools: ID reconciliation, synthetic data, anonymisation.
| The step bar (the entry that creates an audit step: what it acts on, the kind switch, the step in words, the button Try) | `app/handlers/step_bar_handlers.py` (words: `app/modules/step_bar.py`) |
| What Try, the marks, the reason and Add to audit pipeline do (a condition or a column drop), the fold-out | `app/handlers/trial_handlers.py` (rules: `app/modules/audit_try.py`, `audit_add.py`; engine: `audit_trial.py`) |
| Test Lab tools (ID reconciliation, synthetic data, anonymisation) | `app/handlers/test_lab_handlers.py` |
