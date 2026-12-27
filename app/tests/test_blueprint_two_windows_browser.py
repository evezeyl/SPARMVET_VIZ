"""BLUEPRINT in two windows on one draft (item 665 family): a form of a table, a field or a plot never writes over what the other window changed since the form was drawn.
It says the same sentence as the step and layer forms, writes nothing and shows the part as it is now.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_two_windows_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/open_forms.py, app/blueprint/screen.py, app/blueprint/form_panels.py
# @end_deps
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.tests.test_blueprint_form_on_element_browser import _recipes, page  # noqa: F401 - the fixture: a fresh draft in window A
from app.tests.test_blueprint_new_forms_browser import _box, _choose, _node, _part, _save
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _recipe() -> dict:
    return next(r for r in _recipes() if "data_schemas" in r)


def _click(page: Page, locator) -> None:
    locator.click()
    _wait(page)


def _refused(page: Page) -> None:
    expect(page.locator("body")).to_contain_text(CHANGED_MEANWHILE, timeout=30000)


@pytest.fixture
def window_b(browser, screen_app):
    """Opens a second window on the draft of window A, on demand (window A has drawn its form by then)."""
    opened = []

    def open_it(*nodes) -> Page:
        other = browser.new_page(viewport={"width": 1500, "height": 1000})
        opened.append(other)
        other.goto(screen_app.url)
        _click(other, other.locator("button:text-is('Open')").first)
        for key in nodes:
            _to(other, key)
        return other
    yield open_it
    for other in opened:
        other.close()


def _to(page: Page, key: str) -> None:
    if key == "plot":
        _click(page, page.locator("button[onclick*='\"plot:']").first)
    else:
        _node(page, key)


def _key(page: Page, name: str):
    return page.locator(f"#bp-ef_{name}")


def _field_input(page: Page, part: str, label: str):
    return _box(_part(page, part), label).locator("input, textarea").first


def _save_key(page: Page, value: str) -> None:
    _key(page, "ui_label").fill(value)
    _wait(page)
    _click(page, page.locator("#bp-elem_save"))


def _save_part(page: Page, part: str, label: str, value: str) -> None:
    _field_input(page, part, label).fill(value)
    _wait(page)
    _save(page, part)


def _field_keys(page: Page, name: str) -> None:
    _click(page, page.locator(f"#bp-fields_table tr:has-text('{name}') button:has-text('All keys')"))


def test_a_key_of_a_table_is_not_written_over(page: Page, window_b):
    _to(page, "table:T")
    _key(page, "ui_label").fill("from A")
    other = window_b("table:T")
    _save_key(other, "from B")
    _click(page, page.locator("#bp-elem_save"))
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["ui_label"] == "from B"
    expect(_key(page, "ui_label")).to_have_value("from B")           # shown again as it is now
    _save_key(page, "from A after B")                                 # and what is done after seeing it is written
    assert _recipe()["data_schemas"]["T"]["ui_label"] == "from A after B"


def test_a_part_of_a_table_is_not_written_over(page: Page, window_b):
    _to(page, "table:T")
    _field_input(page, "completion", "meaning").fill("from A")
    other = window_b("table:T")
    _save_part(other, "completion", "meaning", "from B")
    _save(page, "completion")
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["completion"]["meaning"] == "from B"


def test_a_change_of_another_part_is_no_reason_to_refuse(page: Page, window_b):
    _to(page, "table:T")
    _key(page, "ui_label").fill("from A")
    other = window_b("table:T")
    _save_part(other, "completion", "meaning", "from B")
    _click(page, page.locator("#bp-elem_save"))
    table = _recipe()["data_schemas"]["T"]
    assert (table["ui_label"], table["completion"]["meaning"]) == ("from A", "from B")


def test_the_keys_of_a_field_are_not_written_over(page: Page, window_b):
    _to(page, "fields:T")
    _field_keys(page, "group")
    _field_input(page, "field:group", "description").fill("from A")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _save(page, "field:group")
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["group"]["description"] == "from B"


def test_the_type_of_a_field_is_not_written_over(page: Page, window_b):
    _to(page, "fields:T")
    other = window_b("fields:T")
    other.locator("#bp-fields_table select[aria-label='Type of score']").select_option("String")
    _wait(other)
    page.locator("#bp-fields_table select[aria-label='Type of score']").select_option("Int64")
    _wait(page)
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["score"]["type"] == "String"
    expect(page.locator("#bp-fields_table select[aria-label='Type of score']")).to_have_value("String")


def test_a_field_changed_in_the_other_window_is_not_deleted(page: Page, window_b):
    _to(page, "fields:T")
    other = window_b("fields:T")
    _field_keys(other, "group")
    _save_part(other, "field:group", "description", "from B")
    _click(page, page.locator("#bp-fields_table tr:has-text('group') button:text-is('Delete')"))
    _refused(page)
    assert _recipe()["data_schemas"]["T"]["input_fields"]["group"]["description"] == "from B"


def _plot() -> dict:
    return next(iter(_recipe()["analysis_groups"]["g"]["plots"].values()))


def test_a_key_of_a_plot_is_not_written_over(page: Page, window_b):
    _to(page, "plot")
    _key(page, "ui_label").fill("from A")
    other = window_b("plot")
    _save_key(other, "from B")
    _click(page, page.locator("#bp-elem_save"))
    _refused(page)
    assert _plot()["ui_label"] == "from B"


@pytest.mark.parametrize("button", ["save", "remove"])
def test_the_mapping_of_a_plot_is_not_written_over_or_removed(page: Page, window_b, button):
    _to(page, "plot")
    other = window_b("plot")
    _choose(_box(_part(other, "mapping"), "x"), "score")
    _wait(other)
    _save(other, "mapping")
    if button == "save":
        _choose(_box(_part(page, "mapping"), "x"), "sample_id")
        _wait(page)
        _save(page, "mapping")
    else:
        _click(page, _part(page, "mapping").locator("button:text-is('Remove x')"))
    _refused(page)
    assert _plot()["mapping"] == {"x": "score"}
