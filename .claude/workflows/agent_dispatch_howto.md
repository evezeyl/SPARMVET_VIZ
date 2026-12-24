+# Agent dispatch: how to (short)

Rules: `CLAUDE.md` section 2.1. Agents: `.claude/agents/`. Guard: `.claude/hooks/coordinator_guard.py` (registered in `.claude/settings.json`). Eve, 2026-11-14.

## 1. Start a coordinator session (VS Code)

1. Choose **Fable** in the model drop-down.
2. Type `-coordinate` (a Fable session also does this by itself as its first action, CLAUDE.md 2.1).
   It creates `tmpAI/coordinator/<session id>`; from then on the hook refuses Edit/Write by that session (writes under `tmpAI/` stay allowed). Workers are not blocked.
3. Describe the work. The coordinator splits it, orders it, dispatches, reviews, merges, reports.
4. `-solo` removes the marker (the session may edit again). A Sonnet or Opus session needs nothing: work as usual.

Command line instead of VS Code: `claude --agent coordinator` (the agent file removes Edit and Write from the session).

## 2. The workers (`.claude/agents/`)

| Agent | Model | Default effort | Tools | Use |
|---|---|---|---|---|
| `coordinator` | fable | high | Agent, Read, Grep, Glob, Bash | only the lead session |
| `scout` | haiku | low | read-only | search, sweep, survey |
| `scribe` | haiku | low | read + edit | records: tasks.md, handoff, channel, notes |
| `builder` | sonnet | medium | all | code and tests, in a worktree |
| `builder-opus` | opus | high | all | only `opus` tags, one at a time |
| `reviewer` | sonnet | medium | read + Bash | diff review, test suites, audits (never edits) |
| `panel-scientist` | sonnet | medium | read + Bash (scratch only) | viewpoint: scientist and data scientist |
| `panel-architect` | sonnet | high | read + Bash (scratch only) | viewpoint: software architect, ADRs |
| `panel-developer` | sonnet | medium | read + Bash (scratch only) | viewpoint: developer, effort and order |
| `panel-user` | sonnet | medium | read-only | viewpoint: a user who is not a developer |
| `panel-statistician` | sonnet | medium | read + Bash (scratch only) | viewpoint: statistician, claims, assumptions, misuse |
| `panel-security` | sonnet | medium | read + Bash (scratch only) | viewpoint: security, what foreign files and the deployment can reach or run |

All agents follow `.claude/workflows/agent_principles.md` (verify, transparent and reproducible science, inform the user and do not choose for them, no half fixes or shims, tests that can fail, check what is decided). The viewpoints and the `reviewer` use the method of `.claude/workflows/design_review_personas.md`.

Machine limits, how many heavy tasks may run at once and the coordinator's steps to watch the machine (at the start of a session and after a compaction: read the page, run `assets/scripts/machine_monitor.py`, `--leftovers`, `--watch` through the Monitor tool; at each check-in: the status line): `.claude/workflows/eve-test-env.md` section 1. Every test command a worker runs goes through `assets/scripts/run_capped.py` (memory limit); a heavy suite (headless, the browser files of a merge, the full browser run) with `--heavy`, so that at most ONE worker runs a heavy suite at a time on the machine, over all sessions (memory crash of 2026-12-18). The coordinator still starts no second heavy task by itself; the lock is the safety net, not a reason to queue several.

Cline, an outside agent for small self-contained tasks (D-1601): template `.claude/workflows/cline_task_template.md`, prompts in `FOR_EVE/CLINE_TASKS.md`.

## 3. Which model and effort for which task

The coordinator reads the tag of the task (CLAUDE.md section 2) and picks the worker and passes `effort`:

| Tag | Worker | Effort passed |
|---|---|---|
| `haiku/low` | scout or scribe; for a mechanical code edit `builder` with `model: haiku` | low |
| `sonnet/low` | builder | low |
| `sonnet/medium` | builder | medium |
| `sonnet/high` | builder | high |
| `opus/high` | builder-opus | high |
| `opus/max` | builder-opus | max (ask Eve first) |

**Use the cheapest agent that can do the task** (you do not send the director to clean the floor): look-ups and records on haiku, code on sonnet, review and panels only when needed, opus only for an `opus` tag, never a Fable worker. Any other agent (for example `Explore`) may be used if the call names `model: haiku` or `model: sonnet`.

Effort levels: low, medium, high, xhigh, max (what exists depends on the model). Precedence, highest first: the effort the coordinator passes in the Agent call, then the `effort` in the agent file, then the session effort. The environment variable `CLAUDE_CODE_EFFORT_LEVEL`, if set, overrides all of them: leave it unset.
The model follows the same order: the model the coordinator passes, the `model` in the agent file, `CLAUDE_CODE_SUBAGENT_MODEL` (set to `sonnet` in `settings.json`, so an agent without a definition is never Fable), the main model.

A study, a panel or a search that the owner requests in order to answer a question that blocks a build is started first, before builds and records that do not need her answer; the worker is told it is the priority; the result is put before her as soon as it is ready (Eve, 2026-11-22, ledger `D-0476`; her words: "I want the agent to prioritize the search I request - when I need additional information to answer questions that are blocking the build"; the "started first" wording is the review session's reading).

## 4. Changing model or effort in the middle of a task

A worker stops (budget, wrong tag, a harder part found). The coordinator:
1. reads the worker's `tmpAI/progress.md` in its worktree (done, next, findings);
2. starts a **new** worker of the right agent and effort in the **same worktree**, with a new brief: what is done, what is next, the instructions for the new part;
3. never has two workers on one worktree at once.

## 5. The decision panel (open choices only)

Use it when a choice has two or more valid approaches, not for routine work.
1. A `scout` first collects what is already decided (ADRs, design files, `tasks.md`). The coordinator writes a brief (no length limit; Eve, 2026-11-16, `D-0154`: "try to stay concise but do not sacrify to clarity"): the question, the options, the files to read, the facts tagged DECIDED / CONFIRM / OPEN.
2. It starts at most 3 viewpoints **at once**, one round. Choose by the question:
   - affects results or data: `panel-scientist` + `panel-architect` (+ `panel-developer` if the build is big);
   - affects what the user sees or decides: `panel-user` + `panel-scientist` + `panel-architect`;
   - a statistics claim or a text that explains a method or a figure: `panel-statistician` + `panel-scientist`;
   - a recipe, zip, data file or deployment from somebody else, a guardrail of safety, a dependency: `panel-security` + `panel-architect`;
   - small technical choice: `panel-architect` (it also covers the developer) + `panel-scientist`.
   Each answers in at most 250 words.
3. The coordinator puts them in one tab-delimited table (option, viewpoint, pro, con, evidence class), adds its recommendation, and **stops**. Eve decides. No agent decides.
Flag first, even if all viewpoints like the option: anything that changes a result silently, hides a step from the user, or reconsiders a decision (ADR) already taken.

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

## 8. Briefs do not quote decisions (Eve, 2026-11-29, `D-0791`)

**[ADDED by an agent, not Eve's words]** The section "The Decisions block of a brief" is removed. A brief names the task, the files and the governing rule files; the agent reads `.claude/workflows/decision_compliance.md`, checks `.claude/knowledge/decision_ledger.md` for what is decided about its task and follows it. Where no decision exists and one is needed, that is an open point for Eve (`D-0165`). The reviewer checks the diff against the ledger. Old text: `.claude/outdated/.claude/workflows/agent_dispatch_howto_2026-11-29.md`.

## 8b. The second-model check of the documents that decide (Eve, 2026-12-23, item 330; D-1572)

Purpose: a document that replaces decisions or rules is what everybody works from afterwards, so a sentence in it that is wrong or that nobody decided becomes the rule without Eve seeing it. Which documents: the decision records and build rules (the ADR log, the rule files, the design pages and the ledger), not the user documentation. Rule: before Eve sees such a document, an agent on a different model than the writer checks every sentence against the code and the decision ledger, and adds a list of what it could not confirm. Eve gets the document together with that list.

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

### Panel viewpoints on Opus, and measuring (Eve, 2026-11-25)
- The `panel-*` agents run on Sonnet by default and have web search. A call may name `model: opus` for them (the guard allows it for these four only); Opus is an explicit choice of Eve, so when a brief does not name the model, the coordinator asks. Never Fable.
- Research without a coordinator: type `-researcher <persona>` (CLAUDE.md section 4.3) in a session on the model you want.
- Per coordinated week, a scribe adds one line to the handoff: coordinator model, quota percentage at start and end, work done, mistakes the checks caught.
