"""TEST_LAB, Anonymise and Dummy data in a real browser: a choice made for one file never acts on the next one.

The answer of the app that draws the controls of the new file is held back, so the page still shows the controls of the file uploaded before while the app already has the new
file; then Run is clicked at once. Nothing may be made. The next run uses what the screen shows for the new file, and nothing of the file before.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_testlab_drawn_for_browser.py -q

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/words.py
# @end_deps
"""
import io
import json
import os
import zipfile

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.testlab import words
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

pytestmark = pytest.mark.skipif(os.environ.get("SPARMVET_APP_FEATURES", "developer") not in ("developer", "qa"),
                                reason="Test Lab is only enabled for developer and qa app features")
WAIT = 120_000      # HOME opens its first recipe before the app answers

A = "id,name,age\nx1,Jane Doe,30\nx2,Ola Nordmann,40\n"
NEXT = {"same_columns": "id,name,age\ny1,Jane Doe,31\ny2,Ola Nordmann,41\n",
        "other_columns_too": "id,name,birth\ny1,Jane Doe,1990\ny2,Ola Nordmann,1980\n",
        "other_columns": "code,address,who\ny1,Road 1,Jane Doe\ny2,Road 2,Ola Nordmann\n"}


class _Held:
    """The messages of the app to the page. From the first one that holds a new value of `output` everything waits, in order, until `release`."""

    def __init__(self, page: Page):
        self.output, self.waiting, self.page = None, [], page
        page.route_web_socket("**/websocket/**", self._route)

    def _route(self, to_page):
        to_app = to_page.connect_to_server()

        def down(message):
            if self.output and (self.waiting or self._draws(message)):
                self.waiting.append((to_page, message))
            else:
                to_page.send(message)
        to_app.on_message(down)

    def _draws(self, message) -> bool:
        text = str(message)
        try:
            values = json.loads(text[text.index("{"):]).get("values") or {}
        except (ValueError, AttributeError):
            return False
        return self.output in values

    def wait_for_it(self):
        for _ in range(600):
            if self.waiting:
                return
            self.page.wait_for_timeout(100)
        raise AssertionError(f"no new value of {self.output} came")

    def release(self):
        self.output = None
        waiting, self.waiting = self.waiting, []
        for to_page, message in waiting:
            to_page.send(message)


def _idle(page: Page):
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=WAIT)


def _open(page: Page, app: ShinyAppProc, tool: str, box: str):
    page.goto(app.url)
    page.wait_for_selector("#sidebar_nav", timeout=WAIT)
    page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
    page.wait_for_selector("#tl-menu .accordion-button", timeout=WAIT)
    page.locator("#nav_sidebar").get_by_role("button", name=tool, exact=True).click()
    page.wait_for_selector(box, state="attached", timeout=WAIT)


def _file(tmp_path, folder: str, name: str, text: str) -> str:
    (tmp_path / folder).mkdir(exist_ok=True)
    (tmp_path / folder / name).write_text(text, encoding="utf-8")
    return str(tmp_path / folder / name)


def _download(page: Page, button: str) -> dict:
    with page.expect_download() as clicked:
        page.click(button)
    z = zipfile.ZipFile(io.BytesIO(open(clicked.value.path(), "rb").read()))
    return {n: z.read(n).decode() for n in z.namelist()}


def _personal(page: Page, column: str):
    return page.locator(f"input[name^=tl_anon_personal_cols][value={column}]")


def _anonymise_a_with_name_taken_out(page: Page, app: ShinyAppProc, tmp_path):
    _open(page, app, "Anonymise", "#tl_anon_file")
    page.set_input_files("#tl_anon_file", _file(tmp_path, "a", "a.csv", A))
    _personal(page, "name").check(timeout=WAIT)
    _idle(page)


@pytest.mark.parametrize("kind", sorted(NEXT))
def test_anonymise_clicked_while_the_controls_of_the_former_file_are_shown_makes_nothing(page: Page, shiny_app: ShinyAppProc, tmp_path, kind):
    held = _Held(page)
    _anonymise_a_with_name_taken_out(page, shiny_app, tmp_path)
    held.output = "tl_anon_columns_ui"
    page.set_input_files("#tl_anon_file", _file(tmp_path, kind, "b.csv", NEXT[kind]))
    held.wait_for_it()
    assert _personal(page, "name").is_checked()      # the page still shows the choice made for a.csv
    page.click("#tl_anon_run")
    page.wait_for_timeout(1500)
    held.release()
    status = page.locator("#tl_anon_status_ui")
    expect(status).to_have_text(words.CHOICES_NOT_SHOWN_ANON, timeout=WAIT)
    expect(page.locator("#tl_anon_download")).to_have_count(0)
    expect(page.locator("#tl_anon_download_ui")).to_contain_text(words.DOWNLOAD_CLOSED_FAILED)
    expect(page.locator("#tl_anon_preview_table")).not_to_contain_text("ANON_")
    _idle(page)
    header = NEXT[kind].splitlines()[0].split(",")
    boxes = page.locator("input[name^=tl_anon_personal_cols_]")
    expect(boxes).to_have_count(len(header), timeout=WAIT)
    assert boxes.evaluate_all("es => es.filter(e => e.checked).map(e => e.value)") == []      # nothing of a.csv is taken over
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_download")).to_be_visible(timeout=WAIT)
    _idle(page)
    files = _download(page, "#tl_anon_download")
    shared = files["to_share/anonymised_data.tsv"]
    assert shared.splitlines()[0].split("\t") == [f"anon_{header[0]}", *header[1:]] and "Jane Doe" in shared      # every column that was not ticked is there
    assert "Jane Doe" not in files[f"keep_private/mapping_{header[0]}.tsv"]


@pytest.mark.parametrize("folder", ["b", "a"], ids=["another file", "the same path, corrected on disk"])
def test_anonymise_takes_over_no_choice_of_the_former_upload(page: Page, shiny_app: ShinyAppProc, tmp_path, folder):
    """Without any delay: the same name and columns, the box ticked before is not ticked, and the run does what the screen shows."""
    _anonymise_a_with_name_taken_out(page, shiny_app, tmp_path)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_download")).to_be_visible(timeout=WAIT)
    old = _personal(page, "name").get_attribute("name")
    page.set_input_files("#tl_anon_file", _file(tmp_path, folder, "a.csv", NEXT["same_columns"]))
    expect(page.locator(f"input[name={old}]")).to_have_count(0, timeout=WAIT)
    expect(_personal(page, "name")).not_to_be_checked(timeout=WAIT)
    _idle(page)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_download")).to_be_visible(timeout=WAIT)
    _idle(page)
    files = _download(page, "#tl_anon_download")
    assert files["to_share/anonymised_data.tsv"].startswith("anon_id\tname\tage\n")
    assert "Jane Doe" not in files["keep_private/mapping_id.tsv"]
    _personal(page, "name").check()
    _idle(page)
    page.click("#tl_anon_run")
    expect(page.locator("#tl_anon_download")).to_be_visible(timeout=WAIT)
    _idle(page)
    assert "Jane Doe" not in _download(page, "#tl_anon_download")["to_share/anonymised_data.tsv"]


def _control(page: Page, kind: str, i: int):
    return page.locator(f"[id^=tl_dummy_{kind}_][id$=_{i}]")


def _dummy_a_with_choices(page: Page, app: ShinyAppProc, paths: list):
    _open(page, app, "Dummy data", "#tl_dummy_files")
    page.set_input_files("#tl_dummy_files", paths)
    _control(page, "id", 0).select_option(label="id", timeout=WAIT)
    _control(page, "lines", 0).fill("5")
    page.locator("select[id^=tl_dummy_inv_][id$=_0]").evaluate("e => e.selectize.setValue(['1'])")
    page.wait_for_timeout(600)      # the text box sends its value after a short wait
    _idle(page)


def _assert_default_output(files: dict, names: dict):
    for name, text in names.items():
        got = files[f"{name}_dummy.tsv"].splitlines()
        source = text.strip().splitlines()
        assert got[0] == source[0].replace(",", "\t") and len(got) == len(source)      # as many lines as the file has, not the 5 asked for another file
        assert "ID0001" not in files[f"{name}_dummy.tsv"] and "name_001" not in files[f"{name}_dummy.tsv"]      # no id column, nothing invented


@pytest.mark.parametrize("case", ["other_columns", "files_exchanged", "file_taken_away"])
def test_dummy_data_clicked_while_the_controls_of_the_former_files_are_shown_makes_nothing(page: Page, shiny_app: ShinyAppProc, tmp_path, case):
    held = _Held(page)
    a, c = _file(tmp_path, "a", "a.csv", A), _file(tmp_path, "c", "c.csv", NEXT["other_columns"])
    first, then, result = {"other_columns": ([a], [c], {"c": NEXT["other_columns"]}),
                           "files_exchanged": ([a, c], [c, a], {"c": NEXT["other_columns"], "a": A}),
                           "file_taken_away": ([a, c], [c], {"c": NEXT["other_columns"]})}[case]
    _dummy_a_with_choices(page, shiny_app, first)
    held.output = "tl_dummy_options_ui"
    page.set_input_files("#tl_dummy_files", then)
    held.wait_for_it()
    assert _control(page, "lines", 0).input_value() == "5"
    page.click("#tl_dummy_generate")
    page.wait_for_timeout(1500)
    held.release()
    expect(page.locator("#tl_dummy_status_ui")).to_have_text(words.CHOICES_NOT_SHOWN_DUMMY, timeout=WAIT)
    expect(page.locator("#tl_dummy_download")).to_have_count(0)
    expect(_control(page, "lines", 0)).to_have_value("", timeout=WAIT)
    _idle(page)
    page.click("#tl_dummy_generate")
    expect(page.locator("#tl_dummy_download")).to_be_visible(timeout=WAIT)
    _idle(page)
    files = _download(page, "#tl_dummy_download")
    _assert_default_output(files, result)
    assert sorted(files) == sorted([f"{n}_dummy.tsv" for n in result] + ["dummy_data.yaml"])
