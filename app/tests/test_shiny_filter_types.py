"""The HOME filter dialog keeps the real value and shows the type (ADR-104 point 7, Eve 2026-11-14), in the browser.

A table of 600 rows with a whole-number column `year` that the plot uses as a discrete axis; the value 1900 appears only in
the last row (after row 500, the rows the old dialog read).

The plot has to draw (the opening draws every plot and refuses a recipe whose plot cannot be drawn, D-0327), and plotnine cannot put a
discrete scale on a whole-number column: it raises `'RangeDiscrete' object has no attribute 'range'` (also on dev, where HOME showed an
error picture and these tests never looked at the plot). The recipe rule is that a number used as a category is cast (`rules_data_analysis_recipe_structure.md`
section 6), so the plot's own tier-3 steps cast `year` to text; the plot draws from that table. The table of the earlier tiers (the data
choice "Raw (T1)", where these tests read the dialog) still holds `year` as a whole number, and the plot still declares the discrete
axis: that is the case the dialog serves. The dialog:
  - says what the column holds ("year holds whole numbers (Int64).");
  - lists the late value 1900 (the list comes from the whole column);
  - offers "> 1999 and < 2003" on that discrete year, with number boxes, and the filter leaves the right rows;
  - offers the four ends of a range.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_filter_types.py -q
"""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.conftest import own_run_folder
from app.tests.browser_view import set_view, wait_preview_rows
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny
from app.tests.fresh_user_data import ONE_USER
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_named_place, minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_typed_values")
YEARS = [1950 + i % 100 for i in range(599)] + [1900]
# a decimal column on a discrete axis of the plot: the list offers `in`. The last dose is 1e-07 for Python and 1e-7 for Polars, so as text no row matches
DOSES = [0.5 * (1 + i % 3) for i in range(599)] + [0.0000001]
ALL_ROWS = len(YEARS)  # rows of the whole table; the preview shows 100 of them and says "Showing 100 of N rows" (D-0488)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def typed_app():
    """The app on a deployment of its own (a recipe of one table with an integer year on a discrete axis)."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "years.tsv").write_text("sample_id\tyear\tdose\n" + "".join(f"s{i}\t{y}\t{DOSES[i]!r}\n" for i, y in enumerate(YEARS)), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "year": "Int64", "dose": "Float64"}, entity_key="sample_id", label='years')
    schema["description"] = "One row per sample."
    # A number used as a category is cast: the plot reads a named T3 whose step casts `year` to text (D-1425, D-1426: a plot holds no steps). The named T2 before it keeps every row and the
    # whole number, so the earlier tiers (T1 and the named T2, where these tests read the dialog) still hold `year` as a whole number.
    schema["tier2"] = {"all_years": minimal_named_place("T2", "years", [{"action": "modif_filter", "column": "year", "op": "ge", "value": 0, "na": "remove"}], "All years")}
    schema["tier3"] = {"year_as_text": minimal_named_place("T3", "all_years", [{"action": "polars_cast", "columns": ["year", "dose"], "dtype": "String"}], "Year as text")}
    plot = minimal_plot("year_as_text", {"x": "year", "y": "dose"}, [{"name": "plotnine_geom_point", "params": {}}, {"name": "plotnine_scale_x_discrete", "params": {}}, {"name": "plotnine_scale_y_discrete", "params": {}}], label="Samples per year")
    plot["description"] = "Count of samples per year."
    recipe = minimal_recipe("years", label="Years", schemas={"years": schema}, plots={"years_plot": plot})
    recipe["info"]["description"] = "A table with an integer year, for a browser test."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "Years", "description": "The one group."})
    recipe["analysis_groups"] = {"years_group": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "years.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    # W5 (D-0967, D-1022): the recipe names no data file; its example-data file does (the page fixture answers "Continue")
    (recipes / "years.data.yaml").write_text(example_data_text("years", {"years": "../years.tsv"}), encoding="utf-8")
    locations = {"data_analysis_recipes": str(recipes),
                 "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    for key in ("user_data",):
        Path(locations[key]).mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": "years", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(deployment))
    with open(WORK / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port),
                                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(90):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=20)


def _wait_rows(page: Page, n: int) -> None:
    """Wait until the data preview says it holds n rows (its badge, D-0488)."""
    wait_preview_rows(page, n, 15_000)


def _set_number(page: Page, selector: str, value: int) -> None:
    page.locator(selector).fill(str(value))
    page.locator(selector).press("Tab")
    _wait_shiny(page)


def _open_dialog(page: Page, url: str) -> None:
    _open_app(page, url)
    page.locator(".nav-link:has-text('Years')").first.click()
    _wait_shiny(page)
    set_view(page, "T1")   # the table before the plot's own steps: `year` is a whole number there
    _open_filters_panel(page)
    _wait_for_fb_col_option(page, "year")
    page.locator("#fb_col").select_option("year")
    _wait_shiny(page)


def test_the_dialog_shows_the_type_lists_the_late_value_and_compares_on_a_discrete_year(page: Page, typed_app):
    _open_dialog(page, typed_app)
    _wait_rows(page, ALL_ROWS)

    # the type is shown next to the column, in plain words
    expect(page.locator("#fb_col_type")).to_have_text("year holds whole numbers (Int64).", timeout=10_000)

    # the year is a discrete axis: the list operators come first, the comparisons are offered too
    ops = page.locator("#fb_op option").evaluate_all("els => els.map(e => e.value)")
    assert ops == ["in", "not_in", "eq", "ne", "gt", "ge", "lt", "le", "between", "has_value"]

    # 1900 appears only in the last row, after row 500: it is offered and picks that one row
    page.locator("#fb_value-selectized").fill("1900")
    page.keyboard.press("Enter")
    _wait_shiny(page)
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_rows_ui")).to_contain_text("year = 1900", timeout=5_000)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    _wait_rows(page, 1)
    page.locator("#filter_remove_0").click()
    _wait_shiny(page)
    _wait_rows(page, ALL_ROWS)

    # "> 1999 and < 2003" on the discrete year: number boxes, the right rows
    page.locator("#fb_op").select_option("gt")
    _wait_shiny(page)
    expect(page.locator("#fb_value")).to_have_attribute("type", "number", timeout=5_000)
    _set_number(page, "#fb_value", 1999)
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_rows_ui")).to_contain_text("year > 1999", timeout=5_000)
    page.locator("#fb_op").select_option("lt")
    _wait_shiny(page)
    _set_number(page, "#fb_value", 2003)
    page.locator("#filter_add_row").click()
    expect(page.locator("#filter_rows_ui")).to_contain_text("year < 2003", timeout=5_000)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    _wait_rows(page, sum(1 for y in YEARS if 1999 < y < 2003))
    page.locator("#filter_remove_1").click()
    _wait_shiny(page)
    page.locator("#filter_remove_0").click()
    _wait_shiny(page)
    _wait_rows(page, ALL_ROWS)


def test_between_offers_the_four_ends_and_each_gives_its_rows(page: Page, typed_app):
    _open_dialog(page, typed_app)
    page.locator("#fb_op").select_option("between")
    _wait_shiny(page)
    expect(page.locator("input[name=fb_closed]")).to_have_count(4, timeout=10_000)      # the control is drawn again after the operator changes
    labels = page.locator("input[name=fb_closed]").evaluate_all("els => els.map(e => e.value)")
    assert labels == ["both", "left", "right", "none"]
    _set_number(page, "#fb_value_lo", 2000)
    _set_number(page, "#fb_value_hi", 2002)
    expected = {"both": (2000, 2002), "left": (2000, 2001), "right": (2001, 2002), "none": (2001, 2001)}
    for closed, (lo, hi) in expected.items():
        page.locator(f"input[name=fb_closed][value={closed}]").check()
        _wait_shiny(page)
        page.locator("#filter_add_row").click()
        page.locator("#filter_apply").click()
        _wait_shiny(page)
        _wait_rows(page, sum(1 for y in YEARS if lo <= y <= hi))
        page.locator("#filter_remove_0").click()
        _wait_shiny(page)
        _wait_rows(page, ALL_ROWS)


def test_on_a_discrete_year_equal_picks_from_the_list_and_greater_than_uses_the_number_box(page: Page, typed_app):
    """The widget follows the operator: eq and ne use the list, a comparison uses one number box (Eve, 2026-11-14)."""
    _open_dialog(page, typed_app)
    for op in ("eq", "ne", "in", "not_in"):
        page.locator("#fb_op").select_option(op)
        _wait_shiny(page)
        expect(page.locator("#fb_value-selectized")).to_be_visible(timeout=5_000)
        assert page.locator("input#fb_value[type=number]").count() == 0, op
    for op in ("gt", "ge", "lt", "le"):
        page.locator("#fb_op").select_option(op)
        _wait_shiny(page)
        expect(page.locator("input#fb_value[type=number]")).to_be_visible(timeout=5_000)
        assert page.locator("#fb_value-selectized").count() == 0, op


def test_in_compares_the_typed_value_not_its_text(page: Page, typed_app):
    """`in` on a decimal column on a discrete axis keeps the row of the dose 1e-07 (ADR-104 point 7). Compared as text it keeps none:
    the value reads 1e-07 and the column 1e-7. The headless cover of the condition is libs/utils/tests/test_filter_values.py; this checks what
    the user sees: the rows left after Apply."""
    _open_dialog(page, typed_app)
    page.locator("#fb_col").select_option("dose")
    _wait_shiny(page)
    expect(page.locator("#fb_col_type")).to_contain_text("decimal numbers", timeout=10_000)
    page.locator("#fb_op").select_option("in")
    _wait_shiny(page)
    page.locator("#fb_value-selectized").fill("e")
    page.wait_for_timeout(1500)
    options = page.locator(".selectize-dropdown-content [data-selectable]").all_inner_texts()
    assert len(options) == 1, options
    page.keyboard.press("Enter")
    _wait_shiny(page)
    page.locator("#filter_add_row").click()
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    _wait_rows(page, 1)


def test_the_bins_beyond_fifty_rows_remove_their_row_and_the_table_follows(page: Page, typed_app):
    """51 staged filters (D-1799): the last bin and one in the middle remove their own filter, and the rows of the table follow.
    49 of them keep every row; the one in the middle keeps the years below 2003, the last one those above 1999. MUTATION R1 fails here."""
    _open_dialog(page, typed_app)
    rows = page.locator("#filter_rows_ui .spv-filter-text")

    def add(op: str, value: int, times: int = 1):
        page.locator("#fb_op").select_option(op)
        _wait_shiny(page)
        _set_number(page, "#fb_value", value)
        for _ in range(times):
            have = rows.count()
            page.locator("#filter_add_row").click()
            expect(rows).to_have_count(have + 1, timeout=10_000)

    add("ge", 1900, 25)
    add("lt", 2003)
    add("ge", 1900, 24)
    add("gt", 1999)
    expect(rows).to_have_count(51)
    page.locator("#filter_apply").click()
    _wait_shiny(page)
    _wait_rows(page, sum(1 for y in YEARS if 1999 < y < 2003))

    page.locator("#filter_remove_50").click()
    expect(rows).to_have_count(50, timeout=10_000)
    assert page.locator("#filter_rows_ui", has_text="year > 1999").count() == 0 and page.locator("#filter_rows_ui", has_text="year < 2003").count() == 1
    _wait_rows(page, sum(1 for y in YEARS if y < 2003))

    page.locator("#filter_remove_25").click()
    expect(rows).to_have_count(49, timeout=10_000)
    assert page.locator("#filter_rows_ui", has_text="year < 2003").count() == 0
    _wait_rows(page, ALL_ROWS)
