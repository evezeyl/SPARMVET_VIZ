# Brief templates for the coordinator (written 2026-11-28, review session; PROVISIONAL until Eve reads it)

Why: the coordinator writes every brief on the most expensive model. What is the same in every brief is written once here; the coordinator fills in only the angle brackets. A brief does not quote decisions (`D-0791`): the agent checks the ledger itself.

What the agent files already carry (do NOT repeat in a brief): the goal quote, "read agent_principles.md and decision_compliance.md first", the commit rules, "no shims, no half fixes", the report duties. Rules: `CLAUDE.md` section 2.1. Models and effort per tag: `agent_dispatch_howto.md` section 3.

Report format for every worker (ask for it in the brief): a FIRST block of at most 15 lines (verdict or done/not done, files, tests run and result, open choices, what was not done), then the full report below it. Long reports are saved as `tmpAI/reports/<task>_<agent>.md` and the coordinator reads the first block unless it needs the rest. Nothing is dropped: the detail stays in the file. The coordinator may ask for more, and a worker may say more is needed (Eve, `D-0734`).

## The worktree step (in every brief that runs code)

A worktree has no `.venv`, and the shared one points at the MAIN checkout: without this step a worker tests the main checkout's code and reports a pass that means nothing. The brief gives these lines; the worker runs them from the worktree root, in the same command as each run (a shell variable does not survive from one command to the next):

```bash
export MAIN="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
export PYTHONPATH="$(for d in "$PWD"/libs/*/src; do printf '%s:' "$d"; done)$PWD"
export PY="$MAIN/.venv/bin/python"
"$PY" -c 'import transformer, app.shared.build; print(transformer.__file__, app.shared.build.__file__)'
```

Both printed paths must be inside the worktree. If not, the worker stops and reports; the report quotes the line.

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
Worktree step: <paste the four lines of "The worktree step">. Tests only through the runner: `"$PY" assets/scripts/run_capped.py [--heavy] -- "$PY" -m pytest <files>` (when `--heavy`, the lock and the limits: `rules_verification_testing.md` section 8). Heavy allowed for this worker: <yes / no> (the coordinator decides; `.claude/workflows/eve-test-env.md` section 1).
Answer in your report: what happens to <X> after this change? (for each place this change reaches)
Report: first block of at most 15 lines, then the full report; save it as tmpAI/reports/<task>_builder.md.
```

## T2. reviewer (diff review and test runs; sonnet/medium)
```
Review: branch <branch> against <base> (git diff <base>...<branch>).
Check the diff against the ledger (`.claude/knowledge/decision_ledger.md`): for each decision that governs it, complied / contradicted / not covered, with the decision text AND the code line.
Also check from the other side: the decisions that govern the files of the diff (through the doc: links in @deps).
Run: <the headless baseline command of rules_verification_testing.md section 8 | the ONE full browser run | named files>
Worktree step: <paste the four lines of "The worktree step">. Tests only through the runner: `"$PY" assets/scripts/run_capped.py [--heavy] -- "$PY" -m pytest <files>` (when `--heavy`, the lock and the limits: `rules_verification_testing.md` section 8). Heavy allowed for this worker: <yes / no> (the coordinator decides; `.claude/workflows/eve-test-env.md` section 1).
Say what each check you ran cannot see. Never "looks fine": exact output lines.
Report: verdict (merge / fix first) in the first block, then findings by severity; save as tmpAI/reports/<task>_review.md.
```

## T3. scout (read-only survey; haiku/low)
```
Question: <one question>.  Look in: <folders or files>.
List: <what to return: file:line, ledger numbers, counts>.
Mark each fact READ or RAN; say what you did not check. Do not propose; report facts.
Report: at most 40 lines; if more, save as tmpAI/reports/<topic>_scout.md and give the path.
```

## T4. scribe (records; haiku/low)
```
Edit exactly: <file>, <place>, <the exact change>. Records only: tasks.md, handoff, channel, ledger lines, progress note.
Before deleting a channel block or a task line, check it is recorded elsewhere (a ledger line that cites it, git, the handoff) and say where.
Report: the list of edits with file:line.
```

## T5. panel viewpoint (sonnet/medium; opus only when Eve says so)
```
Question: <the open choice, plainly>.  Options: <A, B, C>.
DECIDED / CONFIRM / OPEN (from the scout): <the three lists>
Answer as <scientist | architect | developer | user | statistician>: at most 250 words, table of pro, con, evidence per option; scratch checks only under tmpAI/panel/<topic>/.
```
