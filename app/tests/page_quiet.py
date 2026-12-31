"""page_quiet.py - the one wait of the browser tests for "the app has answered".

# @deps
# consumed_by: assets/scripts/smoke_portable_release.py (wait_quiet, for the release scripts), app/tests/example_data_page.py (watch, wait_quiet), app/tests/browser_view.py (wait_shiny), app/tests/test_shiny_smoke.py (_wait_shiny), the browser tests that had a copy of the wait, app/tests/test_page_quiet_browser.py
# @end_deps

"Not busy" alone is not enough: Shiny puts the mark `shiny-busy` on the page only when the server's message arrives, about 13 ms
after a click, so a wait that only reads the mark returns at once and the test reads the old page. The page is quiet when, for
QUIET_MS without a break, all of these hold:
- no busy mark, and no visible output marked as being worked out again (`recalculating`);
- no message from or to the server (Shiny sends one `values` message for every `update` message of the page, so an input that is
  not yet answered keeps the page not quiet, however late the answer is);
- no typing in the last TYPED_MS (a text box sends its value after a delay).
The messages are counted from the first call on a page: call it once after the page is open and before the click.

Limit: the wait cannot know of an input that the page has not sent yet for another reason (a timer of the page). A test that
expects a certain content waits for that content.
"""
from __future__ import annotations

from playwright.sync_api import Page, TimeoutError

QUIET_MS = 100          # without a break; the late busy mark was seen about 13 ms after a click
TYPED_MS = 300          # a text box of Shiny sends after 250 ms
MIN_TIMEOUT_MS = 90_000   # the app can work this long (measured: 51 s); a shorter time asked by a test is raised to it, as a time limit costs nothing on a green run
NO_ANSWER_MS = 10_000   # a counted message without an answer (never seen; counted in `unanswered`) does not hold a page that is otherwise quiet for longer

# Installs the watch once per page (idempotent) and gives the time of this call, in the clock of the page.
_WATCH = """() => {
  let s = window.__spvQuiet;
  if (!s) {
    s = window.__spvQuiet = {last: 0, typed: -1e9, pending: 0, unanswered: 0, socket: null};
    const touch = () => { s.last = performance.now(); };
    ['input', 'keydown'].forEach(n => document.addEventListener(n, e => {
      if (e.target && e.target.matches && e.target.matches('input, textarea')) { s.typed = performance.now(); touch(); }
    }, true));
    s.hook = () => {
      if (!s.events && window.jQuery) {
        s.events = true;
        jQuery(document).on('shiny:busy shiny:idle', touch);
        jQuery(document).on('shiny:message', e => { touch(); if (e.message && 'values' in e.message && s.pending > 0) s.pending -= 1; });
      }
      const socket = window.Shiny && Shiny.shinyapp && Shiny.shinyapp.$socket;
      if (socket && socket !== s.socket) {
        s.socket = socket;
        s.pending = 0;
        const send = socket.send.bind(socket);
        socket.send = data => {
          if (typeof data === 'string' && data.startsWith('{"method":"update"')) { s.pending += 1; touch(); }
          return send(data);
        };
      }
    };
  }
  s.hook();
  return performance.now();
}"""

_QUIET = """([called, quiet, typed, noAnswer]) => {
  const s = window.__spvQuiet;
  s.hook();
  const now = performance.now();
  const busy = document.documentElement.classList.contains('shiny-busy');
  if (busy && document.querySelector('#shiny-disconnected-overlay')) return 'lost';
  const working = Array.from(document.querySelectorAll('.recalculating')).filter(e => e.getClientRects().length).map(e => e.id);
  s.why = {busy: busy, unanswered_messages: s.pending, worked_out_again: working, ms_since_last_message: Math.round(now - s.last)};
  if (busy || now - s.typed < typed || working.length) {
    s.last = now;
    return false;
  }
  const still = now - Math.max(s.last, called);
  if (still < quiet) return false;
  if (s.pending > 0) {
    if (still < noAnswer) return false;
    s.unanswered += s.pending;
    s.pending = 0;
  }
  return 'quiet';
}"""


def watch(page: Page) -> float:
    """Start to count the messages of the page (again: nothing). Call it before the first click of a page whose answer `wait_quiet` must wait for."""
    return page.evaluate(_WATCH)


def wait_quiet(page: Page, timeout: int = 10_000) -> None:
    """Wait until the app has answered (see the module text). A page that lost its connection keeps the busy mark for ever:
    that is said at once, as what it is, and not after the whole wait as if the app were slow."""
    timeout = max(timeout, MIN_TIMEOUT_MS)
    called = watch(page)
    try:
        state = page.wait_for_function(_QUIET, arg=[called, QUIET_MS, TYPED_MS, NO_ANSWER_MS], polling=20, timeout=timeout).json_value()
    except TimeoutError as exc:
        raise TimeoutError(f"the page was not quiet within {timeout} ms: {page.evaluate('() => window.__spvQuiet.why')}") from exc
    assert state == "quiet", "the page lost its connection to the app while it was busy: it can never become idle"
