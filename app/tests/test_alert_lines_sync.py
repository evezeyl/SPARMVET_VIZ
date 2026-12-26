"""D-1395: the lines of one source in the Alerts log follow the present problems (app/shared/notices.py sync_source_lines)."""
from app.shared.notices import append_line, lines_of_space, sync_source_lines

HOME = {"ts": "10:00:00", "msg": "HOME says", "type": "info"}


def test_new_lines_are_added_with_their_source():
    out = sync_source_lines([HOME], "blueprint", [("a", "error")])
    assert out[0] == HOME and out[1]["msg"] == "a" and out[1]["src"] == "blueprint" and out[1]["type"] == "error"


def test_a_fixed_problem_line_is_removed_and_home_lines_stay():
    log = sync_source_lines([HOME], "blueprint", [("a", "error"), ("b", "warning")])
    out = sync_source_lines(log, "blueprint", [("b", "warning")])
    assert [e["msg"] for e in out] == ["HOME says", "b"]


def test_a_line_still_there_is_kept_not_written_again():
    log = sync_source_lines([], "blueprint", [("a", "error")])
    again = sync_source_lines(log, "blueprint", [("a", "error")])
    assert again == log


def test_an_empty_set_removes_all_the_lines_of_the_source_only():
    log = sync_source_lines([HOME], "blueprint", [("a", "error")]) + [{"ts": "x", "msg": "other", "type": "info", "src": "gallery"}]
    out = sync_source_lines(log, "blueprint", [])
    assert [e["msg"] for e in out] == ["HOME says", "other"]


def test_the_log_keeps_the_last_twenty():
    out = sync_source_lines([], "blueprint", [(f"m{i}", "warning") for i in range(25)])
    assert len(out) == 20 and out[-1]["msg"] == "m19"


def test_the_cap_is_per_space_and_one_space_never_pushes_out_another():
    home = [{"ts": "10:00:00", "msg": f"home{i}", "type": "info"} for i in range(20)]
    problems = [(f"m{i}", "warning") for i in range(25)]
    out = sync_source_lines(home, "blueprint", problems)
    assert out[:20] == home                                                    # HOME's 20 lines stay, however many problems BLUEPRINT has
    assert [e["msg"] for e in out[20:]] == [f"m{i}" for i in range(20)]        # BLUEPRINT has its own 20
    assert sync_source_lines(out, "blueprint", problems) == out                # no churn: nothing written on the second sync


def test_append_line_caps_one_space_only():
    log = sync_source_lines([], "blueprint", [(f"b{i}", "warning") for i in range(20)])
    for i in range(25):
        log = append_line(log, {"ts": "t", "msg": f"h{i}", "type": "info", "src": "home"})
    assert len(lines_of_space(log, "blueprint")) == 20                         # HOME's 25 lines did not push BLUEPRINT's out
    assert [e["msg"] for e in lines_of_space(log, "home")] == [f"h{i}" for i in range(5, 25)]
    assert append_line([], {"msg": "x"})[0]["msg"] == "x"                     # a line with no tag counts as HOME's


def test_each_space_sees_only_its_own_lines():
    log = [HOME, {"ts": "t", "msg": "g", "type": "info", "src": "gallery"}]
    log = sync_source_lines(log, "blueprint", [("p", "error")])
    assert [e["msg"] for e in lines_of_space(log, "home")] == ["HOME says"]    # no tag = HOME
    assert [e["msg"] for e in lines_of_space(log, "blueprint")] == ["p"]
    assert [e["msg"] for e in lines_of_space(log, "gallery")] == ["g"]
    assert lines_of_space(log, "test_lab") == []


def test_the_notifier_writes_home_lines(monkeypatch):
    from shiny import reactive
    from app.shared import notices
    monkeypatch.setattr(notices.ui, "notification_show", lambda *a, **k: None)
    log = reactive.Value([])
    with reactive.isolate():
        notices.make_notifier(log)("hello")
        assert [(e["msg"], e["src"]) for e in log.get()] == [("hello", "home")]


def test_the_server_hook_writes_the_blueprint_source_into_the_log():
    from shiny import reactive
    from app.shared.notices import make_source_alert
    log = reactive.Value([HOME])
    hook = make_source_alert(log, "blueprint")
    hook([("p", "error")])
    with reactive.isolate():
        now = log.get()
    assert [(e["msg"], e.get("src")) for e in now] == [("HOME says", None), ("p", "blueprint")]
    assert [e["msg"] for e in lines_of_space(now, "home")] == ["HOME says"]
    hook([])
    with reactive.isolate():
        assert log.get() == [HOME]


def test_server_wires_the_alert_hook_with_the_blueprint_source():
    import pathlib
    src = pathlib.Path("app/src/server.py").read_text()
    assert 'make_source_alert(notification_log, "blueprint")' in src and "alerts=_blueprint_alert" in src


def test_a_line_carries_the_key_of_its_place_and_a_line_without_one_has_none():
    out = sync_source_lines([HOME], "blueprint", [("a", "error", "table:T"), ("b", "warning", ""), ("c", "error")])
    mine = {e["msg"]: e for e in out if e.get("src") == "blueprint"}
    assert mine["a"]["key"] == "table:T"
    assert "key" not in mine["b"] and "key" not in mine["c"]
    assert "key" not in HOME


def test_the_same_text_at_another_place_is_another_line():
    log = sync_source_lines([], "blueprint", [("a", "error", "table:T")])
    out = sync_source_lines(log, "blueprint", [("a", "error", "table:U")])
    assert [e["key"] for e in out] == ["table:U"]
    assert sync_source_lines(out, "blueprint", [("a", "error", "table:U")]) == out      # still no churn


def test_the_alerts_row_is_a_button_only_for_a_blueprint_line_with_a_place():
    from app.shared.notices import BLUEPRINT_PICK_INPUT, alert_row
    line = {"ts": "t", "msg": "BLUEPRINT, error: x", "type": "error", "src": "blueprint", "key": "table:T"}
    html = str(alert_row(line, "#d62828"))
    assert "<button" in html and "spv-alert-link" in html and BLUEPRINT_PICK_INPUT in html and "table:T" in html
    assert "<button" not in str(alert_row({**line, "key": ""}, "#d62828"))                      # no place found: plain text
    assert "<button" not in str(alert_row({k: v for k, v in line.items() if k != "key"}, "#d62828"))
    assert "<button" not in str(alert_row({**line, "src": None}, "#d62828"))                    # HOME's own line is plain text
    assert "<button" not in str(alert_row({**line, "src": "home"}, "#d62828"))


def test_home_theater_filters_the_alerts_by_the_open_space():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "handlers" / "home_theater.py").read_text()
    assert 'lines_of_space(notification_log.get(), space)' in src
    assert 'safe_input(input, "sidebar_nav", frame_widths.HOME)' in src and "alert_links_on" not in src


def test_restore_brings_back_only_home_lines_and_keeps_the_live_blueprint_lines():
    from app.shared.notices import restore_home_lines
    live = [HOME, {"ts": "t", "msg": "live bp", "type": "error", "src": "blueprint"}]
    saved = [{"ts": "s", "msg": "saved home", "type": "info"},
             {"ts": "s", "msg": "old bp", "type": "error", "src": "blueprint"},
             {"ts": "s", "msg": "old gallery", "type": "info", "src": "gallery"}]
    out = restore_home_lines(live, saved)
    assert sorted(e["msg"] for e in out) == ["live bp", "saved home"]


def test_the_save_keeps_only_home_lines():
    from app.modules.audit_session_save import save_audit_session

    class SM:
        writable = True
        no_lock = False
        got = None

        def write_t3_ghost(self, **kw):
            SM.got = kw["notification_log"]

    log = [HOME, {"ts": "t", "msg": "bp", "type": "error", "src": "blueprint"}]
    assert save_audit_session({"session_id": "s1"}, SM(), log) is None
    assert SM.got == [HOME]
