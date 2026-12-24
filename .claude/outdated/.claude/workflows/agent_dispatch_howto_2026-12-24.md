> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/agent_dispatch_howto.md`. Below is the old wording of the sections that changed; it is not a rule.

+# Agent dispatch: how to (short)

Rules: `CLAUDE.md` section 2.1. Agents: `.claude/agents/`. Guard: `.claude/hooks/coordinator_guard.py` (registered in `.claude/settings.json`). Eve, 2026-11-14.

## 1. Start a coordinator session (VS Code)

1. Choose **Fable** in the model drop-down.
2. Type `-coordinate` (a Fable session also does this by itself as its first action, CLAUDE.md 2.1).
   It creates `tmpAI/coordinator/<session id>`; from then on the hook refuses Edit/Write by that session (writes under `tmpAI/` stay allowed). Workers are not blocked.
3. Describe the work. The coordinator splits it, orders it, dispatches, reviews, merges, reports.
4. `-solo` removes the marker (the session may edit again). A Sonnet or Opus session needs nothing: work as usual.

Command line instead of VS Code: `claude --agent coordinator` (the agent file removes Edit and Write from the session).

## 6. Check that the guard works (once, after a restart)

1. Restart the Claude session (hooks load at start). Choose Fable, type `-coordinate`.
2. Ask it to edit any `.py` file itself: it must be refused with "Coordinator mode...". Ask for the same through a builder: it must work.
3. If the coordinator is refused but a worker is also refused, the hook cannot tell them apart: tell Claude, and remove the `hooks` block of `settings.json` until fixed.
4. Already verified on 2026-11-14 with `claude -p` in a throwaway project (fixed session id, marker present): a main-thread call has no `agent_id` and a subagent's call has one; the coordinator's `pytest`, Write outside `tmpAI/`, generic agent without model, and Fable worker were refused; its `echo`, a haiku agent and the named workers ran; a worker's own `pytest` was not blocked; `scout` ran on haiku and `builder` on sonnet; `CLAUDE_CODE_SUBAGENT_MODEL` set in `settings.json` made a generic agent run on the named model (control without it ran on the session model). What is not tested: the VS Code extension itself (the same hooks and settings are read, but only a live session proves it: steps 1-3 above).
5. Quick test without a session: `echo '{"session_id":"x","tool_name":"Edit","tool_input":{}}' | python3 .claude/hooks/coordinator_guard.py; echo $?` gives 0 (no marker).

## 7. Where it is not enforced

- `.claude/agents/*.md` fixes each worker's model and tools; the settings fix the default model and refuse `Agent(model:fable)`.
- The guard hook (only for a session in coordinator mode) refuses: Edit/Write outside `tmpAI/`; Bash commands that run test suites, audits, scripts, the app or renders (git stays allowed, because the coordinator merges); starting an agent that would run on Fable (any agent that is neither a named worker nor called with `model: haiku` or `sonnet`, a `fork`, or a named worker called with another model such as opus). It does not check a brief for decisions (Eve, 2026-11-29, `D-0791`).
- Not enforced by any tool: "do not read big files" and "do not do work in a Bash command the hook does not know". Those are rules: if the coordinator does it anyway, tell it to delegate.
- There is no `.claude/models` folder in Claude Code; the model is a line in each agent file.

- **Waiting for a process (owner's order, channel block M625; found 2026-11-23: nine loops, 14 to 19 hours old).** An agent that waits for a process never loops on `pgrep -f <pattern>`: the pattern is in the loop's own command line, so the loop matches itself and never ends. It waits on the process id it started (`wait <PID>`, or `while kill -0 <PID> 2>/dev/null; do sleep 10; done`), or runs the command in the foreground, or uses the harness's own background notification. Every waiting loop has an upper time limit (`timeout`). Before it reports, an agent checks that it leaves no process behind and says so in its report. The brief of every worker that runs something says this.

- **The controls before a merge, and the nightly run (Eve, 2026-11-29, ledger `D-0798`; it replaces the rule of 2026-11-28, channel block M741).** A builder runs only the tests of its brief plus the lint check, to save quota and credits. Before each merge to `dev` a `reviewer` runs, in the branch's checkout: (1) the full headless suite (through the runner with `--heavy`), and (2) the browser files that `assets/scripts/select_browser_tests.py --affected-by dev..HEAD` selects for the change plus its fixed smoke set (`rules_verification_testing.md` section 8 has the command, what the script selects and when it takes the whole list); the fixes the run calls for are made before the merge, not after. The coordinator decides, for each build, when this run happens: early when the next build depends on this one, otherwise at the end. The full browser list (about 2 hours) runs on `dev` once a night (`assets/scripts/build_browser_map.py`, which also refreshes the map the selection reads) and before the demo; it is one heavy task (`.claude/workflows/eve-test-env.md`), so the coordinator starts no other heavy task while it runs. A failure found at night stops new merges until it is fixed: the coordinator reads the night's result first, dispatches the fix, and merges nothing else before the fix is merged and the failing file passes again.

## 8. New session or compact? (written 2026-11-25 for Eve; a rule of thumb from practice, not measured)

In VS Code the model and effort of the session are the ones chosen in the drop-down. The `model` and `effort` in `.claude/agents/coordinator.md` apply only to `claude --agent coordinator` on the command line. Any model can coordinate: type `-coordinate` once at the start of a session (only a Fable session does it by itself). No worker is ever Fable.

| Situation | Choice | Why |
|---|---|---|
| Same goal, context less than about half full | keep going | nothing to gain |
| Same goal, context crowded, state files current (see below) | compact | the plan survives in the files |
| A phase ended (a batch of merges, a round of decisions) | new session | cheapest and cleanest restart |
| You want another model (Fable for detail, Opus for the overview) | new session | the model is per session |
| The coordinator repeats questions, forgets decisions or makes records errors | new session | the context is too long |
| One long research or design question | independent agent in its own session; its result goes in a file | the coordinator does not carry it |

Before ending or compacting, a scribe brings these up to date (the standing rules of CLAUDE.md section 2.1 and section 7 already require it):
1. `.claude/logs/handoffs/handoff_active.md`: the open state at the TOP, done items removed or archived the same day.
2. `.claude/tasks/tasks.md`: the status of the tasks.
3. `tmpAI/coordinator/progress_<date>.md`: one screen: done, running (worktree and branch), next.
4. `tmpAI/agent_channel.md`: your row of "Working on now" and the messages you handled.
5. Big picture: `.claude/design/studies/whole_picture_2026-11/WHOLE_PICTURE.md`.

A new session starts by reading, in this order: CLAUDE.md section 3.1 files, the top of the handoff, the progress note, the channel. Do not read the whole handoff: it is very large (316 KB on 2026-11-25), which makes a fresh session expensive; cleaning it is the owner's job (CLAUDE.md, trigger `-handoff`).
