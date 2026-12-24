Replaced on 2026-12-24 (FOR_EVE item 487): the file `tree.txt` and the rules to use it instead of searching are removed. Not current. Live file: `.claude/rules/workspace_standard.md`.

2. **./tree.txt**: Locate the physical file map.

## Further old sections

## 0. Mandatory Dispatch (Read Order)

To prevent AI Drift and Quota Waste, the Agent MUST follow this sequence upon initialization:

1. **./CLAUDE.md**: Adopt the high-level App features and Onboarding Context (entry point, see `CLAUDE.md` section 3).
2. **./tree.txt**: Locate the physical file map.
3. **./.claude/knowledge/project_conventions.md**: Identify the "Who/Where/How" for every component.
4. **./.claude/rules/rules_runtime_environment.md**: Lock the `./.venv/bin/python` path.

## 2. Primary Technical Bible

- **Roadmap:** `implementation_plan_master.md (./.claude/plans/)`
- **Execution:** `tasks.md (./.claude/tasks/)`
- **Architecture:** `architecture_decisions.md (./.claude/knowledge/)`
- **Dependency Map:** `.claude/knowledge/dependency_index.md` — **Read before modifying any engine/library/rule file.** Lists which files consume each component (forward links) and which components each file depends on (backward links). Includes a Sync Risk Register for historically-diverging pairs.
- **Audit Automation:** `audit_routine_registry.md (./.claude/workflows/)` — Scheduled audit routines for hygiene verification. Status matrix, routine definitions, how to add new audits. Read before implementing automated checks.
- **Audit Triage:** `audit_triage_protocol.md (./.claude/workflows/)` — **Mandatory at session start.** Run `grep -rL "^Status: PROCESSED" .claude/logs/audits/*.md 2>/dev/null` and triage any returned files before other work. Protocol defines how to convert audit findings to tasks and mark reports done.
