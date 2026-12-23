"""The name (label) of a session is kept: after a restart (a new SessionManager reads the register from disk), in the session list and through the zip export and import.

# @deps
# consumes: app/modules/session_manager.py (set_session_label, get_session_label, list_all_sessions, export_session_zip, import_session_zip)
# @end_deps

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_session_label_kept.py -q
"""
from app.modules.session_manager import SessionManager
from app.tests.register_seed import data_files, seed_session


def test_label_is_read_again_by_a_new_manager_and_listed(tmp_path):
    root = tmp_path / "user"
    sm = SessionManager(root)
    sid = seed_session(sm, tmp_path / "d")
    sm.set_session_label(sid, "my own name")
    again = SessionManager(root)      # what a restart does: nothing in memory, only the register on disk
    assert again.get_session_label(sid) == "my own name"
    assert [s["label"] for s in again.list_all_sessions() if s.get("session_id") == sid] == ["my own name"]


def test_label_survives_the_zip_export_and_import(tmp_path):
    sm = SessionManager(tmp_path / "a")
    sid = seed_session(sm, tmp_path / "d")
    sm.set_session_label(sid, "travels with the zip")
    other = SessionManager(tmp_path / "b")
    new_id = other.import_session_zip(sm.export_session_zip(sid))
    assert other.get_session_label(new_id) == "travels with the zip"


def test_a_default_label_is_given_when_none_is_typed(tmp_path):
    sm = SessionManager(tmp_path / "a")
    sid = seed_session(sm, tmp_path / "d")
    label = sm.get_session_label(sid)
    assert label.startswith("my_pipeline (") and label.endswith(")") and "amr.tsv" not in label


def test_a_second_session_of_the_same_recipe_the_same_day_gets_a_number_and_a_deleted_one_leaves_the_others_as_they_are(tmp_path):
    sm = SessionManager(tmp_path / "a")
    first = seed_session(sm, tmp_path / "d1", files=data_files(tmp_path / "d1", main="sample_id\tgene\nS1\tblaZ\n"))
    second = seed_session(sm, tmp_path / "d2", files=data_files(tmp_path / "d2", main="sample_id\tgene\nS2\tblaZ\n"))
    third = seed_session(sm, tmp_path / "d3", files=data_files(tmp_path / "d3", main="sample_id\tgene\nS3\tblaZ\n"))
    base = sm.get_session_label(first)
    assert sm.get_session_label(second) == base + " (2)" and sm.get_session_label(third) == base + " (3)"
    sm.delete_session(second)
    assert sm.get_session_label(first) == base and sm.get_session_label(third) == base + " (3)", "an existing label never changes by itself"
    fourth = seed_session(sm, tmp_path / "d4", files=data_files(tmp_path / "d4", main="sample_id\tgene\nS4\tblaZ\n"))
    assert sm.get_session_label(fourth) == base + " (2)", "the free number is taken again; nothing is renumbered"
