"""A group of the session list stays as the user left it, open or closed, when the panel is drawn again, also before the app has heard of the click (a busy app draws from what it knew).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_session_groups_stay_open_browser.py -q

# @deps
# provides: test:session_groups_stay_open_browser
# consumes: app/src/www/return_state.js, app/handlers/session_handlers.py, app/tests/real_data_identity.py
# consumed_by: CI
# doc: .claude/rules/ui_implementation_contract.md (Session and panel state rules)
# @end_deps
"""
import contextlib

from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_session_restore import _open_app, _wait_session_groups_open, _wait_shiny

GONE, KEPT = "1_test_data_ST22_dummy", "figshare_integration"
# the app is not told which groups are open: what it knows is as old as during a long calculation
DEAF = "() => window.jQuery(document).on('shiny:inputchanged', e => { if (e.name.startsWith('session_groups_accordion')) e.preventDefault(); })"


def _toggle(page: Page, button: str) -> None:
    item = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(button))
    expect(item).to_have_count(1, timeout=120_000)
    if item.locator(".accordion-button").get_attribute("aria-expanded") != "true":
        item.locator(".accordion-button").click()
    _wait_session_groups_open(page, button)
    expect(page.locator(button)).to_be_visible(timeout=10_000)


def _close(page: Page, button: str) -> None:
    item = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(button))
    if item.locator(".accordion-button").get_attribute("aria-expanded") == "true":
        item.locator(".accordion-button").click()
    _wait_session_groups_open(page, button)
    expect(page.locator(button)).to_be_hidden(timeout=10_000)


@contextlib.contextmanager
def _two_sessions(page: Page, url: str):
    """The Session panel with two groups, "to delete" (open) and "to keep"; yields the ids of the two sessions."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register

    manager = SessionManager(bootloader.get_location("user_data"))
    manager.delete_all_sessions()
    gone = seed_register(manager, GONE, real_files(GONE), label="to delete")
    kept = seed_register(manager, KEPT, real_files(KEPT), label="to keep")
    try:
        _open_app(page, url)
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page, 120_000)
        _toggle(page, f"#session_delete_{gone}")
        yield gone, kept
    finally:
        manager.delete_all_sessions()


def _draw_the_panel_again(page: Page, gone: str) -> None:
    page.locator(f"#session_delete_{gone}").click()      # deleting a session draws the panel again
    page.locator("#session_delete_one_confirm").click()
    expect(page.locator(f"#session_restore_{gone}")).to_have_count(0, timeout=60_000)
    _wait_shiny(page, 60_000)
    _wait_session_groups_open(page, "after the redraw")


def test_a_group_just_opened_stays_open_when_the_session_panel_is_drawn_again(page: Page, shiny_app: ShinyAppProc):
    with _two_sessions(page, shiny_app.url) as (gone, kept):
        _close(page, f"#session_restore_{kept}")      # the app hears this one: it knows the group as closed
        _wait_shiny(page, 60_000)
        page.evaluate(DEAF)
        _toggle(page, f"#session_restore_{kept}")
        _draw_the_panel_again(page, gone)
        expect(page.locator(f"#session_restore_{kept}")).to_be_visible(timeout=10_000)


def test_a_group_just_closed_stays_closed_when_the_session_panel_is_drawn_again(page: Page, shiny_app: ShinyAppProc):
    with _two_sessions(page, shiny_app.url) as (gone, kept):
        _toggle(page, f"#session_restore_{kept}")      # the app hears this one: it knows the group as open
        _wait_shiny(page, 60_000)
        page.evaluate(DEAF)
        _close(page, f"#session_restore_{kept}")
        _draw_the_panel_again(page, gone)
        expect(page.locator(f"#session_restore_{kept}")).to_have_count(1)
        expect(page.locator(f"#session_restore_{kept}")).to_be_hidden(timeout=10_000)
