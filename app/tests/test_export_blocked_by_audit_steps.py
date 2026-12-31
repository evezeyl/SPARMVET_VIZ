"""The export is refused when the audit steps cannot run, and an import that fails says so (.claude/design/export_specification.md; D-0005, D-0050).

The real download generator (and the import effect) run headless on the harness of `test_export_audited_tables.py`. What matters: nothing but `EXPORT_NOT_CREATED.txt` is handed
over, the user is told on screen with the error type that does not fade (`duration=None`), and the text names the plot, the step and its place.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_blocked_by_audit_steps.py -q
"""
import io
import zipfile
from types import SimpleNamespace
from unittest import mock

import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.home_harness import Home, ViewWorld
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_export_unread_tables import Wide


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _step(place, column, reason="a reason"):
    return make_audit_step("filter_row", {"column": column, "op": "eq", "value": "A", "dtype": "Categorical", "na": "remove"}, reason=reason, place=place, started_from="subtab_p")


def _export(root, monkeypatch, nodes):
    world = Wide(root)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    yielded = _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes, in_audit=True)))
    return yielded, notes


def test_an_export_whose_audit_step_cannot_run_hands_over_only_the_refusal_and_says_why_on_screen(tmp_path, monkeypatch):
    yielded, notes = _export(tmp_path, monkeypatch, [_step("T1:T", "no_such_column")])
    assert len(yielded) == 1
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"], "nothing else is in the zip"
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert text.startswith("EXPORT NOT CREATED") and "An audit step cannot run on its table" in text
    assert "no_such_column" in text and "The plots it concerns: P (p)" in text and "The place: T1: T" in text and "nothing was exported" in text
    blocked = [m for t, m in notes if t == "error" and m.startswith("Export blocked: an audit step cannot run (")]
    assert len(blocked) == 1 and blocked[0].count(" at T1: T") == 1 and "EXPORT_NOT_CREATED.txt" in blocked[0], notes


def test_the_control_an_export_whose_audit_step_runs_is_not_refused(tmp_path, monkeypatch):
    yielded, notes = _export(tmp_path, monkeypatch, [_step("T1:T", "group")])
    names = zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()
    assert "EXPORT_NOT_CREATED.txt" not in names and len(names) > 3
    assert not [m for t, m in notes if "Export blocked" in m]


@pytest.mark.parametrize("held", ["audit_pipeline", "plot_overrides"])
def test_an_export_with_the_steps_of_another_recipe_in_the_view_hands_over_only_the_refusal(tmp_path, monkeypatch, held):
    world = Wide(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    kwargs = audit_kwargs(world, [_step("T1:T", "group")])
    if held == "plot_overrides":
        state = {"audit_pipeline": [], "plot_overrides": {"subtab_p": {"random_state": 3}}}
        kwargs = dict(home_state=SimpleNamespace(get=lambda: state))
    yielded = _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS, steps_recipe=lambda: "other", **kwargs))
    assert len(yielded) == 1
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "belong to the recipe 'other', not to the recipe 'tiny'" in text and "nothing was exported" in text
    assert [m for t, m in notes if t == "error" and "belong to the recipe 'other'" in m]


def test_the_control_steps_of_the_exported_recipe_are_exported(tmp_path, monkeypatch):
    world = Wide(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, steps_recipe=lambda: "tiny", **audit_kwargs(world, [_step("T1:T", "group")])))
    assert "EXPORT_NOT_CREATED.txt" not in zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()


def test_home_tells_the_export_which_recipe_the_steps_are_of(tmp_path, monkeypatch):
    """The real sync of HOME runs, and the reader HOME handed to the export gives the recipe it saw. With no reader the guard does nothing; with another id every export with steps is refused."""
    sessions = mock.MagicMock(created_register=False, metadata_change=None, found_on_disk=[], skipped_registers=[])
    sessions.ensure_register.return_value = {"session_id": "s1"}
    sessions.follow_session_data.return_value = False
    home = Home(ViewWorld(tmp_path), monkeypatch, session_manager=sessions)
    steps_recipe = home.readers["export"]["steps_recipe"]
    assert steps_recipe() is None, "no sync has run yet"
    with reactive.isolate():
        home.effects["_sync_session_provenance"]()
    assert steps_recipe() == "tiny"
