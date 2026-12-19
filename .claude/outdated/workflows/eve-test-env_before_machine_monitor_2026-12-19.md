Replaced 2026-12-19 by the rewrite of .claude/workflows/eve-test-env.md (coordinator steps first, the monitor, tightened memory limit); the old wording of sections 1, 4 and 5 follows. Archive, not a rule.

# eve-test-env: the limits of the test machine

Name chosen by Eve, 2026-11-29. This file says what the machine on which SPARMVET_VIZ is developed and tested can carry, and how the coordinator decides how many tasks run at once.

Her remark (2026-11-29, her own words, spelling kept): "we have limited read/write and ram - launching too much heavy checks simultaneously might produce those flakes".

## 1. The machine (measured 2026-11-29, 07:37, by a reviewer with read-only commands)

| Item | Measured | What it means |
|---|---|---|
| CPU | Intel i7-1355U laptop, 12 threads (10 cores) | About 3 threads were already busy with other work at rest. |
| Load at rest | 1-minute load 3.25 (vmstat 84-87 % idle) | Other work already takes about a quarter of the CPU. |
| RAM | 30 GiB; 16 GiB available at rest | Enough for one heavy run, not for many. |
| Swap | 8 GiB on zram (compressed RAM, not disk); 7.6 GiB used, 422 MiB free | Swap is nearly full while RAM is not. The real memory pressure is higher than `free` suggests. |
| Big resident programs at rest | VS Code about 3.5 GB in total; Brave about 10 processes of 0.3-0.6 GB each; each Claude session about 0.4 GB | About 6 GB is used before any test starts. |
| Disk | NVMe SSD, btrfs on LUKS with zstd compression; 582 GB free | Disk space is not the limit. Read and write load during a run is not yet measured. |
| Insync | Not running at the time of the survey. When it runs it watches the repository, `.venv` (1.1 GB), `tmpAI` (594 MB) and the worktrees (260 MB) | A sync during a heavy run can slow it down. |
| Worktrees | 7 exist: the main checkout, 3 under `.claude/worktrees`, 2 sibling folders, 1 retest folder of Eve's | Each worktree can hold its own `tmpAI` and test output. |

Not measured yet: write throughput, RAM used by one browser test, the load during a browser run. The link between load and the flakes is plausible but not proven.

## 2. Measured runs (`tmpAI/reports/dev-full-check_2026-11-28.md`)

- Headless suite with `-n 4`: 15484 passed in 12 min 13 s; load 3.4 before the run.
- Browser list, one process, qa: 2 h 01 min. 7 failures: 3 were flakes that passed when run alone, 4 were real defects (now fixed).
- The slowest single browser tests take 100-128 s.

## 3. Limits already written (not changed by this file)

- `.claude/rules/rules_verification_testing.md` section 8: headless `-n 3` at most (changed 2026-12-19, memory crash of 2026-12-18; every test run through `assets/scripts/run_capped.py`, heavy ones with `--heavy`), and only while the 1-minute load is below 10; browser tests one process at a time.
- `CLAUDE.md` section 2.1: at most 3 agents at once, 5 for read-only work; one Fable agent at a time (quota).
- A worktree has no `.venv` of its own: call the one of the main checkout by its path (for a worktree under `.claude/worktrees/<name>`: `../../../.venv/bin/python`) and set `PYTHONPATH=.`. A worker stops only its own scope, by its full name (`systemctl --user stop <the name the runner printed>.scope`), never by a pattern such as `run-capped-*`: that would stop the runs of other sessions.
- Ledger D-0285: pytest-xdist only for tests that can run in parallel; no duplicate full runs; targeted runs per change. The full run before a merge or a push is changed for the browser tests by D-0798 (section 6).

## 4. PROVISIONAL, proposed by the coordinator on 2026-11-29, waiting for Eve's confirmation

These are the rules the coordinator follows to decide how many tasks run at once. They are not yet decided. Until Eve confirms them, the coordinator follows the limits of section 3 and asks before it adds more.

1. **Three weights of task.**
   - Light: `scout`, `scribe`, a `panel-*` agent, a reviewer that only reads a diff.
   - Medium: a builder that runs its own tests and the linter.
   - Heavy: the full headless suite; the browser list or a big part of it; a running app (`shiny run`); a Quarto render.
2. **At most ONE heavy task at a time, on the whole machine (all sessions).** While a heavy task runs, at most one medium task runs beside it, and light tasks run as usual. Never a browser run beside the headless suite.
3. **Check before a heavy task starts.** The worker runs `cat /proc/loadavg` and `free -h`. It starts only when the 1-minute load is below 6 and at least 2 GiB of swap or 8 GiB of RAM is free. Otherwise it waits a few minutes and checks again, and it says so in its report. The `-n 3` of the headless suite stays.
4. **Note the load at a flake.** A browser failure that passes when run alone is noted with the load at the time it failed. Flakes from load can then be told apart from real defects.
5. **Clean up old processes.** Old app processes (`shiny run`) and old browser processes left by earlier runs are stopped after the run that started them. The coordinator asks Eve before it stops a process it did not start.
6. **Insync.** If Insync is syncing during a heavy run, the run may be slower. Pausing Insync is Eve's choice; no agent does it.

## 5. Open points for Eve

- Confirmed by Eve (D-0935): rules 1 to 6 of section 4, with load below 6 and 2 GiB of swap or 8 GiB of RAM free. The headless threshold "load below 10" of `rules_verification_testing.md` section 8 stays (tightening it to 6 was not chosen).

## 6. Browser tests before a merge and the full browser run (Eve, 2026-11-29, ledger `D-0798`)

- Before each merge: the full headless suite (about 12 min) and the browser files that `select_browser_tests.py` selects for the change plus the fixed smoke set. The full browser list (about 2 h) may run on `dev` at any time of day, with no day or night difference (D-1011); at the end of a build the full suite runs once on `dev`: all headless tests and the whole browser list (D-1011). A failure found in that run stops new merges until it is fixed. The aim is to find errors sooner without lowering the final quality.
- **[ADDED by an agent, not Eve's words]** Weights (section 4, rule 1): the full browser run (`build_browser_map.py`) is ONE heavy task for the whole machine, as is the full headless suite; a selected browser run before a merge is heavy too (one process, never beside another browser run). The check of section 4, rule 3 (load below 6) applies to each. The coverage recording adds CPU time to a browser run (measured on one file: `tmpAI/reports/test-selection_builder.md`); the full browser run is the only run that pays it, a pre-merge selected run does not record.
- **[ADDED by an agent, not Eve's words]** A browser file that fails in the full run and passes alone is noted with the load at the time (section 4, rule 4) before it is called a flake; the first full run is also the first map, and its failures are real findings until shown otherwise.
