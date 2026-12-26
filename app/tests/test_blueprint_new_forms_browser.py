"""BLUEPRINT in a browser: the boxes of a field, the mapping and the layers of a plot, a join's columns, the sections a recipe does not have yet (BLUEPRINT.md 2.2).

With SPARMVET_PICTURES set to a folder, a picture of each new form is saved there at 1500 and 1100 px.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_new_forms_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/form_panels.py, app/blueprint/screen.py
# @end_deps
"""
import os
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


@pytest.fixture(scope="module")
def forms_page(browser, screen_app, tmp_path_factory):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("bpsource"), CLEAN)
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    yield page
    page.close()


def _node(page: Page, key: str) -> None:
    page.locator(f"button[onclick*='\"{key}']").first.click()
    _wait(page)


def _picture(page: Page, name: str, part: str) -> None:
    folder = os.environ.get("SPARMVET_PICTURES")
    if not folder:
        return
    for width in (1500, 1100):
        page.set_viewport_size({"width": width, "height": 1000})
        _wait(page)
        page.locator(part).first.scroll_into_view_if_needed()
        page.screenshot(path=str(Path(folder) / f"{name}_{width}.png"))
    page.set_viewport_size({"width": 1500, "height": 1000})
    _wait(page)


def _part(page: Page, ident: str):
    return page.locator(f"#bp-right_view .spv-bp-form[data-part='{ident}']")


def _box(part, label: str):
    return part.locator(f".shiny-input-container:has(label:text-is('{label}'))")


def _save(page: Page, ident: str) -> None:
    _part(page, ident).locator(f"button[data-part='{ident}']").click()
    _wait(page)


def _message(page: Page, text: str) -> None:
    expect(page.locator("body")).to_contain_text(text, timeout=30000)


def test_all_keys_of_a_field_are_saved_and_a_field_is_added(forms_page: Page):
    page = forms_page
    _node(page, "fields:T")
    row = page.locator("#bp-fields_table tr:has-text('group')")
    row.locator("button:has-text('All keys')").click()
    _wait(page)
    part = _part(page, "field:group")
    expect(part).to_be_visible()
    _box(part, "ui_label").locator("input").fill("Group shown")
    _box(part, "strip").locator("select").select_option("true")
    _picture(page, "01_field_keys", "#bp-right_view .spv-bp-form[data-part='field:group']")
    _save(page, "field:group")
    _message(page, "Change field group of table T")
    expect(_box(_part(page, "field:group"), "ui_label").locator("input")).to_have_value("Group shown")
    new = _part(page, "new field")
    new.locator("input[type=text]").fill("extra")
    new.locator("select").select_option("Int64")
    _picture(page, "02_add_field", "#bp-right_view .spv-bp-form[data-part='new field']")
    new.locator("button:has-text('Add field')").click()
    _wait(page)
    expect(page.locator("#bp-fields_table")).to_contain_text("extra")


def test_the_table_has_its_source_completion_and_engine(forms_page: Page):
    page = forms_page
    _node(page, "table:T")
    for ident in ("source", "completion", "engine"):
        expect(_part(page, ident)).to_be_visible()
    _box(_part(page, "completion"), "marker").locator("input").fill("T_added")
    _box(_part(page, "completion"), "meaning").locator("textarea").fill("No line in T.")
    _picture(page, "03_table_completion", "#bp-right_view .spv-bp-form[data-part='completion']")
    _save(page, "completion")
    expect(_box(_part(page, "completion"), "marker").locator("input")).to_have_value("T_added")


def _choose(box, value: str) -> None:
    """Choose one value in a list box by clicking it, and wait until the list has closed (an open list covers the buttons below it)."""
    box.locator(".selectize-input").click()
    box.locator(f".selectize-dropdown .option[data-value='{value}']").click()
    expect(box.locator(".selectize-dropdown")).to_be_hidden()


def test_a_plot_takes_a_mapping_and_a_layer_with_its_arguments(forms_page: Page):
    page = forms_page
    page.locator("button[onclick*='\"plot:']").first.click()
    _wait(page)
    mapping = _part(page, "mapping")
    expect(mapping).to_be_visible(timeout=30000)
    _picture(page, "04_plot_mapping", "#bp-right_view .spv-bp-form[data-part='mapping']")
    _choose(_box(mapping, "Aesthetic (x, y, fill, ...)"), "alpha")
    _choose(_box(mapping, "Column"), "group")
    mapping.locator("button:has-text('Add')").click()
    _wait(page)
    expect(_part(page, "mapping")).to_contain_text("Remove alpha")
    layers = _part(page, "layers")
    count = layers.locator("[data-layer]").count()
    layers.locator(".selectize-input").click()
    page.keyboard.type("plotnine_geom_point")
    page.keyboard.press("Enter")
    layers.locator("button:has-text('Add layer')").click()
    _wait(page)
    expect(_part(page, "layers").locator("[data-layer]")).to_have_count(count + 1)
    arguments = _part(page, "layer")
    expect(arguments).to_be_visible()                                   # a new layer opens its arguments
    _box(arguments, "Opacity (0–1)").locator("input").fill("0.5")
    _picture(page, "05_plot_layers", "#bp-right_view .spv-bp-form[data-part='layers']")
    _picture(page, "06_layer_arguments", "#bp-right_view .spv-bp-form[data-part='layer']")
    _save(page, "layer")
    expect(_part(page, "layers")).to_contain_text("alpha: 0.5")
    _part(page, "layers").locator(f"[data-layer='{count}'] button:has-text('Remove')").click()
    _wait(page)
    expect(_part(page, "layers").locator("[data-layer]")).to_have_count(count)


def test_a_join_shows_its_tables_and_takes_a_display_name(forms_page: Page):
    page = forms_page
    _node(page, "join:C")
    expect(_part(page, "from")).to_be_visible()
    labels = _part(page, "labels")
    _box(labels, "Column").locator(".selectize-input").click()
    page.keyboard.type("group")
    page.keyboard.press("Enter")
    _box(labels, "Text shown").locator("input").fill("Group")
    _picture(page, "07_join", "#bp-right_view .spv-bp-form[data-part='from']")
    labels.locator("button:has-text('Add')").click()
    _wait(page)
    expect(_part(page, "labels")).to_contain_text("Remove group")


def test_the_entity_and_plot_defaults_can_be_made(forms_page: Page):
    page = forms_page
    _node(page, "entity")
    _box(page.locator("#bp-right_view"), "noun").locator("input").fill("sample")
    _picture(page, "08_entity", "#bp-right_view")
    page.click("#bp-elem_save")
    _wait(page)
    expect(_box(page.locator("#bp-right_view"), "noun").locator("input")).to_have_value("sample")
    _node(page, "defaults")
    expect(_part(page, "layers")).to_be_visible()
    _picture(page, "09_plot_defaults", "#bp-right_view")
