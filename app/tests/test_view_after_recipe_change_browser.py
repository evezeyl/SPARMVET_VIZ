"""After a change of recipe HOME reads nothing by a place or a plot of the recipe left behind (RESTORE-STALE-PLACE).

The server has the new recipe before the page sends the new plot tab and the new data choice. In that moment the readers read the first plot of the new recipe, so the data choice
must be offered for that same plot: otherwise the place chosen in the old recipe was looked for in the new one, a red "Processing issues" line never ended and went into the report of
an export as an error.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_view_after_recipe_change_browser.py -q
"""
from playwright.sync_api import Page, expect

from app.tests.browser_view import open_export_panel, set_mode, wait_shiny
from app.tests.test_export_download import _download
from app.tests.test_home_no_recipe_at_start_browser import _App, _deployment
from app.tests.test_shiny_smoke import _choose_recipe, _open_app


WITH_A_NAMED_PLACE = "cgmlst_hamming"       # its first plot starts on a named T3, which no other recipe has
OTHER = "3_test_no_joins"


def _chosen(page: Page) -> str:
    return page.evaluate("() => (document.querySelector('#data_view input:checked') || {}).value || ''")


def _settled(page: Page) -> None:
    wait_shiny(page, 120_000)
    page.wait_for_timeout(1_500)      # the page sends the new tab and the new choice after the first flush
    wait_shiny(page, 120_000)


def test_no_reader_looks_for_a_place_or_a_plot_of_the_recipe_left_behind(page: Page, tmp_path):
    deployment, _user = _deployment(tmp_path, "testing/recipes/")
    app = _App(deployment, tmp_path)
    with app:
        _open_app(page, app.url)
        _choose_recipe(page, WITH_A_NAMED_PLACE)
        _settled(page)
        assert _chosen(page).startswith("T3:"), _chosen(page)          # the case needs a named place to be chosen
        _choose_recipe(page, OTHER)
        _settled(page)
        assert not _chosen(page).startswith("T3:"), _chosen(page)
        # the Source choice asks which source tables feed the open plot: the plot of the recipe left is none of them
        _choose_recipe(page, WITH_A_NAMED_PLACE)
        _settled(page)
        page.locator("#data_view input[value=SRC]").check()
        expect(page.locator("#source_table")).to_be_attached(timeout=60_000)
        _settled(page)
        _choose_recipe(page, OTHER)
        _settled(page)
        assert _chosen(page) == "SRC"
        expect(page.locator("#source_table")).to_be_attached(timeout=60_000)
        # a second change directly after the first, without waiting for the page to answer the first
        page.locator("#data_view input[value=T1]").check()
        _settled(page)
        _choose_recipe(page, WITH_A_NAMED_PLACE)
        page.locator("#data_analysis_recipe_id").select_option(OTHER)
        page.locator("#data_analysis_recipe_id").select_option(WITH_A_NAMED_PLACE)
        _settled(page)
        _choose_recipe(page, OTHER)
        _settled(page)
        # Audit mode: the table shown follows "Path of the data", not the data choice
        set_mode(page, "audit", 60_000)
        _settled(page)
        _choose_recipe(page, WITH_A_NAMED_PLACE)
        _settled(page)
        _choose_recipe(page, OTHER)
        _settled(page)

        open_export_panel(page)
        bundle = _download(page)
        [report] = [n for n in bundle.namelist() if n.endswith("report.qmd")]
        text = bundle.read(report).decode()
        assert "not a place" not in text and "Processing Issues During Session" not in text, text[text.find("Processing Issues"):][:1500]
    log = app.log.read_text()
    bad = [line for line in log.splitlines() if "not a place" in line or "is not in the graph" in line or "RecipeGraph" in line or "KeyError" in line]
    assert not bad, "\n".join(bad[:20])
