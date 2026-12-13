"""S10 and W4a: the session zip IS the session folder (D-1034, D-0981, D-1023); its import and the bundle carry the register's ids and versions.

W4a: a session zip carries the whole session folder: the register, the saves of the audit, the session's own copy of its template and its own copies of its data files. Its import checks
every copy the register names (in the zip, with the content recorded) before anything is written. An imported session restores with no upload (its copies came with it). The S10 "imported
without its copy" path is gone with the shared store.

Mutation index (grep "MUTATION"; each seen failing):
  MUTATION M1  the import does not write the event `imported`
  MUTATION M2  the zip leaves the data copies out (as S10 did)
  MUTATION M4  a register that names a copy outside the session folder is imported
  MUTATION M5  the bundle carries no `session` block / the bundle import records no `bundle_imported` event

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_zip_s10.py -q

# @deps
# provides: test:session_zip_s10
# consumes: app/modules/session_manager.py, app/modules/session_register.py, app/modules/session_data.py, app/modules/recipe_copy.py, app/modules/bundle_importer.py
# consumed_by: CI
# doc: .claude/design/session_register.md#9g
# @end_deps
"""
from __future__ import annotations

import io
import json
import zipfile

import pytest
import yaml
from shiny import reactive

from app.modules import session_data
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.modules.bundle_importer import import_bundle
from app.modules.session_data import put, session_intake
from app.modules.session_manager import LegacySessionError, SessionImportLimits, SessionImportRefused, SessionManager, SessionSameRegister
from app.tests.register_seed import a_step, data_files, tiny_recipe_text
from app.tests.test_bundle_importer import _build_bundle, _fresh_bootloader, _rewrite_effective_run
from app.tests.test_session_data import TinyView
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen

BIG = SessionImportLimits(max_zip_bytes=10**8, max_unpacked_bytes=10**9, where="the test")
TINY = tiny_recipe_text("tiny")
UPLOAD = "sample_id\tgene\nS7\tmecA\n"
SKIP = {"events", "revision", "last_used"}


def _source(tmp_path, with_recipe_copy=True):
    """A session on an uploaded file (a copy in its own folder) with its copy of its template (one file in the folder, W4a) and one save of audit steps."""
    sm = SessionManager(tmp_path / "src" / "user")
    copy, _ = put(sm.root / KEY, _file(tmp_path / "src" / "up", "my_amr.tsv", UPLOAD), "my_amr.tsv", ".tsv")
    files = {**data_files(tmp_path / "src" / "data"), "amr": {"path": str(copy.path), "sha256": copy.sha256}}
    record = rc.keep(sm.root / KEY, rc.FlatCopy(recipe_id="tiny", text=TINY), "2026-12-01T10:00:00") if with_recipe_copy else None      # W2: the session's flat copy of its template
    register = sr.new_register("tiny", "a" * 64, files, session_id=KEY, intake=session_data.take_into_session(sm.root / KEY, session_intake({"amr": copy}), files), recipe_copy=record)
    sr.write_register(sm.root / KEY, register)
    sm.write_t3_ghost(KEY, [a_step()], {})
    return sm, copy


def _file(folder, name, text):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    path.write_text(text)
    return path


def _plain(register):
    return {k: v for k, v in register.items() if k not in SKIP}


def _names(zip_bytes):
    return zipfile.ZipFile(io.BytesIO(zip_bytes)).namelist()


def test_the_zip_is_the_session_folder_with_its_copies(tmp_path):
    sm, copy = _source(tmp_path)
    names = _names(sm.export_session_zip(KEY))
    assert all(n.startswith(KEY + "/") for n in names), names
    assert f"{KEY}/session.json" in names and any("/audit_" in n for n in names)
    assert f"{KEY}/{copy.rel}" in names and f"{KEY}/tiny.yaml" in names, names                           # MUTATION M2 fails here
    zipped = json.loads(zipfile.ZipFile(io.BytesIO(sm.export_session_zip(KEY))).read(f"{KEY}/session.json"))
    assert sorted(c["what"] for c in session_data.copies_of_register(zipped)) == ["data", "recipe"]


def test_an_imported_session_holds_its_copies_and_writes_the_event_imported(tmp_path):
    sm, copy = _source(tmp_path)
    other = SessionManager(tmp_path / "dst" / "user")
    assert other.import_session_zip(sm.export_session_zip(KEY), limits=BIG) == KEY
    register = other.read_register(KEY)
    [event] = [e for e in register["events"] if e["kind"] == sr.EVENT_IMPORTED]       # MUTATION M1 fails here
    assert "copies_not_carried" not in event and "whole session folder" in event["detail"]
    assert (other.folder_of(KEY) / copy.rel).read_bytes() == UPLOAD.encode()
    assert session_data.stored_data_problem(register, other.folder_of(KEY)) is None
    assert rc.read_kept(other.folder_of(KEY), sr.copy_record(register)).text == TINY


def test_round_trip_export_import_gives_the_same_register_but_the_import_event(tmp_path):
    sm, _ = _source(tmp_path)
    original = sm.read_register(KEY)
    other = SessionManager(tmp_path / "dst" / "user")
    other.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    again = other.read_register(KEY)
    assert _plain(again) == _plain(original)
    assert [e["kind"] for e in again["events"]][:len(original["events"])] == [e["kind"] for e in original["events"]]
    assert [e["kind"] for e in again["events"]][len(original["events"]):] == [sr.EVENT_IMPORTED]
    third = SessionManager(tmp_path / "third" / "user")
    third.import_session_zip(other.export_session_zip(KEY), limits=BIG)       # a second hop keeps the ids and versions
    assert _plain(third.read_register(KEY)) == _plain(original)
    assert [p.name for p in sorted((other.root / KEY).rglob("audit_*.json"))] == [p.name for p in sorted((third.root / KEY).rglob("audit_*.json"))]


def test_keep_both_import_also_writes_the_event_under_the_new_id(tmp_path):
    sm, _ = _source(tmp_path)
    other = SessionManager(tmp_path / "dst" / "user")
    other.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    # another recipe on other data, same key: the user chooses to keep both
    sm2 = SessionManager(tmp_path / "src2" / "user")
    sr.write_register(sm2.root / KEY, sr.new_register("tiny", "a" * 64, data_files(tmp_path / "src2" / "data", main="a\tb\n1\t2\n"), session_id=KEY))
    new_key = other.import_session_zip(sm2.export_session_zip(KEY), limits=BIG, on_exists="keep_both")
    register = other.read_register(new_key)
    assert register["session_id"] == new_key and [e["kind"] for e in register["events"]][-1] == sr.EVENT_IMPORTED


def test_a_zip_of_a_session_already_stored_is_still_refused(tmp_path):
    sm, _ = _source(tmp_path)
    other = SessionManager(tmp_path / "dst" / "user")
    other.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    before = sorted(str(p) for p in other.root.rglob("*"))
    with pytest.raises(SessionSameRegister):
        other.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    assert sorted(str(p) for p in other.root.rglob("*")) == before


def test_a_zip_of_an_older_format_is_refused_and_nothing_is_written(tmp_path):
    sm, _ = _source(tmp_path)
    old = json.loads((sm.root / KEY / "session.json").read_text())
    old["schema_version"] = 6
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"{KEY}/session.json", json.dumps(old))
    other = SessionManager(tmp_path / "dst" / "user")
    with pytest.raises(LegacySessionError):
        other.import_session_zip(buf.getvalue(), limits=BIG)
    assert not other.root.exists() or not any(other.root.iterdir())


def test_a_register_that_names_a_copy_outside_the_data_folder_is_refused(tmp_path):
    sm, _ = _source(tmp_path)
    bad = json.loads((sm.root / KEY / "session.json").read_text())
    bad["main_data"]["files"]["amr"]["copy_path"] = "../../../etc/passwd"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"{KEY}/session.json", json.dumps(bad))
    other = SessionManager(tmp_path / "dst" / "user")
    with pytest.raises(SessionImportRefused) as err:                                   # MUTATION M4 fails here
        other.import_session_zip(buf.getvalue(), limits=BIG)
    assert "outside the session folder" in str(err.value) and "nothing was written" in str(err.value)
    assert not other.root.exists() or not any(other.root.iterdir())


# -- Restore of an imported session ------------------------------------------------------------------------------------------

def _imported_screen(tmp_path, monkeypatch):
    sm, _ = _source(tmp_path)
    zip_bytes = sm.export_session_zip(KEY)
    view = TinyView(data_files(tmp_path / "dst" / "data"), tmp_path / "dst")
    screen = Screen(tmp_path / "dst", monkeypatch, {RESTORE: 1}, extra={"orchestrator": view, "data_refresh_trigger": reactive.Value(0)})
    import shutil
    shutil.rmtree(screen.manager.root / KEY)
    screen.manager.import_session_zip(zip_bytes, limits=BIG)
    return screen


def test_restore_of_an_imported_session_reads_its_own_copies_with_no_upload(tmp_path, monkeypatch):
    screen = _imported_screen(tmp_path, monkeypatch)
    screen.run("_handle_session_actions")
    assert not screen.texts("error"), screen.notes
    assert any("The data of this session is loaded" in m and "my_amr.tsv" in m for m in screen.texts()), screen.notes


def test_a_copy_deleted_by_hand_is_told_so(tmp_path):
    sm, copy = _source(tmp_path)
    copy.path.unlink()
    text = session_data.stored_data_problem(sm.read_register(KEY), sm.folder_of(KEY))
    assert "deleted outside the app" in text and "my_amr.tsv" in text


def test_the_copy_of_the_template_deleted_by_hand_says_so(tmp_path):
    sm, _ = _source(tmp_path)
    (sm.folder_of(KEY) / "tiny.yaml").unlink()
    with pytest.raises(rc.CopyError) as stop:
        rc.read_kept(sm.folder_of(KEY), sr.copy_record(sm.read_register(KEY)))
    assert "deleted outside the app" in str(stop.value)


def test_the_import_handler_says_no_more_than_imported(tmp_path, monkeypatch):
    sm, _ = _source(tmp_path)
    screen = Screen(tmp_path / "dst", monkeypatch, {RESTORE: 0})
    import shutil
    shutil.rmtree(screen.manager.root / KEY)
    (tmp_path / "s.zip").write_bytes(sm.export_session_zip(KEY))
    from types import SimpleNamespace
    import app.handlers.session_handlers as handlers
    monkeypatch.setattr(handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True, get_session_import_limits=lambda: BIG))
    screen.input.values["session_import_upload"] = [{"datapath": str(tmp_path / "s.zip")}]
    screen.run("_handle_session_import")
    assert not screen.texts("warning") and not screen.texts("error"), screen.notes
    assert any("Session imported" in m for m in screen.texts()), screen.notes


# -- the bundle ------------------------------------------------------------------------------------------------------------

def test_a_bundle_made_from_a_session_is_imported_with_that_session_named_in_an_event(tmp_path):
    zb, run, _ = _build_bundle(tmp_path)
    run = dict(run, session={"session_id": "s_20261201T100000_abc123", "audit_id": "a1", "metadata_version": "m2", "events": [{"id": "e1"}, {"id": "e2"}]})
    zb = _rewrite_effective_run(zb, run)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    register = SessionManager(tmp_path / "user_data").read_register(result.session_id)
    [event] = [e for e in register["events"] if e["kind"] == sr.EVENT_BUNDLE_IMPORTED]       # MUTATION M5 fails here
    assert event["exported_session_id"] == "s_20261201T100000_abc123" and event["exported_audit_id"] == "a1" and event["exported_metadata_version"] == "m2" and event["exported_events"] == 2
    assert register["session_id"] != "s_20261201T100000_abc123", "the import makes its own session, never the exporter's"


def test_a_bundle_with_no_session_block_is_imported_as_before(tmp_path):
    zb, run, _ = _build_bundle(tmp_path)
    result = import_bundle(zb, bootloader=_fresh_bootloader(tmp_path))
    register = SessionManager(tmp_path / "user_data").read_register(result.session_id)
    assert not [e for e in register["events"] if e["kind"] == sr.EVENT_BUNDLE_IMPORTED]
