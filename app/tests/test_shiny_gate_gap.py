"""GATE-GAP-1 in the browser: a recipe that fails the load gate after the app started is not used by HOME.

Three ways to break the recipe, one test each:
  1. through Blueprint's save (a step), then HOME;
  2. behind the app's back (a file edited on disk, no Blueprint save): there is no periodic check (D-0768), so the app looks again when the user opens HOME
     again (here: the page is reloaded); the recipe is then left out of the list and, being the named one, HOME opens on the empty choice and shows its error (D-0767);
  3. with a hidden selector (pipeline-static): HOME says the recipe is not available and shows nothing of it; the export
     is refused with a plain EXPORT_NOT_CREATED.txt, for a missing include and for a YAML syntax error.

The recipe is a staged copy (`app/tests/gate_stage.py`, removed at the end): no shipped file changes. Its label is unique, so
"nothing of it is shown" is checked on the text of the page.
Run under qa: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_gate_gap.py -q
Browser tests: about 3 minutes.
"""
import io
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

from app.tests import gate_stage as g
from app.tests.gate_stage import wait_shiny


def _open_home(page: Page, url: str):
    page.goto(url)
    page.wait_for_selector("#sidebar_nav", timeout=60_000)
    wait_shiny(page, timeout=120_000)


def _first_check_has_run(page: Page):
    """Wait until the app's first gate check has certainly run (`_check_gate`, `app/handlers/recipe_gate_handlers.py`): it runs when the selector's first value reaches the server.

    The page shows the selector long before that value is sent when the machine is loaded, so the selector alone proves nothing. The proof: (1) the client holds
    the selector's value (so it is sent, and the web socket keeps the order of what is sent); (2) a click on another user space is answered by the server (the
    selector leaves the page), and the server handled that message after the selector's value; the same check also reads the choice of the user space, so it ran
    for that click too. Then the page goes back to HOME. After this a file changed on disk is noticed only when the user opens HOME again (D-0768)."""
    page.wait_for_function("() => { const v = window.Shiny && Shiny.shinyapp && Shiny.shinyapp.$inputValues['data_analysis_recipe_id']; return typeof v === 'string' && v !== ''; }",
                           timeout=60_000)
    nav = page.locator("#sidebar_nav")
    nav.get_by_role("tab", name="Gallery", exact=True).click()
    page.wait_for_selector("#data_analysis_recipe_id", state="detached", timeout=60_000)
    nav.get_by_role("tab", name="Home", exact=True).click()
    page.wait_for_selector("#data_analysis_recipe_id", timeout=60_000)
    wait_shiny(page, timeout=120_000)


def test_a_recipe_edited_on_disk_is_dropped_from_the_selector_when_home_is_opened_again_and_comes_back(page: Page, tmp_path):
    """No Blueprint save here and no poll (D-0768): the check is made when the user opens HOME again."""
    with g.running_app(tmp_path) as (url, log):
        _open_home(page, url)
        page.wait_for_function("() => document.querySelector('#data_analysis_recipe_id') !== null", timeout=30_000)
        assert g.selector_value(page) == g.STAGE
        _first_check_has_run(page)
        assert g.selector_value(page) == g.STAGE
        for kind in ("missing_include", "yaml_syntax"):
            good = g.break_on_disk(kind)
            page.wait_for_timeout(5_000)      # nothing happens by itself (no poll): the page still shows the recipe it opened
            assert g.selector_value(page) == g.STAGE, kind
            page.reload()
            _open_home(page, url)
            page.wait_for_function("() => document.querySelector('#data_analysis_recipe_id') !== null", timeout=30_000)
            assert g.STAGE not in g.selector_options(page), kind
            assert g.selector_value(page) == "", kind                  # D-0767: the named recipe has a bug: the empty choice, no other recipe
            sidebar = page.locator("#nav_sidebar")
            expect(sidebar).to_contain_text(g.STAGE, timeout=15_000)
            expect(sidebar).to_contain_text("unavailable", timeout=15_000)
            failure = page.locator("#home_named_recipe_failure")
            expect(failure).to_contain_text(g.STAGE, timeout=30_000)
            expect(failure).to_contain_text("failed its checks")
            assert g.LABEL not in page.locator("body").inner_text(), f"{kind}: something of the failing recipe is still shown"
            g.repair(good)
            page.reload()
            _open_home(page, url)
            page.wait_for_function(f"() => Array.from(document.querySelectorAll('#data_analysis_recipe_id option')).some(o => o.value == '{g.STAGE}')",
                                   timeout=30_000)
            assert g.selector_value(page) == g.STAGE, kind             # the named recipe passes again: it opens first, as it does at start
            wait_shiny(page, timeout=120_000)
            expect(page.locator("body")).to_contain_text(g.LABEL, timeout=60_000)
    assert g.server_errors(log) == [], g.server_errors(log)


def test_with_a_hidden_selector_home_says_the_recipe_is_not_available_and_the_export_is_refused(page: Page, tmp_path):
    with g.running_app(tmp_path, features="pipeline-static") as (url, log):
        _open_home(page, url)
        page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=120_000)
        assert page.locator("#data_analysis_recipe_id").count() == 0  # the control: there is no selector, the recipe is named
        for kind in ("missing_include", "yaml_syntax"):
            good = g.break_on_disk(kind)
            page.reload()                       # no poll (D-0768): HOME looks again when it is opened again
            _open_home(page, url)
            panel = page.locator("#dynamic_tabs .alert", has_text="This data analysis recipe is not available")
            expect(panel).to_be_visible(timeout=15_000)
            expect(panel).to_contain_text(g.STAGE)
            expect(panel).to_contain_text("does not use it")
            assert g.theater_shows_content_of_a_recipe(page) == {"tabs": 0, "tables": 0, "plots": 0}, kind
            assert g.LABEL not in page.locator("body").inner_text(), kind

            # the export says so plainly instead of failing
            if not page.locator("#export_bundle_download").is_visible():
                page.locator("#nav_accordion").get_by_text("Reproducibility bundle", exact=True).first.click()
                wait_shiny(page)
            with page.expect_download(timeout=60_000) as info:
                page.locator("#export_bundle_download").click()
            z = zipfile.ZipFile(io.BytesIO(Path(info.value.path()).read_bytes()))
            refused = [n for n in z.namelist() if n.endswith("EXPORT_NOT_CREATED.txt")]
            assert refused and len(z.namelist()) == 1, (kind, z.namelist())
            text = z.read(refused[0]).decode()
            assert g.STAGE in text and "not available" in text and "nothing was exported" in text.lower(), text

            g.repair(good)
            page.reload()
            _open_home(page, url)
            expect(page.locator("#dynamic_tabs .nav-link").first).to_be_visible(timeout=60_000)
            assert page.locator("#dynamic_tabs .alert", has_text="not available").count() == 0
    assert g.server_errors(log) == [], g.server_errors(log)
