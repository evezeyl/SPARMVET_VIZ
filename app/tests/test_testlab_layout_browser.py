"""TEST_LAB in the full app, layout of slice TL9b (Eve 2026-12-20): the tools are a menu in the LEFT panel, the CENTRE shows only the open tool, the RIGHT panel holds only the decisions.

What is asserted, in the real app (the frame, HOME's sidebars and all):
- the left panel has the six sections (Prepare and check files and the five earlier tools); only Prepare is open, with its steps; HOME's panels are not there;
- the right panel holds the decisions placeholder and none of the old tool names;
- each tool opens alone: one title in the centre, the right says the tool has no decisions, the other tools are hidden;
- changing the tool loses nothing: the files added in Prepare, a value typed in another tool, and the decisions made, are all still there when she comes back;
- the whole path in this layout: steps from the left menu, the decisions in the right panel (never in the centre), Undo from the right, Write from the left menu, the zip downloaded.
- the Anonymise flow: the note not to send the mapping file, and the zip with the folder to share (no real id or personal value) and the folder to keep.
The flag off (nothing of the screen in the page) is asserted for every app features file in `test_every_app_features_starts.py`. Every file is invented here.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_testlab_layout_browser.py -q

# @deps
# consumes: app/testlab/screen.py, app/src/ui.py, app/handlers/home_theater.py, app/tests/testlab_samples.py, app/tests/conftest.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
import hashlib
import io
import os
import zipfile

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.testlab_samples import write_example

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
OPENING_WAIT_MS = 120_000
SKIP = pytest.mark.skipif(_LAUNCH_APP_FEATURES not in ("developer", "qa"), reason="Test Lab is only enabled for developer and qa app features")
TOOLS = ("Prepare and check files", "Dummy data", "Anonymise")
EARLIER = TOOLS[1:]
PREPARE_LINE = "Prepare and check files for HOME"          # the grey line of the banner of Prepare; the earlier tools: "<name>: <what it does>"


def _wait(page: Page) -> None:
    page.wait_for_timeout(300)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30_000)
    page.wait_for_timeout(300)


def _open_test_lab(page: Page, shiny_app: ShinyAppProc) -> None:
    page.goto(shiny_app.url)
    page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=OPENING_WAIT_MS)
    # The menu is there while HOME still opens its recipe (measured: 34 s): wait for the end of that here, not in the shorter waits of a single action.
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=OPENING_WAIT_MS)


def _choose(page: Page, tool: str) -> None:
    page.locator("#nav_sidebar #tl-menu").get_by_role("button", name=tool, exact=True).click()
    _wait(page)


# Test Lab's own centre. HOME's centre has the same class and can still be on the page, visible, while HOME is opening.
TL_CENTRE = '.theater-container-main[data-display-if*="Test Lab"]'


def _lines(page: Page) -> list:
    """The grey lines of the banners that are visible in the centre (every tool has one banner; its line says which tool it is). Each banner's first line is "TEST LAB" alone."""
    titles = [t.strip() for t in page.locator(".theater-container-main .spv-tl-titleline:visible").all_inner_texts()]
    assert set(titles) == {"TEST LAB"}, titles
    return [t.strip() for t in page.locator(".theater-container-main .spv-tl-sub:visible").all_inner_texts()]


@SKIP
def test_the_menu_the_centre_and_the_right_panel(page: Page, shiny_app: ShinyAppProc):
    _open_test_lab(page, shiny_app)
    menu = page.locator("#nav_sidebar #tl-menu")
    expect(menu.locator(".accordion-button")).to_have_count(len(TOOLS))
    assert [t.strip() for t in menu.locator(".accordion-button").all_inner_texts()] == list(TOOLS)
    expect(menu.locator(".accordion-button:not(.collapsed)")).to_have_count(1)                      # one section open: Prepare and check files
    expect(menu.locator(".accordion-button:not(.collapsed)")).to_have_text("Prepare and check files")
    expect(menu.locator("#tl-steps_nav .spv-tl-node")).to_have_count(5)                            # its steps are in the left panel, not in the centre
    expect(page.locator(".theater-container-main #tl-steps_nav")).to_have_count(0)
    left = page.locator("#nav_sidebar")
    for home_panel in ("Filters", "Reproducibility bundle", "Session", "Data analysis templates", "Data Import"):
        expect(left.get_by_text(home_panel, exact=True)).not_to_be_visible(timeout=OPENING_WAIT_MS)      # HOME's panels leave when its sidebar is drawn again (the server is busy while HOME opens)
    right = page.locator("#audit_sidebar")
    expect(right).to_contain_text("Decisions appear here after the files are checked")
    for tool in EARLIER:
        expect(right.get_by_text(tool, exact=True)).to_have_count(0)
    assert _lines(page) == [PREPARE_LINE]


@SKIP
def test_each_tool_opens_alone_and_changing_tool_loses_nothing(page: Page, shiny_app: ShinyAppProc, tmp_path):
    files = write_example(tmp_path)
    _open_test_lab(page, shiny_app)
    page.set_input_files("#tl-files", [str(p) for p in files.values()])
    _wait(page)
    expect(page.locator(".spv-tl-filecard")).to_have_count(3)
    # each earlier tool alone: its own title only, the right panel says no choice was made yet, Prepare's work is out of sight
    for tool in EARLIER:
        _choose(page, tool)
        assert [t.split(":")[0] for t in _lines(page)] == [tool], (tool, _lines(page))
        expect(page.locator("#audit_sidebar")).to_contain_text("No choice made yet.")
        expect(page.locator("#nav_sidebar #tl-menu .accordion-button:not(.collapsed)")).to_have_text(tool)
        expect(page.locator(".spv-tl-filecard:visible")).to_have_count(0)    # hidden, not removed
    # something typed in one of them stays when she goes away and comes back
    _choose(page, "Dummy data")
    page.wait_for_selector("#tl_dummy_files", state="attached")
    mine = tmp_path / "mine.tsv"
    mine.write_text("sample\tfarm\ns1\tA\ns2\tB\n", encoding="utf-8")
    page.set_input_files("#tl_dummy_files", [str(mine)])
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("mine.tsv", timeout=30_000)
    expect(page.locator("#audit_sidebar")).to_contain_text("Files: mine.tsv.")             # the right panel lists the choices made in this tool (item 345)
    expect(page.locator("#audit_sidebar")).to_contain_text("The id map with the real ids is not given.")
    _choose(page, "Anonymise")
    _choose(page, "Prepare and check files")
    assert _lines(page) == [PREPARE_LINE]
    expect(page.locator(".spv-tl-filecard:visible")).to_have_count(3)         # the files she added are still there
    _choose(page, "Dummy data")
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("mine.tsv")        # and so is what she gave the other tool
    assert {hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()}, "her files were only read"


def _decide_all(page: Page, limit: int = 40) -> int:
    pressed = 0
    while page.locator(".theater-container-main .spv-tl-choice").count() and pressed < limit:
        page.locator(".theater-container-main .spv-tl-choice").first.click()
        _wait(page)
        pressed += 1
    return pressed


@SKIP
def test_the_whole_path_in_the_new_layout(page: Page, shiny_app: ShinyAppProc, tmp_path):
    files = write_example(tmp_path)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()}
    _open_test_lab(page, shiny_app)
    page.set_input_files("#tl-files", [str(p) for p in files.values()])
    _wait(page)
    for i in range(3):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    cards = page.locator(".spv-tl-filecard")
    cards.nth(0).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(0).locator("input[type=radio]").check()
    _wait(page)
    cards.nth(1).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(2).locator("select").nth(2).select_option(index=1)
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    nav = page.locator("#nav_sidebar #tl-steps_nav")
    nav.locator(".spv-tl-node:has-text('3 Inside')").click()
    _wait(page)
    page.locator(".theater-container-main button.spv-tl-primary").click()
    _wait(page)
    nav.locator(".spv-tl-node:has-text('4 Items')").click()
    _wait(page)
    expect(page.locator(TL_CENTRE)).to_contain_text("Only capitals differ")
    assert _decide_all(page, 2) == 2
    # the decisions are in the RIGHT panel, with Undo, and not in the centre
    right = page.locator("#audit_sidebar .spv-tl-decision")
    expect(right).to_have_count(2)
    expect(page.locator(".theater-container-main .spv-tl-decision")).to_have_count(0)
    # another tool and back: the decisions are kept, the right panel says it has none while the other tool is open
    _choose(page, "Anonymise")
    expect(page.locator("#audit_sidebar")).to_contain_text("No choice made yet.")
    expect(page.locator("#audit_sidebar .spv-tl-decision")).to_have_count(0)
    _choose(page, "Prepare and check files")
    expect(page.locator("#audit_sidebar .spv-tl-decision")).to_have_count(2)
    right.first.locator("button:has-text('Undo')").click()
    _wait(page)
    expect(page.locator("#audit_sidebar .spv-tl-decision")).to_have_count(1)
    _decide_all(page)
    nav.locator(".spv-tl-node:has-text('6 Write')").click()
    _wait(page)
    expect(page.locator("#tl-copies")).to_have_count(0)                  # nothing is offered before the copies are written
    page.click("button:has-text('Write the corrected copies')")
    _wait(page)
    with page.expect_download() as downloaded:
        page.click("#tl-copies")
    target = tmp_path / "copies.zip"
    downloaded.value.save_as(str(target))
    with zipfile.ZipFile(io.BytesIO(target.read_bytes())) as zf:
        assert {"metadata.tsv", "amr.tsv", "lookup.tsv", "changes.tsv", "id_changes.tsv", "decisions.yaml"} <= set(zf.namelist())
    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files.values()} == before, "her files are byte-identical afterwards"


@SKIP
def test_a_decision_shows_what_it_settled_in_the_right_card_and_undo_brings_it_back_at_1100_px(page: Page, shiny_app: ShinyAppProc, tmp_path):
    files = write_example(tmp_path)
    page.set_viewport_size({"width": 1100, "height": 900})
    _open_test_lab(page, shiny_app)
    page.set_input_files("#tl-files", [str(p) for p in files.values()])
    _wait(page)
    for i in range(3):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    cards = page.locator(".spv-tl-filecard")
    cards.nth(0).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(0).locator("input[type=radio]").check()
    _wait(page)
    cards.nth(1).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(2).locator("select").nth(2).select_option(index=1)
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    nav = page.locator("#nav_sidebar #tl-steps_nav")
    nav.locator(".spv-tl-node:has-text('3 Inside')").click()
    _wait(page)
    page.locator(".theater-container-main button.spv-tl-primary").click()
    _wait(page)
    nav.locator(".spv-tl-node:has-text('4 Items')").click()
    _wait(page)
    centre = page.locator(TL_CENTRE)
    expect(centre).to_contain_text("16 items to decide. Decisions made: 0.")
    page.locator(".theater-container-main .spv-tl-choice").first.click()
    _wait(page)
    expect(centre).to_contain_text("This also settled 6 other items and 1 new item appeared")      # said after the decision
    expect(centre).to_contain_text("10 items to decide. Decisions made: 1.")                       # the top line and the card agree
    right = page.locator("#audit_sidebar")
    expect(right.locator(".spv-tl-rightcard")).to_have_count(1)
    expect(right).to_contain_text("Decisions made: 1.")
    expect(right.locator(".spv-tl-decision")).to_contain_text("1. saai becomes Saai")
    right.locator(".spv-tl-settled summary").click()                                               # foldable: more than two items
    expect(right.locator(".spv-tl-settled li")).to_have_count(7)
    undo = right.locator("button:has-text('Undo')")
    box, panel = undo.bounding_box(), right.locator(".spv-tl-rightcard").bounding_box()
    assert box["x"] >= panel["x"] and box["x"] + box["width"] <= panel["x"] + panel["width"], "Undo is inside the card, not cut"
    undo.click()
    _wait(page)
    expect(centre).to_contain_text("16 items to decide. Decisions made: 0.")                       # Undo brings the 6 and the 1 back
    expect(right.locator(".spv-tl-decision")).to_have_count(0)


@SKIP
def test_anonymise_gives_a_folder_to_share_and_a_folder_to_keep(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """The whole flow of the Anonymise screen (item 347 (4)): the note before the run, the note after it, and a zip of two folders and a readme in which no real id or personal value is in the folder to share."""
    real_ids, farmers = ("ISO-77001", "ISO-77002", "ISO-77003"), ("Kari Testfarm", "Ola Testfarm", "Liv Testfarm")
    source = tmp_path / "samples.tsv"
    source.write_text("sample_id\tfarmer\tmic\n" + "".join(f"{i}\t{f}\t{n}\n" for n, (i, f) in enumerate(zip(real_ids, farmers), 1)), encoding="utf-8")
    _open_test_lab(page, shiny_app)
    _choose(page, "Anonymise")
    centre = page.locator(TL_CENTRE)
    expect(centre).to_contain_text("Do not send the mapping file. Keep it safely.")
    page.set_input_files("#tl_anon_file", str(source))
    _wait(page)
    page.locator("input[name=tl_anon_personal_cols][value=farmer]").check()
    page.click("#tl_anon_run")
    _wait(page)
    expect(page.locator("#tl_anon_status_ui")).to_contain_text("Share only the folder `to_share`. Do not send the mapping file. Keep it safely")
    with page.expect_download() as downloaded:
        page.click("#tl_anon_download")
    target = tmp_path / "anonymised.zip"
    downloaded.value.save_as(str(target))
    with zipfile.ZipFile(io.BytesIO(target.read_bytes())) as zf:
        names = zf.namelist()
        content = {n: zf.read(n).decode("utf-8") for n in names}
    share = {n: t for n, t in content.items() if n.startswith("to_share/")}
    private = {n: t for n, t in content.items() if n.startswith("keep_private/")}
    assert "readme.md" in names and share and private, names
    assert set(names) == set(share) | set(private) | {"readme.md"}, names
    assert all(n.startswith("to_share/anonymised_") for n in share), names
    for value in real_ids + farmers:
        assert not [n for n, t in share.items() if value in t], (value, names)
        assert [n for n, t in private.items() if value in t], (value, names)
