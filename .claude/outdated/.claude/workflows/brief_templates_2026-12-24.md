> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/brief_templates.md`. Below is the old wording of the sections that changed; it is not a rule.

## T1. builder (code and tests; tags sonnet/*, haiku/low, opus/*)
```
Task: <task id and one paragraph: what, why, what is NOT part of it>
Tag: <model/effort>. Worker: <builder | builder-opus>.
Governing rules: <rule files and ADR numbers that touch these files>
Worktree: .claude/worktrees/<task>   Branch: task/<task>   Base: <branch and commit>
May edit: <files>.   Must not touch: <files other workers edit; CLAUDE.md; .claude/hooks; pyproject.toml>
Steps: <numbered, with one example of the expected result for the first step>
Tests: <the exact test files or commands; not the full suite>
First: read tmpAI/progress.md in the worktree if it exists; keep it current.
Run every test command through the runner: `./.venv/bin/python assets/scripts/run_capped.py [--heavy] -- <command>` (memory limit; `--heavy` for the headless suite, the browser files of a merge and the full browser run: ONE heavy run at a time on the machine, a second waits on the lock and says who holds it). At most one worker runs a heavy suite at a time. Heavy allowed for this worker: <yes / no> (the coordinator decides and writes it; `.claude/workflows/eve-test-env.md` section 1). Never put a worktree or a large file in /tmp. Do not look for another run with `pgrep`.
Answer in your report: what happens to <X> after this change? (for each place this change reaches)
Report: first block of at most 15 lines, then the full report; save it as tmpAI/reports/<task>_builder.md.
```

## T2. reviewer (diff review and test runs; sonnet/medium)
```
Review: branch <branch> against <base> (git diff <base>...<branch>).
Check the diff against the ledger (`.claude/knowledge/decision_ledger.md`): for each decision that governs it, complied / contradicted / not covered, with the decision text AND the code line.
Also check from the other side: the decisions that govern the files of the diff (through the doc: links in @deps).
Run: <the headless baseline command of rules_verification_testing.md section 8 | the ONE full browser run | named files>
Run every test command through the runner: `./.venv/bin/python assets/scripts/run_capped.py [--heavy] -- <command>` (memory limit; `--heavy` for the headless suite, the browser files of a merge and the full browser run: ONE heavy run at a time on the machine, a second waits on the lock and says who holds it). At most one worker runs a heavy suite at a time. Heavy allowed for this worker: <yes / no> (the coordinator decides and writes it; `.claude/workflows/eve-test-env.md` section 1). Never put a worktree or a large file in /tmp. Do not look for another run with `pgrep`.
Say what each check you ran cannot see. Never "looks fine": exact output lines.
Report: verdict (merge / fix first) in the first block, then findings by severity; save as tmpAI/reports/<task>_review.md.
```
