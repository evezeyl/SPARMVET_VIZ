"""Item 636 in the app: the recipe's guide is changed after a session was made; the user of that session is told and can read the other one, and the session's own stays on the page.

What the design expects (stated before the run), on the demo recipe in a scratch recipes folder with its example data:
1. a session is made with the guide "text one"; the line under "?Recipe guide" says nothing of a newer guide;
2. the guide beside the template is changed; the page is loaded again and the session continued: the line says the recipe has a newer guide, the page shows "text one", and the fold "Read the other
   guide" holds "text two" and the recipe version it was written for;
3. the session's own guide file is unchanged.

Run: PYTHONPATH=.:$(ls -d $PWD/libs/*/src | paste -sd:) SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_recipe_guide_newer_browser.py -q
"""
from __future__ import annotations

import os

import yaml
from playwright.sync_api import Page, expect

from app.tests.listed_data import copy_recipes
from app.tests.test_home_no_recipe_at_start_browser import REPO, _App
from app.tests.test_shiny_smoke import OPENING_WAIT_MS, _open_app, _wait_shiny

ANSWERS_THE_SESSION_LIST = True

RECIPE = "1_test_data_ST22_dummy"
ONE = b"Written for recipe version: 1\n\n## What this shows\ntext one\n"
TWO = b"Written for recipe version: 9\n\n## What this shows\ntext two, improved\n"


def _choose(page: Page) -> None:
    page.wait_for_function("() => document.querySelector('#data_analysis_recipe_id option')", timeout=60_000)
    if page.locator("#data_analysis_recipe_id").input_value() != RECIPE:
        page.locator("#data_analysis_recipe_id").select_option(RECIPE)


def test_the_user_of_an_older_session_is_told_of_the_newer_guide_and_reads_it(page: Page, tmp_path):
    user, recipes = tmp_path / "user", tmp_path / "recipes"
    user.mkdir()
    copy_recipes(REPO / "testing" / "recipes", recipes)
    guide = recipes / f"{RECIPE}_readme.md"
    guide.write_bytes(ONE)
    dep = yaml.safe_load((REPO / "testing/deployments/202612_demo_deployment.yaml").read_text())
    dep["locations"]["user_data"] = str(user)          # never USER_DIRECTORY
    dep["locations"]["data_analysis_recipes"] = str(recipes)
    path = tmp_path / "dep.yaml"
    path.write_text(yaml.safe_dump(dep))
    with _App(path, tmp_path) as app:
        _open_app(page, app.url)
        _choose(page)
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)      # the example data question is answered by the harness
        _wait_shiny(page, OPENING_WAIT_MS)
        expect(page.locator("#recipe_guide_status_ui")).not_to_contain_text("newer guide")
        kept = next(p for p in (user / "SPARMVET-VIZ_APP" / "sessions").rglob(guide.name))
        assert kept.read_bytes() == ONE

        guide.write_bytes(TWO)
        page.reload()
        _choose(page)
        page.wait_for_selector(".spv-session-list-continue", timeout=60_000)
        page.locator(".spv-session-list-continue").first.click()
        page.wait_for_selector("#home_groups_nav .nav-link", timeout=OPENING_WAIT_MS)
        _wait_shiny(page, OPENING_WAIT_MS)
        expect(page.locator("#recipe_guide_status_ui")).to_contain_text("The recipe has a newer guide", timeout=60_000)
        page.locator("#btn_recipe_guide").click()
        card = page.locator("#recipe_guide_panel_ui")
        expect(card).to_contain_text("text one", timeout=60_000)
        fold = card.locator("details.spv-guide-newer")
        expect(fold).not_to_have_attribute("open", "")
        fold.locator("summary").click()
        expect(fold).to_contain_text("text two, improved")
        expect(fold).to_contain_text("Written for recipe version 9.")
        if os.environ.get("SPARMVET_PICTURES"):
            page.set_viewport_size({"width": 1400, "height": 900})
            page.wait_for_timeout(1500)
            page.screenshot(path=os.path.join(os.environ["SPARMVET_PICTURES"], "newer_guide.png"))
        assert kept.read_bytes() == ONE
