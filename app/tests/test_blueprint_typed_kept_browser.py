"""BLUEPRINT in a browser: what is typed and not saved stays when the right panel is drawn again for the same place (after "See why", a click on the place shown,
a button of the panel that opens a sub-form), and is gone once it is saved, undone or left for another place.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_typed_kept_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/typed_values.py, app/blueprint/screen.py, app/blueprint/form_panels.py
# @end_deps
"""
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_new_forms_browser import _box, _choose, _node, _part, _save
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


class _Loader(yaml.SafeLoader):
    """Reads a recipe file without following its includes."""


_Loader.add_constructor("!include", lambda loader, node: str(node.value))


@pytest.fixture
def page(browser, screen_app, tmp_path_factory):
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


def _see_why(page: Page) -> None:
    page.click("#bp-see_why")
    _wait(page)


def _marker(page: Page):
    return _box(_part(page, "completion"), "marker").locator("input")


def _meaning(page: Page):
    return _box(_part(page, "completion"), "meaning").locator("textarea")


def _type(page: Page, locator, text: str) -> None:
    locator.fill(text)
    _wait(page)


def test_typed_text_stays_after_see_why_and_a_click_on_the_same_place(page: Page):
    _node(page, "table:T")
    _type(page, _marker(page), "typed_marker")
    _type(page, _meaning(page), "typed meaning")
    _see_why(page)
    expect(page.locator("#bp-home_says")).to_be_visible(timeout=60000)
    expect(_marker(page)).to_have_value("typed_marker")
    expect(_meaning(page)).to_have_value("typed meaning")
    _node(page, "table:T")
    expect(_marker(page)).to_have_value("typed_marker")
    expect(_meaning(page)).to_have_value("typed meaning")


def test_an_open_step_form_stays_with_what_was_typed_in_it(page: Page):
    _node(page, "tier:schema:T:tier1")
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_sort")
    _wait(page)
    comment = page.locator("#bp-sp_comment")
    _type(page, comment, "why I sort")
    _see_why(page)
    expect(page.locator("#bp-step_action")).to_have_value("polars_sort")
    expect(comment).to_have_value("why I sort")
    _node(page, "tier:schema:T:tier1")
    expect(comment).to_have_value("why I sort")
    page.click("#bp-step_cancel")
    _wait(page)
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_sort")
    _wait(page)
    expect(comment).to_have_value("")                   # cancelled: a new form is empty


def test_a_button_that_draws_the_panel_again_keeps_the_boxes_beside_it(page: Page):
    _node(page, "fields:T")
    new = _part(page, "new field")
    _type(page, new.locator("input[type=text]"), "half typed")
    page.locator("#bp-fields_table tr:has-text('group') button:has-text('All keys')").click()
    _wait(page)
    expect(_part(page, "field:group")).to_be_visible()
    expect(new.locator("input[type=text]")).to_have_value("half typed")


def test_another_place_starts_from_the_recipe_and_so_does_the_place_on_return(page: Page):
    """What is typed and not saved is dropped when another place is chosen (as before)."""
    _node(page, "table:T")
    before = _marker(page).input_value()
    _type(page, _marker(page), "typed_marker")
    _node(page, "table:metadata_schema")
    _node(page, "table:T")
    expect(_marker(page)).to_have_value(before)


def test_a_save_and_an_undo_show_the_recipe_again(page: Page):
    _node(page, "table:T")
    before = _marker(page).input_value()
    _type(page, _marker(page), "T_added")
    _save(page, "completion")
    expect(_marker(page)).to_have_value("T_added")
    page.click("#bp-undo")
    _wait(page)
    expect(_marker(page)).to_have_value(before)
    _see_why(page)
    expect(_marker(page)).to_have_value(before)


def test_a_list_box_keeps_what_was_chosen(page: Page):
    page.locator("button[onclick*='\"plot:']").first.click()
    _wait(page)
    mapping = _part(page, "mapping")
    expect(mapping).to_be_visible(timeout=30000)
    add_column = _box(mapping, "Column")
    _choose(add_column, "group")
    _wait(page)
    _see_why(page)
    expect(_box(_part(page, "mapping"), "Column").locator("select")).to_have_value("group")


def test_the_branch_form_stays_and_is_empty_when_opened_again(page: Page):
    _node(page, "tier:schema:T:tier1")
    page.locator(".spv-bp-right button[onclick*='bp-branch_open']").first.click()
    _wait(page)
    name = page.locator("#bp-br_label")
    _type(page, name, "half a name")
    _see_why(page)
    expect(name).to_have_value("half a name")
    page.click("#bp-branch_cancel")
    _wait(page)
    page.locator(".spv-bp-right button[onclick*='bp-branch_open']").first.click()
    _wait(page)
    expect(name).to_have_value("")


def test_a_list_opened_again_still_tells_the_app_what_it_shows(page: Page):
    """The browser does not send a value twice for one input id: a box drawn again must send it all the same, or the new plot lands in a group nobody chose."""
    _node(page, "tier:schema:T:tier1")
    new_plot = page.locator(".spv-bp-right button:has-text('New plot')")
    new_plot.click()
    _wait(page)
    page.click("#bp-branch_cancel")
    _wait(page)
    new_plot.click()
    _wait(page)
    _type(page, page.locator("#bp-br_id"), "p9")
    _type(page, page.locator("#bp-br_label"), "Ninth")
    page.click("#bp-branch_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("plot", timeout=30000)
    texts = [yaml.load(f.read_text(), Loader=_Loader) for f in FOLDER.rglob("*.yaml")]
    groups = [t["analysis_groups"] for t in texts if isinstance(t, dict) and "p9" in str(t.get("analysis_groups", ""))]
    assert groups and all(sorted(g) == ["g"] for g in groups), groups
