"""Each choice of "Prepare and check files" is read from what is WRITTEN (D-1799, D-1801): encoding, separator, the sheets of an Excel file, Remove a file, Do not remove it (a shared
ending), Undo of a fix and of a decision, Change the files, Save my choices so far. The screen's own controls are used; the downloaded zip and record are read, never the screen alone.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_testlab_choices_written_browser.py -q

# @deps
# consumes: app/tests/testlab_screen_app.py, app/testlab/screen.py
# @end_deps
"""
import io
import os
import zipfile
from pathlib import Path

import openpyxl
import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.testlab import words

FOLDER = Path(__file__).resolve().parents[2] / "tmpAI" / "browser_state" / "testlab_choices_written"
os.environ["SPARMVET_TEST_TESTLAB_FOLDER"] = str(FOLDER)

screen_app = create_app_fixture(str(Path(__file__).parent / "testlab_screen_app.py"), scope="module")

NBSP = "\u00a0"


def _wait(page: Page) -> None:
    page.wait_for_timeout(300)
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=30000)
    page.wait_for_timeout(300)


def _click(page: Page, text: str, scope: str = "body") -> None:
    page.locator(f"{scope} button:has-text('{text}'):visible").first.click()
    _wait(page)


def _go(page: Page, step: str) -> None:
    page.click(f".spv-tl-node:has-text('{step}')")
    _wait(page)


def _upload(page: Page, folder: Path, files: dict) -> None:
    paths = []
    for name, data in files.items():
        (folder / name).write_bytes(data)
        paths.append(str(folder / name))
    page.set_input_files("#tl-files", paths)
    _wait(page)


def _download(page: Page, button: str) -> bytes:
    with page.expect_download(timeout=60_000) as info:
        page.click(button)
    return Path(info.value.path()).read_bytes()


def _written(page: Page) -> dict:
    """Write the copies and return {name: text} of the downloaded zip."""
    _go(page, "6 Write")
    _click(page, "Write the corrected copies")
    with zipfile.ZipFile(io.BytesIO(_download(page, "#tl-copies"))) as zf:
        return {n: zf.read(n).decode("utf-8") for n in zf.namelist()}


def _record(page: Page) -> str:
    return _download(page, "#tl-record").decode("utf-8")


def _name_ids(page: Page, column: str) -> None:
    for select in page.locator(".spv-tl-filecard label.spv-tl-lab:has-text('%s') select" % words.ID_COLUMN).all():
        select.select_option(label=column)
        _wait(page)


@pytest.fixture()
def page(browser, screen_app):
    FOLDER.mkdir(parents=True, exist_ok=True)
    p = browser.new_page(accept_downloads=True)
    p.goto(screen_app.url)
    p.wait_for_selector("#tl-steps_nav .spv-tl-node")
    yield p
    p.close()


def test_encoding_separator_sheets_and_a_removed_file_decide_what_is_written(page: Page, tmp_path):
    book = openpyxl.Workbook()
    book.active.title = "keep"
    book.create_sheet("leave")
    for sheet in book.worksheets:
        sheet.append(["id", "v"])
        sheet.append(["S1", "1"])
    buffer = io.BytesIO()
    book.save(buffer)
    _upload(page, tmp_path, {"city.csv": "id;town, region, code\nS1;Troms\u00f8, N, 1\n".encode("cp1252"), "book.xlsx": buffer.getvalue(), "gone.tsv": b"id\tv\nS1\t9\n"})

    _click(page, words.REMOVE, ".spv-tl-filecard:has-text('gone.tsv')")
    expect(page.locator(".spv-tl-filecard")).to_have_count(2)
    card = page.locator(".spv-tl-filecard:has-text('city.csv')")
    card.locator("select[data-f=enc]").select_option("latin-1")          # not the proposal (Windows-1252)
    _wait(page)
    expect(card.locator("select[data-f=sep]")).to_have_value("")
    assert "comma" in card.inner_text().lower(), "the app proposes the comma"
    card.locator("select[data-f=sep]").select_option(";")
    _wait(page)
    page.locator("input[data-sheet=leave]").uncheck()
    _wait(page)
    _click(page, "Read the files")
    _name_ids(page, "id")
    _click(page, "Check the files")
    files = _written(page)

    assert "gone.tsv" not in files and "book_leave.tsv" not in files and "book_keep.tsv" in files
    assert files["city.tsv"].splitlines() == ["id\ttown, region, code", "S1\tTroms\u00f8, N, 1"], "two columns by the chosen semicolon, not four by the proposed comma"
    record = files["decisions.yaml"]
    assert "latin-1" in record and "windows-1252" not in record and "gone.tsv" not in record


def test_a_dropped_ending_an_undone_fix_an_undo_change_files_and_saved_choices_decide_what_is_written(page: Page, tmp_path):
    ids = [f"S{i}.fasta" for i in range(1, 7)]
    data = "id\tv\n" + "".join(f"{i}\t1\n" for i in ids) + f"T001\ta{NBSP}b\n"
    meta = "id\tw\n" + "".join(f"S{i}\t2\n" for i in range(1, 7)) + "t001\t3\n"      # the metadata lacks the ending, so its removal is proposed
    _upload(page, tmp_path, {"data.tsv": data.encode("utf-8"), "meta.tsv": meta.encode("utf-8")})
    for name in ("data.tsv", "meta.tsv"):
        _click(page, "Use what was detected", f".spv-tl-filecard:has-text('{name}')")
    _click(page, "Read the files")
    _name_ids(page, "id")
    _click(page, words.AFFIX_TAKE)
    _click(page, words.AFFIX_DROP)                          # this button is drawn only while the ending is taken; taken back, the ids keep their ending
    _click(page, "Check the files")
    first = _record(page)
    assert "open:\n  items: 7\n" in first, "the ending was kept: the six ids with it (and T001) match nothing in the metadata"

    _go(page, "3 Inside")
    _click(page, "Accept the ticked fixes", ".spv-tl-centre")
    assert 'state: "accepted"' in _record(page)
    _click(page, words.UNDO, ".spv-tl-centre .spv-tl-kind")          # the fix is taken back
    taken_back = _record(page)
    assert 'state: "pending"' in taken_back and 'state: "accepted"' not in taken_back

    _go(page, "4 Items")
    page.locator(".spv-tl-centre .spv-tl-choice").first.click()
    _wait(page)
    decided = _record(page)
    page.locator(".spv-tl-decision button:has-text('%s'):visible" % words.UNDO).last.click()
    _wait(page)
    undone = _record(page)
    assert decided.count('action: "decide"') == 1 and undone != decided and 'action: "undo' in undone.split('action: "decide"')[1]

    _go(page, "4 Items")
    page.locator(".spv-tl-centre .spv-tl-choice").first.click()
    _wait(page)
    _go(page, "1 Files")
    _click(page, words.CHANGE_FILES)
    _click(page, words.DROP_YES)
    _click(page, "Check the files")
    assert 'action: "decide"' not in _record(page), "Change the files drops the decisions"

    _go(page, "3 Inside")
    page.locator(".spv-tl-centre [data-key]:visible").first.uncheck()        # the character stays as written
    _click(page, "Accept the ticked fixes", ".spv-tl-centre")
    _go(page, "4 Items")
    for _ in range(20):
        keep = page.locator(".spv-tl-centre button:has-text('Keep'):visible")
        if not keep.count():
            break
        keep.first.click()
        _wait(page)
    files = _written(page)
    written_ids = [line.split("\t")[0] for line in files["data.tsv"].splitlines()[1:]]
    assert written_ids[:6] == ids, "the ending was not removed"
    assert f"a{NBSP}b" in files["data.tsv"], "the unticked fix left the character"
