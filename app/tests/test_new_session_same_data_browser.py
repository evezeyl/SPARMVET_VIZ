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
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 - re-exports fixture
from app.tests.browser_view import show_place
from app.tests.test_audit_try_browser import HEATMAP_PLACE, _open_panel, build_condition, press_try
from app.tests.test_shiny_session_restore import OPEN_RECIPE, _RECORD_NOTICES, _seed
from app.tests.test_shiny_smoke import _open_filters_panel, _wait_shiny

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
    """Audit mode, with the right panel filled."""
    page.wait_for_selector("#home_mode input[value=audit]", timeout=120_000)
    if not page.locator("#home_mode input[value=audit]:checked").count():
        page.locator("#home_mode input[value=audit]").check()
    _wait_shiny(page, 120_000)
    page.wait_for_selector("#audit_nodes_tier3 .audit-node-tier2", state="attached", timeout=120_000)      # the recipe lines stand in the folded boxes
    _wait_shiny(page, 120_000)


def _continue(page: Page, session_id: str) -> None:
    page.locator(f".spv-session-list-continue[onclick*=\"{session_id}\"]").click()
    page.wait_for_function("() => [...document.querySelectorAll('.shiny-notification-content-text')].some(e => e.textContent.includes('restored'))", timeout=120_000)
    _wait_shiny(page, 120_000)


OTHER_LISTED = "3_test_no_joins"      # another recipe of the deployment
MARKED = "Made on the data now loaded."


def _no_note(page: Page) -> None:
    """The band says nothing of a restored step: asked after the page is free and again a little later."""
    _wait_shiny(page, 120_000)
    page.wait_for_timeout(3000)
    _wait_shiny(page, 120_000)
    assert APPLIED not in page.locator("body").inner_text()


def _session_panel_restore(page: Page, session_id: str) -> None:
    button = page.locator(f"#session_restore_{session_id}")
    if button.count() == 0 or not button.is_visible():
        page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
        _wait_shiny(page)
    group = page.locator("#session_groups_accordion .accordion-item").filter(has=button).first.locator(".accordion-button")
    if group.count() and group.get_attribute("aria-expanded") != "true":
        group.click()
    button.click()
    _wait_shiny(page, 120_000)


def test_the_note_of_a_restored_session_goes_when_the_view_is_on_a_session_without_that_step(page: Page, shiny_app: ShinyAppProc):
    """Restore of an empty session while on a restored one; and a restored one, another recipe, back, a new session. MUTATION: without the effect that forgets the note -> the first fails."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    a = _seed(sm, "with_step", with_step=True)
    b = _seed(sm, "without_step", with_step=False)
    try:
        _open_list(page, shiny_app.url)
        _continue(page, a)
        _audit_mode(page)
        expect(page.locator("body")).to_contain_text(APPLIED, timeout=120_000)
        _session_panel_restore(page, b)
        _no_note(page)

        _session_panel_restore(page, a)
        _open_list(page, shiny_app.url)
        _continue(page, a)
        _audit_mode(page)
        expect(page.locator("body")).to_contain_text(APPLIED, timeout=120_000)
        for recipe in (OTHER_LISTED, OPEN_RECIPE):
            page.locator("#data_analysis_recipe_id").select_option(recipe)
            page.wait_for_timeout(2000)
            _wait_shiny(page, 120_000)
        page.wait_for_selector("#home_session_list", timeout=120_000)
        page.locator("#session_list_new").click()
        page.wait_for_selector("#home_groups_nav .nav-link, #home_mode input[value=audit]:checked", timeout=180_000)
        _no_note(page)

        _session_panel_restore(page, a)      # back to the restored one with no new save: its step is applied again and the band says so
        expect(page.locator("body")).to_contain_text(APPLIED, timeout=120_000)
    finally:
        for p in list(sm.root.glob("s_*")):
            shutil.rmtree(p)


def test_start_a_new_session_from_the_list_over_other_data_keeps_no_note(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """On a restored session, a Data Import of data that two sessions hold, then "Start a new session" in the list: the new session says nothing of a restored step, the list
    marks the sessions of the loaded data, and the line of the upload claims no session of its own."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register
    sm = SessionManager(bootloader.get_location("user_data"))
    a = _seed(sm, "with_step", with_step=True)
    files = real_files(OPEN_RECIPE)
    source = Path(files["FastP"]["path"])
    other = tmp_path / source.name
    other.write_text("".join(source.read_text().splitlines(True)[:-1]))
    changed = {**files, "FastP": {"path": str(other), "sha256": hashlib.sha256(other.read_bytes()).hexdigest()}}
    for label in ("other_one", "other_two"):
        seed_register(sm, OPEN_RECIPE, changed, label=label, kept=changed)
    try:
        page.add_init_script("document.addEventListener('DOMContentLoaded', " + _RECORD_NOTICES + ");")
        _open_list(page, shiny_app.url)
        _continue(page, a)
        _audit_mode(page)
        expect(page.locator("body")).to_contain_text(APPLIED, timeout=120_000)
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        page.set_input_files("#data_import_multi_upload", [str(other)])
        page.wait_for_selector("#data_import_assign_0", timeout=60_000)
        page.select_option("#data_import_assign_0", "FastP")
        _wait_shiny(page)
        page.locator("#data_import_apply").click()
        page.locator("#data_import_confirm_new_session").click(timeout=90_000)
        rows = page.locator(".spv-session-list-row")
        # the list comes when the app has finished what the click started: it draws every figure of the new data first, for minutes on a busy machine. As the user: the upload's
        # result line, then the end of the work, then the list is there (the long bounds only end a test on a page that never finishes)
        page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('file(s) imported'))", timeout=600_000)
        _wait_shiny(page, 600_000)
        expect(rows).to_have_count(3)
        expect(rows.filter(has_text=MARKED)).to_have_count(2)
        expect(rows.filter(has_text="with_step")).not_to_contain_text(MARKED)
        said = " ".join(page.evaluate("() => window.__seenNotices"))
        assert "Several sessions already hold this data" in said and "is a session of its own" not in said, said
        _no_note(page)
        page.locator("#session_list_new").click()
        expect(rows).to_have_count(0, timeout=180_000)
        _no_note(page)
    finally:
        for p in list(sm.root.glob("s_*")):
            shutil.rmtree(p)


def test_the_list_is_there_for_the_choice_after_a_new_session_was_started_earlier(page: Page, shiny_app: ShinyAppProc, tmp_path):
    """"Start a new session" was used for this template; data that two sessions hold are loaded afterwards: "Choose a session" comes WITH the list it speaks of."""
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    from app.tests.real_data_identity import real_files, seed_register
    sm = SessionManager(bootloader.get_location("user_data"))
    files = real_files(OPEN_RECIPE)
    source = Path(files["FastP"]["path"])
    other = tmp_path / source.name
    other.write_text("".join(source.read_text().splitlines(True)[:-1]))
    changed = {**files, "FastP": {"path": str(other), "sha256": hashlib.sha256(other.read_bytes()).hexdigest()}}
    for label in ("other_one", "other_two"):
        seed_register(sm, OPEN_RECIPE, changed, label=label, kept=changed)
    try:
        _open_list(page, shiny_app.url)
        page.locator("#session_list_new").click()
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=600_000)
        _wait_shiny(page, 600_000)
        page.locator("#nav_accordion").get_by_text("Data Import").first.click()
        page.set_input_files("#data_import_multi_upload", [str(other)])
        page.wait_for_selector("#data_import_assign_0", timeout=60_000)
        page.select_option("#data_import_assign_0", "FastP")
        _wait_shiny(page)
        page.locator("#data_import_apply").click()
        page.locator("#data_import_confirm_new_session").click(timeout=90_000)
        expect(page.locator("#home_choose_session")).to_be_visible(timeout=600_000)
        _wait_shiny(page, 600_000)
        expect(page.locator(".spv-session-list-row").filter(has_text=MARKED)).to_have_count(2, timeout=60_000)
    finally:
        for p in list(sm.root.glob("s_*")):
            shutil.rmtree(p)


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


def test_start_a_new_session_from_the_session_panel_while_one_is_open(page: Page, shiny_app: ShinyAppProc):
    """Item 679: the button of the panel does what the button of the list does. The session left keeps its step; a condition that is being tried keeps
    its reason and is tried again in the new session, added nowhere; the new session has its own copies of the data. MUTATION: no button in the panel -> fails."""
    from app.modules import session_register as sr
    from app.modules.session_manager import SessionManager
    from app.src.bootloader import bootloader
    sm = SessionManager(bootloader.get_location("user_data"))
    a = _seed(sm, "earlier", with_step=True)
    new_ids: list = []
    try:
        page.add_init_script("document.addEventListener('DOMContentLoaded', " + _RECORD_NOTICES + ");")
        _open_list(page, shiny_app.url)
        _continue(page, a)
        _audit_mode(page)
        _open_panel(page)
        show_place(page, HEATMAP_PLACE, keep_chosen=False)
        _open_filters_panel(page)      # the form of the condition is in the Filters panel
        build_condition(page, "identity", "lt", 95.0)
        press_try(page)
        reason = page.locator("input[id^=trial_reason_]")
        reason.fill("a reason not added yet")
        _wait_shiny(page, 60_000)
        before = _tree(sm.root / a)

        page.locator("#nav_accordion .accordion-button").filter(has_text="Session").first.click()
        _wait_shiny(page)
        if os.environ.get("SPARMVET_PICTURES"):
            page.set_viewport_size({"width": 1400, "height": 900})
            page.wait_for_timeout(1500)
            page.screenshot(path=os.path.join(os.environ["SPARMVET_PICTURES"], "session_panel_new_button.png"))
        page.locator("#session_panel_new").click()
        page.wait_for_function("() => (window.__seenNotices || []).some(t => t.includes('Your earlier session is still in the list'))", timeout=180_000)
        _wait_shiny(page, 120_000)
        said = " ".join(page.evaluate("() => window.__seenNotices"))
        assert "it is tried again here" in said and "A session was restored" not in said and "applied or removed" not in said, said
        expect(page.locator("input[id^=trial_reason_]")).to_have_value("a reason not added yet", timeout=60_000)
        _no_note(page)

        new_ids = [p.name for p in sm.root.glob("s_*") if p.name != a and (p / sr.REGISTER_FILE).is_file()]
        assert len(new_ids) == 1, new_ids
        b = sm.read_register(new_ids[0])
        assert b["audits"] == [] and b["main_data"]["data_hash"] == sm.read_register(a)["main_data"]["data_hash"]
        assert _tree(sm.root / a) == before, "the session left is not written"
        assert any(p.suffix == ".tsv" for p in (sm.root / new_ids[0]).rglob("*")), "its own copies of the data"
    finally:
        for key in (a, *new_ids):
            if (sm.root / key).exists():
                shutil.rmtree(sm.root / key)
