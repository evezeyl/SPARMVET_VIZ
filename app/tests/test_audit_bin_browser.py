"""The bin of an audit step, in the browser: a step written at the place another step made keeps that step in place (FROM-ONEPLOT-TRIAL, review of the bin; D-0817, D-0102).

The steps of the review: a filter at T1, a drop of one column "Only per year" (the audit makes the place `T2:audit_for_per_year`), a condition written AT that made place. The bin of the drop is
refused with one sentence and nothing changes (the three cards stay, the tables are still built); the bin of the later condition goes first, and then the drop can go.

Mutation index (seen failing): MUTATION BB1 `removal_refusal` returns None (the first bin removes the drop and the later step is an orphan: the tables show an error).

# @deps
# consumes: app/handlers/audit_stack.py (the bin), app/tests/test_shiny_step_order.py (the staged app and its helpers)
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_bin_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import add_condition_step, show_place
from app.tests.test_shiny_smoke import _open_filters_panel, _wait_shiny
from app.tests.test_shiny_step_order import _drop_step, _filter_step, _start, staged_app   # noqa: F401 (the fixture)

MADE = "T2:audit_for_per_year"


def _bins(page: Page):
    return page.locator("#audit_nodes_tier3 [id^='t3_delete_']")


def _bin_of(page: Page, label: str):
    card = page.locator("#audit_nodes_tier3 .audit-node-tier3").filter(has_text=label).first
    return card.locator("button[id^='t3_delete_']").first


def test_the_bin_of_the_step_that_made_a_place_is_refused_while_a_step_is_written_there(page: Page, staged_app):
    _start(page, staged_app)
    _filter_step(page, 1)
    _drop_step(page, 2)
    show_place(page, MADE, keep_chosen=False)
    _open_filters_panel(page)
    add_condition_step(page, "year", "ne", 2000, "year 2000 is not needed", expected_places=1)
    expect(_bins(page)).to_have_count(3, timeout=15_000)

    _bin_of(page, "Drop Column").click()
    _wait_shiny(page, 60_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("was not removed", timeout=20_000)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Remove that step first")
    expect(_bins(page)).to_have_count(3)
    assert "cannot be built" not in page.locator("#home_data_preview").inner_text()   # the tables still build: nothing was removed
    show_place(page, "T1:t", keep_chosen=False)
    expect(page.locator("#home_data_preview thead")).to_contain_text("score")       # the shared table keeps its column

    show_place(page, MADE, keep_chosen=False)
    expect(_bins(page)).to_have_count(3, timeout=15_000)
    _bin_of(page, "2000").click()                                                      # the later condition goes first
    _wait_shiny(page, 60_000)
    expect(_bins(page)).to_have_count(2, timeout=15_000)
    _bin_of(page, "Drop Column").click()                                               # and now the drop can go
    _wait_shiny(page, 60_000)
    expect(_bins(page)).to_have_count(1, timeout=15_000)
    assert "cannot be built" not in page.locator("#home_data_preview").inner_text()
