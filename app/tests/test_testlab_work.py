"""TEST_LAB "Prepare and check files": the working copies live on disk in the app folder, not in the system's temporary folder (Eve 2026-12-20, answer 289.6).

What is asserted: the copies are in `<user folder>/SPARMVET-VIZ_APP/testlab_work/<owner and token>/`, built from the bootloader's location (never a path typed in code); the folder is gone
when the session ends; two sessions have two folders and neither sees the other's files; the start of the app removes the folder of a process that is gone and keeps a live one's;
the longest path the screen writes with the longest allowed file name stays inside the path budget of Windows (D-1165), and a longer name is refused on Windows in plain words.
Every file is invented here; nothing is written in the user's folder (the tests use a fresh state folder).

# @deps
# consumes: app/modules/testlab_work.py, app/testlab/model.py, app/src/bootloader.py, app/src/server.py, app/modules/app_root.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
from __future__ import annotations

import ast
import contextlib
import io
import tempfile
from pathlib import Path

import pytest

from app.modules import session_data, testlab_work
from app.modules.app_root import APP_ROOT_NAME, FOLDERS
from app.modules.session_manager import INTAKE_TOKEN_HEX
from app.testlab import model as model_module
from app.testlab import words
from app.testlab.model import FileRefused, PrepareModel
from app.testlab.settings import TestLabSettings
from utils import path_length

ROOT = Path(__file__).resolve().parents[2]
A = b"id\tv\nS001\t1\nT001\t2\n"


def _model(parent: Path, **extra) -> PrepareModel:
    settings = TestLabSettings(**testlab_work.settings_values(parent))
    return PrepareModel(settings.scratch_parent, scratch_prefix=settings.scratch_prefix, name_budget=settings.name_budget, **extra)


def test_the_working_copies_are_on_disk_in_the_folder_of_the_screen_and_not_in_the_system_temp_folder(tmp_path):
    work = tmp_path / APP_ROOT_NAME / testlab_work.WORK_FOLDER_KEY
    m = _model(work)
    m.add("a.tsv", A)
    assert m.scratch.parent == work and m.scratch.name.startswith(session_data.intake_owner_prefix())
    assert (m.scratch / "in" / "a.tsv").read_bytes() == A
    assert Path(tempfile.gettempdir()) not in m.scratch.parents or tmp_path in m.scratch.parents       # not the system's folder (pytest's own tmp_path may sit in it)
    m.close()


def test_the_folder_is_gone_when_the_session_ends(tmp_path):
    work = tmp_path / "w"
    m = _model(work)
    m.add("a.tsv", A)
    folder = m.scratch
    assert folder.is_dir()
    m.close()
    assert not folder.exists() and work.is_dir() and not any(work.iterdir())


def test_two_sessions_have_two_folders_and_one_cannot_see_the_files_of_the_other(tmp_path):
    work = tmp_path / "w"
    one, two = _model(work), _model(work)
    one.add("only_one.tsv", A)
    two.add("only_two.tsv", A)
    assert one.scratch != two.scratch
    assert {p.name for p in (one.scratch / "in").iterdir()} == {"only_one.tsv"}
    assert {p.name for p in (two.scratch / "in").iterdir()} == {"only_two.tsv"}
    one.close()
    assert two.scratch.is_dir() and (two.scratch / "in" / "only_two.tsv").is_file(), "ending one session leaves the other's copies"
    two.close()


def test_the_sweep_removes_the_folder_of_a_process_that_is_gone_and_keeps_a_live_one(tmp_path):
    work = tmp_path / "w"
    live = _model(work)
    dead = work / ("pzik0zj-1-" + "ab" * 6)          # the name of a folder made by a process that no longer runs (as in test_session_intake_lifecycle)
    (dead / "in").mkdir(parents=True)
    (dead / "in" / "a.tsv").write_bytes(A)
    removed = testlab_work.sweep(work)
    assert dead.name in removed and not dead.exists()                                                  # MUTATION W3 fails here
    assert live.scratch.is_dir(), "a folder of the running process is not touched"
    live.close()


def test_the_start_of_the_app_sweeps_the_folder_of_screen_too(tmp_path, monkeypatch):
    from app.src.bootloader import Bootloader
    from app.tests.fresh_user_data import with_fresh_user_data
    deployment = with_fresh_user_data("testing/deployments/local.yaml", tmp_path / "work")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", deployment)
    with contextlib.redirect_stdout(io.StringIO()):
        first = Bootloader()
    work = first.get_app_folder(testlab_work.WORK_FOLDER_KEY)
    assert work.is_dir() and work.parent.name == APP_ROOT_NAME, "the folder is made with the others, from the bootloader's location"
    left = work / ("pzik0zj-1-" + "ab" * 6) / "in"
    left.mkdir(parents=True)
    (left / "a.tsv").write_bytes(A)
    with contextlib.redirect_stdout(io.StringIO()):
        Bootloader()
    assert not any(work.iterdir()), "the start removes the working copies of an earlier run"          # MUTATION W4 fails here


def test_the_server_builds_the_settings_from_the_bootloader_location_never_from_a_path():
    tree = ast.parse((ROOT / "app" / "src" / "server.py").read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", None) == "settings_values"]
    assert calls and "get_app_folder" in ast.unparse(calls[0].args[0]) and "WORK_FOLDER_KEY" in ast.unparse(calls[0].args[0])
    assert testlab_work.WORK_FOLDER_KEY in FOLDERS


# ---- the path budget (D-1165) ---------------------------------------------------------------------------------------------------------------------------------

def test_the_token_of_the_folder_is_as_long_as_the_one_the_budget_is_measured_with():
    assert model_module.TOKEN_HEX == INTAKE_TOKEN_HEX


def test_the_longest_path_with_the_longest_allowed_name_is_within_the_budget():
    budget = testlab_work.name_budget()
    assert 20 < budget < 255, budget
    name = "n" * budget
    for folder in ("in", "out_9999"):
        relative = "/".join((APP_ROOT_NAME, testlab_work.WORK_FOLDER_KEY, testlab_work.longest_scratch_name(), folder, name))
        assert len(relative) <= path_length.USER_DATA_RELATIVE_BUDGET, (len(relative), relative)
    over = "/".join((APP_ROOT_NAME, testlab_work.WORK_FOLDER_KEY, testlab_work.longest_scratch_name(), "out_9999", "n" * (budget + 1)))
    assert len(over) > path_length.USER_DATA_RELATIVE_BUDGET, "the budget is exact: one more character is over"               # MUTATION W5 fails here


def test_on_windows_a_name_over_the_budget_is_refused_in_plain_words_and_off_windows_it_is_not(tmp_path):
    budget = testlab_work.name_budget()
    fits, too_long = "a" * (budget - 4) + ".tsv", "a" * (budget - 3) + ".tsv"
    windows = _model(tmp_path / "w1", windows=True)
    windows.add(fits, A)
    with pytest.raises(FileRefused) as raised:
        windows.add(too_long, A)
    assert str(raised.value) == words.name_too_long_for_path(too_long, budget) and str(budget) in str(raised.value) and "Windows" in str(raised.value)
    assert too_long not in {f.name for f in windows.files} and not (windows.scratch / "in" / too_long).exists()
    other = _model(tmp_path / "w2", windows=False)
    other.add(too_long, A)
    assert too_long in {f.name for f in other.files}
    windows.close()
    other.close()


def test_no_folder_is_made_until_the_first_file_is_added(tmp_path):
    work = tmp_path / "never"
    m = _model(work)
    assert not work.exists(), "a started screen with no file makes nothing on disk"
    m.close()
    assert not work.exists()
    m.add("a.tsv", A)
    assert m.scratch.is_dir()
    m.close()


def test_a_working_folder_that_cannot_be_made_refuses_the_file_in_one_plain_sentence_and_nothing_else_stops(tmp_path):
    import os
    if os.geteuid() == 0:
        pytest.skip("root can write in a read-only folder")
    parent = tmp_path / "ro"
    parent.mkdir()
    parent.chmod(0o500)
    try:
        m = _model(parent / "testlab_work")                      # the parent cannot be written: the folder cannot be made
        assert m.files == [] or list(m.files) == []             # creating the model did not fail (HOME starts)
        with pytest.raises(FileRefused) as raised:
            m.add("a.tsv", A)
        assert "working folder" in str(raised.value) and str(parent) in str(raised.value) and "\n" not in str(raised.value)    # MUTATION W6 fails here
        assert not m.files, "the refused file is not listed"
        m.close()
    finally:
        parent.chmod(0o700)


def test_the_sweep_leaves_what_is_not_a_working_folder_of_the_app_and_says_so_once(tmp_path, capsys):
    work = tmp_path / "w"
    work.mkdir()
    (work / "notes.txt").write_text("mine")
    (work / "my_folder").mkdir()
    (work / "my_folder" / "x.tsv").write_bytes(A)
    dead = work / ("pzik0zj-1-" + "cd" * 6)
    (dead / "in").mkdir(parents=True)
    removed = testlab_work.sweep(work)
    assert removed == [dead.name] and not dead.exists()
    assert (work / "notes.txt").read_text() == "mine" and (work / "my_folder" / "x.tsv").is_file()         # MUTATION W7 fails here
    out = capsys.readouterr().out
    assert out.count("[Bootloader]") == 1 and "notes.txt" in out and "my_folder" in out
