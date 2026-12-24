"""SESSION-LINK-LOW-POINTS: a link never lets the app delete, move or zip a file outside the session folder, and a delete that stops midway leaves no view of a half-gone session.

# @deps
# consumes: app/modules/session_manager.py (delete_session, SessionDeleteFailed.partial), app/handlers/session_handlers.py (define_session_server), app/modules/session_import.py (import_zip),
#           app/modules/session_part.py (write_session_part)
# @end_deps
"""
from __future__ import annotations

import asyncio
import io
import os
import zipfile
from pathlib import Path

import pytest

from shiny import reactive

from app.modules.session_manager import SessionDeleteFailed, SessionImportRefused, SessionManager
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_clicks_once import KEY_A, _flush, _live, _step

posix_only = pytest.mark.skipif(os.name == "nt", reason="a link cannot be made here")
KEY = "s_20261128T100215_aaaaaa"


@pytest.fixture
def manager(tmp_path):
    made = SessionManager(tmp_path / "user")
    write_register(made, KEY, data_files(tmp_path / "data"))
    return made


@pytest.fixture
def outside(tmp_path):
    folder = tmp_path / "outside"
    folder.mkdir()
    (folder / "mine.txt").write_text("mine")
    return folder


# --- zip ---------------------------------------------------------------------------------------------------------------


@posix_only
def test_a_file_link_to_outside_the_session_folder_is_not_zipped(manager, outside):
    (manager.folder_of(KEY) / "linked.txt").symlink_to(outside / "mine.txt")
    with pytest.raises(ValueError, match="linked.txt.*link to a file outside the session folder"):
        manager.export_session_zip(KEY)


@posix_only
def test_a_file_link_that_stays_inside_the_session_folder_is_zipped(manager):
    folder = manager.folder_of(KEY)
    (folder / "real.txt").write_text("own")
    (folder / "alias.txt").symlink_to(folder / "real.txt")
    with zipfile.ZipFile(io.BytesIO(manager.export_session_zip(KEY))) as zf:
        assert zf.read(f"{KEY}/alias.txt") == b"own"


@posix_only
@pytest.mark.parametrize("writer", ["session zip", "export bundle"])
def test_a_folder_link_to_outside_the_session_folder_stops_both_writers(manager, outside, writer):
    (manager.folder_of(KEY) / "linked_folder").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="linked_folder in the session folder is a link to a folder outside the session folder, so no zip was made"):
        if writer == "session zip":
            manager.export_session_zip(KEY)
        else:
            with zipfile.ZipFile(io.BytesIO(), "w") as zf:
                manager.write_session_part(zf, KEY, prefix="bundle/session/")


@posix_only
def test_a_folder_link_that_stays_inside_the_session_folder_does_not_stop_the_zip(manager):
    folder = manager.folder_of(KEY)
    (folder / "real").mkdir()
    (folder / "real" / "own.txt").write_text("own")
    (folder / "alias").symlink_to(folder / "real", target_is_directory=True)
    with zipfile.ZipFile(io.BytesIO(manager.export_session_zip(KEY))) as zf:
        assert zf.read(f"{KEY}/real/own.txt") == b"own"


# --- Import with Replace -----------------------------------------------------------------------------------------------


@posix_only
@pytest.mark.parametrize("broken", [False, True])
def test_replace_over_a_linked_session_is_refused_and_nothing_changes(manager, tmp_path, broken):
    (manager.folder_of(KEY) / "note.txt").write_text("kept")
    data = manager.export_session_zip(KEY)
    (manager.folder_of(KEY) / "note.txt").write_text("changed since the zip")
    manager.write_t3_ghost(KEY, audit_steps=[_step("after the zip")])      # other steps, so the zip is not a duplicate
    moved = tmp_path / "another_disk"
    manager.folder_of(KEY).rename(moved)
    manager.folder_of(KEY).symlink_to(moved if not broken else tmp_path / "gone", target_is_directory=True)
    before = sorted((p.name, p.is_symlink()) for p in manager.root.iterdir())
    with pytest.raises(SessionImportRefused, match="is a link"):
        manager.import_session_zip(data, on_exists="replace")
    assert sorted((p.name, p.is_symlink()) for p in manager.root.iterdir()) == before
    assert (moved / "note.txt").read_text() == "changed since the zip"


# --- a delete that stops midway ----------------------------------------------------------------------------------------


def _fail_unlink(monkeypatch, fails):
    real = os.unlink

    def unlink(path, *a, **k):
        if fails(Path(os.fsdecode(path)).name):
            raise PermissionError(13, "the file is locked")
        return real(path, *a, **k)
    monkeypatch.setattr(os, "unlink", unlink)


def test_the_refusal_says_whether_something_is_gone(manager, monkeypatch):
    for name in ("a_first.txt", "z_locked.bin"):
        (manager.folder_of(KEY) / name).write_text("x")
    real_iterdir = Path.iterdir
    monkeypatch.setattr(Path, "iterdir", lambda self: iter(sorted(real_iterdir(self))))
    _fail_unlink(monkeypatch, lambda name: name == "z_locked.bin")
    with pytest.raises(SessionDeleteFailed) as told:
        manager.delete_session(KEY)
    assert told.value.partial


def test_nothing_gone_is_not_partial(manager, monkeypatch):
    (manager.folder_of(KEY) / "z_locked.bin").write_text("x")
    monkeypatch.setattr(Path, "iterdir", lambda self: iter([self / "z_locked.bin"]))
    _fail_unlink(monkeypatch, lambda name: name == "z_locked.bin")
    with pytest.raises(SessionDeleteFailed) as told:
        manager.delete_session(KEY)
    assert not told.value.partial


@pytest.mark.parametrize("button", ["one", "all"])
@pytest.mark.parametrize("something_gone", [True, False])
def test_the_view_leaves_a_session_that_is_half_gone(tmp_path, monkeypatch, button, something_gone):
    async def scenario():
        live = _live(tmp_path, monkeypatch)
        folder = live.manager.folder_of(KEY_A)
        for name in ("a_first.txt", "z_locked.bin"):
            (folder / name).write_text("x")
        await _flush()
        with reactive.isolate():
            live.home_state.set({**live.home_state.get(), "session_id": KEY_A, "audit_pipeline": [{"id": "n1"}]})
        real_iterdir = Path.iterdir
        order = sorted if something_gone else (lambda items: sorted(items, key=lambda p: p.name != "z_locked.bin"))
        monkeypatch.setattr(Path, "iterdir", lambda self: iter(order(real_iterdir(self))) if self == folder else real_iterdir(self))
        _fail_unlink(monkeypatch, lambda name: name == "z_locked.bin")
        if button == "all":
            live.input.set("session_delete_all_confirm", 1)
        else:
            live.input.set(f"session_delete_{KEY_A}", 1)
            await _flush(4)
            live.input.set("session_delete_one_confirm", 1)
        await _flush(6)
        with reactive.isolate():
            state = live.home_state.get()
        if something_gone:
            assert state["session_id"] == "" and state["audit_pipeline"] == [], state
        else:
            assert state["session_id"] == KEY_A and state["audit_pipeline"] == [{"id": "n1"}], state
    asyncio.run(scenario())
