"""S4 review F3: a Restore writes its `restore` event and an Export writes its `export` event INTO THE REGISTER (read back from the file, not from the source text).

Mutation index (each seen failing):
  MUTATION E1  `_record_restore` does nothing
  MUTATION E2  `_record_export` does nothing

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_events_written.py -q

# @deps
# provides: test:session_events_written
# consumes: app/handlers/session_handlers.py, app/handlers/export_handlers.py, app/modules/session_manager.py
# consumed_by: CI
# doc: .claude/design/session_register.md#9c
# @end_deps
"""
from shiny import reactive

from app.modules.session_manager import SessionManager
from app.tests.register_seed import a_step
from app.tests.test_export_download_path import World, _download_function, _run
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen


def _events(manager, session_id, kind):
    return [e for e in manager.read_register(session_id).get("events", []) if e["kind"] == kind]


def test_a_restore_writes_a_restore_event_into_the_register(tmp_path, monkeypatch):
    """MUTATION E1 fails here."""
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    screen.manager.write_t3_ghost(KEY, [a_step(reason="x")], {})
    assert _events(screen.manager, KEY, "restore") == []
    screen.run("_handle_session_actions")
    events = _events(screen.manager, KEY, "restore")
    assert len(events) == 1 and events[0]["outcome"] == "restored" and "1 step" in events[0]["detail"], events


def test_a_refused_restore_writes_a_refused_event(tmp_path, monkeypatch):
    from app.tests.register_seed import data_files
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    screen.manager.write_t3_ghost(KEY, [a_step(reason="x")], {})
    with reactive.isolate():      # the view reads other main data than the session was made on: refused (G1)
        screen.home_state.set({**screen.home_state.get(), "data_files": data_files(tmp_path / "other", main="sample_id\tgene\nS7\tmecA\n")})
    screen.run("_handle_session_actions")
    events = _events(screen.manager, KEY, "restore")
    assert len(events) == 1 and events[0]["outcome"] == "refused", (events, screen.notes)


def test_an_export_writes_an_export_event_into_the_register(tmp_path, monkeypatch):
    """MUTATION E2 fails here."""
    world = World(tmp_path)
    manager = SessionManager(tmp_path / "user")
    from app.tests.register_seed import data_files, write_register
    write_register(manager, KEY, data_files(tmp_path / "files"))
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    fn = _download_function(world, view, notes, monkeypatch, home_state=reactive.Value({"session_id": KEY}), session_manager=manager)
    yielded = _run(fn)
    assert len(yielded) == 1
    events = _events(manager, KEY, "export")
    assert len(events) == 1 and events[0]["bundle"] and events[0]["data_batch_hash"] == view.data_batch_hash, (events, notes)
