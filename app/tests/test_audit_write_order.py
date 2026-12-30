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
#           app/tests/test_session_panel_dependencies.py (the Session panel)
# @end_deps
"""
from unittest import mock

from shiny import reactive

from app.handlers import audit_stack, home_theater, session_handlers
from app.modules import audit_log as L
from app.modules.audit_log_use import DAMAGED_WORDS, record_added
from app.modules.session_choice import NEW_WORDS_NO_UPLOAD
from app.modules.audit_session_save import SaveRefused
from app.tests import test_audit_bin_check as B
from app.tests import test_reshuffle_audit_only as R
from app.tests import test_session_panel_dependencies as P
from app.tests import test_trial_add_dependencies as T
from app.tests.test_trial_panel_dependencies import _flush, _peek
from app.modules.app_root import app_folder
from app.tests.live_session import live_session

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
    live_session(tmp_path, SESSION)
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

def _bin(tmp_path, monkeypatch, *, stale=False, answer=None, away=False, shown=None):
    live_session(tmp_path / "user", SESSION)
    world = B.ViewWorld(tmp_path / "w")
    home = B.Home(world, monkeypatch, view="T3", mode="audit", flags=B.AUDIT, subtab="subtab_p_table", home_state={"audit_pipeline": [B.OTHER], "audit_saves_count": 0, "session_id": SESSION})
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    saved = []
    monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: saved.append(state) or answer)
    monkeypatch.setattr("app.modules.changed_elsewhere.ui.modal_show", (lambda m: shown.append(str(m))) if shown is not None else (lambda m: None))
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = stale
    manager.not_loaded.return_value = (0, 0)
    manager.deleted.return_value = False
    manager.folder_away.return_value = None
    bootloader = mock.MagicMock()
    bootloader.get_location.return_value = tmp_path / "user"
    clicks = B.Clicks()
    audit_stack.define_server(clicks, home._output, mock.MagicMock(), active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode, home_state=home.home_state,
                              session_manager=manager, notification_log=reactive.Value([]), bootloader=bootloader, open_recipe=home.open_recipe)
    if away:
        app_folder(tmp_path / "user", "sessions").rename(tmp_path / "taken_away")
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


def _asks_to_try_again(shown) -> bool:
    return len(shown) == 1 and "folder of the sessions cannot be reached" in shown[0] and "Try again" in shown[0]


def test_a_removal_with_the_sessions_folder_away_waits_with_try_again(tmp_path, monkeypatch):
    shown = []
    home, saved = _bin(tmp_path, monkeypatch, away=True, shown=shown)
    assert B.ids_in(home) == ["f1"] and saved == [] and not list((tmp_path / "user").rglob("*.jsonl"))
    assert _asks_to_try_again(shown), shown


# ── The seed of a plot ──

def _pin(tmp_path, monkeypatch, *, stale=False, answer=None, away=False, shown=None):
    monkeypatch.setattr("shiny.ui.modal_show", (lambda m: shown.append(str(m))) if shown is not None else (lambda m: None))
    saved = []
    monkeypatch.setattr(home_theater, "save_audit_session", lambda state, manager, **k: saved.append(state) or answer)
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = stale
    manager.not_loaded.return_value = (0, 0)
    manager.deleted.return_value = False
    manager.folder_away.return_value = None
    lines = []
    monkeypatch.setattr(home_theater, "record_added", lambda *a, **k: lines.append("added") or mock.Mock(written=True, message=None))
    monkeypatch.setattr(home_theater, "record_not_done", lambda *a, **k: lines.append(k["not_done"]) or mock.Mock(written=True, message=None))
    h = R.home(tmp_path, monkeypatch, "audit", pinned=False, plot="p_table", input_=R.clicks("plot_reshuffle_click_p_table", session=SESSION), session_id=SESSION, session_manager=manager)
    if away:
        app_folder(tmp_path / "user", "sessions").rename(tmp_path / "taken_away")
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


def test_a_pin_with_the_sessions_folder_away_waits_with_try_again(tmp_path, monkeypatch):
    shown = []
    pinned, lines, saved = _pin(tmp_path, monkeypatch, away=True, shown=shown)
    assert not pinned and lines == [] and saved == []
    assert _asks_to_try_again(shown), shown


# ── A damaged log: the button its notice names ──

def _write(folder, session_id):
    live_session(folder, session_id)
    return record_added(folder, {"session_id": session_id}, "r", [{"id": "d1", "node_type": "filter_row", "place": "T1:T", "params": {}, "reason": "why"}],
                        what_words=lambda n: "x", place_words="Table", initials="")


def test_the_button_a_damaged_log_names_is_in_the_session_panel_and_its_session_has_a_log_of_its_own(monkeypatch, tmp_path):
    assert _write(tmp_path, SESSION).written
    damaged = next(tmp_path.rglob("*.audit_log.jsonl"))
    damaged.write_text(damaged.read_text()[:-20])
    said = _write(tmp_path, SESSION)
    assert said.damaged and said.message.startswith(DAMAGED_WORDS) and f'Use "{NEW_WORDS_NO_UPLOAD}" in the Session panel' in said.message

    found = {}
    monkeypatch.setattr(P.render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(P.render, "download", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(session_handlers, "bootloader", mock.Mock(is_enabled=lambda flag: True, get_default_data_analysis_recipe=lambda: "r"))
    live = P.LiveInput()
    for name in ("session_import_upload", "session_delete_all_btn", "session_delete_all_confirm", "session_delete_one_confirm"):
        live.set(name, None)
    session_handlers.define_session_server(
        live, lambda fn: found.setdefault(fn.__name__, fn), mock.Mock(on_flushed=lambda fn, once=True: fn()), session_manager=P._Manager(), current_app_features=None,
        home_state=reactive.Value({**P.BASE, "session_id": SESSION}), notification_log=reactive.Value([]), session_processing_issues=reactive.Value([]), chosen_recipe=lambda: "r", safe_input=lambda i, k, d: d)
    _flush()
    with reactive.isolate():
        panel = str(found["session_management_ui"]())
    assert 'id="session_panel_new"' in panel and f">{NEW_WORDS_NO_UPLOAD}</button>" in panel, "the words of the notice are the words of the button"

    assert _write(tmp_path, "s_20261202T090000_abcdef").written, "the new session writes a log of its own"
    assert len(list(tmp_path.rglob("*.audit_log.jsonl"))) == 2
