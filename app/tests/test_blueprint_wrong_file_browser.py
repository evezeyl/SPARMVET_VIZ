"""BLUEPRINT in a browser (qa app features): what the user does in a box or a form that is still on the page, while the server has already drawn the next one, is never
written into the file or the part drawn since.

How the moment is made: the messages from the server to the browser are held (a slow line, a busy server). The browser still sends. So the list already says file B while
the box still holds file A, and the tree can be on part B while the form of part A is still on the page. What the design expects: nothing is written, one sentence says so,
and what was typed in a box of the recipe text is kept for its own file.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_wrong_file_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py, app/blueprint/screen.py, app/blueprint/drawn_for.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
import re
import shutil
from contextlib import contextmanager
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.blueprint import words
from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.tests.conftest import own_run_folder

HERE = Path(__file__).parent
REPO = HERE.parents[1]
BLUEPRINT_FOLDER = own_run_folder("blueprint_wrong_file")      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only
DEMO = REPO / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
TYPED = "# typed by Jane Doe\n"

map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


class Line:
    """The line from the server to the browser: `held()` keeps every message until the block ends."""

    def __init__(self) -> None:
        self.holding, self.waiting, self.socket = False, [], None

    def route(self, socket) -> None:
        self.socket = socket
        server = socket.connect_to_server()
        server.on_message(lambda message: self.waiting.append(message) if self.holding else socket.send(message))

    @contextmanager
    def held(self, page: Page):
        self.holding = True
        try:
            yield
            page.wait_for_timeout(1500)          # the server has what the browser sent
        finally:
            self.holding = False
            while self.waiting:
                self.socket.send(self.waiting.pop(0))
        _wait(page)


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(700)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)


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


def _files() -> dict:
    """Every file of the draft's recipe folder: {path: bytes}."""
    main = next(p for p in Path(BLUEPRINT_FOLDER).rglob(DEMO.name))
    return {p.relative_to(main.parent).as_posix(): p.read_bytes() for p in sorted(main.parent.rglob("*")) if p.is_file()}


def _node(page: Page, key: str):
    return page.locator(f"button.spv-bp-node[onclick*='\"{key}\"']")


def _choose(page: Page, key: str) -> None:
    _node(page, key).click()
    _wait(page)


def _draft(name: str, folder: str = BLUEPRINT_FOLDER) -> Path:
    """The file `name` of the draft's recipe folder."""
    main = next(p for p in Path(folder).rglob(DEMO.name))
    return next(p for p in main.parent.rglob(name))


def _open_plot(page: Page, plot: str, folder: str = BLUEPRINT_FOLDER) -> None:
    """Choose a plot and wait until ITS form is on the page (`_wait` alone can return before the server says it is busy): the box of the name holds the name in its file."""
    _choose(page, f"plot:{plot}")
    label = yaml.safe_load(_draft(f"{plot}.yaml", folder).read_text(encoding="utf-8"))["ui_label"]
    expect(page.locator("#bp-ef_ui_label")).to_have_value(label, timeout=30000)
    _wait(page)


def _box(page: Page, name: str):
    return page.locator(f".spv-bp-textbox[data-file$='/{name}'] textarea")


def _open_two_files(page: Page):
    """The tab "Recipe text" on the file of Summary; returns the two names of the list (A shown, B another)."""
    page.click("a[data-value='Recipe text']")
    _wait(page)
    names = page.locator("#bp-text_file option").evaluate_all("options => options.map(o => o.value)")
    a = next(n for n in names if n.endswith("/Summary_wrangling.yaml"))
    b = next(n for n in names if n.endswith("/MLST_wrangling.yaml"))
    page.select_option("#bp-text_file", a)
    _wait(page)
    expect(_box(page, "Summary_wrangling.yaml")).to_be_visible(timeout=30000)
    return a, b


def test_apply_from_the_box_of_a_while_b_is_chosen_writes_nothing_and_keeps_the_text(opened):
    page, line = opened
    a, b = _open_two_files(page)
    before = _files()
    typed = _box(page, "Summary_wrangling.yaml").input_value().rstrip("\n") + "\n" + TYPED
    with line.held(page):
        page.select_option("#bp-text_file", b)
        page.wait_for_timeout(1000)
        _box(page, "Summary_wrangling.yaml").fill(typed)          # the box on the page is still A's
        page.click("#bp-text_apply")
    assert _files() == before, "nothing is written, in B or in A"
    expect(page.locator("#bp-message_text")).to_contain_text(words.TEXT_NOT_SHOWN.format(name=a), timeout=30000)
    expect(page.locator("#bp-message_text")).to_contain_text(words.TEXT_STILL_KEPT.format(name=a))
    expect(_box(page, "MLST_wrangling.yaml")).to_have_value(before[b].decode("utf-8"))
    page.select_option("#bp-text_file", a)
    expect(_box(page, "Summary_wrangling.yaml")).to_have_value(typed, timeout=30000)
    page.click("#bp-text_reload")
    expect(_box(page, "Summary_wrangling.yaml")).to_have_value(before[a].decode("utf-8"), timeout=30000)


def test_text_typed_in_the_box_of_a_without_apply_is_kept_for_a_and_said(opened):
    page, line = opened
    a, b = _open_two_files(page)
    before = _files()
    typed = _box(page, "Summary_wrangling.yaml").input_value().rstrip("\n") + "\n" + TYPED
    with line.held(page):
        page.select_option("#bp-text_file", b)
        page.wait_for_timeout(1000)
        _box(page, "Summary_wrangling.yaml").fill(typed)
    expect(page.locator("#bp-message_text")).to_contain_text(words.TEXT_LATE.format(name=a), timeout=30000)
    expect(_box(page, "MLST_wrangling.yaml")).to_have_value(before[b].decode("utf-8"))
    page.select_option("#bp-text_file", a)
    expect(_box(page, "Summary_wrangling.yaml")).to_have_value(typed, timeout=30000)
    page.click("#bp-text_reload")
    _wait(page)
    assert _files() == before


def test_an_apply_of_the_box_shown_still_writes_its_file_and_undo_takes_it_back(opened):
    page, line = opened
    a, b = _open_two_files(page)
    before = _files()
    box = _box(page, "Summary_wrangling.yaml")
    box.fill(box.input_value().rstrip("\n") + "\n" + TYPED)
    page.click("#bp-text_apply")
    expect(page.locator("#bp-message_text")).to_contain_text("Change the text of", timeout=60000)
    after = _files()
    assert TYPED.encode() in after[a] and {n for n in after if after[n] != before[n]} == {a}
    page.click("#bp-undo")
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=60000)
    assert _files() == before


def _refused(page: Page, before: dict) -> None:
    expect(page.locator("#bp-message_text")).to_contain_text(CHANGED_MEANWHILE, timeout=30000)
    assert _files() == before, "nothing is written"


def test_save_in_the_form_of_one_plot_does_not_write_the_plot_chosen_since(opened):
    page, line = opened
    _open_plot(page, "miaou")
    before = _files()
    with line.held(page):
        _node(page, "plot:year_distribution").click()
        page.wait_for_timeout(1000)
        page.fill("#bp-ef_ui_label", "Ola Nordmann")          # still the form of miaou
        page.click("#bp-elem_save")
    _refused(page, before)


def test_add_in_the_step_form_of_one_table_does_not_add_to_the_table_chosen_since(opened):
    page, line = opened
    _choose(page, "tier:schema:Summary:tier1")
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_reverse")
    _wait(page)
    before = _files()
    with line.held(page):
        _node(page, "tier:schema:MLST:tier1").click()
        page.wait_for_timeout(1000)
        page.click("#bp-step_save")
    _refused(page, before)


def test_a_type_chosen_in_the_fields_of_one_table_does_not_change_the_table_chosen_since(opened):
    page, line = opened
    _choose(page, "fields:MLST")
    select = page.locator("select[aria-label='Type of sample_id']")
    expect(select).to_be_visible(timeout=30000)
    before = _files()
    with line.held(page):
        _node(page, "fields:Summary").click()
        page.wait_for_timeout(1000)
        select.select_option("Categorical")
    _refused(page, before)


def test_a_data_file_given_in_the_box_of_one_table_is_not_listed_for_the_table_chosen_since(opened, tmp_path):
    page, line = opened
    _choose(page, "fields:MLST")
    # the form on the page must be MLST's before the line is held: `_wait` can return before the server says it is busy, and the file then went into the box of the table still shown
    expect(page.locator(".spv-bp-screen h5", has_text="MLST")).to_be_visible(timeout=30000)
    expect(page.locator("select[aria-label='Type of sample_id']")).to_be_visible(timeout=30000)
    data = tmp_path / "given.tsv"
    data.write_text("sample_id\tx\nS1\t1\n")
    before = _files()
    with line.held(page):
        _node(page, "fields:Summary").click()
        page.wait_for_timeout(1000)
        page.set_input_files("#bp-table_file", str(data))
    _refused(page, before)


def test_rename_in_the_form_of_one_place_does_not_rename_the_place_chosen_since(opened):
    page, line = opened
    first = "tier:named_t2:hits_by_gene_count:tier2"
    _choose(page, first)
    keys = page.locator("button.spv-bp-node").evaluate_all("nodes => nodes.map(n => n.getAttribute('onclick'))")
    other = next(m.group(0) for k in keys if "hits_by_gene_count" not in k for m in [re.search(r"tier:named_t2:\w+:tier2", k)] if m)
    page.click("#bp-place_rename_open")
    expect(page.locator("#bp-place_new_id")).to_be_visible()    # held before the form is there, the test would have nothing to type in
    _wait(page)
    before = _files()
    with line.held(page):
        _node(page, other).click()
        page.wait_for_timeout(1000)
        page.fill("#bp-place_new_id", "jane_doe_place")
        page.click("#bp-place_rename_do")
    _refused(page, before)


# The three below: an identical step, field or layer also sits in the part chosen since, so the check of the element alone would let the click through.
def test_delete_of_a_step_in_the_list_of_one_join_does_not_delete_in_the_join_chosen_since(opened):
    page, line = opened
    _choose(page, "tier:join:PlasmidFinder_with_metadata:tier1")
    rows = page.locator(".spv-bp-steps")
    expect(rows).to_contain_text("polars_unique", timeout=30000)
    _wait(page)
    before = _files()
    with line.held(page):
        _node(page, "tier:join:ResFinder_with_metadata:tier1").click()
        page.wait_for_timeout(1000)
        rows.locator("button", has_text="Delete").nth(1).click()
    _refused(page, before)


def test_delete_of_a_field_of_one_table_does_not_delete_the_field_of_that_name_in_the_table_chosen_since(opened):
    page, line = opened
    _choose(page, "fields:Bracken")
    expect(page.locator(".spv-bp-screen h5", has_text="Bracken")).to_be_visible(timeout=30000)
    row = page.locator("#bp-fields_table tr", has=page.locator("select[aria-label='Type of sample_id']"))
    expect(row).to_be_visible(timeout=30000)
    _wait(page)
    before = _files()
    with line.held(page):
        _node(page, "fields:FastP").click()
        page.wait_for_timeout(1000)
        row.locator("button", has_text="Delete").click()
    _refused(page, before)


def test_remove_of_a_layer_of_one_plot_does_not_remove_the_same_layer_of_the_plot_chosen_since(opened):
    page, line = opened
    _choose(page, "plot:mlst_bar")
    expect(page.locator("#bp-ef_ui_label")).to_have_value("MLST Bar", timeout=30000)      # its form, not the one left by the test before
    remove = page.locator("[data-layer='0'] button", has_text="Remove")
    expect(remove).to_be_visible(timeout=30000)
    before = _files()
    with line.held(page):
        _node(page, "plot:qa_amr_genes_per_sample").click()
        page.wait_for_timeout(1000)
        remove.click()
    _refused(page, before)
