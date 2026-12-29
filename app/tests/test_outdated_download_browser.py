"""Dummy data and Anonymise close a download that no longer matches the settings (item 469), in a real browser.

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/outdated.py, app/tests/test_new_upload_browser.py (helpers)
# @end_deps
"""
import re

from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.testlab import words
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_new_upload_browser import _gives_no_file, _open_tool, _pick, _write
from app.tests.test_shiny_smoke import _wait_shiny


def _closed(page: Page, button: str, status: str, url: str) -> None:
    expect(page.get_by_text(words.CHANGED_RUN_AGAIN)).to_have_count(1)
    expect(page.locator(button)).to_have_count(0)
    expect(page.locator(status)).to_have_text("")
    _gives_no_file(page, url)      # a slow click on the former link


def _run(page: Page, run: str, button: str) -> str:
    page.click(run)
    expect(page.locator(button)).to_be_visible(timeout=60_000)
    expect(page.get_by_text(words.CHANGED_RUN_AGAIN)).to_have_count(0)
    _wait_shiny(page)
    expect(page.locator(button)).to_have_attribute("href", re.compile("/download/"))      # the address is set after the button appears
    url = page.locator(button).evaluate("e => e.href")
    assert page.request.get(url).body().startswith(b"PK"), url
    return url


def _type(page: Page, box: str, value: str) -> None:
    page.fill(box, value)
    page.locator(box).blur()
    page.wait_for_timeout(600)
    _wait_shiny(page)


def _away_and_back(page: Page, tool: str, box: str) -> None:
    """Another tool of the menu and back: it changes only what is shown."""
    menu = page.locator("#nav_sidebar")
    menu.get_by_role("button", name="Prepare and check files", exact=True).click()
    _wait_shiny(page)
    menu.get_by_role("button", name=tool, exact=True).click()
    page.wait_for_selector(box, state="attached", timeout=60_000)
    page.wait_for_timeout(600)
    _wait_shiny(page)


def test_dummy_data_closes_the_download_after_a_change_until_the_next_run(page: Page, shiny_app: ShinyAppProc, tmp_path):
    button, status, run = "#tl_dummy_download", "#tl_dummy_status_ui", "#tl_dummy_generate"
    _open_tool(page, shiny_app, "Dummy data", "#tl_dummy_files")
    _pick(page, "#tl_dummy_files", _write(tmp_path / "a", "data.tsv", "sample\tv\nS1\t1\nS2\t2\n"))
    expect(page.locator("#tl_dummy_options_ui")).to_contain_text("data.tsv", timeout=60_000)
    url = _run(page, run, button)

    page.locator("#tl_dummy_options_ui summary", has_text="belong together").click()      # a fold changes only the view
    _away_and_back(page, "Dummy data", "#tl_dummy_files")
    expect(page.locator(button)).to_be_visible()

    seed = page.input_value("#tl_dummy_seed")
    _type(page, "#tl_dummy_seed", seed + "1")
    _closed(page, button, status, url)
    _type(page, "#tl_dummy_seed", seed)      # put back: it stays closed until the next run
    _closed(page, button, status, url)
    url = _run(page, run, button)

    page.check("#tl_dummy_keep_map")
    _wait_shiny(page)
    _closed(page, button, status, url)
    url = _run(page, run, button)

    _type(page, "[id^=tl_dummy_lines_][id$=_0]", "5")      # a control of one file
    _closed(page, button, status, url)


def test_anonymise_closes_the_download_and_the_preview_after_a_change(page: Page, shiny_app: ShinyAppProc, tmp_path):
    button, status, run, preview = "#tl_anon_download", "#tl_anon_status_ui", "#tl_anon_run", "#tl_anon_preview_table"
    _open_tool(page, shiny_app, "Anonymise", "#tl_anon_file")
    _pick(page, "#tl_anon_file", _write(tmp_path / "a", "data.tsv", "sample\tname\nS1\tx\nS2\ty\n"))
    expect(page.locator("select[id^=tl_anon_id_column_]")).to_be_attached(timeout=60_000)
    url = _run(page, run, button)

    page.locator(f"{preview} th").first.click()      # sorting the preview changes only the view
    _away_and_back(page, "Anonymise", "#tl_anon_file")
    expect(page.locator(button)).to_be_visible()

    page.check("input[name^=tl_anon_personal_cols_][value='name']")
    _wait_shiny(page)
    _closed(page, button, status, url)
    expect(page.locator(preview)).not_to_contain_text("ANON")
    page.uncheck("input[name^=tl_anon_personal_cols_][value='name']")
    _wait_shiny(page)
    _closed(page, button, status, url)
    url = _run(page, run, button)

    _type(page, "#tl_anon_prefix", "SUBJ")
    _closed(page, button, status, url)
