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
    assert len(out) == 20 and out[-1]["msg"] == "m24"
