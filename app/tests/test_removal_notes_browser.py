"""The demo case of items 615, 628 and 651 in the browser: "plasmid name equals IncX1" is tried at the PlasmidFinder table. Before "Confirm and add" the box says how many samples the figure of
plasmid counts would no longer count and how many removed lines had no value; after it the "Samples" box says the same without "would", with a warning on the closed box. The expected numbers
come from the recipe's own table, never typed in.

Run:
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_removal_notes_browser.py -q

# @deps
# consumes: app/modules/removal_facts.py, app/handlers/trial_handlers.py (the box of the trial), app/handlers/audit_stack.py (the "Samples" box), app/tests/test_audit_add_browser.py (the helpers)
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
import polars as pl
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_mode, set_view, show_place, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_audit_add_browser import ADD, reason_box, remove_every_step
from app.tests.test_audit_try_browser import NEEDS_AUDIT, build_list_condition, press_try, ready, tables, world  # noqa: F401

PLACE = "T1:PlasmidFinder_with_metadata"


@NEEDS_AUDIT
def test_the_demo_condition_tells_the_samples_lost_before_and_after_the_add(ready: Page, world):
    page = ready
    table = world.original_place(PLACE).collect()
    every = set(table["sample_id"].drop_nulls().to_list())
    with_x = set(table.filter(pl.col("plasmid_name") == "IncX1")["sample_id"].to_list())
    lost, empty = len(every) - len(with_x), table["plasmid_name"].null_count()
    assert lost and empty
    set_mode(page, "audit")
    set_view(page, "T3")
    for clear in page.locator("#lineage_root .spv-lin-clear").all():
        clear.click()
    wait_shiny(page)
    show_place(page, PLACE)
    build_list_condition(page, "plasmid_name", "eq", "IncX1")
    press_try(page)
    wait_shiny(page, 120_000)
    trial = page.locator(".spv-trial-entry .spv-trial-removal")
    expect(trial).to_contain_text(f"{lost} of {len(every)} samples would no longer be counted in:", timeout=60_000)
    expect(trial).to_contain_text(f"{empty} removed lines have no value in plasmid_name")
    expect(page.locator(ADD)).to_be_disabled()      # said before the reason and the add
    reason_box(page).fill("demo case")
    reason_box(page).press("Tab")
    wait_shiny(page)
    expect(page.locator(ADD)).to_be_enabled(timeout=15_000)
    try:
        page.locator(ADD).click()
        wait_shiny(page, 120_000)
        box = page.locator("#audit_sidebar details[data-fold='samples']")
        expect(box.locator("> summary")).to_contain_text(f"{lost} samples no longer counted in", timeout=60_000)
        box.locator("> summary").click()
        expect(box).to_contain_text(f"{lost} of {len(every)} samples are no longer counted in:")
        expect(box.locator(".spv-trial-removal")).not_to_contain_text("would")
    finally:
        remove_every_step(page)
