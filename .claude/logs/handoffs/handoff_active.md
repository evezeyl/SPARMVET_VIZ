# Handoff: active state (last update 2026-12-26, records after merge 12)

## OPEN STATE 2026-12-26 (evening)

The LIVE state is the coordinator's note in `tmpAI/coordinator/` (main checkout): read it first.

- Merge 12 is in `dev` (0d25087a2); merge 11 came with it.
- Merge 13 (`task/merge-13`, with corrections on `task/merge-13-fixes`) is in its tests; the whole gate runs again on its final head. Then merge to `dev`, then the whole browser list on `dev`.
- Merge 14 (`task/merge-14`) is being collected.
- The records after merge 12 are on `task/records-1226`; the records of items 642 to 698 are already in merge 13 and merge 14.
- Waiting for Eve: questions 124.1 (the form of the decision records), 130 and 131 to 144 (`tmpAI/agent_channel.md`, `FOR_EVE/QUESTIONS.md`). The pattern search screen (`task/pattern-guess`) is held until 130.

## Earlier: open state 2026-12-25 (partly overtaken by the block above)

The LIVE state is the coordinator's note in `tmpAI/coordinator/` (main checkout): read it first.

- `dev` holds merges 1 to 10 (merge 10: 25f5116e8) and the records after it (dcbd950e4). Answers 483 to 641 are in the ledger (D-1900 to D-2055; 640 is not for this repository); what asks for work is in `.claude/tasks/tasks.md`, the two sections "Added 2026-12-25". `dev` may be pushed before the whole browser list is green; a release and `main` wait for it (641).
- No release is planned (576): the app is fixed as far as possible first.
- Next merge: `task/merge-11` (worktree `merge-11`; gate brief `tmpAI/briefs/gate_merge11.md`). Order: the branches below are reviewed, put into merge 11, the gate is run, then merge to `dev`, then the whole browser list.
- Branches for merge 11, with their worktrees under `.claude/worktrees/`: already in `task/merge-11`: ignored settings, size limits, the two guide buttons, slice 1 of the steps in words, plot settings 449 to 451. Not yet in it: `task/demo-data` (`demo-data`), `task/records-1225` (`records-1225`). Being built beside it: `task/right-panel` (`right-panel`), `task/silent-faults-b` (`silent-faults-b`).
- The corrected demo is merged only after Eve's yes (question 109) and its review.
- Waiting for Eve: coordinator questions 62 to 64, 68, 70, 72 to 74, 101 to 109 (question 108: the work goes on with choice A); check `FOR_EVE/QUESTIONS.md` and `tmpAI/agent_channel.md` for answers.
- Rule texts still saying the old thing: `CLAUDE.md` section 3 on replaced lines (item 626; hers to change), the files that send old wording to `.claude/outdated/` (586, D-2001: the folder is to be deleted).
- Docs texts of 503 are not written (task HELPER-TERMS-TEXTS-503).

Older blocks: `.claude/logs/handoffs/handoff_archive_2026-12-24.md`, then the files beside it.
