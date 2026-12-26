"""Item 633 in the app: "Start a new session" on the recipe and data of an earlier session makes an EMPTY one, the earlier one stays, and the user goes back and forth.

What the design expects (stated before the run), on the demo recipe with its example data and one stored session A that holds an audit step:
1. choosing the recipe lists A and opens nothing; "Start a new session" and "Continue" on the example data make session B: two sessions on disk, B with no audit step, A byte-equal, and the
   message says that the earlier session is still in the list; nothing says that a step is applied;
2. after a reload of the page both are listed, with their numbers of audit steps, and nothing is loaded;
3. continuing A brings back its step; after another reload, continuing B shows none.

MUTATIONS: `_sync_session_provenance` without `new=` (the earlier session is opened again) -> 1 fails; `_prefer` falling back to the session of the state -> 3 fails.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_new_session_same_data_browser.py -q
"""
import hashlib
import os
import shutil

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 - re-exports fixture
from app.tests.test_shiny_session_restore import OPEN_RECIPE, _RECORD_NOTICES, _seed
from app.tests.test_shiny_smoke import _wait_shiny

pytestmark = pytest.mark.usefixtures("no_stored_sessions")

ANSWERS_THE_SESSION_LIST = True      # this module clicks the buttons of the list by hand
APPLIED = "Restored session: 1 audit step is applied."


def _tree(folder):
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


def _open_list(page: Page, url: str) -> None:
    page.goto(url)
    page.wait_for_function("() => document.querySelector('#data_analysis_recipe_id option')", timeout=60_000)
    if page.locator("#data_analysis_recipe_id").input_value() != OPEN_RECIPE:
        page.locator("#data_analysis_recipe_id").select_option(OPEN_RECIPE)
    page.wait_for_selector("#home_session_list", timeout=60_000)
    _wait_shiny(page, 60_000)


def _audit_mode(page: Page) -> None:
    """Audit mode, where the steps of the session are cards in the right panel."""
    page.wait_for_selector("#home_mode input[value=audit]", timeout=120_000)
    if not page.locator("#home_mode input[value=audit]:checked").count():
        page.locator("#home_mode input[value=audit]").check()
    _wait_shiny(page, 120_000)
    page.wait_for_selector("#audit_nodes_header_ui .audit-node-tier2", timeout=120_000)
    _wait_shiny(page, 120_000)


def _continue(page: Page, session_id: str) -> None:
    page.locator(f".spv-session-list-continue[onclick*=\"{session_id}\"]").click()
    page.wait_for_function("() => [...document.querySelectorAll('.shiny-notification-content-text')].some(e => e.textContent.includes('restored'))", timeout=120_000)
    _wait_shiny(page, 120_000)


def test_start_a_new_session_on_the_same_data_and_go_back_and_forth(page: Page, shiny_app: ShinyAppProc):
    from app.modules import session_register as sr
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    a = _seed(sm, "earlier", with_step=True)
    new_ids: list = []
    try:
        page.add_init_script("document.addEventListener('DOMContentLoaded', " + _RECORD_NOTICES + ");")
        _open_list(page, shiny_app.url)      # 1
        before = _tree(sm.root / a)
        page.locator("#session_list_new").click()
        page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Your earlier session is still in the list'))", timeout=180_000)
        _wait_shiny(page, 120_000)
        new_ids = [p.name for p in sm.root.glob("s_*") if p.name != a and (p / sr.REGISTER_FILE).is_file()]
        assert len(new_ids) == 1, new_ids
        b = new_ids[0]
        assert sm.read_register(b)["audits"] == [] and _tree(sm.root / a) == before
        _audit_mode(page)
        page.wait_for_timeout(3000)
        assert APPLIED not in page.locator("body").inner_text()

        _open_list(page, shiny_app.url)      # 2
        rows = page.locator(".spv-session-list-row")
        assert rows.count() == 2
        text = page.locator("#home_session_list").inner_text()
        assert "Audit steps: 1" in text and "Audit steps: 0" in text, text
        assert page.locator("#home_groups_nav .nav-link").count() == 0, "nothing is loaded by the list"
        if os.environ.get("SPARMVET_PICTURES"):
            page.set_viewport_size({"width": 1400, "height": 900})
            page.wait_for_timeout(1500)
            page.screenshot(path=os.path.join(os.environ["SPARMVET_PICTURES"], "list_two_sessions.png"))

        _continue(page, a)      # 3
        _audit_mode(page)
        expect(page.locator("body")).to_contain_text(APPLIED, timeout=120_000)      # the card itself is listed only under a plot the step reaches
        _open_list(page, shiny_app.url)
        _continue(page, b)
        _audit_mode(page)
        page.wait_for_timeout(3000)
        assert APPLIED not in page.locator("body").inner_text() and sm.read_register(b)["audits"] == []
    finally:
        for key in (a, *new_ids):
            if (sm.root / key).exists():
                shutil.rmtree(sm.root / key)
