"""app/tests/test_session_data_records.py
S4 of the session register: the register records its data plainly (name, date, size, hash, source, the moment recorded), the events `restore`, `export` and `data_kept`, and the
detection of "found on disk" (a file at the recipe's place that is not the one an earlier session was made on).

Run:
    PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_data_records.py -v

# @deps
# provides: test:session_data_records
# consumes: app/modules/session_register.py, app/modules/session_manager.py, app/modules/data_import_check.py, app/handlers/session_handlers.py, app/handlers/export_handlers.py, app/handlers/data_import_handlers.py, app/handlers/home_theater.py
# consumed_by: CI
# doc: .claude/design/session_register.md#2
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import pytest

from app.modules import session_register as sr
from app.modules.session_data import SessionFile, session_intake
from app.modules.session_manager import (SessionManager, data_source_of, found_on_disk_notice, session_metadata_words)
from app.tests.register_seed import data_files

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def sm(tmp_path):
    return SessionManager(tmp_path / "user_data")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _put(folder: Path, table: str, text: str) -> dict:
    path = folder / f"{table}.tsv"
    path.write_text(text)
    return {"path": str(path), "sha256": _sha(text)}


# --- what is recorded at open ------------------------------------------------------------------------------------------------------------

def test_a_new_register_records_name_date_size_hash_source_and_the_moment(tmp_path, sm):
    files = data_files(tmp_path / "d")
    old = time.time() - 5 * 86400
    os.utime(files["amr"]["path"], (old, old))
    reg = sm.ensure_register("r", files, source=sr.SOURCE_RECIPE_PATH)
    rec = reg["main_data"]["files"]["amr"]
    assert rec["original_name"] == "amr.tsv"
    assert rec["sha256"] == files["amr"]["sha256"] and rec["size"] == Path(files["amr"]["path"]).stat().st_size
    assert rec["source"] == "recipe_path"
    # `date` is the file's modification day, `recorded_at` the moment of the record: they are different things
    assert rec["date"] == time.strftime("%Y-%m-%d", time.gmtime(old)) and rec["recorded_at"] == reg["created_at"] and rec["recorded_at"][:10] != rec["date"]
    meta = reg["metadata_versions"][0]
    assert meta["original_name"] == "metadata_schema.tsv" and meta["source"] == "recipe_path" and meta["added"] == reg["created_at"]
    assert "metadata_schema" not in reg["main_data"]["files"]


def test_the_source_is_read_from_how_the_orchestrator_finds_the_data():
    """W5 (D-0967, D-0968): a recipe names no data file and nothing finds a file by the table id, so the source is a bundle, a pipeline's handoff (W6) or the
    example data of the template; "recipe_path" is never recorded any more."""
    class Orch:
        def __init__(self, imported, pipeline):
            self._imported, self.pipeline_data = imported, (Path("/handoff.data.yaml") if pipeline else None)

        def import_data_dir(self, rid):
            return Path("/x") if self._imported else None
    assert data_source_of(Orch(True, False), "r") == "bundle"
    assert data_source_of(Orch(True, True), "r") == "bundle"
    assert data_source_of(Orch(False, True), "r") == "pipeline"
    assert data_source_of(Orch(False, False), "r") == "example"


def test_an_s1_register_without_the_new_fields_still_opens_and_is_not_rewritten(tmp_path, sm):
    files = data_files(tmp_path / "d")
    reg = sm.ensure_register("r", files, source="recipe_path")
    folder = sm.root / reg["session_id"]
    data = json.loads((folder / "session.json").read_text())
    for rec in data["main_data"]["files"].values():
        del rec["source"], rec["recorded_at"]
    del data["metadata_versions"][0]["source"]
    (folder / "session.json").write_text(json.dumps(data))
    again = sm.ensure_register("r", files, source="recipe_path")
    assert again["session_id"] == reg["session_id"] and again["revision"] == data["revision"]      # found, nothing written
    assert sr.source_words(again["main_data"]["files"]["amr"].get("source")) == "source not recorded"
    assert not sm.created_register and sm.found_on_disk is None


# --- upload ------------------------------------------------------------------------------------------------------------------------------

def test_intake_names_the_upload_and_is_used_only_while_the_hash_matches(tmp_path):
    files = data_files(tmp_path / "d")
    intake = {"amr": {"sha256": files["amr"]["sha256"], "original_name": "my_results_final.tsv", "source": "uploaded"}}
    rec = sr.describe_files(files, source="recipe_path", intake=intake)
    assert rec["amr"]["original_name"] == "my_results_final.tsv" and rec["amr"]["source"] == "uploaded"
    assert rec["metadata_schema"]["source"] == "recipe_path"      # a table with no intake keeps the default
    stale = {"amr": {**intake["amr"], "sha256": "0" * 64}}      # the file was changed again by hand after the upload
    rec = sr.describe_files(files, source="recipe_path", intake=stale)
    assert rec["amr"]["original_name"] == "amr.tsv" and rec["amr"]["source"] == "recipe_path"


def test_a_metadata_upload_is_a_new_version_of_the_same_session_with_the_name_it_was_uploaded_under(tmp_path, sm):
    files = data_files(tmp_path / "d")
    reg = sm.ensure_register("r", files, source="recipe_path")
    new_meta = _put(tmp_path / "d", "metadata_schema", "sample_id\tspecies\nS1\tdog\n")
    files2 = {**files, "metadata_schema": new_meta}
    intake = {"metadata_schema": {"sha256": new_meta["sha256"], "original_name": "metadata_v2.tsv", "source": "uploaded"}}
    after = sm.ensure_register("r", files2, prefer=reg["session_id"], source="recipe_path", intake=intake)
    assert after["session_id"] == reg["session_id"] and not sm.created_register
    assert [v["id"] for v in after["metadata_versions"]] == ["m1", "m2"] and after["current_metadata_version"] == "m2"
    m2 = after["metadata_versions"][1]
    assert (m2["original_name"], m2["source"], m2["sha256"]) == ("metadata_v2.tsv", "uploaded", new_meta["sha256"])
    assert after["events"][-1]["kind"] == "metadata_update"
    again = sm.ensure_register("r", files2, prefer=reg["session_id"], source="recipe_path", intake=intake)
    assert len(again["metadata_versions"]) == 2      # the same upload seen again adds nothing


def test_the_record_of_an_upload_is_the_per_session_mapping_of_its_recipe(tmp_path):
    # S5, W4a: the record of an upload is what this view reads from a copy (`session_data.session_intake` of the orchestrator's mapping): name, hash, source, the copy it reads
    copy = SessionFile(path=tmp_path / "ab" / "x.tsv", rel="ab/x.tsv", sha256=_sha("a\tb\n1\t2\n"), original_name="uploaded name.tsv")
    out = session_intake({"amr": copy, "amr_quality": copy})
    assert set(out) == {"amr", "amr_quality"}
    assert out["amr"] == {"sha256": _sha("a\tb\n1\t2\n"), "original_name": "uploaded name.tsv", "source": "uploaded", "original_path": None,      # W4b: the browser gives no path of an upload
                          "path": str(tmp_path / "ab" / "x.tsv")}
    assert session_intake({}) == {}      # nothing read from a copy: nothing is recorded as an upload


# --- found on disk -----------------------------------------------------------------------------------------------------------------------

def test_a_file_changed_by_hand_is_named_plainly_the_event_is_written_and_the_earlier_session_is_not_touched(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder, main="sample_id\tgene\nS1\tblaZ\n")
    first = sm.ensure_register("r", files, source="recipe_path")
    before = sm.read_register(first["session_id"])
    changed = {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS1\tmecA\nS2\tmecA\n")}
    old = time.time() - 3 * 86400
    os.utime(changed["amr"]["path"], (old, old))
    second = sm.ensure_register("r", changed, source="recipe_path")      # a new page: no `prefer`
    assert sm.created_register and second["session_id"] != first["session_id"]
    info = sm.found_on_disk
    assert info and info["session_id"] == first["session_id"] and [i["table"] for i in info["items"]] == ["amr"]
    event = [e for e in sm.read_register(second["session_id"])["events"] if e["kind"] == "found_on_disk"][0]
    assert event["earlier_session"] == first["session_id"] and event["tables"][0]["found_sha256"] == changed["amr"]["sha256"]
    assert sm.read_register(first["session_id"]) == before      # the earlier session and its audits are untouched
    text = found_on_disk_notice(info)
    day = time.strftime("%Y-%m-%d", time.gmtime(old))
    assert f"amr.tsv, {day}, hash {changed['amr']['sha256'][:8]}" in text and f"hash {files['amr']['sha256'][:8]}" in text
    assert text.index("amr.tsv") < text.index(changed["amr"]["sha256"][:8])      # the name and the date first, the short hash after
    assert "not applied to this data" in text
    # opened again on the same data: the session is found, nothing is said and nothing is written
    third = sm.ensure_register("r", changed, source="recipe_path")
    assert third["session_id"] == second["session_id"] and sm.found_on_disk is None and not sm.created_register
    assert [e["kind"] for e in third["events"]].count("found_on_disk") == 1


def test_the_open_session_is_the_one_compared_when_several_sessions_exist(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder)
    a = sm.ensure_register("r", files, source="recipe_path")
    time.sleep(1.1)
    other = {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS7\tx\n")}
    b = sm.ensure_register("r", other, prefer=a["session_id"], source="recipe_path")      # data changed on disk while a was open
    assert sm.found_on_disk["session_id"] == a["session_id"]
    c = sm.ensure_register("r", {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS8\ty\n")}, prefer=b["session_id"], source="recipe_path")
    assert sm.found_on_disk["session_id"] == b["session_id"] and c["session_id"] not in (a["session_id"], b["session_id"])


def test_an_upload_is_not_reported_as_a_file_changed_by_hand(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder)
    sm.ensure_register("r", files, source="recipe_path")
    new = _put(folder, "amr", "sample_id\tgene\nS1\tnew\n")
    intake = {"amr": {"sha256": new["sha256"], "original_name": "uploaded.tsv", "source": "uploaded"}}
    second = sm.ensure_register("r", {**files, "amr": new}, source="recipe_path", intake=intake)
    assert sm.created_register and sm.found_on_disk is None
    assert second["main_data"]["files"]["amr"]["original_name"] == "uploaded.tsv"


def test_another_recipe_or_a_metadata_only_change_is_not_found_on_disk(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder)
    sm.ensure_register("r", files, source="recipe_path")
    sm.ensure_register("other", {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS5\tz\n")}, source="recipe_path")
    assert sm.found_on_disk is None
    reg = sm.ensure_register("r", {**files, "metadata_schema": _put(folder, "metadata_schema", "sample_id\tspecies\nS1\tdog\n")}, source="recipe_path")
    assert sm.found_on_disk is None and not sm.created_register and len(reg["metadata_versions"]) == 2


def test_a_register_of_s1_without_a_source_is_still_compared(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder)
    reg = sm.ensure_register("r", files)      # no source: the S1 form
    changed = {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS1\tq\n")}
    sm.ensure_register("r", changed, source="recipe_path")
    assert sm.found_on_disk and sm.found_on_disk["session_id"] == reg["session_id"]


def test_the_detector_never_stops_a_session_from_opening(tmp_path, sm, monkeypatch):
    folder = tmp_path / "d"
    files = data_files(folder)
    sm.ensure_register("r", files, source="recipe_path")
    monkeypatch.setattr(sr, "found_on_disk", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    new = sm.ensure_register("r", {**files, "amr": _put(folder, "amr", "sample_id\tgene\nS1\tz\n")}, source="recipe_path")
    assert new["session_id"] and sm.found_on_disk is None


# --- events ------------------------------------------------------------------------------------------------------------------------------

def test_events_are_appended_in_order_with_who_reserved(tmp_path, sm):
    reg = sm.ensure_register("r", data_files(tmp_path / "d"), source="recipe_path")
    e1 = sm.add_event(reg["session_id"], "restore", outcome="restored", detail="restored the save", steps=2)
    e2 = sm.add_event(reg["session_id"], "export", bundle="b_results", detail="exported the bundle b_results")
    stored = sm.read_register(reg["session_id"])
    assert [e["kind"] for e in stored["events"]][-2:] == ["restore", "export"]
    assert (e1["who"], e2["who"]) == ("not recorded", "not recorded") and e2["id"] == f"e{len(stored['events'])}"
    assert stored["revision"] == reg["revision"] + 2


def test_an_event_in_a_missing_session_raises_it_is_not_swallowed(tmp_path, sm):
    with pytest.raises(FileNotFoundError):
        sm.add_event("s_20260101T000000_abcdef", "restore")


# --- words -------------------------------------------------------------------------------------------------------------------------------

def test_the_metadata_change_is_told_by_name_and_date_before_the_hash(tmp_path, sm):
    folder = tmp_path / "d"
    files = data_files(folder)
    reg = sm.ensure_register("r", files, source="recipe_path")
    new_meta = _put(folder, "metadata_schema", "sample_id\tspecies\nS1\tdog\n")
    words = session_metadata_words(reg, {**files, "metadata_schema": new_meta})
    assert words.startswith("file metadata_schema.tsv, ") and ", now metadata_schema.tsv, " in words
    assert words.index("metadata_schema.tsv") < words.index(files["metadata_schema"]["sha256"][:8])
    assert session_metadata_words(reg, files) is None


def test_file_words_gives_name_and_date_first():
    assert sr.file_words({"original_name": "amr.tsv", "date": "2026-11-28", "sha256": "285eec6e9090ff"}) == "amr.tsv, 2026-11-28, hash 285eec6e"
    assert sr.file_words(None) == "no such file"
    assert sr.file_words({"sha256": "ab"}) == "?, no date, hash ab"


# --- the handlers (source form, as the repo's other wiring tests) ---------------------------------------------------------------------

def _src(rel: str) -> str:
    return (ROOT / rel).read_text()


def test_the_export_event_is_written_after_the_checks_and_before_the_bundle_is_handed_over():
    s = _src("app/handlers/export_handlers.py")
    assert s.index("_record_export(bundle_dir, export_keys)") > s.index("_build_refusal = refusal_for_build_changes")
    handed = s.index("yield _bytes")
    assert s.index("_record_export(bundle_dir, export_keys)") < s.index("_write_server_copy(f\"{ts}") < handed      # D-1100: the copy in the exports folder follows the event, both before the hand-over
    assert "yield buf.read()" not in s


def test_data_import_refreshes_only_after_the_check_passed_and_the_copies_were_kept():
    s = _src("app/handlers/data_import_handlers.py")
    assert s.index("if not outcome.ok:") < s.index("if outcome.write_error:") < s.index("refresh_replaced(outcome")
    assert "data_intake" not in s      # S5: the record of an upload is the per-session mapping of the recipe (finding F4 of the S4 review)


def test_home_hands_source_and_intake_to_the_register_and_tells_the_found_file():
    s = _src("app/handlers/home_theater.py")
    assert "intake=session_intake(orchestrator.session_files(data_analysis_recipe_id)) or None" in s and "data_intake" not in s
    assert "found_on_disk_notice(session_manager.found_on_disk)" in s
    assert "session_manager=session_manager,\n    )" in s      # the export handler gets the manager (the event)


def test_a_bundle_import_records_the_bundle_as_the_source_and_the_event_data_kept(tmp_path):
    from app.modules.bundle_importer import import_bundle
    from utils.table_keys import clear_data_analysis_recipe_cache
    from app.tests.test_bundle_importer import _build_bundle, _fresh_bootloader
    clear_data_analysis_recipe_cache()
    zb, _run, _orig = _build_bundle(tmp_path)
    bl = _fresh_bootloader(tmp_path)
    result = import_bundle(zb, bootloader=bl)
    register = SessionManager(tmp_path / "user_data").read_register(result.session_id)
    assert {rec["source"] for rec in register["main_data"]["files"].values()} == {"bundle"}
    kept = [e for e in register["events"] if e["kind"] == "data_kept"]
    assert len(kept) == 1 and "kept by the app" in kept[0]["detail"]
    clear_data_analysis_recipe_cache()


def test_found_on_disk_belongs_to_one_manager_and_the_manager_is_made_per_browser_session(tmp_path):
    """S4 review F5: `found_on_disk` is instance state; it is safe because `server(input, output, session)` makes its own SessionManager (one per browser session)."""
    import ast
    tree = ast.parse((ROOT / "app/src/server.py").read_text())
    server = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "server")
    made_inside = [n for n in ast.walk(server) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "SessionManager"]
    made_outside = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "SessionManager"]
    assert len(made_inside) == 1 and len(made_outside) == 1, "SessionManager is made once, inside server(): never shared by the app"
    one, two = SessionManager(tmp_path / "a"), SessionManager(tmp_path / "b")
    one.found_on_disk = {"files": ["x"]}
    one.created_register = True
    assert two.found_on_disk is None and two.created_register is False
