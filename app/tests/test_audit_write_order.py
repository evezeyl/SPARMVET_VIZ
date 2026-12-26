"""The order of a change of the audit: the page holds the newest state, the line is written in the audit log, the change is applied and saved (items 577 and 665).

What the design expects:
- a session changed somewhere else after the Try: nothing is written in the log, so no line holds the figures of older steps; after "Load the newest state" the figures of the line are
  computed on the steps the step is really added to;
- a save the writer refuses (another tab wrote between the check and the save): the page does not take the change, a second line takes the first one back, and the person is told;
- the view of the log reads the lines in the order written: a step taken back and then written again is in force, and a removal taken back leaves the step in force.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_write_order.py -q

# @deps
# consumes: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/home_theater.py, app/modules/audit_log.py, app/modules/audit_session_save.py,
#           app/tests/test_trial_add_dependencies.py, app/tests/test_audit_bin_check.py, app/tests/test_reshuffle_audit_only.py (the harnesses)
# @end_deps
"""
from unittest import mock

from shiny import reactive

from app.handlers import audit_stack, home_theater
from app.modules import audit_log as L
from app.modules.audit_session_save import SaveRefused
from app.tests import test_audit_bin_check as B
from app.tests import test_reshuffle_audit_only as R
from app.tests import test_trial_add_dependencies as T
from app.tests.test_trial_panel_dependencies import _flush, _peek

SESSION = "s_20261201T090000_abcdef"
REFUSED = SaveRefused("This session was changed somewhere else.")


def _log(folder):
    return L.AuditLog(next(folder.rglob("*.audit_log.jsonl"))).read()


def _record(event, seq, **more):
    return {"event": event, "seq": seq, "step_id": "d1", "place": "T1:T", "place_words": "Table", "hash": str(seq), "time": "2026-12-01T10:00:00", "action": "filter_row", "what": "x", **more}


def test_a_step_taken_back_and_written_again_is_in_force():
    records = [_record(L.EVENT_ADDED, 1), _record(L.EVENT_REMOVED, 2, not_done=L.NOT_ADDED), _record(L.EVENT_ADDED, 3)]
    states, not_added, removed = L._states(records)
    assert states == {1: "NOT ADDED"} and len(not_added) == 1 and removed == []


def test_a_removal_that_was_taken_back_leaves_the_step_in_force_and_a_later_one_stands():
    records = [_record(L.EVENT_ADDED, 1), _record(L.EVENT_REMOVED, 2), _record(L.EVENT_REMOVED, 3, not_done=L.NOT_REMOVED)]
    assert L._states(records)[0] == {} and L._states(records)[2] == []
    assert "STEP NOT REMOVED" in L.render_view(records) and "in force now: 1" in L.render_view(records) and "removed later: 0" in L.render_view(records)
    states, _, removed = L._states(records + [_record(L.EVENT_REMOVED, 4)])
    assert states == {1: "REMOVED"} and len(removed) == 1


def test_a_pin_taken_away_and_set_again_is_in_force():
    records = [_record(L.EVENT_ADDED, 1), _record(L.EVENT_REMOVED, 2), _record(L.EVENT_ADDED, 3)]
    assert L._states(records)[0] == {1: "REMOVED"}


# ── Confirm and add ──

def _trial(monkeypatch, tmp_path, *, stale, **kwargs):
    """A trial on the harness of `test_trial_add_dependencies`; the figures of a line say how many steps they were computed on."""
    w = T._setup(monkeypatch, user_data=tmp_path, refuses_changed=lambda: stale[0],
                 figure_field=lambda applied, tried, facts=None: {"not_computed": f"computed on {len(applied)} steps"}, extra_inputs=("session_load_newest",), **kwargs)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "session_id": SESSION})
    _flush()
    w.live.set("trial_reason_0", "poor quality")
    _flush()
    return w


def test_steps_changed_somewhere_else_after_the_try_give_no_line_and_the_later_line_counts_the_new_steps(monkeypatch, tmp_path):
    stale = [True]
    w = _trial(monkeypatch, tmp_path, stale=stale)
    T._click(w, 0, 0)
    assert T._nodes(w) == [] and w.saved == [] and not list(tmp_path.rglob("*.jsonl")), "no line with the figures of the older steps"
    other = {"id": "dec9", "place": "T1:Other", "node_type": "filter_row", "params": {}, "reason": "from the other tab"}
    stale[0] = False
    w.live.set("session_load_newest", 1)
    with reactive.isolate():
        w.home_state.set({**w.home_state.get(), "audit_pipeline": [other]})
    _flush()
    record = _peek(w.trial_state)
    assert record is not None and record.serial == 1, "tried again on the newest steps"
    w.live.set("trial_reason_1", "poor quality")
    _flush()
    T._click(w, 1, 0)
    [added] = [r for r in _log(tmp_path) if r["event"] == L.EVENT_ADDED]
    assert added["figures"] == {"not_computed": "computed on 1 steps"}


def test_a_refused_save_adds_nothing_and_takes_the_line_back(monkeypatch, tmp_path):
    asked = []
    w = _trial(monkeypatch, tmp_path, stale=[False], save_answer=REFUSED)
    T._click(w, 0, 0)
    assert T._nodes(w) == [] and _peek(w.home_state)["audit_saves_count"] == 0
    assert _peek(w.trial_state) is not None and _peek(w.pending), "the step being tried and its condition stay"
    assert [r["event"] for r in _log(tmp_path)] == [L.EVENT_OPENED, L.EVENT_ADDED, L.EVENT_REMOVED]
    assert _log(tmp_path)[-1]["not_done"] == L.NOT_ADDED
    assert any("changed somewhere else" in n for n in w.notes) and not any("Step added" in n for n in w.notes), w.notes


def test_a_save_that_failed_for_the_folder_keeps_the_step_and_its_line(monkeypatch, tmp_path):
    w = _trial(monkeypatch, tmp_path, stale=[False], save_answer="not saved: the folder cannot be written")
    T._click(w, 0, 0)
    assert len(T._nodes(w)) == 1 and [r["event"] for r in _log(tmp_path)] == [L.EVENT_OPENED, L.EVENT_ADDED]


# ── The bin ──

def _bin(tmp_path, monkeypatch, *, stale=False, answer=None):
    world = B.ViewWorld(tmp_path / "w")
    home = B.Home(world, monkeypatch, view="T3", mode="audit", flags=B.AUDIT, subtab="subtab_p_table", home_state={"audit_pipeline": [B.OTHER], "audit_saves_count": 0, "session_id": SESSION})
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    saved = []
    monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: saved.append(state) or answer)
    monkeypatch.setattr("app.modules.changed_elsewhere.ui.modal_show", lambda m: None)
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = stale
    manager.not_loaded.return_value = (0, 0)
    bootloader = mock.MagicMock()
    bootloader.get_location.return_value = tmp_path / "user"
    clicks = B.Clicks()
    audit_stack.define_server(clicks, home._output, mock.MagicMock(), active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode, home_state=home.home_state,
                              session_manager=manager, notification_log=reactive.Value([]), bootloader=bootloader, open_recipe=home.open_recipe)
    B.press(home, clicks, B.OTHER)
    return home, saved


def test_the_bin_on_a_page_that_is_behind_writes_no_line_and_removes_nothing(tmp_path, monkeypatch):
    home, saved = _bin(tmp_path, monkeypatch, stale=True)
    assert B.ids_in(home) == ["f1"] and saved == [] and not list((tmp_path / "user").rglob("*.jsonl"))


def test_a_removal_whose_save_is_refused_keeps_the_step_and_takes_the_line_back(tmp_path, monkeypatch):
    home, saved = _bin(tmp_path, monkeypatch, answer=REFUSED)
    assert B.ids_in(home) == ["f1"] and len(saved) == 1
    records = _log(tmp_path / "user")
    assert [r["event"] for r in records] == [L.EVENT_OPENED, L.EVENT_REMOVED, L.EVENT_REMOVED] and records[-1]["not_done"] == L.NOT_REMOVED


# ── The seed of a plot ──

def _pin(tmp_path, monkeypatch, *, stale=False, answer=None):
    monkeypatch.setattr("shiny.ui.modal_show", lambda m: None)
    saved = []
    monkeypatch.setattr(home_theater, "save_audit_session", lambda state, manager, **k: saved.append(state) or answer)
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = stale
    manager.not_loaded.return_value = (0, 0)
    lines = []
    monkeypatch.setattr(home_theater, "record_added", lambda *a, **k: lines.append("added") or mock.Mock(written=True, message=None))
    monkeypatch.setattr(home_theater, "record_not_done", lambda *a, **k: lines.append(k["not_done"]) or mock.Mock(written=True, message=None))
    h = R.home(tmp_path, monkeypatch, "audit", pinned=False, plot="p_table", input_=R.clicks("plot_reshuffle_click_p_table", session=SESSION), session_id=SESSION, session_manager=manager)
    with reactive.isolate():
        h.effects["_handle_reshuffle"]()
        overrides = h.home_state.get().get("plot_overrides", {})
    return "random_state" in overrides.get("subtab_p_table", {}), lines, saved


def test_a_pin_on_a_page_that_is_behind_writes_no_line(tmp_path, monkeypatch):
    pinned, lines, saved = _pin(tmp_path, monkeypatch, stale=True)
    assert not pinned and lines == [] and saved == []


def test_a_pin_whose_save_is_refused_is_not_shown_and_its_line_is_taken_back(tmp_path, monkeypatch):
    pinned, lines, saved = _pin(tmp_path, monkeypatch, answer=REFUSED)
    assert saved, "the harness saves (ghost save on)"
    assert not pinned and lines == ["added", L.NOT_ADDED]
