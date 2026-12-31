# Handoff: active state (last update 2026-12-31, merges 25 and 26 in dev and pushed; whole browser list running; merge 27 joined, not tested in full)

## OPEN STATE 2026-12-31 (HOLD lifted in the evening of 2026-12-30)

Work stopped on 2026-12-31 in the morning because the weekly limit was almost used; no hold: the next coordinator goes on with work that needs no answer, Eve reviews the questions later. A new coordinator reads `tmpAI/coordinator/HANDOFF_2026-12-31.md` first (main checkout, not in git; it names the next steps in order), then the end of `tmpAI/coordinator/progress_2026-12-30.md`, then this block, then the last blocks of `tmpAI/agent_channel.md`. The whole browser list goes on without an agent (`tmpAI/list26/run.log`). In work, not in `dev`: merge 27 (`task/merge-27`, joined) and merge 28 (`task/epoch-anchor`, `task/table-reads`).

- **`dev`** = merge 26 (a3b8017cd), pushed to origin 2026-12-31. Tests on merge 26: without a browser 35101 passed; 16 browser files passed; the one failure (the documentation test's copy) corrected and repeated: passed.
- **Done:** merge 25 (9a8fc6bb3) is in dev and pushed.
- **Done:** merge 26 is in dev: undo-speed, theme-doc (`docs/reference/add_a_theme.qmd`), select-page-files, false-figure-examples (`docs/user_guide/figures_after_a_removal.qmd`), the correction of the documentation test (`app/tests/test_no_outside_requests.py`). Still open: the proof of select-page-files (question 206), the guides (questions 207 and 209), `task/golden-25` (one corrected comparison row, later).
- **Running: the whole browser list on a3b8017cd**, with the coverage map (worktree `.claude/worktrees/nightly`, brief `tmpAI/briefs/list26_map.md`, output `tmpAI/list26/`, estimate 15 to 20 h). Until it is green on one state: no release and no push to `main` (641); a failure stops new merges until it is corrected (608).
- **Merge 27, in work:** `task/limits-said` 5460fda51 (ready), `task/audit-words` 940b9d960 (reviewed, tests being added), `task/ids-named` d640b7081 (advice being corrected). Then: join by `tmpAI/briefs/join_27.md`, full tests, secrets check, merge.
- **Held:** `task/read-delim` 91245ff7e (waits for the answer to question 195).
- **The "Continue" fault** (after choosing another template, a very quick click on "Continue" does nothing): the correction is in dev. It is not proven that it was the cause of the failure of `test_view_after_recipe_change_browser`, which has passed since. `test_session_card_click_browser`: the test was weak, the app was right (D-1339); the test is corrected.
- **Not merged, and why:** `task/adjust-text-455` waits for answers 171.1 and 171.2; other held work is listed on the coordinator's page; `task/pattern-guess`, `task/exploration-audit-doc`, `task/release-anthropic-zip` and `task/step-texts-2-s3-wip` are older work to compare with `dev` first. The other old local branches came into `dev` in rewritten form and are never merged.
- **Open questions for Eve:** 124.1, 130 to 155 and 157 to 189 (`FOR_EVE/QUESTIONS.md` and the channel). Whether each older one is still valid has not been checked. 183 (ids at a joint upload) and 188 (faulty files accepted without a word) matter for the numbers. 190 to 215 are in `tmpAI/agent_channel.md`; nothing of them is built. First to read: 207, 209, 191, 212.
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
