"""While the session is changing the Export fields cannot be edited, and a typed value that is replaced is told by name (D-0050, D-1799).

Two ways a session changes: (a) the recipe selector is switched; (b) the recipe stays and an action gives another session (Restore, import, Continue, new data,
delete), which the server announces at its start with the message "export_session_changing".

The first part runs the real `export_ready.js` against a stub of Shiny and jQuery, so that the test fixes the order of the messages. The second part runs the app.

# @deps
# consumes: app/src/www/export_ready.js, app/handlers/export_handlers.py (EXPORT_FIELD_NAMES, EXPORT_READY_TEXTS); the list of the inputs: test_export_session_change_list.py
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_export_ready_session_change.py -v
"""
import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.handlers.export_handlers import EXPORT_FIELD_NAMES, EXPORT_READY_TEXTS
from app.tests.browser_view import open_export_panel, open_left_panel
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.example_data_page import auto_continue
from app.tests.test_export_ready_empty_key import _STUB
from app.tests.test_shiny_export_fields_per_session import _LATE_SESSION, B, BTN
from app.tests.test_shiny_smoke import _choose_recipe, _open_app

APP = Path(__file__).resolve().parents[1]
SCRIPT = APP / "src" / "www" / "export_ready.js"
FIELDS = ["export_user_name", "export_preset", "export_plot_width"]

_PAGE = f"""
<div id="export_ready_panel" data-ready-fields='{json.dumps(FIELDS + ["data_analysis_recipe_id"])}' data-recipe-field="data_analysis_recipe_id"
     data-remember-fields='["export_preset","export_plot_width"]' data-text-waiting="Getting ready" data-text-lost="lost"
     data-text-replaced="{EXPORT_READY_TEXTS["replaced"]}" data-field-names='{json.dumps(EXPORT_FIELD_NAMES)}' data-timeout-ms="700"
     data-text-fields-wait="{EXPORT_READY_TEXTS["fields_wait"]}" data-text-fields-open="{EXPORT_READY_TEXTS["fields_open"]}">
  <a id="export_bundle_download" href="#">Export</a>
</div>
<input id="export_user_name" type="text"><select id="export_preset"><option value="web">web</option><option value="publication">publication</option></select>
<input id="export_plot_width" type="text" value="8">
<select id="data_analysis_recipe_id"><option value="Q">Q</option><option value="P">P</option></select>
"""


def _session(page: Page, key: str, **values) -> None:
    page.evaluate("(m) => window.__handlers.export_session(m)", {"key": key, "recipe": "Q", **({"values": values} if values else {})})


def _echo(page: Page, key: str) -> None:
    page.evaluate("""(key) => {
        const pings = window.__sent.filter((s) => s[0] === 'export_client_ping').map((s) => s[1]);
        const values = {};
        ['export_user_name', 'export_preset', 'export_plot_width', 'data_analysis_recipe_id'].forEach((id) => {
            const el = document.getElementById(id); if (el) values[id] = el.value; });
        window.__handlers.export_ready_echo({ping: pings[pings.length - 1], key: key, values: values});
    }""", key)


def _changing(page: Page) -> None:
    page.evaluate("() => window.__handlers.export_session_changing({})")


def _type(page: Page, field: str, value: str) -> None:
    """The events of a user's typing, also into a disabled field (the order in which a value got in before the lock is what the test fixes)."""
    page.evaluate("""([id, v]) => { const e = document.getElementById(id); e.value = v;
        e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); }""", [field, value])


def _locked(page: Page) -> list:
    return page.evaluate("(ids) => ids.filter((i) => document.getElementById(i).disabled)", FIELDS)


def _reports(page: Page) -> list:
    return page.evaluate("() => window.__sent.filter((s) => s[0] === 'export_field_change').map((s) => [s[1].key, s[1].field])")


def _notices(page: Page) -> list:
    return page.evaluate("() => window.__sent.filter((s) => s[0] === 'notice').map((s) => s[1])")


@pytest.fixture()
def on_q(page: Page) -> Page:
    page.set_content(_PAGE)
    page.evaluate(_STUB.replace("x.tagName === 'SELECT'", "x.tagName !== 'A'").replace(
        # an empty number box has no value, as Shiny's own binding says it
        "getValue: (el) => el.value", "getValue: (el) => el.id === 'export_plot_width' && el.value === '' ? null : el.value").replace(
        "addCustomMessageHandler: (name, fn) => { window.__handlers[name] = fn; }",
        # as Shiny itself does: a handler that does not take one argument is refused
        "addCustomMessageHandler: (name, fn) => { if (fn.length !== 1) throw new Error('handler must take one argument'); window.__handlers[name] = fn; }"))
    page.add_script_tag(path=str(SCRIPT))
    page.wait_for_function("() => window.__handlers.export_session !== undefined")
    _session(page, "kQ", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(page, "kQ")
    assert _locked(page) == []
    return page


def test_from_the_announcement_the_fields_are_locked_and_nothing_is_stored_for_the_session_left(on_q: Page):
    _changing(on_q)
    assert _locked(on_q) == FIELDS
    assert not on_q.evaluate("() => document.getElementById('data_analysis_recipe_id').disabled"), "the recipe selector is how the user goes on"
    _type(on_q, "export_preset", "publication")
    assert _reports(on_q) == [], "a value was stored for the session that is being left"
    _session(on_q, "kN", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(on_q, "kN")
    assert _locked(on_q) == [] and _reports(on_q) == []
    assert _notices(on_q) == [EXPORT_READY_TEXTS["replaced"].format(fields="Quality")]


def test_the_notice_names_every_replaced_field_the_label_included(on_q: Page):
    _changing(on_q)
    _type(on_q, "export_user_name", "mylabel")
    _type(on_q, "export_plot_width", "11")
    _session(on_q, "kN", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(on_q, "kN")
    assert _notices(on_q) == [EXPORT_READY_TEXTS["replaced"].format(fields="Bundle label / name, Plot width")]


def test_a_value_typed_when_the_session_stays_is_kept_and_the_fields_open(on_q: Page):
    """A refused or failed action: no new session comes, the echo that answers the page opens the fields."""
    _changing(on_q)
    _type(on_q, "export_preset", "publication")
    _echo(on_q, "kQ")
    assert _locked(on_q) == []
    assert _reports(on_q) == [["kQ", "export_preset"]] and _notices(on_q) == []


def test_a_server_that_never_answers_does_not_leave_the_fields_locked(on_q: Page):
    _changing(on_q)
    on_q.wait_for_function("() => !document.getElementById('export_preset').disabled", timeout=10_000)


def test_the_panel_left_before_the_session_arrives_is_told(on_q: Page):
    _changing(on_q)
    _type(on_q, "export_user_name", "mylabel")
    on_q.evaluate("() => { document.getElementById('export_ready_panel').remove(); ['export_user_name','export_preset','export_plot_width'].forEach((i) => document.getElementById(i).remove()); }")
    _session(on_q, "kN")
    assert _notices(on_q) == [EXPORT_READY_TEXTS["replaced"].format(fields="Bundle label / name")]


def test_an_ordinary_change_of_a_field_locks_nothing(on_q: Page):
    _type(on_q, "export_preset", "publication")
    assert _locked(on_q) == []


def test_a_switch_of_the_recipe_locks_the_fields_until_the_new_session_is_confirmed(on_q: Page):
    on_q.evaluate("""() => { const s = document.getElementById('data_analysis_recipe_id'); s.value = 'P'; s.dispatchEvent(new Event('change', {bubbles: true})); }""")
    assert _locked(on_q) == FIELDS
    on_q.evaluate("() => window.__handlers.export_session({key: '', recipe: 'P'})")
    _echo(on_q, "")
    assert _locked(on_q) == FIELDS, "no session yet: still locked"
    on_q.evaluate("() => window.__handlers.export_session({key: 'kP', recipe: 'P'})")
    _echo(on_q, "kP")
    assert _locked(on_q) == []


def test_a_field_with_the_focus_whose_value_is_stored_is_not_named_as_lost(on_q: Page):
    on_q.locator("#export_plot_width").fill("11")
    _echo(on_q, "kQ")
    assert _reports(on_q) == [["kQ", "export_plot_width"]]
    _changing(on_q)
    _session(on_q, "kN", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(on_q, "kN")
    assert _notices(on_q) == [], "the value is stored for the session left: it was not lost"


def test_a_label_with_the_focus_that_the_new_session_replaces_is_named(on_q: Page):
    on_q.locator("#export_user_name").fill("mylabel")      # never stored (D-0296)
    _echo(on_q, "kQ")
    _changing(on_q)
    _session(on_q, "kN", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(on_q, "kN")
    assert _notices(on_q) == [EXPORT_READY_TEXTS["replaced"].format(fields="Bundle label / name")]


def test_an_emptied_number_box_is_not_named(on_q: Page):
    on_q.locator("#export_plot_width").fill("")
    _echo(on_q, "kQ")
    _changing(on_q)
    _session(on_q, "kN", export_user_name="", export_preset="web", export_plot_width="8")
    _echo(on_q, "kN")
    assert _notices(on_q) == []


def _focused(page: Page) -> list:
    return page.evaluate("() => { const a = document.activeElement; return a === document.body ? [] : [a.id, a.selectionStart, a.selectionEnd]; }")


def _lock_the_focused_label(page: Page) -> None:
    page.locator("#export_user_name").fill("abcdef")
    page.evaluate("() => document.getElementById('export_user_name').setSelectionRange(2, 4)")
    _echo(page, "kQ")
    _changing(page)
    page.wait_for_function("() => document.activeElement === document.body")


def test_a_locked_field_gets_its_focus_and_cursor_back(on_q: Page):
    _lock_the_focused_label(on_q)
    _echo(on_q, "kQ")
    assert _focused(on_q) == ["export_user_name", 2, 4]


@pytest.mark.parametrize("goes_on", ["press", "focus"])
def test_the_focus_is_not_taken_from_a_user_who_has_gone_on(on_q: Page, goes_on):
    _lock_the_focused_label(on_q)
    if goes_on == "press":
        on_q.mouse.click(600, 600)      # on nothing: the focus stays on the page itself
    else:
        on_q.evaluate("() => { const s = document.getElementById('data_analysis_recipe_id'); s.focus(); s.blur(); }")
    _echo(on_q, "kQ")
    assert _focused(on_q) == []


def test_a_screen_reader_is_told_when_the_fields_wait_and_when_they_are_open(on_q: Page):
    status = on_q.locator("#export_lock_status")
    expect(status).to_have_attribute("role", "status")
    expect(status).to_have_text("")
    _changing(on_q)
    expect(status).to_have_text(EXPORT_READY_TEXTS["fields_wait"])
    _echo(on_q, "kQ")
    expect(status).to_have_text(EXPORT_READY_TEXTS["fields_open"])


# ── the app ──────────────────────────────────────────────────────────────────
_RECORD_LOCKS = """() => {
    window.__locks = [];
    new MutationObserver(() => { const w = document.getElementById('export_plot_width'); if (!w) return;
        if (window.__locks[window.__locks.length - 1] !== w.disabled) window.__locks.push(w.disabled); })
        .observe(document, {subtree: true, childList: true, attributes: true, attributeFilter: ['disabled']});
}"""


@pytest.fixture(scope="module")
def app_page(browser, shiny_app: ShinyAppProc):
    page = browser.new_page()
    auto_continue(page)
    _open_app(page, shiny_app.url)
    _choose_recipe(page, "1_test_data_ST22_dummy")
    open_export_panel(page)
    expect(page.locator(BTN)).not_to_have_class(re.compile("export-not-ready"), timeout=90_000)
    yield page
    page.close()


def _locked_then_open(page: Page) -> None:
    page.wait_for_function("() => window.__locks.includes(true) && document.getElementById('export_plot_width').disabled === false", timeout=60_000)


def test_a_failed_import_locks_the_fields_and_opens_them_again(app_page: Page, tmp_path):
    bad = tmp_path / "not_a_session.zip"
    bad.write_bytes(b"this is no zip")
    app_page.locator("#export_plot_width").fill("11")
    expect(app_page.locator(BTN)).not_to_have_class(re.compile("export-not-ready"), timeout=30_000)
    open_left_panel(app_page, "Session")
    app_page.evaluate(_RECORD_LOCKS)
    app_page.locator("#session_import_upload").set_input_files(str(bad))
    _locked_then_open(app_page)
    expect(app_page.locator("#export_plot_width")).to_have_value("11")


def test_a_refused_restore_locks_the_fields_and_opens_them_again(app_page: Page):
    app_page.evaluate(_RECORD_LOCKS)
    app_page.evaluate("() => window.Shiny.setInputValue('session_list_choice', {action: 'continue', recipe: '1_test_data_ST22_dummy', session: 'no_such_session', at: Date.now()}, {priority: 'event'})")
    _locked_then_open(app_page)


def test_after_a_switch_of_the_recipe_the_fields_are_locked_until_its_session_is_on_the_page(browser, shiny_app: ShinyAppProc):
    page = browser.new_page()
    try:
        auto_continue(page)
        _open_app(page, shiny_app.url)
        open_export_panel(page)      # open before the switch, as in use: a panel is drawn only after the message of its session has arrived
        expect(page.locator(BTN)).not_to_have_class(re.compile("export-not-ready"), timeout=90_000)
        page.evaluate(_LATE_SESSION, {"recipe": B, "ms": 3000})
        _choose_recipe(page, B)
        page.wait_for_function("() => window.__late === 'held'", timeout=60_000)
        expect(page.locator("#export_plot_width")).to_be_disabled()
        page.wait_for_function("() => window.__late === 'delivered'", timeout=30_000)
        expect(page.locator("#export_plot_width")).to_be_enabled(timeout=30_000)
    finally:
        page.close()
