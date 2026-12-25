"""D-1325: two sessions of the same template and data with other audit steps. A start of a new session on that data ("Start a new session with data I choose": the demo template has no example-data file, so the data of its place is read) finds
more than one session; the app opens none. The notice (1) says what to do and carries no advice about the user data folder (it is not a disk error) and (2) is the result line of the
session panel, so a Restore of one of the sessions replaces it (rule "Result lines of the panels", ui_implementation_contract.md). MUTATIONS: the old generic suffix back -> (1) fails;
the notice written with the plain notifier instead of the session one -> (2) fails.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_several_sessions_notice_browser.py -q
"""
import shutil

from playwright.sync_api import Page
from shiny.run import ShinyAppProc

from app.tests.browser_view import open_left_panel
from app.tests.conftest import shiny_app  # noqa: F401 - re-exports fixture
import pytest

from app.tests.test_shiny_session_restore import OPEN_RECIPE, _RECORD_NOTICES, _seed
from app.tests.test_shiny_smoke import _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

ANSWERS_THE_SESSION_LIST = True      # no automatic "Continue" of the first listed session: this test looks at what the app says BEFORE the user picks (D-1339: a pick stays the open one, so the notice no longer comes after a Continue)

_TEXTS = "() => [...document.querySelectorAll('.shiny-notification-content-text')].map(e => e.textContent)"


def test_the_several_sessions_notice_has_its_own_words_and_a_restore_replaces_it(page: Page, shiny_app: ShinyAppProc):
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    a = _seed(sm, "several_a", with_step=False)
    b = _seed(sm, "several_b", with_step=True)
    try:
        # the demo template is the default recipe: HOME lists its sessions and opens none; "Start a new session" reads the data of the place, finds the two sessions of it and opens none. The page keeps a record of every notice from the first load on
        page.add_init_script("document.addEventListener('DOMContentLoaded', " + _RECORD_NOTICES + ");")
        page.goto(shiny_app.url)
        page.wait_for_selector("#session_list_new", timeout=60_000)
        page.locator("#session_list_new").click()      # the user starts a new session on the data of the place: the app finds the several sessions of that data and opens none
        page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Several sessions'))", timeout=60_000)
        text = next(t for t in page.evaluate("() => window.__seenNotices") if "Several sessions" in t)
        assert "Continue the one you want" in text
        assert "can be written" not in text, text
        # (2) the notice is the result line of the session panel: it carries that panel's fixed id, so the next result of the panel (the Restore below) replaces it on the screen
        from app.shared.notices import result_id
        ids = page.evaluate("() => [...document.querySelectorAll('.shiny-notification')].filter(e => e.textContent.includes('Several sessions')).map(e => e.id)")
        assert ids == ["shiny-notification-" + result_id("session")], ids
        _wait_shiny(page, 60_000)
        open_left_panel(page, "Session")
        page.wait_for_selector(f"#session_restore_{b}", timeout=20_000)
        group = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(f"#session_restore_{b}")).first.locator(".accordion-button")
        if group.get_attribute("aria-expanded") != "true":
            group.click()
        page.locator(f"#session_restore_{b}").click()
        page.wait_for_function("() => [...document.querySelectorAll('.shiny-notification-content-text')].some(e => e.textContent.includes('restored'))", timeout=60_000)
        left = [t for t in page.evaluate(_TEXTS) if "Several sessions" in t]
        assert left == [], f"the red notice stayed after the Restore: {left}"
    finally:
        for k in (a, b):
            if k and (sm.root / k).exists():
                shutil.rmtree(sm.root / k)
