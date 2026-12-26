"""Item 665: the same session open in two tabs. Each tab has its own `SessionManager`, as in the app; neither may save over what the other wrote.

MUTATIONS: `write_t3_ghost` without `_refuse_changed` -> the two-tab, metadata-save and same-moment tests fail; without `save_lock` -> the same-moment test fails;
`ensure_register` without `_refuse_changed` -> the metadata test fails; `loaded` not called after a save -> the one-tab test fails.
"""
import hashlib
import threading
import time

import pytest

from app.modules import session_register as sr
from app.modules.audit_session_save import save_audit_session
from app.modules.changed_elsewhere import CHANGED_WORDS
from app.modules.session_manager import SessionManager, make_audit_step
from utils.id_completion import METADATA_ID

RECIPE = "r1"


def _file(folder, name, text):
    path = folder / name
    path.write_text(text)
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.fixture
def files(tmp_path):
    return {"table": _file(tmp_path, "t.tsv", "a\n1\n"), METADATA_ID: _file(tmp_path, "m1.tsv", "a\nx\n")}


def _step(value):
    return make_audit_step("filter_row", {"column": "a", "op": "gt", "value": value, "dtype": "Int64"}, f"reason {value}", place="T1:table")


def _tab(tmp_path, files):
    """A page that opens the session on these data."""
    tab = SessionManager(tmp_path / "user")
    register = tab.ensure_register(RECIPE, files)
    return tab, register["session_id"]


def _newest_values(tmp_path, sid):
    saves = SessionManager(tmp_path / "user").list_t3_ghosts(sid)
    return [s["params"]["value"] for s in saves[0]["audit_pipeline"]]


def test_the_second_tab_does_not_save_over_the_first(tmp_path, files):
    one, sid = _tab(tmp_path, files)
    two, same = _tab(tmp_path, files)
    assert same == sid and not two.changed_elsewhere(sid)
    one.write_t3_ghost(sid, [_step(1)])
    assert two.changed_elsewhere(sid) and not one.changed_elsewhere(sid)
    before = sr.read_register(one.root / sid)
    files_before = sorted((one.root / sid).rglob("audit_*.json"))
    with pytest.raises(sr.SessionChangedElsewhere):
        two.write_t3_ghost(sid, [_step(2)])
    assert sr.read_register(one.root / sid) == before and sorted((one.root / sid).rglob("audit_*.json")) == files_before
    assert save_audit_session({"session_id": sid, "audit_pipeline": [_step(2)]}, two) == "⚠️ " + CHANGED_WORDS
    two.loaded(sr.read_register(two.root / sid))      # "Load the newest state"
    two.write_t3_ghost(sid, [_step(1), _step(2)])
    assert _newest_values(tmp_path, sid) == [1, 2] and one.changed_elsewhere(sid)


def test_one_tab_and_a_restart_never_get_the_alarm(tmp_path, files):
    tab, sid = _tab(tmp_path, files)
    tab.write_t3_ghost(sid, [_step(1)])
    tab.write_t3_ghost(sid, [], from_reshuffle=True)
    tab.write_t3_ghost(sid, [_step(3)], {"p": {"random_state": 1}}, from_reshuffle=True)      # replaces the save before
    tab.write_t3_ghost(sid, [_step(3), _step(4)])
    tab.set_session_label(sid, "another name")
    tab.add_event(sid, sr.EVENT_STEPS_REAPPLIED, metadata_version=None, steps=[])
    tab.ensure_register(RECIPE, files, prefer=sid)
    assert not tab.changed_elsewhere(sid)
    again, same = _tab(tmp_path, files)      # a reload or a restart of the app: a new page over saves it did not write
    assert same == sid and not again.changed_elsewhere(sid)
    again.write_t3_ghost(sid, [_step(5)])


def test_older_metadata_are_not_written_back(tmp_path, files):
    one, sid = _tab(tmp_path, files)
    two, _ = _tab(tmp_path, files)
    newer = {**files, METADATA_ID: _file(tmp_path, "m2.tsv", "a\ny\n")}
    one.ensure_register(RECIPE, newer, prefer=sid)
    version = sr.read_register(one.root / sid)["current_metadata_version"]
    assert not one.changed_elsewhere(sid) and two.changed_elsewhere(sid)
    with pytest.raises(sr.SessionChangedElsewhere):
        two.ensure_register(RECIPE, files, prefer=sid)
    with pytest.raises(sr.SessionChangedElsewhere):
        two.write_t3_ghost(sid, [_step(1)])
    assert sr.read_register(one.root / sid)["current_metadata_version"] == version and one.list_t3_ghosts(sid) == []


def test_two_saves_at_the_same_moment_keep_one_and_refuse_the_other(tmp_path, files, monkeypatch):
    one, sid = _tab(tmp_path, files)
    two, _ = _tab(tmp_path, files)
    write = sr.update_register

    def slow(*args, **kwargs):
        time.sleep(0.3)      # the other tab arrives between the check and the write
        return write(*args, **kwargs)
    monkeypatch.setattr(sr, "update_register", slow)
    together = threading.Barrier(2)
    refused = []

    def save(tab, value):
        together.wait()
        try:
            tab.write_t3_ghost(sid, [_step(value)])
        except sr.SessionChangedElsewhere:
            refused.append(value)
    threads = [threading.Thread(target=save, args=(t, v)) for t, v in ((one, 1), (two, 2))]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    assert len(refused) == 1 and len(one.list_t3_ghosts(sid)) == 1
    assert _newest_values(tmp_path, sid) == [v for v in (1, 2) if v not in refused]


def test_a_lock_that_is_not_let_go_stops_the_save_with_a_word(tmp_path, files, monkeypatch):
    tab, sid = _tab(tmp_path, files)
    monkeypatch.setattr(sr, "SAVE_LOCK_WAIT_SECONDS", 0.2)
    with sr.save_lock(tab.root):
        with pytest.raises(TimeoutError, match="another copy of the app"):
            tab.write_t3_ghost(sid, [_step(1)])
    assert tab.list_t3_ghosts(sid) == []
    tab.write_t3_ghost(sid, [_step(1)])
