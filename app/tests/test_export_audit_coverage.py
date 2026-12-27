"""What an export says of each audit DECISION and of the audit log (D-0782 point 5, D-0679, D-0681): the real download generator run headless, as `test_export_audited_tables.py` runs it.

What is proved, in words a person can check:
- EVERY bundle has `audit_log.jsonl` and `audit_log.md` at its top level; with no step the view says so plainly ("NO AUDIT STEP WAS APPLIED");
- a decision written at only some of the places it was tried at is listed in README.txt, report.qmd and `audit_steps.yaml` (`decisions`) with the places written and not written and flagged PARTIAL; a decision written
  at every place is not flagged; the rows before and after at each written place are in the sentence;
- the bundle's `effective_run.yaml` carries the audit log block (the last record hash, in a block of its own);
- an applied step with no record in the log is said in the view and in the README (made before the log existed, or the log could not be written);
- with a session, the export is an event of its log and the bundle's copy holds it; the last hash in the run file is the last record of that copy.

Mutation index (each seen failing): MUTATION X1 `decisions` ignores `decision_places` (a partial decision is not flagged); MUTATION X2 the export does not write `audit_log.md` when there is no session.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_audit_coverage.py -q
"""
import json

import pytest
import yaml

from app.modules import audit_log as L
from app.modules.audit_add import stamp_added
from app.modules.audit_log_use import record_added, record_not_done, record_removed
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_export_audited_tables import export, step, world_of
from app.tests.live_session import live_session


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class _Effect:
    rows_before, rows_after, columns_before, columns_after = 40, 12, 5, 5


def _written(place, intended):
    [node] = stamp_added([step(place)], "2026-12-01T09:00:00", "AB", intended, {place: _Effect()})
    return node


def test_every_bundle_has_the_log_and_its_view_and_with_no_step_the_view_says_so(tmp_path, monkeypatch):
    members, _ = export(tmp_path, monkeypatch, [])
    assert "audit_log.jsonl" in members and "audit_log.md" in members
    view = members["audit_log.md"].decode()
    assert "NO AUDIT STEP WAS APPLIED in this session" in view and "Do not edit" in view
    readme = members["README.txt"].decode()
    assert "audit_log.jsonl, audit_log.md" in readme and "0 record(s)" in readme
    run = yaml.safe_load(members["effective_run.yaml"])
    assert run["audit_log"]["file"] == "audit_log.jsonl" and run["audit_log"]["records"] == 0 and run["audit_log"]["last_record_hash"] == ""


def test_a_decision_written_at_some_places_only_is_flagged_partial_with_the_places_not_written(tmp_path, monkeypatch):
    nodes = [_written("T1:T", ["T1:T", "T1:U"])]                       # tried at T and U, written at T only
    members, _ = export(tmp_path, monkeypatch, nodes)
    readme = members["README.txt"].decode()
    assert "written at 1 of 2 places" in readme and "40 rows before, 12 after" in readme and "places: T1: T (" in readme and "NOT written at: T1:U." in readme   # U is linked to nothing: it is no node of the graph, so HOME's namer gives its id
    assert "(tier" not in readme and "PARTIAL DECISION" in readme
    report = members["report.qmd"].decode()
    assert "PARTIAL DECISION" in report and "NOT written at" in report
    record = yaml.safe_load(members["audit_steps.yaml"])
    [decision] = record["decisions"]
    assert decision["partial"] is True and decision["written"] == ["T1:T"] and decision["not_written"] == ["T1:U"] and decision["intended"] == ["T1:T", "T1:U"]
    assert decision["rows_before_after"] == {"T1:T": [40, 12]}
    assert record["steps_by_place"][0]["decision_places"] == ["T1:T", "T1:U"] and record["steps_by_place"][0]["verified_by"] == "AB"


def test_a_decision_written_at_every_place_is_not_flagged(tmp_path, monkeypatch):
    nodes = [_written("T1:T", ["T1:T"])]
    members, _ = export(tmp_path, monkeypatch, nodes)
    readme = members["README.txt"].decode()
    assert "written at 1 of 1 place" in readme and "PARTIAL" not in readme and "NOT written" not in readme
    assert yaml.safe_load(members["audit_steps.yaml"])["decisions"][0]["partial"] is False


def test_an_applied_step_with_no_record_in_the_log_is_said_plainly(tmp_path, monkeypatch):
    members, _ = export(tmp_path, monkeypatch, [step("T1:T")])       # no session in the harness: the step has no record
    assert "have NO RECORD in this log" in members["audit_log.md"].decode()
    assert "1 applied step(s) have no record in it" in members["README.txt"].decode()
    assert not (yaml.safe_load(members["effective_run.yaml"])["audit_log"]["error"]), "a missing session is not an error of the export"


SESSION = "s_20261201T090000_abcdef"


@pytest.mark.parametrize("lines, unrecorded", [
    (["add", "remove", L.NOT_REMOVED], 0),        # a removal whose save was refused
    (["add", L.NOT_REAPPLIED], 0),                # applying the steps again was refused
    (["add", L.NOT_ADDED, "add"], 0),             # refused, then added again
    (["add", L.NOT_ADDED], 1),                    # refused and never added: the applied step has no record
])
def test_a_line_taken_back_does_not_make_an_applied_step_unrecorded(tmp_path, monkeypatch, lines, unrecorded):
    node = step("T1:T")

    def write_log(user_data, state):
        for line in lines:
            if line == "add":
                said = record_added(user_data, state, "tiny", [node], what_words=lambda n: "a filter", place_words="T1: T", initials="AB")
            elif line == "remove":
                said = record_removed(user_data, state, "tiny", [node], place_words=lambda n: "T1: T", initials="AB", now_in_force=())
            else:
                said = record_not_done(user_data, state, "tiny", [node], place_words=lambda n: "T1: T", initials="AB", not_done=line, why="refused")
            assert said.written, said.message

    members, _ = _session_export(tmp_path, monkeypatch, nodes=[node], write_log=write_log, make_world=lambda root: world_of(root, False))
    for name in ("audit_log.md", "README.txt"):
        text = members[name].decode()
        assert ("have NO RECORD" in text or "have no record" in text) is bool(unrecorded), name


def _session_export(tmp_path, monkeypatch, change_the_data=False, nodes=(), write_log=None, make_world=None):
    """Run the real download with a session; returns (members of the zip or None, the records of the LIVE log, the world)."""
    from app.modules.app_root import app_folder
    from app.tests.test_export_download_path import _change_the_data_during_the_first_build, _download_function, _run
    from app.tests.audit_export_harness import FLAGS, audit_kwargs
    from app.tests.test_export_unread_tables import Wide
    import io
    import zipfile
    world = (make_world or Wide)(tmp_path)
    kwargs = audit_kwargs(world, list(nodes))
    kwargs["home_state"].get()["session_id"] = live_session(world.root / "user", SESSION)
    if write_log:
        write_log(world.root / "user", kwargs["home_state"].get())
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, [], monkeypatch, flags=FLAGS, **kwargs)
    if change_the_data:
        _change_the_data_during_the_first_build(world, monkeypatch)
    yielded = _run(function)
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    members = {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}
    live = L.AuditLog(L.log_path(app_folder(world.root / "user", "audit_logs"), SESSION)).read()
    return members, live


def test_with_a_session_the_export_is_written_in_the_live_log_after_the_bundle_and_names_the_hash_the_copy_ends_on(tmp_path, monkeypatch):
    """The review of the audit entry redesign: `export_made` was written BEFORE the bundle was built, so an export that failed was in the log as made. Now the bundle's copy ends before its own export,
    the run file and the README name that hash, and the EXPORT MADE record of the live log names the same hash. MUTATION E1 (the record is written before the copy is read) fails here."""
    members, live = _session_export(tmp_path, monkeypatch)
    records = [json.loads(line) for line in members["audit_log.jsonl"].decode().splitlines()]
    assert [r["event"] for r in records] == [L.EVENT_OPENED], "the bundle's copy does not hold its own export"
    run = yaml.safe_load(members["effective_run.yaml"])
    assert run["audit_log"]["last_record_hash"] == records[-1]["hash"] and run["audit_log"]["records"] == 1
    assert f"Last record hash: {records[-1]['hash']}" in members["audit_log.md"].decode() and "does not hold it" in members["README.txt"].decode()
    assert "This copy ends before the export it belongs to" in members["audit_log.md"].decode()
    assert [r["event"] for r in live] == [L.EVENT_OPENED, L.EVENT_EXPORT], "the live log has it, after the bundle"
    assert live[-1]["bundle_log_last_hash"] == records[-1]["hash"] and live[-1]["prev"] == records[-1]["hash"]
    assert f"the bundle's copy of this log ends on hash {records[-1]['hash']}" in L.render_view(live)


def test_an_export_that_is_refused_is_not_in_the_log_as_made(tmp_path, monkeypatch):
    """The data changed while the bundle was built: only EXPORT_NOT_CREATED.txt is handed over, and the log of the session does not say an export was made."""
    members, live = _session_export(tmp_path, monkeypatch, change_the_data=True)
    assert list(members) == ["EXPORT_NOT_CREATED.txt"]
    assert L.EVENT_EXPORT not in [r["event"] for r in live], "MUTATION E1: written before the refusal, it would be here"


def test_the_note_of_a_place_is_in_the_steps_file_and_only_at_its_place(tmp_path, monkeypatch):
    """D-0782 point 1. MUTATION N4 (`place_step_records` drops it) fails here."""
    [noted] = stamp_added([step("T1:T", reason="keep A")], "2026-12-01T09:00:00", "AB", ["T1:T"], {"T1:T": _Effect()}, "second plate, check")
    other = _written("T1:T", ["T1:T"])
    members, _ = export(tmp_path, monkeypatch, [noted, other])
    steps = {s["id"]: s for s in yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]}
    assert steps[noted["id"]]["place_note"] == "second plate, check" and "place_note" not in steps[other["id"]]
    assert not any(n.startswith("audit_recipe/") for n in members), "D-1311: no audit recipe is written"
