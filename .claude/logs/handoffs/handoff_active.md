# Handoff: active state (last update 2026-12-30, all work stopped)

## OPEN STATE 2026-12-30 (HOLD: start nothing until Eve says so)

Eve stopped all work on 2026-12-30 for an upgrade of the operating system and a backup. A new coordinator reads `tmpAI/coordinator/HANDOFF_2026-12-30.md` first (main checkout, not in git: complete list, rules easy to miss, private pointers), then this block, then the last blocks of `tmpAI/agent_channel.md`.

- **`dev`** = merge 23 (7742333f4) plus this handoff, pushed. Merges 16 to 23 are in it. Tests on merge 23: without a browser 34354 passed, 0 failed.
- **Known fault in `dev` since merge 23, now and then:** after choosing another template, a very quick click on "Continue" does nothing and the template does not open; a second click opens it. The correction is on `task/switch-staged-filter` (fcf44dc77) and in merge 24.
- **Whole browser list on merge 23: stopped, not complete.** 144 of 184 files ran: 138 passed, 6 failed. Four causes are known and corrected in merge 24 (`test_column_notes_browser`, `test_filter_form_survives_rerender`, `test_filters_cleared_on_recipe_change`, `test_shiny_filter_range_and_empty`). Two are not explained: `test_view_after_recipe_change_browser` (passes alone; not shown to be the "Continue" fault) and `test_session_card_click_browser` (not judged).
- **Merge 24** is on branch `task/merge-24` (61b183f36), NOT merged. It holds: the column explanation that follows its name at a scroll; initials filled before the button works; tests that never ran now run; column names offered in a formula box (D-1790); the "Continue" correction. Left to do, in this order:
  1. rewrite the commits of the formula work: one old example name is still in 9c945cf48 and in two test files, so neither `task/formula-columns` nor `task/merge-24` may be pushed or merged as they are (item 701);
  2. review of the "Continue" correction (not done; brief `tmpAI/briefs/review_switch_staged_filter.md`), and the rest of its browser files;
  3. regenerate the dependency index and give `test_filter_form_signals.py` its `@deps` block (not checked after the last join);
  4. judge the two unexplained browser failures;
  5. tests before a merge (`tmpAI/briefs/gate_merge24.md`), records, secrets check, merge, push;
  6. the whole browser list again on that one state.
- **Not merged, and why:** `task/adjust-text-455` waits for answers 171.1 and 171.2; other held work is listed on the coordinator's page; `task/pattern-guess`, `task/exploration-audit-doc`, `task/release-anthropic-zip` and `task/step-texts-2-s3-wip` are older work to compare with `dev` first. The other old local branches came into `dev` in rewritten form and are never merged.
- **Open questions for Eve:** 124.1, 130 to 155 and 157 to 189 (`FOR_EVE/QUESTIONS.md` and the channel). Whether each older one is still valid has not been checked. 183 (ids at a joint upload) and 188 (faulty files accepted without a word) matter for the numbers. Next free number: 190.
- **Secret scan (gitleaks):** all findings were false alarms. Three points are hers: the mail password of the scan, the ignore list of this repository (four findings), one sentence of the scan's README.
- **After the upgrade, before any work:** check that `./.venv/bin/python` starts (it uses the Python of Homebrew under `/home/linuxbrew`), that the test browser starts, and `quarto`, `podman`, `gh`, `uv`; if not, set up again as `.claude/rules/rules_toolchain.md` says. Timers and agents of the old session are gone. `/tmp` is empty after a restart: nothing there is needed.
- To tell Eve: an audit step "this plot only" that an existing session set aside without cause comes back at the next metadata update.
- No branch made before 13:25 on 2026-12-27 is merged into `dev` without the rewrite script `tmpAI/scripts_kept/example_names_rewrite/replace.sh`.

## Still standing from 2026-12-25

- No release is planned (576): the app is fixed as far as possible first. A release and `main` wait for a green browser list (641).
- Rule texts still saying the old thing: `CLAUDE.md` section 3 on replaced lines (item 626; hers to change).
- Docs texts of 503 are not written (task HELPER-TERMS-TEXTS-503).

Older blocks: `.claude/logs/handoffs/handoff_archive_2026-12-24.md`, then the files beside it.
