"""No line in the audit log, no audit step (item 577): a step changes a result, so without its line nobody could see later who changed it and why.

The log: several records go in together or not at all, a write that fails half way leaves the file as it was, a locked or read-only log is refused in one short try.
"Confirm and add": with no line there is no step, the trial and the reason stay, "Try again" adds it once; a step that fails after its line is taken back by a second line.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_log_first.py -q

# @deps
# consumes: app/modules/audit_log.py, app/modules/audit_log_use.py, app/modules/log_wait.py, app/handlers/trial_handlers.py, app/tests/test_trial_add_dependencies.py (the harness)
# @end_deps
"""
import errno
import os
import stat

import pytest
from shiny import reactive

from app.modules import audit_log as L
from app.modules.audit_log_use import record_added
from app.modules.audit_trial import TrialRefused
from app.modules.log_wait import LogWait
from app.tests import test_trial_add_dependencies as T
from app.tests.test_trial_panel_dependencies import _flush, _peek
from app.modules.app_root import app_folder
from app.tests.live_session import live_session

SESSION = "s_20261201T090000_abcdef"
STATE = {"session_id": SESSION}


def _node(step="dec1", place="T1:ResFinder"):
    return {"id": step, "node_type": "filter_row", "place": place, "params": {"column": "identity", "op": "lt", "value": 99.0}, "reason": "why"}


def _write(folder, nodes):
    live_session(folder, SESSION)
    return record_added(folder, STATE, "r", nodes, what_words=lambda n: "identity < 99", place_words="Table", initials="AB")


def _log(folder):
    return L.AuditLog(next(folder.rglob("*.audit_log.jsonl")))


def test_a_write_that_fails_half_way_leaves_the_log_as_it_was_and_the_next_try_adds_every_line_once(tmp_path, monkeypatch):
    assert _write(tmp_path, [_node()]).written
    log = _log(tmp_path)
    before = log.path.read_bytes()

    def full(fd):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "fsync", full)
    result = _write(tmp_path, [_node("dec2"), _node("dec2", "T2:x")])
    assert not result.written and "the disk is full" in result.message
    assert log.path.read_bytes() == before, "the lines of the failed write are taken out again"
    monkeypatch.undo()
    assert _write(tmp_path, [_node("dec2"), _node("dec2", "T2:x")]).written
    assert [(r["event"], r.get("step_id")) for r in log.read()] == [(L.EVENT_OPENED, None), (L.EVENT_ADDED, "dec1"), (L.EVENT_ADDED, "dec2"), (L.EVENT_ADDED, "dec2")]


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0, reason="the rights of a file do not stop this user")
def test_a_read_only_log_is_refused_and_works_again_when_it_is_writable(tmp_path):
    assert _write(tmp_path, [_node()]).written
    log = _log(tmp_path)
    log.path.chmod(stat.S_IRUSR)
    try:
        result = _write(tmp_path, [_node("dec2")])
        assert not result.written and "no right to write there" in result.message and "PermissionError" not in result.message
    finally:
        log.path.chmod(stat.S_IRUSR | stat.S_IWUSR)
    assert _write(tmp_path, [_node("dec2")]).written and len(log.read()) == 3


@pytest.mark.parametrize("harm", ["cut", "changed"])
def test_a_damaged_log_is_said_as_damaged_and_nothing_to_try_again_is_offered(tmp_path, monkeypatch, harm):
    assert _write(tmp_path, [_node()]).written
    log = _log(tmp_path)
    text = log.path.read_text()
    log.path.write_text(text[:-20] if harm == "cut" else text.replace("identity < 99", "identity < 98"))
    result = _write(tmp_path, [_node("dec2")])
    assert not result.written and result.damaged
    assert result.message.startswith("The audit log of this session is damaged, so no step can be added or removed in this session. Use \"Start a new session\" in the Session panel: the new session uses the same data and starts with none of the added steps.")
    shown = []
    monkeypatch.setattr("app.modules.log_wait.ui.modal_show", shown.append)
    wait = LogWait()
    wait.ask(result.message, lambda: shown.append("retried"), damaged=result.damaged)
    page = str(shown[0])
    assert "damaged" in page and "Try again" not in page and "free space" not in page and wait.take() is None


def test_a_log_cut_inside_a_letter_is_damaged_too(tmp_path):
    """A write that was cut inside å leaves bytes that are no text: trying again can never work, so it is said as damaged."""
    assert _write(tmp_path, [_node()]).written
    log = _log(tmp_path)
    log.path.write_bytes(log.path.read_bytes() + '{"who":"å'.encode("utf-8")[:-1])
    before = log.path.read_bytes()
    result = _write(tmp_path, [_node("dec2")])
    assert not result.written and result.damaged and result.message.startswith("The audit log of this session is damaged")
    with pytest.raises(L.AuditLogDamaged):
        log.read()
    with pytest.raises(L.AuditLogDamaged):
        log.append(L.EVENT_RESTORED, {"session_id": SESSION})
    assert log.path.read_bytes() == before, "nothing is added to it and nothing repaired"


def test_a_log_that_another_program_holds_is_not_called_damaged(tmp_path, monkeypatch):
    assert _write(tmp_path, [_node()]).written

    def held(*a, **k):
        raise L.AuditLogError("another program is holding the log file; no record was added to it")

    monkeypatch.setattr(L.AuditLog, "append_many", held)
    result = _write(tmp_path, [_node("dec2")])
    assert not result.written and not result.damaged and "damaged" not in result.message


def test_a_view_without_a_session_has_no_log_so_nothing_is_written(tmp_path):
    result = record_added(tmp_path, {}, "r", [_node()], what_words=lambda n: "x", place_words="Table", initials="")
    assert not result.written and "no session" in result.message


class Asked(LogWait):
    def __init__(self):
        super().__init__()
        self.problems = []

    def ask(self, problem, retry, damaged=False):
        self.problems.append(problem)
        self._retry = retry


def _setup(monkeypatch, tmp_path, wait, **kwargs):
    live_session(tmp_path, SESSION)
    w = T._setup(monkeypatch, user_data=tmp_path, log_wait=wait, **kwargs)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": SESSION})
    _flush()
    w.live.set("trial_reason_0", "poor quality")
    _flush()
    return w


def _retry(wait):
    retry = wait.take()
    with reactive.isolate():
        retry()
    _flush()


def _block_the_logs(folder):
    """A live session whose audit logs cannot be written: a file stands where their folder would be."""
    live_session(folder, SESSION)
    blocker = app_folder(folder, "audit_logs")
    blocker.parent.mkdir(parents=True, exist_ok=True)
    blocker.write_text("not a folder", encoding="utf-8")
    return blocker


def test_without_the_line_no_step_is_added_and_try_again_adds_it_once(monkeypatch, tmp_path):
    wait = Asked()
    folder = tmp_path / "user"
    blocker = _block_the_logs(folder)
    w = _setup(monkeypatch, folder, wait)
    T._click(w, 0, 0)
    assert T._nodes(w) == [] and w.saved == [] and w.fake.calls == [], "nothing of the result changed"
    record = _peek(w.trial_state)
    assert record is not None and record.places == T.PLACES, "the trial and its places stay"
    assert len(wait.problems) == 1 and "could not be written" in wait.problems[0]
    _retry(wait)
    assert T._nodes(w) == [] and len(wait.problems) == 2, "still not writable: asked again"
    blocker.unlink()
    _retry(wait)
    assert [n["place"] for n in T._nodes(w)] == ["T1:ResFinder"] and len(w.saved) == 1
    records = _log(folder).read()
    [added] = [r for r in records if r["event"] == L.EVENT_ADDED]
    node = T._nodes(w)[0]
    assert (added["step_id"], added["reason"], added["applied_at"], added["marked_at"]) == (node["id"], node["reason"], node["applied_at"], node["verified_at"]), "the line and the step are one"
    assert added["rows_before"] == 10 and added["removed_ids"]["distinct"] == 2


def test_a_second_click_after_cancel_adds_the_step(monkeypatch, tmp_path):
    wait = Asked()
    folder = tmp_path / "user"
    blocker = _block_the_logs(folder)
    w = _setup(monkeypatch, folder, wait)
    T._click(w, 0, 0)
    wait.take()                                             # Cancel
    blocker.unlink()
    assert T._nodes(w) == [] and _peek(w.trial_state) is not None and _peek(w.live._value("trial_reason_0")) == "poor quality"
    T._click(w, 0, 0)
    assert [n["place"] for n in T._nodes(w)] == ["T1:ResFinder"]


def test_with_the_sessions_folder_away_the_app_waits_and_try_again_adds_the_step(monkeypatch, tmp_path):
    wait, asked_elsewhere = Asked(), []
    folder = tmp_path / "user"
    w = _setup(monkeypatch, folder, wait, refuses_changed=lambda: bool(asked_elsewhere.append(1)))
    sessions = app_folder(folder, "sessions")
    sessions.rename(tmp_path / "taken_away")
    T._click(w, 0, 0)
    assert T._nodes(w) == [] and w.saved == [] and not list(folder.rglob("*.jsonl"))
    assert len(wait.problems) == 1 and "folder of the sessions cannot be reached" in wait.problems[0]
    assert asked_elsewhere == [], "the dialog without Try again did not come first"
    (tmp_path / "taken_away").rename(sessions)
    _retry(wait)
    assert [n["place"] for n in T._nodes(w)] == ["T1:ResFinder"] and len(w.saved) == 1


def test_a_step_that_fails_after_its_line_is_taken_back_in_the_log(monkeypatch, tmp_path):
    w = _setup(monkeypatch, tmp_path, Asked(), raises=TrialRefused("The disk of the tables is full."))
    T._click(w, 0, 0)
    assert T._nodes(w) == []
    records = _log(tmp_path).read()
    assert [r["event"] for r in records] == [L.EVENT_OPENED, L.EVENT_ADDED, L.EVENT_REMOVED]
    assert records[-1]["not_done"] == L.NOT_ADDED and "disk of the tables" in records[-1]["why"]
    view = L.render_view(records)
    assert "STEP NOT ADDED" in view and "Steps added: 0" in view and "in force now: 0" in view and "STEP REMOVED" not in view
