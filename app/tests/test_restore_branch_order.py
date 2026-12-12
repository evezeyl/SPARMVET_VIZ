"""The order of the checks at the start of a Restore (D-0317, D-1252; Eve's lines, combined as the ledger says: the first half of D-0317 stands).

- a session of ANOTHER recipe that IS in the deployment is refused with "belongs to another recipe" (D-0317), nothing is moved;
- a session whose template is NOT in the deployment, with its copy usable, runs on its own copy (D-1252): the view is moved to the copy;
- a session whose template is NOT in the deployment, with no usable copy, is refused once with the D-1252 line ("This session cannot run"), nothing is moved.

Mutation index (each made once, the named test failed):
  O1 the own-copy branch is placed after the D-0317 refusal                        -> test_an_absent_template_with_its_copy_runs_on_the_copy
  O2 the own-copy branch takes every other recipe, listed or not                  -> test_another_recipe_in_the_deployment_is_refused_by_d0317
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


def test_another_recipe_in_the_deployment_is_refused_by_d0317(tmp_path, monkeypatch):
    screen, view, updates = _scene(tmp_path, monkeypatch, listed=True)
    screen.run("_handle_session_actions")
    [text] = screen.texts("error")                                                      # MUTATION O2 fails here
    assert f"belongs to another recipe ({DEMO})" in text and "Open that recipe first" in text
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
