"""Every state in which the Export button's script puts a notice on the page (`app/src/www/export_ready.js`, D-0270), in the browser.

The notice "Your last change may not have been received" was seen once in a test run and its origin was not known (task EXPORT-NOT-READY-ORIGIN). The script has four notices:
- "lost": the wait for the server's confirmation ran out (the server was idle for the whole wait), no typed value was held and the user had changed a field of the panel;
- "unchecked": the same wait ran out and the user had changed no field (a wait also starts when the server announces a session, when the page is told of changed report texts and when the recipe
  selector is switched);
- "replaced": a value the user typed was held back and was not kept (the new session shows another value, or the wait ran out while it was held);
- "waiting": the user pressed the grey button.

This file runs the real script against the stub of Shiny and jQuery of `test_export_ready_empty_key.py`, so that the order of the messages is fixed by the test and not by the speed of the machine.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_ready_notices.py -v
"""
import pytest
from playwright.sync_api import Page

from app.tests.test_export_ready_empty_key import _PAGE, _STUB, SCRIPT, _choose_preset, _echo, _grey, _session, _switch_to_p

_WAIT_MS = 300
_TEXTS = 'data-text-lost="lost" data-text-unchecked="unchecked" data-text-replaced="not kept: {fields}" data-field-names=\'{"export_preset":"Preset"}\''


def _open(page: Page, *, wait_ms: int = _WAIT_MS, texts: str = _TEXTS) -> Page:
    page.set_content(_PAGE.replace('data-timeout-ms="600000"', f'data-timeout-ms="{wait_ms}"').replace('data-text-lost="lost"', texts))
    page.evaluate(_STUB)
    page.add_script_tag(path=str(SCRIPT))
    page.wait_for_function("() => window.__handlers.export_session !== undefined")
    return page


def _said(page: Page) -> list:
    return page.evaluate("() => window.__sent.filter((s) => s[0] === 'notice').map((s) => s[1])")


def _on_q(page: Page) -> None:
    _session(page, "kQ", "Q", "web")
    _echo(page, "kQ", "web", "Q")
    assert not _grey(page)


def _opened(page: Page) -> None:
    page.wait_for_function("() => !document.getElementById('export_bundle_download').classList.contains('export-not-ready')", timeout=5000)


def _busy(page: Page, on: bool) -> None:
    page.evaluate("(on) => { document.documentElement.classList.toggle('shiny-busy', on); window.__events[on ? 'shiny:busy' : 'shiny:idle'](); }", on)


def test_a_confirmed_session_gives_no_notice_also_after_the_wait_has_passed(page: Page):
    _on_q(_open(page))
    page.wait_for_timeout(3 * _WAIT_MS)
    assert _said(page) == []


def test_a_session_that_is_never_confirmed_says_unchecked_when_the_user_changed_nothing(page: Page):
    _open(page)
    _session(page, "kQ", "Q", "web")
    _opened(page)
    assert _said(page) == ["unchecked"]


def test_a_change_of_the_user_that_is_never_confirmed_says_lost(page: Page):
    _on_q(_open(page))
    _choose_preset(page, "publication")
    _opened(page)
    assert _said(page) == ["lost"]


def test_changed_report_texts_that_are_never_confirmed_say_unchecked(page: Page):
    _on_q(_open(page))
    page.evaluate("() => window.__handlers.export_texts_notice({n: 1})")
    assert _grey(page)
    _opened(page)
    assert _said(page) == ["unchecked"]


def test_a_switch_of_the_recipe_that_gets_no_session_says_unchecked(page: Page):
    """The recipe selector is not a box or a label of the panel: nothing the user typed there can be lost."""
    _on_q(_open(page))
    _switch_to_p(page)
    _opened(page)
    assert _said(page) == ["unchecked"]


def test_a_confirmed_change_does_not_make_a_later_unconfirmed_session_say_lost(page: Page):
    _on_q(_open(page))
    _choose_preset(page, "publication")
    _echo(page, "kQ", "publication", "Q")
    assert not _grey(page)
    _session(page, "kQ2", "Q", "web")
    _opened(page)
    assert _said(page) == ["unchecked"]


def test_no_notice_while_the_server_is_busy_and_lost_after_it_has_been_idle_for_the_whole_wait(page: Page):
    _on_q(_open(page))
    _busy(page, True)
    _choose_preset(page, "publication")
    page.wait_for_timeout(3 * _WAIT_MS)
    assert _grey(page) and _said(page) == []
    _busy(page, False)
    _opened(page)
    assert _said(page) == ["lost"]


def test_a_choice_held_during_a_switch_that_the_new_session_replaces_is_named(page: Page):
    _on_q(_open(page, wait_ms=600_000))
    _switch_to_p(page)
    _choose_preset(page, "publication")
    assert _said(page) == []
    _session(page, "kP", "P", "web")
    _echo(page, "kP", "web", "P")
    assert _said(page) == ["not kept: Preset"]


def test_a_choice_held_during_a_switch_that_the_new_session_shows_too_gives_no_notice(page: Page):
    _on_q(_open(page, wait_ms=600_000))
    _switch_to_p(page)
    _choose_preset(page, "publication")
    _session(page, "kP", "P", "publication")
    _echo(page, "kP", "publication", "P")
    assert not _grey(page) and _said(page) == []


def test_a_choice_held_when_the_wait_runs_out_is_named_and_lost_is_not_said_too(page: Page):
    _on_q(_open(page))
    _switch_to_p(page)
    _choose_preset(page, "publication")
    _opened(page)
    assert _said(page) == ["not kept: Preset"]


def test_without_a_text_for_replaced_values_the_lost_text_is_said(page: Page):
    _on_q(_open(page, texts='data-text-lost="lost"'))
    _switch_to_p(page)
    _choose_preset(page, "publication")
    _opened(page)
    assert _said(page) == ["lost"]


@pytest.mark.parametrize("grey", [True, False])
def test_a_press_says_getting_ready_only_on_the_grey_button(page: Page, grey: bool):
    _on_q(_open(page, wait_ms=600_000))
    if grey:
        _choose_preset(page, "publication")
    page.evaluate("() => document.getElementById('export_bundle_download').dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}))")
    assert _said(page) == (["Getting ready"] if grey else [])
