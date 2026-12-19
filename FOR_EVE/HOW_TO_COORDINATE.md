# How to run a coordinator session (for you, short)

Written 2026-11-28. The full rules for the agents are in [agent_dispatch_howto.md](../.claude/workflows/agent_dispatch_howto.md); this page is only what YOU do. Words you type: [CHEATSHEET.md](CHEATSHEET.md).

## Start
1. New session. Choose the model in the drop-down (see the rule of thumb below) and the effort.
2. Type `-coordinate` (a Fable session does it by itself). This turns on the guard: the coordinator cannot edit files, only workers can.
3. Say: "read `tmpAI/coordinator/STATE_NOW.md` and continue" (a new session starts from files, not from chat).
   The coordinator also reads `.claude/workflows/eve-test-env.md` (how it watches the machine so that memory does not run out: one heavy task at a time, a status line, a monitor).
4. Workers always run on their own model, set in `.claude/agents/`: scout and scribe Haiku, builder, reviewer and panels Sonnet, `builder-opus` Opus (only when a task is tagged `opus`). The coordinator's model and effort do not change them.

## Which model coordinates (rule of thumb; PROVISIONAL, not measured)
| Situation | Coordinator |
|---|---|
| Decided tasks, clear briefs, merges, records, running a known sequence | **Opus**. Start at effort high for the first batch; try medium when it makes no mistakes |
| Open choices that need a panel and a synthesis; records that contradict each other; a bug across many files that was missed twice; ambiguous requirements | **Fable** (new session, one phase) |
| The coordinator repeats questions, forgets decisions, or its chat is very long | **New session**, same model or the other one |

The model is per session: switch only at the end of a phase (a batch of merges, a round of decisions), never in the middle of a batch. Before the demo: one Fable pass over HOME and the audit flow (cross-file regressions), not several.

## Where things are
- Briefs for the agents: [brief_templates.md](../.claude/workflows/brief_templates.md) (the coordinator fills in the blanks).
- Full reports of workers: `tmpAI/reports/` (the coordinator reads the first block of each).
- Order of work for the demo: [DEMO_SEQUENCE.md](DEMO_SEQUENCE.md).
- Before you close: type `-handoff`.
