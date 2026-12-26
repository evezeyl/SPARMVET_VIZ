# eve-test-env: how to watch the machine, and what it can carry

Name chosen by Eve, 2026-11-29. One page, the source for the limits of the test machine and for how the coordinator watches it. Other files only point here.

## 1. Coordinator: how to watch the machine (steps)

The tool is `assets/scripts/machine_monitor.py` (read-only: it never stops anything). In a worktree call the `.venv` of the main checkout (`../../../.venv/bin/python`, with `PYTHONPATH=.`); a worktree has none of its own.

1. **At the start of a session and after a compaction:** read this page. Run `./.venv/bin/python assets/scripts/machine_monitor.py` once from Bash (the guard hook lets exactly this script pass, as the first argument of python, Eve 2026-12-19; `PYTHONPATH=.` in front is fine; one status line; exit code 0 OK, 1 WARN, 2 STOP). Run it with `--leftovers` (old test apps, quarto and headless browsers of this repository, listed only). Start `--watch` with the Monitor tool: it prints a line only when the level changes, and it ends after 30 minutes (`--max-minutes`), so start it again at each check-in. Start the 30-minute timer (section 8).
2. **Before you dispatch:** is the task heavy (section 3)? ONE heavy task on the whole machine, over all sessions, started with `run_capped.py --heavy`. Count heavy tasks, not agents: three builders that each run a suite are three heavy tasks. Write in each brief which worker may run heavy; the others run light or medium tasks only. Every test command goes through `run_capped.py` (`brief_templates.md`).
3. **At WARN: start nothing new** and wait. **At STOP:** stop the newest heavy run of THIS session first (its own scope, by its full name: `systemctl --user stop <name the runner printed>.scope`; never a pattern such as `run-capped-*`), then tell Eve. A running test scope of another session is never stopped. For any other leftover process, worktree or scratch folder of this repository, whoever started it, follow the rule of step 4.
4. **At each 30-minute check-in:** the status line, the watchdog value in it (section 5), `--leftovers`, `df -h /tmp`, worktrees and scratch folders no longer needed. **The rule for leftovers** (refined by Eve 2026-12-19; its aim is to lose nothing that is still needed after a crash or in a new coordinator session): when the work it belongs to is finished AND merged (the branch is in `dev`; the folder is gone or has no uncommitted file), stop or remove it without asking and say so in one line. When it is not merged, has uncommitted files, belongs to a live session or to another project, or is unclear: keep it and ask Eve. `--leftovers` does not show whether the branch is merged (a deleted folder gives no branch name; matching names would be a guess), so check with `git branch --merged dev`.
   - Usage, when the history has grown long: `./.venv/bin/python assets/scripts/session_usage.py` (it reads the session files and prints counts only; its last line says whether this is a good moment for a new coordinator session, a PROVISIONAL rule). The guard hook does not let a coordinator run it: a worker runs it, or Eve.
5. **At the end:** leftovers of finished and merged work ended, those worktrees removed (the rule of step 4), the timer off.
6. **Overnight and after a usage limit (ledger D-1611):** the timer stays on as long as work is left, also overnight. It survives a usage limit: at the end of the limit its next firing restarts the work. Its prompt says so first: continue every unfinished worker by its id (a new agent in the same worktree if that fails) and restart the test run that was cut off; so the progress note holds the id and the worktree of every running worker. The setting `autoContinueAtUsageLimit` of Claude Code is not relied on: its documentation says it does not start by itself in a session with Remote Control (https://code.claude.com/docs/en/interactive-mode.md). The editor must stay open and the computer awake.

The status line reads: level, available memory, swap free, /tmp, load, pytest, shiny and headless-browser counts, who holds the heavy lock, and the highest MEM of the watchdog of Eve in the last 30 minutes. A value that cannot be read says `unknown`; it is not counted.

## 2. The limits

| Limit | Value | Status |
|---|---|---|
| Heavy tasks at once, whole machine | 1; beside it at most one medium task and any light ones; never a browser run beside the headless suite | confirmed, D-0935 |
| Before a heavy task starts | 1-minute load below 6 | confirmed, D-0935 |
| Memory before a heavy task starts | available memory at least the memory limit of the run plus 3 GB (default 8 GB + 3 GB = 11 GB); `run_capped.py` refuses otherwise | confirmed, Eve 2026-12-19 (D-1526): replaces "2 GiB of swap OR 8 GiB of RAM free" |
| Swap | does not count as free memory, and swap in use alone raises no alarm: it is compressed RAM (zram; on 2026-12-18 5.4 GB of swap data took 2.2 GB of RAM) | confirmed, Eve 2026-12-19 (D-1526) |
| Level WARN (`machine_monitor.py`) | available memory below 8 GB; /tmp above 50 %; load 14 or more in both the 1-minute and the 5-minute value (a processor peak alone is no alarm; swap alone is no alarm, it is zram) | confirmed, Eve 2026-12-19 (the /tmp 50 % is D-1249; D-1526) |
| Level STOP | available memory below 6 GB (D-0287); /tmp above 75 % | confirmed, Eve 2026-12-19 (6 GB is D-0287; D-1526) |
| Headless suite | `-n 3` at most (before 2026-12-19: `-n 4`; PROVISIONAL, Eve has not been asked), load below 10; browser tests one process at a time | `rules_verification_testing.md` section 8 |
| Agents at once | no fixed number: the coordinator adjusts it to the load and the free memory. Problem: a fixed number is too low on a quiet machine and too high on a busy one, and a crash stops every session. It protects the computer and the work in progress. Stays: one heavy run at a time, the memory limit of each run, one opus worker at a time, never a Fable worker, each writer in its own worktree on files nobody else edits | D-2099 (`CLAUDE.md` section 2.1 still states numbers until Eve says yes to new words) |
| Cleaning | a leftover process, worktree or scratch folder of this repository is stopped or removed without asking when its work is finished AND merged into `dev` (no uncommitted file), with one line to say so; otherwise kept and Eve is asked; a running test scope of another session is never stopped; pausing Insync is Eve's choice. The results of big test runs (time and tokens spent) are not deleted before they are used; small things that are easily redone are not asked about (D-1534) | confirmed D-0935, refined by D-1528 (Eve 2026-12-19; the coordinator's guard hook lets one read-only script pass, D-1527) |
| A browser flake | noted with the load at the time before it is called a flake | confirmed, D-0935 |

All numbers of the monitor are PROVISIONAL in the sense that Eve may change them; they live in ONE place, `THRESHOLDS` of the script. Also: ledger D-0285 (xdist only for tests that can run in parallel; no duplicate full runs; targeted runs per change; for browser tests D-0798, section 6).

**Nobody provokes a real memory kill on this machine without telling Eve first.** Each kill is logged by the kernel and her desktop shows a kernel alert; she must be able to trust that an alert is real. A test of the limit therefore never allocates past it by default (`SPARMVET_REAL_OOM_TEST=1` runs the real one, on purpose).

## 3. Weights of a task

- Light: `scout`, `scribe`, a `panel-*` agent, a reviewer that only reads a diff.
- Medium: a builder that runs its own tests and the linter.
- Heavy: the full headless suite; the browser list or a big part of it (also the browser run before a merge and the map run); a running app (`shiny run`); a Quarto render; a picture recording.

## 4. The facts of the machine

| Item | Measured | What it means |
|---|---|---|
| CPU | Intel i7-1355U laptop, 12 threads (2026-11-29) | About a quarter of it is used at rest (load about 3). |
| RAM | 31 GB total (2026-12-19); 16 GB available at rest | Room for one heavy run, not for many. |
| Swap | 8 GiB on zram, compressed RAM (2026-12-19: 6 GB used) | Swap in use means RAM is already tight. |
| Big programs at rest | VS Code about 3.5 GB, up to 10 GB with swap in a long session; Brave 10 processes of 0.3 to 0.6 GB; each Claude session about 0.4 GB (2026-11-29, 2026-12-18) | About 6 GB is used before a test starts. |
| /tmp | memory (tmpfs), D-1249 | A file or a worktree there takes RAM: 2.3 GB of files were in it at the crash. |
| Disk | NVMe, btrfs on LUKS, 582 GB free (2026-11-29) | Space is not the limit; write load is not measured. |
| Insync | Not running when measured; it watches the repository, `.venv`, `tmpAI` and the worktrees | A sync during a heavy run can slow it. |
| Measured runs | Headless `-n 4`: 15484 tests in 12 min (2026-11-28); browser list one process, 2 h; the biggest browser file peaks at 0.9 GB (2026-12-19) | `tmpAI/reports/dev-full-check_2026-11-28.md` |

## 5. The watchdog of Eve

A systemd user service, `velocifero-watchdog`, runs `~/scripts/monitor_freeze.sh`. Every 2 seconds, while CPU is above 80 % or memory above 85 %, it appends the time, CPU, I/O wait, MEM and the top processes to `~/freeze_debug.log` (long: read its end only). It writes a log and tells nobody: Claude is not alerted. The monitor reads the highest MEM of the last 30 minutes from it and puts it in the status line, so that a value above 85 % is seen at the check-in.

## 6. What happened on 2026-12-18, and what prevents it

From 21:00 to 21:54 the watchdog logged MEM 86 to 97 %. Two full headless suites and a picture recording ran at once (against the rule of one heavy task), the coordinator had not read this page, and no check-in looked at memory. At 21:54 the kernel killed a VS Code process; the tests ran inside VS Code's systemd unit, so the whole editor and every Claude session stopped (tests about 8 GB, VS Code about 10 GB with swap, 2.3 GB in /tmp, swap full).

- Tests run in their own memory-limited scope outside VS Code: `run_capped.py`; the limit kills the test, not the editor.
- One heavy run on the machine, enforced by a lock, not by memory of the rule: `--heavy`.
- A run that is refused to start when memory is short (limit plus 3 GB), and does not count swap.
- A line that informs (`--watch` through the Monitor tool), instead of a recorder that only wrote a file (D-0287).
- The steps of section 1, read at the start and at each check-in.

## 7. Browser tests before a merge and the full browser run (D-0798, D-1937, D-1938)

- What runs before a merge, when the whole browser list runs and what a failure stops: `rules_verification_testing.md` section 8.
- **[ADDED by an agent, not Eve's words]** The full browser run (`build_browser_map.py`) is ONE heavy task for the whole machine, as is the full headless suite; the browser run before a merge is heavy too. The coverage recording adds CPU time to the full run only. A browser file that fails in the full run and passes alone is noted with the load at the time before it is called a flake; the first full run is also the first map, and its failures are real findings until shown otherwise.

## 8. The 30-minute timer of the coordinator, and how to reach Eve

**The 30-minute timer of the coordinator (Eve, 2026-12-06).** While several tests, reviews or builders are running, the coordinator session turns ON a recurring check-in every 30 minutes (Claude Code `CronCreate`, a minute that is not :00 or :30): it reads its progress note, runs `assets/scripts/machine_monitor.py` (the status line: level, memory, /tmp, load, heavy lock; steps and limits: section 1), checks which agents still run and which reports wait to be acted on, takes the next step, and gives Eve a two-line status. It turns the timer OFF (`CronDelete`) as soon as nothing runs and nothing is queued. The timer lives only in the session: a new session starts it again when it has tests to follow. To reach Eve on her phone (Eve, 2026-12-06; tested, it works): the coordinator creates a Google Calendar event on her primary calendar (the claude.ai Google Calendar connector, `create_event`) that starts 1 minute after it is sent and lasts 1 minute, with a popup reminder at 0 minutes, availability free, no email notification; the title starts with "Claude needs you:" and says in a few words what is needed (for example "Claude needs you: OK to merge X"; Eve's wording, 2026-12-06). Only for a blocking question, an OK the work waits for, or something urgent near a deadline; never for routine progress. Use both (Eve, 2026-12-06): the direct push of Claude Code (PushNotification, same 'Claude needs you:' words; it reaches her phone through Remote Control, which she keeps connected) and the calendar event as the fall-back. Since Eve changed her phone settings (2026-12-06) the push reaches her phone when she is not looking at the Claude app (it is skipped while she is in it); if a push may not arrive (anthropics/claude-code issue 57758), send the calendar event too.
