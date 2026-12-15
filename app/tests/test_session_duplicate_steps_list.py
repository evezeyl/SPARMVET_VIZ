"""D-1325: the duplicate rule has ONE steps checksum (`steps_hash_of_save`) for the import and the session list, and the list says when a session was last changed and by whom.

The import part (same recipe, data and steps refused; other steps kept both) is `test_session_import_one_reader.py` rows 12 and 12b; here the same two cases are asserted through the
list (the two sessions of row 12b carry different `steps_hash`, two equal saves the same one) and the last change.
Not decided (reported): which session a fresh upload of the same data opens when two sessions with other steps exist (`SessionManager.ensure_register` raises `DuplicateSessions`).
MUTATIONS: M1 `steps_hash_of_save` ignores the steps -> the hash test fails; M2 `last_change` ignores the save time -> the last change test fails.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_session_duplicate_steps_list.py -q
"""
from __future__ import annotations

from app.modules import session_register as sr
from app.modules.session_manager import steps_hash_of_save
from app.tests.test_session_import_one_reader import BIG, Wide, empty_app, make_session, step


def test_the_steps_checksum_tells_other_steps_apart_and_equal_steps_alike():
    first = step("T1:T")
    one, two = {"audit_pipeline": [first]}, {"audit_pipeline": [first, step("T3:p", reason="drop s2", value="B")]}
    assert steps_hash_of_save(one) == steps_hash_of_save({"audit_pipeline": [dict(first)]})
    assert steps_hash_of_save(one) != steps_hash_of_save(two)
    assert steps_hash_of_save(None) == steps_hash_of_save({"audit_pipeline": []})


def test_the_list_carries_the_steps_checksum_of_each_session_and_the_kept_both_sessions_differ(tmp_path):
    world = Wide(tmp_path / "exporting")
    manager, sid = make_session(world, [step("T1:T")])
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, [step("T1:T"), step("T3:p", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)
    importing = empty_app(tmp_path)
    importing.import_session_zip(zip_one, limits=BIG)
    kept = importing.import_session_zip(zip_two, limits=BIG, on_exists="keep_both")
    by_id = {s["session_id"]: s for s in importing.list_all_sessions()}
    assert by_id[sid]["steps_hash"] and by_id[kept]["steps_hash"] and by_id[sid]["steps_hash"] != by_id[kept]["steps_hash"]
    assert by_id[sid]["main_data_hash"] == by_id[kept]["main_data_hash"]      # the same data: only the steps tell them apart


def test_the_last_change_is_the_newer_of_the_register_write_and_the_newest_save():
    register = {"last_used": "2026-12-01T10:00:00+01:00", "events": [{"who": "not recorded"}]}
    assert sr.last_change(register, "2026-12-05T09:00:00+01:00")[0] == "2026-12-05T09:00:00+01:00"
    assert sr.last_change(register, "2026-11-01T09:00:00+01:00")[0] == "2026-12-01T10:00:00+01:00"
    assert sr.last_change(register, "")[0] == "2026-12-01T10:00:00+01:00"


def test_who_is_not_recorded_until_the_app_has_a_user_and_a_recorded_name_is_shown():
    assert sr.last_change({}, "") == ("", sr.WHO_NOT_RECORDED)
    assert sr.last_change({"last_used": "2026-12-01T10:00:00+01:00", "events": [{"who": "not recorded"}, {"who": "AB"}]})[1] == "AB"


def test_a_real_session_lists_its_last_change(tmp_path):
    world = Wide(tmp_path / "exporting")
    manager, sid = make_session(world, [step("T1:T")])
    entry = next(s for s in manager.list_all_sessions() if s["session_id"] == sid)
    assert entry["last_changed_at"] and entry["last_changed_by"] == sr.WHO_NOT_RECORDED
    assert entry["last_changed_at"] >= entry["latest_t3_saved_at"]


# -- D-1325 option (b), PROVISIONAL: other steps are no duplicate anywhere ------------------------------------------------------------

def _kept_both(tmp_path):
    from app.tests.test_session_import_one_reader import BIG
    world = Wide(tmp_path / "exporting")
    manager, sid = make_session(world, [step("T1:T")])
    zip_one = manager.export_session_zip(sid)
    manager.write_t3_ghost(sid, [step("T1:T"), step("T3:p", reason="drop s2", value="B")], {})
    zip_two = manager.export_session_zip(sid)
    importing = empty_app(tmp_path)
    importing.import_session_zip(zip_one, limits=BIG)
    kept = importing.import_session_zip(zip_two, limits=BIG, on_exists="keep_both")
    return importing, sid, kept


def _lookup(manager, sid):
    register = manager.read_register(sid)
    return register["data_analysis_recipe_id"], register["main_data"]["files"], sr.copy_content_of(register)


def test_two_sessions_with_other_steps_are_not_listed_as_duplicates():
    from app.modules.session_manager import identical_sessions
    base = {"data_analysis_recipe_id": "r", "main_data_hash": "h"}
    assert identical_sessions([{**base, "session_id": "a", "steps_hash": "x"}, {**base, "session_id": "b", "steps_hash": "y"}]) == {}
    assert identical_sessions([{**base, "session_id": "a", "steps_hash": "x"}, {**base, "session_id": "b", "steps_hash": "x"}]) == {"a": ["b"], "b": ["a"]}


def test_a_load_of_data_with_two_sessions_of_other_steps_opens_none_and_says_to_choose(tmp_path):
    import pytest
    from app.modules.session_manager import DuplicateSessions
    importing, sid, kept = _kept_both(tmp_path)
    recipe_id, files, content = _lookup(importing, sid)
    with pytest.raises(DuplicateSessions) as err:
        importing.find_session(recipe_id, files, content)
    assert "Continue" in str(err.value) and "Identical" not in str(err.value)
    with pytest.raises(DuplicateSessions) as err2:
        importing.ensure_register(recipe_id, files)
    assert "Continue" in str(err2.value) and "Identical" not in str(err2.value)


def test_the_open_session_is_kept_while_two_sessions_of_other_steps_exist(tmp_path):
    importing, sid, kept = _kept_both(tmp_path)
    recipe_id, files, _content = _lookup(importing, sid)
    assert importing.ensure_register(recipe_id, files, prefer=kept)["session_id"] == kept


def test_two_sessions_with_the_same_steps_stay_both_and_the_line_says_they_are_identical(tmp_path):
    import pytest, shutil
    from app.modules.session_manager import DuplicateSessions
    importing, sid, kept = _kept_both(tmp_path)
    recipe_id, files, content = _lookup(importing, sid)
    # give the older session the steps of the other one: now they are the same
    importing.write_t3_ghost(sid, importing.list_t3_ghosts(kept)[0]["audit_pipeline"], {})
    with pytest.raises(DuplicateSessions) as err:
        importing.find_session(recipe_id, files, content)
    assert "Identical (same recipe, data and audit steps)" in str(err.value) and "Delete" not in str(err.value)      # D-1339
