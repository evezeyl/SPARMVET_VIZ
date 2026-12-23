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

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_restore_branch_order.py -q
"""
from types import SimpleNamespace

import pytest
from shiny import reactive, ui

import app.handlers.session_handlers as session_handlers
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.tests.register_seed import a_step
from app.tests.test_session_copy_restore import DEMO, _template
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen


class FakeView:
    """The two calls the own-copy branch makes on the view, recorded."""

    def __init__(self):
        self.copy_only, self.runs = [], []

    def add_copy_only(self, recipe_id):
        self.copy_only.append(recipe_id)

    def set_recipe_run(self, recipe_id, run):
        self.runs.append((recipe_id, run))

    def listed_recipes(self, available):
        return available

    copy_only_set = frozenset()


def _scene(tmp_path, monkeypatch, *, listed: bool, copy_gone: bool = False):
    """A session of the demo template with its copy and one save, restored from a view whose open recipe is `other_open`; the deployment lists the demo template or not."""
    view = FakeView()
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1}, open_recipe="other_open", extra={"orchestrator": view})
    discovered = {"other_open": "x.yaml", **({DEMO: "y.yaml"} if listed else {})}
    updates = []
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(
        is_enabled=lambda flag: True, discovered_data_analysis_recipes=discovered, available_data_analysis_recipes=discovered,
        recipe_selector_choices=lambda listed_, copy_only=None: dict(listed_)))
    monkeypatch.setattr(ui, "update_select", lambda *a, **k: updates.append((a, k)))
    copy = rc.import_template(_template(tmp_path / "recipes"))
    import shutil
    shutil.rmtree(screen.manager.root / KEY)
    record = rc.keep(screen.manager.root / KEY, copy, "2026-12-01T10:00:00", "ST22 Dummy Dataset")
    sr.write_register(screen.manager.root / KEY, sr.new_register(DEMO, "", screen.files, session_id=KEY, recipe_copy=record))
    screen.manager.write_t3_ghost(KEY, [a_step()], {}, recipe_sha256=copy.sha256)
    if copy_gone:
        (screen.manager.folder_of(KEY) / record["copy_path"]).unlink()
    return screen, view, updates


def test_another_listed_recipe_runs_on_its_own_copy_not_the_template(tmp_path, monkeypatch):
    """Eve 2026-12-21: a session of another recipe that IS listed runs on its own copy; the selector moves to it; the recipe is not marked as copy-only (a template exists)."""
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    screen.run("_handle_session_actions")
    assert not screen.texts("error"), screen.notes                                      # MUTATION O2 fails here
    assert view.copy_only == [], "a listed recipe is not copy-only"
    [(rid, run)] = view.runs                                                            # MUTATION O4 fails here (the template would run, not the session's copy)
    assert rid == DEMO and run.session_id == KEY
    assert len(updates) == 1 and updates[0][1]["selected"] == DEMO


def test_another_listed_recipe_with_another_software_version_is_still_refused(tmp_path, monkeypatch):
    """The checks that decide whether a session may run stay: another app, polars or plotnine version refuses, nothing moves (MUTATION O5: the version check skipped on this path fails here)."""
    from app.modules import session_manager as sm_module
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    monkeypatch.setattr(sm_module.av, "versions_problem", lambda recorded: {"polars": ("1.0", "2.0")})
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "polars version 1.0 (session) against 2.0 (this app)" in text
    assert view.copy_only == [] and view.runs == [] and updates == []
    assert screen.manager.read_register(KEY)["events"][-1]["outcome"] == "refused"


def test_another_listed_recipe_whose_copy_fails_the_recipe_check_is_still_refused(tmp_path, monkeypatch):
    """A copy that does not pass the recipe check refuses the Restore of a session of another listed recipe, nothing moves (MUTATION O6)."""
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    monkeypatch.setattr(rc, "copy_check_refusal", lambda path, opening: "The session's copy of its template does not pass the recipe check, so nothing was changed.")
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")
    assert "does not pass the recipe check" in text
    assert view.copy_only == [] and view.runs == [] and updates == []


def test_an_absent_template_with_its_copy_runs_on_its_own_copy(tmp_path, monkeypatch):
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=False)
    screen.run("_handle_session_actions")
    assert not screen.texts("error"), screen.notes                                      # MUTATION O1 fails here
    assert view.copy_only == [DEMO] and [r for r, _ in view.runs] == [DEMO]
    assert len(updates) == 1 and updates[0][1]["selected"] == DEMO


def test_an_absent_template_without_its_copy_is_refused_once(tmp_path, monkeypatch):
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=False, copy_gone=True)
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")                                                      # MUTATION O3 fails here
    assert "This session cannot run" in text and "Nothing was restored" in text and "belongs to another recipe" not in text
    assert view.copy_only == [] and view.runs == [] and updates == []
    assert screen.manager.read_register(KEY)["events"][-1]["outcome"] == "refused"
