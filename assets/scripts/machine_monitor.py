#!/usr/bin/env python3
# @deps
# provides: script:machine_monitor
# consumes: /proc (meminfo, loadavg, process list), the heavy lock file of assets/scripts/run_capped.py, the watchdog log of Eve (optional)
# consumed_by: .claude/workflows/eve-test-env.md, .claude/rules/rules_toolchain.md, .claude/rules/rules_verification_testing.md (section 8), .claude/workflows/agent_dispatch_howto.md
# doc: .claude/workflows/eve-test-env.md
# @end_deps
"""machine_monitor.py - one plain status line of the machine (memory, swap, /tmp, load, test processes, the heavy lock), and what is left over.

Why: on 2026-12-18 two heavy test runs used all memory and swap; the kernel killed a process of VS Code and with it the editor and every Claude session. The rule
(one heavy task at a time, memory checked first) existed, but nothing looked at the machine while the runs went on. This script is that look. It only READS: it
never stops a process, never writes outside the sample file you name.

Modes:
  (default)    one status line, then an exit code: 0 OK, 1 WARN, 2 STOP.
  --watch      prints a line ONLY when the level changes (and one at the start), flushed, one line per event; meant for the Monitor tool of Claude Code. It stops after
               --max-minutes (default 30, the life of a monitor); 0 means until it is stopped. With --sample-file and --sample-minutes it also appends one sample line every
               N minutes (the successor of the load recorder of D-0287).
  --leftovers  lists test apps (`shiny run`), quarto and headless test browsers of this repository whose parent is gone or whose folder was deleted: pid, age, memory plus
               swap, folder. It only lists. It NEVER stops anything: a process this session did not start is stopped only after Eve says so.

Levels (PROVISIONAL numbers, all in THRESHOLDS below; STOP memory is the 6 GB of D-0287):
  WARN  available memory below 8 GB, /tmp above 50 %, load 14 or more that HOLDS (both the 1-minute and the 5-minute load: a processor peak alone is no alarm).
  Swap alone is no alarm either (it is compressed RAM, shown in the line, counted only through the available memory).
  STOP  available memory below 6 GB, /tmp above 75 %.
  To go back down a level a value must clear its limit by a margin (1 GB, 5 points, 1.0 load), so that the level does not flicker.
A reading that cannot be taken (no /proc, no log file) is said in the line ("unknown") and not counted; this script never crashes on it.

Usage:
  ./.venv/bin/python assets/scripts/machine_monitor.py
  ./.venv/bin/python assets/scripts/machine_monitor.py --watch --max-minutes 30
  ./.venv/bin/python assets/scripts/machine_monitor.py --watch --sample-file tmpAI/coordinator/load/samples_2026-12-19.txt --sample-minutes 10
  ./.venv/bin/python assets/scripts/machine_monitor.py --leftovers
"""
import argparse
import dataclasses
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional

try:
    import fcntl
except ImportError:  # no fcntl (Windows): the lock cannot be read there
    fcntl = None

GB = 1024 ** 3
OK, WARN, STOP = 0, 1, 2
LEVEL_NAMES = {OK: "OK", WARN: "WARN", STOP: "STOP"}
PROC = "/proc"
WATCHDOG_LOG = Path.home() / "freeze_debug.log"
WATCHDOG_MINUTES = 30
LOCK_NAME = "sparmvet_viz_heavy_run.lock"  # the name run_capped.py uses (default_lock_file)


@dataclasses.dataclass(frozen=True)
class Thresholds:
    """ONE place for every number. PROVISIONAL (Eve decides); stop_mem_gb is D-0287."""
    warn_mem_gb: float = 8.0
    stop_mem_gb: float = 6.0
    warn_tmp_pct: float = 50.0
    stop_tmp_pct: float = 75.0
    warn_load: float = 14.0
    margin_mem_gb: float = 1.0
    margin_pct: float = 5.0
    margin_load: float = 1.0


THRESHOLDS = Thresholds()


@dataclasses.dataclass
class Readings:
    mem_available: Optional[int] = None  # bytes
    swap_free: Optional[int] = None
    tmp_pct: Optional[float] = None
    load1: Optional[float] = None
    load5: Optional[float] = None
    n_pytest: Optional[int] = None
    n_shiny: Optional[int] = None
    n_browsers: Optional[int] = None
    heavy: Optional[str] = None  # None unknown, "free", or the holder
    watchdog_max_mem: Optional[int] = None  # percent, last 30 minutes


@dataclasses.dataclass
class ProcInfo:
    pid: int
    ppid: int
    comm: str
    cmdline: str
    cwd: str  # "" when unreadable; ends with " (deleted)" when the folder is gone
    parent_comm: str
    rss: int  # bytes
    swap: int  # bytes
    age_s: float


# ---------------------------------------------------------------- readings

def _read(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def read_meminfo(proc: str = PROC) -> Dict[str, int]:
    """Values of /proc/meminfo in bytes (empty when it cannot be read). The one reading of memory of this script."""
    text = _read(f"{proc}/meminfo")
    out: Dict[str, int] = {}
    for line in (text or "").splitlines():
        parts = line.replace(":", " ").split()
        if len(parts) >= 2 and parts[1].isdigit():
            out[parts[0]] = int(parts[1]) * 1024
    return out


def read_loads(proc: str = PROC) -> "tuple[Optional[float], Optional[float]]":
    """The 1-minute and the 5-minute load, None where they cannot be read."""
    text = _read(f"{proc}/loadavg")
    try:
        parts = text.split()  # type: ignore[union-attr]
        return float(parts[0]), float(parts[1])
    except (AttributeError, IndexError, ValueError):
        return None, None


def read_tmp_pct(path: Optional[str] = None) -> Optional[float]:
    try:
        usage = shutil.disk_usage(path or tempfile.gettempdir())
        return 100.0 * usage.used / usage.total if usage.total else None
    except OSError:
        return None


_STAMP = re.compile(r"(\w{3}) (\w{3}) +(\d+) (\d+):(\d+):(\d+)(?: ([AP]M))? \S+ (\d{4})")


def _stamp_to_epoch(text: str) -> Optional[float]:
    """'Sat Dec 19 07:36:39 AM CET 2026' (the date of the watchdog) to seconds; None when it does not read."""
    match = _STAMP.search(text)
    if not match:
        return None
    _, mon, day, hour, minute, sec, ampm, year = match.groups()
    hour_n = int(hour)
    if ampm:
        hour_n = hour_n % 12 + (12 if ampm == "PM" else 0)
    try:
        return time.mktime(time.strptime(f"{year} {mon} {day} {hour_n:02d}:{minute}:{sec}", "%Y %b %d %H:%M:%S"))
    except ValueError:
        return None


def read_watchdog_max_mem(log: Path = WATCHDOG_LOG, now: Optional[float] = None, minutes: int = WATCHDOG_MINUTES,
                          tail_bytes: int = 4 * 1024 * 1024) -> Optional[int]:
    """The highest MEM percent that the watchdog of Eve wrote in the last `minutes` minutes; None when there is no log or no entry.
    The log is long: only its end is read."""
    now = time.time() if now is None else now
    try:
        size = log.stat().st_size
        with open(log, "rb") as handle:
            handle.seek(max(0, size - tail_bytes))
            text = handle.read().decode("utf-8", errors="replace")
    except OSError:
        return None
    best: Optional[int] = None
    stamp: Optional[float] = None
    for line in text.splitlines():
        if "LOAD DETECTED" in line:
            stamp = _stamp_to_epoch(line)
        elif "MEM:" in line and stamp is not None and now - stamp <= minutes * 60:
            match = re.search(r"MEM:\s*(\d+)%", line)
            if match:
                value = int(match.group(1))
                best = value if best is None else max(best, value)
    return best


def read_heavy_holder(lock_file: Optional[Path] = None) -> Optional[str]:
    """'free', or who holds the heavy lock of run_capped.py; None when it cannot be read."""
    if fcntl is None:
        return None
    path = lock_file or Path(tempfile.gettempdir()) / LOCK_NAME
    try:
        handle = open(path, "a+", encoding="utf-8")
    except OSError:
        return None
    try:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            try:
                info = json.loads(path.read_text(encoding="utf-8"))
                return f"pid {info['pid']} since {info['started']} in {info['folder']}"
            except (OSError, ValueError, KeyError):
                return "held (no note)"
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        return "free"
    finally:
        handle.close()


def _comm(pid: int, proc: str) -> str:
    return (_read(f"{proc}/{pid}/comm") or "").strip()


def read_processes(proc: str = PROC) -> List[ProcInfo]:
    """The processes of the machine as far as /proc lets this user read them."""
    uptime = None
    try:
        uptime = float((_read(f"{proc}/uptime") or "").split()[0])
    except (IndexError, ValueError):
        pass
    tick = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100
    out: List[ProcInfo] = []
    try:
        names = os.listdir(proc)
    except OSError:
        return out
    for name in names:
        if not name.isdigit():
            continue
        pid = int(name)
        raw = _read(f"{proc}/{pid}/cmdline")
        stat = _read(f"{proc}/{pid}/stat")
        if raw is None or stat is None:
            continue
        try:
            after = stat[stat.rindex(")") + 2:].split()
            ppid, start = int(after[1]), int(after[19])
        except (ValueError, IndexError):
            continue
        status = _read(f"{proc}/{pid}/status") or ""
        sizes = {k: int(v) * 1024 for k, v in re.findall(r"^(VmRSS|VmSwap):\s+(\d+) kB", status, re.M)}
        try:
            cwd = os.readlink(f"{proc}/{pid}/cwd")
        except OSError:
            cwd = ""
        out.append(ProcInfo(pid, ppid, _comm(pid, proc), raw.replace("\0", " ").strip(), cwd, _comm(ppid, proc),
                            sizes.get("VmRSS", 0), sizes.get("VmSwap", 0),
                            max(0.0, uptime - start / tick) if uptime is not None else 0.0))
    return out


def _is_python(info: ProcInfo) -> bool:
    return info.comm.startswith("python") or info.cmdline.split(" ")[0].rsplit("/", 1)[-1].startswith("python")


def is_pytest(info: ProcInfo) -> bool:
    return _is_python(info) and bool(re.search(r"(\s|/)(pytest|py\.test)(\s|$)|-m\s+pytest\b", info.cmdline))


def is_shiny_app(info: ProcInfo) -> bool:
    return bool(re.search(r"(\s|/)shiny\s+run\b|-m\s+shiny\s+run\b", info.cmdline)) or (
        _is_python(info) and "shiny" in info.cmdline and " run " in info.cmdline + " ")


def is_headless_browser(info: ProcInfo) -> bool:
    low = info.cmdline.lower()
    return ("--headless" in low and ("chrom" in low or "headless_shell" in low)) or "headless_shell" in info.comm


def is_quarto(info: ProcInfo) -> bool:
    return info.comm == "quarto" or "/quarto/" in info.cmdline.split(" ")[0]


def take_readings(procs: Optional[List[ProcInfo]] = None) -> Readings:
    mem = read_meminfo()
    procs = read_processes() if procs is None else procs
    have_procs = bool(procs)
    return Readings(
        mem_available=mem.get("MemAvailable"),
        swap_free=mem.get("SwapFree"),
        tmp_pct=read_tmp_pct(),
        load1=read_loads()[0],
        load5=read_loads()[1],
        n_pytest=sum(map(is_pytest, procs)) if have_procs else None,
        n_shiny=sum(map(is_shiny_app, procs)) if have_procs else None,
        n_browsers=sum(map(is_headless_browser, procs)) if have_procs else None,
        heavy=read_heavy_holder(),
        watchdog_max_mem=read_watchdog_max_mem(),
    )


# ---------------------------------------------------------------- levels

def _evaluate(r: Readings, t: Thresholds, harsh: bool = False) -> "tuple[int, List[str]]":
    """The level of the readings. With harsh=True every limit is moved by its margin towards 'more cautious'; used to decide whether a level may be left."""
    m_gb = t.margin_mem_gb if harsh else 0.0
    m_pct = t.margin_pct if harsh else 0.0
    m_load = t.margin_load if harsh else 0.0
    level, why = OK, []

    def hit(lv: int, text: str) -> None:
        nonlocal level
        level = max(level, lv)
        why.append(text)

    if r.mem_available is not None:
        if r.mem_available < (t.stop_mem_gb + m_gb) * GB:
            hit(STOP, f"available memory below {t.stop_mem_gb:g} GB")
        elif r.mem_available < (t.warn_mem_gb + m_gb) * GB:
            hit(WARN, f"available memory below {t.warn_mem_gb:g} GB")
    if r.tmp_pct is not None:
        if r.tmp_pct > t.stop_tmp_pct - m_pct:
            hit(STOP, f"/tmp above {t.stop_tmp_pct:g} %")
        elif r.tmp_pct > t.warn_tmp_pct - m_pct:
            hit(WARN, f"/tmp above {t.warn_tmp_pct:g} %")
    if r.load1 is not None and r.load5 is not None and min(r.load1, r.load5) >= t.warn_load - m_load:
        hit(WARN, f"load {t.warn_load:g} or more, 1 and 5 minutes")
    return level, why


def judge(r: Readings, previous: int = OK, t: Thresholds = THRESHOLDS) -> "tuple[int, List[str]]":
    """Level and reasons. A level is left only when the readings clear the limit by its margin (no flicker)."""
    raw, why = _evaluate(r, t)
    if raw >= previous:
        return raw, why
    harsh, harsh_why = _evaluate(r, t, harsh=True)
    held = min(previous, harsh)
    if held > raw:
        return held, harsh_why
    return raw, why


def _gb(value: Optional[int]) -> str:
    return "unknown" if value is None else f"{value / GB:.1f}GB"


def _num(value: Optional[float], fmt: str) -> str:
    return "unknown" if value is None else format(value, fmt)


def status_line(r: Readings, level: int, why: List[str]) -> str:
    parts = [
        LEVEL_NAMES[level],
        f"mem_avail={_gb(r.mem_available)}",
        f"swap_free={_gb(r.swap_free)}",
        f"tmp={_num(r.tmp_pct, '.0f')}%" if r.tmp_pct is not None else "tmp=unknown",
        f"load={_num(r.load1, '.1f')}/{_num(r.load5, '.1f')}",
        f"pytest={_num(r.n_pytest, 'd')}",
        f"shiny={_num(r.n_shiny, 'd')}",
        f"browsers={_num(r.n_browsers, 'd')}",
        f"heavy_lock={r.heavy if r.heavy is not None else 'unknown'}",
        f"watchdog_max_mem_30min={str(r.watchdog_max_mem) + '%' if r.watchdog_max_mem is not None else 'none'}",
    ]
    line = " ".join(parts)
    return line + (" | why: " + "; ".join(why) if why else "")


# ---------------------------------------------------------------- leftovers

def find_leftovers(procs: List[ProcInfo], repo_root: str) -> List[ProcInfo]:
    """Test apps, quarto and headless test browsers of this repository whose parent is gone or whose folder was deleted.
    Repository = the folder `repo_root` and anything below it (the worktrees are below it). A headless browser has the folder of its
    launcher, so it counts as ours when its folder is in the repository or when it is a playwright browser (ms-playwright in its command line)."""
    root = repo_root.rstrip("/")
    found = []
    for p in procs:
        kinds = is_shiny_app(p) or is_quarto(p) or is_headless_browser(p)
        if not kinds:
            continue
        deleted = p.cwd.endswith(" (deleted)")
        folder = p.cwd[: -len(" (deleted)")] if deleted else p.cwd
        ours = folder == root or folder.startswith(root + "/") or (is_headless_browser(p) and "ms-playwright" in p.cmdline)
        orphan = p.ppid == 1 or p.parent_comm.startswith("systemd") or p.parent_comm == ""
        if ours and (orphan or deleted):
            found.append(p)
    return found


def leftover_lines(items: List[ProcInfo]) -> List[str]:
    if not items:
        return ["no leftovers"]
    lines = []
    for p in sorted(items, key=lambda x: -x.age_s):
        why = "its folder is deleted" if p.cwd.endswith(" (deleted)") else "its parent is gone"
        lines.append(f"pid {p.pid} age {int(p.age_s // 60)} min memory+swap {(p.rss + p.swap) / GB:.2f}GB ({why}) in {p.cwd or 'unknown'}: {p.cmdline[:100]}")
    lines.append("listed only: nothing was stopped (a process this session did not start is stopped only after Eve says so)")
    return lines


def repo_root_of(script: Path) -> str:
    """The main checkout: the folder above `.claude/worktrees/<name>` when the script runs in a worktree, else the folder above assets/."""
    here = str(script.resolve().parents[2])
    return here.split("/.claude/worktrees/")[0]


# ---------------------------------------------------------------- watch

def watch(read: Callable[[], Readings], emit: Callable[[str], None], sleep: Callable[[float], None], interval: float,
          ticks: Optional[int], sample: Optional[Callable[[str], None]] = None, sample_every: int = 0) -> int:
    """Emit a line at the start and then ONLY when the level changes. `ticks` bounds the loop (None: forever). Returns the last level."""
    level, count = None, 0
    while ticks is None or count < ticks:
        readings = read()
        new, why = judge(readings, OK if level is None else level)
        line = status_line(readings, new, why)
        if new != level:
            emit(line)
        if sample is not None and sample_every and count % sample_every == 0:
            sample(line)
        level = new
        count += 1
        if ticks is None or count < ticks:
            sleep(interval)
    return level if level is not None else OK


def main(argv: Optional[List[str]] = None, *, read: Optional[Callable[[], Readings]] = None,
         sleep: Callable[[float], None] = time.sleep, procs: Optional[Callable[[], List[ProcInfo]]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--watch", action="store_true", help="print a line only when the level changes (for the Monitor tool)")
    parser.add_argument("--interval", type=float, default=30.0, help="seconds between two readings in --watch (default 30)")
    parser.add_argument("--max-minutes", type=float, default=30.0, help="--watch stops after this many minutes (default 30; 0 = until stopped)")
    parser.add_argument("--sample-file", default=None, help="--watch appends a sample line to this file (for example tmpAI/coordinator/load/samples_<date>.txt)")
    parser.add_argument("--sample-minutes", type=float, default=10.0, help="how often a sample line is appended (default 10)")
    parser.add_argument("--leftovers", action="store_true", help="list leftover test apps, quarto and headless browsers of this repository; stops nothing")
    parser.add_argument("--repo-root", default=None, help="the repository whose leftovers are listed (default: the main checkout of this script)")
    args = parser.parse_args(argv)
    reader = read or take_readings

    if args.leftovers:
        root = args.repo_root or repo_root_of(Path(__file__))
        for line in leftover_lines(find_leftovers((procs or read_processes)(), root)):
            print(line)
        return 0

    if args.watch:
        interval = max(1.0, args.interval)
        ticks = None if args.max_minutes <= 0 else max(1, int(args.max_minutes * 60 / interval))
        sample, every = None, 0
        if args.sample_file:
            path = Path(args.sample_file)
            path.parent.mkdir(parents=True, exist_ok=True)
            every = max(1, int(args.sample_minutes * 60 / interval))

            def sample(line: str) -> None:  # noqa: F811
                with open(path, "a", encoding="utf-8") as handle:
                    handle.write(f"{time.strftime('%H:%M:%S')} {line}\n")

        def emit(line: str) -> None:
            print(line, flush=True)

        watch(reader, emit, sleep, interval, ticks, sample, every)
        return 0

    readings = reader()
    level, why = judge(readings)
    print(status_line(readings, level, why))
    return level


if __name__ == "__main__":
    sys.exit(main())
