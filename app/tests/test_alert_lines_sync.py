"""D-1395: the lines of one source in the Alerts log follow the present problems (app/shared/notices.py sync_source_lines)."""
from app.shared.notices import sync_source_lines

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
    log = sync_source_lines([HOME], "blueprint", [("a", "error")]) + [{"ts": "x", "msg": "other", "type": "info", "src": "other"}]
    out = sync_source_lines(log, "blueprint", [])
    assert [e["msg"] for e in out] == ["HOME says", "other"]


def test_the_log_keeps_the_last_twenty():
    out = sync_source_lines([], "blueprint", [(f"m{i}", "warning") for i in range(25)])
    assert len(out) == 20 and out[-1]["msg"] == "m19"


def test_home_lines_are_never_pushed_out_by_more_than_twenty_problems():
    home = [{"ts": "10:00:00", "msg": f"home{i}", "type": "info"} for i in range(5)]
    problems = [(f"m{i}", "warning") for i in range(25)]
    out = sync_source_lines(home, "blueprint", problems)
    assert out[:5] == home and len(out) == 20
    assert [e["msg"] for e in out[5:]] == [f"m{i}" for i in range(15)]
    assert sync_source_lines(out, "blueprint", problems) == out       # no churn: nothing written on the second sync


def test_no_room_left_means_no_blueprint_line():
    home = [{"ts": "x", "msg": f"h{i}", "type": "info"} for i in range(20)]
    assert sync_source_lines(home, "blueprint", [("a", "error")]) == home


def test_the_server_hook_writes_the_blueprint_source_into_the_log():
    from shiny import reactive
    from app.shared.notices import make_source_alert
    log = reactive.Value([HOME])
    hook = make_source_alert(log, "blueprint")
    hook([("p", "error")])
    with reactive.isolate():
        now = log.get()
    assert [(e["msg"], e.get("src")) for e in now] == [("HOME says", None), ("p", "blueprint")]
    hook([])
    with reactive.isolate():
        assert log.get() == [HOME]


def test_server_wires_the_alert_hook_with_the_blueprint_source():
    import pathlib
    src = pathlib.Path("app/src/server.py").read_text()
    assert 'make_source_alert(notification_log, "blueprint")' in src and "alerts=_blueprint_alert" in src
