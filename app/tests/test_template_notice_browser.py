"""The template changed: the notice and its two buttons, in a real browser (slice W7; D-0954, D-0958, D-0979, D-0999, D-1028).

The scene is made without editing any template of the app (as `test_session_copy_browser.py`): a session of the demo template on its real data is SEEDED as one made on an OLDER version of the
template (a copy in a temporary folder whose first group has another name), so the template on disk is "edited since". The headless rules are in `test_template_notice.py`.

What the test checks, in the browser:
- choosing the template shows ONE notice with the template's name, the day, the parts that differ, and the two buttons; the session runs its own copy meanwhile;
- "Keep my copy": the notice goes, and the register holds one new event `template_kept` and nothing else of it changed; after a page reload the notice is not there either;
- "Start a new session on the new template": the question names the old session and its audit steps; Cancel changes nothing (the register file is byte-equal, the notice stays); the yes deletes the
  old session and the view runs the template as it is now (the group of the template, not the group of the old copy), with a new session of its own and no audit steps.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_template_notice_browser.py -q
"""
import shutil

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_mode
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_session_copy_browser import _LAUNCH_APP_FEATURES, _an_older_version, _group_tabs, COPY_GROUP, DEMO, DISK_GROUP
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny


def _seed_older(sm, tmp_path, label: str, steps: bool = False) -> str:
    """A session of the demo template on its real data whose copy is the older version (with `steps`: three saved audit steps at two places)."""
    from app.tests.real_data_identity import real_files, seed_register
    nodes = None
    if steps:
        nodes = [{"id": f"w7_{i}", "node_type": "filter_row", "place": place, "params": {"column": "x", "op": "eq", "value": 1}, "reason": "test", "active": True}
                 for i, place in enumerate(["T1:Quality_metrics", "T1:Quality_metrics", "T3:hits_no_hit_labelled"])]
    return seed_register(sm, DEMO, real_files(DEMO), label=label, steps=nodes, template=_an_older_version(tmp_path / f"older_{label}"), kept=real_files(DEMO))


def _cleanup(sm, before: set) -> None:
    """Remove every session this test made or seeded (the app makes a new one for the new template)."""
    for sid in {s["session_id"] for s in sm.list_all_sessions()} - before:
        shutil.rmtree(sm.root / sid, ignore_errors=True)


ANSWERS_THE_SESSION_LIST = True      # D-1058: HOME lists the sessions of a template and opens none by itself; this module clicks the list by hand (example_data_page.py)
pytestmark = pytest.mark.usefixtures("no_stored_sessions")   # shared per-test fixture of conftest.py (a session is one template on one main data, D-0999)


def _wait_for_group(page: Page, group: str) -> None:
    """Wait until a group tab with this name is drawn (the notice and the tabs are separate outputs: the notice may be there a moment before the tabs)."""
    page.wait_for_function("(g) => [...document.querySelectorAll('#home_groups_nav .nav-link')].some(e => e.textContent.includes(g))", arg=group, timeout=60_000)


def _restore_old(page: Page, sid: str) -> None:
    """D-1062: opening the template as it is now makes a NEW session beside the older one; the user brings the older session back with Restore in the session list, and its notice comes first."""
    button = page.locator(f"button[id^='session_restore_'][id*='{sid}']")
    if button.count() == 0 or not button.first.is_visible():
        page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
        _wait_shiny(page)
    expect(button).to_have_count(1, timeout=30_000)
    button.first.click()
    _wait_shiny(page, 60_000)


def _start_new(page: Page) -> None:
    """D-1058: the older session of the template is LISTED and nothing opens by itself; the user starts a new session (the example data question, answered "Continue" by the page, follows)."""
    expect(page.locator("#home_session_list")).to_be_visible(timeout=60_000)
    page.locator("#session_list_new").click()


def _manager():
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    return SessionManager(bootloader.get_location("user_data"))


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="sessions only in interactive app features files")
def test_the_notice_and_keep_my_copy(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules import session_register as sr
    sm = _manager()
    before = {s["session_id"] for s in sm.list_all_sessions()}
    sid = _seed_older(sm, tmp_path, "w7_keep", steps=True)
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        _start_new(page)
        _wait_for_group(page, DISK_GROUP)
        assert page.locator("#home_template_notice").count() == 0, "D-1062: the template as it is now opens its own new session; the older one is not found for it"
        _restore_old(page, sid)
        notice = page.locator("#home_template_notice")
        expect(notice).to_be_visible(timeout=30_000)
        expect(page.locator("#home_template_notice_words")).to_contain_text("has changed since this session took its copy")
        expect(page.locator("#home_template_notice_words")).to_contain_text("Parts that differ:")
        expect(page.locator("#home_template_notice_words")).not_to_contain_text("(data_schemas)")      # D-1705: the keys are in the fold, not in the sentence
        fold = page.locator("#home_template_notice_internal")
        expect(fold.locator("summary")).to_have_text("Internal names")
        assert fold.get_attribute("open") is None, "the fold is closed until the user opens it"
        fold.locator("summary").click()
        expect(fold.locator("li").first).to_contain_text(":")
        expect(page.locator("#template_keep")).to_have_text("Keep my copy")
        expect(page.locator("#template_new_session")).to_have_text("Start a new session on the new template")
        assert page.locator("#home_template_notice button").count() == 2, "two buttons and no update button (D-0958)"
        expect(page.locator("#home_recipe_waiting_data")).to_contain_text("changed since this session took its copy", timeout=30_000)
        assert not any(COPY_GROUP in t or DISK_GROUP in t for t in _group_tabs(page)), "nothing is drawn before the answer (Eve, 2026-12-06)"
        register_before = sm.read_register(sid)
        page.locator("#template_keep").click()
        expect(page.locator("#home_template_notice")).to_have_count(0, timeout=90_000)
        after = sm.read_register(sid)
        assert [e["kind"] for e in after["events"]][-1] == sr.EVENT_TEMPLATE_KEPT and len(after["events"]) == len(register_before["events"]) + 1
        changed = {k for k in set(after) | set(register_before) if after.get(k) != register_before.get(k)}
        # `last_used` has a resolution of one second (utils.timestamps.now_iso): the write may fall in the same second as the one before, so it may be equal; it never goes back
        assert changed in ({"events", "revision"}, {"events", "revision", "last_used"}), changed
        assert after["last_used"] >= register_before["last_used"]
        set_mode(page, "exploration")      # a Restore with audit steps opens Audit mode, which has no group tabs
        _wait_for_group(page, COPY_GROUP)
        assert any(COPY_GROUP in t for t in _group_tabs(page)), "keeping changes what the session shows by nothing"
        # a new page: still not asked again (the answer is in the register)
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        _wait_shiny(page, 60_000)
        expect(page.locator("#home_template_notice")).to_have_count(0)
    finally:
        _cleanup(sm, before)


@pytest.mark.skipif(_LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES, reason="sessions only in interactive app features files")
def test_start_a_new_session_cancel_changes_nothing_and_yes_replaces_the_session(page: Page, shiny_app: ShinyAppProc, tmp_path):
    from app.modules import session_register as sr
    sm = _manager()
    before = {s["session_id"] for s in sm.list_all_sessions()}
    sid = _seed_older(sm, tmp_path, "w7_new", steps=True)
    try:
        _open_app(page, shiny_app.url)
        _choose_recipe(page, DEMO)
        _start_new(page)
        _wait_for_group(page, DISK_GROUP)
        _restore_old(page, sid)
        expect(page.locator("#home_template_notice")).to_be_visible(timeout=30_000)
        register_file = sm.root / sid / sr.REGISTER_FILE
        bytes_before = register_file.read_bytes()
        data_hash_before = sm.read_register(sid)["main_data"]["data_hash"]
        # Cancel
        page.locator("#template_new_session").click()
        question = page.locator("#template_new_session_question")
        expect(question).to_be_visible(timeout=15_000)
        expect(question).to_contain_text("It holds 3 audit steps")
        expect(question).to_contain_text("2 at T1: Quality metrics")
        expect(question).to_contain_text('1 at T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap) (of ResFinder_genes)')      # HOME's name of the place (D-1766)
        expect(page.locator("#template_new_session_data")).to_contain_text("starts with no data")
        page.get_by_role("button", name="Cancel").click()
        _wait_shiny(page)
        assert register_file.read_bytes() == bytes_before and (sm.root / sid).is_dir(), "Cancel changes nothing"
        expect(page.locator("#home_template_notice")).to_be_visible()
        # Yes
        page.locator("#template_new_session").click()
        expect(page.locator("#template_new_session_question")).to_be_visible(timeout=15_000)
        page.locator("#session_start_for_new_template").click()
        _wait_shiny(page, 60_000)
        assert sm.read_register(sid) is not None and (sm.root / sid / sr.REGISTER_FILE).read_bytes() == bytes_before, "the old session stays, unchanged (Eve, 2026-12-06, option a)"
        # the view left the old session; the browser tests answer the example-data question themselves (`example_data_page.auto_continue`), so the data the user "chose" is the SAME
        # example files. Item 633: "Start a new session" makes an EMPTY session also when one of the template as it is now already holds these data (the one the first step above made): a third one
        expect(page.locator("#home_template_notice")).to_have_count(0, timeout=60_000)
        set_mode(page, "exploration", 90_000)      # the new session builds its tables again
        _wait_for_group(page, DISK_GROUP)
        assert any(DISK_GROUP in t for t in _group_tabs(page)), "the template as it is now is drawn, in a new session"
        made = {s["session_id"] for s in sm.list_all_sessions()} - before
        assert sid in made and len(made) == 3, "the old session and the one made first stay, and one new session was made beside them"
        assert (sm.root / sid / sr.REGISTER_FILE).read_bytes() == bytes_before, "the old session is still byte-equal"
    finally:
        _cleanup(sm, before)
