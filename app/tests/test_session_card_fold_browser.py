"""test_session_card_fold_browser.py - the test helpers press a button of a session card only when its group has stopped opening.

# @deps
# consumes: app/tests/test_restore_round_trip_browser.py (_restore_card), app/tests/test_export_ready_restore_browser.py (_restore_from_card), app/tests/test_new_session_same_data_browser.py (_session_panel_restore), app/tests/test_session_card_click_browser.py (_card_button), app/tests/test_shiny_session_restore.py (_show_card)
# @end_deps

A group of the session list opens with a fold of about 350 ms, and the button of a card slides while it runs. A press begun then is released beside the button: no click reaches it, nothing is
sent and no notice comes (seen in the whole browser list, test_restore_round_trip_browser.py).

The page here is a small stand-in for the panel, so that the press inside the fold happens every time: while the group folds, the button moves away when the mouse goes down on it.

Run: ./.venv/bin/python -m pytest app/tests/test_session_card_fold_browser.py -q
"""
import pytest
from playwright.sync_api import Page

from app.tests.test_export_ready_restore_browser import _restore_from_card
from app.tests.test_new_session_same_data_browser import _session_panel_restore
from app.tests.test_restore_round_trip_browser import _restore_card
from app.tests.test_session_card_click_browser import _card_button
from app.tests.test_shiny_session_restore import _show_card

SESSION = "s_1"
BUTTON = f"#session_restore_{SESSION}"
FOLD_MS = 700

PANEL = f"""<div id="nav_accordion"><div id="session_groups_accordion"><div class="accordion-item">
  <button type="button" class="accordion-button" aria-expanded="false">group</button>
  <div class="accordion-collapse collapse" style="height:0;overflow:hidden"><button type="button" id="session_restore_{SESSION}">Restore</button></div>
</div></div></div>
<script>
(() => {{
  window.pressed = 0;
  const head = document.querySelector('.accordion-button'), fold = document.querySelector('.accordion-collapse'), button = document.querySelector('{BUTTON}');
  head.addEventListener('click', () => {{
    head.setAttribute('aria-expanded', 'true');
    fold.className = 'accordion-collapse collapsing';
    fold.style.height = 'auto';
    setTimeout(() => {{ fold.className = 'accordion-collapse collapse show'; }}, {FOLD_MS});
  }});
  button.addEventListener('mousedown', () => {{ if (fold.classList.contains('collapsing')) button.style.marginTop = '200px'; }});
  button.addEventListener('click', () => {{ window.pressed += 1; }});
}})();
</script>"""


def _show_then_press(page: Page) -> None:
    _show_card(page, "fold", BUTTON)
    page.locator(BUTTON).click()


@pytest.mark.parametrize("press", [
    lambda page: _restore_card(page, SESSION),
    lambda page: _restore_from_card(page, SESSION),
    lambda page: _session_panel_restore(page, SESSION),
    lambda page: _card_button(page, "session_restore_").click(),
    _show_then_press,
], ids=["round_trip", "export_ready", "new_session_same_data", "card_click", "show_card"])
def test_the_button_of_a_card_in_a_group_that_opens_gets_the_press(page: Page, press):
    page.goto("about:blank")      # a page that is reused keeps its window: each case starts clean
    page.set_content(PANEL)
    press(page)
    assert page.evaluate("() => window.pressed") == 1, "the press was made while the group was still opening: no click reached the button"
