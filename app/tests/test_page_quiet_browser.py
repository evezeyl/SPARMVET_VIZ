"""The wait of the browser tests (page_quiet.py): it does not return before the page shows the answer.

What it protects: a red test means a fault, and a green test looked at the right page. Each case is one way the answer is late.
The answer to the example-data question (example_data_page.answer) uses this wait and is tested here too.
"""
from __future__ import annotations

import importlib.util
import time
from pathlib import Path

import pytest
from playwright.sync_api import Page, TimeoutError
from shiny.run import run_shiny_app

from app.tests import example_data_page, page_quiet
from app.tests.page_quiet import wait_quiet

APP = """from shiny import App, reactive, render, ui

app_ui = ui.page_fluid(ui.input_action_button("go", "Go"), ui.input_text("word", "Word"), ui.output_text("count"), ui.output_text("said"))


def server(input, output, session):
    @render.text
    def count():
        return f"clicks {input.go()}"

    @render.text
    def said():
        return f"said {input.word()}"


app = App(app_ui, server)
"""

ANSWERS_THE_EXAMPLE_DATA_QUESTION = True      # the tests of `answer` click the question themselves (conftest.py clicks "Continue" on every other page)

# The question about the example data of HOME, by its ids. "Continue" works for 2.5 s before the question goes (the app opens the recipe in that time); "Replace it" is taken and changes nothing.
QUESTION_APP = """import time

from shiny import App, reactive, render, ui

app_ui = ui.page_fluid(ui.output_ui("notice"))


def server(input, output, session):
    @render.ui
    def notice():
        if "answer" in input and input.answer() == "continue":
            time.sleep(2.5)
            return None
        click = "Shiny.setInputValue('answer', '%s', {priority: 'event'})"
        return ui.div(ui.tags.button("Continue", id="example_data_continue", onclick=click % "continue"),
                      ui.tags.button("Replace it", id="example_data_replace", onclick=click % "replace"), id="home_example_data_notice")


app = App(app_ui, server)
"""

# The page of a server that answers late: every message of the page leaves DELAY ms after the app's code sent it.
HOLD_THE_ANSWER = """(delay) => {
  const socket = Shiny.shinyapp.$socket;
  const send = socket.send.bind(socket);
  socket.send = data => setTimeout(() => send(data), delay);
}"""

LATE_PAGE = """<div id="out">before</div><button id="go">Go</button>
<script>
document.getElementById('go').onclick = () => {
  const root = document.documentElement, out = document.getElementById('out');
  setTimeout(() => root.classList.add('shiny-busy'), 40);
  setTimeout(() => { out.textContent = 'after'; root.classList.remove('shiny-busy'); }, 1500);
};
</script>"""


@pytest.fixture(scope="module")
def late_app(tmp_path_factory):
    path = tmp_path_factory.mktemp("page_quiet") / "app.py"
    path.write_text(APP)
    proc = run_shiny_app(path, wait_for_start=True)
    try:
        yield proc.url
    finally:
        proc.close()


@pytest.fixture(scope="module")
def question_app(tmp_path_factory):
    path = tmp_path_factory.mktemp("question") / "app.py"
    path.write_text(QUESTION_APP)
    proc = run_shiny_app(path, wait_for_start=True)
    try:
        yield proc.url
    finally:
        proc.close()


def test_the_answer_to_the_example_data_question_waits_for_the_app_and_not_for_a_time(page: Page, question_app: str, monkeypatch):
    """An opening longer than the time given to the question is not a fault (seen 2026-12-30: 53 to 72 s on a loaded computer, the wait gave up at 60 s)."""
    monkeypatch.setattr(example_data_page, "GONE_MS", 500)
    page.goto(question_app)
    page.wait_for_selector(example_data_page.QUESTION)
    example_data_page.answer(page, "continue", timeout=1_000)
    assert page.locator(example_data_page.QUESTION).count() == 0


@pytest.mark.parametrize("fault", ["the click does not reach the app", "the app takes the click and the question stays"])
def test_an_answer_that_does_nothing_fails_soon(page: Page, question_app: str, monkeypatch, fault):
    monkeypatch.setattr(example_data_page, "GONE_MS", 500)
    page.goto(question_app)
    page.wait_for_selector(example_data_page.QUESTION)
    which = "replace"
    if fault == "the click does not reach the app":
        which = "continue"
        page.evaluate("s => document.querySelector(s).removeAttribute('onclick')", example_data_page.CONTINUE)
    started = time.monotonic()
    with pytest.raises(AssertionError, match="the question is still there"):
        example_data_page.answer(page, which)
    assert time.monotonic() - started < 20, "a click that does nothing must not cost the whole time limit"


def test_a_busy_mark_that_comes_late_is_waited_for(page: Page):
    page.set_content(LATE_PAGE)
    page.locator("#go").click()
    wait_quiet(page)
    assert page.locator("#out").inner_text() == "after"


def test_an_output_still_marked_as_being_worked_out_is_waited_for(page: Page):
    page.set_content('<div id="out" class="recalculating">before</div>')
    page.evaluate("() => setTimeout(() => { const o = document.getElementById('out'); o.textContent = 'after'; o.className = ''; }, 1500)")
    wait_quiet(page)
    assert page.locator("#out").inner_text() == "after"


def test_an_answer_that_is_slow_to_come_is_waited_for(page: Page, late_app: str):
    page.goto(late_app)
    page.wait_for_function("() => document.querySelector('#count').textContent === 'clicks 0'")
    page.evaluate(HOLD_THE_ANSWER, 700)          # longer than the quiet time: only the count of the messages can tell
    wait_quiet(page)
    page.locator("#go").click()
    wait_quiet(page)
    assert page.locator("#count").inner_text() == "clicks 1"


def test_a_text_that_was_typed_is_waited_for(page: Page, late_app: str):
    page.goto(late_app)
    page.wait_for_function("() => document.querySelector('#said').textContent.trim() === 'said'")
    wait_quiet(page)
    page.locator("#word").press_sequentially("Jane")
    wait_quiet(page)
    assert page.locator("#said").inner_text() == "said Jane"


def test_every_message_of_the_page_is_answered_and_a_quiet_page_costs_little(page: Page, late_app: str):
    page.goto(late_app)
    wait_quiet(page)
    for n in (1, 2, 3):
        page.locator("#go").click()
        wait_quiet(page)
        assert page.locator("#count").inner_text() == f"clicks {n}"
    assert page.evaluate("() => [window.__spvQuiet.pending, window.__spvQuiet.unanswered]") == [0, 0]
    started = time.monotonic()
    wait_quiet(page)
    assert time.monotonic() - started < page_quiet.QUIET_MS / 1000 + 0.5


def test_a_time_limit_that_is_too_short_for_the_app_is_raised(page: Page):
    page.set_content("<div>x</div>")
    page.evaluate("() => { document.documentElement.classList.add('shiny-busy'); setTimeout(() => document.documentElement.classList.remove('shiny-busy'), 1500); }")
    wait_quiet(page, 200)


def test_a_page_that_stays_busy_says_what_kept_it(page: Page, monkeypatch):
    monkeypatch.setattr(page_quiet, "MIN_TIMEOUT_MS", 0)
    page.set_content('<div id="out" class="recalculating">x</div>')
    with pytest.raises(TimeoutError, match=r"'worked_out_again': \['out'\]"):
        wait_quiet(page, 500)


def test_a_lost_connection_is_said_at_once(page: Page):
    page.set_content('<div id="shiny-disconnected-overlay">x</div>')
    page.evaluate("() => document.documentElement.classList.add('shiny-busy')")
    with pytest.raises(AssertionError, match="lost its connection"):
        wait_quiet(page, 5_000)


def test_the_release_scripts_wait_with_this_wait(page: Page):
    """A smoke test of a release must not read the page before the app has answered: the scripts load this wait, and none of them asks only for "not busy"."""
    scripts = Path(__file__).resolve().parents[2] / "assets" / "scripts"
    spec = importlib.util.spec_from_file_location("smoke_portable_for_the_wait", scripts / "smoke_portable_release.py")
    smoke = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(smoke)
    page.set_content("<div>x</div>")
    page.evaluate("""() => {      // the busy mark comes late, as after a click on the app's page
      setTimeout(() => document.documentElement.classList.add('shiny-busy'), 40);
      setTimeout(() => { document.documentElement.classList.remove('shiny-busy'); window.answered = true; }, 600); }""")
    smoke.wait_quiet(page, 10_000)
    assert page.evaluate("window.answered === true"), "the wait returned before the answer"
    assert [p.name for p in sorted(scripts.glob("*.py")) if "shiny-busy" in p.read_text(encoding="utf-8")] == []
