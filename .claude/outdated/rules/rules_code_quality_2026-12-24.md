> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/rules/rules_code_quality.md`. Below is the old wording of the sections that changed; it is not a rule.

## 5. Audit Script (Deferred — write before implementation sprint)

The script will be scripts/audit_code_quality.py (planned, not yet a file) with flags:
- `--lib <name>` — single library
- `--tier <A|B|C|D>` — check only one tier
- `--emoji-only` — fast scan for emoji violations (active now)
- `--output` — markdown report

Add to `schedule_commands.md` as Routine 14 when ready to implement.

**Do not write this script until the implementation sprint begins** — no point auditing
absent docstrings before the session that adds them.
