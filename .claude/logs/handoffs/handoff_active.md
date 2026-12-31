# Handoff: active state (last update 2026-12-31 evening, merge 27 in its last gate; merge 28 being collected)

## OPEN STATE 2026-12-31

A new coordinator reads `tmpAI/coordinator/HANDOFF_2026-12-31.md` first (main checkout, not in git), then the end of `tmpAI/coordinator/progress_2026-12-31.md`, then this block, then the last blocks of `tmpAI/agent_channel.md`.

- **`origin/dev`** = merge 26 (a3b8017cd). Local `dev` has later commits of records only.
- **Merge 27** (`task/merge-27`, 76614a340; `dev` is inside): gate without a browser 35239 passed, 4 failed; the four are corrected on `task/gate27-fix` (1466f3f6a, 631 passed). The browser part of the gate is running. Then: merge `task/gate27-fix` into `task/merge-27`, secrets check of the new commits, merge into `dev`, push. It also holds the correction of the app fault of list 26 (318d9ba21, choosing the empty recipe).
- **Running: the whole browser list on a3b8017cd** (worktree `.claude/worktrees/nightly`, never touch it; output `tmpAI/list26/`). Some red files at high load are to be repeated alone (task LOAD-SENSITIVE-BROWSER-TESTS). Until it is green on one state: no release and no push to `main` (641).
- **Ready for merge 28** (the list, the order and the small points: `tmpAI/briefs/join_28.md`): `task/figure-messages`, `task/guide-figshare`, `task/guide-demo`, `task/upload-checks`, `task/export-colour-legend`; `task/bp-sessions` (second look: merge; small rests with its builder; before the push, a NOT_SECRETS entry for two invented test values).
- **Waits for Eve before merge 28 takes it:** `task/gallery-true` (her yes on the four pictures, D-0401); `task/adjust-text-2` (her yes on the picture of `scatter_labelled` and on installing `adjustText==1.4.0` in the shared `.venv`; its review was running).
- **In work:** audit panel (732 and 733: she sees a picture first), `testlab-step5` (then the brief testlab_settings, item 746), a study of very large whole numbers (706), the rebuild of recipes through the BLUEPRINT screen. After them: brief save_fails (item 745, after audit-panel), OWN-DATA-OWN-TABLES (from `task/upload-checks`, worktree `own-data`).
- **Questions for Eve:** 239 (an answer of the helper may repeat values of rows and is sent again; before the saved talk is merged, if possible). The others are in `tmpAI/agent_channel.md` and `FOR_EVE/QUESTIONS.md` (answered up to item 746); which older ones are still open has not been checked.
- **Private corrections** wait for the release, see the coordinator's own note.
- **Held:** `task/read-delim` 91245ff7e (question 195). `task/pattern-guess`, `task/exploration-audit-doc`, `task/release-anthropic-zip` and `task/step-texts-2-s3-wip` are older work to compare with `dev` first.
- **Secret scan (gitleaks):** all findings were false alarms. Three points are hers: the mail password of the scan, the ignore list of this repository (four findings), one sentence of the scan's README.
- `.claude/rules/rules_toolchain.md` still says Fedora 43 and R 4.5: outdated, not yet changed. Further outdated rule texts, for one scribe round: `rules_app_structure.md` section 3 (`anchor_path`, `tier1_anchor`), section 2 (`app/assets`), and the matching lines of ADR-045.
- **Never pushed** (701): `task/formula-columns`, `task/merge-24` and `refs/backup/*`.
- To tell Eve: an audit step "this plot only" that an existing session set aside without cause comes back at the next metadata update.
- No branch made before 13:25 on 2026-12-27 is merged into `dev` without the rewrite script `tmpAI/scripts_kept/example_names_rewrite/replace.sh`.

## Still standing from 2026-12-25

- No release is planned (576): the app is fixed as far as possible first. A release and `main` wait for a green browser list (641).
- Rule texts still saying the old thing: `CLAUDE.md` section 3 on replaced lines (item 626; hers to change).
- Docs texts of 503 are not written (task HELPER-TERMS-TEXTS-503).

Older blocks: `.claude/logs/handoffs/handoff_archive_2026-12-24.md`, then the files beside it.
