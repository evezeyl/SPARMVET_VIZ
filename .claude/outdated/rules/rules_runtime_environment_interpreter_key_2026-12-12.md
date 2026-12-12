Replaced by D-0263 (the app's own Python is the only interpreter; the `python_interpreter` key is removed) in the live file `.claude/rules/rules_runtime_environment.md` section 5 (CONSOL-RULES-SPLIT, D-1260, 2026-12-12). Old wording, not a rule.

## 5. Python Interpreter Authority

- The path to the active Python interpreter MUST be defined in the deployment file in config/deployment/ (e.g., `runtime: {python_interpreter: "./.venv/bin/python"}`).
- UI components and scripts MUST fetch this path via the Bootloader rather than hardcoding environment-specific strings.
