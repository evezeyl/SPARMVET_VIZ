"""Browser test of the export of a recipe with a figure that fails (items 668, 669): the window names the figure and nothing is written, also on a second press.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_complete_run_browser.py -q
"""
import yaml
from playwright.sync_api import Page, expect

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_home_opening import _bad_figure
from app.tests.test_blueprint_screen_browser import FOLDER as BLUEPRINT_FOLDER, _wait, screen_app  # noqa: F401 - the app and its folder


def test_a_figure_that_fails_is_named_in_the_window_and_nothing_is_exported(page: Page, screen_app, tmp_path):  # noqa: F811
    source = write_source(tmp_path / "src", CLEAN)
    raw = yaml.safe_load(source.read_text())
    _bad_figure(raw)
    source.write_text(yaml.safe_dump(raw, sort_keys=False))
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new")
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    if page.locator("#bp-import_outside").count():
        page.click("#bp-import_outside")
        _wait(page)
    page.click("#bp-export_home_open")
    _wait(page)
    expect(page.locator("#bp-export_home_note")).to_contain_text("Data files that will be copied")
    page.check("#bp-export_no_data")
    expect(page.locator("#bp-export_home_note")).to_contain_text("none is copied")
    expect(page.locator("#bp-export_home_note")).not_to_contain_text("will be copied")
    page.uncheck("#bp-export_no_data")
    out = tmp_path / "for_home"
    page.fill("#bp-export_home_target", str(out))
    for _ in range(2):
        page.click("#bp-export_home_do")
        _wait(page)
        expect(page.locator("#bp-export_run")).to_contain_text("1 figure failed", timeout=60000)
        assert not out.exists() or not list(out.iterdir())
    page.click("#bp-export_run button")
    _wait(page)
    expect(page.locator(".spv-bp-chosen")).to_be_visible()
