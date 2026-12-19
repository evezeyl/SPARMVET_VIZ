"""One format number for session files (D-0312) and a Restore that refuses a session of another recipe (D-0317).

D-0312: every writer writes `schema_version` (SESSION_FORMAT_VERSION) and every reader compares it: a file with no number, a lower
one or a higher one is refused as a whole with a plain line, nothing is converted. D-0317: a session whose recipe is not the open
recipe is refused on Restore, nothing is applied. The same recipe with another content hash (b) keeps the warning and restores (not
covered by D-0317, tested as unchanged); the same recipe on other main data is refused (G1, S1).

Mutation index (grep "MUTATION"; each seen failing):
  MUTATION F1  `_read_current_json` / `read_register` does not compare the number
  MUTATION F2  the zip import does not compare the number before extraction
  MUTATION F3  `ensure_register` writes over a refused record
  MUTATION F4  `write_t3_ghost` writes `tier_toggle` again
  MUTATION R1  `_restore_session` does not refuse a session of another recipe

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_format_and_recipe.py -q
"""
import io
import json
import re
import zipfile

import pytest
from shiny import reactive

from app.modules import session_register as sr
from app.modules.session_manager import (
    SESSION_FORMAT_VERSION, LegacySessionError, SessionManager, make_audit_step, session_input_id_parts)
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen

OLDER = "was saved by an older version of the app and cannot be opened. Delete it and start a new session."
NEWER = "was saved by a newer version of the app and cannot be opened. Delete it and start a new session."
VARIANTS = [("no number", None, OLDER), ("lower number", 2, OLDER), ("higher number", SESSION_FORMAT_VERSION + 1, NEWER)]
OTHER_KEY = "s_20261128T100299_dddddd"


def _assembly(tmp_path, key=KEY, version=SESSION_FORMAT_VERSION, recipe="tiny", sha="a" * 64):
    """The record of a session as a dict (a register), with the format number as asked."""
    data = sr.new_register(recipe, sha, data_files(tmp_path / "rec_data"), session_id=key)
    data["schema_version"] = version
    if version is None:
        del data["schema_version"]
    return data


def _t3(key=KEY, version=SESSION_FORMAT_VERSION):
    data = {"session_id": key, "saved_at": "2026-11-02T10:00:00",
            "audit_pipeline": [], "plot_overrides": {}}
    if version is not None:
        data["schema_version"] = version
    return data


def _put(sm, key, name, data):
    path = sm.session_dir(key) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return path


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members:
            zf.writestr(name, json.dumps(data))
    return buf.getvalue()


@pytest.fixture
def sm(tmp_path):
    return SessionManager(tmp_path / "user")


def _register(sm, tmp_path, key=KEY, **kw):
    return write_register(sm, key, data_files(tmp_path / "data"), **kw)


# --- writers -------------------------------------------------------------------------------------------------------------

def test_both_writers_write_the_number_and_no_view_value(sm, tmp_path):
    """MUTATION F4 fails here."""
    _register(sm, tmp_path)
    t = sm.write_t3_ghost(KEY, audit_steps=[])
    assert json.loads((sm.root / KEY / "session.json").read_text())["schema_version"] == SESSION_FORMAT_VERSION == 10
    raw = json.loads(t.read_text())
    assert raw["schema_version"] == SESSION_FORMAT_VERSION
    assert "tier_toggle" not in raw and "tier_toggle" not in sm.list_t3_ghosts(KEY)[0]


def test_a_current_file_round_trips(sm, tmp_path):
    _register(sm, tmp_path, label="run")
    step = make_audit_step("filter_row", {"column": "x", "op": "eq", "value": 1}, reason="r", place="T3:p")
    sm.write_t3_ghost(KEY, audit_steps=[step])
    assert sm.read_register(KEY)["label"] == "run"
    assert len(sm.list_t3_ghosts(KEY)[0]["audit_pipeline"]) == 1
    assert [s["session_id"] for s in sm.list_all_sessions()] == [KEY]


# --- every reader refuses -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_the_direct_read_refuses_a_record(sm, tmp_path, name, version, text):
    """MUTATION F1 fails here."""
    _put(sm, KEY, "session.json", _assembly(tmp_path, version=version))
    with pytest.raises(LegacySessionError) as exc:
        sm.read_register(KEY)
    assert str(exc.value) == f"Session {KEY} (session.json) {text}"
    assert "convert" not in str(exc.value).lower() and "migrate" not in str(exc.value).lower()


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_the_direct_read_refuses_a_save(sm, tmp_path, name, version, text):
    _register(sm, tmp_path)
    sm.write_t3_ghost(KEY, audit_steps=[])
    _put(sm, KEY, "audits/a1/audit_29991231T100000.json", _t3(version=version))
    with pytest.raises(LegacySessionError) as exc:
        sm.scan_t3_ghosts(KEY)
    assert text in str(exc.value) and "audit_29991231T100000.json" in str(exc.value)


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_the_session_list_shows_the_refused_session_with_the_line(sm, tmp_path, name, version, text):
    _put(sm, KEY, "session.json", _assembly(tmp_path, version=version))
    listed = sm.list_all_sessions()
    assert len(listed) == 1 and listed[0]["legacy_problem"].endswith(text)


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_a_current_record_with_a_refused_save_is_refused_as_a_whole(sm, tmp_path, name, version, text):
    _register(sm, tmp_path)
    sm.write_t3_ghost(KEY, audit_steps=[])
    _put(sm, KEY, "audits/a1/audit_29991231T100000.json", _t3(version=version))
    listed = sm.list_all_sessions()
    assert len(listed) == 1 and listed[0]["legacy_problem"].endswith(text)


def test_a_folder_of_the_key_named_sessions_is_listed_as_refused_and_never_found_by_the_lookup(sm, tmp_path):
    """The sessions before S1 (an `assembly.json` in a folder named by a key): listed with the plain line so that the user can delete them; the lookup of the open recipe skips them."""
    old = "aaaaaaaaaaaa:bbbbbbbbbbbb"
    _put(sm, old, "assembly.json", {"session_key": old, "data_analysis_recipe_id": "tiny", "schema_version": 6})
    (listed,) = sm.list_all_sessions()
    assert listed["session_id"] == old and listed["legacy_problem"].endswith(OLDER)
    made = sm.ensure_register("tiny", data_files(tmp_path / "data"))
    assert made["session_id"] != old and (sm.root / old / "assembly.json").exists(), "the old folder is left as it is"


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_the_zip_import_refuses_before_extraction_and_writes_nothing(sm, tmp_path, name, version, text):
    """MUTATION F2 fails here."""
    zip_bytes = _zip([(f"{KEY}/session.json", _assembly(tmp_path, version=version))])
    with pytest.raises(LegacySessionError) as exc:
        sm.import_session_zip(zip_bytes)
    assert text in str(exc.value)
    assert not sm.root.exists() or not [p for p in sm.root.rglob("*")]


def test_the_zip_of_a_session_before_the_register_is_refused(sm):
    zip_bytes = _zip([("aaaaaaaaaaaa:bbbbbbbbbbbb/assembly.json", {"session_key": "x", "schema_version": 6})])
    with pytest.raises(LegacySessionError, match="older version of the app"):
        sm.import_session_zip(zip_bytes)
    assert not sm.root.exists() or not [p for p in sm.root.rglob("*")]


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_the_zip_import_refuses_an_old_save_in_a_current_zip(sm, tmp_path, name, version, text):
    zip_bytes = _zip([(f"{KEY}/session.json", _assembly(tmp_path)), (f"{KEY}/audits/a1/audit_20261102T100000.json", _t3(version=version))])
    with pytest.raises(LegacySessionError):
        sm.import_session_zip(zip_bytes)
    assert not sm.root.exists() or not [p for p in sm.root.rglob("*")]


def test_the_zip_of_a_current_session_is_imported(sm, tmp_path):
    assert sm.import_session_zip(_zip([(f"{KEY}/session.json", _assembly(tmp_path))])) == KEY


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_a_refused_record_is_never_written_over_silently(sm, tmp_path, name, version, text):
    """MUTATION F3 fails here: the session the view is on is not rewritten from nothing over a refused file."""
    path = _put(sm, KEY, "session.json", _assembly(tmp_path, version=version))
    before = path.read_bytes()
    with pytest.raises(LegacySessionError) as exc:
        sm.ensure_register("tiny", data_files(tmp_path / "data"), prefer=KEY)
    assert text in str(exc.value)
    assert path.read_bytes() == before


def test_a_label_is_not_written_into_a_refused_file(sm, tmp_path):
    path = _put(sm, KEY, "session.json", _assembly(tmp_path, version=None))
    before = path.read_bytes()
    with pytest.raises(LegacySessionError):
        sm.set_session_label(KEY, "new")
    assert path.read_bytes() == before


def test_old_and_new_sessions_side_by_side_then_the_old_one_is_deleted_and_a_new_one_is_created(sm, tmp_path):
    old_key = "cccccccccccc:dddddddddddd"
    _put(sm, old_key, "assembly.json", {"session_key": old_key, "schema_version": 3})
    _register(sm, tmp_path)
    listed = {s["session_id"]: s for s in sm.list_all_sessions()}
    assert set(listed) == {KEY, old_key}
    assert "legacy_problem" in listed[old_key] and "legacy_problem" not in listed[KEY]
    assert sm.read_register(KEY) is not None
    sm.delete_session(old_key)
    assert [s["session_id"] for s in sm.list_all_sessions()] == [KEY]


def test_the_panel_deletes_a_refused_session(tmp_path, monkeypatch):
    old_key = "cccccccccccc:dddddddddddd"
    screen = Screen(tmp_path, monkeypatch, {f"session_delete_{old_key.replace(':', '_')}": 1})
    _put(screen.manager, old_key, "assembly.json", {"session_key": old_key, "schema_version": 3})
    assert session_input_id_parts([old_key, KEY])[old_key] == old_key.replace(":", "_")
    screen.delete_confirmed()      # D-0378: a refused session is deleted after the same confirmation
    assert not (screen.manager.root / old_key).exists()
    assert (screen.manager.root / KEY).exists()


# --- the Restore of the screen ------------------------------------------------------------------------------------------------

def _state(screen):
    with reactive.isolate():
        return dict(screen.home_state.get())


def _save_step(manager, key=KEY):
    step = make_audit_step("filter_row", {"column": "x", "op": "eq", "value": 1}, reason="r", place="T3:p")
    manager.write_t3_ghost(key, audit_steps=[step])


@pytest.mark.parametrize("name, version, text", VARIANTS)
def test_a_restore_of_a_refused_session_says_so_and_changes_nothing(tmp_path, monkeypatch, name, version, text):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _put(screen.manager, KEY, "session.json", _assembly(tmp_path, version=version))
    before = _state(screen)
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and errors[0].endswith(text), screen.notes
    assert _state(screen) == before


# D-0317 (a): another recipe id is refused and nothing is applied
def test_a_session_of_another_recipe_is_refused_and_nothing_is_applied(tmp_path, monkeypatch):
    """MUTATION R1 fails here."""
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe="other_recipe")
    _save_step(screen.manager)
    before = _state(screen)
    screen.run("_handle_session_actions")
    assert screen.texts("error") == [f"❌ Session {KEY} belongs to another recipe (tiny). Open that recipe first, then restore the session."]
    assert screen.texts("warning") == [] and screen.texts("message") == []
    assert _state(screen) == before and "audit_pipeline" not in before


def test_the_refusal_names_the_label_when_there_is_one(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe="other_recipe")
    screen.manager.set_session_label(KEY, "my run")
    screen.run("_handle_session_actions")
    assert "Session my run belongs to another recipe (tiny)." in screen.texts("error")[0]


def test_no_open_recipe_refuses_too_and_applies_nothing(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe="")
    _save_step(screen.manager)
    before = _state(screen)
    screen.run("_handle_session_actions")
    assert "no recipe is open" in screen.texts("error")[0]
    assert _state(screen) == before


# D-0317 (b): the same recipe id with another content hash is NOT covered. W2: a view runs the session's own flat copy of its template (`test_session_copy_restore.py`), never compared
# with the template on disk; this scene has no orchestrator: the Restore goes through and says nothing about a recipe version
def test_the_same_recipe_with_another_content_hash_restores_when_there_is_no_recipe_to_compare_with(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _save_step(screen.manager)
    with reactive.isolate():
        screen.home_state.set({**screen.home_state.get(), "data_analysis_recipe_sha256": "e" * 64})
    screen.run("_handle_session_actions")
    assert screen.texts("warning") == [] and not [m for m in screen.texts() if "recipe" in m and "version" in m], screen.notes
    assert screen.texts("error") == []
    assert _state(screen)["audit_pipeline"]


# G1 (Eve 2026-11-28, S1): the same recipe, other main data: refused, nothing applied (see also test_steps_cannot_mix_restore.py)
def test_the_same_recipe_on_other_main_data_is_refused_and_nothing_is_applied(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    _save_step(screen.manager)
    with reactive.isolate():
        screen.home_state.set({**screen.home_state.get(), "data_files": data_files(tmp_path / "other", main="sample_id\tgene\nS7\tmecA\n")})
    screen.run("_handle_session_actions")
    assert any("other data" in e for e in screen.texts("error")), screen.notes
    assert not _state(screen).get("audit_pipeline")


def test_the_session_list_still_lists_a_session_of_another_recipe(sm, tmp_path):
    _register(sm, tmp_path, recipe_id="recipe_a")
    listed = sm.list_all_sessions()
    assert [(s["session_id"], s["data_analysis_recipe_id"]) for s in listed] == [(KEY, "recipe_a")]


# --- a session file whose JSON is not a mapping (a list, a number, text): refused as unreadable, plain line, no traceback ---

NOT_MAPPINGS = [("a list", [1, 2]), ("a number", 7), ("text", "hello")]


@pytest.mark.parametrize("name, value", NOT_MAPPINGS)
def test_the_direct_read_of_a_non_mapping_file_says_which_file_in_plain_words(sm, name, value):
    path = sm.session_dir(KEY) / "session.json"
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match=re.escape(f"(session.json) is not a session file: it holds {type(value).__name__}, not the record of a session")) as exc:
        sm.read_register(KEY)
    text = str(exc.value)
    assert text.startswith(f"Session {KEY} (session.json) is not a session file")
    assert not isinstance(exc.value, (AttributeError, LegacySessionError)) and "Traceback" not in text


@pytest.mark.parametrize("name, value", NOT_MAPPINGS)
def test_the_list_names_such_a_record_as_unreadable_not_as_a_crash(sm, name, value):
    (sm.session_dir(KEY) / "session.json").write_text(json.dumps(value))
    sessions, unreadable = sm.scan_sessions()
    assert sessions == [] and len(unreadable) == 1
    assert unreadable[0]["kind"] == "session" and "is not a session file" in unreadable[0]["reason"]


@pytest.mark.parametrize("name, value", NOT_MAPPINGS)
def test_a_non_mapping_save_is_named_as_skipped(sm, tmp_path, name, value):
    _register(sm, tmp_path)
    sm.write_t3_ghost(KEY, audit_steps=[])
    bad = sm.root / KEY / "audits" / "a1" / "audit_29991231T100000.json"
    bad.write_text(json.dumps(value))
    saves, skipped = sm.scan_t3_ghosts(KEY)
    assert len(saves) == 1 and [s["name"] for s in skipped] == [bad.name] and "is not a session file" in skipped[0]["reason"]


@pytest.mark.parametrize("name, value", NOT_MAPPINGS)
def test_the_zip_import_refuses_a_non_mapping_file_and_extracts_nothing(sm, tmp_path, name, value):
    from app.modules.session_manager import SessionImportRefused
    for members in ([(f"{KEY}/session.json", value)],
                    [(f"{KEY}/session.json", _assembly(tmp_path)), (f"{KEY}/audits/a1/audit_20261102T100000.json", value)]):
        with pytest.raises(SessionImportRefused) as exc:
            sm.import_session_zip(_zip(members))
        assert "nothing was written" in str(exc.value) and "is not a session file" in str(exc.value)
        assert "session.json" in str(exc.value) or "audit_20261102T100000" in str(exc.value)
        assert not sm.root.exists() or not [p for p in sm.root.rglob("*")]


@pytest.mark.parametrize("name, value", NOT_MAPPINGS)
def test_a_damaged_record_of_the_open_session_is_told_not_written_over(sm, tmp_path, name, value):
    """Before S1 the record was written again and its label was lost (and said so); a register is never rewritten from nothing."""
    path = sm.session_dir(KEY) / "session.json"
    path.write_text(json.dumps(value))
    with pytest.raises(ValueError, match="is not a session file"):
        sm.ensure_register("tiny", data_files(tmp_path / "data"), prefer=KEY)
    assert json.loads(path.read_text()) == value


def test_a_truncated_record_of_the_open_session_is_told_not_written_over(sm, tmp_path):
    path = sm.session_dir(KEY) / "session.json"
    path.write_text("{ truncated")
    with pytest.raises(ValueError):
        sm.ensure_register("tiny", data_files(tmp_path / "data"), prefer=KEY)
    assert path.read_text() == "{ truncated"
