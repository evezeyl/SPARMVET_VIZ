"""The metadata update of a session, second round (S7; Eve's answers of 2026-12-02, ledger D-1017 to D-1019).

- D-1018: a data table that reads the metadata FILE counts as metadata for the identity of a session (identity by file, D-0969): in the demo recipe `QA_year_types` and
  `QA_aggregated_no_key` read the metadata file, so a metadata upload there is an UPDATE of the same session, not a new session, and those tables read the new version.
- D-1019: the rule of the ids as built (a new id, or an id only the earlier metadata held, refuses the file; ids of the data it leaves out are allowed, NOT complete); the FIRST
  metadata of a session that had none is checked by the same rule; the audit log records the steps set aside or back.
- D-1017: a change of the metadata the session reads is never silent: the register and the audit log record which version, why and what it changes (the tables built again;
  the steps re-measured, set aside or back), and the user is told in one plain line, also when a file has the bytes of an earlier version.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_metadata_update_identity.py -q
"""
import contextlib
import hashlib
import io
from pathlib import Path

import pytest

from app.modules import audit_log as L
from app.modules import audit_log_use
from app.modules import data_import_session as dis
from app.modules import metadata_update as mu
from app.modules import session_register as sr
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_import_check import Candidate, check_candidates
from app.modules.session_data import session_files_of_register
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import files_now
from app.tests.test_metadata_update import META, World
from app.tests.live_session import live_session

ROOT = Path(__file__).resolve().parents[2]
DEMO = "1_test_data_ST22_dummy"
DEMO_META = ROOT / "testing" / "data" / DEMO / "test_metadata_20260307_105756.tsv"
QA_TABLES = ["QA_aggregated_no_key", "QA_year_types"]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def demo(tmp_path):
    orch = DataOrchestrator(ROOT / "testing" / "recipes")
    return orch


def _upload(tmp_path, text: str, name: str = "metadata_v2.tsv") -> Candidate:
    path = tmp_path / name
    path.write_text(text)
    return Candidate(name=name, tmp_path=path, ds_id="metadata_schema")


def _demo_changed_text() -> str:
    lines = DEMO_META.read_text().splitlines(keepends=True)
    assert "\tLayer\t" in lines[1], "the first sample is a layer: the change below must change something"
    return lines[0] + lines[1].replace("\tLayer\t", "\tBroiler\t") + "".join(lines[2:])


# -- D-1018: the tables that read the metadata file are metadata for the identity ------------------------------------------------------------------------------------

def test_the_demo_tables_that_read_the_metadata_file_are_not_main_data(demo):
    with contextlib.redirect_stdout(io.StringIO()):
        files = files_now(demo, DEMO)
    assert set(QA_TABLES) <= set(files)
    assert not set(QA_TABLES) & set(sr.main_tables(files)), "identity by file (D-0969, D-1018)"
    assert sr.metadata_tables(files) == QA_TABLES
    reg = sr.new_register(DEMO, "r", files)
    assert not set(QA_TABLES) & set(reg["main_data"]["files"]) and reg["metadata_versions"][0]["tables"] == QA_TABLES


def test_a_metadata_upload_of_the_demo_is_an_update_of_the_same_session_not_a_new_one(demo, tmp_path):
    candidate = _upload(tmp_path, _demo_changed_text())
    with contextlib.redirect_stdout(io.StringIO()):
        (verdict,) = check_candidates(demo, DEMO, [candidate])
        files = files_now(demo, DEMO)
    assert verdict.ok, verdict.error
    impact = dis.import_impact(files, [verdict], dis.hashes_of_uploads([verdict]), recipe_id=DEMO)
    assert not impact.asks and not impact.new_session, "no dialog of a new session (S8)"


def test_the_rule_of_the_ids_applies_to_the_demo_metadata(demo, tmp_path):
    lines = DEMO_META.read_text().splitlines(keepends=True)
    new_id = _upload(tmp_path, "".join(lines) + "99999999\tBroiler\t2024\tNorway\n")
    with contextlib.redirect_stdout(io.StringIO()):
        (verdict,) = check_candidates(demo, DEMO, [new_id])
    assert not verdict.ok and "'99999999'" in verdict.error


def test_a_restore_reads_the_tables_that_read_the_metadata_from_the_same_copy():
    files = {"A": {"path": "A.tsv", "sha256": "aaa"}, "metadata_schema": {"path": "m.tsv", "sha256": "mmm"}, "QA": {"path": "m.tsv", "sha256": "mmm"}}
    reg = sr.new_register("w", "r", files)
    intake = {"metadata_schema": {"sha256": "m2", "copy_path": "data/m2.tsv", "original_name": "m_v2.tsv", "source": sr.SOURCE_UPLOADED},
              "QA": {"sha256": "m2", "copy_path": "data/m2.tsv", "original_name": "m_v2.tsv", "source": sr.SOURCE_UPLOADED}}
    after = {**files, "metadata_schema": {"path": "x", "sha256": "m2"}, "QA": {"path": "x", "sha256": "m2"}}
    assert sr.main_data_hash_of(after) == reg["main_data"]["data_hash"], "the same session"
    assert sr.note_metadata(reg, after, intake=intake) and reg["current_metadata_version"] == "m2"
    mapping = session_files_of_register(reg, Path("/session"))
    assert mapping["QA"].sha256 == mapping["metadata_schema"].sha256 == "m2"


# -- D-1019 (Open 4): the first metadata of a session that had none ---------------------------------------------------------------------------------------------------

def test_the_first_metadata_of_a_session_that_had_none_is_checked_by_the_same_rule(tmp_path):
    world = World(tmp_path)
    world.meta.unlink()
    (new_id,) = world.check(world.upload(META + "s9\tNO\t2009\n"))
    assert not new_id.ok and "'s9'" in new_id.error
    without_s3 = "".join(line for line in META.splitlines(keepends=True) if not line.startswith(("s3", "s4")))
    (partial,) = world.check(world.upload(without_s3))
    assert partial.ok and "NOT complete" in partial.warnings[0]


# -- D-1017: a change of the metadata is never silent ---------------------------------------------------------------------------------------------------------------

def _files(sha):
    return {"A": {"path": "A.tsv", "sha256": "aaa"}, "metadata_schema": {"path": "meta.tsv", "sha256": sha}, "QA": {"path": "meta.tsv", "sha256": sha}}


def test_back_to_the_bytes_of_an_earlier_version_is_an_event_with_why_and_what_it_changes():
    reg = sr.new_register("w", "r", _files("one"))
    sr.note_metadata(reg, _files("two"), source=sr.SOURCE_UPLOADED)
    first = reg["events"][-1]
    assert first["why"] and first["tables_rebuilt"] == ["metadata_schema", "QA"] and not first.get("same_bytes_as")
    sr.note_metadata(reg, _files("one"), source=sr.SOURCE_RECIPE_PATH)
    back = reg["events"][-1]
    assert (back["from"], back["to"], back["same_bytes_as"]) == ("m2", "m1", "m1")
    assert "same bytes" in back["why"] and "place the recipe reads" in back["why"]
    line = mu.metadata_change_line(back)
    assert "m1" in line and "same bytes" in line and "QA" in line and "\n" not in line


def test_the_audit_log_records_the_metadata_change_and_the_steps_applied_again(tmp_path):
    state = {"session_id": "s_20261202T100000_abc123", "data_analysis_recipe_sha256": "r", "data_batch_hash": "d"}
    event = {"from": "m1", "to": "m2", "new_sha256": "two", "why": "uploaded in Data Import", "tables_rebuilt": ["metadata_schema"]}
    live_session(tmp_path, state["session_id"])
    assert audit_log_use.record_metadata_change(tmp_path, state, "w", event) is None
    result = mu.ReapplyResult(nodes=[], outcomes=[mu.StepOutcome("d1", "T1:A", mu.SET_ASIDE_STATE, None, (4, 2), "cannot run"),
                                                  mu.StepOutcome("d2", "T1:A", mu.BACK_STATE, (4, 3), None, "")], version="m2", sha256="two")
    assert audit_log_use.record_steps_reapplied(tmp_path, state, "w", result) is None
    log = audit_log_use.log_of(tmp_path, state, "w")
    kinds = [r["event"] for r in log.read()]
    assert kinds == [L.EVENT_OPENED, L.EVENT_METADATA, L.EVENT_REAPPLIED]
    view = L.render_view(log.read())
    assert "METADATA CHANGED" in view and "m1 -> m2" in view and "STEPS APPLIED AGAIN" in view and "SET ASIDE" in view and "BACK" in view


def test_the_session_manager_hands_the_change_to_home_to_tell_and_log(tmp_path):
    from app.modules.session_manager import SessionManager
    manager = SessionManager(tmp_path / "user")
    reg = manager.ensure_register("w", _files("one"))
    assert manager.metadata_change is None, "a new session is not a change"
    manager.ensure_register("w", _files("two"), prefer=reg["session_id"])
    assert manager.metadata_change["to"] == "m2" and manager.metadata_change["tables_rebuilt"] == ["metadata_schema", "QA"]
    manager.ensure_register("w", _files("two"), prefer=reg["session_id"])
    assert manager.metadata_change is None, "the same metadata: nothing to tell"
    manager.ensure_register("w", _files("one"), prefer=reg["session_id"])
    assert manager.metadata_change["same_bytes_as"] == "m1"
