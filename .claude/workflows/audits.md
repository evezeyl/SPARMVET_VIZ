# Audits: run them, triage their reports

One page for the audit scripts. It replaces the triage protocol, the schedule page and the routine registry. What each script checks: the text at the top of the script (`--help`) and `docs/workflows/audit_scripts.qmd`.

**The timers are paused (since 2026-11-13).** The four systemd user timers are disabled and nothing else runs the audits by itself (no git hook, no CI). They are run by hand. Turning the timers on again is task `AUDITS-REACTIVATE-1`: check each audit against the code first, then run `./scripts/systemd/install.sh`.

## 1. Run

```bash
./scripts/run_audits.sh sunday      # @deps blocks, imports between libraries
./scripts/run_audits.sh wednesday   # recipe check over every recipe
./scripts/run_audits.sh thursday    # app-feature flags, CSS, hard-coded paths, palettes
./scripts/run_audits.sh friday      # task list against the files
./scripts/run_audits.sh all         # the four above
./scripts/run_audits.sh ondemand    # packages, documents, model
./scripts/run_audits.sh --help
```

The runner works only on the branch `dev` with nothing uncommitted (the reports do not count). Otherwise it refuses with one line and runs nothing; it never changes the branch. Reports go to `.claude/logs/audits/audit_<name>_<date>.md`.

One script alone, on any branch: `.venv/bin/python scripts/audit_<name>.py --project-root . --output <file>`. Which scripts need `PYTHONPATH` or another option: `--help` and `rules_toolchain.md`.

## 2. Triage a report

A report is not triaged while its first line does not start with `Status: PROCESSED`. At the start of a session:

```bash
grep -rL "^Status: PROCESSED" .claude/logs/audits/*.md 2>/dev/null
```

If it lists files, triage them before other work. When there are several: failures of the recipes, the flags and the imports between libraries first; documents and packages last.

For each finding:

| Finding | Do |
|---|---|
| already an open task in `.claude/tasks/tasks.md` (same file, same problem) | skip |
| the file it names does not exist, or the example is a path in a code block of a document | false positive, skip |
| accepted on purpose (`.claude/workflows/audit_exclusions.yaml`) or a patch-level package update | accepted debt, skip |
| anything else | a task in `tasks.md`, with the name of the report and a model/effort tag |

```
- [ ] [AUDIT] <short description> - from audit_<name>_<date>.md [model/effort]
```

When in doubt, make the task with `[haiku/low]` and let Eve decide.

Then write the first line of the report and commit (`audit: triage <date>`):

```
Status: PROCESSED <date> - <N> tasks created, <N> false positives skipped, <N> accepted debt
```

`audit_<date>.md` files without a name part are session logs; a new one is written with its `Status:` line.

## 3. False positives

`.claude/workflows/audit_exclusions.yaml` holds what a script must not report. Each entry has a `reason` (specific enough to judge again) and a `review_trigger`. Which script reads it: `grep -l audit_exclusions scripts/*.py`. After a Polars or plotnine update, read the entries and remove those that are fixed.

## 4. A new audit

A script `scripts/audit_<name>.py` with `--help`, `--project-root` and `--output`; a test that plants a fault and sees it found (`app/tests/test_audits_find_planted_faults.py`); a line in `scripts/run_audits.sh` and in `docs/workflows/audit_scripts.qmd`.

## 5. Checks that are read, not run

| Check | When | Where the steps and the last date stand |
|---|---|---|
| Terms of Claude plans | before each release | `docs/deployment/release_howto.qmd` section 4 |
| Repository hygiene, old studies included | `/hygiene` | `.claude/skills/hygiene/SKILL.md` |
