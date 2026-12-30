"""An echo for NO session YET (after a switch of the recipe) confirms nothing, but an echo for NO session AT ALL does (D-0270, D-0288, D-0050), in the browser.

Found 2026-12-12 (task EXPORT-RACE-FLAKE): in every recipe switch the server's session key is empty for 200 to 300 ms (the new
recipe has no session until its data is registered). The server announced that empty key and echoed it; the page took the empty
key as the session it was told, the echo matched the screen (new recipe selector, old fields) and the button opened. A press in
that window exported the plots of the NEW recipe with the Export fields of the OLD session (a mixed bundle:
`app/tests/test_shiny_export_race.py::test_ten_switches...` failed about one run in three).

The other half (fix 2, same day): the page tells the two cases apart by what it has seen. The empty key is held back only after the
recipe selector was switched to a recipe (the session of that recipe is announced a moment later). Where no recipe was switched to (a
hidden selector with no usable recipe, the empty choice, the page at load) there is never a switch pending: the empty key is the
answer, the button opens and a press reaches the server, which refuses it with its message. A button that stayed grey there made the
press do nothing (D-0270, D-0050). (A first attempt, a flag "session_expected" sent by the server, failed: with a hidden selector
the deployment's default recipe is still named after it was broken on disk, so the server could not tell.)

This file runs the real `export_ready.js` against a stub of Shiny and jQuery, so that the order of the messages is fixed by the
test and not by the speed of the machine. The real app is tested in `test_shiny_export_race.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_ready_empty_key.py -v
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page

SCRIPT = Path(__file__).resolve().parents[1] / "src" / "www" / "export_ready.js"

_PAGE = """
<div id="export_ready_panel" data-ready-fields='["export_preset","data_analysis_recipe_id"]'
     data-recipe-field="data_analysis_recipe_id" data-remember-fields='["export_preset"]' data-text-waiting="Getting ready" data-text-lost="lost" data-timeout-ms="600000">
  <a id="export_bundle_download" href="#">Export</a>
</div>
<select id="export_preset"><option value="web">web</option><option value="publication">publication</option></select>
<select id="data_analysis_recipe_id"><option value="Q">Q</option><option value="P">P</option></select>
"""

# jQuery and Shiny reduced to what the script uses: the input binding of a field, the events on the document, the custom message
# handlers (kept here so that the test can call them) and the inputs the page sends (kept to read the number of the last ping).
_STUB = """
window.__handlers = {}; window.__events = {}; window.__sent = [];
const binding = {getValue: (el) => el.value, receiveMessage: (el, m) => { el.value = m.value; }};
window.jQuery = (x) => ({
    data: (k) => (k === 'shiny-input-binding' && x && x.tagName === 'SELECT' ? binding : undefined),
    on: (name, fn) => { window.__events[name] = fn; },
    off: () => {},
});
window.Shiny = {
    addCustomMessageHandler: (name, fn) => { window.__handlers[name] = fn; },
    setInputValue: (name, value) => { window.__sent.push([name, value]); },
    notifications: {show: (m) => { window.__sent.push(['notice', m.html]); }, remove: () => {}},
};
"""


def _grey(page: Page) -> bool:
    return page.evaluate("() => document.getElementById('export_bundle_download').classList.contains('export-not-ready')")


def _echo(page: Page, key: str, preset: str, recipe: str | None = None) -> None:
    """The server's answer to the last ping: the key it shows and the values it holds (no recipe field when `recipe` is None)."""
    page.evaluate(
        """({key, preset, recipe}) => {
            const pings = window.__sent.filter((s) => s[0] === 'export_client_ping').map((s) => s[1]);
            const values = {export_preset: preset};
            if (recipe !== null) values.data_analysis_recipe_id = recipe;
            window.__handlers.export_ready_echo({ping: pings[pings.length - 1], key: key, values: values});
        }""",
        {"key": key, "preset": preset, "recipe": recipe},
    )


@pytest.fixture()
def page(browser):
    """A window of its own for each test, instead of the one page per module of `conftest.py`. `set_content` keeps the window, so the timers of the script an earlier
    test loaded ran on and wrote into the next test's page (a screen reader line "open again" before the next test had locked anything)."""
    own = browser.new_page()
    yield own
    own.close()


def load_script(page: Page, html: str, stub: str = _STUB) -> Page:
    """The panel, the stub and the real script, in a window where no script of an earlier load is still running."""
    assert page.evaluate("() => window.__handlers === undefined"), "this window has run the script before: use the `page` fixture of this file"
    page.set_content(html)
    page.evaluate(stub)
    page.add_script_tag(path=str(SCRIPT))
    page.wait_for_function("() => window.__handlers.export_session !== undefined")
    return page


@pytest.fixture()
def ready_page(page: Page) -> Page:
    return load_script(page, _PAGE)


def _on_session_q(page: Page) -> None:
    """The page shows session Q, confirmed by the server: the button is ready."""
    page.evaluate("() => window.__handlers.export_session({key: 'kQ', values: {export_preset: 'web'}})")
    assert _grey(page), "the button must be grey from the moment the page takes a session key"
    _echo(page, "kQ", "web", "Q")
    assert not _grey(page), "the server confirmed session Q with the values on the screen: the button must be ready"


def _switch_to_p(page: Page) -> None:
    page.evaluate("""() => { const s = document.getElementById('data_analysis_recipe_id'); s.value = 'P';
        s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    assert _grey(page), "the button must be grey from the switch"


def test_an_echo_for_no_session_does_not_open_the_button_but_the_echo_of_the_real_session_does(ready_page: Page):
    page = ready_page
    _on_session_q(page)
    _switch_to_p(page)
    # the server has the new recipe in the selector and no session for it yet: it tells the page an empty key and echoes it
    page.evaluate("() => window.__handlers.export_session({key: ''})")
    _echo(page, "", "web", "P")
    assert _grey(page), "an echo for no session opened the button: a press now would export P with the fields of session Q"
    # the session of P is registered: the server tells the page its key with its fields; the echo of that opens the button
    page.evaluate("() => window.__handlers.export_session({key: 'kP', values: {export_preset: 'publication'}})")
    assert _grey(page)
    assert page.locator("#export_preset").input_value() == "publication"
    _echo(page, "kP", "publication", "P")
    assert not _grey(page), "the real session was confirmed with the values on the screen: the button must open"


def test_an_old_echo_of_the_previous_session_does_not_open_the_button_after_the_switch(ready_page: Page):
    """The other half: an echo of session Q (key kQ) that arrives after the page took the empty key is not the page's session."""
    page = ready_page
    _on_session_q(page)
    _switch_to_p(page)
    page.evaluate("() => window.__handlers.export_session({key: ''})")
    _echo(page, "kQ", "web", "P")
    assert _grey(page), "an echo with the key of the session the page left opened the button"


_PAGE_NO_SELECTOR = _PAGE.replace('data-ready-fields=\'["export_preset","data_analysis_recipe_id"]\'', 'data-ready-fields=\'["export_preset"]\'').replace(
    'data-recipe-field="data_analysis_recipe_id" ', "").replace(
    '<select id="data_analysis_recipe_id"><option value="Q">Q</option><option value="P">P</option></select>', "")


def test_with_no_recipe_selector_and_no_session_the_echo_opens_the_button_so_that_a_press_reaches_the_server(page: Page):
    """A hidden selector with no usable recipe (the gate-gap case): no switch ever happens and no session is ever announced."""
    load_script(page, _PAGE_NO_SELECTOR)
    assert page.locator("#data_analysis_recipe_id").count() == 0
    page.evaluate("() => window.__handlers.export_session({key: ''})")
    assert _grey(page), "the page waits for the server's word from the moment it is told a session"
    _echo(page, "", "web")
    assert not _grey(page), "no switch is pending and the server shows no session: the button must open"
    blocked = page.evaluate("""() => { const ev = new MouseEvent('click', {bubbles: true, cancelable: true});
        document.getElementById('export_bundle_download').dispatchEvent(ev); return ev.defaultPrevented; }""")
    assert not blocked, "a press on the open button must reach the server (the click is not blocked)"


def test_an_empty_choice_of_the_selector_is_not_a_switch_so_the_empty_key_opens_the_button(ready_page: Page):
    page = ready_page
    page.evaluate("""() => { const s = document.getElementById('data_analysis_recipe_id'); s.innerHTML = '<option value="">choose</option>';
        s.value = ''; s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    assert _grey(page)
    page.evaluate("() => window.__handlers.export_session({key: ''})")
    _echo(page, "", "web", "")
    assert not _grey(page), "choosing no recipe is not a switch to a recipe: no session is coming"


def test_a_switch_to_a_recipe_that_never_gets_a_session_opens_the_button_by_the_fallback_so_that_a_press_reaches_the_server(page: Page):
    """The recipe has no data yet or cannot be used: no key ever comes. The fallback (not busy for the wait) opens the button with its notice."""
    load_script(page, _PAGE.replace('data-timeout-ms="600000"', 'data-timeout-ms="300"'))
    _on_session_q(page)
    _switch_to_p(page)
    page.evaluate("() => window.__handlers.export_session({key: ''})")
    _echo(page, "", "web", "P")
    assert _grey(page)
    page.wait_for_function("() => !document.getElementById('export_bundle_download').classList.contains('export-not-ready')", timeout=5000)


# A choice made BETWEEN the switch of the selector and the announcement of the new session (EXPORT-CHOICE-LEFT-SESSION-1, found 2026-12-19): the page still holds the key of the session it left, for as
# long as the opening of the recipe takes. The choice was reported under that key and silently changed what the app remembers for the session the user had LEFT.
def _choose_preset(page: Page, value: str) -> None:
    page.evaluate("""(v) => { const s = document.getElementById('export_preset'); s.value = v;
        s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true})); }""", value)


def _reports(page: Page) -> list:
    """(key, value) of each choice the page reported to be remembered."""
    return page.evaluate("() => window.__sent.filter((s) => s[0] === 'export_field_change').map((s) => [s[1].key, s[1].value])")


def _notices(page: Page) -> int:
    return page.evaluate("() => window.__sent.filter((s) => s[0] === 'notice').length")


def _session(page: Page, key: str, recipe: str, preset: str | None = None) -> None:
    page.evaluate("(m) => window.__handlers.export_session(m)", {"key": key, "recipe": recipe, **({"values": {"export_preset": preset}} if preset else {})})


@pytest.fixture()
def on_q(ready_page: Page) -> Page:
    """The page shows session Q (preset web), confirmed, and says which recipe the session belongs to."""
    _session(ready_page, "kQ", "Q", "web")
    _echo(ready_page, "kQ", "web", "Q")
    assert not _grey(ready_page)
    return ready_page


def test_a_choice_made_before_the_new_session_is_announced_is_not_remembered_for_the_session_left(on_q: Page):
    page = on_q
    _switch_to_p(page)
    _choose_preset(page, "publication")
    assert _reports(page) == [], "the choice was reported for a session while the selector shows another recipe"
    _session(page, "", "P")
    _session(page, "kP", "P", "web")
    _echo(page, "kP", "web", "P")
    assert not _grey(page)
    assert _reports(page) == [] and page.locator("#export_preset").input_value() == "web"
    assert _notices(page) == 1, "the page put P's own value over the user's choice: the user is told (D-0050)"
    _choose_preset(page, "publication")
    assert _reports(page) == [["kP", "publication"]], "a choice made on the announced session is remembered for it"
    _echo(page, "kP", "publication", "P")
    assert _notices(page) == 1, "the notice is shown once"


def test_a_choice_made_while_the_new_session_is_still_empty_is_held_too_and_kept_when_the_session_has_the_same_value(on_q: Page):
    page = on_q
    _switch_to_p(page)
    _session(page, "", "P")
    _choose_preset(page, "publication")
    assert _reports(page) == []
    _session(page, "kP", "P", "publication")
    _echo(page, "kP", "publication", "P")
    assert _notices(page) == 0, "nothing was lost: the session shows the value the user chose"


def test_back_on_the_recipe_before_the_server_saw_the_switch_the_choice_on_the_screen_is_the_one_remembered(on_q: Page):
    """Q, then P, a choice, and Q again inside one round trip: the server never left Q and sends no values, so the choice stays on the screen; it must also be what the app remembers for Q."""
    page = on_q
    _switch_to_p(page)
    _choose_preset(page, "publication")
    page.evaluate("""() => { const s = document.getElementById('data_analysis_recipe_id'); s.value = 'Q'; s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    _echo(page, "kQ", "publication", "Q")
    assert not _grey(page)
    assert _reports(page) == [["kQ", "publication"]] and _notices(page) == 0


def test_a_late_announcement_of_the_recipe_left_does_not_take_the_choice(on_q: Page):
    """Q, P, Q, P quickly: the announcement of Q arrives when the selector already shows P; a choice made then is not Q's."""
    page = on_q
    _switch_to_p(page)
    _session(page, "kQ", "Q", "web")
    _choose_preset(page, "publication")
    assert _reports(page) == []


def test_the_change_event_of_a_field_that_only_loses_focus_after_the_switch_is_not_a_choice(on_q: Page):
    """A number box typed in on Q fires "change" when it loses focus, and the cover of the opening takes the focus away: the old value of Q is neither remembered for a session nor told as lost."""
    page = on_q
    page.evaluate("""() => { const s = document.getElementById('export_preset'); s.value = 'publication'; s.dispatchEvent(new Event('input', {bubbles: true})); }""")
    _echo(page, "kQ", "publication", "Q")
    assert _reports(page) == [["kQ", "publication"]]
    _switch_to_p(page)
    _session(page, "", "P")
    page.evaluate("() => document.getElementById('export_preset').dispatchEvent(new Event('change', {bubbles: true}))")
    _session(page, "kP", "P", "web")
    _echo(page, "kP", "web", "P")
    assert not _grey(page)
    assert _reports(page) == [["kQ", "publication"]] and _notices(page) == 0


def test_a_choice_changed_back_to_the_value_the_page_knew_is_the_last_choice_and_is_not_overwritten_unseen(on_q: Page):
    """Q has web. After the switch the user picks publication, then web again (the value the page already knew). The last choice is web: the old publication must not stay held,
    and when the session of P puts its own value over web, the user is told (D-0050)."""
    page = on_q
    _switch_to_p(page)
    _choose_preset(page, "publication")
    _choose_preset(page, "web")
    _session(page, "kP", "P", "publication")
    _echo(page, "kP", "publication", "P")
    assert not _grey(page)
    assert _reports(page) == [], "the choice the user replaced (publication) was reported for P as if it were the last one"
    assert _notices(page) == 1, "P's own value replaced the user's last choice (web) and the user was not told"


def test_a_choice_changed_back_to_the_known_value_is_remembered_when_the_session_has_that_value(on_q: Page):
    page = on_q
    _switch_to_p(page)
    _choose_preset(page, "publication")
    _choose_preset(page, "web")
    _session(page, "kP", "P", "web")
    _echo(page, "kP", "web", "P")
    assert _reports(page) == [["kP", "web"]] and _notices(page) == 0


def test_a_choice_made_on_the_empty_choice_of_the_selector_belongs_to_no_session(on_q: Page):
    """The selector is switched to the empty choice and the server has not said yet that no session is shown: the page still holds the key of the recipe left, and
    the choice must not be remembered for it. The server names the recipe the key belongs to, so it stays held after the message too."""
    page = on_q
    page.evaluate("""() => { const s = document.getElementById('data_analysis_recipe_id'); s.innerHTML = '<option value="">choose</option>' + s.innerHTML;
        s.value = ''; s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    _choose_preset(page, "publication")
    assert _reports(page) == [], "a choice made with no recipe chosen was remembered for the session of the recipe left"
    _session(page, "kQ", "Q")
    _choose_preset(page, "web")
    assert _reports(page) == [], "the server still shows the session of Q while the selector is empty: that session is not of the choice on the screen"
    page.evaluate("() => window.__handlers.export_session({key: 'kQ'})")      # a server that names no recipe: the empty choice still has no session
    _choose_preset(page, "publication")
    assert _reports(page) == [], "with no recipe named by the server the empty choice took the key of the recipe left"


def test_the_values_the_server_put_in_the_panel_are_known_so_a_blur_of_an_unchanged_field_after_the_switch_is_not_a_choice(on_q: Page):
    """Nothing was typed on Q: the value web is only what the server put there (applyValues). After the switch a "change" of that field (focus lost) is not a choice."""
    page = on_q
    _switch_to_p(page)
    _session(page, "", "P")      # the page forgets what it saw of each field at every announcement; what it knows is the map of values
    page.evaluate("() => document.getElementById('export_preset').dispatchEvent(new Event('change', {bubbles: true}))")
    _session(page, "kP", "P", "publication")
    _echo(page, "kP", "publication", "P")
    assert _reports(page) == [] and _notices(page) == 0, "an old value the user never chose was held and then told as lost"


def test_a_notice_of_changed_texts_is_told_back_greys_the_button_and_the_second_click_of_a_double_click_is_stopped(ready_page: Page):
    """Item 649: a press counts as the second one only after the notice was shown on the page."""
    page = ready_page
    _on_session_q(page)
    page.evaluate("() => window.__handlers.export_texts_notice({n: 3})")
    assert ["export_notice_seen", 3] in page.evaluate("() => window.__sent")
    assert _grey(page), "the button must be grey until the server holds the number of the notice"
    _echo(page, "kQ", "web", "Q")
    assert not _grey(page)
    click = """(detail) => { const ev = new MouseEvent('click', {bubbles: true, cancelable: true, detail: detail});
        document.getElementById('export_bundle_download').dispatchEvent(ev); return ev.defaultPrevented; }"""
    assert page.evaluate(click, 2), "the second click of a double click went through"
    assert not page.evaluate(click, 1), "a single click must reach the server"
