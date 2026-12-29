"""BLUEPRINT screen, slice BP-S19, in a browser (qa app features): the map of the data, its link to the tree, the node menu, and the editable recipe text.

What is tested (the design expects, before the run): a click on a dot selects the same place as a click on its tree line; a click on the tree moves the mark on the map; the menu of the
selected node offers "Branch from here" (the branch is made, one edit, one undo), "Add a step here" and "Show in the recipe text" (the tab opens at the file of the tier); a recipe with
no plot and no join still draws a map; with the flag `data_analysis_recipe_edit_enabled` the recipe text is a text box and Apply is ONE edit that the check judges and Undo takes back.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_map_browser.py -q

# @deps
# consumes: app/tests/blueprint_map_app.py (the Alerts lines through alert_row), app/blueprint/map_panel.py, app/blueprint/screen.py, app/src/www/lineage_view.js
# doc: .claude/design/spaces/BLUEPRINT.md (sections 3, 8.1)
# @end_deps
"""
import re
import os
import shutil
from pathlib import Path

from app.tests.conftest import own_run_folder
import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

HERE = Path(__file__).parent
REPO = HERE.parents[1]
FOLDER = own_run_folder("blueprint_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it
DEMO = REPO / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
ISOLATES = "isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-{i % 28 + 1:02d}\t{i * 0.5}\tA{i}\n" for i in range(1, 21))

map_app = create_app_fixture(str(HERE / "blueprint_map_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


def _box(page: Page, file_name: str):
    """The box of the tab "Recipe text" that holds `file_name`: the box of the file shown before can still be on the page while the next one is drawn."""
    return page.locator(f".spv-bp-textbox[data-file$='/{file_name}'] textarea")


def _dot(page: Page, place: str):
    return page.locator(f".spv-bp-map .spv-lin-dot[data-id='{place}']")


@pytest.fixture(scope="module")
def demo_page(browser, map_app):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(map_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(DEMO))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
    page.wait_for_selector(".spv-bp-map .spv-lin-dot", timeout=60000)
    yield page
    page.close()


def test_the_map_is_drawn_from_the_shared_script_with_a_dot_per_place(demo_page: Page):
    page = demo_page
    expect(_dot(page, "T1:Summary")).to_be_visible()
    expect(_dot(page, "P:miaou")).to_be_attached()
    assert page.locator(".spv-bp-map .spv-lineage[data-single='1']").count() == 1
    assert page.locator(".spv-bp-map .spv-lin-staged").is_hidden()        # HOME's list of chosen places is not part of this screen


def test_a_click_on_a_dot_selects_the_same_place_as_the_tree(demo_page: Page):
    page = demo_page
    _dot(page, "T1:ResFinder").dispatch_event("click")
    _wait(page)
    expect(page.locator(".spv-bp-chosen")).to_have_count(1)
    expect(page.locator(".spv-bp-chosen")).to_contain_text("Tier 1")
    expect(page.locator(".spv-bp-mapmenu")).to_contain_text("Tier 1 of table ResFinder")
    expect(page.locator("#bp-shared_text, .spv-bp-right h5").first).to_contain_text("ResFinder")
    tree_selected = page.locator(".spv-bp-chosen").get_attribute("onclick")
    assert "tier:schema:ResFinder:tier1" in tree_selected                       # the very node a click on its tree line selects
    # a second click on the same dot keeps it selected (it is never toggled off)
    _dot(page, "T1:ResFinder").dispatch_event("click")
    _wait(page)
    expect(page.locator(".spv-bp-mapmenu")).to_contain_text("Tier 1 of table ResFinder")


def test_a_click_on_the_tree_moves_the_mark_on_the_map(demo_page: Page):
    page = demo_page
    page.locator("button.spv-bp-node[onclick*='tier:join:ST22_Anchor:tier1']").click()
    _wait(page)
    expect(page.locator(".spv-bp-map .spv-lin-dot.chosen")).to_have_attribute("data-id", "T1:ST22_Anchor", timeout=15000)   # the mark follows the message, so wait for it
    # a named T2 is a place of the map: its dot is marked
    page.locator("button.spv-bp-node[onclick*='tier:named_t2:hits_by_gene_count:tier2']").click()
    _wait(page)
    expect(page.locator(".spv-bp-map .spv-lin-dot.chosen")).to_have_attribute("data-id", "T2:hits_by_gene_count", timeout=15000)


def test_the_node_menu_branches_from_the_end_of_a_tier_and_undo_takes_it_back(demo_page: Page):
    page = demo_page
    _dot(page, "T1:Summary").dispatch_event("click")
    _wait(page)
    menu = page.locator(".spv-bp-mapmenu")
    expect(menu).to_contain_text("Branch from here")
    menu.locator("button[data-branch='new_plot']").click()
    _wait(page)
    page.fill("#bp-br_id", "from_map")
    page.fill("#bp-br_label", "From the map")
    page.click("#bp-branch_do")
    _wait(page)
    expect(page.locator("#bp-message_text")).to_contain_text("plot", timeout=30000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("from_map", timeout=30000)
    page.wait_for_selector(".spv-bp-map .spv-lin-dot[data-id='P:from_map']", state="attached", timeout=30000)
    page.click("#bp-undo")
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=30000)
    expect(page.locator(".spv-bp-tree")).not_to_contain_text("from_map", timeout=30000)
    expect(page.locator(".spv-bp-map .spv-lin-dot[data-id='P:from_map']")).to_have_count(0, timeout=30000)


def test_the_node_menu_adds_a_step_here_and_shows_the_recipe_text_of_the_tier(demo_page: Page):
    page = demo_page
    _dot(page, "T2:hits_by_gene_count").dispatch_event("click")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='add']").click()
    _wait(page)
    expect(page.locator("#bp-step_action")).to_be_visible()
    page.click("#bp-step_cancel")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait(page)
    expect(page.locator("a[data-value='Recipe text'].active")).to_be_visible()
    expect(page.locator("#bp-text_file")).to_have_value(re.compile(r"\.yaml$"), timeout=15000)
    expect(page.locator("#bp-centre_tab")).to_be_in_viewport(timeout=10000)      # the tab is below the map: opening it brings it into view
    pick = page.locator("#bp-text_file")
    of_the_tier = pick.input_value()
    other = next(v for v in pick.evaluate("e => [...e.options].map(o => o.value)") if v != of_the_tier)
    pick.select_option(other)
    _wait(page)
    _dot(page, "T2:hits_by_gene_count").dispatch_event("click")      # pressed again, the map's way still wins over the file the user moved to
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    expect(pick).to_have_value(of_the_tier, timeout=15000)


def test_the_recipe_text_is_a_text_box_with_the_flag_and_apply_is_one_edit(demo_page: Page):
    """The flag is on in this app. A change of the text is ONE edit: the message says so, the check line judges it, Undo takes it back (design 6, D-0009)."""
    page = demo_page
    page.click("a[data-value='Recipe text']")
    _wait(page)
    box = page.locator(".spv-bp-textbox textarea")
    expect(box).to_be_visible()
    original = box.input_value()
    changed = original.replace("id:", "id:", 1) + "\n# a note written in the text box\n"
    box.fill(changed)
    page.click("#bp-text_apply")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors")
    expect(page.locator(".spv-bp-textbox textarea")).to_have_value(changed, timeout=15000)
    page.click("#bp-undo")
    expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=60000)      # the Apply before it and the Undo each take seconds on the demo recipe
    expect(page.locator(".spv-bp-textbox textarea")).to_have_value(original, timeout=30000)


def test_a_draft_with_no_join_and_no_plot_has_a_map(browser, map_app, tmp_path):
    page = browser.new_page()
    try:
        data = tmp_path / "isolates.tsv"
        data.write_text(ISOLATES, encoding="utf-8")
        page.goto(map_app.url)
        page.click("#bp-start_new")
        _wait(page)
        page.fill("#bp-new_id", "iso_map")
        page.set_input_files("#bp-data_files", str(data))
        expect(page.locator("text=isolates.tsv").first).to_be_visible(timeout=15000)
        page.select_option("#bp-idcol_isolates_tsv", "isolate")
        page.select_option("#bp-kind_isolates_tsv", "data")
        page.click("#bp-create_session")
        _wait(page)
        page.wait_for_selector(".spv-bp-map .spv-lin-dot[data-id='T1:isolates']", state="attached", timeout=30000)
        assert page.locator(".spv-bp-map .spv-lin-dot[data-id^='T3:']").count() == 0
    finally:
        page.close()


def _make_an_advice(page: Page) -> None:
    """Give the draft one advice (information, never an error): a step that keeps at most k rows (ST14) at the tier 1 of MLST, added through the recipe text."""
    _dot(page, "T1:MLST").dispatch_event("click")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait(page)
    expect(page.locator("#bp-shared_text, .spv-bp-right h5").first).to_contain_text("MLST")
    box = _box(page, "MLST_wrangling.yaml")
    expect(box).to_have_value(re.compile("sequence_type"), timeout=15000)
    box.fill(box.input_value().rstrip() + "\n  - action: polars_top_k\n    k: 1000\n    by: [sample_id]\n")
    page.click("#bp-text_apply")
    _wait(page)


def test_a_place_with_a_problem_is_marked_on_the_map_and_the_mark_goes_with_undo(demo_page: Page):
    """The check judges a text edit that names an action nobody registered: the dot of that place gets a "!" (not drawn again), Undo takes it away."""
    page = demo_page
    _make_an_advice(page)
    _dot(page, "T1:Summary").dispatch_event("click")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait(page)
    box = _box(page, "Summary_wrangling.yaml")
    expect(box).to_be_visible(timeout=15000)
    text = box.input_value()
    assert "action: " in text
    box.fill(re.sub(r"action: \S+", "action: polars_no_such_action", text, count=1))
    page.click("#bp-text_apply")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("1 error", timeout=30000)
    # The mark is the text element right after the dot of its place. The draft also carries an advice, which the map marks with "i"
    # (information, D-1405) and never with "!": the error and the information are told apart.
    info = _dot(page, "T1:MLST").locator("xpath=following-sibling::*[1]")
    expect(info).to_have_text("i", timeout=15000)
    mark = _dot(page, "T1:Summary").locator("xpath=following-sibling::*[1]")
    expect(mark).to_have_text("!", timeout=15000)
    page.click("#bp-undo")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)
    expect(mark).not_to_have_text("!", timeout=15000)
    expect(info).to_have_text("i")
    page.click("#bp-undo")                                                # the advice goes too: the draft is as it was opened
    _wait(page)
    expect(info).not_to_have_text("i", timeout=15000)


def test_the_map_is_a_foldable_block_of_the_centre_above_the_tabs_and_the_tree_stays_left(demo_page: Page):
    """D-1385: the map is in the CENTRAL panel above the tabs, the tree in the left panel; a fold and an open again keep the map."""
    page = demo_page
    assert page.locator(".spv-bp-left .spv-bp-map").count() == 0
    assert page.locator(".spv-bp-left .spv-bp-tree").count() == 1
    assert page.locator(".spv-bp-centre > .spv-bp-map").count() == 1
    map_box = page.locator(".spv-bp-centre > .spv-bp-map").bounding_box()
    tabs_box = page.locator(".spv-bp-centre .nav-tabs").first.bounding_box()
    assert map_box["y"] + map_box["height"] <= tabs_box["y"] + 1, "the map block lies above the tabs"
    assert map_box["width"] > 400, "the map has the width of the centre, not of the 240 px left panel"
    dots_before = page.locator(".spv-bp-map .spv-lin-dot").count()
    assert dots_before > 0
    page.locator(".spv-bp-map > summary").click()                       # fold
    expect(page.locator(".spv-bp-map .spv-lineage")).to_be_hidden()
    expect(page.locator(".spv-bp-centre .nav-tabs").first).to_be_visible()   # the work tabs stay
    page.locator(".spv-bp-map > summary").click()                       # open again
    expect(page.locator(".spv-bp-map .spv-lineage")).to_be_visible()
    assert page.locator(".spv-bp-map .spv-lin-dot").count() == dots_before
    _dot(page, "T1:Summary").dispatch_event("click")                      # and a click still works after the fold
    _wait(page)
    expect(page.locator(".spv-bp-mapmenu")).to_contain_text("Tier 1 of table Summary")


def _poll_alerts(page: Page) -> None:
    """Draw the Alerts lines again and wait for THAT drawing: each drawing carries the number of the click that asked for it."""
    asked = int(page.locator("#test_alerts").get_attribute("data-poll")) + 1
    page.click("#poll_alerts")
    expect(page.locator(f"#test_alerts[data-poll='{asked}']")).to_be_attached(timeout=60000)


def test_the_problems_of_the_check_follow_the_alerts_lines(demo_page: Page):
    """D-1383, D-1394, D-1395: a new finding is one Alerts line; an unrelated change does not write it again; a fixed problem's line is removed; there is no Problems tab."""
    page = demo_page
    assert "Problems" not in page.locator(".spv-bp-centre .nav-tabs a.nav-link").all_inner_texts()
    _dot(page, "T1:Summary").dispatch_event("click")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait(page)
    box = _box(page, "Summary_wrangling.yaml")
    expect(box).to_be_visible(timeout=15000)
    original = box.input_value()
    bad = re.sub(r"action: \S+", "action: polars_no_such_action", original, count=1)
    _poll_alerts(page)
    before = page.locator(".test-alert").count()
    box.fill(bad)
    page.click("#bp-text_apply")
    expect(page.locator("#bp-check_line")).to_contain_text("1 error", timeout=30000)
    _poll_alerts(page)
    lines = page.locator(".test-alert")
    assert lines.count() > before, "the finding of the check is written"
    assert "BLUEPRINT, error:" in lines.last.inner_text() or "BLUEPRINT, warning:" in lines.last.inner_text()
    page.click("#bp-undo")                                                # the problem is fixed: its line is removed
    expect(page.locator("#bp-check_line")).to_contain_text("0 errors", timeout=30000)
    _poll_alerts(page)
    assert page.locator(".test-alert").count() == before


def _make_a_problem(page: Page) -> str:
    """Put one error into the tier 1 of Summary through the recipe text; returns the original text so that the caller can undo."""
    _dot(page, "T1:Summary").dispatch_event("click")
    _wait(page)
    page.locator(".spv-bp-mapmenu button[data-menu='text']").click()
    _wait(page)
    box = _box(page, "Summary_wrangling.yaml")
    expect(box).to_be_visible(timeout=15000)
    box.fill(re.sub(r"action: \S+", "action: polars_no_such_action", box.input_value(), count=1))
    page.click("#bp-text_apply")
    expect(page.locator("#bp-check_line")).to_contain_text("1 error", timeout=30000)
    _poll_alerts(page)
    return box.input_value()


def test_a_click_on_an_alerts_line_and_on_the_mark_opens_the_place_that_fixes_it(demo_page: Page):
    """D-1407: the BLUEPRINT line of the Alerts panel is a button (keyboard reachable) that picks the place like a tree click; the "!" of the map does the same."""
    page = demo_page
    _make_a_problem(page)
    line = page.locator(".test-alert button.spv-alert-link", has_text="BLUEPRINT, error:").first
    expect(line).to_be_visible()
    key = line.get_attribute("onclick").split('", "')[-1].split('"')[0]
    assert key, "the line carries the key of its place"
    tree_line = f".spv-bp-tree button[onclick*='\"{key}\"']"
    _dot(page, "T1:ResFinder").dispatch_event("click")                      # the selection is elsewhere
    _wait(page)
    chosen = page.locator(".spv-bp-chosen")
    expect(chosen).not_to_have_attribute("onclick", re.compile(re.escape(key)))      # waits for the new selection, the check is not a single read
    line.focus()
    expect(line).to_be_focused()                                            # the key press goes to the line
    page.keyboard.press("Enter")                                            # the keyboard works as a click
    _wait(page)
    expect(chosen).to_have_attribute("onclick", re.compile(re.escape(key)))         # "the place of the problem is the selected node"
    expect(page.locator(tree_line)).to_have_attribute("aria-current", "true")
    # the mark on the map: select another place, then click the "!"
    _dot(page, "T1:ResFinder").dispatch_event("click")
    _wait(page)
    expect(chosen).not_to_have_attribute("onclick", re.compile(re.escape(key)))
    page.locator(".spv-bp-map .spv-lin-dotmark", has_text="!").first.click()
    _wait(page)
    expect(chosen).to_have_attribute("onclick", re.compile(re.escape(key)))         # a click on the ! picks the place as the dot does
    page.click("#bp-undo")
    _wait(page)
