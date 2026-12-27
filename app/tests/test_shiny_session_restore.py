"""One click on a session card acts once, in a real browser (RESTORE-LOOP-1; D-0050 "No silent error that is the rule.").

Before the fix a click on Restore never ended: the page stayed busy, "Session restored" was shown again and again (a reviewer
counted 36 restores in 25 seconds for a session with a saved audit step, over a thousand for one with no save) and a Delete on
another card did not run. The effect `_handle_session_actions` acted whenever a click count was above zero and its notices wrote
the notification log it depended on. A restore that repeats also puts the saved steps back over the steps the user added after it.

The test seeds two sessions in the user data folder of the test app (one with a saved audit step on the plot `mlst_bar`, one
without any save), then drives the panel: Restore on each (the page becomes free, exactly one notice per click, the saved step is in
the audit panel), a new step is added and applied and is still there seconds later (a repeat would overwrite it), Delete on the
other card (gone, once).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_session_restore.py -q
"""
import os
import time

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_mode, set_view
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

from app.tests.test_shiny_smoke import (_INTERACTIVE_APP_FEATURES, _wait_session_groups_open, _open_app, _choose_recipe, _navigate_to_mlst_plot,
                                        _open_filters_panel, _wait_for_fb_col_option, _choose_fb_op, _wait_shiny)

pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # each test seeds its own session inside its body; an app-written register of the open recipe would be a second one (D-0999)

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
SAVED_REASON = "seeded step of the saved session"


OPEN_RECIPE = "1_test_data_ST22_dummy"   # the recipe the browser opens (`_load_data_analysis_recipe`)

ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of the template and opens none; this module clicks the one it wants (the harness would click the first, maybe a refused one)


def _load_data_analysis_recipe(page: Page, base_url: str, continue_label: str | None = None) -> None:
    """Choose the open recipe and open it the way a user does. With a session list: "Continue this session" of the row `continue_label`, or, with no label, "Start a new session"
    (the example data question is answered by the harness). A session that holds audit steps opens in Audit mode, which draws no group tabs: the helper switches to Exploration so that
    the tabs of the recipe are there for the test."""
    qc = page.locator(".nav-link:has-text('Quality Control')")
    if qc.count() > 0 and qc.is_visible():
        _wait_shiny(page)
        return
    _open_app(page, base_url)
    page.locator("#data_analysis_recipe_id").select_option(OPEN_RECIPE)
    page.wait_for_function("() => document.querySelector('#home_session_list') || document.querySelector('#home_groups_nav .nav-link')", timeout=60_000)
    if page.locator("#home_session_list").count():
        if continue_label:
            page.locator("#home_session_list .spv-session-list-row").filter(has_text=continue_label).locator(".spv-session-list-continue").click()
        else:
            page.locator("#session_list_new").click()
    page.wait_for_function("() => document.querySelector('#home_groups_nav .nav-link') || document.querySelector('#home_mode input[value=audit]:checked')", timeout=120_000)
    _wait_shiny(page, 120_000)
    if page.locator("#home_mode input[value=audit]:checked").count():
        set_mode(page, "exploration")
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=60_000)
    _wait_shiny(page)

OTHER_RECIPE = "3_test_no_joins"      # another recipe that IS in the deployment (Eve 2026-12-21: it runs on its own copy; seeded with a file of its own, so its Restore is refused for its data); `app/tests/test_restore_branch_order.py`


def _seed(sm, label: str, with_step: bool, recipe_id: str = OPEN_RECIPE, other_data: bool = False, tmp_path=None):
    """A session of the OPEN recipe on the REAL data of that recipe (the one the app reopens: a session is one recipe on one main data, so at most ONE such session is seeded), or, with
    `other_data` (a file of its own under `tmp_path`), a session of the open recipe made on other main data (its Restore is refused, G1), or, with another `recipe_id`, of another recipe
    (its Restore runs on its own copy and, seeded with a file of its own, is refused for its data). With or without a saved audit step."""
    import hashlib
    from pathlib import Path
    from app.modules.session_manager import SessionManager, make_audit_step
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register
    if recipe_id == OPEN_RECIPE:
        msig = SessionManager.compute_data_analysis_recipe_sha256(Path(bootloader.discovered_data_analysis_recipes[OPEN_RECIPE]))
    else:
        msig = hashlib.sha256(recipe_id.encode()).hexdigest()
    kept = None
    if recipe_id == OPEN_RECIPE and not other_data:
        files = real_files(OPEN_RECIPE)
        kept = dict(files)      # a real session holds a copy of every table it was made on (W4a), so "Continue this session" can open it
    else:
        own = Path(tmp_path) / f"{label}.tsv"
        own.parent.mkdir(parents=True, exist_ok=True)
        own.write_text(f"a\tb\n{label}\t2\n")
        files = {"seed_table": {"path": str(own), "sha256": hashlib.sha256(own.read_bytes()).hexdigest()}}
        if other_data and recipe_id == OPEN_RECIPE:
            # W4b (D-0966, D-0968): the demo template has example data, so a view reads it ONLY from the session; a real session on other data holds copies of the tables it was made on. This one
            # holds a copy of one real table (the session's own data, FastP) and records one more table (`seed_table`) that no copy and no view holds: the Restore compares the two sets
            # and refuses with the "made on other data" line that names both.
            fast = Path(real_files(OPEN_RECIPE)["FastP"]["path"]).resolve()
            kept = {"FastP": {"path": str(fast), "sha256": hashlib.sha256(fast.read_bytes()).hexdigest()}}
            files = {**files, **kept}
    steps = [make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, SAVED_REASON, place="T2:samples_with_era")] if with_step else None
    return seed_register(sm, recipe_id, files, label=label, steps=steps, kept=kept)


# A notice stays on the screen for a few seconds and then goes, so a read of "how many are on the screen now" depends on when it is
# made: too early it finds none (the notice has not arrived), too late it finds none (it has gone). The page therefore keeps a
# record of every notice that was ever added (a MutationObserver installed before the first click), and the test counts that record:
# it waits until the expected number is there, then waits a short time and checks that no further one came.
_RECORD_NOTICES = """() => {
  if (window.__seenNotices) return;
  window.__seenNotices = [];
  const note = (node) => {
    // One entry for each time a notice is SHOWN, in both ways Shiny does it: a whole notification added with its text inside, or a notification already there (a panel's result
    // line has a fixed id) whose text node is REPLACED. A notification added empty gets its text node a moment later: that one is recorded then, not twice.
    if (node.nodeType !== 1 || !node.classList) return;
    if (node.classList.contains('shiny-notification-content-text')) {
      window.__seenNotices.push(node.textContent);
    } else if (node.classList.contains('shiny-notification')) {
      const text = node.querySelector('.shiny-notification-content-text');
      if (text && text.textContent) window.__seenNotices.push(node.textContent);
    }
  };
  new MutationObserver((records) => records.forEach(r => r.addedNodes.forEach(note)))
    .observe(document.body, {childList: true, subtree: true});
}"""

_SETTLE_MS = 2_000   # a pause that cannot be a wait for a state: it is the time in which a repeated click would show itself (the old
                     # defect added a notice every second or less); the check that follows can fail on it


def _seen(page: Page, word: str) -> int:
    return page.evaluate("(w) => (window.__seenNotices || []).filter(t => t.includes(w)).length", word)


def _notices(page: Page, step: str, word: str, expected: int, already: int = 0, context: str = "") -> None:
    """Wait until `expected` notices with `word` came (counted from `already`), then check that no further one comes."""
    try:
        page.wait_for_function("([w, n]) => (window.__seenNotices || []).filter(t => t.includes(w)).length >= n",
                               arg=[word, already + expected], timeout=20_000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"[{step}] no '{word}' notice reached the screen within 20 s (seen: {_seen(page, word)}, "
                             f"expected {already + expected}){context}") from exc
    page.wait_for_timeout(_SETTLE_MS)
    got = _seen(page, word) - already
    assert got == expected, f"[{step}] {got} '{word}' notices came after the click, expected {expected}: the click is repeated"


def _free(page: Page, step: str, seconds: int = 20) -> None:
    """The busy flag is clear (a loop keeps the page busy for ever). Called after the notice came, so that a flag that is not yet
    set (the click has not reached the server) is not taken for a free page."""
    try:
        page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=seconds * 1000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"[{step}] the page stayed busy for {seconds} s: the click is repeated without end") from exc


def _show_card(page: Page, label: str, button: str) -> None:
    """Open the group of the session panel that holds `button` if the button is not visible (the panel is drawn again after a
    restore and its accordion starts closed). Several groups can carry the same recipe id, so the group is found by its button."""
    item = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(button))
    expect(item.first).to_be_visible(timeout=10_000)
    if item.first.locator(".accordion-button").get_attribute("aria-expanded") != "true":
        item.first.locator(".accordion-button").click()      # opened by the page alone: no wait for the app, which may still be at the opening of the recipe
    _wait_session_groups_open(page, label)
    expect(page.locator(button)).to_be_visible(timeout=10_000)


_REASONS_JS = "() => [...document.querySelectorAll('#audit_nodes_tier3 .spv-audit-reason')].map(e => e.textContent.replace(/^Reason: /, ''))"


def _reasons(page: Page) -> list[str]:
    """The reasons of the step cards of the right panel (FLOW-3: a card shows the reason it was added with, as text)."""
    return page.evaluate(_REASONS_JS)


def _wait_reasons(page: Page, step: str, expected: list[str], timeout: int = 15_000) -> None:
    """Wait until the audit panel holds exactly the reasons `expected` (as a set, in any order)."""
    try:
        page.wait_for_function(
            "(want) => { const got = (" + _REASONS_JS[len("() => "):] + ").sort();"
            " return JSON.stringify(got) === JSON.stringify(want.slice().sort()); }", arg=expected, timeout=timeout)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"[{step}] the audit panel holds {_reasons(page)}, expected {expected}") from exc


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES,
                    reason="Session panel only present for interactive app features files")
def test_one_click_on_restore_and_on_delete_acts_once(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    key_saved = _seed(sm, "restore_once_saved", with_step=True)
    key_empty = _seed(sm, "restore_once_empty", with_step=False, other_data=True, tmp_path=tmp_path)      # S1: one session per recipe and data; this one is on other data
    safe = lambda key: key   # noqa: E731
    try:
        _load_data_analysis_recipe(page, shiny_app.url, continue_label="restore_once_saved")
        page.evaluate(_RECORD_NOTICES)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        set_view(page, "T3")

        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
        page.wait_for_selector("#session_groups_accordion", timeout=10_000)
        for label in ("restore_once_saved", "restore_once_empty"):
            _show_card(page, label, f"#session_restore_{safe(key_saved if label.endswith('saved') else key_empty)}")

        # 1. Restore the session that has a saved audit step: one notice, the page becomes free, the saved step is in the view
        saved_button = f"#session_restore_{safe(key_saved)}"
        _show_card(page, "restore_once_saved", saved_button)
        page.locator(saved_button).click()
        _notices(page, "1 restore of the session with a saved step", "Session restored", 1)
        _free(page, "1 restore of the session with a saved step")
        # "Continue this session" (the helper above) already loaded this session's ghost, so this second Restore finds the same save and does not open Audit mode again (the effect
        # `_open_audit_mode_after_restore` acts on a NEW save); the user is back in Exploration in the helper, so the test goes to Audit mode by hand. Opening Audit mode by a first restore
        # is covered by `test_continue_after_reload_browser.py`.
        set_mode(page, "audit")
        _wait_reasons(page, "1 the saved step is in the audit panel", [SAVED_REASON])
        # P-B5 (PROVISIONAL): a restored session that holds audit steps opens Audit mode, where the audited plot those steps were made for is shown
        expect(page.locator("#home_mode input[value=audit]")).to_be_checked(timeout=10_000)
        # slice 3a (PROVISIONAL): the band says that the restored steps are applied
        expect(page.locator("#shown_band_ui")).to_contain_text("Audited", timeout=15_000)      # the "Restored session" line belongs to the first load (the Continue of the helper)
        # slice 3b (PROVISIONAL): Audit mode has no plot tabs; the plot area holds the plot of the tab Exploration had (nothing shown yet), where the saved step was made
        expect(page.locator(".spv-audit-plot-area")).to_contain_text("Plot shown: MLST Bar", timeout=15_000)
        expect(page.locator("#home_groups_nav")).to_have_count(0)

        # 2. Restore the session made on other data: one notice (refused), nothing restored, the steps of the view are unchanged
        _show_card(page, "restore_once_empty", f"#session_restore_{safe(key_empty)}")
        page.locator(f"#session_restore_{safe(key_empty)}").click()
        _notices(page, "2 restore of the session on other data", "was made on other data", 1)
        _free(page, "2 restore of the session on other data")
        _wait_reasons(page, "2 the steps of the view are unchanged by a restore that is refused", [SAVED_REASON])
        # The refusal is the one error this test asks for. It is read and closed here, and only it: the helpers of step 3 fail on any error notice that stands on the page.
        errors = page.locator("#shiny-notification-panel .shiny-notification-error")
        expect(errors).to_have_count(1)
        expect(errors).to_contain_text("restore_once_empty was made on other data, so it was not restored")
        errors.locator(".shiny-notification-close").click()
        expect(errors).to_have_count(0, timeout=10_000)

        # 3. A step added after the restore must still be there seconds later: a repeated restore would put the saved steps back
        from app.tests.browser_view import show_the_plots_table
        show_the_plots_table(page)   # the plot is shown and a figure is never a place for a step (D-1456): show the table it reads
        _wait_for_fb_col_option(page, "year")
        page.locator("#fb_col").select_option("year")
        _wait_shiny(page)
        _choose_fb_op(page, "gt")
        _wait_shiny(page)
        page.locator("#fb_value").fill("2000")
        page.wait_for_timeout(200)   # the number box is mounted again after the operator changes: a value typed in that moment is lost
        page.locator("#filter_add_row").click()
        _wait_shiny(page)
        from app.tests.browser_view import add_to_pipeline, try_staged
        new_reason = "a step added after the restore"
        try_staged(page)
        add_to_pipeline(page, new_reason, expected_places=1)
        _notices(page, "3 Add", "Step added to the audit pipeline", 1)
        _free(page, "3 Add")
        _wait_reasons(page, "3 the new step is in the audit panel after Add", [SAVED_REASON, new_reason])
        page.wait_for_timeout(5_000)   # the time in which a repeated restore would overwrite the step (a repeat came every second or less)
        _wait_reasons(page, "3 the new step is still there 5 s after Add", [SAVED_REASON, new_reason], timeout=3_000)

        # 4. Delete on the other card runs once and the card is gone
        _show_card(page, "restore_once_empty", f"#session_delete_{safe(key_empty)}")
        page.locator(f"#session_delete_{safe(key_empty)}").click()
        page.locator("#session_delete_one_confirm").click()   # D-0378: Delete asks first
        _notices(page, "4 delete of the other card", "Session deleted", 1)
        _free(page, "4 delete of the other card")
        expect(page.locator(f"#session_delete_{safe(key_empty)}")).to_have_count(0, timeout=10_000)
        assert not (sm.root / key_empty).exists(), "[4 delete of the other card] the folder of the deleted session is still there"
        assert (sm.root / key_saved).exists(), "[4 delete of the other card] the other session was touched"

        # 5. A second click on the same Restore is a second restore (the card was drawn again after the first: its count starts over)
        before = _seen(page, "Session restored")
        _show_card(page, "restore_once_saved", saved_button)
        page.locator(saved_button).click()
        _notices(page, "5 second restore of the same session", "Session restored", 1, already=before)
        _free(page, "5 second restore of the same session")
        # Ghost save is OFF under the `qa` app features (config/app_features/qa.yaml: "tests that need ghost-save invoke write_t3_ghost explicitly"), so the step added in 3 was never saved and a
        # second restore puts back only what the session holds. That a step added after a restore IS saved into the restored session (by its register id) is pinned headless:
        # app/tests/test_save_after_restore_goes_into_restored_session.py.
        _wait_reasons(page, "5 the second restore puts back what the session holds (ghost save is off in qa: only its saved step)", [SAVED_REASON])
    finally:
        for key in (key_saved, key_empty):
            sm.delete_session(key)


def _view_of(page: Page) -> dict:
    """What the user sees of HOME: the recipe in the selector, the mode, the group tabs and the open one."""
    return page.evaluate("""() => ({
        recipe: document.querySelector('#data_analysis_recipe_id')?.value,
        mode: document.querySelector('#home_mode input:checked')?.value,
        tabs: [...document.querySelectorAll('#home_groups_nav .nav-link')].map(e => e.textContent.trim()),
        open: document.querySelector('#home_groups_nav .nav-link.active')?.textContent.trim(),
    })""")


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES,
                    reason="Session panel only present for interactive app features files")
def test_restore_of_a_session_of_another_recipe_goes_on_to_the_other_checks_and_is_refused_once_on_its_data_and_the_view_stays(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """Eve 2026-12-21: a session of another recipe is no longer refused for its recipe: its Restore goes on to the checks that decide whether it may run (here the data: the seeded session holds a
    file of its own, so it is refused once), no 'Session restored', and the steps of the session do not reach the view. RESTORE-REFUSAL-LEAVES-VIEW: every check is made before anything is
    switched, so the view is as it was before the click: the same recipe in the selector, the same plot tab, the same mode, the same audit steps."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    key_other = _seed(sm, "restore_refused", with_step=True, recipe_id=OTHER_RECIPE, tmp_path=tmp_path)
    button = f"#session_restore_{key_other}"
    try:
        if page.url.startswith("http"):
            page.reload()   # the page is shared by the module: a fresh session draws the list with the session just written
        _load_data_analysis_recipe(page, shiny_app.url)
        page.evaluate(_RECORD_NOTICES)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        set_view(page, "T3")
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
        page.wait_for_selector("#session_groups_accordion", timeout=10_000)
        before = _reasons(page)
        restored_before = _seen(page, "Session restored")
        view_before = _view_of(page)
        _show_card(page, "restore_refused", button)
        page.locator(button).click()
        _notices(page, "refused restore", "was not restored: ", 1)
        _free(page, "refused restore")
        page.wait_for_timeout(2000)      # a switch of the recipe would reach the selector within this
        _free(page, "refused restore, settled")
        assert _view_of(page) == view_before, "a refused Restore changed the view"
        assert _seen(page, "Session restored") == restored_before, "a refused session was reported as restored"
        assert SAVED_REASON not in _reasons(page), "the audit steps of the session reached the view although the restore was refused"
        seen = " ".join(page.evaluate("() => window.__seenNotices"))
        assert "belongs to another recipe" not in seen
    finally:
        sm.delete_session(key_other)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES,
                    reason="Session panel only present for interactive app features files")
def test_restore_of_a_session_made_on_other_data_is_refused_and_applies_nothing(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """G1 guard (Eve 2026-11-28): a session of the open recipe whose data differ from the data on disk: Restore is refused once, the message names both sets of data,
    no step reaches the view, and the table shown is the table that was shown."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    key = _seed(sm, "restore_other_data", with_step=True, other_data=True, tmp_path=tmp_path)
    button = f"#session_restore_{key}"
    try:
        if page.url.startswith("http"):
            page.reload()
        _load_data_analysis_recipe(page, shiny_app.url)
        page.evaluate(_RECORD_NOTICES)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        set_view(page, "T3")
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
        page.wait_for_selector("#session_groups_accordion", timeout=10_000)
        badge_before = page.locator("#home_data_preview_badge").inner_text()
        _show_card(page, "restore_other_data", button)
        page.locator(button).click()
        _notices(page, "refused restore on other data", "was made on other data", 1)
        _free(page, "refused restore on other data")
        text = " ".join(t for t in page.evaluate("() => window.__seenNotices") if "other data" in t)
        from app.modules.session_register import main_data_hash_of
        old_hash = sm.read_register(key)["main_data"]["data_hash"]
        from app.tests.real_data_identity import real_files
        now_hash = main_data_hash_of({"FastP": {"sha256": real_files(OPEN_RECIPE)["FastP"]["sha256"]}})      # what the view reads for this session now: its own copy of FastP
        assert old_hash[:8] in text and now_hash[:8] in text and "restore_other_data.tsv" in text, text
        assert _seen(page, "Session restored") == 0, "a refused session was reported as restored"
        assert _reasons(page) == [] and SAVED_REASON not in _reasons(page), "a step of the other data reached the view"
        assert page.locator("#home_data_preview_badge").inner_text() == badge_before, "the table shown changed"
    finally:
        sm.delete_session(key)


def test_the_notice_recorder_sees_a_whole_notification_and_a_replaced_text(page: Page):
    """Control of `_RECORD_NOTICES`: a recorder that sees nothing would make every "no notice" assertion pass. Both ways Shiny shows a notice are recorded, once each."""
    page.set_content("<body></body>")
    page.evaluate("() => { delete window.__seenNotices; }")      # the page is shared by the tests of the module: an earlier test left a recorder on the document that set_content replaced
    page.evaluate(_RECORD_NOTICES)
    step = lambda js: (page.evaluate(js), page.wait_for_timeout(150))      # noqa: E731 - Shiny does each of these in a task of its own
    step("""() => { const w = document.createElement('div'); w.id = 'whole'; w.className = 'shiny-notification';
      w.innerHTML = '<div class="shiny-notification-content"><div class="shiny-notification-content-text">whole one</div></div>'; document.body.appendChild(w); }""")
    step("""() => { const e = document.createElement('div'); e.id = 'empty'; e.className = 'shiny-notification';
      e.innerHTML = '<div class="shiny-notification-content"></div>'; document.body.appendChild(e); }""")
    step("""() => { document.querySelector('#empty .shiny-notification-content').innerHTML = '<div class="shiny-notification-content-text">late one</div>'; }""")
    step("""() => { document.querySelector('#whole .shiny-notification-content').innerHTML = '<div class="shiny-notification-content-text">replaced one</div>'; }""")
    page.wait_for_timeout(300)
    seen = page.evaluate("() => window.__seenNotices")
    assert [sum(w in t for t in seen) for w in ("whole one", "late one", "replaced one")] == [1, 1, 1], seen
