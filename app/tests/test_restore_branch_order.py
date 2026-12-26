"""The checks at the start of a Restore of a session whose recipe is not the open one (D-1252; Eve 2026-12-21 retired D-0317; its first half is replaced by D-1696).

- a session of ANOTHER recipe that IS in the deployment runs on its own copy: the selector moves to its recipe, the session's copy runs, not the template;
- a session whose template is NOT in the deployment, with its copy usable, runs on its own copy (D-1252): the view is moved to the copy;
- a session whose template is NOT in the deployment, with no usable copy, is refused once with the D-1252 line ("This session cannot run"), nothing is moved.

Mutation index (each made once, the named test failed):
  O1 a refusal of another recipe is put back before the own-copy branch            -> test_an_absent_template_with_its_copy_runs_on_the_copy
  O2 the own-copy branch takes only recipes that are not listed                   -> test_another_listed_recipe_runs_on_its_own_copy_not_the_template
  O4 the own-copy branch does not set the session's run for a listed recipe       -> test_another_listed_recipe_runs_on_its_own_copy_not_the_template
  O5 the version check is skipped on the own-copy path                           -> test_another_listed_recipe_with_another_software_version_is_still_refused
  O6 the recipe check of the copy is skipped on the own-copy path                 -> test_another_listed_recipe_whose_copy_fails_the_recipe_check_is_still_refused
  O3 the own-copy branch does not refuse a copy that is gone                      -> test_an_absent_template_without_its_copy_is_refused_once
  O7 the data, save and checksum checks are made only after the view has moved    -> test_a_late_refusal_of_a_session_of_another_recipe_leaves_the_view_as_it_was

  O8 the data files are not put back after the data check of a refused Restore     -> test_a_refused_restore_puts_the_views_own_data_files_back

  O11 a fault of the app in the drop rules leaves the session's data in the view   -> test_a_fault_of_the_app_in_the_drop_rules_*
  O10 the drops are judged before the session's data is switched in            -> test_continue_on_a_view_that_has_no_data_yet_*
  O9 the gate is asked before the checks                                          -> test_a_restore_that_will_be_refused_does_not_ask_*

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_branch_order.py -q
"""
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
from shiny import reactive, ui

import app.handlers.session_handlers as session_handlers
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.modules.session_data import SessionFile
from app.tests.register_seed import a_step, data_files
from app.tests.test_one_plot_drop_gate import recipe
from app.tests.test_restore_later_use_drop import node as drop_node
from app.tests.test_session_copy_restore import DEMO, _template
from app.tests.test_session_data import TinyView
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen


class RecordingView(TinyView):
    """A view's real file lookup over the two tables of `data_files`; the calls of the own-copy branch are recorded."""

    def __init__(self, files, folder):
        super().__init__(files, folder)
        self.copy_only_calls, self.runs, self.used = [], [], [{}]

    def set_session_files(self, recipe_id, files):
        self.used.append(dict(files or {}))
        super().set_session_files(recipe_id, files)

    def add_copy_only(self, recipe_id):
        self.copy_only_calls.append(recipe_id)
        super().add_copy_only(recipe_id)

    def set_recipe_run(self, recipe_id, run):
        self.runs.append((recipe_id, run))
        super().set_recipe_run(recipe_id, run)


def _scene(tmp_path, monkeypatch, *, listed: bool, copy_gone: bool = False, gate=None, open_recipe: str = "other_open", extra: dict | None = None):
    """A session of the demo template with its copy and one save, restored from a view whose open recipe is `other_open`; the deployment lists the demo template or not."""
    view = RecordingView(data_files(tmp_path / "data"), tmp_path / "recipes")
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe=open_recipe, extra={"orchestrator": view, "restore_gate": gate, **(extra or {})})
    discovered = {"other_open": "x.yaml", **({DEMO: "y.yaml"} if listed else {})}
    updates = []
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(
        is_enabled=lambda flag: True, discovered_data_analysis_recipes=discovered, available_data_analysis_recipes=discovered,
        recipe_selector_choices=lambda listed_, copy_only=None: dict(listed_)))
    monkeypatch.setattr(ui, "update_select", lambda *a, **k: updates.append((a, k)))
    copy = rc.import_template(_template(tmp_path / "recipes"))
    shutil.rmtree(screen.manager.root / KEY)
    record = rc.keep(screen.manager.root / KEY, copy, "2026-12-01T10:00:00", "ST22 Dummy Dataset")
    sr.write_register(screen.manager.root / KEY, sr.new_register(DEMO, "", screen.files, session_id=KEY, recipe_copy=record))
    screen.manager.write_t3_ghost(KEY, [a_step()], {}, recipe_sha256=copy.sha256)
    if copy_gone:
        (screen.manager.folder_of(KEY) / record["copy_path"]).unlink()
    return screen, view, updates


def _keep_upload(screen) -> Path:
    """The session holds its own copy of the table `amr` (an upload), as a session made through Data Import does; returns the copy."""
    register = screen.manager.read_register(KEY)
    kept = screen.manager.folder_of(KEY) / "data" / "kept.tsv"
    kept.parent.mkdir(exist_ok=True)
    shutil.copy(screen.files["amr"]["path"], kept)
    register["main_data"]["files"]["amr"].update(stored=True, copy_path="data/kept.tsv", original_name="upload.tsv")
    sr.write_register(screen.manager.root / KEY, register)
    return kept


def _edit_save(screen, key, value):
    found = sorted(screen.manager.folder_of(KEY).rglob("*"))
    saves = [p for p in found if p.name.startswith(("audit_", "t3_")) and p.suffix == ".json"]
    assert len(saves) == 1, found
    [save] = saves
    content = json.loads(save.read_text(encoding="utf-8"))
    assert key in content
    content[key] = value
    save.write_text(json.dumps(content), encoding="utf-8")


def _other_data(screen):
    Path(screen.files["amr"]["path"]).write_text("sample_id\tgene\nS9\tother\n", encoding="utf-8")


LATE_REFUSALS = {
    "other_data": (_other_data, "was made on other data"),
    "save_of_other_data": (lambda screen: _edit_save(screen, "main_data_hash", "f" * 64), "was made on other data"),
    "steps_changed": (lambda screen: _edit_save(screen, "audit_steps_sha256", "f" * 64), "do not match their recorded checksum"),
}


@pytest.mark.parametrize("how", sorted(LATE_REFUSALS))
@pytest.mark.parametrize("listed", [True, False])
def test_a_late_refusal_of_a_session_of_another_recipe_leaves_the_view_as_it_was(tmp_path, monkeypatch, listed, how):
    """RESTORE-REFUSAL-LEAVES-VIEW: every check is made before anything is switched (as the imports of ADR-108). The selector is not moved, no run, copy, copy-only entry or
    session file is left in the view, the state is untouched, and the reason is said once."""
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=listed)
    spoil, words = LATE_REFUSALS[how]
    spoil(screen)
    with reactive.isolate():
        before = dict(screen.home_state.get())
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert words in text
    assert updates == []                                                                # the selector does not move
    assert view._recipe_runs == {} and view.copy_only == frozenset() and view.session_files(DEMO) == {}
    with reactive.isolate():
        assert dict(screen.home_state.get()) == before
    assert not screen.texts("message"), screen.notes
    assert screen.manager.read_register(KEY)["events"][-1]["outcome"] == "refused"


@pytest.mark.parametrize("listed", [True, False])
def test_a_refused_restore_puts_the_views_own_data_files_back(tmp_path, monkeypatch, listed):
    """The data check reads the session's kept upload (the view is switched to it for that reading only); a Restore refused after it leaves the view on the files it had."""
    screen, view, _ = _scene(tmp_path, monkeypatch, listed=listed)
    kept = _keep_upload(screen)
    own = tmp_path / "other_upload.tsv"
    own.write_text("sample_id\tgene\nS2\tmecA\n", encoding="utf-8")
    mine = {"amr": SessionFile(path=own, rel=own.name, sha256="b" * 64, original_name=own.name)}
    view.set_session_files(DEMO, mine)
    LATE_REFUSALS["steps_changed"][0](screen)
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert LATE_REFUSALS["steps_changed"][1] in text
    assert view.session_files(DEMO) == mine
    assert any("amr" in f and f["amr"].path == kept for f in view.used), "the reading did switch the view to the kept upload, so the line above can fail"


class _Asking:
    """A gate that asks: the Restore must wait for the answer."""

    def __init__(self):
        self.thens = []

    def ask(self, then):
        self.thens.append(then)
        return True


@pytest.mark.parametrize("how", sorted(LATE_REFUSALS))
def test_a_restore_that_will_be_refused_does_not_ask_about_the_half_written_trial(tmp_path, monkeypatch, how):
    """D-1706: the question "Leave them out?" ends the trial, so it comes only when every check of the Restore has passed. MUTATION O9: the gate is asked before the checks."""
    gate = _Asking()
    screen, view, _ = _scene(tmp_path, monkeypatch, listed=True, gate=gate)
    LATE_REFUSALS[how][0](screen)
    screen.run("_handle_session_actions")
    assert LATE_REFUSALS[how][1] in screen.texts("error")[0]
    assert gate.thens == []


@pytest.mark.parametrize("listed", [True, False])
def test_the_question_comes_before_anything_of_the_view_is_switched(tmp_path, monkeypatch, listed):
    gate = _Asking()
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=listed, gate=gate)
    screen.run("_handle_session_actions")
    assert len(gate.thens) == 1
    assert updates == [] and view._recipe_runs == {} and view.copy_only == frozenset() and view.session_files(DEMO) == {}
    with reactive.isolate():
        gate.thens[0]()
    assert len(updates) == 1 and view._recipe_runs[DEMO].session_id == KEY


def test_another_listed_recipe_runs_on_its_own_copy_not_the_template(tmp_path, monkeypatch):
    """Eve 2026-12-21: a session of another recipe that IS listed runs on its own copy; the selector moves to it; the recipe is not marked as copy-only (a template exists)."""
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    screen.run("_handle_session_actions")
    assert not screen.texts("error"), screen.notes                                      # MUTATION O2 fails here
    assert view.copy_only_calls == [], "a listed recipe is not copy-only"
    assert view._recipe_runs[DEMO].session_id == KEY                                    # MUTATION O4 fails here (the template would run, not the session's copy)
    assert len(updates) == 1 and updates[0][1]["selected"] == DEMO


def test_another_listed_recipe_with_another_software_version_is_still_refused(tmp_path, monkeypatch):
    """The checks that decide whether a session may run stay: another app, polars or plotnine version refuses, nothing moves (MUTATION O5: the version check skipped on this path fails here)."""
    from app.modules import session_manager as sm_module
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    monkeypatch.setattr(sm_module.av, "versions_problem", lambda recorded: {"polars": ("1.0", "2.0")})
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "polars version 1.0 (session) against 2.0 (this app)" in text
    assert view.copy_only_calls == [] and view._recipe_runs == {} and updates == []
    assert screen.manager.read_register(KEY)["events"][-1]["outcome"] == "refused"


def test_another_listed_recipe_whose_copy_fails_the_recipe_check_is_still_refused(tmp_path, monkeypatch):
    """A copy that does not pass the recipe check refuses the Restore of a session of another listed recipe, nothing moves (MUTATION O6)."""
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    monkeypatch.setattr(rc, "copy_check_refusal", lambda path, opening: "The session's copy of its template does not pass the recipe check, so nothing was changed.")
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "does not pass the recipe check" in text
    assert view.copy_only_calls == [] and view._recipe_runs == {} and updates == []


def test_an_absent_template_with_its_copy_runs_on_its_own_copy(tmp_path, monkeypatch):
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=False)
    screen.run("_handle_session_actions")
    assert not screen.texts("error"), screen.notes                                      # MUTATION O1 fails here
    assert view.copy_only == frozenset({DEMO}) and view._recipe_runs[DEMO].session_id == KEY
    assert len(updates) == 1 and updates[0][1]["selected"] == DEMO


def test_an_absent_template_without_its_copy_is_refused_once(tmp_path, monkeypatch):
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=False, copy_gone=True)
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")                                                      # MUTATION O3 fails here
    assert "This session cannot run" in text and "Nothing was restored" in text and "belongs to another recipe" not in text
    assert view.copy_only == frozenset() and view._recipe_runs == {} and updates == []
    assert screen.manager.read_register(KEY)["events"][-1]["outcome"] == "refused"


def test_continue_on_a_view_that_has_no_data_yet_still_judges_the_column_drops(tmp_path, monkeypatch):
    """"Continue" in the list of sessions restores into a view that has not read the session's data: its recipe is the empty stand-in until then. The drops are judged once the data
    is there: a stored drop the rule refuses is left out and told, as by any Restore. MUTATION O10: the steps judged before the data is switched."""
    view = RecordingView(data_files(tmp_path / "data"), tmp_path / "recipes")
    states = {"recipe_raw": lambda: recipe() if view.session_files(DEMO) else {}, "recipe_plans": lambda: None}
    at = {"action": "continue", "session": KEY, "recipe": DEMO, "at": 1}
    screen = Screen(tmp_path, monkeypatch, open_recipe=DEMO, extra={"orchestrator": view, **states}, answers={"session_list_choice": at})
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True, discovered_data_analysis_recipes={DEMO: "y.yaml"},
                                                                        available_data_analysis_recipes={DEMO: "y.yaml"}, recipe_selector_choices=lambda listed, copy_only=None: dict(listed)))
    copy = rc.import_template(_template(tmp_path / "recipes"))
    shutil.rmtree(screen.manager.root / KEY)
    record = rc.keep(screen.manager.root / KEY, copy, "2026-12-01T10:00:00", "ST22 Dummy Dataset")
    sr.write_register(screen.manager.root / KEY, sr.new_register(DEMO, "", screen.files, session_id=KEY, recipe_copy=record))
    _keep_upload(screen)
    keep = drop_node("f1", {"column": "score", "op": "ge", "value": 2, "dtype": "Int64", "na": "remove"}, node_type="filter_row", reason="kept")
    screen.manager.write_t3_ghost(KEY, [keep, drop_node("d1", {"column": "group"})], {}, recipe_sha256=copy.sha256)
    screen.run("_continue_from_list")
    assert not screen.texts("error"), screen.notes
    with reactive.isolate():
        assert [n["id"] for n in screen.home_state.get()["audit_pipeline"]] == ["f1"]
    assert any("group" in m and "old drop" in m for m in screen.texts("warning")), screen.notes



def test_a_fault_of_the_app_in_the_drop_rules_leaves_the_views_data_as_it_was(tmp_path, monkeypatch):
    """The data is switched in before the drops are judged, so a fault of the app there puts it back: nothing is restored. MUTATION O11: the files not put back."""
    def broken():
        raise session_handlers.PlanComposerBug("boom")

    screen, view, _ = _scene(tmp_path, monkeypatch, listed=True, open_recipe=DEMO, extra={"recipe_raw": recipe, "recipe_plans": broken})
    _keep_upload(screen)
    held = SimpleNamespace(content_sha256="the view's own copy", file_sha256="the bytes of the view's own copy")
    view.set_recipe_run(DEMO, held)
    with reactive.isolate():
        before = dict(screen.home_state.get())
    screen.run("_handle_session_actions")
    assert any("amr" in files for files in view.used), "the data was switched in, so the line below can fail"
    assert view.session_files(DEMO) == {}
    assert view.held_run(DEMO) is held, "the copy the view ran is held again (MUTATION: the run put back before the files)"
    with reactive.isolate():
        assert dict(screen.home_state.get()) == before
