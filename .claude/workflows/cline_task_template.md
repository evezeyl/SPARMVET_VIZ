# Template: a task for Cline (an outside agent that does independent, bounded work)

Why this file (D-1601, 2026-12-19: small tasks are reserved for Cline; ready prompts are in `FOR_EVE/CLINE_TASKS.md`): Cline works on Eve's API credits, not on the Claude quota. It cannot start our agents and the guard hook does not apply to it. Its rules are in `.clinerules` (repository root). Every Cline task is a prompt that follows this template, pasted into a NEW chat (each message re-sends the whole chat, so a long chat costs more). Improve this template when a task shows a gap; keep it short.

How to use: copy the block below, fill the angle brackets, delete what does not apply, paste into a new Cline chat. Model: Sonnet, low or medium effort (Haiku for purely mechanical tasks). Eve sends a new task only when the previous handoff is read; she stops by not sending one.

What fits Cline: bounded, independent, test-only or behaviour-neutral work with a clear check (ruff, tests, a mutation check). What does not: coordination, decisions, design, anything with an open choice, edits of `CLAUDE.md`, `.claude/hooks/`, `.claude/agents/`, `pyproject.toml`, or the files of a branch another session is working on.

What comes back: a branch in its own worktree and a `tmpAI/cline/HANDOFF_<task>.md`. The coordinator reads the handoff, has a `reviewer` run the full headless suite, and merges to `dev`, one branch at a time, in the order the handoff names. Delete the handoff and the prompt after the merge (git history and `test_quality_register.md` keep the facts).

---- copy from here ----
<CHAT TITLE: a short unique name for this task. This first line is what Cline shows in its chat list, so it must differ from every other task.>

Role: builder (read .claude/agents/builder.md first). Follow .clinerules: read CLAUDE.md and the files it lists before any work.
Model/effort: Sonnet, medium. Start this in a NEW chat.

Task: <one paragraph: what, why, what is NOT part of it>. Eve decided (<date>): <the decision that makes this work wanted>.

Setup (own worktree, built on <base branch>; from the main checkout):
  git worktree add .claude/worktrees/cline-<name> -b task/cline-<name> <base branch>
  cd .claude/worktrees/cline-<name>   # work only here
  mkdir -p tmpAI && cat > tmpAI/env.sh   # three lines: MAIN=$(git rev-parse --path-format=absolute --git-common-dir | xargs dirname) ; export PYTHONPATH="$(for d in "$PWD"/libs/*/src; do printf '%s:' "$d"; done)$PWD" ; PY="$MAIN/.venv/bin/python"
  Before every command: source tmpAI/env.sh (the worktree's own libraries must win over the editable install of the main checkout; check with module.__file__).
Never push, never merge, never touch dev or main. Do not edit pyproject.toml, ruff.toml, <other files outside the task>.

Method: <numbered steps: list the sites with a command; per site decide FIX / FALSE POSITIVE / UNSURE; never invent what code or a test "should" do; verify by running; a check that cannot fail is not a check (break once, see it fail, restore)>.
Checks: every test through `"$PY" assets/scripts/run_capped.py --memory-max 3G --memory-swap-max 512M -- "$PY" -m pytest <files> -q` (never --heavy; the computer has limited memory); `"$MAIN/.venv/bin/ruff" check libs app` (0 findings); do not run the full suite or the browser tests (the reviewer does).

Commits by file name, Conventional Commits, each with the line:
  Co-Authored-By: Cline <noreply@cline.bot>
Do not edit `.claude/knowledge/test_quality_register.md` or `tasks.md` (as `.clinerules` says): put the notes for them in the handoff.

HANDOFF (mandatory): write /home/evezeyl/Documents/Insync/gdrive/OBSWORK/20_GITS/SPARMVET_VIZ/tmpAI/cline/HANDOFF_<task>.md with: (1) branch, worktree, base, commit hashes with subjects; (2) merge order and which files overlap with other Cline branches; (3) per file what changed, one line; (4) commands run with results, what you did NOT check; (5) the exact commands for the reviewer (full headless suite from rules_verification_testing.md section 8, and ruff) and what to look at; (6) UNSURE list; (7) open questions for Eve, one line each. Your last chat message is the same in short form. Do not guess; verify by reading or running and say which.
---- to here ----
