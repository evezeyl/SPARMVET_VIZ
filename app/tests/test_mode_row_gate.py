"""The mode row exists exactly when HOME shows its theater, and the theater and the row agree on every gate case (MODE-ROW-REDRAW-1).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_mode_row_gate.py -q

# @deps
# consumes: app/handlers/home_theater.py (`_home_gate`, effect `_sync_mode_row_shown`, outputs `home_mode_row_ui`, `home_mode_title_ui`, `dynamic_tabs`), app/tests/home_harness.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

The row is an output of its own above `dynamic_tabs`, so it cannot be drawn by the theater's own early returns; it follows the same gate (`_home_gate`) through a value written by an
effect. A gate case that stands an alert in the place of the theater (no usable recipe, no recipe chosen, a recipe with a bug, data that is not usable, a table that cannot be built)
must show no row; the open recipe with usable data shows it; another user space shows none. The opening cover has the same gate and is covered by `test_opening_handler.py` and
`test_opening_browser.py`.
"""
from unittest import mock

import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.home_harness import Home, ViewWorld

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return ViewWorld(tmp_path)


def _row_exists(home: Home) -> bool:
    with reactive.isolate():
        home.effects["_sync_mode_row_shown"]()
        return 'id="home_mode"' in str(home.outputs["home_mode_row_ui"]())


def _theater_is_alert(home: Home) -> bool:
    with reactive.isolate():
        return "alert" in str(home.outputs["dynamic_tabs"]()) and "view-title-banner" not in str(home.outputs["dynamic_tabs"]())


def test_the_open_recipe_with_usable_data_shows_the_row_and_the_theater(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.data_status.return_value.usable = True
    assert _row_exists(home)
    with reactive.isolate():
        assert "theater-container-main spv-below-mode-row" in str(home.outputs["dynamic_tabs"]())


def test_no_usable_recipe_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.has_usable_data_analysis_recipe = False
    assert not _row_exists(home) and _theater_is_alert(home)


def test_no_recipe_chosen_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT, inputs={"data_analysis_recipe_id": None})
    home.bootloader.get_default_data_analysis_recipe.return_value = None
    home.bootloader.named_recipe_failure.return_value = None
    assert not _row_exists(home) and _theater_is_alert(home)


def test_a_recipe_with_a_bug_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.rejected_data_analysis_recipes = {"tiny": {"problems": ["a bug"], "contact": "x"}}
    assert not _row_exists(home) and _theater_is_alert(home)


def test_data_that_is_not_usable_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    status = mock.MagicMock(usable=False, missing=["a file"], wrong=[], other=[])
    home.bootloader.data_status.return_value = status
    assert not _row_exists(home) and _theater_is_alert(home)


def test_a_table_that_cannot_be_built_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.data_status.return_value.usable = True
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=RuntimeError("boom")))
    assert not _row_exists(home)
    with reactive.isolate():
        assert "Data Assembly Failed" in str(home.outputs["dynamic_tabs"]())


def test_the_reason_of_a_failed_build_is_shown_as_plain_text(world, monkeypatch):
    """The reason may quote a header or a cell of a data file: nothing in it is formatted."""
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.data_status.return_value.usable = True
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=RuntimeError("header '[see](https://example.org)' **x**")))
    with reactive.isolate():
        shown = str(home.outputs["dynamic_tabs"]())
    assert "[see](https://example.org)' **x**" in shown and "<a " not in shown


def test_another_user_space_shows_no_row(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT, inputs={"sidebar_nav": "Gallery"})
    with reactive.isolate():
        home.effects["_sync_active_space"]()
    assert not _row_exists(home)


def test_a_visit_to_another_user_space_leaves_the_row_as_it_was(world, monkeypatch):
    """A row emptied at the departure was drawn again at the return, and that draw could undo a click made on the control before it arrived (MODE-AFTER-GALLERY)."""
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.data_status.return_value.usable = True
    assert _row_exists(home)
    home.inputs["sidebar_nav"] = "Gallery"
    with reactive.isolate():
        home.effects["_sync_active_space"]()
    assert _row_exists(home)


def test_without_the_audit_there_is_no_row_output_content(world, monkeypatch):
    home = Home(world, monkeypatch, flags=("interactivity_enabled",))
    assert not _row_exists(home)
    with reactive.isolate():
        assert "spv-below-mode-row" not in str(home.outputs["dynamic_tabs"]())
