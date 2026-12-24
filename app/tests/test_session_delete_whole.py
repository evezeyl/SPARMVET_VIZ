"""Delete of a session that cannot be removed leaves it whole and listed (DELETE-ALL-HALF-DELETED): it is checked before
anything is removed, and the register (`session.json`) is removed last."""
from __future__ import annotations

import asyncio
import os
import stat
from pathlib import Path

import pytest

from app.modules.app_root import app_folder
from app.modules.audit_log import log_path
from app.modules.session_manager import SessionDeleteError, SessionManager
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_clicks_once import KEY_A, _flush, _live
from utils.id_log import log_path as id_log_path

KEYS = ("s_20261128T100215_aaaaaa", "s_20261128T100216_cccccc", "s_20261128T100217_eeeeee")
needs_rights = pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="a folder cannot be made read-only here")


@pytest.fixture
def manager(tmp_path):
    made = SessionManager(tmp_path / "user")
    for n, key in enumerate(KEYS):
        write_register(made, key, data_files(tmp_path / f"data{n}", main=f"sample_id\tgene\nS{n}\tblaZ\n"))
        (made.folder_of(key) / "kept").mkdir(exist_ok=True)
        (made.folder_of(key) / "kept" / "locked.bin").write_bytes(b"x")
    return made


@pytest.fixture
def read_only():
    changed = []

    def make(folder: Path):
        changed.append((folder, stat.S_IMODE(folder.stat().st_mode)))
        folder.chmod(0o500)
    yield make
    for folder, mode in changed:
        if folder.exists():
            folder.chmod(mode)


def _tree(folder: Path) -> list:
    return sorted((p.relative_to(folder).as_posix(), p.read_bytes() if p.is_file() else None) for p in folder.rglob("*"))


def _listed(manager) -> set:
    return {s["session_id"] for s in manager.list_all_sessions()}


@needs_rights
@pytest.mark.parametrize("which", ["kept", ".", "kept/deeper"])
def test_a_folder_that_cannot_be_changed_refuses_the_delete_and_leaves_all(manager, read_only, which):
    folder = manager.folder_of(KEYS[0])
    (folder / "kept" / "deeper").mkdir()
    before = _tree(folder)
    read_only(folder / which)
    with pytest.raises(OSError) as told:
        manager.delete_session(KEYS[0])
    assert str((folder / which).resolve()) in str(told.value) and "nothing of the session was deleted" in str(told.value)
    assert _tree(folder) == before and KEYS[0] in _listed(manager)


@needs_rights
def test_an_audit_log_that_cannot_be_removed_refuses_the_delete(manager, read_only):
    logs = app_folder(manager.location_4, "audit_logs")
    logs.mkdir(parents=True, exist_ok=True)
    log_path(logs, KEYS[0]).write_text("x\n")
    before = _tree(manager.folder_of(KEYS[0]))
    read_only(logs)
    with pytest.raises(OSError, match="nothing of the session was deleted"):
        manager.delete_session(KEYS[0])
    assert _tree(manager.folder_of(KEYS[0])) == before and KEYS[0] in _listed(manager)


def test_the_record_is_removed_last(manager, monkeypatch):
    removed = []
    real = os.unlink
    monkeypatch.setattr(os, "unlink", lambda path, *a, **k: (removed.append(Path(os.fsdecode(path)).name), real(path, *a, **k))[1])
    manager.delete_session(KEYS[0])
    assert removed[-1] == "session.json" and len(removed) > 2 and not manager.folder_of(KEYS[0]).exists()


def test_a_failure_in_the_middle_leaves_the_session_listed_and_deletable(manager, monkeypatch):
    real = os.unlink

    def unlink(path, *a, **k):
        if Path(os.fsdecode(path)).name == "locked.bin":
            raise PermissionError(13, "the file is locked by another program")
        return real(path, *a, **k)
    monkeypatch.setattr(os, "unlink", unlink)
    with pytest.raises(OSError) as told:
        manager.delete_session(KEYS[0])
    for words in ("may already be removed", "still in the list", "delete it again", "locked by another program"):
        assert words in str(told.value), told.value
    assert (manager.folder_of(KEYS[0]) / "session.json").is_file() and KEYS[0] in _listed(manager)
    monkeypatch.setattr(os, "unlink", real)
    manager.delete_session(KEYS[0])
    assert not manager.folder_of(KEYS[0]).exists() and KEYS[0] not in _listed(manager)


def test_a_failure_after_the_record_is_gone_does_not_say_the_session_is_listed(manager, monkeypatch):
    real = os.rmdir

    def rmdir(path, *a, **k):
        if Path(os.fsdecode(path)).name == KEYS[0]:
            raise PermissionError(13, "the folder is open in another program")
        return real(path, *a, **k)
    monkeypatch.setattr(os, "rmdir", rmdir)
    with pytest.raises(OSError) as told:
        manager.delete_session(KEYS[0])
    assert "no longer in the list" in str(told.value) and "still in the list" not in str(told.value)
    assert KEYS[0] not in _listed(manager) and str(manager.folder_of(KEYS[0])) in str(told.value)


@needs_rights
def test_delete_all_goes_on_past_a_session_it_cannot_delete(manager, read_only):
    bad = [s["session_id"] for s in manager.list_all_sessions()][1]      # the middle one of the order the panel uses
    before = _tree(manager.folder_of(bad))
    read_only(manager.folder_of(bad) / "kept")
    with pytest.raises(SessionDeleteError) as caught:
        manager.delete_all_sessions()
    assert sorted(caught.value.deleted) == sorted(set(KEYS) - {bad}) and [k for k, _ in caught.value.failed] == [bad]
    assert _listed(manager) == {bad} and _tree(manager.folder_of(bad)) == before


@pytest.mark.skipif(os.name == "nt", reason="a link to a folder cannot be made here")
def test_a_session_folder_that_is_a_link_is_refused_before_anything_is_removed(manager, tmp_path):
    moved = tmp_path / "another_disk"
    manager.folder_of(KEYS[0]).rename(moved)
    manager.folder_of(KEYS[0]).symlink_to(moved, target_is_directory=True)
    logs = [log_path(app_folder(manager.location_4, "audit_logs"), KEYS[0]), id_log_path(app_folder(manager.location_4, "id_logs"), KEYS[0])]
    for log in logs:
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text("x\n")
    before = _tree(moved)
    with pytest.raises(OSError, match="is a link to another folder, so nothing of the session was deleted"):
        manager.delete_session(KEYS[0])
    assert all(log.read_text() == "x\n" for log in logs) and _tree(moved) == before and KEYS[0] in _listed(manager)


@pytest.mark.parametrize("button", ["one", "all"])
@pytest.mark.parametrize("record_gone", [False, True])
def test_the_message_of_a_delete_that_stops_midway_does_not_contradict_itself(tmp_path, monkeypatch, button, record_gone):
    real_unlink, real_rmdir = os.unlink, os.rmdir

    def unlink(path, *a, **k):
        if not record_gone and Path(os.fsdecode(path)).name == "amr.tsv":
            raise PermissionError(13, "the file is locked")
        return real_unlink(path, *a, **k)

    def rmdir(path, *a, **k):
        if record_gone and Path(os.fsdecode(path)).name == KEY_A:
            raise PermissionError(13, "the folder is open")
        return real_rmdir(path, *a, **k)

    async def scenario():
        live = _live(tmp_path, monkeypatch)
        (live.manager.folder_of(KEY_A) / "amr.tsv").write_text("x")
        await _flush()
        monkeypatch.setattr(os, "unlink", unlink)
        monkeypatch.setattr(os, "rmdir", rmdir)
        if button == "all":
            live.input.set("session_delete_all_confirm", 1)
        else:
            live.input.set(f"session_delete_{KEY_A}", 1)
            await _flush(4)
            live.input.set("session_delete_one_confirm", 1)
        await _flush(6)
        errors = [m for t, m in live.notes if t == "error"]
        assert len(errors) == 1, live.notes
        text = errors[0]
        if record_gone:
            assert "no longer in the list" in text and "by hand" in text, text
            assert not any(w in text for w in ("still in the list", "still listed", "try again", "delete it again", "Delete All Sessions again")), text
        else:
            assert "still in the list" in text and "delete it again" in text and "no longer" not in text, text
        assert (KEY_A in {s["session_id"] for s in live.manager.list_all_sessions()}) is not record_gone
    asyncio.run(scenario())
