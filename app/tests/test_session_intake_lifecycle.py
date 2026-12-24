"""The intake folder of a view through its life (follow-ups of the W4a review, `tmpAI/reports/w4a_review.md` of the main checkout; W4a, D-1034, D-1045 point 2).

What the design expects (`app/modules/session_data.py`; each point is a test below):
- each view (browser page) has its OWN intake folder: an upload or an example-data copy of one view is never read, pruned or removed by another view (two views at once);
- when a page ends, ITS intake folder is removed and the other views' folders stay (`server.py` registers `remove_intake` on the end of the page);
- at the start of the app every intake folder of an earlier run is removed (`Bootloader` calls `clean_intake`): a file there was never part of a session;
- a deletion never leaves the sessions folder: a name that is not a session id nor a folder listed there is refused and nothing is deleted (the W4a review asked `delete_session`
  to use `folder_of`; a folder of an older version keeps its Delete, D-0312).

Mutation index (each was made once and the named test failed; the report of W4b lists the runs):
  L1 `remove_intake` removes the whole intake root                                      -> test_the_end_of_a_page_removes_its_own_intake_folder_only
  L2 `server.py` no longer registers `remove_intake` at the end of the page                -> test_the_app_registers_the_removal_of_the_intake_at_the_end_of_the_page
  L3 the start of the app no longer calls `clean_intake`                                  -> test_the_start_of_the_app_removes_the_intake_folders_of_an_earlier_run
  L4 `prune_intake` of one view removes the copies it does not read in ANY intake folder  -> test_two_views_at_once_keep_their_own_copies
  L5 `delete_session` joins the name to the sessions folder without a check                -> test_a_deletion_never_leaves_the_sessions_folder

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_intake_lifecycle.py -q
"""
from __future__ import annotations

import ast
import contextlib
import io
from pathlib import Path

import pytest

from app.modules import recipe_copy as rc
from app.modules import session_data
from app.modules.data_import_check import Candidate, apply_import
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "testing" / "data"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"
SOURCE = RAW / DEMO / "test_data_Quality_metrics_20260307_105756.tsv"


def _upload_file(tmp: Path, lines: int) -> Path:
    text = SOURCE.read_text(encoding="utf-8").splitlines(keepends=True)
    path = tmp / f"up_{lines}.tsv"
    path.write_text("".join(text[:lines + 1]), encoding="utf-8")
    return path


def _view(manager: SessionManager, tmp: Path) -> DataOrchestrator:
    """A view as `server.py` makes it, on a folder of templates WITHOUT example-data files (an upload goes through Data Import, as in W4a)."""
    templates = tmp / "templates"
    if not templates.exists():
        templates.mkdir()
        import shutil
        shutil.copy(ROOT / "testing" / "recipes" / f"{DEMO}.yaml", templates / f"{DEMO}.yaml")
        shutil.copytree(ROOT / "testing" / "recipes" / DEMO, templates / DEMO)
    return DataOrchestrator(templates, copy_opener=rc.CopyOpener(manager), intake_dir=manager.new_intake_dir())


def _upload(view: DataOrchestrator, path: Path):
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(view, DEMO, [Candidate(name=path.name, tmp_path=path, ds_id=TABLE)], view.intake_dir)
    assert out.ok, [v.error for v in out.verdicts]
    return out


def test_two_views_at_once_keep_their_own_copies(tmp_path):
    manager = SessionManager(tmp_path / "user")
    a, b = _view(manager, tmp_path), _view(manager, tmp_path)
    assert a.intake_dir != b.intake_dir and a.intake_dir.parent == b.intake_dir.parent == manager.intake_root
    _upload(a, _upload_file(tmp_path, 5))
    _upload(b, _upload_file(tmp_path, 9))
    held_a, held_b = a.session_files(DEMO)[TABLE], b.session_files(DEMO)[TABLE]
    assert held_a.path.is_relative_to(a.intake_dir) and held_b.path.is_relative_to(b.intake_dir) and held_a.sha256 != held_b.sha256
    assert a.read_source(DEMO, TABLE).collect().height == 5 and b.read_source(DEMO, TABLE).collect().height == 9, "each view reads its own upload"
    # view A prunes what it no longer reads: view B's copy is untouched (MUTATION L4 fails here)
    session_data.prune_intake(a.intake_dir, [])
    assert not held_a.path.exists() and held_b.path.is_file()


def test_the_end_of_a_page_removes_its_own_intake_folder_only(tmp_path):
    manager = SessionManager(tmp_path / "user")
    a, b = _view(manager, tmp_path), _view(manager, tmp_path)
    _upload(a, _upload_file(tmp_path, 5))
    _upload(b, _upload_file(tmp_path, 9))
    session_data.remove_intake(a.intake_dir)
    assert not a.intake_dir.exists(), "the folder of the page that ended is removed"
    assert b.session_files(DEMO)[TABLE].path.is_file(), "the other page keeps its upload"                     # MUTATION L1 fails here
    session_data.remove_intake(None)      # a view with no intake folder: nothing happens, nothing raises


def test_the_app_registers_the_removal_of_the_intake_at_the_end_of_the_page():
    """`server.py` registers, for each page, a callback at its end that removes THAT page's intake folder (the wiring is read from the source: the end of a real page is a
    browser test, `test_session_*_browser.py`)."""
    tree = ast.parse((ROOT / "app" / "src" / "server.py").read_text(encoding="utf-8"))
    found = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "on_ended"
             and any(isinstance(n, ast.Call) and getattr(n.func, "id", None) == "remove_intake" and ast.unparse(n.args[0]) == "orchestrator.intake_dir"
                     for n in ast.walk(node))]
    assert found, "server.py must remove the page's own intake folder when the page ends"                      # MUTATION L2 fails here


def test_the_start_of_the_app_removes_the_intake_folders_of_an_earlier_run(tmp_path, monkeypatch):
    from app.src.bootloader import Bootloader
    from app.tests.fresh_user_data import with_fresh_user_data
    deployment = with_fresh_user_data("testing/deployments/local.yaml", tmp_path / "work")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", deployment)
    with contextlib.redirect_stdout(io.StringIO()):
        first = Bootloader()
    intake_root = first.get_app_folder(session_data.INTAKE_FOLDER_KEY)
    left = intake_root / "pzik0zj-1-an_earlier_page" / session_data.DATA_FOLDER
    left.mkdir(parents=True)
    (left / "abc.tsv").write_text("id\n1\n", encoding="utf-8")
    (intake_root / "stray.txt").write_text("x", encoding="utf-8")
    sessions = first.get_app_folder("sessions")
    kept = sessions / "s_20261203T000000_abcdef"
    kept.mkdir(parents=True)
    (kept / "marker").write_text("a session folder is not scratch", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        Bootloader()
    assert intake_root.is_dir() and not any(intake_root.iterdir()), "every intake folder of the earlier run is removed"   # MUTATION L3 fails here
    assert (kept / "marker").is_file(), "the start removes the intake only"


def test_a_deletion_never_leaves_the_sessions_folder(tmp_path):
    manager = SessionManager(tmp_path / "user")
    manager.root.mkdir(parents=True, exist_ok=True)
    outside = tmp_path / "user" / "SPARMVET-VIZ_APP" / "logs"
    outside.mkdir(parents=True, exist_ok=True)
    (outside / "keep.txt").write_text("x", encoding="utf-8")
    for bad in ("../logs", "..", "a/b", "", "a\\b"):
        with pytest.raises(ValueError):                                                                         # MUTATION L5 fails here
            manager.delete_session(bad)
    assert (outside / "keep.txt").is_file()
    manager.delete_session("gone:already")      # a folder of the older format that is already gone: nothing to delete, nothing raised
    legacy = manager.root / "abc123def456:0011aabbccdd"      # the folder of an older version: the panel lists it as refused, with Delete (D-0312)
    legacy.mkdir()
    (legacy / "assembly.json").write_text("{}", encoding="utf-8")
    manager.delete_session(legacy.name)
    assert not legacy.exists()


def test_a_second_start_keeps_the_intake_of_a_running_process_and_removes_the_dead_ones(tmp_path):
    import os
    import subprocess
    import sys
    root = tmp_path / "session_intake"
    mine = root / (session_data.intake_owner_prefix() + "aaaaaaaaaaaa")      # owner: this test process, alive
    dead = root / "pzik0zj-1-bbbbbbbbbbbb"                                  # owner: no such process
    reused = root / (session_data.intake_owner_prefix(os.getpid(), "0") + "cccccccccccc")                           # same pid, other start time: a reused pid is not the owner
    legacy = root / "dddddddddddd"                                             # a folder of an older version has no owner
    for folder in (mine, dead, reused, legacy):
        (folder / session_data.DATA_FOLDER).mkdir(parents=True)
        (folder / session_data.DATA_FOLDER / "x.tsv").write_text("id\n1\n", encoding="utf-8")
    removed = session_data.clean_intake(root)
    assert (mine / session_data.DATA_FOLDER / "x.tsv").is_file(), "the copy of a running view is never deleted"      # MUTATION L6 fails here
    assert sorted(removed) == sorted([dead.name, reused.name, legacy.name])
    assert not dead.exists() and not reused.exists() and not legacy.exists()
    # a crashed process: its folder is removed once the process is gone
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        owned = root / (session_data.intake_owner_prefix(child.pid) + "eeeeeeeeeeee")
        owned.mkdir()
        assert session_data.clean_intake(root) == [] and owned.is_dir()
    finally:
        child.kill()
        child.wait()
    assert session_data.clean_intake(root) == [owned.name] and mine.is_dir()


def test_a_new_intake_folder_names_its_owner(tmp_path):
    manager = SessionManager(tmp_path / "user")
    folder = manager.new_intake_dir()
    assert folder.name.startswith(session_data.intake_owner_prefix())
    assert session_data.intake_owner_alive(folder.name)


class _FakeKernel:
    """A stand-in for kernel32 (the Windows branch runs here on any system)."""
    def __init__(self, handle=7, times_ok=True, low=0, high=0):
        self.handle, self.times_ok, self.low, self.high = handle, times_ok, low, high
        self.closed = []

        def open_process(access, inherit, pid):
            return self.handle
        self.OpenProcess = open_process

        def get_times(handle, created, *rest):
            created._obj.dwLowDateTime, created._obj.dwHighDateTime = self.low, self.high
            return 1 if self.times_ok else 0
        self.GetProcessTimes = get_times

        def close(handle):
            self.closed.append(handle)
            return 1
        self.CloseHandle = close


def _windows(monkeypatch, kernel, last_error=0):
    import ctypes
    monkeypatch.setattr(session_data.sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "WinDLL", lambda *a, **k: kernel, raising=False)
    monkeypatch.setattr(ctypes, "get_last_error", lambda: last_error, raising=False)
    monkeypatch.setattr(session_data.os, "kill", lambda *a: pytest.fail("os.kill terminates a process on Windows"))


def test_windows_branch_dead_process_and_unreadable_ones(monkeypatch):
    _windows(monkeypatch, _FakeKernel(handle=0), last_error=87)
    assert session_data.process_start(4242) is None                                   # no such pid: gone
    _windows(monkeypatch, _FakeKernel(handle=0), last_error=5)
    assert session_data.process_start(4242) == session_data.UNKNOWN_START             # access denied: cannot tell, the folder is kept
    assert session_data.intake_owner_alive(session_data.intake_owner_prefix(4242, "abc") + "x")


def test_windows_branch_reads_the_creation_time_and_closes_the_handle_once(monkeypatch):
    kernel = _FakeKernel(low=0x10, high=0x2)
    _windows(monkeypatch, kernel)
    filetime = (0x2 << 32) | 0x10
    assert session_data.process_start(4242) == session_data._base36(filetime // 10_000_000)
    assert kernel.closed == [7]
    failing = _FakeKernel(times_ok=False)
    _windows(monkeypatch, failing)
    assert session_data.process_start(4242) == session_data.UNKNOWN_START             # GetProcessTimes failed: only the pid is compared
    assert failing.closed == [7]


def test_windows_branch_an_unexpected_error_never_calls_os_kill(monkeypatch):
    import ctypes
    kernel = _FakeKernel()
    kernel.OpenProcess = lambda *a: (_ for _ in ()).throw(ctypes.ArgumentError("bad"))
    _windows(monkeypatch, kernel)
    assert session_data.process_start(4242) == session_data.UNKNOWN_START             # os.kill is patched to fail the test if called


def test_ps_branch_forces_the_c_locale_and_a_non_ascii_month_cannot_make_a_folder_ownerless(monkeypatch):
    import subprocess
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["env"] = kwargs["env"]
        return subprocess.CompletedProcess(cmd, 0, stdout="Do 10. M\u00e4r 2026 12:00:00\n", stderr="")
    monkeypatch.setattr(session_data.sys, "platform", "darwin")
    monkeypatch.setattr(subprocess, "run", fake_run)
    start = session_data.process_start(4242)
    assert seen["env"]["LC_ALL"] == "C"                                               # MUTATION L8 fails here
    name = session_data.intake_owner_prefix(4242, start) + "0" * 12
    assert session_data._OWNER_NAME.match(name), "a non-ASCII month must not make the folder look ownerless"       # MUTATION L9 fails here


def test_a_process_that_cannot_be_seen_keeps_its_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(session_data.sys, "platform", "linux")
    monkeypatch.setattr(session_data.Path, "read_text", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError()))   # /proc hides it (hidepid)
    monkeypatch.setattr(session_data.os, "kill", lambda pid, sig: (_ for _ in ()).throw(PermissionError()))            # but it exists
    assert session_data.process_start(4242) == session_data.UNKNOWN_START
    monkeypatch.setattr(session_data.os, "kill", lambda pid, sig: (_ for _ in ()).throw(ProcessLookupError()))        # really gone
    assert session_data.process_start(4242) is None


def test_the_start_of_the_app_leaves_an_intake_folder_that_is_a_link_and_says_so(tmp_path, monkeypatch):
    """The intake folder replaced by a link to another folder: what is in the target is not the app's own, so nothing is removed, and the start text says it once."""
    from app.src.bootloader import Bootloader
    from app.tests.fresh_user_data import with_fresh_user_data
    deployment = with_fresh_user_data("testing/deployments/local.yaml", tmp_path / "work")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", deployment)
    with contextlib.redirect_stdout(io.StringIO()):
        first = Bootloader()
    intake_root = first.get_app_folder(session_data.INTAKE_FOLDER_KEY)
    intake_root.rmdir()
    outside = tmp_path / "outside"
    (outside / "photos").mkdir(parents=True)
    (outside / "thesis.txt").write_text("mine", encoding="utf-8")
    intake_root.symlink_to(outside, target_is_directory=True)
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        Bootloader()
    assert (outside / "photos").is_dir() and (outside / "thesis.txt").read_text(encoding="utf-8") == "mine"
    assert said.getvalue().count("is a link to another folder, so it was not cleaned") == 1, said.getvalue()
