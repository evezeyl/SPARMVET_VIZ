# Handoff: active state (last update 2026-12-31, merge 26 joined, not yet tested before a merge)

## OPEN STATE 2026-12-30 (HOLD lifted in the evening of 2026-12-30)

The hold of the morning is lifted: Eve asked to resume and to go on with work that needs no answer; she reviews the questions later. Work had stopped for an operating-system upgrade and a backup; the upgrade is done. A new coordinator reads `tmpAI/coordinator/progress_2026-12-30.md` first, then `tmpAI/coordinator/HANDOFF_2026-12-30.md` (main checkout, not in git), then this block, then the last blocks of `tmpAI/agent_channel.md`.

- **`dev`** = merge 24 (bb6fe03a3), pushed 2026-12-30 22:17. Tests on merge 24: without a browser 34404 passed, 0 failed; 21 browser runs over 20 files passed.
- **The "Continue" fault** (after choosing another template, a very quick click on "Continue" does nothing): the correction is in dev. It is not proven that it was the cause of the failure of `test_view_after_recipe_change_browser`, which has passed since. `test_session_card_click_browser`: the test was weak, the app was right (D-1339); the test is corrected.
- **Whole browser list on merge 24: running** (worktree `.claude/worktrees/nightly`, brief `tmpAI/briefs/browser_list_24.md`, lines `l24_` in `tmpAI/reports/browser_progress.log`). A failure stops new merges until it is corrected (608).
- **Merge 25, being tested** (not yet in `dev`; worktree `.claude/worktrees/merge-25`, branch task/merge-25). It holds these parts: stale-docs, audit-scripts, quantile-warning, read-delim-lab, copied-notice, app-resources, list24-f1, list24-f2, list24-f3, lost-work-tests, user-docs-26, figure-style-file, rows-not-drawn.
  - Held, not in it: `task/read-delim` 91245ff7e (question 195).
- **Merge 26, joined, not in `dev`** (worktree `.claude/worktrees/merge-26`, branch task/merge-26 from dcf1d3a93). Parts: undo-speed (TL-UNDO-EARLY-SPEED, partly), theme-doc (page "How to add a theme"), select-page-files (SELECT-PAGE-FILES-522; not proven, proof with the next whole browser list, question 206), false-figure-examples (page on figures after a removal; the guides wait for questions 207 and 209). `task/golden-25` (one corrected comparison row) comes later.
- **Not merged, and why:** `task/adjust-text-455` waits for answers 171.1 and 171.2; other held work is listed on the coordinator's page; `task/pattern-guess`, `task/exploration-audit-doc`, `task/release-anthropic-zip` and `task/step-texts-2-s3-wip` are older work to compare with `dev` first. The other old local branches came into `dev` in rewritten form and are never merged.
- **Open questions for Eve:** 124.1, 130 to 155 and 157 to 189 (`FOR_EVE/QUESTIONS.md` and the channel). Whether each older one is still valid has not been checked. 183 (ids at a joint upload) and 188 (faulty files accepted without a word) matter for the numbers. 190 to 196 are in the channel too (posted 2026-12-30). Next free number: 197.
- **Secret scan (gitleaks):** all findings were false alarms. Three points are hers: the mail password of the scan, the ignore list of this repository (four findings), one sentence of the scan's README.
- **After the upgrade:** done, all tools work (Fedora 44). `.claude/rules/rules_toolchain.md` still says Fedora 43 and R 4.5: outdated, not yet changed. Timers and agents of the old session are gone.
- **Never pushed** (701): `task/formula-columns`, `task/merge-24` and `refs/backup/*`.
- To tell Eve: an audit step "this plot only" that an existing session set aside without cause comes back at the next metadata update.
- No branch made before 13:25 on 2026-12-27 is merged into `dev` without the rewrite script `tmpAI/scripts_kept/example_names_rewrite/replace.sh`.

## Still standing from 2026-12-25

- No release is planned (576): the app is fixed as far as possible first. A release and `main` wait for a green browser list (641).
- Rule texts still saying the old thing: `CLAUDE.md` section 3 on replaced lines (item 626; hers to change).
- Docs texts of 503 are not written (task HELPER-TERMS-TEXTS-503).

Older blocks: `.claude/logs/handoffs/handoff_archive_2026-12-24.md`, then the files beside it.
