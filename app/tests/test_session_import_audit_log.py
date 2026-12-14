"""EXPORT-AS-SESSION, slice ES-4: the audit log of a session is carried by the session part and continued by the import (D-1318, D-1296, D-1336).

What is proved (headless, a real export bundle and a real session zip, imported into an EMPTY app folder):
- the imported session's log is the carried log plus ONE record of the new kind "imported", and its chain verifies;
- a carried log whose chain is broken (a record edited, a record removed) refuses the whole import with one plain line naming the file, and nothing is written;
- deleting the imported session deletes its restored log;
- a round trip export -> import -> export keeps every record of the first log;
- a zip without a log copy imports as before (no log is made up).

Mutation index (each seen failing): MUTATION L1 the chain check of the reader is skipped; MUTATION L2 the "imported" record is not appended; MUTATION L3 the log is not restored.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_import_audit_log.py -q
"""
import io
import json
import zipfile

from pathlib import Path

import pytest

from app.modules import audit_log as L
from app.modules.app_root import app_folder
from app.tests.test_session_import_one_reader import BIG, assert_refused, empty_app, made, names_of, rewrite, tree_of
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _log_of(manager, session_id):
    return L.AuditLog(L.log_path(app_folder(manager.location_4, "audit_logs"), session_id))


def made_with_log(tmp_path, monkeypatch):
    """A session with a real log of three records, exported as a bundle and as a session zip. The session zip is made after the log is written."""
    from app.tests.test_session_part_writer import export, make_session, step
    from app.tests.test_session_import_one_reader import Wide
    world = Wide(tmp_path / "exporting")
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes, saves=2)
    log = _log_of(manager, sid)
    log.open_if_new(sid, "tiny", "r" * 64, "b" * 64, "test")
    log.append(L.EVENT_RESTORED, {"session_id": sid, "steps_in_force": 1})
    log.append(L.EVENT_RESTORED, {"session_id": sid, "steps_in_force": 1})
    session_zip = manager.export_session_zip(sid)
    _members, yielded = export(world, monkeypatch, nodes, manager, sid)
    return yielded[0], session_zip, sid, manager, log


def _log_member(data, sid):
    return next(n for n in names_of(data) if n.endswith(f"{sid}.audit_log.jsonl"))


def test_the_session_part_carries_the_log_in_both_zips(tmp_path, monkeypatch):
    bundle, session_zip, sid, _manager, log = made_with_log(tmp_path, monkeypatch)
    for data in (bundle, session_zip):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            carried = z.read(_log_member(data, sid))
        assert carried.startswith(log.path.read_bytes()[:200]), "the copy is the log"


def test_the_imported_log_is_the_carried_log_plus_one_imported_record(tmp_path, monkeypatch):
    """MUTATION L2 (no record) and L3 (not restored) fail here."""
    bundle, session_zip, sid, _m, log = made_with_log(tmp_path, monkeypatch)
    for label, data in (("bundle", bundle), ("zip", session_zip)):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            carried = L.check_chain_bytes(z.read(_log_member(data, sid)), tmp_path)
        importing = empty_app(tmp_path, f"imp_{label}")
        assert importing.import_session_zip(data, limits=BIG) == sid
        records = _log_of(importing, sid).read()          # read() verifies the whole chain
        assert records[:-1] == carried
        last = records[-1]
        assert last["event"] == L.EVENT_IMPORTED and last["prev"] == carried[-1]["hash"] and last["seq"] == carried[-1]["seq"] + 1
        assert last["from_session_id"] == sid and last["carried_records"] == len(carried) and last["carried_last_hash"] == carried[-1]["hash"]
        assert ("from_export" in last) == (label == "bundle")
        assert not any(p.name.endswith(".audit_log.jsonl") for p in (importing.root / sid).rglob("*")), "the log is in the app folder, not in the session folder"
        assert "SESSION IMPORTED" in L.render_view(records)


@pytest.mark.parametrize("damage", ["edit", "remove"])
def test_a_carried_log_with_a_broken_chain_is_refused_and_nothing_is_written(tmp_path, monkeypatch, damage):
    """MUTATION L1 (the reader skips the chain check) fails here."""
    bundle, session_zip, sid, _m, _log = made_with_log(tmp_path, monkeypatch)
    for data in (bundle, session_zip):
        name = _log_member(data, sid)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            lines = z.read(name).decode("utf-8").splitlines()
        if damage == "edit":
            record = json.loads(lines[1])
            record["steps_in_force"] = 99
            lines[1] = json.dumps(record, sort_keys=True, separators=(",", ":"))
        else:
            del lines[1]
        broken = rewrite(data, {name: ("\n".join(lines) + "\n").encode()})
        manager = empty_app(tmp_path, f"imp_{damage}_{len(data)}")
        if data is session_zip:      # a bundle's fingerprint of the log member refuses a changed copy first (D-1336); the chain check is the one of the session zip
            text = assert_refused(manager, broken, "audit log")
            assert "Line" in text
        else:
            assert_refused(manager, broken)
        assert not (app_folder(manager.location_4, "audit_logs")).exists() or not list(app_folder(manager.location_4, "audit_logs").iterdir())


def test_deleting_the_imported_session_deletes_its_log(tmp_path, monkeypatch):
    bundle, _z, sid, _m, _log = made_with_log(tmp_path, monkeypatch)
    importing = empty_app(tmp_path)
    importing.import_session_zip(bundle, limits=BIG)
    log = _log_of(importing, sid)
    assert log.path.is_file()
    importing.delete_session(sid)
    assert not log.path.exists()


def test_a_round_trip_keeps_every_record(tmp_path, monkeypatch):
    """export -> import -> export of the imported session: the second zip's log holds every record of the first, in order, and the imported record."""
    bundle, _z, sid, _m, _log = made_with_log(tmp_path, monkeypatch)
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        first = L.check_chain_bytes(z.read(_log_member(bundle, sid)), tmp_path)
    importing = empty_app(tmp_path)
    importing.import_session_zip(bundle, limits=BIG)
    again = importing.export_session_zip(sid)
    with zipfile.ZipFile(io.BytesIO(again)) as z:
        second = L.check_chain_bytes(z.read(_log_member(again, sid)), tmp_path)
    assert second[: len(first)] == first
    assert [r["event"] for r in second[len(first):]] == [L.EVENT_IMPORTED]
    other = empty_app(tmp_path, "second_computer")
    other.import_session_zip(again, limits=BIG)           # the next import of that zip accepts the chain and goes on
    assert [r["event"] for r in _log_of(other, sid).read()][-2:] == [L.EVENT_IMPORTED, L.EVENT_IMPORTED]


def test_a_zip_with_no_log_copy_imports_without_a_made_up_log(tmp_path, monkeypatch):
    bundle, session_zip, sid, _m, _log = made_with_log(tmp_path, monkeypatch)
    # a bundle that lost its log member is refused by the fingerprints (D-1336); an older session zip has none and is imported as before
    stripped = rewrite(session_zip, {_log_member(session_zip, sid): None})
    importing = empty_app(tmp_path, "imp_none")
    importing.import_session_zip(stripped, limits=BIG)
    assert not _log_of(importing, sid).path.exists()
    assert_refused(empty_app(tmp_path, "imp_bundle_none"), rewrite(bundle, {_log_member(bundle, sid): None}))


def test_replacing_a_session_with_a_zip_that_holds_no_log_does_not_keep_the_old_log(tmp_path, monkeypatch):
    """D-1318: the old session's log must not continue under the new content (removed on success, restored when the import fails). MUTATION L4 (the old log is left) fails here."""
    from app.tests.test_session_part_writer import make_session, step
    from app.tests.test_session_import_one_reader import Wide
    world = Wide(tmp_path / "exporting")
    first = [step("T1:T")]
    manager, sid = make_session(world, first)
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, first + [step("T3:p", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)      # no log was ever written for this session: no log copy in either zip
    assert not any(n.endswith(".audit_log.jsonl") for n in names_of(zip_two))
    importing = empty_app(tmp_path, "replacing")
    importing.import_session_zip(zip_one, limits=BIG)
    old = _log_of(importing, sid)
    old.open_if_new(sid, "tiny", "r" * 64, "b" * 64, "test")      # the stored session has a log of its own
    old_bytes = old.path.read_bytes()
    from app.modules import session_import as si
    real_rmtree = si.shutil.rmtree
    calls = []
    def boom(path, *a, **k):
        # the removal of the set-aside old session (`.r<hex>`) comes AFTER the old log was removed (the zip holds no log);
        # failing there is a failure after the old log is gone, so the test exercises the restore of the old log (a failure at `_note_import` would come before)
        if Path(path).name.startswith(".r") and not calls:
            calls.append(path)
            raise OSError("disk full")
        return real_rmtree(path, *a, **k)
    monkeypatch.setattr(si.shutil, "rmtree", boom)
    with pytest.raises(OSError):
        importing.import_session_zip(zip_two, limits=BIG, on_exists="replace")
    assert calls, "the failure must be raised after the old log was removed"
    assert old.path.read_bytes() == old_bytes, "a failed replace puts the old log back"
    monkeypatch.undo()
    assert importing.import_session_zip(zip_two, limits=BIG, on_exists="replace") == sid
    assert not old.path.exists(), "the replaced session's log does not continue under the new content"
