"""app/tests/test_session_manager.py
Unit tests for SessionManager and AuditStep helpers.

Run:
    ./.venv/bin/python -m pytest app/tests/test_session_manager.py -v

# @deps
# provides: test:session_manager
# consumes: app/modules/session_manager.py
# consumed_by: CI
# doc: .claude/design/session_register.md
# @end_deps
"""

import json
import tempfile
from pathlib import Path

import pytest

from app.modules import session_register as sr
from app.modules.session_manager import (
    SESSION_FORMAT_VERSION,
    SessionImportRefused,
    SessionManager,
    make_audit_step,
)
from app.tests.register_seed import a_step, data_files, seed_session
from app.tests.live_session import live_session


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def tmp_location(tmp_path):
    return tmp_path / "user_data"


@pytest.fixture()
def sm(tmp_location):
    return SessionManager(tmp_location)


def _data_analysis_recipe_text(version: int) -> str:
    """A minimal data analysis recipe that ConfigManager accepts (it requires analysis_groups, ADR-077)."""
    return (
        f"id: my_pipeline\nversion: {version}\n"
        "analysis_groups:\n  g:\n    label: G\n    plots:\n      p:\n        label: P\n"
        "        spec:\n          target_dataset: C\n          mapping: {x: a}\n"
        "          layers:\n            - name: plotnine_geom_bar\n"
    )


@pytest.fixture()
def data_analysis_recipe_file(tmp_path):
    p = tmp_path / "my_pipeline.yaml"
    p.write_text(_data_analysis_recipe_text(1))
    return p


@pytest.fixture()
def source_files(tmp_path):
    a = tmp_path / "metadata.tsv"
    b = tmp_path / "amr.tsv"
    a.write_text("sample_id\tspecies\nS1\tcat\n")
    b.write_text("sample_id\tgene\nS1\tblaZ\n")
    return {"metadata": a, "amr": b}


# ---------------------------------------------------------------------------
# 22-A-2: compute_data_analysis_recipe_sha256
# ---------------------------------------------------------------------------

def test_data_analysis_recipe_sha256_stable(data_analysis_recipe_file):
    h1 = SessionManager.compute_data_analysis_recipe_sha256(data_analysis_recipe_file)
    h2 = SessionManager.compute_data_analysis_recipe_sha256(data_analysis_recipe_file)
    assert h1 == h2
    assert len(h1) == 64


def test_data_analysis_recipe_sha256_changes_on_edit(data_analysis_recipe_file):
    h1 = SessionManager.compute_data_analysis_recipe_sha256(data_analysis_recipe_file)
    data_analysis_recipe_file.write_text(_data_analysis_recipe_text(2))   # same size, written in the same clock tick
    h2 = SessionManager.compute_data_analysis_recipe_sha256(data_analysis_recipe_file)
    assert h1 != h2


def test_data_analysis_recipe_sha256_covers_included_files(tmp_path):
    """The file-set hash changes when an INCLUDED file changes (ADR-089)."""
    inc = tmp_path / "frag.yaml"
    inc.write_text("label: G\n")
    p = tmp_path / "with_include.yaml"
    p.write_text(
        "id: x\nanalysis_groups:\n  g:\n    label: !include 'frag.yaml'\n    plots:\n      p:\n"
        "        label: P\n        spec:\n          target_dataset: C\n          mapping: {x: a}\n"
        "          layers:\n            - name: plotnine_geom_bar\n")
    h1 = SessionManager.compute_data_analysis_recipe_sha256(p)
    inc.write_text("label: H\n")
    assert SessionManager.compute_data_analysis_recipe_sha256(p) != h1


# ---------------------------------------------------------------------------
# 22-A-3: compute_data_batch_hash
# ---------------------------------------------------------------------------

def test_data_batch_hash_stable(source_files):
    h1 = SessionManager.compute_data_batch_hash(source_files)
    h2 = SessionManager.compute_data_batch_hash(source_files)
    assert h1 == h2


def test_data_batch_hash_changes_on_file_edit(source_files):
    h1 = SessionManager.compute_data_batch_hash(source_files)
    source_files["metadata"].write_text("sample_id\tspecies\nS2\tdog\n")
    h2 = SessionManager.compute_data_batch_hash(source_files)
    assert h1 != h2


def test_data_batch_hash_missing_file(tmp_path):
    files = {"missing": tmp_path / "nonexistent.tsv"}
    h = SessionManager.compute_data_batch_hash(files)
    assert isinstance(h, str) and len(h) == 64


# ---------------------------------------------------------------------------
# The register of a session (S1)
# ---------------------------------------------------------------------------

def test_ensure_register_makes_a_session_with_a_stable_id_and_finds_it_again(sm, tmp_path):
    files = data_files(tmp_path / "d")
    first = sm.ensure_register("my_pipeline", files)
    again = sm.ensure_register("my_pipeline", files)
    assert again["session_id"] == first["session_id"] and again["revision"] == first["revision"]      # found, nothing written
    assert first["data_analysis_recipe_id"] == "my_pipeline" and "metadata_schema" not in first["main_data"]["files"]
    assert sm.folder_of(first["session_id"]).exists()


def test_other_main_data_is_another_session_and_the_earlier_one_is_not_touched(sm, tmp_path):
    one = sm.ensure_register("my_pipeline", data_files(tmp_path / "d1"))
    two = sm.ensure_register("my_pipeline", data_files(tmp_path / "d2", main="sample_id\tgene\nS9\tmecA\n"), prefer=one["session_id"])
    assert two["session_id"] != one["session_id"]
    assert sm.read_register(one["session_id"])["revision"] == one["revision"]
    assert len(sm.list_all_sessions()) == 2


def test_a_new_metadata_file_is_a_new_version_of_the_same_session(sm, tmp_path):
    one = sm.ensure_register("my_pipeline", data_files(tmp_path / "d1"))
    two = sm.ensure_register("my_pipeline", data_files(tmp_path / "d2", meta="sample_id\tspecies\nS1\tdog\n"))
    assert two["session_id"] == one["session_id"] and two["current_metadata_version"] == "m2"
    assert [e["kind"] for e in two["events"]] == ["created", "metadata_update"]


def test_the_session_found_keeps_its_own_copy_of_the_template(sm, tmp_path):
    """W2 (D-0954, D-0975, D-0958) and D-1062: the copy of a session is made once and never changes. A look with the same content finds the same session and records
    nothing; a template edited in content on the same data is ANOTHER session and the old one stays unchanged (D-1061)."""
    from app.modules.recipe_copy import FlatCopy
    files = data_files(tmp_path / "d1")
    one = sm.ensure_register("my_pipeline", files, copy=FlatCopy("my_pipeline", "id: my_pipeline\n"))
    same = sm.ensure_register("my_pipeline", files, copy=FlatCopy("my_pipeline", "id: my_pipeline\n"))
    assert same["session_id"] == one["session_id"] and same["recipe_copy"] == one["recipe_copy"] and same["revision"] == one["revision"]
    assert "recipe_sha256_seen" not in same and not [e for e in same["events"] if e["kind"] == "recipe_change"]
    two = sm.ensure_register("my_pipeline", files, copy=FlatCopy("my_pipeline", "id: my_pipeline\ninfo: {ui_label: edited}\n"))
    assert two["session_id"] != one["session_id"]
    assert sm.read_register(one["session_id"]) == one


def test_a_comment_only_edit_of_the_template_finds_the_same_session(sm, tmp_path):
    """D-0979, D-1062: the flat copy is the parsed recipe written again, so a comment never reaches its content hash: a comment-only edit of the template on the same data is the SAME session (no new session)."""
    from app.modules.recipe_copy import import_template
    body = Path("assets/gallery_data/bar_simple/data_analysis_recipe.yaml").read_text()
    tpl = tmp_path / "my_template.yaml"
    tpl.write_text(body)
    files = data_files(tmp_path / "d1")
    one_copy = import_template(tpl)
    one = sm.ensure_register("my_template", files, copy=one_copy)
    tpl.write_text("# a new comment\n" + body.replace("\n", "  # and another\n", 3))
    two_copy = import_template(tpl)
    assert two_copy.content_sha256 == one_copy.content_sha256
    two = sm.ensure_register("my_template", files, copy=two_copy)
    assert two["session_id"] == one["session_id"] and len(sm.list_all_sessions()) == 1
    assert sm.find_session("my_template", files, two_copy.content_sha256)["session_id"] == one["session_id"]


def test_read_register_missing(sm):
    assert sm.read_register("s_nonexistent") is None


def test_the_register_holds_the_original_name_date_size_and_hash_of_each_main_file(sm, tmp_path):
    files = data_files(tmp_path / "d")
    reg = sm.ensure_register("my_pipeline", files)
    rec = reg["main_data"]["files"]["amr"]
    assert rec["original_name"] == "amr.tsv" and rec["sha256"] == files["amr"]["sha256"] and rec["size"] > 0 and len(rec["date"]) == 10


# ---------------------------------------------------------------------------
# write and list the saves
# ---------------------------------------------------------------------------

def test_write_list_t3_ghosts(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    audit_steps = [a_step()]
    sm.write_t3_ghost(sid, audit_steps, {})
    sm.write_t3_ghost(sid, audit_steps, {})
    ghosts = sm.list_t3_ghosts(sid)
    assert len(ghosts) == 2
    assert ghosts[0]["saved_at"] >= ghosts[1]["saved_at"]      # sorted newest-first
    audit = sm.read_register(sid)["audits"][0]
    assert audit["audit_of"] == sid and len(audit["saves"]) == 2 and audit["saves"][0].startswith(f"audits/{audit['id']}/audit_")


def _saves_cannot_be_removed(monkeypatch):
    real = Path.unlink

    def unlink(path, missing_ok=False):
        if path.name.startswith("audit_"):
            raise PermissionError(13, "the file is in use", str(path))
        real(path, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)


def test_a_replaced_save_that_cannot_be_removed_is_not_a_failed_save(sm, tmp_path, monkeypatch):
    sid = seed_session(sm, tmp_path / "d")
    old = sm.write_t3_ghost(sid, [], {"p": {"random_state": 1}}, from_reshuffle=True)
    _saves_cannot_be_removed(monkeypatch)
    new = sm.write_t3_ghost(sid, [], {"p": {"random_state": 2}}, from_reshuffle=True)
    assert new.exists() and old.exists() and new != old
    assert sm.read_register(sid)["audits"][0]["saves"] == [new.relative_to(sm.root / sid).as_posix()]
    assert sm.list_t3_ghosts(sid)[0]["plot_overrides"] == {"p": {"random_state": 2}}, "the file left behind is never the newest save"


def test_a_save_that_fails_keeps_its_own_error_when_its_file_cannot_be_removed(sm, tmp_path, monkeypatch):
    sid = seed_session(sm, tmp_path / "d")

    def refuse(folder, change):
        raise ValueError("the writer of the register refused")

    monkeypatch.setattr(sr, "update_register", refuse)
    _saves_cannot_be_removed(monkeypatch)
    with pytest.raises(ValueError, match="the writer of the register refused"):
        sm.write_t3_ghost(sid, [a_step()], {})


def test_a_save_into_a_session_with_no_register_is_refused_and_writes_nothing(sm):
    with pytest.raises(FileNotFoundError):
        sm.write_t3_ghost("s_nothing", [a_step()], {})
    assert not (sm.root / "s_nothing").exists() or not list((sm.root / "s_nothing").rglob("*.json"))


# ---------------------------------------------------------------------------
# REPRO-RESTORE-HASH-1 (ADR-097 decision 3/§6d): audit_steps_sha256 self-consistency
# ---------------------------------------------------------------------------

def test_t3_ghost_carries_a_self_consistency_hash(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    sm.write_t3_ghost(sid, [a_step()], {})
    ghost = sm.list_t3_ghosts(sid)[0]
    assert len(ghost["audit_steps_sha256"]) == 64


def test_t3_ghost_hash_is_stable_for_identical_content(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    audit_steps = [a_step()]
    sm.write_t3_ghost(sid, audit_steps, {})
    sm.write_t3_ghost(sid, list(audit_steps), {})
    ghosts = sm.list_t3_ghosts(sid)
    assert ghosts[0]["audit_steps_sha256"] == ghosts[1]["audit_steps_sha256"]


def test_t3_ghost_hash_differs_for_different_content(sm, tmp_path):
    """`audit_pipeline` (the one flat list, FLOW-3) is what the hash covers."""
    sid = seed_session(sm, tmp_path / "d")
    sm.write_t3_ghost(sid, [make_audit_step("filter_row", {"column": "species", "op": "in", "value": ["cat"]}, reason="x", place="T3:p")])
    sm.write_t3_ghost(sid, [make_audit_step("exclusion_row", {"column": "species", "op": "in", "value": ["cat"]}, reason="x", place="T3:p")])
    ghosts = sm.list_t3_ghosts(sid)
    assert ghosts[0]["audit_steps_sha256"] != ghosts[1]["audit_steps_sha256"]


def test_a_save_with_no_stored_hash_reports_empty_not_a_mismatch(sm, tmp_path):
    """A save written without the checksum must not look corrupted on restore: an empty string, not a fabricated or recomputed value standing in for one."""
    sid = seed_session(sm, tmp_path / "d", saves=1)
    path = Path(sm.list_t3_ghosts(sid)[0]["file"])
    raw = json.loads(path.read_text())
    raw.pop("audit_steps_sha256")
    path.write_text(json.dumps(raw))
    assert sm.list_t3_ghosts(sid)[0]["audit_steps_sha256"] == ""


# ---------------------------------------------------------------------------
# list_all_sessions
# ---------------------------------------------------------------------------

def test_list_all_sessions(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    sessions = sm.list_all_sessions()
    assert [s["session_id"] for s in sessions] == [sid]
    assert sessions[0]["main_data_hash"] and sessions[0]["data_analysis_recipe_id"] == "my_pipeline"


def test_an_older_folder_is_listed_as_refused_so_that_it_can_be_deleted(sm):
    old = sm.root / "aaaaaaaaaaaa:bbbbbbbbbbbb"
    old.mkdir(parents=True)
    (old / "assembly.json").write_text(json.dumps({"schema_version": 6}))
    (listed,) = sm.list_all_sessions()
    assert listed["session_id"] == old.name and "older version" in listed["legacy_problem"]


# ---------------------------------------------------------------------------
# export and import zip
# ---------------------------------------------------------------------------

def test_export_import_roundtrip(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d", saves=1)
    zip_bytes = sm.export_session_zip(sid)
    assert len(zip_bytes) > 0

    # Import into a fresh SessionManager
    sm2 = SessionManager(tmp_path / "import_target")
    restored_id = sm2.import_session_zip(zip_bytes)
    assert restored_id == sid
    register = sm2.read_register(sid)
    assert register is not None
    assert register["data_analysis_recipe_id"] == "my_pipeline"
    assert len(sm2.list_t3_ghosts(sid)) == 1


def test_import_invalid_zip_raises(sm):
    with pytest.raises(SessionImportRefused):
        sm.import_session_zip(b"not a zip")


# ---------------------------------------------------------------------------
# 22-A-14: delete_session
# ---------------------------------------------------------------------------

def test_delete_session(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    assert sm.folder_of(sid).exists()
    sm.delete_session(sid)
    assert not (sm.root / sid).exists()


def test_delete_session_removes_the_audit_log_of_that_session_only(sm, tmp_path, tmp_location):
    """D-0683: the audit log goes with its session (session_manager.py delete_session). MUTATION: drop the `delete_for_session` call and this fails."""
    from app.modules import audit_log_use
    from app.modules.audit_log import log_path
    from app.modules.app_root import app_folder
    sid = seed_session(sm, tmp_path / "d1")
    other = seed_session(sm, tmp_path / "d2", files=data_files(tmp_path / "d2", main="sample_id\tgene\nS2\tmecA\n"))
    for s in (sid, other):
        assert audit_log_use.record_restored(tmp_location, {"session_id": s}, "r", 0) is None
    folder = app_folder(tmp_location, "audit_logs")
    assert log_path(folder, sid).is_file() and log_path(folder, other).is_file()
    sm.delete_session(sid)
    assert not log_path(folder, sid).exists(), "the log of the deleted session is still there"
    assert log_path(folder, other).is_file(), "the log of another session was deleted"


def test_delete_removes_the_id_log_of_that_session_only_and_the_zip_carries_a_copy(sm, tmp_path, tmp_location):
    """D-0982, D-0983: deleting a session deletes its id log (also Delete All); the zip holds a copy. MUTATION: drop the unlink in delete_session and this fails."""
    import io, zipfile
    from utils.id_log import log_path
    from app.modules.app_root import app_folder
    sid = seed_session(sm, tmp_path / "d1")
    other = seed_session(sm, tmp_path / "d2", files=data_files(tmp_path / "d2", main="sample_id\tgene\nS2\tmecA\n"))
    folder = app_folder(tmp_location, "id_logs")
    folder.mkdir(parents=True, exist_ok=True)
    for s in (sid, other):
        log_path(folder, s).write_text("checks: []\n")
    names = zipfile.ZipFile(io.BytesIO(sm.export_session_zip(sid))).namelist()
    assert f"{sid}/{sid}.id_log.yaml" in names
    sm.delete_session(sid)
    assert not log_path(folder, sid).exists()
    assert log_path(folder, other).is_file()
    sm.delete_all_sessions()
    assert not log_path(folder, other).exists()


def test_delete_confirmation_names_the_id_log():
    from app.modules.audit_log import delete_notice
    assert "log of the ids" in delete_notice("s")


def test_a_restore_writes_the_session_restored_record(tmp_location):
    """`record_restored` writes one `session_restored` record with the session and the steps in force. MUTATION: make it return before `append` and this fails."""
    from app.modules import audit_log_use
    from app.modules.audit_log import EVENT_RESTORED, AuditLog, log_path
    from app.modules.app_root import app_folder
    state = {"session_id": live_session(tmp_location, "s_20261205T100000_abcdef")}
    assert audit_log_use.record_restored(tmp_location, state, "r", 3) is None
    records = AuditLog(log_path(app_folder(tmp_location, "audit_logs"), state["session_id"])).read()
    restored = [r for r in records if r["event"] == EVENT_RESTORED]
    assert len(restored) == 1
    assert "3" in str(restored[0]) and state["session_id"] in str(restored[0])
    # no session yet: nothing is written, nothing raised
    assert audit_log_use.record_restored(tmp_location, {}, "r", 3) is None


# ---------------------------------------------------------------------------
# HOM-54: delete_all_sessions
# ---------------------------------------------------------------------------

def test_delete_all_sessions_removes_every_session(sm, tmp_path):
    key1 = seed_session(sm, tmp_path / "d1")
    key2 = seed_session(sm, tmp_path / "d2", files=data_files(tmp_path / "d2", main="sample_id\tgene\nS2\tmecA\n"))
    assert key1 != key2
    assert len(sm.list_all_sessions()) == 2

    deleted_count = sm.delete_all_sessions()

    assert deleted_count == 2
    assert sm.list_all_sessions() == []
    assert not (sm.root / key1).exists()
    assert not (sm.root / key2).exists()


def test_delete_all_sessions_on_empty_store_is_a_noop(sm):
    assert sm.delete_all_sessions() == 0
    assert sm.list_all_sessions() == []


# ---------------------------------------------------------------------------
# AuditStep helpers
# ---------------------------------------------------------------------------

def test_make_audit_step_defaults():
    node = make_audit_step("filter_row", {"column": "x", "op": "eq", "value": "a"})
    assert node["active"] is True
    assert node["reason"] == ""
    assert "id" in node
    assert "created_at" in node



# ---------------------------------------------------------------------------
# Label helpers (REPRO-SESSION-LABELS-1, #50)
# ---------------------------------------------------------------------------


def test_set_get_label_via_the_register(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    sm.set_session_label(sid, "updated")
    assert sm.get_session_label(sid) == "updated"


def test_label_works_before_any_save_exists(sm, tmp_path):
    """A brand-new session (a register only, no Apply yet) can be labelled."""
    sid = seed_session(sm, tmp_path / "d")
    assert sm.get_session_label(sid).startswith("my_pipeline (20"), "the default label: the recipe and the day the session was made (D-1708)"
    sm.set_session_label(sid, "first label, before any Apply")
    assert sm.get_session_label(sid) == "first label, before any Apply"


def test_set_session_label_on_unknown_session_is_a_noop(sm):
    sm.set_session_label("s_nonexistent", "x")  # no register: must not raise
    assert sm.get_session_label("s_nonexistent") == ""


def test_label_survives_a_new_data_or_recipe_record(sm, tmp_path):
    """The register is found again and updated, never rewritten from nothing: its label is kept when the recipe hash or the metadata changes."""
    files = data_files(tmp_path / "d")
    sid = seed_session(sm, tmp_path / "d", files=files)
    sm.set_session_label(sid, "kept across the update")
    sm.ensure_register("my_pipeline", data_files(tmp_path / "d", meta="sample_id\tspecies\nS1\tdog\n"))
    assert sm.get_session_label(sid) == "kept across the update"


# ---------------------------------------------------------------------------
# Stored formats on disk (characterization for the configuration rename, ADR-091)
# The key names below are written into saved sessions. The rename changes them and
# ships a migration; these tests pin today's names so the change is deliberate.
# ---------------------------------------------------------------------------

def test_stored_register_key_names(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    raw = json.loads((sm.root / sid / "session.json").read_text())
    assert {"schema_version", "session_id", "revision", "data_analysis_recipe_id", "data_analysis_recipe_sha256", "main_data", "metadata_versions",
            "current_metadata_version", "audits", "current_audit", "events", "recipe_copy"} <= set(raw) and "recipe_snapshots" not in raw
    assert raw["schema_version"] == SESSION_FORMAT_VERSION == 11


def test_stored_t3_ghost_key_names(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    path = sm.write_t3_ghost(sid, [a_step()], {})
    raw = json.loads(Path(path).read_text())
    assert {"session_id", "audit_id", "data_analysis_recipe_id", "data_analysis_recipe_sha256", "main_data_hash", "saved_at",
            "schema_version", "audit_pipeline", "plot_overrides"} <= set(raw)
    assert "tier_toggle" not in raw   # PROVISIONAL (D-0312 work): the view is not stored in a session file
    assert path.parent.name == sm.read_register(sid)["current_audit"] and path.parent.parent.name == "audits"


def test_a_zip_with_the_id_log_copy_imports(sm, tmp_path, tmp_location):
    """D-0983: the extra id log copy in the zip does not break the import."""
    from utils.id_log import log_path
    from app.modules.app_root import app_folder
    sid = seed_session(sm, tmp_path / "d1")
    folder = app_folder(tmp_location, "id_logs")
    folder.mkdir(parents=True, exist_ok=True)
    log_path(folder, sid).write_text("checks: []\n")
    data = sm.export_session_zip(sid)
    sm.delete_session(sid)
    assert sm.import_session_zip(data) == sid


def test_import_restores_the_id_log_copy_into_the_app_folder_and_not_into_the_session_folder(sm, tmp_path, tmp_location):
    """D-0983 (ES-3): the id log the zip carries is restored into the app folder's logs/id_logs under the session's key, and the copy is not left inside the stored session folder.
    MUTATION: do not restore it on import and this fails."""
    from utils.id_log import log_path
    from app.modules.app_root import app_folder
    sid = seed_session(sm, tmp_path / "d1")
    folder = app_folder(tmp_location, "id_logs")
    folder.mkdir(parents=True, exist_ok=True)
    log_path(folder, sid).write_text("checks: []\n")
    data = sm.export_session_zip(sid)
    sm.delete_session(sid)
    assert list(folder.iterdir()) == []
    sm.import_session_zip(data)
    assert [p.name for p in folder.iterdir()] == [log_path(folder, sid).name]
    assert log_path(folder, sid).read_text() == "checks: []\n"
    assert not (sm.root / sid / log_path(folder, sid).name).exists()
