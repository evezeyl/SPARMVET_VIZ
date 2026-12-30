"""The column, the operator and the value the user has chosen in the Filters form survive a recompute of the table (D-0050).

The defect (found 2026-11-19, "FORM RESET"): the add-row form read the table of the open plot directly. A shiny Calc invalidates its
readers every time it recomputes, even when the result is the same, so a change of the data choice mounted the column select again.
A render that had started before the server received the user's new column put the first column back, and nothing told the user.
(Slice B: the choice that changed is now the data choice, Source, T1, T2 or T3, and the mode.)
The form now depends on two signals that change only when what they stand for changes (`filter_and_audit_handlers._signal_dialog_table`).

The signatures, the reactive pattern and the handler's Effect (no browser): `test_filter_form_signals.py`. Browser here (qa app features):
the real form, the real race, and the edge cases (the column is gone, a real change of columns, a number column on a discrete axis).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_filter_form_survives_rerender.py -q
"""
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_view
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_filter_types import typed_app  # noqa: F401
from app.tests.test_shiny_step_order import N, THRESHOLD, _expect_rows, _filter_step, _start, staged_app  # noqa: F401
from app.tests.test_shiny_smoke import _load_data_analysis_recipe, _navigate_to_mlst_plot, _open_filters_panel, _wait_for_fb_col_option, _wait_shiny


# ---- browser ------------------------------------------------------------------------------------------------------------------

_COUNT_RENDERS = """() => { if (!window.__fr) { window.__fr = {}; $(document).on('shiny:value', e => { window.__fr[e.name] = (window.__fr[e.name] || 0) + 1; }); } }"""


def _renders_of(page: Page, name: str) -> int:
    return page.evaluate("(n) => (window.__fr || {})[n] || 0", name)


def _show(page: Page, tier: str) -> None:
    set_view(page, tier)
    _wait_shiny(page, 30_000)


def _ready_on_mlst(page: Page, base_url: str) -> None:
    """The MLST Bar plot of the 1_test_data_ST22_dummy recipe (`year` is a number column), data choice T2, form open."""
    _load_data_analysis_recipe(page, base_url)
    _open_filters_panel(page)
    _navigate_to_mlst_plot(page)
    _wait_for_fb_col_option(page, "year")
    _show(page, "T2")
    _wait_for_fb_col_option(page, "era")   # the T2 table has the `era` column, the T1 table has not (a real change of columns)
    page.evaluate(_COUNT_RENDERS)


def _choose(page: Page, column: str) -> None:
    """Choose the column and check the form holds it (its own text under the tick names it)."""
    page.locator("#fb_col").select_option(column)
    _wait_shiny(page)
    expect(page.locator("#fb_col")).to_have_value(column)
    expect(page.locator("#filter_na_text_ui")).to_contain_text(" " + column, timeout=10_000)


def _pick_first_value(page: Page) -> str:
    page.wait_for_function(
        "() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length > 0; }",
        timeout=10_000)
    value = page.evaluate("() => { const s = document.getElementById('fb_value').selectize; const v = Object.keys(s.options)[0]; s.addItem(v); return v; }")
    page.wait_for_function("(v) => document.getElementById('fb_value').selectize.items.includes(v)", arg=value, timeout=5_000)
    _wait_shiny(page)
    return value


class TestFormInTheBrowser:
    def test_a_change_of_view_without_new_columns_keeps_column_operator_and_value_and_mounts_nothing(self, page: Page, shiny_app: ShinyAppProc):
        """T2 and T3 of this plot hold the same columns: the form is not mounted again, so what was chosen is still there."""
        _ready_on_mlst(page, shiny_app.url)
        _choose(page, "source")
        page.wait_for_function("() => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === 'not_in')", timeout=15_000)
        page.locator("#fb_op").select_option("not_in")
        _wait_shiny(page)
        value = _pick_first_value(page)
        page.evaluate("() => { window.__fbCol = document.getElementById('fb_col'); window.__fbValue = document.getElementById('fb_value'); }")
        before = {n: _renders_of(page, n) for n in ("filter_form_ui", "filter_op_ui", "filter_value_ui")}
        for tier in ("T3", "T2", "T3", "T2"):
            _show(page, tier)
        assert page.evaluate("() => window.__fbCol === document.getElementById('fb_col')"), "the column select was mounted again"
        assert page.evaluate("() => window.__fbValue === document.getElementById('fb_value')"), "the value box was mounted again"
        after = {n: _renders_of(page, n) for n in before}
        assert after == before, f"the form rendered again with the same columns: {before} -> {after}"
        expect(page.locator("#fb_col")).to_have_value("source")
        expect(page.locator("#fb_op")).to_have_value("not_in")
        assert page.evaluate("(v) => document.getElementById('fb_value').selectize.items.includes(v)", value), "the value the user picked is gone"

    def test_the_column_chosen_right_after_a_change_of_view_is_not_put_back(self, page: Page, shiny_app: ShinyAppProc):
        """The race of the defect, as a user makes it: change the data choice, then choose a column a few milliseconds later. The server
        used to render the form with the old column while the new one was on its way (9 of 30 tries before the fix)."""
        _ready_on_mlst(page, shiny_app.url)
        delays = [0, 5, 10, 20, 40, 0, 10, 20]
        for i, delay in enumerate(delays * 2):
            target = ("year", "sample_id")[i % 2]
            _show_start = ("T3", "T2:samples_with_era")[i % 2]       # the plot reads the named T2 `samples_with_era`: `T3` is that place (T3 = T2)
            page.locator(f'#data_view input[value="{_show_start}"]').check(force=True)
            if delay:
                page.wait_for_timeout(delay)   # the user's own delay between the two clicks, the thing under test
            page.locator("#fb_col").select_option(target)
            _wait_shiny(page, 30_000)
            expect(page.locator("#fb_col")).to_have_value(target)
            expect(page.locator("#filter_na_text_ui")).to_contain_text(" " + target, timeout=10_000)

    def test_a_column_that_is_not_in_the_other_table_falls_back_to_the_first_column(self, page: Page, shiny_app: ShinyAppProc):
        """A different table: falling back is right (the choice cannot be kept). The form is mounted again for it."""
        _ready_on_mlst(page, shiny_app.url)
        _choose(page, "year")
        before = _renders_of(page, "filter_form_ui")
        page.locator(".nav-link:has-text('Virulence genes by sequence type')").first.click()   # a plot of the same group that reads a table without `year` (one line per sequence type and gene)
        _wait_shiny(page, 30_000)
        page.wait_for_function("() => !Array.from(document.querySelectorAll('#fb_col option')).some(o => o.value === 'year')", timeout=30_000)
        _wait_shiny(page)
        assert _renders_of(page, "filter_form_ui") > before, "the form was not built again for the other table"
        first = page.evaluate("() => document.querySelector('#fb_col option').value")
        expect(page.locator("#fb_col")).to_have_value(first)

    def test_a_real_change_of_columns_builds_the_form_again_and_keeps_the_column_that_is_still_there(self, page: Page, shiny_app: ShinyAppProc):
        """T1 has no `era` column, T2 has: the columns really change. `year` is in both: it stays chosen."""
        _ready_on_mlst(page, shiny_app.url)
        _choose(page, "year")
        before = _renders_of(page, "filter_form_ui")
        _show(page, "T1")
        page.wait_for_function("() => !Array.from(document.querySelectorAll('#fb_col option')).some(o => o.value === 'era')", timeout=15_000)
        assert _renders_of(page, "filter_form_ui") > before, "the columns changed and the form was not built again"
        expect(page.locator("#fb_col")).to_have_value("year")
        _show(page, "T2")
        _wait_for_fb_col_option(page, "era")
        expect(page.locator("#fb_col")).to_have_value("year")


class TestNumberColumnOnADiscreteAxis:
    """`year` of the `typed_app` table is a whole number that the plot uses as a discrete axis: its operator list holds the list
    operators AND the comparisons, and its value widget is a list or a number box by the operator. The plot casts `year` to text in its own tier-3
    steps (so that it draws, D-0327), so the whole number is the table of the earlier tiers: the test reads the dialog in Raw (T1) and Result (T2)."""

    def test_operator_and_value_of_a_discrete_year_survive_a_change_of_view(self, page: Page, typed_app):
        page.goto(typed_app)
        page.wait_for_selector("#data_analysis_recipe_id", timeout=120_000)
        _wait_shiny(page, 60_000)
        page.locator(".nav-link:has-text('Years')").first.click()
        _wait_shiny(page)
        _show(page, "T1")
        _open_filters_panel(page)
        _wait_for_fb_col_option(page, "year")
        _choose(page, "year")
        page.evaluate(_COUNT_RENDERS)
        ops = page.locator("#fb_op option").evaluate_all("els => els.map(e => e.value)")
        assert ops == ["in", "not_in", "eq", "ne", "gt", "ge", "lt", "le", "between", "has_value"], "the discrete year offers the list and the comparisons"
        page.locator("#fb_op").select_option("in")
        _wait_shiny(page)
        value = _pick_first_value(page)
        names = ("filter_form_ui", "filter_op_ui", "filter_value_ui")
        before = {n: _renders_of(page, n) for n in names}
        for tier in ("T2", "T1"):
            _show(page, tier)
        after = {n: _renders_of(page, n) for n in names}
        # T1 and the named T2 are two stored tables of their own (the rows signal reads the identity of the stored file, D-1473), so this change of view IS a change of the viewed table: the form
        # keeps the column and the operator (same columns: not mounted again), and the typed VALUE is not kept, the filter is associated to the table (D-0505 option C, D-0506). The same-table
        # case (the value stays) is `TestFormInTheBrowser.test_a_change_of_view_without_new_columns_...` (T3 and T2 of that plot are one table).
        assert {n: after[n] for n in names[:2]} == {n: before[n] for n in names[:2]}, f"the discrete year was mounted again with the same columns: {before} -> {after}"
        expect(page.locator("#fb_op")).to_have_value("in")
        expect(page.locator("#fb_col")).to_have_value("year")
        assert not page.evaluate("() => document.getElementById('fb_value').selectize.items.length"), "the value of another table was kept (D-0505)"
        value = _pick_first_value(page)                       # the value is chosen again on this table and now stays through a view that is the same table
        _show(page, "T1")
        assert page.evaluate("(v) => document.getElementById('fb_value').selectize.items.includes(v)", value), "choosing the same view again must not clear the value"
        # a comparison uses the number box
        page.locator("#fb_op").select_option("gt")
        _wait_shiny(page)
        page.locator("#fb_value").fill("1999")
        page.locator("#fb_value").press("Tab")
        _wait_shiny(page)
        _show(page, "T1")
        expect(page.locator("#fb_op")).to_have_value("gt")
        expect(page.locator("#fb_value")).to_have_value("1999")
        _show(page, "T2")
        expect(page.locator("#fb_op")).to_have_value("gt")
        expect(page.locator("#fb_value")).to_have_value("", timeout=10_000)             # another table: the typed number is not carried (D-0505)


def _list_options(page: Page) -> list:
    """The values the open list box offers."""
    return page.evaluate("() => { const e = document.getElementById('fb_value'); return e && e.selectize ? Object.keys(e.selectize.options) : []; }")


class TestTheValueWidgetFollowsTheRows:
    """The columns stay and the rows change: the value widget is built from the rows, so it must be built again (the rows signal).
    Table of 30 rows (sample_id s1..s30, score 1..30); an audited filter `score >= 16` keeps 15 of them. Waits are on the form's state."""

    def test_a_list_of_values_loses_the_removed_values_with_the_audited_step_and_gets_them_back_when_it_is_deleted(self, page: Page, staged_app):
        _start(page, staged_app)                                   # Audit mode, T3, 30 rows
        _filter_step(page, 1)                                      # audited step: score >= 16 (rows 16..30)
        _expect_rows(page, N - THRESHOLD + 1)
        _choose(page, "sample_id")
        page.wait_for_function("() => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).length > 0; }",
                               timeout=15_000)
        options = _list_options(page)
        assert "s30" in options and "s1" not in options and len(options) == N - THRESHOLD + 1, f"the list holds the removed rows: {options}"
        # The column stays chosen: only the rows change. Delete the step (the trash button of the audit step).
        page.locator("button[id^=t3_delete_]").first.click()
        _expect_rows(page, N)
        page.wait_for_function("() => Object.keys(document.getElementById('fb_value').selectize.options).length === 30", timeout=15_000)
        expect(page.locator("#fb_col")).to_have_value("sample_id")
        assert "s1" in _list_options(page), "the value list was not built again when the rows came back"

    def test_the_range_of_a_number_box_follows_the_rows_with_the_same_column_chosen(self, page: Page, staged_app):
        """`score` stays the chosen column and `>=` the operator while the step is applied and deleted: the box holds the smallest value of
        the rows that are there."""
        _start(page, staged_app)
        _filter_step(page, 1)
        _expect_rows(page, N - THRESHOLD + 1)
        expect(page.locator("#fb_col")).to_have_value("score")
        page.wait_for_function("() => document.querySelector('#fb_value') && document.querySelector('#fb_value').min === '16'", timeout=15_000)
        page.locator("button[id^=t3_delete_]").first.click()
        _expect_rows(page, N)
        page.wait_for_function("() => document.querySelector('#fb_value') && document.querySelector('#fb_value').min === '1'", timeout=15_000)
        expect(page.locator("#fb_col")).to_have_value("score")
