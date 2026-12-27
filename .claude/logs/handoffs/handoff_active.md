# Handoff: active state (last update 2026-12-27, records after merge 15)

## OPEN STATE 2026-12-27 (afternoon)

The LIVE state is the coordinator's note in `tmpAI/coordinator/` (main checkout): read it first.

- Merge 15 is in `dev`, pushed (f8b7c31a2). Gate: `tmpAI/reports/merge15_gate.md`: 9 headless failures on d012a78a0, all in tests, corrected; no second full run on the last head.
- Due: the whole browser list on `dev` (BROWSER-LIST-AFTER-MERGE-15).
- Merge 16 (`task/merge-16`, 19be17e7f before the rewrite) holds: removal button, na_rm words, browser demo numbers, session choice, long titles, import check (698), second batch of small tasks, shipped figure texts, removal of the double reference files (588). Still to join: `task/early16-fixes`, `task/export-guard-proof`, `task/map-mark-room`.
- Before the gate of merge 16 its unpublished commits are rewritten once with `tmpAI/scripts_kept/example_names_rewrite/replace.sh`. No branch made before 13:25 on 2026-12-27 is merged into `dev` without that.
- Records after merge 15: `task/records-merge-15`.
- Waiting for Eve: questions 124.1, 130 to 155, 157, 158 (with 158.5), 159. The pattern search screen (`task/pattern-guess`) is held until 130. The clean-up of the decision records is on hold (661).

## Still standing from 2026-12-25

- No release is planned (576): the app is fixed as far as possible first. A release and `main` wait for a green browser list (641).
- Rule texts still saying the old thing: `CLAUDE.md` section 3 on replaced lines (item 626; hers to change).
- Docs texts of 503 are not written (task HELPER-TERMS-TEXTS-503).

Older blocks: `.claude/logs/handoffs/handoff_archive_2026-12-24.md`, then the files beside it.
