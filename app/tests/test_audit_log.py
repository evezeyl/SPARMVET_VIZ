"""The audit log (`app/modules/audit_log.py`; ledger D-0673, D-0677 to D-0679, D-0681, D-0683, D-0684, D-0688, D-0689, D-0748, D-0817): one history file per session, one record per line, a chain of hashes.

What it proves, in words a person can check:
- a record is ADDED, never rewritten; the order number and the hash of the record before come from the file as it is now, also when two writers race (no two records with one number);
- an edit in the middle, a removed record, an inserted record, or a cut line is found and named (`AuditLogError`), and a record is never added to such a log;
- the closed list of events: anything else is refused; a step that was only tried has no event;
- "who" is the initials typed, with "typed in the app, not checked", else "not recorded"; the mark reads "user verified - marked";
- the ids of the removed rows are ALL in the record, one list per place; a place with no entity id column says so;
- the view is made from the records alone: with no step it says so plainly; every step shows its fields; removed steps stay in it;
- the size warning has two levels and blocks nothing; a deleted session takes its log with it.

Mutation index (each seen failing): MUTATION L1 `append` takes the sequence number from memory, not from the file (the race test); MUTATION L2 `read` does not check the chain (the edit test);
MUTATION L3 the view drops a removed step.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_log.py -q

# @deps
# consumes: app/modules/audit_log.py, app/modules/session_manager.py (make_audit_step), app/modules/audit_add.py (stamp_added)
# doc: .claude/knowledge/decision_ledger.md (D-0679, D-0688, D-0689)
# @end_deps
"""
import contextlib
import json
import subprocess
import sys
import threading

import pytest

from app.modules import audit_log as L
from app.modules.audit_add import stamp_added
from app.modules.audit_log_use import record_added
from app.modules.session_manager import make_audit_step
from app.tests.live_session import live_session


def _node(place="T1:ResFinder", node_id="d1"):
    [n] = stamp_added([make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": 90.0, "na": "remove"}, reason="poor quality", place=place, node_id=node_id)],
                      "2026-12-01T09:00:00", "AB", [place], None)
    n["applied_at"], n["rows_before"], n["rows_after"] = "2026-12-01T09:00:00", 100, 60
    return n


def _added(log, place="T1:ResFinder", node_id="d1", ids=("S1", "S2"), initials="AB"):
    return log.append(L.EVENT_ADDED, L.step_added_record(_node(place, node_id), what_words="identity < 90", place_words=f"Table at {place}", initials=initials,
                                                         removed_ids={"column": "sample_id", "ids": list(ids), "distinct": len(ids), "why": ""}))


@pytest.fixture
def log(tmp_path):
    return L.AuditLog(L.log_path(tmp_path / "logs" / "audit_logs", "s_20261201T090000_abcdef"))


def test_records_are_added_in_order_with_a_chain_and_the_file_is_one_line_per_record(log):
    first = log.append(L.EVENT_OPENED, {"session_id": "s1"})
    second = _added(log)
    assert [first["seq"], second["seq"]] == [1, 2] and first["prev"] == "" and second["prev"] == first["hash"]
    lines = log.path.read_text().splitlines()
    assert len(lines) == 2 and all(json.loads(x)["hash"] for x in lines)
    assert [r["event"] for r in log.read()] == [L.EVENT_OPENED, L.EVENT_ADDED] and log.last_hash() == second["hash"]
    assert L.AuditLog(log.path.with_name("none.audit_log.jsonl")).read() == [] and L.AuditLog(log.path.with_name("none.audit_log.jsonl")).last_hash() == ""


def test_only_the_closed_list_of_events_is_written(log):
    with pytest.raises(ValueError):
        log.append("step_tried", {})
    assert not log.path.exists(), "a step that was only tried has no record (D-0783)"


def test_an_edit_a_removed_record_and_an_inserted_record_are_found_and_named(log):
    for i in range(3):
        _added(log, node_id=f"d{i}")
    original = log.path.read_text().splitlines()
    log.path.write_text("\n".join([original[0], original[1].replace("poor quality", "other reason"), original[2]]) + "\n")
    with pytest.raises(L.AuditLogError, match="Line 2.*changed after it was written"):
        log.read()
    log.path.write_text("\n".join([original[0], original[2]]) + "\n")
    with pytest.raises(L.AuditLogError, match="Line 2.*does not follow"):
        log.read()
    log.path.write_text("\n".join([original[0], original[0], original[1], original[2]]) + "\n")
    with pytest.raises(L.AuditLogError, match="Line 2"):
        log.read()


def test_a_cut_line_is_refused_and_nothing_is_added_to_a_log_that_was_cut(log):
    _added(log)
    text = log.path.read_text()
    log.path.write_text(text + text[:40])                       # a crash in the middle of a line
    with pytest.raises(L.AuditLogError, match="not a record"):
        log.read()
    before = log.path.read_text()
    with pytest.raises(L.AuditLogError):
        _added(log, node_id="d2")
    assert log.path.read_text() == before, "nothing was repaired and nothing was added"


def test_two_writers_never_make_two_records_with_one_number(tmp_path):
    path = L.log_path(tmp_path, "s_race")
    errors = []

    def writer(n):
        try:
            for i in range(15):
                L.AuditLog(path).append(L.EVENT_RESTORED, {"session_id": "s", "steps_in_force": i, "who_wrote": n})
        except Exception as error:      # pragma: no cover
            errors.append(error)
    threads = [threading.Thread(target=writer, args=(n,)) for n in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors
    records = L.AuditLog(path).read()                              # the chain holds: no record was lost or doubled
    assert [r["seq"] for r in records] == list(range(1, 61))


def test_who_is_the_initials_typed_or_not_recorded_and_the_mark_is_written_as_decided(log):
    typed = _added(log, initials=" AB ")
    anonymous = _added(log, node_id="d2", initials="")
    assert (typed["who"], typed["who_note"]) == ("AB", "typed in the app, not checked") and typed["marked"] == "user verified - marked"
    assert (anonymous["who"], anonymous["who_note"]) == ("not recorded", "")


def test_all_the_removed_ids_are_in_the_record_and_a_place_without_an_id_column_says_so(log):
    many = [f"S{i:05d}" for i in range(5000)]
    record = _added(log, ids=many)
    assert record["removed_ids"]["ids"] == many and record["removed_ids"]["distinct"] == 5000, "ALL of them, complete (D-0688), as one list (D-0689)"
    none = log.append(L.EVENT_ADDED, L.step_added_record(_node("T1:Other", "d9"), what_words="x", place_words="w", initials="",
                                                         removed_ids={"column": None, "ids": None, "distinct": None, "why": "no entity id column at this place"}))
    view = L.render_view(log.read())
    assert "none to write (no entity id column at this place)" in view and "and 4980 more: see audit_log.jsonl, record 1" in view and none["removed_ids"]["ids"] is None


def test_a_column_drop_lists_its_columns_and_has_no_ids(log):
    node = make_audit_step("drop_column", {"column": "overlap"}, reason="not read", place="T1:ResFinder", node_id="dd")
    fields = L.step_added_record(node, what_words="drop overlap", place_words="w", initials="AB")
    assert fields["columns_dropped"] == ["overlap"] and "removed_ids" not in fields


def test_a_short_removal_record_has_no_reason_and_names_where_the_step_is_still_written(log):
    gone, keep = _node("T1:ResFinder", "d1"), _node("T2:ResFinder", "d1")
    record = log.append(L.EVENT_REMOVED, L.step_removed_record(gone, place_words="w", initials="", now_in_force=[keep]))
    assert "reason" not in record and record["still_written_at"] == ["T2:ResFinder"] and record["who"] == "not recorded"


def test_the_view_with_no_step_says_so_plainly(log):
    log.append(L.EVENT_OPENED, {"session_id": "s1", "recipe_id": "r"})
    view = L.render_view(log.read(), session_label="Plate 12", recipe_id="r")
    assert "NO AUDIT STEP WAS APPLIED in this session" in view and "Exploration filters are for looking only" in view and "Do not edit" in view
    assert L.render_view([]).count("NO AUDIT STEP WAS APPLIED") == 1


def test_the_view_shows_every_step_with_its_state_and_a_removed_step_stays_in_it(log):
    log.append(L.EVENT_OPENED, {"session_id": "s1", "recipe_id": "r"})
    _added(log, "T1:ResFinder", "d1")
    _added(log, "T2:ResFinder", "d1")
    log.append(L.EVENT_REMOVED, L.step_removed_record(_node("T1:ResFinder", "d1"), place_words="Table at T1:ResFinder", initials="AB", now_in_force=[_node("T2:ResFinder", "d1")]))
    log.append(L.EVENT_RESTORED, {"session_id": "s1", "steps_in_force": 1})
    log.append(L.EVENT_EXPORT, {"steps_in_force": ["d1"], "recipe_sha256": "abc"})
    records = log.read()
    view = L.render_view(records, session_label="Plate 12", recipe_id="r", id_log_line="Id log: id_log.yaml, 2 warnings")
    for needle in ("STEP ADDED", "STEP REMOVED", "SESSION RESTORED", "EXPORT MADE", "LOG OPENED", "REMOVED", "in force", "user verified - marked".upper(), "Why:    poor quality", "Id log: id_log.yaml",
                   "WHAT THIS LOG CAN AND CANNOT SHOW", "Steps added: 2 (one record for each place)    removed later: 1    in force now: 1", f"Last record hash: {records[-1]['hash']}"):
        assert needle in view, needle
    assert view == L.render_view(records, session_label="Plate 12", recipe_id="r", id_log_line="Id log: id_log.yaml, 2 warnings"), "the same records give the same view"


def test_the_view_says_who_in_the_words_of_the_session_list(log):
    log.append(L.EVENT_OPENED, {"session_id": "s1", "recipe_id": "r"})
    _added(log, "T1:ResFinder", "d1", initials="")
    log.append(L.EVENT_REMOVED, L.step_removed_record(_node("T1:ResFinder", "d1"), place_words="w", initials="", now_in_force=[]))
    view = L.render_view(log.read(), session_label="Plate 12", recipe_id="r")
    assert view.count("(who: not recorded)") == 2 and "by not recorded" not in view


def test_the_size_warning_has_two_levels_and_blocks_nothing(log):
    assert L.size_line(100) == "" and L.size_level(999_999, "record") == "" and L.size_level(1_000_001, "record") == "notice" and L.size_level(10_000_001, "record") == "strong"
    assert "Audit log: 12.0 MB" in L.size_line(12_000_000) and "(some steps hold long lists of ids)" in L.size_line(12_000_000)
    assert "large (54.0 MB)" in L.size_line(54_000_000) and "nothing is left out" in L.size_line(54_000_000)
    assert "Audit log" in L.size_line(100, 2_000_000), "one long record is enough"


def test_a_deleted_session_takes_its_log_with_it_and_a_missing_log_is_no_error(tmp_path):
    folder = tmp_path / "audit_logs"
    log = L.AuditLog(L.log_path(folder, "s_one"))
    log.append(L.EVENT_OPENED, {"session_id": "s_one"})
    other = L.AuditLog(L.log_path(folder, "s_two"))
    other.append(L.EVENT_OPENED, {"session_id": "s_two"})
    assert L.delete_for_session(folder, "s_one") is True and not log.path.exists() and other.path.exists()
    assert L.delete_for_session(folder, "s_one") is False
    assert "deleted with it" in L.delete_notice("s_one")
    with pytest.raises(ValueError):
        L.log_path(folder, "")
    assert L.log_path(folder, "../x").name == "x.audit_log.jsonl", "a session id cannot leave the folder"


def test_the_optional_note_of_a_place_is_in_the_record_and_the_view_only_when_there_is_one(log):
    """D-0782 point 1: the reason is the decision's; a place may carry a note of its own. MUTATION N3 (the record drops it) fails here."""
    [with_note] = stamp_added([make_audit_step("filter_row", {"column": "identity", "op": "lt", "value": 90.0, "na": "remove"}, reason="poor quality", place="T1:ResFinder", node_id="d1")],
                              "2026-12-01T09:00:00", "AB", ["T1:ResFinder"], None, "check the join key here")
    log.append(L.EVENT_ADDED, L.step_added_record(with_note, what_words="identity < 90", place_words="Table at T1:ResFinder", initials="AB"))
    _added(log, "T2:ResFinder", "d1")
    first, second = [r for r in log.read() if r["event"] == L.EVENT_ADDED]
    assert first["place_note"] == "check the join key here" and "place_note" not in second
    view = L.render_view(log.read())
    assert view.count("Note:   check the join key here  (for this place only)") == 1 and view.count("Note:") == 1


# -- a second process holds the file (the lock has an end; a record is written once or not at all)

_HOLDER = "import fcntl, sys; h = open(sys.argv[1], 'a+b'); fcntl.flock(h, fcntl.LOCK_EX); print('held', flush=True); sys.stdin.readline()"


@contextlib.contextmanager
def _another_program_holds(path):
    holder = subprocess.Popen([sys.executable, "-c", _HOLDER, str(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        yield holder
    finally:
        holder.communicate("\n", timeout=30)


def _in_a_thread(fn):
    out = []
    thread = threading.Thread(target=lambda: out.append(fn()), daemon=True)
    thread.start()
    return thread, out


@pytest.mark.skipif(L.fcntl is None, reason="no file lock on this system")
def test_a_program_that_never_lets_go_of_the_log_does_not_keep_the_app_waiting(tmp_path, monkeypatch):
    state = {"session_id": live_session(tmp_path, "s_20261201T090000_abcdef")}

    def step():
        return record_added(tmp_path, state, "recipe", [_node()], what_words=lambda n: "identity < 90", place_words="Table", initials="AB")

    assert step() == (True, None, False)
    log = L.AuditLog(next(tmp_path.rglob("*.audit_log.jsonl")))
    before = log.path.read_bytes()
    with _another_program_holds(log.path):
        thread, out = _in_a_thread(step)
        thread.join(timeout=10)
        assert not thread.is_alive(), "the record is still waiting for the other program"
        assert not out[0].written and "another program" in out[0].message and "\n" not in out[0].message
        assert log.path.read_bytes() == before
    assert step() == (True, None, False)
    assert [r["seq"] for r in log.read()] == [1, 2, 3], "the refused record is not written later, and nothing is written twice"


@pytest.mark.skipif(L.fcntl is None, reason="no file lock on this system")
def test_a_record_that_waits_for_another_program_is_written_once_when_it_lets_go(log):
    log.append(L.EVENT_OPENED, {"session_id": "s1"})
    with _another_program_holds(log.path):
        thread, out = _in_a_thread(lambda: _added(log))
        thread.join(timeout=1)
        assert thread.is_alive(), "the record did not wait for the lock"
    thread.join(timeout=30)
    assert out and [r["event"] for r in log.read()] == [L.EVENT_OPENED, L.EVENT_ADDED]
