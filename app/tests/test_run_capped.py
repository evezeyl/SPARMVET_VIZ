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
        if Path(f"/proc/{pid}/stat").read_text().split()[2] == "Z":
            return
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
