"""The plot preview of BLUEPRINT on a screen with a scale factor, after the window is resized, in a browser (qa app features).

Shiny sets the size and the dpi of the figure it is given, and takes the dpi it finds on the figure as the dpi the author wanted. A figure handed to it a second time therefore grew
at every resize on a screen with scale factor 2, until the text covered the picture. A picture drawn after two resizes must equal the first picture of the same size.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_preview_resize_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/screen.py
# @end_deps
"""
from pathlib import Path

from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.conftest import own_run_folder

REPO = Path(__file__).resolve().parents[2]
BLUEPRINT_FOLDER = own_run_folder("blueprint_state")      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only
WIDE, NARROW = {"width": 1400, "height": 900}, {"width": 1000, "height": 900}

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(1000)      # a resize is reported after a short pause of the browser


def _picture(page: Page, other_than: str | None = None) -> str:
    """The picture of the plot as the page shows it (a data URL that holds its pixels); `other_than` waits until it has changed."""
    if other_than is not None:
        page.wait_for_function("before => document.querySelector('#bp-plot_figure img')?.src !== before", arg=other_than, timeout=60000)
    _wait(page)
    return page.locator("#bp-plot_figure img").get_attribute("src")


def test_the_preview_is_the_same_picture_after_two_resizes_on_a_scaled_screen(browser, screen_app):
    context = browser.new_context(device_scale_factor=2, viewport=WIDE)
    try:
        page = context.new_page()
        page.goto(screen_app.url)
        page.wait_for_selector("#bp-start_new")
        page.fill("#bp-import_path", str(REPO / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"))
        page.click("#bp-do_import")
        expect(page.locator(".spv-bp-tree")).to_contain_text("Summary_quality", timeout=60000)
        _wait(page)
        page.click("button:has-text('qc_reads_horizontal_barplot')")
        _wait(page)
        page.click("a[data-value='Plot']")
        expect(page.locator("#bp-plot_figure img")).to_be_visible(timeout=60000)
        first = _picture(page)
        page.set_viewport_size(NARROW)
        narrow = _picture(page, other_than=first)
        page.set_viewport_size(WIDE)
        again = _picture(page, other_than=narrow)
        assert again == first, "the picture drawn after two resizes differs from the first picture of the same size"
        page.set_viewport_size(NARROW)
        assert _picture(page, other_than=again) == narrow
    finally:
        context.close()
