"""HOME comes back as it was after a visit to another user space (Eve, 2026-12-02, FOR_EVE/QUESTIONS.md item 37; contract section 13, "Panel independence rule").

Run (qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_return_state_browser.py -q

# @deps
# consumes: app/handlers/home_theater.py (data_strip_ui, dynamic_tabs, the data panel, the left sidebar), app/handlers/session_handlers.py (the session groups), app/handlers/audit_stack.py (the tiers), app/tests/browser_view.py
# doc: .claude/rules/ui_implementation_contract.md#session-and-panel-state-rules
# @end_deps

What a person does: sets up HOME (a table to view, the rows of the preview, a folded panel, a staged condition, in Audit mode a shown table, places chosen, Compare, a trial),
opens Gallery (or Blueprint) and returns. Everything is as it was left. The snapshot reads what the PAGE shows (the checked radios, the open panels, the lineage marks), not the server.
"""
import os

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.modules.frame_widths import BLUEPRINT
from app.tests.browser_view import (open_plot, set_mode, set_view, show_place, stage_condition, try_staged, wait_shiny)
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_lineage_view_browser import _clear_choice, _close_notices, _line, _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _open_filters_panel, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
PLOT = "amr_heatmap"
PLACE = "T3:hits_no_hit_labelled"            # the named T3 the plot reads: a figure is never a place that is chosen (D-1456)

_SNAPSHOT_JS = r"""() => {
  const q = (s) => document.querySelector(s);
  const checked = (s) => { const e = q(s + ' input:checked'); return e ? e.value : null; };
  const text = (s) => { const e = q(s); return e ? e.innerText.trim().replace(/\s+/g, ' ') : null; };
  const open = (s) => [...document.querySelectorAll(s + ' .accordion-item')].filter(i => i.querySelector('.accordion-collapse.show'))
                       .map(i => (i.querySelector('.accordion-button') || {innerText: ''}).innerText.trim().split('\n')[0]);
  const lines = (cls) => [...document.querySelectorAll('#lineage_root .spv-lin-line.' + cls)].map(e => e.getAttribute('data-id')).sort();
  const sel = q('#preview_col_selector');
  const src = q('#source_table');
  const shownPlot = [...document.querySelectorAll('.spv-plot-accordion')].find(a => a.offsetParent);          // every plot has its own panel: the one on the screen
  const plotAcc = shownPlot ? shownPlot.querySelector('.accordion-collapse') : null;
  return {
    recipe: (q('#data_analysis_recipe_id') || {}).value || null,
    mode: checked('#home_mode'),
    view: checked('#data_view'),
    source_table: src ? src.value : null,
    group_tab: (q('#home_groups_nav a.nav-link.active') || {getAttribute: () => null}).getAttribute('data-value'),
    plot_tab: (q('a.nav-link.active[data-value^="subtab_"]') || {getAttribute: () => null}).getAttribute('data-value'),
    all_rows: q('#preview_all_rows') ? q('#preview_all_rows').checked : null,
    data_panel_open: q('#acc_home_data .accordion-collapse') ? q('#acc_home_data .accordion-collapse').classList.contains('show') : null,
    plot_panel_open: plotAcc ? plotAcc.classList.contains('show') : null,
    columns_chosen: sel && sel.selectize && q('#acc_home_data .accordion-collapse.show') ? sel.selectize.items.slice().sort() : null,
    compare: q('#audit_compare') ? q('#audit_compare').checked : null,
    band: text('#shown_band_ui'),
    chosen_places: lines('chosen'),
    shown_place: lines('shown'),
    lineage_panel_open: q('#acc_lineage .accordion-collapse') ? q('#acc_lineage .accordion-collapse').classList.contains('show') : null,
    staged_rows: text('#filter_rows_ui'),
    trial_panel: text('.spv-trial-panel') ? 'present' : null,
    left_panels_open: open('#nav_accordion'),
    right_boxes_open: [...document.querySelectorAll('#audit_sidebar details[data-fold][open]')].map(d => d.dataset.fold),
    session_groups_open: open('#session_groups_accordion'),
    preview_title: text('#home_data_preview_title'),
  };
}"""


def snapshot(page: Page) -> dict:
    return page.evaluate(_SNAPSHOT_JS)


def _go(page: Page, space: str) -> None:
    page.locator(f"#sidebar_nav input[value='{space}'], #sidebar_nav a[data-value='{space}']").first.click()
    _wait_shiny(page, 60_000)
    page.wait_for_timeout(1500)


def _round_trip(page: Page, space: str) -> None:
    """Leave HOME for `space` and come back, and wait until HOME has been drawn again and has settled."""
    _go(page, space)
    _go(page, "Home")
    page.wait_for_selector("#home_mode", timeout=60_000)
    _wait_shiny(page, 60_000)
    page.wait_for_timeout(3000)
    _wait_shiny(page, 60_000)


def _diff(before: dict, after: dict) -> dict:
    return {k: (before[k], after[k]) for k in before if before[k] != after[k]}


def _assert_back(page: Page, space: str, before: dict, ignore: tuple = ()) -> None:
    _round_trip(page, space)
    after = snapshot(page)
    changed = {k: v for k, v in _diff(before, after).items() if k not in ignore}
    assert not changed, f"HOME did not come back as it was after a visit to {space}: {changed}"


@pytest.fixture()
def home(page: Page, shiny_app: ShinyAppProc):
    """A fresh session for each test (the `page` of this suite is shared by the file: what an earlier test left folded or chosen must not decide this one)."""
    page.goto("about:blank")
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    _open_filters_panel(page)
    open_plot(page, PLOT)
    _wait_shiny(page)
    _close_notices(page)
    yield page


SPACES = ["Gallery", BLUEPRINT]


def _open_left_panel(page: Page, title: str) -> None:
    """Open a panel of the left sidebar and wait until the page says it is open (a click made while the sidebar is still being drawn can be lost)."""
    for _ in range(4):
        if any(name.startswith(title) for name in page.evaluate(_SNAPSHOT_JS)["left_panels_open"]):
            return
        page.locator(f"#nav_accordion .accordion-button:has-text('{title}')").first.click()
        page.wait_for_timeout(1200)
        wait_shiny(page)
    raise AssertionError(f"the left panel {title!r} did not open")


@pytest.mark.parametrize("space", SPACES)
def test_exploration_comes_back_as_it_was(home: Page, space: str):
    """Exploration: the table to view, the rows of the preview, the open group and plot tab, a staged condition, an open left panel, the recipe and the mode."""
    page = home
    set_view(page, "T1")
    _close_notices(page)
    page.locator("#preview_all_rows").set_checked(True, force=True)
    wait_shiny(page)
    stage_condition(page, "identity", "lt", 95)
    _open_left_panel(page, "Reproducibility bundle")
    before = snapshot(page)
    assert before["view"] == "T1" and before["all_rows"] is True and before["group_tab"] == "group_results", before
    assert any(name.startswith("Reproducibility bundle") for name in before["left_panels_open"]), before["left_panels_open"]
    assert "identity < 95" in before["staged_rows"], before
    _assert_back(page, space, before)


def test_exploration_source_table_and_a_folded_data_panel_come_back(home: Page):
    page = home
    open_plot(page, "predicted_mdr_by_country")          # a plot built from several source tables
    set_view(page, "SRC")
    page.wait_for_function("() => { const e = document.querySelector('#source_table'); return e && e.options.length > 1; }", timeout=30_000)          # the list of source tables is drawn by the server after the choice
    options = page.eval_on_selector("#source_table", "el => Array.from(el.options).map(o => o.value)")
    assert len(options) > 1, options
    page.locator("#source_table").select_option(options[1])
    wait_shiny(page)
    page.locator("#acc_home_data .accordion-button").click()          # fold the data panel
    page.wait_for_timeout(600)
    before = snapshot(page)
    assert before["view"] == "SRC" and before["source_table"] == options[1] and before["data_panel_open"] is False, before
    _assert_back(page, "Gallery", before)


def test_a_plot_the_user_folded_stays_folded(home: Page):
    """The plot panel is folded with the arrow of its header (it has no visible title). It stays folded through a visit to another user space, and a plot the user opened again
    stays open: what HOME noted before the page had told it anything must not decide."""
    page = home
    header = page.locator(".spv-plot-accordion .accordion-button:visible")
    for wanted in (False, True):
        header.click()          # the user folds the plot, then opens it again
        page.wait_for_timeout(700)
        wait_shiny(page)
        before = snapshot(page)
        assert before["plot_panel_open"] is wanted, before
        _assert_back(page, "Gallery", before)
        if not wanted:          # folding one plot folds no other
            open_plot(page, "predicted_mdr_by_country")
            assert snapshot(page)["plot_panel_open"] is True
            open_plot(page, PLOT)
            assert snapshot(page)["plot_panel_open"] is False


@NEEDS_AUDIT
def test_each_mode_keeps_its_own_fold_of_a_plot(home: Page):
    """A plot folded in Exploration does not arrive folded in Audit mode, and a fold made in Audit mode does not reach Exploration."""
    page = home

    def fold() -> None:
        page.locator(".spv-plot-accordion .accordion-button:visible").click()
        page.wait_for_timeout(700)
        wait_shiny(page)

    def go(mode: str) -> bool:
        set_mode(page, mode)
        _wait_shiny(page, 60_000)
        if mode == "exploration":
            open_plot(page, PLOT)          # Audit mode draws no plot tabs: it shows the figure that was open
        page.wait_for_timeout(1500)
        wait_shiny(page)
        return snapshot(page)["plot_panel_open"]

    fold()
    assert snapshot(page)["plot_panel_open"] is False
    assert go("audit") is True, "the fold made in Exploration reached Audit mode"
    assert go("exploration") is False
    fold()          # open again in Exploration
    assert go("audit") is True
    fold()
    assert go("exploration") is True, "the fold made in Audit mode reached Exploration"
    assert go("audit") is False


def test_the_columns_the_user_chose_stay_chosen(home: Page):
    page = home
    set_view(page, "T1")
    try:
        # The chooser is drawn first for the table of the view before (T3, which also lists `overlap`) and again, a moment later, for T1 (another table is another chooser, `_chooser_key`,
        # and a chooser built for another table starts from all its columns). The wait is for the chooser OF T1, told by the key it carries, so that the user's choice below is made on the
        # last draw and not on the one the redraw replaces.
        page.wait_for_function("() => { const e = document.getElementById('preview_col_selector'); const k = document.getElementById('preview_col_selector_key'); return e && e.selectize && e.selectize.items.includes('overlap') && k && k.value.split('|')[2] === 'T1'; }", timeout=60_000)
    except Exception:
        print("DIAG", page.evaluate("() => { const e = document.getElementById('preview_col_selector'); return [e && e.selectize ? e.selectize.items : null, (document.querySelector('#data_view input:checked')||{}).value, document.querySelector('#home_data_preview_title').innerText, document.querySelector('#acc_home_data .accordion-collapse').className, !!e, (document.querySelector('#home_col_selector_ui')||{innerHTML:'none'}).innerHTML.slice(0,200), Object.keys(Shiny.shinyapp.$values).filter(k => k.includes('col_selector'))]; }"))
        raise
    page.evaluate("() => { const s = document.getElementById('preview_col_selector').selectize; s.removeItem('overlap'); s.removeItem('status'); }")
    page.wait_for_function("() => { const v = Shiny.shinyapp.$inputValues['preview_col_selector']; return Array.isArray(v) && !v.includes('overlap') && !v.includes('status'); }", timeout=30_000)          # the choice is in the app's inputs
    wait_shiny(page)
    before = snapshot(page)
    assert "overlap" not in before["columns_chosen"] and "status" not in before["columns_chosen"], before["columns_chosen"]
    _assert_back(page, "Gallery", before)


def test_the_session_groups_the_user_opened_or_closed_stay_as_they_were(home: Page):
    """The first group of the session list opens by itself when the panel is drawn. The user closes it: it stays closed through a visit; she opens it again: it stays open."""
    page = home
    page.locator("#nav_accordion .accordion-button:has-text('Session')").first.click()
    page.wait_for_timeout(700)
    wait_shiny(page)
    groups = page.locator("#session_groups_accordion .accordion-button")
    try:
        groups.first.wait_for(timeout=40_000)          # the register of the session is made when the recipe and its data are loaded: the list can take a moment
    except Exception:
        pytest.skip("no saved session in this app folder: the session panel has no group to open")
    states = []
    for _ in range(2):
        groups.first.click()          # the user changes the group
        page.wait_for_timeout(700)
        before = snapshot(page)
        states.append(bool(before["session_groups_open"]))
        _assert_back(page, "Gallery", before)
        page.locator("#nav_accordion .accordion-button:has-text('Session')").first.wait_for(timeout=30_000)
        groups = page.locator("#session_groups_accordion .accordion-button")
        groups.first.wait_for(timeout=30_000)
    assert states[0] != states[1], states          # both an open and a closed group were kept


def _audit_state(page: Page, with_trial: bool) -> None:
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    show_place(page, PLACE, keep_chosen=True)
    if not with_trial:
        _line(page, "T1:Quality_metrics").click()          # a second chosen place, in another graph: chosen and not shown (a trial needs the condition to fit every chosen place)
        wait_shiny(page)
    _close_notices(page)
    if with_trial:
        stage_condition(page, "identity", "lt", 95)
        try_staged(page)
    # Compare belongs to a plot: its switch is drawn only while a plot is open (slice 3b), so the figure is shown now; its own Show clears nothing, so the place stays chosen and the trial stays
    show_place(page, f"P:{PLOT}", keep_chosen=True)
    page.locator("#audit_compare").set_checked(True, force=True)
    wait_shiny(page)
    page.locator("#acc_home_data > .accordion-item > .accordion-header .accordion-button").click()          # fold the data panel
    page.wait_for_timeout(900)
    if with_trial:
        page.locator("#audit_tier_boxes > details > summary").first.click()      # open the box of the first tier of the right panel
        page.wait_for_timeout(600)


@NEEDS_AUDIT
@pytest.mark.parametrize("space", SPACES)
def test_audit_with_a_trial_comes_back_as_it_was(home: Page, space: str):
    """Audit: the mode, the plot shown, the place chosen, Compare, a trial in progress, a folded data panel and an opened box of the right panel."""
    page = home
    _audit_state(page, with_trial=True)
    before = snapshot(page)
    assert before["mode"] == "audit" and before["compare"] is True and before["trial_panel"] == "present" and before["chosen_places"] == [PLACE], before
    assert before["data_panel_open"] is False, before
    _assert_back(page, space, before)


@NEEDS_AUDIT
def test_the_folded_answer_of_a_trial_stays_folded_and_a_new_try_opens_it(home: Page):
    page = home
    _audit_state(page, with_trial=True)
    answer = page.locator("details.spv-trial-panel")
    expect(answer).to_have_attribute("open", "")
    page.locator(".spv-trial-summary-line").click()          # the user folds the answer away
    page.wait_for_timeout(700)
    wait_shiny(page)
    expect(answer).not_to_have_attribute("open", "")
    _round_trip(page, "Gallery")
    expect(answer).to_have_count(1)
    expect(answer).not_to_have_attribute("open", "")
    show_place(page, PLACE)          # a condition is tried at a table, not at the figure that was shown
    stage_condition(page, "identity", "lt", 96)
    try_staged(page)          # a new Try, made while the old answer is folded: the new one is open
    expect(answer).to_have_attribute("open", "", timeout=60_000)


@NEEDS_AUDIT
def test_audit_with_places_chosen_and_not_shown_comes_back_as_it_was(home: Page):
    page = home
    _audit_state(page, with_trial=False)
    before = snapshot(page)
    assert len(before["chosen_places"]) == 2 and before["shown_place"] == [f"P:{PLOT}"], before
    _assert_back(page, "Gallery", before)


@NEEDS_AUDIT
def test_audit_with_a_table_shown_and_the_lineage_panel_folded_comes_back_as_it_was(home: Page):
    page = home
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    show_place(page, "T1:ResFinder", keep_chosen=True)
    wait_shiny(page)
    page.locator("#lineage_root").locator("xpath=ancestor::*[@id='acc_lineage']").locator(".accordion-button").click()      # fold the lineage panel
    page.wait_for_timeout(600)
    before = snapshot(page)
    assert before["lineage_panel_open"] is False and before["shown_place"] == ["T1:ResFinder"], before
    _assert_back(page, "Gallery", before)


@NEEDS_AUDIT
def test_leaving_audit_mode_forgets_the_places_chosen(home: Page):
    """What a return keeps is not kept across a leave of Audit mode: the places chosen start empty when Audit mode is entered again."""
    page = home
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    show_place(page, PLACE, keep_chosen=True)
    assert snapshot(page)["chosen_places"] == [PLACE]
    set_mode(page, "exploration")
    set_mode(page, "audit")
    _open_panel(page)
    assert snapshot(page)["chosen_places"] == []


def test_the_column_and_operator_of_an_unfinished_filter_row_stay(home: Page):
    """The add-row form of the Filters panel: the column and the operator the user chose, not yet added, are as she left them (D-0938)."""
    from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
    from app.tests.test_shiny_smoke import _choose_fb_op
    page = home
    _choose_column_firmly(page, "identity")
    _choose_fb_op(page, "lt")
    wait_shiny(page)
    before = page.evaluate("() => [document.getElementById('fb_col').value, document.getElementById('fb_op').value]")
    assert before[0] == "identity" and before[1] == "lt", before
    _round_trip(page, "Gallery")
    page.wait_for_function("() => document.getElementById('fb_col') && document.getElementById('fb_op')", timeout=30_000)
    wait_shiny(page)
    after = page.evaluate("() => [document.getElementById('fb_col').value, document.getElementById('fb_op').value]")
    assert after == before, (before, after)


def test_the_value_typed_in_an_unfinished_filter_row_stays(home: Page):
    """The value the user typed in the add-row form, not yet added, is as she left it after a visit to another user space (D-0993, refines D-0938)."""
    from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
    from app.tests.test_shiny_smoke import _choose_fb_op
    page = home
    _choose_column_firmly(page, "identity")
    _choose_fb_op(page, "lt")
    wait_shiny(page)
    page.wait_for_function("() => document.getElementById('fb_value') !== null", timeout=15_000)
    page.locator("#fb_value").fill("77")
    page.locator("#fb_value").blur()
    wait_shiny(page)
    assert page.evaluate("() => document.getElementById('fb_value').value") == "77"
    _round_trip(page, "Gallery")
    page.wait_for_function("() => document.getElementById('fb_value') !== null", timeout=30_000)
    wait_shiny(page)
    assert page.evaluate("() => document.getElementById('fb_value').value") == "77"
