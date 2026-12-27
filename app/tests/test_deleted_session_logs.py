"""A session that was deleted is not written again: its audit log and its log of the ids go with it (D-0683, D-0982).

A page that still shows the session (a second tab, or the same page) can ask for a record after the deletion: no file and no folder of it is made again, and the page says in
plain words that the session was deleted. A sessions folder that cannot be reached (a drive away) is not a deletion: nothing is written, and the page says the folder cannot be reached.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_deleted_session_logs.py -q

# @deps
# consumes: app/modules/audit_log_use.py, app/modules/id_check_run.py, app/modules/id_warning.py, app/modules/changed_elsewhere.py, app/modules/session_manager.py
# @end_deps
"""
from types import SimpleNamespace

import pytest
from shiny import ui

from app.modules import audit_log_use as U
from app.modules import session_register as sr
from app.modules.changed_elsewhere import DELETED_WORDS, refusal_words, refuse_if_changed
from app.modules.id_check_run import IdCheckRun, id_log_folder, write_id_log
from app.modules.id_warning import mark_read
from app.modules.session_manager import SessionManager
from utils.id_completion import IdReport


def _session(user):
    manager = SessionManager(user)
    register = sr.new_register("a_recipe", "0" * 64, {})
    sid = register["session_id"]
    manager.loaded(sr.write_register(manager.root / sid, register))
    return manager, sid


def _files_of(user, sid) -> list:
    return [p for p in user.rglob("*") if sid in p.name]


def _state(sid):
    return {"session_id": sid, "data_analysis_recipe_id": "a_recipe", "data_analysis_recipe_sha256": "0" * 64, "data_batch_hash": "1" * 64}


def _node():
    return {"id": "n1", "node_type": "drop_column", "params": {"column": "c"}, "place": "T:a"}


_RESULT = SimpleNamespace(version="v1", sha256="2" * 64, steps=(), nodes=(), results=(), lines=())

WRITERS = {
    "added": lambda user, sid: U.record_added(user, _state(sid), "a_recipe", [_node()], what_words=lambda n: "w", place_words="a", initials=""),
    "removed": lambda user, sid: U.record_removed(user, _state(sid), "a_recipe", [_node()], place_words=lambda n: "a", initials="", now_in_force=()),
    "not_done": lambda user, sid: U.record_not_done(user, _state(sid), "a_recipe", [_node()], place_words=lambda n: "a", initials="", not_done="not added", why="x"),
    "restored": lambda user, sid: U.record_restored(user, _state(sid), "a_recipe", 0),
    "metadata": lambda user, sid: U.record_metadata_change(user, _state(sid), "a_recipe", {}),
    "export": lambda user, sid: U.record_export(user, _state(sid), "a_recipe", [], "0" * 64, "1" * 64),
}


@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_a_record_of_a_deleted_session_makes_no_file_and_says_it_was_deleted(tmp_path, writer):
    manager, sid = _session(tmp_path)
    WRITERS["restored"](tmp_path, sid)
    assert _files_of(tmp_path, sid), "the control: a live session has its log"
    manager.delete_session(sid)      # another tab of the app
    assert not _files_of(tmp_path, sid)
    said = WRITERS[writer](tmp_path, sid)
    assert not _files_of(tmp_path, sid), "the log of a deleted session was made again"
    words = said.message if isinstance(said, U.LogResult) else said
    assert "deleted" in words
    if isinstance(said, U.LogResult):
        assert not said.written and said.damaged, "trying again cannot work"


def test_the_log_of_the_ids_of_a_deleted_session_is_not_written_again(tmp_path):
    manager, sid = _session(tmp_path)
    report = IdReport(has_metadata=False, union_count=0, tables=(), completed=True)
    run = IdCheckRun(report, (), None, text="the text")
    assert write_id_log(run, "a_recipe", "0" * 64, "1" * 64, tmp_path, sid).outcome.written
    manager.delete_session(sid)
    again = write_id_log(run, "a_recipe", "0" * 64, "1" * 64, tmp_path, sid)
    assert not _files_of(tmp_path, sid)
    assert not again.outcome.written and "deleted" in again.outcome.problem
    click = mark_read(tmp_path, sid, "a_recipe", "0" * 64, "1" * 64)      # "I have read this" on the page that still shows the warning
    assert not _files_of(tmp_path, sid)
    assert not click.written and "deleted" in click.problem


def test_a_page_that_holds_a_deleted_session_is_told_before_it_writes(tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(ui, "modal_show", lambda modal, *a, **k: shown.append(str(modal)))
    manager, sid = _session(tmp_path)
    assert not refuse_if_changed(manager, sid)
    manager.delete_session(sid)
    assert refuse_if_changed(manager, sid)
    assert "was deleted" in shown[-1]
    assert "session_load_newest" not in shown[-1], "there is no newer state of a deleted session to load"
    assert not refuse_if_changed(manager, sid, writing=False), "an export is not a write of the session: its own handler says what it makes (D-1321)"
    assert refusal_words(manager, sid, "other") == DELETED_WORDS


def test_a_sessions_folder_that_cannot_be_looked_into_is_not_called_deleted(tmp_path, monkeypatch):
    manager, sid = _session(tmp_path)

    def no_right(self, *a, **k):
        raise PermissionError(13, "Permission denied", str(self))

    monkeypatch.setattr(sr.Path, "stat", no_right)
    assert not sr.is_deleted(manager.root, sid)


def _take_the_folder_away(manager, how: str):
    manager.root.rename(manager.root.parent / "taken_away")
    if how == "a_file_in_its_place":
        manager.root.write_text("", encoding="utf-8")


@pytest.mark.parametrize("how", ["gone", "a_file_in_its_place"])
@pytest.mark.parametrize("writer", sorted(WRITERS))
def test_a_record_with_the_sessions_folder_away_is_not_written_and_not_called_deleted(tmp_path, writer, how):
    manager, sid = _session(tmp_path)
    _take_the_folder_away(manager, how)
    said = WRITERS[writer](tmp_path, sid)
    assert not [p for p in tmp_path.rglob("*log*") if p.is_file()], "a log was written"
    assert manager.root.exists() == (how == "a_file_in_its_place"), "the sessions folder was made again"
    words = said.message if isinstance(said, U.LogResult) else said
    assert "folder of the sessions cannot be reached" in words and "deleted" not in words
    assert str(tmp_path) not in words, "a path of the computer that runs the app is not shown"
    if isinstance(said, U.LogResult):
        assert not said.written and not said.damaged, "the folder may come back: trying again can work"


def test_the_checks_of_the_ids_and_the_page_say_the_folder_cannot_be_reached(tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(ui, "modal_show", lambda modal, *a, **k: shown.append(str(modal)))
    manager, sid = _session(tmp_path)
    _take_the_folder_away(manager, "gone")
    assert not sr.is_deleted(manager.root, sid)
    run = IdCheckRun(IdReport(has_metadata=False, union_count=0, tables=(), completed=True), (), None, text="the text")
    for outcome in (write_id_log(run, "a_recipe", "0" * 64, "1" * 64, tmp_path, sid).outcome, mark_read(tmp_path, sid, "a_recipe", "0" * 64, "1" * 64)):
        assert not outcome.written and "folder of the sessions cannot be reached" in outcome.problem
    assert not [p for p in tmp_path.rglob("*log*") if p.is_file()]
    assert refuse_if_changed(manager, sid)
    assert "folder of the sessions cannot be reached" in shown[-1] and "deleted" not in shown[-1]
    assert "folder of the sessions cannot be reached" in refusal_words(manager, sid, "other")
    with pytest.raises(sr.SessionsFolderAway):
        manager.export_session_zip(sid)
    assert not manager.root.exists()
