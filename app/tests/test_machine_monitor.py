"""Tests of assets/scripts/machine_monitor.py with injected readings: levels, hysteresis, one line per change, leftovers, missing files."""
import importlib.util
import os
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "assets" / "scripts" / "machine_monitor.py"
spec = importlib.util.spec_from_file_location("machine_monitor", SCRIPT)
mm = importlib.util.module_from_spec(spec)
sys.modules["machine_monitor"] = mm
spec.loader.exec_module(mm)

GB = 1024 ** 3


def readings(mem=20.0, swap=3.0, tmp=10.0, load=3.0, load5=None, **kw):
    return mm.Readings(mem_available=int(mem * GB), swap_free=int(swap * GB), tmp_pct=tmp, load1=load, load5=load if load5 is None else load5,
                       n_pytest=0, n_shiny=0, n_browsers=0, heavy="free", **kw)


def level(r, previous=mm.OK):
    return mm.judge(r, previous)[0]


# ---- levels

def test_quiet_machine_is_ok():
    assert level(readings()) == mm.OK


@pytest.mark.parametrize("kw,expected", [
    ({"mem": 7.9}, mm.WARN), ({"mem": 8.1}, mm.OK),
    ({"mem": 5.9}, mm.STOP), ({"mem": 6.1}, mm.WARN),
    ({"tmp": 50.1}, mm.WARN), ({"tmp": 49.0}, mm.OK), ({"tmp": 75.5}, mm.STOP),
    ({"load": 14.0}, mm.WARN), ({"load": 13.9}, mm.OK),
    ({"swap": 0.1}, mm.OK),  # swap alone is no alarm (zram)
    ({"load": 30.0, "load5": 4.0}, mm.OK),  # a processor peak alone is no alarm
    ({"load": 20.0, "load5": 15.0}, mm.WARN),  # a load that holds is
])
def test_each_limit(kw, expected):
    assert level(readings(**kw)) == expected


def test_the_worst_reading_decides_and_the_reasons_are_said():
    lv, why = mm.judge(readings(mem=5.0, load=15.0))
    assert lv == mm.STOP
    assert any("memory" in w for w in why) and any("load" in w for w in why)


def test_unknown_readings_are_not_counted_and_do_not_crash():
    r = mm.Readings()  # nothing could be read
    assert mm.judge(r)[0] == mm.OK
    line = mm.status_line(r, mm.OK, [])
    assert "mem_avail=unknown" in line and "heavy_lock=unknown" in line and "tmp=unknown" in line


def test_thresholds_are_in_one_place():
    t = mm.Thresholds(warn_mem_gb=30.0)
    assert mm.judge(readings(mem=20.0), mm.OK, t)[0] == mm.WARN  # the numbers come from the object, not from the code


# ---- hysteresis

def test_a_level_is_not_left_inside_the_margin():
    assert level(readings(mem=8.5), previous=mm.WARN) == mm.WARN  # above 8 GB but not by 1 GB
    assert level(readings(mem=9.2), previous=mm.WARN) == mm.OK
    assert level(readings(mem=6.5), previous=mm.STOP) == mm.STOP
    assert level(readings(mem=7.5), previous=mm.STOP) == mm.WARN  # out of STOP, still inside the WARN band


def test_no_hysteresis_going_up():
    assert level(readings(mem=7.9), previous=mm.OK) == mm.WARN
    assert level(readings(mem=3.0), previous=mm.WARN) == mm.STOP


# ---- watch: one line per change

def run_watch(series):
    it = iter(series)
    lines, samples = [], []
    mm.watch(lambda: next(it), lines.append, lambda s: None, 1.0, len(series), samples.append, 2)
    return lines, samples


def test_watch_prints_only_when_the_level_changes():
    lines, _ = run_watch([readings(), readings(), readings(mem=7.0), readings(mem=7.0), readings(mem=5.0), readings(mem=20.0)])
    assert [l.split()[0] for l in lines] == ["OK", "WARN", "STOP", "OK"]


def test_watch_does_not_flicker_at_the_limit():
    lines, _ = run_watch([readings(mem=7.9), readings(mem=8.1), readings(mem=7.9), readings(mem=8.2), readings(mem=7.8)])
    assert [l.split()[0] for l in lines] == ["WARN"]  # one line, not five


def test_watch_samples_every_n_ticks_even_without_change():
    _, samples = run_watch([readings()] * 5)
    assert len(samples) == 3  # ticks 0, 2, 4


def test_main_watch_writes_the_sample_file(tmp_path, capsys):
    target = tmp_path / "load" / "samples.txt"
    code = mm.main(["--watch", "--interval", "1", "--max-minutes", "0.05", "--sample-file", str(target), "--sample-minutes", "0.02"],
                   read=lambda: readings(), sleep=lambda s: None)
    assert code == 0
    assert target.read_text().strip()
    assert capsys.readouterr().out.count("\n") == 1  # one line: the start


# ---- exit codes

@pytest.mark.parametrize("mem,code", [(20, 0), (7, 1), (5, 2)])
def test_exit_code_follows_the_level(mem, code, capsys):
    assert mm.main([], read=lambda: readings(mem=mem)) == code
    assert capsys.readouterr().out.startswith(mm.LEVEL_NAMES[code])


# ---- leftovers

def proc(pid, cmd, cwd="/repo/main", ppid=500, parent="bash", comm="python3", rss=GB, swap=0, age=3600.0):
    return mm.ProcInfo(pid, ppid, comm, cmd, cwd, parent, rss, swap, age)


SHINY = "/repo/main/.venv/bin/python -m shiny run --port 8000 app/src/main.py"


def test_orphan_test_app_of_this_repository_is_listed():
    found = mm.find_leftovers([proc(1, SHINY, ppid=1, parent="systemd")], "/repo/main")
    assert [p.pid for p in found] == [1]


def test_app_with_a_living_parent_is_not_a_leftover():
    assert mm.find_leftovers([proc(1, SHINY)], "/repo/main") == []


def test_app_whose_folder_is_deleted_is_a_leftover_even_with_a_parent():
    found = mm.find_leftovers([proc(1, SHINY, cwd="/repo/main/.claude/worktrees/x (deleted)")], "/repo/main")
    assert len(found) == 1


def test_orphan_of_another_repository_is_not_listed():
    assert mm.find_leftovers([proc(1, SHINY, cwd="/other/project", ppid=1, parent="systemd")], "/repo/main") == []


def test_worktree_below_the_repository_counts():
    found = mm.find_leftovers([proc(1, SHINY, cwd="/repo/main/.claude/worktrees/x", ppid=1, parent="systemd")], "/repo/main")
    assert len(found) == 1


def test_plain_python_or_pytest_orphans_are_not_listed():
    assert mm.find_leftovers([proc(1, "/repo/main/.venv/bin/python -m pytest app/tests", ppid=1, parent="systemd")], "/repo/main") == []


def test_orphan_headless_browser_is_listed_by_its_playwright_path():
    cmd = "/home/u/.cache/ms-playwright/chromium-1/chrome --headless --no-sandbox"
    found = mm.find_leftovers([proc(1, cmd, cwd="/home/u", ppid=1, parent="systemd", comm="chrome")], "/repo/main")
    assert len(found) == 1


def test_leftover_lines_say_they_stop_nothing():
    text = "\n".join(mm.leftover_lines([proc(7, SHINY, ppid=1, parent="systemd", rss=GB // 2, swap=GB // 2)]))
    assert "pid 7" in text and "1.00GB" in text and "nothing was stopped" in text
    assert mm.leftover_lines([]) == ["no leftovers"]


def test_leftovers_mode_never_kills(monkeypatch, capsys):
    killed = []
    monkeypatch.setattr(os, "kill", lambda *a: killed.append(a))
    mm.main(["--leftovers", "--repo-root", "/repo/main"], procs=lambda: [proc(1, SHINY, ppid=1, parent="systemd")])
    assert killed == [] and "pid 1" in capsys.readouterr().out


# ---- classification of processes

def test_process_kinds():
    assert mm.is_pytest(proc(1, "/x/.venv/bin/python -m pytest app/tests -q"))
    assert not mm.is_pytest(proc(1, "/usr/bin/vim pytest.ini", comm="vim"))
    assert mm.is_shiny_app(proc(1, SHINY))
    assert not mm.is_shiny_app(proc(1, "/usr/bin/vim shiny.txt", comm="vim"))
    assert mm.is_headless_browser(proc(1, "chrome --headless=new", comm="chrome"))
    assert not mm.is_headless_browser(proc(1, "brave --profile x", comm="brave"))


# ---- missing files, the watchdog log, the lock

def test_missing_proc_and_files_are_said_not_crashes(tmp_path):
    assert mm.read_meminfo(str(tmp_path)) == {}
    assert mm.read_loads(str(tmp_path)) == (None, None)
    assert mm.read_processes(str(tmp_path / "nope")) == []
    assert mm.read_watchdog_max_mem(tmp_path / "no.log") is None


def stamp(epoch):
    return time.strftime("%a %b %d %I:%M:%S %p CET %Y", time.localtime(epoch))


def test_watchdog_max_mem_of_the_last_30_minutes(tmp_path):
    now = time.time()
    log = tmp_path / "freeze.log"
    rows = []
    for ago_min, mem in [(90, 99), (20, 88), (5, 93), (1, 86)]:
        rows.append(f"--- LOAD DETECTED: {stamp(now - ago_min * 60)} ---\nCPU: 10% | IO-WAIT: 0% | MEM: {mem}%\nTop Processes (CPU/MEM):\n")
    log.write_text("".join(rows))
    assert mm.read_watchdog_max_mem(log, now=now) == 93  # the 99 is 90 minutes old
    assert mm.read_watchdog_max_mem(log, now=now + 3 * 3600) is None  # nothing recent


def test_watchdog_log_with_a_strange_date_is_ignored(tmp_path):
    log = tmp_path / "f.log"
    log.write_text("--- LOAD DETECTED: garbage ---\nCPU: 1% | MEM: 99%\n")
    assert mm.read_watchdog_max_mem(log) is None


def test_heavy_lock_free_and_held(tmp_path):
    lock = tmp_path / "lock"
    assert mm.read_heavy_holder(lock) == "free"
    fcntl = pytest.importorskip("fcntl")
    handle = open(lock, "a+")
    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
    lock.write_text('{"pid": 42, "started": "t0", "folder": "/w"}')
    try:
        holder = mm.read_heavy_holder(lock)
        assert "pid 42" in holder and "/w" in holder
    finally:
        handle.close()


def test_repo_root_of_a_worktree_is_the_main_checkout():
    assert mm.repo_root_of(Path("/repo/main/.claude/worktrees/w1/assets/scripts/machine_monitor.py")) == "/repo/main"
    assert mm.repo_root_of(Path("/repo/main/assets/scripts/machine_monitor.py")) == "/repo/main"


def test_help_runs():
    import subprocess
    out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert out.returncode == 0 and "--leftovers" in out.stdout
