"""Item 307, in the browser: a step for ONE plot moves the page to the place the audit made for it, and ONE line says why (D-1514, D-1612).

Run alone (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py --memory-max 4G -- ./.venv/bin/python -m pytest app/tests/test_jump_line_browser.py -q

# @deps
# consumes: app/handlers/trial_handlers.py (_follow_made_place), app/modules/audit_add.py (jump_notice), app/tests/test_step_reach_browser.py (fixtures)
# doc: .claude/design/spaces/HOME.md (the place the audit made)
# @end_deps

Mutation index (seen failing): MUTATION J1 `_follow_made_place` does not call `_notify` -> the line is missing.
"""
from playwright.sync_api import expect

from app.tests.browser_view import add_to_pipeline, show_place, stage_condition, try_staged, wait_shiny
from app.tests.test_step_reach_browser import NEEDS_AUDIT, SHARED, a_country, ready  # noqa: F401

JUMP = "Now showing the place of this plot"


@NEEDS_AUDIT
def test_a_step_for_one_plot_moves_the_page_and_one_line_says_why(ready, a_country):  # noqa: F811
    page = ready
    show_place(page, SHARED, keep_chosen=False)
    expect(page.locator("#step_reach")).to_be_visible(timeout=30_000)
    page.locator("#step_reach").select_option(index=1)
    wait_shiny(page)
    stage_condition(page, "country", "ne", a_country)
    try_staged(page)
    band_before = page.locator(".spv-shown-band").first.inner_text()
    add_to_pipeline(page, "one plot, for the test")
    wait_shiny(page)
    panel = page.locator("#shiny-notification-panel")
    expect(panel).to_contain_text(JUMP, timeout=30_000)
    assert panel.inner_text().count(JUMP) == 1
    expect(panel).to_contain_text("Step added to the audit pipeline", timeout=5_000)      # the line keeps what the add said
    assert page.locator(".spv-shown-band").first.inner_text() != band_before              # the place shown changed
    for b in page.locator("[id^='t3_delete_']").all():       # leave the page as it was found
        b.click()
        wait_shiny(page)
