"""run_group ends the WHOLE tree of programs at a timeout, at an error and at the end (the Quarto render left Chrome and deno running, 2026-12-18).

# @deps
# consumes: app/modules/program_run.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_program_run.py -q
"""
import os
import signal
import subprocess
import sys
import threading
import time

import pytest

from app.modules import program_run
from app.modules.program_run import run_group

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the check of a process by number below is POSIX only")

# A harmless fake of `quarto`: it starts a child (a sleeping python, detached from the pipes like a browser that was started), writes the child's number to a file, then sleeps itself.
PARENT = (
    "import subprocess, sys, time\n"
    "dn = subprocess.DEVNULL\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdin=dn, stdout=dn, stderr=dn)\n"
    "open(sys.argv[1], 'w').write(str(child.pid))\n"
    "time.sleep(float(sys.argv[2]))\n"
    "sys.exit(int(sys.argv[3]))\n"
)


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:   # a zombie is not running
        return "Z" not in open(f"/proc/{pid}/stat").read().split(") ")[-1][:2]
    except OSError:
        return False


def gone(pid: int, wait: float = 5.0) -> bool:
    end = time.monotonic() + wait
    while time.monotonic() < end:
        if not alive(pid):
            return True
        time.sleep(0.05)
    return False


def start(tmp_path, sleep: float, code: int = 0, **kw):
    pidfile = tmp_path / "child.pid"
    try:
        result = run_group([sys.executable, "-c", PARENT, str(pidfile), str(sleep), str(code)], **kw)
    finally:
        child = int(pidfile.read_text()) if pidfile.exists() else None
    return result, child


def test_a_timeout_ends_the_children_too(tmp_path):
    pidfile = tmp_path / "child.pid"
    with pytest.raises(subprocess.TimeoutExpired):
        run_group([sys.executable, "-c", PARENT, str(pidfile), "60", "0"], timeout=2)
    child = int(pidfile.read_text())
    assert gone(child), "the child of the program is still running after the timeout"


def test_plain_subprocess_run_leaves_the_child_which_is_the_fault(tmp_path):
    pidfile = tmp_path / "child.pid"
    with pytest.raises(subprocess.TimeoutExpired):
        subprocess.run([sys.executable, "-c", PARENT, str(pidfile), "60", "0"], capture_output=True, timeout=2)
    child = int(pidfile.read_text())
    try:
        assert alive(child), "if this fails the fault no longer shows with subprocess.run and the test above proves nothing"
    finally:
        os.kill(child, 9)


class Cancelled(BaseException):
    """Stands for what ends a wait from outside (the cancel of an export, Ctrl-C): no `Exception`, the same path as a timeout."""


def test_an_error_while_waiting_ends_the_children_too(tmp_path):
    pidfile = tmp_path / "child.pid"

    def cancel(signum, frame):
        raise Cancelled

    def send_when_started():
        # a real signal wakes the wait; `_thread.interrupt_main` does not, the exception then came only at the time limit
        while not (pidfile.exists() and pidfile.read_text()) and not done.wait(0.05):
            pass
        if not done.wait(0.5):
            signal.pthread_kill(threading.main_thread().ident, signal.SIGUSR1)

    done = threading.Event()
    before = signal.signal(signal.SIGUSR1, cancel)
    sender = threading.Thread(target=send_when_started)
    sender.start()
    began = time.monotonic()
    try:
        with pytest.raises(Cancelled):
            run_group([sys.executable, "-c", PARENT, str(pidfile), "300", "0"], timeout=120)
        assert time.monotonic() - began < 90, "the wait was not interrupted, it ran to its time limit"
    finally:
        done.set()
        sender.join()
        signal.signal(signal.SIGUSR1, before)
    assert gone(int(pidfile.read_text())), "the child is still running after the interruption"


def test_a_child_left_after_a_normal_end_ends_too_and_the_result_is_kept(tmp_path):
    result, child = start(tmp_path, sleep=1.0, code=3, timeout=20)
    assert result.returncode == 3 and result.stdout == "" and result.stderr == ""
    assert gone(child), "a program left running after the render ended"


# A program that starts one in a session of its own (out of the group, so the end of the tree does not reach it) which keeps the output pipes.
LEAVER = (
    "import subprocess, sys, time\n"
    "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(40)'], start_new_session=True)\n"
    "open(sys.argv[1], 'w').write(str(child.pid))\n"
    "time.sleep(float(sys.argv[2]))\n"
)


@pytest.mark.parametrize("own_sleep", [60, 0], ids=["the-program-still-runs", "the-program-has-ended"])
def test_a_program_that_left_the_group_and_holds_the_output_does_not_keep_the_caller_waiting(tmp_path, monkeypatch, own_sleep):
    monkeypatch.setattr(program_run, "AFTER_KILL_SECONDS", 1.0)
    pidfile = tmp_path / "child.pid"
    began = time.monotonic()
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            run_group([sys.executable, "-c", LEAVER, str(pidfile), str(own_sleep)], timeout=3)
        assert time.monotonic() - began < 15, "the wait after the time limit had no end"
    finally:
        if pidfile.exists() and alive(int(pidfile.read_text())):
            os.kill(int(pidfile.read_text()), 9)


def test_the_output_is_captured_as_text(tmp_path):
    result = run_group([sys.executable, "-c", "import sys; print('a'); sys.stderr.write('b')"], encoding="utf-8", timeout=20)
    assert result.stdout.strip() == "a" and result.stderr == "b" and result.returncode == 0


def test_a_missing_program_raises_file_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        run_group(["no_such_program_xyz"], timeout=5)
