"""Steps cannot mix across datasets, in the RUNNING session (S1; Eve 2026-11-28, M721 point 1: "We can not have steps mixing - fix"; M727: a register per main dataset).

Before S1 a data file that changed on disk (a Data Import) while audit steps were in the view left the steps in the view and the next save wrote them under the new data's key
(the known gap this file used to pin, RAN on 2026-11-28). Now the view moves to ANOTHER session (the register of the recipe on the data now on disk), the steps of the session it
left are set aside under its id, the view starts with none, and a save is addressed to the session the view is on: nothing of the old data can be written under the new. A change of
the METADATA only is the same session: the steps stay (the metadata is updatable, M723 to M726); an edit of the template of the same name does not change the session (W2: it keeps its copy).

Mutation index (each seen failing):
  MUTATION L1  `_move_steps` returns the state with the steps (the old behaviour: the steps follow the data)
  MUTATION L2  `_move_steps` forgets to set the steps aside (they are lost for the old data)
  MUTATION L3  `main_tables` counts the metadata as main data (a metadata-only change moves the view to another session)

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_cannot_mix_live.py -q
"""
import json

from shiny import reactive

from app.modules.audit_session_save import save_audit_session
from app.modules.session_manager import make_audit_step
from app.tests.test_session_keys_missing_told import Home


def _step(reason):
    return make_audit_step("filter_row", {"column": "a", "op": "eq", "value": 1, "dtype": "Int64"}, reason, place="T3:p")


def _state(home):
    with reactive.isolate():
        return home.home_state.get()


def _put_steps(home, *reasons):
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "audit_pipeline": [_step(r) for r in reasons]})


def _saves(home, session_id):
    return sorted((home.manager.root / session_id).glob("audits/*/audit_*.json"))


def _reasons(path):
    return [n["reason"] for n in json.loads(path.read_text())["audit_pipeline"]]


def _change_data(home):
    """Other main data in the view, as a Data Import gives it (W5: the view reads only the session's copies, so a file changed at its place outside the app changes
    nothing the view reads): the data file with one more line, copied in and read by its table."""
    from app.modules import session_data
    held = home.orchestrator.session_files("tiny")
    table = next(t for t, f in held.items() if f.sha256 == session_data.sha256_of(home.world.data_file))
    up = home.world.root / "upload" / f"changed_{len(list((home.world.root / 'upload').glob('*'))) if (home.world.root / 'upload').is_dir() else 0}.tsv"
    up.parent.mkdir(parents=True, exist_ok=True)
    up.write_text(home.world.data_file.read_text() + "z\t9\n")
    stored, _ = session_data.put(home.orchestrator.intake_dir, up, up.name, ".tsv")
    home.orchestrator.set_session_files("tiny", {**held, table: stored})


def test_steps_do_not_follow_a_change_of_the_data_file(tmp_path, monkeypatch):
    """MUTATION L1 fails here."""
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    _put_steps(home, "made on the first data")
    assert save_audit_session(_state(home), home.manager) is None
    _change_data(home)
    home.sync()
    state = _state(home)
    assert state["session_id"] and state["session_id"] != first, "the control: the app found that this is another session"
    assert state["audit_pipeline"] == [], "no step of the earlier data is in the view of the new data"
    assert any("not applied to the data now loaded" in m for t, m in home.notes if t == "warning"), home.notes


def test_a_save_after_the_change_writes_nothing_of_the_old_data_under_the_new(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    _put_steps(home, "made on the first data")
    save_audit_session(_state(home), home.manager)
    old_saves = [(p.name, p.read_text()) for p in _saves(home, first)]
    _change_data(home)
    home.sync()
    second = _state(home)["session_id"]
    assert save_audit_session(_state(home), home.manager) is None          # a save on the new data
    for path in _saves(home, second):
        assert "made on the first data" not in _reasons(path), "nothing of the earlier data is written under the new"
    assert [(p.name, p.read_text()) for p in _saves(home, first)] == old_saves, "the earlier session is untouched"
    assert home.manager.read_register(second)["audits"][0]["audit_of"] == second


def test_the_steps_of_the_earlier_data_come_back_when_that_data_is_loaded_again(tmp_path, monkeypatch):
    """MUTATION L2 fails here: a set-aside step is not lost."""
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    original = home.orchestrator.session_files("tiny")
    _put_steps(home, "made on the first data")
    _change_data(home)
    home.sync()
    assert _state(home)["audit_pipeline"] == []
    home.orchestrator.set_session_files("tiny", original)       # the first data are loaded again (the first session's own copies)
    home.sync()
    state = _state(home)
    assert state["session_id"] == first and [n["reason"] for n in state["audit_pipeline"]] == ["made on the first data"]


def test_a_second_change_does_not_make_a_session_for_each_sync(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch)
    home.sync()
    _change_data(home)
    home.sync()
    home.sync()
    home.sync()
    assert len(home.manager.list_all_sessions()) == 2


def _with_metadata(home, tmp_path, text):
    meta = tmp_path / "meta.tsv"
    meta.write_text(text)
    real = home.orchestrator.get_source_files
    home.orchestrator.get_source_files = lambda recipe_id: {**real(recipe_id), "metadata_schema": meta}


def test_a_change_of_the_metadata_only_keeps_the_session_and_the_steps(tmp_path, monkeypatch):
    """MUTATION L3 fails here."""
    home = Home(tmp_path, monkeypatch)
    _with_metadata(home, tmp_path, "id\tx\n1\tfoo\n")
    home.sync()
    first = _state(home)["session_id"]
    _put_steps(home, "kept")
    (tmp_path / "meta.tsv").write_text("id\tx\n1\tfoo\n2\tbar\n")      # the metadata is completed
    home.sync()
    state = _state(home)
    assert state["session_id"] == first and [n["reason"] for n in state["audit_pipeline"]] == ["kept"]
    register = home.manager.read_register(first)
    assert register["current_metadata_version"] == "m2" and [e["kind"] for e in register["events"]][-1] == "metadata_update"
    assert not [m for t, m in home.notes if "not applied" in m]
    assert len(home.manager.list_all_sessions()) == 1


def test_an_edited_template_does_not_change_the_session_it_keeps_its_copy(tmp_path, monkeypatch):
    """W2 (D-0954, D-0975, D-0958): the template of the same name is edited after the session was made: the view stays on the same session, runs ITS copy (the edit is not read),
    the register records nothing about the template, and the steps stay."""
    from app.modules import session_register as sr
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    _put_steps(home, "kept")
    record = sr.copy_record(home.manager.read_register(first))
    template = home.world.data_analysis_recipes_dir / "tiny.yaml"
    template.write_text(template.read_text(encoding="utf-8").replace("info: {ui_label: Tiny}", "info: {ui_label: Tiny edited after the session was made}"), encoding="utf-8")
    home.sync()
    state = _state(home)
    assert state["session_id"] == first and state["audit_pipeline"]
    register = home.manager.read_register(first)
    assert sr.copy_record(register) == record and not [e for e in register["events"] if e["kind"] == "recipe_change"]
    assert "edited after" not in home.orchestrator.recipe_file("tiny").read_text(encoding="utf-8")
    assert state["data_analysis_recipe_sha256"] == record["sha256"]


def test_a_session_made_for_data_changed_on_disk_starts_from_the_template_as_it_is_now(tmp_path, monkeypatch):
    """W2, D-1006: the view runs the copy of session A; the template is edited; then a data file changes on disk (other main data, no session yet): the new session B takes the
    template as it is now, not A's copy, and the view runs B's copy. MUTATION W2-S1 (the sync keeps the old run for the new session) fails here."""
    from app.modules import session_register as sr
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    template = home.world.data_analysis_recipes_dir / "tiny.yaml"
    template.write_text(template.read_text(encoding="utf-8").replace("info: {ui_label: Tiny}", "info: {ui_label: Tiny edited before the new data}"), encoding="utf-8")
    _change_data(home)
    home.sync()
    second = _state(home)["session_id"]
    assert second != first
    copy_a, copy_b = (sr.copy_record(home.manager.read_register(s)) for s in (first, second))
    assert copy_a["content_sha256"] != copy_b["content_sha256"]
    assert "edited before the new data" in home.orchestrator.recipe_file("tiny").read_text(encoding="utf-8")
    assert home.orchestrator.recipe_run("tiny").session_id == second


# --- small point 3: the same recipe on the same main data reopens the same session, and the app says so once --------------------------------------

def _reopened(home):
    return [m for t, m in home.notes if "was reopened" in m]


def test_a_session_with_saved_steps_is_reopened_and_told_once(tmp_path, monkeypatch):
    first = Home(tmp_path, monkeypatch)
    first.sync()
    sid = _state(first)["session_id"]
    _put_steps(first, "saved")
    save_audit_session(_state(first), first.manager)
    assert _reopened(first) == [], "a new session is not a reopened one"
    again = Home(tmp_path, monkeypatch)                      # a new page on the same recipe and data: the user folder holds the session
    again.sync()
    again.sync()
    again.sync()
    assert _state(again)["session_id"] == sid and len(again.manager.list_all_sessions()) == 1
    (text,) = _reopened(again)
    assert "delete this session" in text and "restore them" in text, text


def test_a_session_with_no_saved_steps_is_reopened_without_a_notice(tmp_path, monkeypatch):
    first = Home(tmp_path, monkeypatch)
    first.sync()
    again = Home(tmp_path, monkeypatch)
    again.sync()
    assert _reopened(again) == [] and _state(again)["session_id"] == _state(first)["session_id"]


def test_more_than_one_session_of_the_same_recipe_and_data_is_an_error_told_plainly(tmp_path, monkeypatch):
    first = Home(tmp_path, monkeypatch)
    first.sync()
    sid = _state(first)["session_id"]
    from app.tests.register_seed import write_register
    reg = first.manager.read_register(sid)
    from app.modules import session_register as sr
    other = write_register(first.manager, "s_20261128T100299_dddddd", {t: {"path": r["original_name"], "sha256": r["sha256"]} for t, r in reg["main_data"]["files"].items()}, recipe_id=reg["data_analysis_recipe_id"])
    # D-1062: a session is one template CONTENT plus one set of main data, so the second register must hold the same content as the first to be "the same session"
    other["recipe_copy"] = {**other["recipe_copy"], "content_sha256": reg["recipe_copy"]["content_sha256"]}
    sr.write_register(first.manager.root / "s_20261128T100299_dddddd", other)
    again = Home(tmp_path, monkeypatch)
    again.sync()
    errors = again.texts("error")
    assert len(errors) == 1 and "Several sessions of the template" in errors[0] and "Identical" in errors[0] and "Delete" not in errors[0], again.notes


def test_every_event_and_audit_reserves_who_as_not_recorded(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch)
    home.sync()
    sid = _state(home)["session_id"]
    _put_steps(home, "x")
    save_audit_session(_state(home), home.manager)
    register = home.manager.read_register(sid)
    assert register["events"] and all(e["who"] == "not recorded" for e in register["events"])
    assert register["audits"][0]["who"] == "not recorded"


def test_a_failed_registration_followed_by_a_success_keeps_the_steps_of_the_same_data(tmp_path, monkeypatch):
    """Review of S1, L1: the record could not be written once (a disk error), steps were applied on the view with no session id, then the registration succeeded for the SAME recipe on
    the SAME main data. The steps belong to that data: they stay, nothing is set aside and no notice says "data loaded before"."""
    from app.modules.session_manager import SessionManager
    home = Home(tmp_path, monkeypatch)
    real = SessionManager.ensure_register
    monkeypatch.setattr(SessionManager, "ensure_register", lambda self, *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    home.sync()
    assert not _state(home).get("session_id"), "the control: the registration failed, the view has no session id"
    _put_steps(home, "made while the record could not be written")
    monkeypatch.setattr(SessionManager, "ensure_register", real)
    home.sync()
    state = _state(home)
    assert state["session_id"], "the registration succeeded"
    assert [n["reason"] for n in state["audit_pipeline"]] == ["made while the record could not be written"]
    assert not [m for t, m in home.notes if "not applied" in m], home.notes


def test_a_failed_registration_followed_by_a_success_on_other_data_still_sets_the_steps_aside(tmp_path, monkeypatch):
    """The control of the fix above: other main data is another session, with or without a session id before."""
    from app.modules.session_manager import SessionManager
    home = Home(tmp_path, monkeypatch)
    real = SessionManager.ensure_register
    monkeypatch.setattr(SessionManager, "ensure_register", lambda self, *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    home.sync()
    _put_steps(home, "old data")
    monkeypatch.setattr(SessionManager, "ensure_register", real)
    _change_data(home)
    home.sync()
    assert _state(home)["audit_pipeline"] == []
    assert any("not applied to the data now loaded" in m for t, m in home.notes if t == "warning"), home.notes


def _put_pin(home, plot_tab, seed):
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "plot_overrides": {plot_tab: {"random_state": seed}}})


def test_the_seed_pin_does_not_follow_the_view_to_other_data_and_comes_back(tmp_path, monkeypatch):
    """A pin is keyed by plot id and two recipes may share one (D-0771, D-1168): it belongs to its session like the steps. MUTATION P1 (`steps_aside.swap` ignores the pins) fails here."""
    home = Home(tmp_path, monkeypatch)
    home.sync()
    first = _state(home)["session_id"]
    original = home.orchestrator.session_files("tiny")
    _put_pin(home, "subtab_p", 7)
    _change_data(home)
    home.sync()
    state = _state(home)
    assert state["session_id"] != first
    assert state["plot_overrides"] == {}, "the pin of the earlier session is not used in the new one"
    assert save_audit_session({**state, "audit_pipeline": [_step("x")]}, home.manager) is None
    for path in _saves(home, state["session_id"]):
        assert json.loads(path.read_text())["plot_overrides"] == {}, "and is not written under the new session"
    home.orchestrator.set_session_files("tiny", original)
    home.sync()
    state = _state(home)
    assert state["session_id"] == first and state["plot_overrides"] == {"subtab_p": {"random_state": 7}}
