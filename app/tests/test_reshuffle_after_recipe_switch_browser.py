"""RESHUFFLE-AFTER-RECIPE-SWITCH: a click on "Reshuffle arrangement" or "Remove the pinned seed" made just after a change of recipe writes nothing into the recipe that is opening.

Two recipes with the same plot id (D-0771, D-1168): the demo and a copy of it. In one browser task the recipe box is changed to the copy and the button of the demo's plot, still on
the page, is clicked: the app processes the choice first and the click after it, as for a user who clicks before the page has been drawn again.

What the design expects (D-0561): the click was made on the demo's plot, so nothing is written for the copy (its plot shows its own seed, not a pinned one), nothing is written into the
session of the demo after the view left it (its pin, or its absence, is as it was), and one line says that the click was not done.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_reshuffle_after_recipe_switch_browser.py -q
"""
import re
import shutil

import pytest
from playwright.sync_api import Page, expect

from app.tests.browser_view import set_mode
from app.tests.conftest import browser  # noqa: F401
from app.tests.example_data_page import auto_continue
from app.tests.test_shiny_seed_places import (BRINGS_ITS_OWN, LOCAL, PID, SHINY_WAIT_MS, open_phenotype_plot, running_app, seed_line, settle, staged_deployment)
from app.tests.test_shiny_smoke import _navigate_to_phenotype_plot, _wait_shiny

DEMO, COPY = "1_test_data_ST22_dummy", "2_copy_of_the_demo"
NOT_APPLIED = "was not done for the plot"
OPENING_WAIT_MS = 240_000
PINNED = re.compile(r"seed \d+, pinned in the audit Remove the pinned seed")
OWN = "seed 0, default (nothing written in the recipe)"


def _with_a_copy_of_the_demo(tmp_path) -> str:
    deployment = staged_deployment(LOCAL, BRINGS_ITS_OWN, tmp_path)
    recipes = tmp_path / "recipes"
    text = (recipes / f"{DEMO}.yaml").read_text()
    assert text.startswith(f"id: {DEMO}\n")
    (recipes / f"{COPY}.yaml").write_text(text.replace(f"id: {DEMO}\n", f"id: {COPY}\n", 1))
    data = (recipes / f"{DEMO}.data.yaml").read_text()
    (recipes / f"{COPY}.data.yaml").write_text(data.replace(f"recipe_id: {DEMO}", f"recipe_id: {COPY}"))
    return deployment


def _choose_and_click(page: Page, recipe: str, button_id: str) -> None:
    """The choice of the recipe and the click on the button that is on the page, in one task of the browser."""
    page.evaluate("""([recipe, button]) => {
        const element = document.getElementById(button);
        const box = document.getElementById('data_analysis_recipe_id');
        box.value = recipe;
        box.dispatchEvent(new Event('change', {bubbles: true}));
        element.click();
    }""", [recipe, button_id])


def _open_the_plot_again(page: Page) -> None:
    _wait_shiny(page, SHINY_WAIT_MS)
    # WHY: the mode control is off the page while a recipe opens, and the first opening of the copy draws all its plots (about 50 s measured, the same before and after the open
    # recipe became one value). `set_mode` gives the control 30 s once the page is quiet, and a wait for quiet can pass before the app has begun to work.
    expect(page.locator("#home_mode input[value=exploration]")).to_be_attached(timeout=OPENING_WAIT_MS)
    set_mode(page, "exploration", wait_timeout=SHINY_WAIT_MS)
    _navigate_to_phenotype_plot(page)
    set_mode(page, "audit", wait_timeout=SHINY_WAIT_MS)
    expect(page.locator(f"#plot_group_{PID}")).to_be_visible(timeout=SHINY_WAIT_MS)
    settle(page, f"plot_group_{PID}")


@pytest.mark.parametrize("button", ["reshuffle", "unpin"])
def test_a_click_made_just_after_a_change_of_recipe_writes_nothing_and_says_so(browser, tmp_path, button):
    with running_app("qa", _with_a_copy_of_the_demo(tmp_path), tmp_path) as url:
        page = browser.new_page()
        auto_continue(page)
        try:
            open_phenotype_plot(page, url, choose_recipe=True)
            # the copy is opened once first, so that its plot is drawn quickly and both recipes have their session
            page.locator("#data_analysis_recipe_id").select_option(COPY)
            _open_the_plot_again(page)
            assert seed_line(page) == OWN
            if button == "unpin":      # the copy holds a pin of its own, which the click made on the demo's plot must not remove
                page.locator(f"#plot_reshuffle_btn_{PID}").click()
                expect(page.locator(f"#plot_unpin_btn_{PID}")).to_be_visible(timeout=30_000)
                copy_line = seed_line(page)
                assert PINNED.fullmatch(copy_line), copy_line
            page.locator("#data_analysis_recipe_id").select_option(DEMO)
            _open_the_plot_again(page)
            if button == "unpin":
                page.locator(f"#plot_reshuffle_btn_{PID}").click()
                expect(page.locator(f"#plot_unpin_btn_{PID}")).to_be_visible(timeout=30_000)
                settle(page, f"plot_group_{PID}")
            demo_line = seed_line(page)
            clicked = f"plot_{'reshuffle' if button == 'reshuffle' else 'unpin'}_btn_{PID}"
            expect(page.locator(f"#{clicked}")).to_be_visible(timeout=30_000)
            _choose_and_click(page, COPY, clicked)
            try:      # read now (the line of a result goes after a while); judged after what was written
                expect(page.locator(".shiny-notification", has_text=NOT_APPLIED)).to_have_count(1, timeout=30_000)
                said = True
            except AssertionError:
                said = False
            _open_the_plot_again(page)
            expected_copy = OWN if button == "reshuffle" else copy_line
            assert seed_line(page) == expected_copy, "the click made on the demo's plot wrote into the copy"
            page.locator("#data_analysis_recipe_id").select_option(DEMO)
            _open_the_plot_again(page)
            assert seed_line(page) == demo_line, "the click that was not done changed the demo"
            assert said, "nothing said that the click was not done"
        finally:
            page.close()
