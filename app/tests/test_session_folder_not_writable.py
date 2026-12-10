"""A user folder that cannot be written is a warning, not a stop (D-0581)."""
import os

import pytest

from app.modules.session_manager import SessionManager, SessionsNotWritable

pytestmark = pytest.mark.skipif(os.geteuid() == 0, reason="root ignores folder permissions, so the folder cannot be made read-only")


@pytest.fixture
def ro_folder(tmp_path):
    tmp_path.chmod(0o500)
    yield tmp_path
    tmp_path.chmod(0o700)


def _write(sm):
    return sm.ensure_register("r", {"T": {"path": "x.tsv", "sha256": "b" * 12}})


def test_unwritable_folder_does_not_stop_the_manager(ro_folder):
    sm = SessionManager(ro_folder)
    assert sm.writable is False
    assert str(ro_folder) in sm.not_writable_text()


def test_unwritable_writes_nothing_and_raises_nothing(ro_folder):
    sm = SessionManager(ro_folder)
    assert _write(sm) is None
    assert sm.write_t3_ghost("k1") is None
    assert sm.set_session_label("k1", "x") is None
    sm.delete_session("k1")
    assert sm.delete_all_sessions() == 0
    assert not (ro_folder / "SPARMVET-VIZ_APP" / "sessions").exists()


def test_unwritable_lists_empty_and_export_import_say_so(ro_folder):
    sm = SessionManager(ro_folder)
    assert sm.list_all_sessions() == []
    assert sm.scan_sessions() == ([], [])
    with pytest.raises(SessionsNotWritable):
        sm.export_session_zip("k1")
    with pytest.raises(SessionsNotWritable):
        sm.import_session_zip(b"")


def test_writable_folder_behaves_as_before(tmp_path):
    sm = SessionManager(tmp_path)
    assert sm.writable is True
    register = _write(sm)
    assert register is not None and (tmp_path / "SPARMVET-VIZ_APP" / "sessions" / register["session_id"] / "session.json").exists()
    assert [s["session_id"] for s in sm.list_all_sessions()] == [register["session_id"]]
    assert not (tmp_path / "SPARMVET-VIZ_APP" / "sessions" / ".write_probe").exists()


def test_start_warning_text_only_when_not_writable(tmp_path_factory, ro_folder):
    assert SessionManager(ro_folder).start_warning() == SessionManager(ro_folder).not_writable_text()
    assert SessionManager(tmp_path_factory.mktemp("ok")).start_warning() is None


def test_notifier_runs_isolated_outside_a_reactive_context():
    """The start warning calls the notifier in an isolated block; outside one, reading the log raises."""
    from unittest import mock

    from shiny import reactive

    from app.shared.notices import make_notifier
    log = reactive.Value([])
    with mock.patch("app.shared.notices.ui.notification_show") as show:
        with pytest.raises(RuntimeError):
            make_notifier(log)("x")
        with reactive.isolate():
            make_notifier(log)("x", type="warning")
    assert show.call_count == 2
