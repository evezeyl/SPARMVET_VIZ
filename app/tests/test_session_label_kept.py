"""The name (label) of a session is kept: after a restart (a new SessionManager reads the register from disk), in the session list and through the zip export and import.

# @deps
# consumes: app/modules/session_manager.py (set_session_label, get_session_label, list_all_sessions, export_session_zip, import_session_zip)
# @end_deps

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_session_label_kept.py -q
"""
from app.modules.session_manager import SessionManager
from app.tests.register_seed import a_step, data_files, seed_session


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


# -- imports follow the same rule (D-1708, D-1709): an imported label is kept unless it equals a stored one ------------------------------------------------
def _zip_of(tmp_path, name, label):
    sm = SessionManager(tmp_path / name)
    sid = seed_session(sm, tmp_path / f"d_{name}", files=data_files(tmp_path / f"d_{name}", main=f"sample_id\tgene\n{name}\tblaZ\n"))
    sm.set_session_label(sid, label)
    return sm.export_session_zip(sid)


def test_an_imported_label_is_kept_when_no_stored_session_has_it(tmp_path):
    other = SessionManager(tmp_path / "b")
    seed_session(other, tmp_path / "db", label="something else")
    new_id = other.import_session_zip(_zip_of(tmp_path, "a", "travels"))
    assert other.get_session_label(new_id) == "travels"


def test_an_imported_label_that_equals_a_stored_one_gets_the_first_free_number(tmp_path):
    other = SessionManager(tmp_path / "b")
    seed_session(other, tmp_path / "db", label="same name")
    first = other.import_session_zip(_zip_of(tmp_path, "a", "same name"))
    second = other.import_session_zip(_zip_of(tmp_path, "c", "same name"))
    assert other.get_session_label(first) == "same name (2)" and other.get_session_label(second) == "same name (3)"
    assert [s for s in other.list_all_sessions() if s["label"] == "same name"] and len({s["label"] for s in other.list_all_sessions()}) == 3


def test_a_replacing_import_does_not_number_itself_against_the_session_it_replaces(tmp_path):
    sm = SessionManager(tmp_path / "a")
    sid = seed_session(sm, tmp_path / "d", label="mine")
    zipped = sm.export_session_zip(sid)
    sm.write_t3_ghost(sid, [a_step()], {})      # the stored session now differs in its audit steps, so the zip is no duplicate
    assert sm.import_session_zip(zipped, on_exists="replace") == sid
    assert sm.get_session_label(sid) == "mine"


def test_the_label_of_a_keep_both_copy_goes_through_the_same_check(tmp_path, monkeypatch):
    import app.modules.session_import as si
    sm = SessionManager(tmp_path / "a")
    sid = seed_session(sm, tmp_path / "d", label="taken")
    zipped = sm.export_session_zip(sid)
    sm.write_t3_ghost(sid, [a_step()], {})
    real = si.mark_as_imported_copy

    def clashing(folder, new_id, original_id):
        real(folder, new_id, original_id)
        import json
        reg = json.loads((folder / "session.json").read_text())
        reg["label"] = "taken"
        (folder / "session.json").write_text(json.dumps(reg))
    monkeypatch.setattr(si, "mark_as_imported_copy", clashing)
    copy = sm.import_session_zip(zipped, on_exists="keep_both")
    assert copy != sid and sm.get_session_label(copy) == "taken (2)" and sm.get_session_label(sid) == "taken"
