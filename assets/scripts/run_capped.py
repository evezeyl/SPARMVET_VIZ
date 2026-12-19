#!/usr/bin/env python3
# @deps
# provides: script:run_capped
# consumes: systemd-run and systemctl (user session, optional), /proc/meminfo, fcntl (optional)
# consumed_by: .claude/rules/rules_verification_testing.md (section 8), .claude/rules/rules_toolchain.md, .claude/workflows/brief_templates.md, .claude/workflows/agent_dispatch_howto.md
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""run_capped.py - run a command (a test run) inside a memory limit, and one heavy run at a time on the machine.

Why: on 2026-12-18 two heavy test runs used all the memory (30 GB) and swap of the dev machine; the kernel killed a process of VS Code, and with it the editor and every
Claude session, because the runs lived inside the VS Code service. This runner puts the command in a memory-limited group of its own (a systemd scope outside VS Code), so
the limit kills the test run and nothing else.

What it does, in this order:
  1. With --heavy: takes the machine-wide lock for heavy runs (one lock file in the temporary folder, shared by all worktrees and sessions). It waits for it, saying who holds
     it (pid, command, folder, start time), at most --wait-minutes; at the bound it exits with code 75.
  2. Reads MemAvailable from /proc/meminfo. When less than the limit (--memory-max) plus --reserve-gb is free, it waits (inside the same bound) and then refuses with
     one plain line and exit code 74.
  3. Starts the command in `systemd-run --user --scope -p MemoryMax=... -p MemorySwapMax=...`. Where systemd-run or a user systemd is missing (CI, other systems) it runs
     the command with no limit and prints one line saying so.
  4. Passes the exit code of the command through. When the command ended with a kill signal it says that the limit most probably stopped it (use fewer workers).
  5. After the command ended it ends the processes left in its OWN scope (for example a test app that stays alive) and clears the failed state of its OWN scope after a
     limit kill; no other process is touched. The lock does not reach the command (the lock file descriptor is not inherited), so a leftover process never keeps the lock.
  6. The lock file also holds the name of the scope of the heavy run. When a heavy run was killed with SIGKILL its scope keeps running and the lock is free: the next
     heavy run finds the name, waits (inside the same bound) until that scope has ended, says so, and never stops it.

Usage:
  ./.venv/bin/python assets/scripts/run_capped.py --heavy -- ./.venv/bin/python -m pytest libs app/tests -n 3 -q
  ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_x.py -q
  ./.venv/bin/python assets/scripts/run_capped.py --memory-max 4G --memory-swap-max 0 -- <command>

Exit codes: the exit code of the command (128 + the signal when the runner itself got Ctrl-C or a terminate signal); 74 not enough free memory; 75 the heavy lock was not free in time; 2 wrong use.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, List, Optional

try:
    import fcntl
except ImportError:  # no fcntl (Windows): the lock does not exist there
    fcntl = None

EXIT_NO_MEMORY = 74
EXIT_LOCK_TIMEOUT = 75
GB = 1024 ** 3
MEMINFO = "/proc/meminfo"


def default_lock_file() -> Path:
    return Path(tempfile.gettempdir()) / "sparmvet_viz_heavy_run.lock"


def parse_size(text: str) -> int:
    """'8G', '512M', '1024K', '0' or plain bytes to a number of bytes."""
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([KMGT]?)B?\s*", text, re.IGNORECASE)
    if not match:
        raise argparse.ArgumentTypeError(f"not a size: {text!r} (examples: 8G, 512M, 0)")
    unit = {"": 1, "K": 1024, "M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[match.group(2).upper()]
    return int(float(match.group(1)) * unit)


def read_mem_available(path: str = MEMINFO) -> Optional[int]:
    """MemAvailable in bytes, or None when it cannot be read."""
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def build_scope_command(command: List[str], memory_max: str, swap_max: str, unit: str) -> List[str]:
    """The command inside a memory-limited user scope."""
    return ["systemd-run", "--user", "--scope", "-q", f"--unit={unit}",
            "-p", f"MemoryMax={memory_max}", "-p", f"MemorySwapMax={swap_max}", "--", *command]


def systemd_scope_works() -> bool:
    """True when a user scope can be started here."""
    if shutil.which("systemd-run") is None:
        return False
    try:
        probe = subprocess.run(["systemd-run", "--user", "--scope", "-q", "true"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return probe.returncode == 0


class HeavyLock:
    """An exclusive lock on a file (flock). The descriptor is not inherited by child processes."""

    def __init__(self, path: Path):
        self.path = path
        self.handle = None

    def try_acquire(self) -> bool:
        handle = open(self.path, "a+", encoding="utf-8")  # python opens it non-inheritable
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def write_holder(self, command: List[str], unit: str = "") -> None:
        info = {"pid": os.getpid(), "command": " ".join(command), "folder": os.getcwd(),
                "started": time.strftime("%Y-%m-%d %H:%M:%S"), "unit": unit}
        self.handle.seek(0)
        self.handle.truncate()
        self.handle.write(json.dumps(info))
        self.handle.flush()

    def previous_unit(self) -> str:
        """The scope name an earlier heavy run left in the note ('' when none). Read it before write_holder replaces the note."""
        try:
            return str(json.loads(self.path.read_text(encoding="utf-8")).get("unit") or "")
        except (OSError, ValueError, AttributeError):
            return ""

    def read_holder(self) -> str:
        try:
            info = json.loads(self.path.read_text(encoding="utf-8"))
            return f"pid {info['pid']}, started {info['started']}, in {info['folder']}, command: {info['command']}"
        except (OSError, ValueError, KeyError):
            return "a holder that left no note"

    def release(self) -> None:
        if self.handle is not None:
            try:
                self.handle.seek(0)
                self.handle.truncate()
            except OSError:
                pass
            self.handle.close()  # closing releases the flock
            self.handle = None


def say(text: str) -> None:
    print(f"run_capped: {text}", file=sys.stderr, flush=True)


def wait_for_lock(lock: HeavyLock, deadline: float, poll: float, sleep: Callable[[float], None]) -> bool:
    announced = False
    while True:
        if lock.try_acquire():
            return True
        if not announced:
            say(f"another heavy run holds the lock ({lock.read_holder()}); waiting for it")
            announced = True
        if time.monotonic() >= deadline:
            say(f"the heavy lock was not free in time ({lock.read_holder()}); refusing to start")
            return False
        sleep(poll)


def wait_for_memory(need: int, deadline: float, poll: float, sleep: Callable[[float], None],
                    meminfo: Callable[[], Optional[int]]) -> bool:
    announced = False
    while True:
        free = meminfo()
        if free is None or free >= need:
            return True
        if not announced:
            say(f"only {free / GB:.1f} GB of memory is available, {need / GB:.1f} GB are needed (limit plus reserve); waiting")
            announced = True
        if time.monotonic() >= deadline:
            say(f"not enough free memory: {free / GB:.1f} GB available, {need / GB:.1f} GB needed; refusing to start. "
                f"Stop other work or use a smaller --memory-max")
            return False
        sleep(poll)


def scope_active(unit: str) -> bool:
    """True while the scope `unit` still runs (False when systemd cannot be asked)."""
    try:
        return subprocess.run(["systemctl", "--user", "is-active", "--quiet", f"{unit}.scope"], capture_output=True).returncode == 0
    except OSError:
        return False


def wait_for_orphan_scope(unit: str, deadline: float, poll: float, sleep: Callable[[float], None]) -> bool:
    """A heavy run killed with SIGKILL leaves its scope running and the lock free: wait for that scope to end, inside the same bound. Never stops it."""
    announced = False
    while scope_active(unit):
        if not announced:
            say(f"the scope {unit}.scope of an earlier heavy run is still running (that run was killed); waiting for it to end. It is not stopped here")
            announced = True
        if time.monotonic() >= deadline:
            say(f"the scope {unit}.scope of an earlier heavy run is still running; refusing to start. Ask Eve before stopping it")
            return False
        sleep(poll)
    return True


def end_scope(unit: str) -> None:
    """Stop the scope of this run (ends every process still in it) and clear its failed state after a limit kill. Only this scope, by its full name."""
    subprocess.run(["systemctl", "--user", "stop", f"{unit}.scope"], capture_output=True)
    subprocess.run(["systemctl", "--user", "reset-failed", f"{unit}.scope"], capture_output=True)


def end_group(pid: int) -> None:
    """Without systemd: end the leftover processes of the process group the command started."""
    try:
        os.killpg(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass


def run(command: List[str], memory_max: str, swap_max: str, scope_ok: bool, unit: str) -> int:
    """Run the command to its end (in a scope, or free), end its leftovers, return its exit code."""
    if scope_ok:
        proc = subprocess.Popen(build_scope_command(command, memory_max, swap_max, unit))
    else:
        say("systemd-run is not available here: the command runs WITHOUT a memory limit")
        proc = subprocess.Popen(command, start_new_session=True)

    received: List[int] = []

    def forward(signum, _frame):
        received.append(signum)
        try:
            proc.send_signal(signum)
        except OSError:
            pass

    old = {s: signal.signal(s, forward) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        code = proc.wait()
    finally:
        for s, handler in old.items():
            signal.signal(s, handler)
        if scope_ok:
            end_scope(unit)
        else:
            end_group(proc.pid)
    if scope_ok and code in (-signal.SIGKILL, 128 + signal.SIGKILL):
        say(f"the command was killed; most probably the memory limit ({memory_max}) stopped it. "
            f"The test run used more than the limit: use fewer workers (-n)")
    if received:
        return 128 + received[0]  # the runner itself was interrupted (Ctrl-C gives 130)
    return 128 - code if code < 0 else code  # a signal is the shell's 128 + number


def main(argv: Optional[List[str]] = None, *, meminfo: Callable[[], Optional[int]] = read_mem_available,
         sleep: Callable[[float], None] = time.sleep, scope_check: Callable[[], bool] = systemd_scope_works) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                     usage="run_capped.py [options] -- COMMAND [ARGS...]")
    parser.add_argument("--heavy", action="store_true", help="take the machine-wide lock: only one heavy run at a time over all worktrees and sessions")
    parser.add_argument("--memory-max", default="8G", help="memory limit of the command (default 8G)")
    parser.add_argument("--memory-swap-max", default="1G", help="swap limit of the command (default 1G)")
    parser.add_argument("--wait-minutes", type=float, default=120.0, help="how long to wait for the lock and for free memory (default 120)")
    parser.add_argument("--reserve-gb", type=float, default=3.0, help="memory that must stay free beyond the limit before the start (default 3)")
    parser.add_argument("--lock-file", default=None, help="the lock file (default: sparmvet_viz_heavy_run.lock in the temporary folder)")
    parser.add_argument("--poll-seconds", type=float, default=5.0, help="how often to look again while waiting (default 5)")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="the command, after --")
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("no command given (write it after --)")
    limit = parse_size(args.memory_max)
    parse_size(args.memory_swap_max)

    deadline = time.monotonic() + args.wait_minutes * 60
    unit = f"run-capped-{os.getpid()}-{int(time.time())}"
    lock = HeavyLock(Path(args.lock_file) if args.lock_file else default_lock_file())
    try:
        if args.heavy:
            if fcntl is None:
                say("no file lock on this system: --heavy cannot keep other heavy runs away")
            else:
                if not wait_for_lock(lock, deadline, args.poll_seconds, sleep):
                    return EXIT_LOCK_TIMEOUT
                orphan = lock.previous_unit()
                if orphan and not wait_for_orphan_scope(orphan, deadline, args.poll_seconds, sleep):
                    return EXIT_LOCK_TIMEOUT
                lock.write_holder(command, unit)
        need = limit + int(args.reserve_gb * GB)
        if not wait_for_memory(need, deadline, args.poll_seconds, sleep, meminfo):
            return EXIT_NO_MEMORY
        return run(command, args.memory_max, args.memory_swap_max, scope_check(), unit)
    finally:
        lock.release()


if __name__ == "__main__":
    sys.exit(main())
