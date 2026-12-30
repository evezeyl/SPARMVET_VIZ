"""BLUEPRINT in a browser, two windows on one draft: the help "?" and the marked lines of the box worked in, together with the forms that each compare what they write.
A click that opens a help or marks lines changes no form; a box that is marked still belongs to its own form, so another window's change of another part is no refusal.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_blueprint_marks_meet_forms_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/tests/test_blueprint_two_windows_browser.py, app/blueprint/help_view.py, app/blueprint/field_mark.py, app/blueprint/form_panels.py, app/blueprint/screen.py
# @end_deps
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.test_blueprint_form_on_element_browser import STEPS, page  # noqa: F401 - the fixture: a fresh draft in window A
from app.tests.test_blueprint_new_forms_browser import _box, _choose, _part, _save
from app.tests.test_blueprint_screen_browser import FOLDER, _wait
from app.tests.test_blueprint_two_windows_browser import (  # noqa: F401 - window_b is a fixture
    _add_field, _add_layer, _click, _field_input, _kept, _key, _layer_names, _layer_row, _not_refused, _plot, _refused, _save_key, _step_row, _table,
    _the_plot_of, _to, _two_layers, _type_of, _written_by_another, window_b)

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _outside_their_form(page: Page) -> list:
    """The `data-field` of every box of the right panel that is not inside a form of its own (a wrapper with `data-drawn` and `data-sub`)."""
    return page.evaluate("""() => Array.from(document.querySelectorAll('#bp-right_view [data-field]'))
        .filter(box => !box.closest('[data-drawn][data-sub]')).map(box => box.getAttribute('data-field'))""")


def _show_text(page: Page) -> None:
    _click(page, page.locator("#bp-show_recipe"))


def test_a_marked_part_is_saved_after_the_other_window_saved_another(page: Page, window_b):  # noqa: F811
    _to(page, "table:T")
    _show_text(page)
    assert _outside_their_form(page) == []
    _key(page, "ui_label").fill("typed by A")
    _field_input(page, "completion", "meaning").fill("from A")
    _wait(page)
    expect(page.locator("#bp-mark_words")).to_contain_text("meaning")
    _save_key(window_b("table:T"), "from B")
    _save(page, "completion")
    _not_refused(page)
    table = _table()
    assert (table["ui_label"], table["completion"]["meaning"]) == ("from B", "from A")
    expect(page.locator(".spv-recipe-marked")).to_contain_text("from A")            # the marked file, as written
    _kept(page, "typed by A")                                                       # typed over by B's value: listed, not lost


def test_a_field_row_is_written_and_marked_after_another_field_changed(page: Page, window_b):  # noqa: F811
    _to(page, "fields:T")
    _show_text(page)
    other = window_b("fields:T")
    _type_of(page, "score").focus()                     # marked before the other window writes (after it, no mark until this page is drawn again)
    _wait(page)
    expect(page.locator(".spv-recipe-marked")).to_contain_text("score")
    _type_of(other, "group").select_option("Categorical")
    _wait(other)
    _type_of(page, "score").select_option("Int64")
    _wait(page)
    _not_refused(page)
    fields = _table()["input_fields"]
    assert (fields["score"]["type"], fields["group"]["type"]) == ("Int64", "Categorical")
    expect(page.locator(".spv-recipe-marked")).to_contain_text("Int64")


def test_a_new_field_box_is_marked_and_added_after_the_other_window_added_one(page: Page, window_b):  # noqa: F811
    _to(page, "fields:T")
    _show_text(page)
    page.locator("[data-part='new field'] input[type=text]").focus()
    _wait(page)
    expect(page.locator("#bp-mark_words")).to_contain_text("new entry")
    _add_field(window_b("fields:T"), "from_b")
    _add_field(page, "from_a")
    _not_refused(page)
    assert {"from_a", "from_b"} <= set(_table()["input_fields"])


def test_the_help_of_a_step_is_no_click_on_the_step_form(page: Page, window_b):  # noqa: F811
    _to(page, STEPS)
    _click(page, _step_row(page, 1).locator("button:text-is('Edit')"))
    page.locator("#bp-sp_comment").fill("from A")
    _wait(page)
    other = window_b(STEPS)
    _click(other, _step_row(other, 0).locator("button:text-is('Edit')"))
    other.locator("#bp-sp_comment").fill("from B")
    _wait(other)
    _click(other, other.locator("#bp-step_save"))
    ask = _step_row(page, 0).locator("button[data-aside]")
    _click(page, ask)
    expect(ask).to_have_attribute("aria-expanded", "true")
    expect(page.locator("#bp-sp_comment")).to_have_value("from A")
    _click(page, page.locator("#bp-step_save"))
    _not_refused(page)
    assert [s.get("comment") for s in _table()["tier1"]["steps"]] == ["from B", "from A"]


def test_a_layer_is_not_moved_past_an_unseen_one_when_its_help_was_opened(page: Page):  # noqa: F811
    _two_layers(page)
    ask = _layer_row(page, 1).locator("button[data-aside]")
    _click(page, ask)

    def change(recipe: dict) -> None:
        _the_plot_of(recipe)["p"]["layers"][0]["params"] = {"alpha": 0.2}
    _written_by_another(change)
    before = _plot()["layers"]
    expect(ask).to_have_attribute("aria-expanded", "true")
    _click(page, _layer_row(page, 1).locator("button:text-is('Up')"))
    _refused(page)
    assert _plot()["layers"] == before


def test_the_new_layer_box_with_its_help_adds_after_the_other_window_added_one(page: Page, window_b):  # noqa: F811
    _to(page, "plot")
    _show_text(page)
    assert _outside_their_form(page) == []
    _choose(_box(_part(page, "layers"), "Component to add"), "plotnine_geom_line")
    _wait(page)
    _box(_part(page, "layers"), "Component to add").locator(".selectize-input input").focus()
    _wait(page)
    expect(page.locator("#bp-mark_words")).to_contain_text("is not written in the recipe yet")
    _add_layer(window_b("plot"), "plotnine_geom_point")
    asked = page.locator("#bp-new_layer_help button[data-aside]")
    _click(page, asked)
    expect(asked).to_have_attribute("aria-expanded", "true")
    _click(page, page.locator("button:text-is('Add layer')"))
    _not_refused(page)
    assert _layer_names() == ["bar", "point", "line"]


@pytest.mark.parametrize("button, row", [("Up", 1), ("Down", 0)])
def test_layers_move_with_the_help_in_their_row(page: Page, button, row):  # noqa: F811
    _two_layers(page)
    _click(page, _layer_row(page, row).locator(f"button:text-is('{button}')"))
    _not_refused(page)
    assert _layer_names() == ["point", "bar"]
