"""BLUEPRINT in a browser (qa app features): a correct click is written, also when the page has not yet drawn what an earlier click changed; a refused click keeps what was typed.

The messages from the server to the browser are held (`Line`), so a click comes from a form the server has already drawn again. What the design expects: a click is refused
only when it would write into another file or part, or over a change of that part made by somebody else; a refusal never takes away what was typed; what is typed while a
form is drawn again stays in its box; "Apply this text" clicked twice writes once and keeps the line of the write.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_correct_save_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/tests/test_blueprint_wrong_file_browser.py, app/blueprint/screen.py, app/blueprint/drawn_for.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
import re
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint import words
from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.tests.conftest import own_run_folder
from app.tests.test_blueprint_wrong_file_browser import DEMO, Line, _box, _choose, _node, _open_two_files, _wait
from app.tests.test_blueprint_wrong_file_browser import _draft as _draft_in, _open_plot as _open_plot_in

HERE = Path(__file__).parent
BLUEPRINT_FOLDER = own_run_folder("blueprint_correct_save")

map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


@pytest.fixture(scope="module")
def opened(browser, map_app):
    shutil.rmtree(BLUEPRINT_FOLDER, ignore_errors=True)
    page = browser.new_page()
    line = Line()
    page.route_web_socket(re.compile(r"websocket"), line.route)
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    _wait(page)
    yield page, line
    page.close()


def _open_plot(page: Page, plot: str) -> None:
    _open_plot_in(page, plot, BLUEPRINT_FOLDER)


def _draft(name: str) -> Path:
    return _draft_in(name, BLUEPRINT_FOLDER)


def _message(page: Page):
    return page.locator("#bp-message_text")


def _not_refused(page: Page) -> None:
    expect(_message(page)).not_to_contain_text(CHANGED_MEANWHILE)
    expect(page.locator("#bp-kept_text")).to_have_count(0)


def test_two_types_in_two_rows_are_both_written_and_the_typed_name_of_a_new_field_stays(opened):
    page, line = opened
    _choose(page, "fields:MLST")
    selects = page.locator("#bp-fields_table select")
    expect(selects.nth(1)).to_be_visible(timeout=30000)
    name = page.locator("[data-part='new field'] input[type=text]")
    name.fill("jane_doe_column")
    _wait(page)
    before = _draft("MLST_fields.yaml").read_text() if list(Path(BLUEPRINT_FOLDER).rglob("MLST_fields.yaml")) else None
    values = [selects.nth(i).input_value() for i in range(2)]
    chosen = ["Categorical" if v != "Categorical" else "String" for v in values]
    with line.held(page):
        selects.nth(0).select_option(chosen[0])
        page.wait_for_timeout(800)
        selects.nth(1).select_option(chosen[1])
    _not_refused(page)
    for i in range(2):
        expect(selects.nth(i)).to_have_value(chosen[i])
    expect(name).to_have_value("jane_doe_column")
    assert before is None or _draft("MLST_fields.yaml").read_text() != before
    page.click("#bp-undo")
    expect(_message(page)).to_contain_text("Undone", timeout=60000)
    page.click("#bp-undo")
    _wait(page)


def test_a_second_save_from_the_same_form_writes_the_new_text(opened):
    page, line = opened
    _open_plot(page, "miaou")
    with line.held(page):
        page.fill("#bp-ef_ui_label", "Ola a")
        page.click("#bp-elem_save")
        page.wait_for_timeout(1000)
        page.fill("#bp-ef_ui_label", "Ola b")
        page.click("#bp-elem_save")
    _not_refused(page)
    assert "Ola b" in _draft("miaou.yaml").read_text()
    expect(page.locator("#bp-ef_ui_label")).to_have_value("Ola b", timeout=30000)


def test_save_after_an_undo_of_another_part_is_written(opened):
    page, line = opened
    _open_plot(page, "miaou")
    page.fill("#bp-ef_ui_label", "Nordmann one")
    page.click("#bp-elem_save")
    _wait(page)
    _open_plot(page, "year_distribution")
    with line.held(page):
        page.click("#bp-undo")          # takes back the change of miaou, not of the part shown
        page.wait_for_timeout(1500)
        page.fill("#bp-ef_ui_label", "Jane year")
        page.click("#bp-elem_save")
    _not_refused(page)
    assert "Jane year" in _draft("year_distribution.yaml").read_text()
    assert "Nordmann one" not in _draft("miaou.yaml").read_text()


def test_save_clicked_while_the_check_of_see_why_runs_is_written_and_text_typed_then_stays(opened):
    page, line = opened
    _open_plot(page, "miaou")
    with line.held(page):
        page.click("#bp-see_why")
        page.wait_for_timeout(1500)
        page.fill("#bp-ef_ui_label", "Kari while checking")
        page.click("#bp-elem_save")
    _not_refused(page)
    assert "Kari while checking" in _draft("miaou.yaml").read_text()
    # typed while the form is drawn again, with no Save: it stays in its box and is written by the next Save
    with line.held(page):
        page.click("#bp-see_why")
        page.wait_for_timeout(1500)
        page.fill("#bp-ef_ui_label", "Kari typed late")
    expect(page.locator("#bp-ef_ui_label")).to_have_value("Kari typed late", timeout=30000)
    page.click("#bp-elem_save")
    _wait(page)
    assert "Kari typed late" in _draft("miaou.yaml").read_text()


def test_a_change_made_by_somebody_else_is_not_overwritten_the_text_is_kept_and_can_be_saved_again(opened):
    page, line = opened
    _open_plot(page, "miaou")
    file = _draft("miaou.yaml")
    held = re.sub(r"(?m)^ui_label:.*$", 'ui_label: "Written elsewhere"', file.read_text(), count=1)
    file.write_text(held)          # another window of the app
    page.fill("#bp-ef_ui_label", "Jane kept")
    page.click("#bp-elem_save")
    expect(_message(page)).to_contain_text(CHANGED_MEANWHILE, timeout=30000)
    expect(_message(page)).to_contain_text(words.KEPT_BELOW)
    expect(page.locator("#bp-kept_text")).to_contain_text("Jane kept")
    assert file.read_text() == held
    expect(page.locator("#bp-ef_ui_label")).to_have_value("Written elsewhere", timeout=30000)
    page.fill("#bp-ef_ui_label", "Jane kept")
    page.click("#bp-elem_save")
    expect(_message(page)).not_to_contain_text(CHANGED_MEANWHILE, timeout=30000)
    _wait(page)
    assert "Jane kept" in file.read_text()
    page.click("#bp-kept_close")
    expect(page.locator("#bp-kept_text")).to_have_count(0)


def test_a_click_from_the_form_of_another_part_keeps_what_was_typed(opened):
    page, line = opened
    _open_plot(page, "miaou")
    with line.held(page):
        _node(page, "plot:year_distribution").click()
        page.wait_for_timeout(1000)
        page.fill("#bp-ef_ui_label", "Ola refused")
        page.click("#bp-elem_save")
    expect(page.locator("#bp-kept_text")).to_contain_text("Ola refused", timeout=30000)
    assert "Ola refused" not in _draft("miaou.yaml").read_text() + _draft("year_distribution.yaml").read_text()
    page.click("#bp-kept_close")
    _wait(page)


def test_save_of_a_step_form_twice_writes_one_step_with_the_last_values(opened):
    page, line = opened
    _choose(page, "tier:schema:Summary:tier1")
    rows = page.locator(".spv-bp-steps .spv-bp-step")
    count = rows.count()
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_head")
    expect(page.locator("#bp-sp_n")).to_be_visible(timeout=30000)
    _wait(page)
    with line.held(page):
        page.fill("#bp-sp_n", "5")
        page.click("#bp-step_save")
        page.wait_for_timeout(1000)
        page.fill("#bp-sp_n", "7")
        page.click("#bp-step_save")
        page.wait_for_timeout(500)
        page.click("#bp-step_save")          # the same values once more: a double click
    _not_refused(page)
    expect(rows).to_have_count(count + 1)
    expect(_message(page)).to_contain_text("Change step", timeout=30000)
    text = _draft("Summary_wrangling.yaml").read_text()
    assert re.search(r"\bn: 7\b", text) and not re.search(r"\bn: 5\b", text)
    page.click("#bp-undo")
    _wait(page)
    page.click("#bp-undo")
    expect(rows).to_have_count(count, timeout=30000)


def test_apply_this_text_clicked_twice_writes_once_and_a_second_text_from_the_same_box_is_written(opened):
    page, line = opened
    a, _b = _open_two_files(page)
    file = _draft("Summary_wrangling.yaml")
    before = file.read_text()
    text = _box(page, "Summary_wrangling.yaml").input_value().rstrip("\n") + "\n# one\n"
    with line.held(page):
        _box(page, "Summary_wrangling.yaml").fill(text)
        page.click("#bp-text_apply")
        page.wait_for_timeout(800)
        page.click("#bp-text_apply")
    expect(_message(page)).to_contain_text("Change the text of", timeout=30000)
    page.click("#bp-undo")
    expect(_message(page)).to_contain_text("Undone", timeout=30000)
    _wait(page)
    assert file.read_text() == before, "one change, so one Undo takes it back"
    with line.held(page):
        _box(page, "Summary_wrangling.yaml").fill(before.rstrip("\n") + "\n# two\n")
        page.click("#bp-text_apply")
        page.wait_for_timeout(800)
        _box(page, "Summary_wrangling.yaml").fill(before.rstrip("\n") + "\n# three\n")
        page.click("#bp-text_apply")
    expect(_message(page)).to_contain_text("Change the text of", timeout=30000)
    assert "# three" in file.read_text()
    expect(_box(page, "Summary_wrangling.yaml")).to_have_value(re.compile("# three"), timeout=30000)


def test_text_typed_while_a_redo_brings_back_a_saved_value_never_hides_that_value(opened):
    page, line = opened
    _open_plot(page, "miaou")
    box = page.locator("#bp-ef_ui_label")
    box.fill("Ola x")
    page.click("#bp-elem_save")
    expect(_message(page)).to_contain_text("Change", timeout=30000)
    _wait(page)
    page.click("#bp-undo")
    expect(box).not_to_have_value("Ola x", timeout=30000)
    _wait(page)
    with line.held(page):
        page.click("#bp-redo")
        page.wait_for_timeout(1000)
        box.fill("Ola y")
    expect(box).to_have_value("Ola x", timeout=30000)
    expect(page.locator("#bp-kept_text")).to_contain_text("Ola y")
    page.click("#bp-elem_save")
    _wait(page)
    assert "Ola x" in _draft("miaou.yaml").read_text() and "Ola y" not in _draft("miaou.yaml").read_text()
    page.click("#bp-kept_close")
    expect(page.locator("#bp-kept_text")).to_have_count(0)


def test_the_list_of_kept_text_holds_only_what_the_person_typed(opened):
    page, line = opened
    _open_plot(page, "miaou")
    file = _draft("miaou.yaml")
    box = page.locator("#bp-ef_ui_label")
    for written, typed in (("Elsewhere one", "Jane typed"), ("Elsewhere two", None)):
        file.write_text(re.sub(r"(?m)^ui_label:.*$", f'ui_label: "{written}"', file.read_text(), count=1))          # another window of the app
        if typed:
            box.fill(typed)
        page.click("#bp-elem_save")          # the second time nothing is typed: the box holds what the other writer wrote first
        expect(box).to_have_value(written, timeout=30000)
        _wait(page)
    kept = page.locator("#bp-kept_text")
    expect(kept).to_contain_text("Jane typed")
    expect(kept).not_to_contain_text("Elsewhere")
    page.click("#bp-kept_close")
    expect(kept).to_have_count(0)


def test_a_double_click_on_add_layer_adds_one_layer_and_says_nothing_more(opened):
    page, line = opened
    _open_plot(page, "miaou")
    layers = page.locator("[data-layer]")
    count = layers.count()
    part = page.locator("[data-part='layers']")
    part.locator(".selectize-input").click()
    page.locator(".selectize-dropdown-content [data-value='plotnine_coord_flip']:visible").click()
    _wait(page)
    with line.held(page):
        add = part.locator("button", has_text="Add layer")
        add.click()
        page.wait_for_timeout(800)
        add.click()
    expect(layers).to_have_count(count + 1, timeout=30000)
    expect(_message(page)).to_contain_text("Add the layer plotnine_coord_flip")
    expect(_message(page)).not_to_contain_text("Nothing was changed")
    page.click("#bp-undo")
    expect(layers).to_have_count(count, timeout=30000)


def test_typed_text_that_another_button_left_unsaved_is_still_listed_when_save_is_refused(opened):
    page, line = opened
    _open_plot(page, "miaou")
    layers = page.locator("[data-layer]")
    count = layers.count()
    box = page.locator("#bp-ef_ui_label")
    box.fill("Jane unsaved")
    part = page.locator("[data-part='layers']")
    part.locator(".selectize-input").click()
    page.locator(".selectize-dropdown-content [data-value='plotnine_coord_flip']:visible").click()
    _wait(page)
    part.locator("button", has_text="Add layer").click()          # changes the plot, saves no box
    expect(layers).to_have_count(count + 1, timeout=30000)
    expect(box).to_have_value("Jane unsaved")
    _wait(page)
    file = _draft("miaou.yaml")
    file.write_text(re.sub(r"(?m)^ui_label:.*$", 'ui_label: "Elsewhere three"', file.read_text(), count=1))
    page.click("#bp-elem_save")
    expect(page.locator("#bp-kept_text")).to_contain_text("Jane unsaved", timeout=30000)
