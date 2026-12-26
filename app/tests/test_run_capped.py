"""Tests of assets/scripts/run_capped.py: exit code, the heavy lock, the memory check, the fallback without systemd, the limits of the command built."""
import importlib.util
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "assets" / "scripts" / "run_capped.py"
spec = importlib.util.spec_from_file_location("run_capped", SCRIPT)
rc = importlib.util.module_from_spec(spec)
sys.modules["run_capped"] = rc
spec.loader.exec_module(rc)

PY = sys.executable
GB = 1024 ** 3


def go(tmp_path, *extra, command=None, meminfo=lambda: 100 * GB, scope=False, sleep=None):
    """Run main() with a private lock file, plenty of memory and no systemd unless asked."""
    argv = ["--lock-file", str(tmp_path / "lock"), "--poll-seconds", "0.02", *extra, "--", *(command or [PY, "-c", "pass"])]
    kwargs = {"meminfo": meminfo, "scope_check": lambda: scope}
    if sleep is not None:
        kwargs["sleep"] = sleep
    return rc.main(argv, **kwargs)


def test_exit_code_is_passed_through(tmp_path):
    assert go(tmp_path, command=[PY, "-c", "import sys; sys.exit(7)"]) == 7
    assert go(tmp_path) == 0


def test_command_built_has_the_limits():
    cmd = rc.build_scope_command(["pytest", "-q"], "8G", "1G", "u1")
    assert cmd[:4] == ["systemd-run", "--user", "--scope", "-q"]
    assert "MemoryMax=8G" in cmd and "MemorySwapMax=1G" in cmd
    assert cmd[-3:] == ["--", "pytest", "-q"]
    assert "--unit=u1" in cmd


def test_parse_size():
    assert rc.parse_size("8G") == 8 * GB
    assert rc.parse_size("512M") == 512 * 1024 ** 2
    assert rc.parse_size("0") == 0
    with pytest.raises(rc.argparse.ArgumentTypeError):
        rc.parse_size("lots")


def test_heavy_lock_refuses_a_second_heavy_run(tmp_path, capsys):
    held = rc.HeavyLock(tmp_path / "lock")
    assert held.try_acquire()
    held.write_holder(["pytest", "-n", "3"])
    try:
        code = go(tmp_path, "--heavy", "--wait-minutes", "0.01")
    finally:
        held.release()
    assert code == rc.EXIT_LOCK_TIMEOUT
    err = capsys.readouterr().err
    assert "pytest -n 3" in err and f"pid {os.getpid()}" in err


def test_heavy_lock_waits_then_runs(tmp_path):
    held = rc.HeavyLock(tmp_path / "lock")
    assert held.try_acquire()
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        held.release()  # the first run ends while the second waits

    assert go(tmp_path, "--heavy", "--wait-minutes", "1", sleep=sleep) == 0
    assert calls, "the second run did not wait"


def test_non_heavy_run_ignores_the_lock(tmp_path):
    held = rc.HeavyLock(tmp_path / "lock")
    assert held.try_acquire()
    try:
        assert go(tmp_path) == 0
    finally:
        held.release()


def test_lock_is_free_after_the_run_although_a_child_lives(tmp_path, monkeypatch):
    pidfile = tmp_path / "pid"
    monkeypatch.setattr(rc, "end_group", lambda pid: None)  # keep the leftover alive
    code = go(tmp_path, "--heavy",
              command=["sh", "-c", f"sleep 30 & echo $! > {pidfile}"])
    assert code == 0
    pid = int(pidfile.read_text())
    try:
        os.kill(pid, 0)  # the leftover really lives
        other = rc.HeavyLock(tmp_path / "lock")
        assert other.try_acquire(), "a leftover child kept the lock"
        other.release()
    finally:
        os.kill(pid, signal.SIGKILL)


def test_leftover_process_of_the_own_group_is_ended(tmp_path):
    pidfile = tmp_path / "pid"
    go(tmp_path, command=["sh", "-c", f"sleep 30 & echo $! > {pidfile}"])
    pid = int(pidfile.read_text())
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return
        # a killed child stays a zombie until its parent (init) reaps it
        try:
            if Path(f"/proc/{pid}/stat").read_text().split()[2] == "Z":
                return
        except (FileNotFoundError, ProcessLookupError):     # no file to open, or gone while it was read
            return      # the process vanished between the two reads: that is the success of this test
        time.sleep(0.05)
    os.kill(pid, signal.SIGKILL)
    pytest.fail("the leftover process was not ended")


def test_too_little_memory_refuses(tmp_path, capsys):
    code = go(tmp_path, "--wait-minutes", "0.01", meminfo=lambda: 2 * GB)
    assert code == rc.EXIT_NO_MEMORY
    err = capsys.readouterr().err
    assert "not enough free memory" in err
    assert "2.0 GB available" in err


def test_memory_that_comes_back_lets_the_run_start(tmp_path):
    readings = iter([2 * GB, 2 * GB, 50 * GB])
    assert go(tmp_path, "--wait-minutes", "1", meminfo=lambda: next(readings)) == 0


def test_no_systemd_falls_back_and_says_so(tmp_path, capsys):
    assert go(tmp_path, scope=False) == 0
    assert "WITHOUT a memory limit" in capsys.readouterr().err


def test_scope_mode_builds_the_scope_command(tmp_path, monkeypatch):
    seen = {}

    class Fake:
        pid = 1

        def __init__(self, cmd, **kw):
            seen["cmd"] = cmd

        def wait(self):
            return 0

    monkeypatch.setattr(rc.subprocess, "Popen", Fake)
    monkeypatch.setattr(rc, "end_scope", lambda unit: seen.setdefault("stopped", unit))
    assert go(tmp_path, "--memory-max", "4G", "--memory-swap-max", "0", scope=True) == 0
    assert "MemoryMax=4G" in seen["cmd"] and "MemorySwapMax=0" in seen["cmd"]
    assert seen["stopped"] in " ".join(seen["cmd"])  # the scope that was started is the one ended


def test_kill_signal_is_explained(tmp_path, monkeypatch, capsys):
    class Fake:
        pid = 1

        def __init__(self, cmd, **kw):
            pass

        def wait(self):
            return -signal.SIGKILL

    monkeypatch.setattr(rc.subprocess, "Popen", Fake)
    monkeypatch.setattr(rc, "end_scope", lambda unit: None)
    assert go(tmp_path, scope=True) == 128 + signal.SIGKILL
    assert "memory limit" in capsys.readouterr().err


def test_no_command_is_a_usage_error(tmp_path):
    with pytest.raises(SystemExit) as info:
        rc.main(["--lock-file", str(tmp_path / "lock")])
    assert info.value.code == 2


def test_help_runs():
    out = subprocess.run([PY, str(SCRIPT), "--help"], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0 and "--heavy" in out.stdout


# ---- review fixes (orphan scope, Ctrl-C, real scope ended, limit kill cleaned)

needs_scope = pytest.mark.skipif(not rc.systemd_scope_works(), reason="no user systemd on this machine: a real scope cannot be started")


def _wait_until(check, seconds=10.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.05)
    return check()


def test_ctrl_c_gives_130(tmp_path, monkeypatch):
    class Fake:
        pid = 1

        def __init__(self, cmd, **kw):
            pass

        def send_signal(self, signum):
            pass

        def wait(self):
            os.kill(os.getpid(), signal.SIGINT)  # Ctrl-C reaches the runner; the command itself ended with 0
            return 0

    monkeypatch.setattr(rc.subprocess, "Popen", Fake)
    monkeypatch.setattr(rc, "end_scope", lambda unit: None)
    assert go(tmp_path, scope=True) == 130


def test_heavy_run_notes_its_scope_in_the_lock_file(tmp_path, monkeypatch):
    lock = tmp_path / "lock"
    holder = {}

    def run(command, mm, sm, ok, unit):
        holder["note"] = lock.read_text()
        holder["unit"] = unit
        return 0

    monkeypatch.setattr(rc, "run", run)
    assert go(tmp_path, "--heavy") == 0
    assert holder["unit"] in holder["note"] and holder["unit"].startswith("run-capped-")


def test_heavy_run_waits_for_the_scope_of_a_killed_earlier_run(tmp_path, monkeypatch, capsys):
    (tmp_path / "lock").write_text('{"pid": 1, "command": "x", "folder": "/", "started": "t", "unit": "run-capped-old-1"}')
    states = iter([True, True, False])
    monkeypatch.setattr(rc, "scope_active", lambda unit: unit == "run-capped-old-1" and next(states))
    stopped = []
    monkeypatch.setattr(rc, "end_scope", lambda unit: stopped.append(unit))
    assert go(tmp_path, "--heavy") == 0
    assert "run-capped-old-1" in capsys.readouterr().err
    assert "run-capped-old-1" not in stopped  # waited for it, never stopped it


def test_heavy_run_refuses_when_the_old_scope_never_ends(tmp_path, monkeypatch, capsys):
    (tmp_path / "lock").write_text('{"unit": "run-capped-old-2"}')
    monkeypatch.setattr(rc, "scope_active", lambda unit: True)
    assert go(tmp_path, "--heavy", "--wait-minutes", "0.01") == rc.EXIT_LOCK_TIMEOUT
    assert "still running" in capsys.readouterr().err


def test_non_heavy_run_ignores_an_old_scope_note(tmp_path, monkeypatch):
    (tmp_path / "lock").write_text('{"unit": "run-capped-old-3"}')
    monkeypatch.setattr(rc, "scope_active", lambda unit: pytest.fail("a non-heavy run must not look at the old scope"))
    assert go(tmp_path) == 0


@needs_scope
def test_end_scope_really_ends_the_scope_and_its_processes():
    unit = f"run-capped-test-{os.getpid()}-{int(time.time())}"
    proc = subprocess.Popen(rc.build_scope_command(["sleep", "60"], "100M", "0", unit))
    try:
        assert _wait_until(lambda: rc.scope_active(unit)), "the test scope did not start"
        rc.end_scope(unit)
        assert _wait_until(lambda: not rc.scope_active(unit)), "end_scope left the scope running"
        assert proc.wait(timeout=10) != 0  # the sleep was ended, not finished
    finally:
        subprocess.run(["systemctl", "--user", "stop", f"{unit}.scope"], capture_output=True)
        proc.kill()


@needs_scope
def test_scope_has_the_memory_limit_without_allocating(tmp_path):
    """The cgroup of the real scope carries the limit asked for. Nothing is allocated, so no kernel alert is raised."""
    out = tmp_path / "memory_max"
    unit = f"run-capped-test-{os.getpid()}-{int(time.time())}-c"
    code = rc.run(["sh", "-c", f"cat /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.max > {out}"], "100M", "0", True, unit)
    assert code == 0
    assert int(out.read_text()) == 100 * 1024 * 1024


@needs_scope
def test_command_that_kills_itself_is_reported_as_a_kill(capsys):
    """A child that sends itself SIGKILL (no memory is used up, so no kernel alert) gives 137 and the explanation."""
    unit = f"run-capped-test-{os.getpid()}-{int(time.time())}-k"
    code = rc.run([PY, "-c", "import os, signal; os.kill(os.getpid(), signal.SIGKILL)"], "100M", "0", True, unit)
    assert code == 128 + signal.SIGKILL
    assert "memory limit" in capsys.readouterr().err
    assert not rc.scope_active(unit)


def test_end_scope_clears_only_its_own_failed_unit(monkeypatch):
    calls = []
    monkeypatch.setattr(rc.subprocess, "run", lambda cmd, **kw: calls.append(cmd))
    rc.end_scope("run-capped-1-2")
    assert ["systemctl", "--user", "stop", "run-capped-1-2.scope"] in calls
    assert ["systemctl", "--user", "reset-failed", "run-capped-1-2.scope"] in calls
    assert all(c[-1] == "run-capped-1-2.scope" for c in calls)  # no pattern, no other unit


@pytest.mark.skipif(os.environ.get("SPARMVET_REAL_OOM_TEST") != "1", reason="provokes a real memory kill; set SPARMVET_REAL_OOM_TEST=1 to run it")
@needs_scope
def test_real_over_limit_kill_is_reported_and_the_failed_unit_is_cleaned(capsys):
    """WARNING: the kernel kills a process of this test (a 400 MB allocation in a 100M scope) and LOGS it; the desktop of the developer shows
    a kernel alert each time. Run it only on purpose, and tell the owner of the machine first."""
    unit = f"run-capped-test-{os.getpid()}-{int(time.time())}-m"
    code = rc.run([PY, "-c", "b = b'x' * (400 * 1024 * 1024); import time; time.sleep(5)"], "100M", "0", True, unit)
    assert code == 128 + signal.SIGKILL
    assert "memory limit" in capsys.readouterr().err
    failed = subprocess.run(["systemctl", "--user", "is-failed", f"{unit}.scope"], capture_output=True, text=True)
    assert failed.stdout.strip() != "failed", "the failed unit of the limit kill was left behind"
