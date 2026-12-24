"""The corrections after the review of the first TEST_LAB screen, in a browser: a real double press does not end the session, a value that is another sample's id asks first, a file name that
cannot exist is refused when the file is added, and a similar-spelling check that was not made is said where the items are and at Write.

The screen is mounted alone (`testlab_screen_app.py`). Every file is invented here.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_testlab_fix_browser.py -q

# @deps
# consumes: app/tests/testlab_screen_app.py, app/testlab/screen.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16.3)
# @end_deps
"""
import os
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

FOLDER = Path(__file__).resolve().parents[2] / "tmpAI" / "browser_state" / "testlab_fix_browser"
os.environ["SPARMVET_TEST_TESTLAB_FOLDER"] = str(FOLDER)

screen_app = create_app_fixture(str(Path(__file__).parent / "testlab_screen_app.py"), scope="module")

A = b"id\tv\nS001\t1\nT001\t2\nU001\t3\nS002\t4\n"
B = b"id\tw\ns001\t1\nt001\t2\nu001\t3\nS002\t4\n"


def _wait(page: Page) -> None:
    page.wait_for_timeout(300)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


def _alive(page: Page) -> None:
    assert page.locator("#shiny-disconnected-overlay").count() == 0, "the session ended"


def _upload(page: Page, tmp_path: Path, files: dict) -> None:
    paths = []
    for name, data in files.items():
        p = tmp_path / name
        p.write_bytes(data)
        paths.append(str(p))
    page.set_input_files("#tl-files", paths)
    _wait(page)


def _to_items(page: Page) -> None:
    n = page.locator(".spv-tl-filecard").count()
    for i in range(n):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    for i in range(n):
        page.locator(".spv-tl-filecard").nth(i).locator("select").nth(2).select_option(label="id")
        _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    page.click(".spv-tl-node:has-text('4 Items')")
    _wait(page)


@pytest.fixture()
def page(browser, screen_app):
    FOLDER.mkdir(parents=True, exist_ok=True)
    p = browser.new_page(accept_downloads=True)
    p.goto(screen_app.url)
    p.wait_for_selector("#tl-steps_nav .spv-tl-node")
    yield p
    p.close()


def test_a_name_that_cannot_exist_is_refused_when_the_file_is_added(page: Page, tmp_path):
    _upload(page, tmp_path, {"changes.tsv": A})
    expect(page.locator(".spv-tl-message")).to_contain_text("a name TEST_LAB uses for its record")
    expect(page.locator(".spv-tl-filecard")).to_have_count(0)
    _upload(page, tmp_path, {"a.tsv": A, "A.tsv": B})
    expect(page.locator(".spv-tl-message")).to_contain_text("under one name")
    expect(page.locator(".spv-tl-filecard")).to_have_count(1)


def test_several_files_given_at_once_each_become_their_own_table_and_a_bad_one_stops_none_of_the_others(page: Page, tmp_path):
    """The successor of the removed folder conversion (D-1187). A kind that is not read and a workbook that cannot be opened are said by name when the files are given, and the others are
    added. A text file that cannot be read is found by "Read the files", which reads all or nothing: it is named, and once it is removed the others are read."""
    import io

    from openpyxl import Workbook

    book = Workbook()
    book.active.title = "genes"
    book.active.append(["id", "gene"])
    book.active.append(["S001", "blaA"])
    good_book = io.BytesIO()
    book.save(good_book)
    _upload(page, tmp_path, {"a.tsv": A, "notes.md": b"# notes", "broken.xlsx": b"this is not a workbook", "b.tsv": B, "empty.tsv": b"", "plate.xlsx": good_book.getvalue()})
    _alive(page)
    message = page.locator(".spv-tl-message")
    expect(message).to_contain_text("notes.md is not a format TEST_LAB reads")
    expect(message).to_contain_text("broken.xlsx cannot be opened as an Excel workbook")
    cards = page.locator(".spv-tl-filecard")
    expect(cards.locator(".spv-tl-file")).to_have_text(["a.tsv", "b.tsv", "empty.tsv", "plate.xlsx"])
    for i in range(3):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    expect(message).to_contain_text("empty.tsv")
    expect(page.locator(".spv-tl-centre")).not_to_contain_text("a.tsv: 4 rows")            # all or nothing
    cards.filter(has_text="empty.tsv").locator("button:has-text('Remove')").click()
    _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    _alive(page)
    for text in ("a.tsv: 4 rows", "b.tsv: 4 rows", "plate.xlsx (genes): 1 row"):
        expect(page.locator(".spv-tl-centre")).to_contain_text(text)


def test_a_double_press_does_not_end_the_session_and_loses_nothing(page: Page, tmp_path):
    _upload(page, tmp_path, {"a.tsv": A, "b.tsv": B})
    _to_items(page)
    decisions = page.locator(".spv-tl-decision")
    # two presses of the very same button in one instant (no `detail`, as a script or an old page would send them): the second names an item that is decided already
    page.evaluate("() => { const b = document.querySelector('.spv-tl-centre .spv-tl-choice'); b.click(); b.click(); }")
    _wait(page)
    _alive(page)
    expect(decisions).to_have_count(1)
    # a real double click decides EXACTLY one item: the second click is not sent (it could land on the next item, which has the same buttons in the same place)
    page.locator(".spv-tl-centre .spv-tl-choice").first.dblclick()
    _wait(page)
    _alive(page)
    expect(decisions).to_have_count(2)
    # a real double Undo takes back exactly one decision
    decisions.first.locator("button:has-text('Undo')").dblclick()
    _wait(page)
    _alive(page)
    expect(decisions).to_have_count(1)
    # the keyboard still decides (Enter on a focused button has no `detail`)
    page.locator(".spv-tl-centre .spv-tl-choice").first.focus()
    page.keyboard.press("Enter")
    _wait(page)
    expect(decisions).to_have_count(2)


def test_a_double_click_on_a_value_that_is_another_id_asks_and_does_not_decide(page: Page, tmp_path):
    _upload(page, tmp_path, {"a.tsv": A, "b.tsv": B})
    _to_items(page)
    decisions = page.locator(".spv-tl-decision")
    typed_button = page.locator(".spv-tl-choice:has-text('Use the typed value for all')")
    page.locator(".spv-tl-typed").fill("S002")
    typed_button.dblclick()                                                 # S002 is in both files
    _wait(page)
    _alive(page)
    question = page.locator(".spv-tl-ask[role=alertdialog]")
    expect(question).to_contain_text("already an id in a.tsv and b.tsv")
    expect(question.locator("button")).to_have_text(["Make them one sample", "Go back"])
    expect(decisions).to_have_count(0)                                      # the item is still OPEN, the question is still on the screen
    expect(typed_button).to_be_visible()
    # the button that was pressed only closes the question, however often
    typed_button.click()
    _wait(page)
    expect(page.locator(".spv-tl-ask[role=alertdialog]")).to_have_count(0)
    expect(decisions).to_have_count(0)
    # ask again; "Go back" leaves everything as it was and the typed text is back in the box
    typed_button.click()
    _wait(page)
    page.locator("button:has-text('Go back')").click()
    _wait(page)
    expect(page.locator(".spv-tl-ask[role=alertdialog]")).to_have_count(0)
    expect(decisions).to_have_count(0)
    expect(page.locator(".spv-tl-typed")).to_have_value("S002")
    # ask again; "Make them one sample" decides, once, even when it is double clicked, and does not touch the next item
    typed_button.click()
    _wait(page)
    page.locator("button:has-text('Make them one sample')").dblclick()
    _wait(page)
    _alive(page)
    expect(decisions).to_have_count(1)
    expect(page.locator(".spv-tl-ask[role=alertdialog]")).to_have_count(0)
    expect(page.locator(".spv-tl-centre .spv-tl-choice").first).to_be_visible()


def test_a_check_that_cannot_be_made_stops_the_tool_and_write_is_off(page: Page, tmp_path):
    """Item 339: too many ids that do not match to compare their spellings. The tool says so, once, plainly, and nothing can be written."""
    a = "id\tv\n" + "".join(f"A{n:05d}\t1\n" for n in range(1500))
    b = "id\tw\n" + "".join(f"B{n:05d}\t1\n" for n in range(1500))
    _upload(page, tmp_path, {"a.tsv": a.encode(), "b.tsv": b.encode()})
    _to_items(page)
    expect(page.locator(".spv-tl-centre")).to_contain_text("Stopped: the spellings of the ids cannot be compared")
    expect(page.locator(".spv-tl-centre")).to_contain_text("a.tsv: 1500 ids")
    expect(page.locator("#tl-summary_line")).to_contain_text("Stopped")
    page.click(".spv-tl-node:has-text('6 Write')")
    _wait(page)
    expect(page.locator(".spv-tl-centre")).to_contain_text("Stopped")
    expect(page.locator("button:has-text('Write the corrected copies')")).to_be_disabled()


def _read_and_name_ids(page: Page) -> None:
    n = page.locator(".spv-tl-filecard").count()
    for i in range(n):
        page.locator("button:has-text('Use what was detected')").nth(i).click()
        _wait(page)
    page.click("button:has-text('Read the files')")
    _wait(page)
    for i in range(n):
        page.locator(".spv-tl-filecard").nth(i).locator("select").nth(2).select_option(label="id")
        _wait(page)


def test_a_shared_ending_that_cannot_be_removed_is_said_and_has_no_button(page: Page, tmp_path):
    files = "id\tv\n" + "".join(f"S{i:03d}.fasta\tx\n" for i in range(1, 7)) + "S001\tx\n"
    _upload(page, tmp_path, {"files.tsv": files.encode(), "meta.tsv": ("id\tw\n" + "".join(f"S{i:03d}\ty\n" for i in range(1, 7))).encode()})
    _read_and_name_ids(page)
    centre = page.locator(".spv-tl-centre")
    expect(centre).to_contain_text("It is not proposed, because S001.fasta and S001 would both become S001")
    expect(page.locator("button:has-text('Remove it from these ids')")).to_have_count(0)
    _alive(page)


def test_unticking_a_fix_that_touches_the_removed_ending_asks_on_the_inside_step_first(page: Page, tmp_path):
    soft = "\u00ad"
    files = "id\tv\n" + "".join(f"S{i:03d}.fasta\tx\n" for i in range(1, 7)) + f"A1.fas{soft}ta\tx\n"
    meta = "id\tw\n" + "".join(f"S{i:03d}\ty\n" for i in range(1, 7)) + "A1\ty\n"
    _upload(page, tmp_path, {"files.tsv": files.encode(), "meta.tsv": meta.encode()})
    _read_and_name_ids(page)
    page.click("button:has-text('Remove it from these ids')")
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    page.click(".spv-tl-node:has-text('3 Inside values')")
    _wait(page)
    box = page.locator(".spv-tl-centre [data-key]:visible").first
    box.uncheck()
    page.click("button:has-text('Accept the ticked fixes')")
    _wait(page)
    question = page.locator(".spv-tl-ask[role=alertdialog]:visible")
    expect(question).to_contain_text("no longer reaches 1 row")
    expect(question.locator("button")).to_have_text(["Make the choice", "Go back"])
    expect(box).not_to_be_checked()                                   # her tick is kept while the question is open
    page.click("button:has-text('Make the choice')")
    _wait(page)
    expect(page.locator(".spv-tl-ask[role=alertdialog]")).to_have_count(0)
    expect(page.locator(".spv-tl-message")).to_contain_text("no longer reaches 1 row")
    _alive(page)


def _set_slider(page: Page, value: str, event: str) -> None:
    page.locator("#tl-similar_range").evaluate("(el, a) => { el.value = a[0]; el.dispatchEvent(new Event(a[1], {bubbles: true})); }", [value, event])
    _wait(page)


def test_the_slider_sends_its_value_only_on_release_and_keeps_the_decisions(page: Page, tmp_path):
    """Items 413 and 414: it starts at 0.70; dragging sends nothing; the release checks the set once; decisions stay."""
    meta = b"id\tv\nALPHA-abcde\t1\nzz\t2\n"
    data = b"id\tw\nALPHA-abjjj\t1\nQLPHAX-abcde\t2\nzz\t3\n"
    _upload(page, tmp_path, {"meta.tsv": meta, "data.tsv": data})
    slider, shown, message = page.locator("#tl-similar_range"), page.locator(".spv-tl-similar output"), page.locator(".spv-tl-message")
    expect(slider).to_have_value("0.7")
    expect(shown).to_have_text("0.70")
    expect(page.locator(".spv-tl-similar")).to_contain_text("A lower value gives more suggestions")
    _to_items(page)
    missing = page.locator(".spv-tl-missing")
    expect(missing).to_contain_text("Information only")
    expect(missing.locator("summary")).to_have_text(["data.tsv lacks 1 id of the other files", "meta.tsv lacks 2 ids of the other files"])
    page.click("button:has-text('Use QLPHAX-abcde for')")
    _wait(page)
    page.click("button:has-text('Leave it as it is')")
    _wait(page)
    _set_slider(page, "0.75", "input")                                        # being dragged: the number moves, nothing is sent
    expect(shown).to_have_text("0.75")
    expect(message).not_to_contain_text("suggested from")
    _set_slider(page, "0.75", "change")                                       # released
    expect(message).to_contain_text("suggested from 0.75")
    expect(message).to_contain_text("1 decision about something not asked at this value stays")
    expect(page.locator(".spv-tl-centre, .spv-tl-right").first).to_be_visible()
    expect(slider).to_have_value("0.75")
    _set_slider(page, "0.65", "change")
    expect(message).to_contain_text("suggested from 0.65")
    expect(slider).to_have_value("0.65")
    _alive(page)


def test_the_tick_for_typing_errors_in_the_numbers_is_on_and_unticking_it_checks_the_set_again(page: Page, tmp_path):
    """Items 515 and 517: the guess is offered and the limits are said once; without the tick the pair is left out and the line says the check is off."""
    _upload(page, tmp_path, {"meta.tsv": b"id\tv\nS001\t1\nzz\t2\n", "data.tsv": b"id\tw\nS011\t1\nzz\t3\n"})
    box = page.get_by_role("checkbox", name="Suggest a likely typing error in the numbers")
    expect(box).to_be_checked()
    expect(page.locator(".spv-tl-similar")).to_contain_text("checking the ids stays your task")
    _to_items(page)
    expect(page.locator("button:has-text('Use S001 for')")).to_be_visible()
    box.uncheck()
    _wait(page)
    expect(page.locator(".spv-tl-message")).to_contain_text("The check for a typing error in the numbers is now off: 0 new, 1 no longer suggested.")
    expect(page.locator("button:has-text('Use S001 for')")).to_have_count(0)
    expect(page.locator("body")).to_contain_text("The check for a typing error in the numbers is off: 2 ids without a match differ only in the numbers")
    expect(box).not_to_be_checked()
    _alive(page)


def test_a_match_says_why_the_shares_are_listed_and_a_repeat_takes_an_optional_reason(page: Page, tmp_path):
    meta = b"id\tv\nVET101\t1\nzz\t2\nzz\t3\n"
    data = b"id\tw\n101\t1\nzz\t2\n"
    _upload(page, tmp_path, {"meta.tsv": meta, "data.tsv": data})
    _read_and_name_ids(page)
    page.locator(".spv-tl-filecard:has-text('meta.tsv') input[type=radio]").check()
    _wait(page)
    page.click("button:has-text('Check the files')")
    _wait(page)
    page.click(".spv-tl-node:has-text('4 Items')")
    _wait(page)
    centre = page.locator(".spv-tl-centre")
    expect(page.locator(".spv-tl-share")).to_have_text(["1 of 2 ids of data.tsv are in meta.tsv.", "1 of 2 ids of meta.tsv are in data.tsv."])
    reason = page.locator(".spv-tl-reason")
    expect(reason).to_be_visible()                                   # the repeated id comes first
    reason.fill("two visits")
    page.click("button:has-text('Keep both')")
    _wait(page)
    expect(centre).to_contain_text("101 with VET in front")
    expect(reason).to_have_count(0)
    page.click("button:has-text('Not the same')")
    _wait(page)
    page.click(".spv-tl-node:has-text('6 Write')")
    _wait(page)
    page.click("button:has-text('Write the corrected copies')")
    _wait(page)
    with page.expect_download() as got:
        page.locator("a:has-text('Download the')").first.click()
    with zipfile.ZipFile(got.value.path()) as zf:
        assert "Your reason: two visits" in zf.read("report.txt").decode("utf-8")
    _alive(page)


def test_the_first_lines_follow_the_encoding_that_is_chosen_and_a_file_without_rows_is_said(page: Page, tmp_path):
    """Item 520: the lines as read, open beside the choice; another encoding draws them again, and the warning comes and goes with it."""
    _upload(page, tmp_path, {"meta.tsv": "id\tsted\n1\tTromsøy\n".encode("cp1252")})      # an even number of bytes: UTF-16 reads it
    card = page.locator(".spv-tl-filecard")
    preview = card.locator("details", has_text="First 5 lines of meta.tsv")
    expect(preview).to_have_attribute("open", "open")
    expect(preview).to_contain_text("proposed, not chosen yet")
    expect(preview).to_contain_text("Tromsø")
    encoding = card.locator("select[data-f=enc]")
    card.locator("select[data-f=sep]").select_option(label="Tab")
    _wait(page)
    encoding.select_option("utf-16")
    _wait(page)
    expect(card.locator("table.spv-tl-first")).not_to_contain_text("Tromsø")
    expect(card).to_contain_text("the encoding or the separator may be wrong")
    encoding.select_option("windows-1252")
    _wait(page)
    expect(preview).to_contain_text("read as Windows-1252")
    expect(preview).to_contain_text("Tromsø")
    expect(card).not_to_contain_text("may be wrong")
    _alive(page)
