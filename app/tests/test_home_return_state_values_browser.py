"""The value the user left in the add-row filter form, not yet added, is as she left it after a visit to another user space, for EVERY kind of box
(D-0993, D-1251, refines D-0938): a value picked from a list, the two ends of `between` (number and date), a true/false choice, a date, a date and time,
a time of day and a duration. A change of KIND of box still resets the box (D-0503).

# @deps
# consumes: app/handlers/filter_and_audit_handlers.py (filter_value_ui), app/modules/home_return.py, app/tests/test_home_return_state_browser.py, app/tests/test_shiny_filter_pickers.py (typed_app)
# doc: .claude/rules/ui_implementation_contract.md#session-and-panel-state-rules
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_return_state_values_browser.py -q
"""
import pytest
from playwright.sync_api import Page

from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
from app.tests.test_home_return_state_browser import PLOT, RECIPE, _round_trip
from app.tests.browser_view import open_plot
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_filter_pickers import _open_dialog, _set, _set_date, typed_app  # noqa: F401
from app.tests.test_shiny_smoke import _choose_fb_op, _load_data_analysis_recipe, _open_filters_panel, _wait_shiny
from app.tests.test_lineage_view_browser import _close_notices


@pytest.fixture()
def home(page: Page, shiny_app):  # noqa: F811
    page.goto("about:blank")
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    _open_filters_panel(page)
    open_plot(page, PLOT)
    _wait_shiny(page)
    _close_notices(page)
    yield page


def _back(page: Page) -> None:
    _round_trip(page, "Gallery")
    page.wait_for_function("() => document.getElementById('fb_col') !== null", timeout=30_000)
    _wait_shiny(page)


def _val(page: Page, selector: str):
    return page.evaluate("(s) => { const e = document.querySelector(s); return e ? e.value : null; }", selector)


def _form(page: Page, column: str, op: str) -> None:
    _choose_column_firmly(page, column)
    _choose_fb_op(page, op)
    _wait_shiny(page)


def test_a_value_picked_from_a_list_stays(home: Page):
    page = home
    _form(page, "gene", "in")
    page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length > 0; }", timeout=30_000)
    picked = page.evaluate("() => { const s = document.getElementById('fb_value').selectize; const v = Object.keys(s.options)[0]; s.addItem(v); return v; }")
    _wait_shiny(page)
    _back(page)
    page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize; }", timeout=30_000)
    page.wait_for_function("(v) => document.getElementById('fb_value').selectize.items.includes(v)", arg=picked, timeout=15_000)


def test_the_two_ends_of_a_number_between_stay(home: Page):
    page = home
    _form(page, "identity", "between")
    page.locator("#fb_value_lo").fill("10")
    page.locator("#fb_value_hi").fill("90")
    page.locator("#fb_value_hi").blur()
    _wait_shiny(page)
    page.locator("input[name=fb_closed][value=left]").check()
    _wait_shiny(page)
    _back(page)
    page.wait_for_function("() => document.getElementById('fb_value_lo') !== null", timeout=30_000)
    _wait_shiny(page)
    assert (_val(page, "#fb_value_lo"), _val(page, "#fb_value_hi")) == ("10", "90")
    assert page.evaluate("() => document.querySelector('input[name=fb_closed]:checked').value") == "left"


def test_a_true_false_choice_stays(home: Page):
    page = home
    _form(page, "ResFinder_not_in_original_data", "eq")
    page.locator("input[name=fb_value][value=false]").check()
    _wait_shiny(page)
    _back(page)
    page.wait_for_function("() => document.querySelector('input[name=fb_value]') !== null", timeout=30_000)
    _wait_shiny(page)
    assert page.evaluate("() => document.querySelector('input[name=fb_value]:checked').value") == "false"


def test_a_change_of_kind_still_resets_the_box(home: Page):
    """D-0503: what was typed in a number box is not carried to the list box of another operator."""
    page = home
    _form(page, "identity", "lt")
    page.locator("#fb_value").fill("55")
    page.locator("#fb_value").blur()
    _wait_shiny(page)
    _choose_fb_op(page, "between")
    _wait_shiny(page)
    page.wait_for_function("() => document.getElementById('fb_value_lo') !== null", timeout=15_000)
    assert _val(page, "#fb_value_lo") == ""


# ---- the typed table: a date, a date and time, a time of day, a duration ----------------------------------------------------------

def test_the_date_boxes_stay(page: Page, typed_app):  # noqa: F811
    _open_dialog(page, typed_app, "day")
    page.locator("#fb_op").select_option("gt")
    _wait_shiny(page)
    _set_date(page, "#fb_value input", "2020-01-02")
    _back(page)
    page.wait_for_function("() => document.querySelector('#fb_value input') !== null", timeout=30_000)
    _wait_shiny(page)
    assert _val(page, "#fb_value input") == "2020-01-02"
    page.locator("#fb_op").select_option("between")
    _wait_shiny(page)
    _set_date(page, "#fb_value_lo input", "2020-01-01")
    _set_date(page, "#fb_value_hi input", "2020-01-03")
    _back(page)
    page.wait_for_function("() => document.querySelector('#fb_value_lo input') !== null", timeout=30_000)
    _wait_shiny(page)
    assert (_val(page, "#fb_value_lo input"), _val(page, "#fb_value_hi input")) == ("2020-01-01", "2020-01-03")


def test_the_date_and_time_boxes_stay(page: Page, typed_app):  # noqa: F811
    _open_dialog(page, typed_app, "start")
    page.locator("#fb_op").select_option("gt")
    _wait_shiny(page)
    _set_date(page, "#fb_value input", "2020-01-02")
    _set(page, "#fb_h", 7)
    _set(page, "#fb_min", 8)
    _back(page)
    page.wait_for_function("() => document.getElementById('fb_h') !== null", timeout=30_000)
    _wait_shiny(page)
    assert (_val(page, "#fb_value input"), _val(page, "#fb_h"), _val(page, "#fb_min")) == ("2020-01-02", "7", "8")


def test_the_time_of_day_boxes_stay(page: Page, typed_app):  # noqa: F811
    _open_dialog(page, typed_app, "clock")
    page.locator("#fb_op").select_option("gt")
    _wait_shiny(page)
    _set(page, "#fb_h", 11)
    _set(page, "#fb_min", 22)
    _set(page, "#fb_s", 33)
    _back(page)
    page.wait_for_function("() => document.getElementById('fb_h') !== null", timeout=30_000)
    _wait_shiny(page)
    assert (_val(page, "#fb_h"), _val(page, "#fb_min"), _val(page, "#fb_s")) == ("11", "22", "33")


def test_the_duration_number_and_unit_stay(page: Page, typed_app):  # noqa: F811
    _open_dialog(page, typed_app, "span")
    page.locator("#fb_op").select_option("gt")
    _wait_shiny(page)
    _set(page, "#fb_value", 5)
    page.locator("#fb_unit").select_option("min")
    _wait_shiny(page)
    _back(page)
    page.wait_for_function("() => document.getElementById('fb_unit') !== null", timeout=30_000)
    _wait_shiny(page)
    assert (_val(page, "#fb_value"), _val(page, "#fb_unit")) == ("5", "min")
