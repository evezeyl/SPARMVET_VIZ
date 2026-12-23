"""The new TEST_LAB screen, slice TL9a ("Prepare and check files"), in a browser: the whole path as the user does it, over invented files.

She adds three files, takes the proposals, reads them, names the id columns, checks, accepts the fixes inside values, decides each item, sees that Write is off until every item is
decided, undoes one decision and sees the item open again, decides it again, writes and downloads the copies. Her three files are byte-identical afterwards. The screen is mounted alone
(`testlab_screen_app.py`); that it does not exist with `test_lab_enabled` off, and that it exists and opens with it on, is asserted for every shipped app features file in
`app/tests/test_every_app_features_starts.py`.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_testlab_screen_browser.py -q

# @deps
# consumes: app/tests/testlab_screen_app.py, app/tests/testlab_samples.py, app/testlab/screen.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 4, 16)
# @end_deps
"""
import csv
import hashlib
import io
import os
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.testlab import words
from app.tests.testlab_samples import write_example

FOLDER = Path(__file__).resolve().parents[2] / "tmpAI" / "browser_state" / "testlab_screen_browser"
os.environ["SPARMVET_TEST_TESTLAB_FOLDER"] = str(FOLDER)

screen_app = create_app_fixture(str(Path(__file__).parent / "testlab_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_timeout(300)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


def _sha(paths) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


@pytest.fixture(scope="module")
def tl_page(browser, screen_app, tmp_path_factory):
    import shutil
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    page = browser.new_page(accept_downloads=True)
    page.goto(screen_app.url)
    page.wait_for_selector("#tl-steps_nav .spv-tl-node")
    page.files = write_example(tmp_path_factory.mktemp("tlmine"))
    page.before = _sha(page.files.values())
    yield page
    page.close()


def _write_is_off(page: Page) -> None:
    """Step 6 can be opened, but it says what is still open (approved text 15) and its button is off."""
    page.click(".spv-tl-node:has-text('6 Write')")
    _wait(page)
    expect(page.locator(".spv-tl-centre")).to_contain_text("Nothing written yet: ")
    expect(page.locator("button:has-text('Write the corrected copies')")).to_be_disabled()


def test_the_whole_path_from_files_to_the_downloaded_copies(tl_page: Page, tmp_path):
    page = tl_page
    # 1 Files: nothing is read until each file has its encoding and separator
    expect(page.locator("#tl-steps_nav .spv-tl-node[disabled]")).to_have_count(4)        # steps 2, 3, 4 and 6 are off before the check
    page.set_input_files("#tl-files", [str(p) for p in page.files.values()])
    _wait(page)
    expect(page.locator(".spv-tl-filecard")).to_have_count(3)
    expect(page.locator(".spv-tl-filecard").nth(1)).to_contain_text("not saved as UTF-8")
    expect(page.locator("button:has-text('Read the files')")).to_be_disabled()
    # item 334/335: what was detected is told BEFORE the user chooses, in its own line, then why, then what the button proposes
    amr_card = page.locator(".spv-tl-filecard").nth(1)
    expect(amr_card.locator(".spv-tl-detected")).to_have_text(words.detected_line("windows-1252", ";"))
    expect(amr_card.locator(".spv-tl-why")).to_contain_text("semicolon")
    expect(amr_card.locator(".spv-tl-proposed")).to_contain_text("Use what was detected")
    for i in range(3):
        expect(page.locator(".spv-tl-filecard").nth(i).locator(".spv-tl-detected")).to_contain_text("This is a guess.")
    for i in range(3):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    cards = page.locator(".spv-tl-filecard")
    expect(cards.nth(1)).to_contain_text("amr.csv: 8 rows")
    expect(page.locator("button:has-text('Check the files')")).to_be_disabled()           # no id column named yet
    cards.nth(0).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(0).locator("input[type=radio]").check()
    _wait(page)
    cards.nth(1).locator("select").nth(2).select_option(label="sample_id")
    _wait(page)
    cards.nth(2).locator("select").nth(2).select_option(index=1)                          # "This table has no id column (for example a look-up table)."
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)

    # 2 Automatic: counts, each opens its list
    expect(page.locator(".spv-tl-centre")).to_contain_text("Cleaned automatically: 2 spaces at the ends of cells, 1 invisible marker at the start of the file, 1 empty line. Nothing else changed.")
    page.locator(".spv-tl-details summary:visible", has_text="spaces at the ends").click()
    expect(page.locator(".spv-tl-table:visible")).to_contain_text("S002")

    # 3 Inside values: kinds offered ticked
    page.click(".spv-tl-node:has-text('3 Inside')")
    _wait(page)
    expect(page.locator(".spv-tl-centre input[type=checkbox][checked], .spv-tl-centre input[type=checkbox]:checked")).to_have_count(2)
    page.locator(".spv-tl-centre .spv-tl-primary").click()
    _wait(page)

    # 4 Items: Write is off while any item is open
    page.click(".spv-tl-node:has-text('4 Items')")
    _wait(page)
    expect(page.locator(".spv-tl-centre")).to_contain_text("Only capitals differ")
    _write_is_off(page)
    page.click(".spv-tl-node:has-text('4 Items')")
    _wait(page)
    pressed = 0
    while page.locator(".spv-tl-centre .spv-tl-choice").count() and pressed < 30:
        page.locator(".spv-tl-centre .spv-tl-choice").first.click()
        _wait(page)
        pressed += 1
    assert 3 <= pressed < 30
    expect(page.locator(".spv-tl-node:has-text('6 Write (ready)')")).to_be_visible()
    # Undo (right panel) while she is at the Write step: the line says which step needs a choice and its button goes there (item 385); Write is off again
    page.click(".spv-tl-node:has-text('6 Write')")
    _wait(page)
    decisions = page.locator(".spv-tl-decision")
    count = decisions.count()
    assert count >= 3
    # an earlier decision: the line that says the later ones are being checked is on from the click itself, and off when the answer is there
    assert decisions.first.locator("button:has-text('Undo')").evaluate("b => { b.click(); return document.documentElement.classList.contains('spv-tl-checking-on'); }")
    _wait(page)
    expect(page.locator(".spv-tl-checking")).to_be_hidden()
    expect(page.locator(".spv-tl-decision")).to_have_count(count - 1)
    line = page.locator(".spv-tl-message")
    expect(line).to_contain_text(words.reopened(words.STEP_NAMES["items"]))
    expect(page.locator("button:has-text('Write the corrected copies')")).to_be_disabled()
    line.get_by_role("button", name=words.REOPENED_BUTTON).click()
    _wait(page)
    expect(page.locator(".spv-tl-chosen")).to_contain_text("4 Items")
    expect(page.locator(".spv-tl-message button")).to_have_count(0)          # she is on that step: nothing to point at
    assert page.locator(".spv-tl-centre .spv-tl-choice").count() > 0
    while page.locator(".spv-tl-centre .spv-tl-choice").count() and pressed < 60:
        page.locator(".spv-tl-centre .spv-tl-choice").first.click()
        _wait(page)
        pressed += 1

    # 6 Write: the copies, the two change tables, the record; her files are never changed
    page.click(".spv-tl-node:has-text('6 Write')")
    _wait(page)
    page.click("button:has-text('Write the corrected copies')")
    _wait(page)
    expect(page.locator("#tl-message_line, .spv-tl-message").first).to_contain_text("Written: amr.tsv, lookup.tsv and metadata.tsv, plus the record of what changed")
    with page.expect_download() as downloaded:
        page.click("#tl-copies")
    target = tmp_path / "copies.zip"
    downloaded.value.save_as(str(target))
    with zipfile.ZipFile(target) as zf:
        names = set(zf.namelist())
        assert {"metadata.tsv", "amr.tsv", "lookup.tsv", "changes.tsv", "id_changes.tsv", "decisions.yaml"} <= names
        meta = list(csv.reader(io.StringIO(zf.read("metadata.tsv").decode("utf-8")), delimiter="\t"))
        amr = list(csv.reader(io.StringIO(zf.read("amr.tsv").decode("utf-8")), delimiter="\t"))
    # what she decided, written here from the invented set, not read back from the screen: the first choice of each item
    assert meta == [["sample_id", "country", "year"], ["S001", "NO", "2021"], ["S002", "NO", "2021"], ["S003", "SE", "2022"], ["S004", "SE", "2022"], ["S005", "DK", "2022"],
                    ["S006", "DK", "2023"], ["S007", "NO", "2023"], ["S008", "NO", "2023"]]
    assert amr == [["sample_id", "drug", "mic", "city"], ["S001", "ampicillin", "0.5", "Troms\u00f8"], ["S002", "ampicillin", "1.5", "Oslo"], ["S003", "ampicillin", "2.0", "Oslo"],
                   ["S004", "tetracycline", "0.25", "\u00c5lesund"], ["S005", "tetracycline", "0.5", "Bergen"], ["S006", "tetracycline", "1.0", "Bergen"],
                   ["S007", "ampicillin", "0.5", "Troms\u00f8"], ["S008", "ampicillin", "1.0", "A B"]]
    assert _sha(page.files.values()) == page.before, "her files are byte-identical afterwards"


def test_the_explanation_is_at_the_top_of_the_central_panel_and_the_menu_uses_its_words(tl_page: Page):
    """Item 333: the centre says what the tool does, word for word, and the step names of the menu use the words of that text."""
    from app.testlab import words
    page = tl_page
    page.click(".spv-tl-node:has-text('1 Files')")
    _wait(page)
    intro = page.locator(".spv-tl-centre > .spv-tl-intro")
    expect(intro).to_be_visible()
    # the first child of the centre, above the step: it is the top
    assert page.evaluate("() => document.querySelector('.spv-tl-centre').firstElementChild.classList.contains('spv-tl-intro')")
    text = intro.inner_text()
    for part in (words.TOOL_TITLE, words.TOOL_INTRO, *words.TOOL_STEPS, words.TOOL_PROMISE):
        assert part in text
    assert "pilot" not in text.lower() and "pipeline" not in text.lower()
    assert "Add your files. Nothing is written until" not in page.locator(".spv-tl-screen").inner_text()
    # the menu step names use the words of the text for the same step
    assert "convert the format" in page.locator(".spv-tl-node:has-text('1 Files')").inner_text()
    assert "decide each problem" in page.locator(".spv-tl-node:has-text('4 Items')").inner_text()
    assert "Check that HOME accepts the copies" in page.locator(".spv-tl-nodenote:has-text(\"5 Check\")").inner_text()
