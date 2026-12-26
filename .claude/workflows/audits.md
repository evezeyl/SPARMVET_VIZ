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

The runner works only on the branch `dev` with nothing uncommitted (the reports do not count). Otherwise it refuses with one line and runs nothing; it never changes the branch. Reports go to `.claude/logs/audits/audit_<name>.md`.

**A check keeps one report, on your computer.** Old reports piled up by the hundred and were read as the state of today. So the folder is not in git, and each run replaces the report of the same check. What must last goes into a task. A script reads the tree as it is, so the next run writes again every finding that is still there, also one that nobody had triaged. A report of an agent review (section 5) is not rewritten by any run: triage it before the same review is asked again. What each check looks for: `.claude/skills/hygiene/SKILL.md`.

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

Then write the first line of the report (the report is not committed; commit the tasks):

```
Status: PROCESSED <date> - <N> tasks created, <N> false positives skipped, <N> accepted debt
```

## 3. False positives

`.claude/workflows/audit_exclusions.yaml` holds what a script must not report. Each entry has a `reason` (specific enough to judge again) and a `review_trigger`. Which script reads it: `grep -l audit_exclusions scripts/*.py`. After a Polars or plotnine update, read the entries and remove those that are fixed.

## 4. A new audit

A script `scripts/audit_<name>.py` with `--help`, `--project-root` and `--output`; a row in the table of `.claude/skills/hygiene/SKILL.md` saying what it looks for; a test that plants a fault and sees it found (`app/tests/test_audits_find_planted_faults.py`); a line in `scripts/run_audits.sh` and in `docs/workflows/audit_scripts.qmd`.

## 5. Checks that are read, not run

| Check | When | Where the steps and the last date stand |
|---|---|---|
| Terms of Claude plans | before each release | `docs/deployment/release_howto.qmd` section 4 |
| Repository hygiene, old studies included | `/hygiene` | `.claude/skills/hygiene/SKILL.md` |

### Three reviews by an agent

No script can do these: somebody has to read and judge. Run one by asking a `reviewer` or `scout` for it; the report goes to `.claude/logs/audits/audit_<name>.md` (not in git) and is triaged as in section 2.

| Review | What the agent compares | It protects | When |
|---|---|---|---|
| Documents against behaviour (`doc_sync`) | what `docs/**/*.qmd` and `libs/*/README.md` say the code does, with what it does | a reader is not told of behaviour that is gone | after a large refactor, before a release |
| Behaviour against the ADRs (`adr_compliance`) | what a grep cannot see: a render that writes a reactive value through a helper, logic in a handler that belongs in a module, a decision on the app features name, an action that returns data unchanged on wrong input instead of an error | the architecture, and no result that changes silently | after a large change of `app/handlers/` or of the actions |
| App features (`app_features_consistency`) | `.claude/design/app_features_scoping_guide.md`, `config/app_features/*.yaml` and `.claude/rules/rules_app_features_flags.md` | a setup shows what its design says it shows | after a new flag, a new setup or a change of a flag rule |

