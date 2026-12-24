> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/review_session.md`. Below is the old wording of the sections that changed; it is not a rule.

# The review session: instructions (read when Eve types `-review`, then read `tmpAI/start/REVIEW_START.md`)

Written 2026-11-28 from the review session of 2026-11-15 to 2026-11-28. These are working rules, not decisions of the ledger.

## Rules of the repository that bite
- Commits: Conventional Commits, with the attribution lines the session is given; stage by file name; never push.
- The coordinator may not edit files outside `tmpAI/`; builders work in worktrees; a merge needs a review; one full browser run per major merge.
- Quota: max 3 builders at once, Sonnet or Haiku for builders, no sub-agents inside builders, no Opus unless Eve asks, one lane when the quota is low.
- Records: one source of truth; old and deprecated go to `.claude/outdated/`; the limits page `.claude/design/current_limits.md` and the guardrails page are updated in the same change as the code.
- Her user place is hers: the app never writes in her own folders; `USER_DIRECTORY/` simulates it (git-ignored; agents may read it, never write it, and nothing from it goes into git without her yes; D-0882).

## Where things are
`FOR_EVE/INDEX.md` lists every file she reads. `tmpAI/coordinator/STATE_NOW.md` is the coordinator's state. The ledger is
`.claude/knowledge/decision_ledger.md`. The design pages are in `.claude/design/`. Her words, reformulated, are in the channel blocks.
For an exact wording from an old chat, grep the transcript (`~/.claude/projects/<project>/<session>.jsonl`); never read a transcript whole.
