"""Try an audit step before it is applied, in the browser (FLOW-1 of the new Audit flow; ledger D-0650, D-0656, D-0662, D-0669, D-0671).

Run (qa app features: every flag on, ghost save off; about ten minutes on an idle machine):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_try_browser.py -q
and, for the last test, with `SPARMVET_DATA_ANALYSIS_RECIPE=1_test_data_ST22_dummy SPARMVET_APP_FEATURES=pipeline-exploration-simple` (no audit: no Try).

# @deps
# consumes: app/handlers/trial_handlers.py (the panel, Discard, the ends of a trial), app/handlers/filter_and_audit_handlers.py (the button Try), app/handlers/home_theater.py (the preview, the band, the badge, the figure and Compare read the trial), app/modules/audit_trial.py (the engine), app/modules/audit_try.py (the words)
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0650, D-0656, D-0662, D-0669, D-0671, D-0302, D-0327)
# @end_deps

What a person does and sees, on the demo `1_test_data_ST22_dummy` (Audit mode, nothing applied):
- builds a condition in the Filters panel on the table shown and presses Try: a panel says, for each place, how many rows the step removes THERE (the engine's count, equal here to a count made with polars on
  the same tables) and what the places reach; the item shown shows the trial and says so in words (band, badge, title, plot area), the figure is drawn from it; Discard puts everything back;
- the same on a TABLE shown (new): Try at ResFinder T1; showing the plot built from it shows the trial (its rows equal an audit copy with the step really appended); a plot the step does not reach says so;
- two places chosen: each has its line; a place where the condition does not fit stops the trial and is named; a selection that does not hold the place shown asks to show it first;
- Compare beside a trial: the left pane "before this step", the right pane the trial, a switch for the original on the left;
- a trial ends, with one plain notice and its folder emptied, when the condition or the places change and when Audit mode is left (FLOW-3: the old entries, Send to Audit and the others, are gone);
- a trial is in no session file, no export and no stored audited table.

Mutation index (each seen failing): MUTATION F1 the preview keeps the audited table during a trial (`_preview_lf` without `with_trial`); MUTATION F2 the plot figure does not read the trial (`_group_plot_handler`);
MUTATION F3 the trial folder is not emptied at Discard.
"""
import hashlib
import io
import json
import os
import zipfile
from pathlib import Path

import polars as pl
import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect
from shiny.run import ShinyAppProc

from app.shared.notices import result_id
from app.tests.browser_view import in_audit_mode, open_export_panel, open_plot, preview_rows, set_compare, set_mode, show_place, show_plot, wait_preview_rows, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_audit_view import World
from app.tests.test_filters_cleared_on_recipe_change import _choose_column_firmly
from app.tests.test_lineage_view_browser import _clear_choice, _line, _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_fb_op, _load_data_analysis_recipe, _open_filters_panel, _wait_shiny

LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
NEEDS_AUDIT = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
RECIPE = "1_test_data_ST22_dummy"
PLOT = "amr_heatmap"
ROOT = Path(__file__).resolve().parents[2]
AREA = ".spv-audit-plot-area"
HEATMAP_PLACE = "T3:hits_no_hit_labelled"          # the place the plot `amr_heatmap` reads (its `from:`): a figure is never a place for a step (D-1456)
HEATMAP_WORDS = 'T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap) (of ResFinder_genes)'   # the trial panel says a place as `T3: <label> (of <table>)`
PANEL = ".spv-trial-panel"
TRIAL_WORDS = "TRIAL: Nothing applied, saved, nor exported."


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    return World(tmp_path_factory.mktemp("try_browser"))


@pytest.fixture(scope="module")
def tables(world):
    """Everything the test compares with, computed here with polars from the engine's own tables (never typed in)."""
    orch, anchors = world.orch, world.anchors
    plot = orch.materialize_plot_table(RECIPE, PLOT, anchors).collect()
    resfinder = orch.materialize_tier1(RECIPE, "ResFinder", anchors / "ResFinder.parquet").collect()
    quality = orch.materialize_tier1(RECIPE, "Quality_metrics", anchors / "Quality_metrics.parquet").collect()
    mlst_bar = orch.materialize_plot_table(RECIPE, "mlst_bar", anchors).collect()
    identity = plot["identity"].drop_nulls()
    threshold = float(identity.unique().sort()[len(identity.unique()) // 2])
    kept_plot = plot.filter(pl.col("identity") < threshold).height
    kept_resfinder = resfinder.filter(pl.col("identity") < threshold).height
    assert 0 < kept_plot < plot.height and 0 < kept_resfinder < resfinder.height, "the test needs a value that removes some rows and keeps others"
    node = world.node(place="T1:ResFinder", params={"column": "identity", "op": "lt", "value": threshold, "na": "remove", "dtype": "Float64"})
    fresh_plot = world.audit().plot_lazy(RECIPE, PLOT, [node], world.plans).collect().height          # a fresh computation: the applied step really in the audit copy
    assert fresh_plot != plot.height, "a step at ResFinder must change the plot the demo builds from it"
    return {"plot": plot, "resfinder": resfinder, "quality": quality, "mlst_bar": mlst_bar, "threshold": threshold, "kept_plot": kept_plot, "kept_resfinder": kept_resfinder,
            "fresh_plot_after_resfinder_step": fresh_plot}


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url, RECIPE)
    _open_filters_panel(page)
    open_plot(page, "amr_heatmap")
    _wait_shiny(page)
    yield page


def _discard_any_trial(page: Page) -> None:
    """End the trial the test left, also one written at some places and pending at others, where "Discard" asks first (and a test that failed can leave that question, or a Restore's, on the page).
    A question already open is closed with "Keep going" (so that nothing it was asked for runs), then Discard is pressed and answered "Leave them out"."""
    if page.locator("#leave_pending_no").count():
        page.locator("#leave_pending_no").click(timeout=30_000)
        expect(page.locator(".modal")).to_have_count(0, timeout=15_000)
    if not page.locator("#trial_discard").count():
        return
    try:
        page.locator("#trial_discard").click(timeout=10_000)
    except PlaywrightTimeoutError:
        # the trial ended by itself (a change it depends on) between the look and the click: the aim, no trial, is met; a button that is still there is a real failure
        if page.locator("#trial_discard").count():
            raise
    page.wait_for_function("() => document.querySelector('#leave_pending_yes') || !document.querySelector('#trial_discard')", timeout=30_000)
    if page.locator("#leave_pending_yes").count():
        page.locator("#leave_pending_yes").click(timeout=30_000)
        expect(page.locator(".modal")).to_have_count(0, timeout=15_000)
    expect(page.locator("#trial_discard")).to_have_count(0, timeout=30_000)
    wait_shiny(page)


@pytest.fixture(autouse=True)
def back_to_a_clean_page(request):
    """Every test leaves the page without a trial, a staged condition or an applied step, in Exploration."""
    yield
    if "ready" in request.fixturenames:
        page = request.getfixturevalue("ready")
        # No silent clean-up: a clean-up that fails would leave the table shown, the places chosen or the mode of this test to the next one, which then fails somewhere else for a reason nobody sees.
        _discard_any_trial(page)
        page.locator("#filter_reset").click()
        for b in page.locator("[id^='t3_delete_']").all():
            b.click()
            wait_shiny(page)
        _clear_choice(page)
        set_mode(page, "exploration")          # leaving Audit mode also un-shows the table shown (home_theater.py, `shown_item` is cleared then)
        assert not in_audit_mode(page), "the clean-up did not leave Audit mode"


def user_data() -> Path:
    from app.src.bootloader import bootloader
    return bootloader.get_location("user_data")


def app_dir(key: str) -> Path:
    """A folder of the app folder, asked of the app's own function so that a test cannot drift from where the app writes (S2)."""
    from app.modules.app_root import app_folder
    return app_folder(user_data(), key)

@pytest.fixture(scope="module", autouse=True)
def _the_test_process_bootloader_is_started_before_any_trial():
    """The first use of the Bootloader in THIS process removes every folder of `audit_trial` (its start-of-app clean-up, `steps_effect.clean_trials`), the live trial of the app under test included.
    Starting it here, before the first trial, keeps a test that reads the trial folder honest when it is run alone (same fixture as `test_audit_add_browser.py`)."""
    user_data()


def trial_files() -> list:
    root = app_dir("audit_trial")
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()) if root.is_dir() else []


def register_texts() -> dict:
    """The text of every session register (`session.json`) of the app folder, by session folder name."""
    return {p.parent.name: p.read_text() for p in sorted(app_dir("sessions").glob("*/session.json"))}


def listing(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()} if folder.is_dir() else {}


def enter_audit(page: Page) -> None:
    assert not in_audit_mode(page), "a test must start in Exploration: the one before left Audit mode (and its table shown) on"
    set_mode(page, "audit")
    _open_panel(page)
    _clear_choice(page)
    wait_shiny(page)
    expect(page.locator(AREA)).to_contain_text("Plot shown: AMR Heatmap", timeout=30_000)


def enter_audit_at_the_plots_place(page: Page) -> None:
    """Enter Audit mode and show the place the open plot reads (its `from:`): with only the figure shown the button Try is off, because a figure is never a place for a step (D-1456)."""
    enter_audit(page)
    show_place(page, HEATMAP_PLACE, keep_chosen=False)

def build_condition(page: Page, column: str, op: str, value: float) -> None:
    _choose_column_firmly(page, column)
    _choose_fb_op(page, op)
    _wait_shiny(page)
    page.locator("#fb_value").fill(repr(value))
    page.wait_for_timeout(200)
    page.locator("#filter_add_row").click()
    _wait_shiny(page)


def build_list_condition(page: Page, column: str, op: str, value: str) -> None:
    """A condition on a text column: the value is taken from the list the form offers."""
    _choose_column_firmly(page, column)
    _choose_fb_op(page, op)
    _wait_shiny(page)
    page.wait_for_function("(v) => { const e = document.getElementById('fb_value'); return e && e.selectize && Object.keys(e.selectize.options).includes(v); }", arg=value, timeout=15_000)
    page.evaluate("(v) => document.getElementById('fb_value').selectize.addItem(v)", value)
    page.wait_for_function("(v) => document.getElementById('fb_value').selectize.items.includes(v)", arg=value, timeout=5_000)
    _wait_shiny(page)
    page.locator("#filter_add_row").click()
    _wait_shiny(page)


def press_try(page: Page) -> None:
    expect(page.locator("#step_try")).to_be_visible(timeout=15_000)
    page.locator("#step_try").click()
    wait_shiny(page, 90_000)


def notices(page: Page) -> str:
    panel = page.locator("#shiny-notification-panel")
    return panel.inner_text() if panel.count() else ""


def close_notices(page: Page) -> None:
    page.evaluate("() => document.querySelectorAll('#shiny-notification-panel .shiny-notification-close').forEach(b => b.click())")


def watch_notices(page: Page) -> None:
    """Record the text of the notification panel at every change of the page from now on (`window.__notices`). A notice is up for 10 s; `set_mode` waits longer than that after its click
    (two idle waits and the caption), so under load the notice is gone before an `expect` after it starts to look. Call this BEFORE the action; `notice_was_shown` reads the record."""
    page.evaluate("""() => {
        window.__notices = [];
        if (window.__noticeObserver) window.__noticeObserver.disconnect();
        window.__noticeObserver = new MutationObserver(() => {
            const panel = document.querySelector('#shiny-notification-panel');
            if (panel && panel.innerText.trim()) window.__notices.push(panel.innerText);
        });
        window.__noticeObserver.observe(document.body, {subtree: true, childList: true, characterData: true});
    }""")


def notice_was_shown(page: Page, text: str, timeout: int = 15_000) -> None:
    """The notification panel showed `text` at some time since `watch_notices` (it may be gone by now)."""
    try:
        page.wait_for_function("(t) => (window.__notices || []).some(s => s.includes(t))", arg=text, timeout=timeout)
    except Exception:
        seen = page.evaluate("() => window.__notices || []")
        raise AssertionError(f"the notice {text!r} was never shown; the panel showed: {seen[-3:]}")


def figure(page: Page, plot_id: str = PLOT) -> str:
    """A hash of the picture drawn in the plot shown."""
    page.wait_for_function(f"() => {{ const i = document.querySelector('#plot_group_{plot_id} img'); return i && i.src && i.naturalWidth > 0; }}", timeout=60_000)
    src = page.evaluate(f"() => document.querySelector('#plot_group_{plot_id} img').src")
    return hashlib.sha256(src.encode()).hexdigest()


def wait_figure(page: Page, accept, message: str, timeout_s: float = 45.0) -> None:
    """Wait (by state, not by a fixed sleep) until the hash of the figure's `src` satisfies `accept`; fail with `message` and the last hash otherwise."""
    import time
    deadline, last = time.monotonic() + timeout_s, None
    while time.monotonic() < deadline:
        last = figure(page)
        if accept(last):
            return
        page.wait_for_timeout(300)
    raise AssertionError(f"{message} (waited {timeout_s:.0f} s; last figure hash {last})")


# ---------------------------------------------------------------------------------------------------------------------------------
@NEEDS_AUDIT
def test_try_at_the_plot_shown_counts_the_rows_shows_the_trial_in_words_and_discard_puts_everything_back(ready: Page, tables):
    page = ready
    enter_audit(page)
    show_place(page, HEATMAP_PLACE, keep_chosen=False)       # the table the open plot reads: Try is off while only its figure is shown (D-1456)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)
    before_figure = figure(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    audit_files, session_files = listing(app_dir("audit_tables")), listing(app_dir("sessions"))
    press_try(page)
    panel = page.locator(PANEL)
    expect(panel).to_be_visible(timeout=60_000)
    expect(panel).to_contain_text(TRIAL_WORDS)
    removed = tables["plot"].height - tables["kept_plot"]
    expect(panel).to_contain_text("Try is a test. To apply, press Confirm and add.")             # D-0837
    expect(panel).to_contain_text(f"{HEATMAP_WORDS}: the step removes {removed} rows of {tables['plot'].height} here")
    expect(page.locator("#trial_entry_ui")).to_contain_text("Confirm and add")                  # D-0778, D-0782: the reason and "Confirm and add" at each place are in the right panel
    wait_preview_rows(page, tables["kept_plot"], timeout=60_000)                       # the preview shows the trial: the rows the independent count says
    expect(page.locator("#shown_band_ui")).to_contain_text(TRIAL_WORDS)
    expect(page.locator("#shown_band_ui .spv-shown-band-trial")).to_have_count(1)
    expect(page.locator("#acc_home_data")).to_contain_text("(TRIAL, not applied)")     # the title of the preview
    expect(page.locator("#home_data_preview_badge")).to_contain_text("TRIAL, not applied")
    expect(page.locator(AREA)).to_contain_text(TRIAL_WORDS)                            # beside the plot's title
    expect(page.locator(f"#plot_badge_{PLOT}")).to_contain_text("TRIAL, not applied")
    wait_figure(page, lambda h: h != before_figure, "the figure is drawn from the trial: it is another picture")   # a step at the table a plot reads stores no table
    page.locator("#trial_discard").click()
    wait_shiny(page)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)
    expect(page.locator("#shown_band_ui")).not_to_contain_text("TRIAL")
    expect(page.locator("#shown_band_ui .spv-shown-band-trial")).to_have_count(0)
    expect(page.locator(f"#plot_badge_{PLOT}")).not_to_contain_text("TRIAL", timeout=30_000)
    wait_figure(page, lambda h: h == before_figure, "after Discard the figure is the one it was")
    assert trial_files() == [], "Discard empties the trial's folder"
    assert listing(app_dir("audit_tables")) == audit_files and listing(app_dir("sessions")) == session_files, "a trial wrote nothing to the audit folder or to a session"
    assert "Discard" not in notices(page), "her own Discard says nothing"


@NEEDS_AUDIT
def test_try_at_a_table_shown_and_the_trial_followed_to_the_plots_it_reaches_and_to_one_it_does_not(ready: Page, tables):
    page = ready
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    assert page.locator("#filter_send_to_audit").count() == 0, "FLOW-3: there is no Send to Audit; a table shown offers Try"
    press_try(page)
    panel = page.locator(PANEL)
    expect(panel).to_be_visible(timeout=60_000)
    removed = tables["resfinder"].height - tables["kept_resfinder"]
    expect(panel).to_contain_text(f"T1: ResFinder: the step removes {removed} rows of {tables['resfinder'].height} here")
    expect(panel).to_contain_text("What these places reach:")
    page.locator(f"{PANEL} summary:has-text('Show what they reach')").click()
    expect(panel).to_contain_text("AMR Heatmap")
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    expect(page.locator("#shown_band_ui")).to_contain_text(TRIAL_WORDS)
    badge = page.locator("#home_data_preview_badge")
    expect(badge).to_contain_text("TRIAL, not applied")
    expect(badge).to_contain_text(TRIAL_WORDS)                                       # walk 2026-12-05, finding 7: the note says it is a trial ...
    expect(badge).not_to_contain_text("this is the original")                        # ... and never that the table is the original while it shows the rows of the trial
    expect(badge).not_to_contain_text("original")
    assert trial_files(), "a step at a table: the trial's tables are in the trial's own folder"
    page.locator(f"{PANEL} li", has_text="AMR Heatmap").locator("button", has_text="Show").click()      # another item shown while the trial exists: the plot built from the table
    wait_shiny(page)
    expect(page.locator(AREA)).to_contain_text("Plot shown: AMR Heatmap", timeout=30_000)
    expect(page.locator(PANEL)).to_be_visible()
    assert page.locator("#filter_remove_0").count() == 1, "the staged condition is kept while the trial exists"
    wait_preview_rows(page, tables["fresh_plot_after_resfinder_step"], timeout=60_000)   # equal to an audit copy with the step really appended
    expect(page.locator("#shown_band_ui")).to_contain_text(TRIAL_WORDS)
    expect(page.locator(AREA)).to_contain_text(TRIAL_WORDS)
    page.locator(f"{PANEL} li", has_text="T1: ResFinder").locator("button", has_text="Show").first.click()      # and back to the table the step was written at
    wait_shiny(page)
    wait_preview_rows(page, tables["kept_resfinder"], timeout=60_000)
    expect(page.locator(PANEL)).to_be_visible()
    page.locator("#trial_discard").click()
    wait_shiny(page)
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    assert trial_files() == []


@NEEDS_AUDIT
def test_a_step_that_removes_nothing_says_so_and_the_item_is_not_shown_as_a_trial(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)
    build_condition(page, "identity", "ne", -1.0)                                       # no identity is -1, and `!=` keeps the rows with no value: no row goes
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    expect(page.locator(PANEL)).to_contain_text("the step removes no row")
    expect(page.locator("#shown_band_ui")).to_contain_text("The step you are trying does not change this.")
    expect(page.locator("#shown_band_ui")).not_to_contain_text(TRIAL_WORDS)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)
    page.locator("#trial_discard").click()
    wait_shiny(page)


@NEEDS_AUDIT
def test_two_places_chosen_each_has_its_line_and_the_counts_equal_independent_counts(ready: Page, tables):
    page = ready
    enter_audit(page)
    victim = tables["resfinder"]["sample_id"].drop_nulls().unique().sort()[0]
    show_place(page, "T1:ResFinder", keep_chosen=True)
    _line(page, "T1:Quality_metrics").click()                                           # a second place of ANOTHER independent graph: both stay chosen (one place per graph)
    wait_shiny(page)
    expect(page.locator("#lineage_root .spv-lin-chosen")).to_contain_text("Quality")
    build_list_condition(page, "sample_id", "not_in", victim)
    press_try(page)
    panel = page.locator(PANEL)
    expect(panel).to_be_visible(timeout=60_000)
    for name, table in (("ResFinder", tables["resfinder"]), ("Quality metrics", tables["quality"])):
        removed = table.filter(pl.col("sample_id") == victim).height
        line = f"T1: {name}: the step " + (f"removes {removed} row{'' if removed == 1 else 's'} of {table.height} here" if removed else f"removes no row (of {table.height}) here")
        expect(panel).to_contain_text(line)
    page.locator("#trial_discard").click()
    wait_shiny(page)


@NEEDS_AUDIT
def test_a_place_where_the_condition_does_not_fit_is_named_and_nothing_is_tried(ready: Page, tables):
    page = ready
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=True)
    _line(page, "T1:Quality_metrics").click()
    wait_shiny(page)
    close_notices(page)
    build_condition(page, "identity", "lt", tables["threshold"])              # `identity` is a column of ResFinder, not of Quality_metrics
    press_try(page)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("The condition does not fit every place chosen", timeout=15_000)
    assert "Quality" in notices(page) and "Nothing was tried" in notices(page)
    expect(page.locator(PANEL)).to_have_count(0)
    assert trial_files() == []


@NEEDS_AUDIT
def test_a_selection_that_does_not_hold_the_place_shown_asks_to_show_it_first(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    _line(page, "T1:MLST").click()                                            # chosen, not shown: the place shown is the one the plot reads
    wait_shiny(page)
    close_notices(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("Select individually to show", timeout=15_000)
    assert "Nothing was tried" in notices(page)
    expect(page.locator(PANEL)).to_have_count(0)


@NEEDS_AUDIT
def test_compare_beside_a_trial_says_which_pane_is_which_and_has_a_switch_for_the_original(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    show_plot(page, PLOT)                    # Compare belongs to a plot: the switch is drawn only while a plot is open (slice 3b)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    set_compare(page, True)
    area = page.locator(AREA)
    expect(page.locator(f"[id='plot_group_{PLOT}_cmp_base']")).to_be_visible(timeout=60_000)
    expect(page.locator(f"#plot_group_{PLOT}")).to_be_visible(timeout=60_000)
    expect(area).to_contain_text("Before this step: no earlier step, so the same as the original", timeout=15_000)
    expect(area).to_contain_text(TRIAL_WORDS)
    expect(page.locator("#trial_left_original")).to_be_attached(timeout=15_000)
    page.locator("#trial_left_original").set_checked(True, force=True)
    wait_shiny(page)
    expect(area).to_contain_text("Original Recipe", timeout=15_000)
    page.locator("#trial_discard").click()
    wait_shiny(page)
    expect(area).to_contain_text("Original (before your audit steps)", timeout=15_000)
    expect(area).to_contain_text("Audited (no steps yet)")
    expect(page.locator("#trial_left_original")).to_have_count(0)
    set_compare(page, False)


@NEEDS_AUDIT
def test_a_trial_ends_with_one_notice_when_the_condition_changes(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    close_notices(page)
    watch_notices(page)
    page.evaluate("""() => {
        window.__noticeShape = [];
        new MutationObserver(() => {
            const ns = document.querySelectorAll('#shiny-notification-panel .shiny-notification');
            if (ns.length) window.__noticeShape.push({count: ns.length, ids: Array.from(ns).map(n => n.id)});
        }).observe(document.body, {childList: true, subtree: true});
    }""")
    page.locator("#filter_remove_0").click()
    wait_shiny(page)
    # The notice is up for 10 s (trial_handlers._end) and `wait_shiny` can last longer under load: it is recorded from before the click (`watch_notices`) and read after. The panel being gone is a state that stays, so it is checked after.
    notice_was_shown(page, "The condition changed. The trial ended")
    # One action, one line: exactly ONE notification is up at any time, and it is the audit panel's fixed id (shiny writes it as shiny-notification-<id>).
    shape = page.evaluate("() => window.__noticeShape")
    assert shape and all(x["count"] == 1 for x in shape), shape
    assert any(f"shiny-notification-{result_id('audit')}" in x["ids"] for x in shape), shape
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)
    assert trial_files() == []


@NEEDS_AUDIT
def test_a_trial_ends_when_the_places_chosen_change(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    close_notices(page)
    watch_notices(page)
    _line(page, "T1:ResFinder").click()
    wait_shiny(page)
    # The notice is up for 10 s (trial_handlers._end) and `wait_shiny` can last longer under load: it is recorded from before the click (`watch_notices`) and read after. The panel being gone is a state that stays, so it is checked after.
    notice_was_shown(page, "The places chosen changed. The trial ended")
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    assert trial_files() == []


@NEEDS_AUDIT
def test_a_trial_ends_when_audit_mode_is_left_and_its_folder_is_emptied(ready: Page, tables):
    page = ready
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)                                 # a step at a table stores tables: the trial's folder holds files
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    assert trial_files()
    close_notices(page)
    watch_notices(page)                         # set_mode waits longer than the 10 s the notice is up: record it, then look
    set_mode(page, "exploration")
    notice_was_shown(page, "You left Audit mode. The trial ended")
    assert trial_files() == [], "leaving Audit mode empties the trial's folder"
    set_mode(page, "audit")
    expect(page.locator(PANEL)).to_have_count(0, timeout=15_000)
    wait_preview_rows(page, tables["plot"].height, timeout=60_000)                      # the original again, nothing of the trial


@NEEDS_AUDIT
def test_nothing_of_a_trial_is_in_an_export_a_session_or_a_stored_audited_table(ready: Page, tables):
    page = ready
    enter_audit_at_the_plots_place(page)
    build_condition(page, "identity", "lt", tables["threshold"])
    audit_files, session_files = listing(app_dir("audit_tables")), listing(app_dir("sessions"))
    registers_before = register_texts()
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    wait_preview_rows(page, tables["kept_plot"], timeout=60_000)
    assert register_texts() == registers_before and listing(app_dir("sessions")) == session_files, "a trial alone changes no session file, the register included"
    open_export_panel(page)
    page.locator("#export_user_name").fill("try")
    with page.expect_download(timeout=420_000) as info:      # the export alone takes over a minute; a busy machine takes several times that
        page.locator("#export_bundle_download").click()
    z = zipfile.ZipFile(io.BytesIO(Path(info.value.path()).read_bytes()))
    names = z.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), "the export was refused"
    assert not [n for n in names if "_audited" in n or "/audit_recipe/" in n], [n for n in names if "_audited" in n or "/audit_recipe/" in n]
    for n in names:
        if n.endswith((".txt", ".qmd", ".yaml", ".md")):
            assert "TRIAL" not in z.read(n).decode(errors="ignore"), f"{n} mentions the trial"
    assert not any("T3_data_" in n for n in names), "a plot has no file of its own (S6)"
    plot_file = next(n for n in names if n.endswith(f"/{HEATMAP_PLACE.replace(':', '_')}.tsv"))      # the file of the place the plot reads
    assert len(z.read(plot_file).decode().strip().splitlines()) - 1 == tables["plot"].height, "the file of the plot's place is the original table: the trial is not in it"
    table_file = next(n for n in names if n.endswith("/ResFinder/T1.tsv"))
    assert len(z.read(table_file).decode().strip().splitlines()) - 1 == tables["resfinder"].height, "the table file is the original table"
    assert listing(app_dir("audit_tables")) == audit_files, "the audit folder is byte for byte what it was"
    # An export is a use of the session: the register records it (an "export" event, `revision` and `last_used` move). That is allowed and named here;
    # what the trial rule protects is that nothing OF THE TRIAL is written: no save of audit steps, no trial text in any session file, and no other change of the register.
    after = listing(app_dir("sessions"))
    assert not [f for f in after if "/audits/" in f or f.endswith(".json") and "/t3_" in f], "a trial wrote a save of audit steps"
    assert [f for f in after if f not in session_files] == [], "no new session file was written"
    for f in app_dir("sessions").rglob("*.json"):
        assert "trial" not in f.read_text().lower(), f"{f.name} mentions a trial"
    registers_after = register_texts()
    assert set(registers_after) == set(registers_before), (f"the export created or removed a session register: before {sorted(registers_before)}, after {sorted(registers_after)}")
    changed = 0
    for f, text in registers_after.items():
        before, now = json.loads(registers_before[f]), json.loads(text)
        assert now["events"][:len(before["events"])] == before["events"], "events are only appended"
        added = now["events"][len(before["events"]):]
        if text == registers_before[f]:
            assert added == [], f"register {f} is unchanged but has new events"
            continue
        changed += 1
        assert len(added) == 1 and added[0]["kind"] == "export", f"a register the export changed must get exactly one export event, got {added}"
        moved = {k for k in now if now[k] != before.get(k)}
        assert moved <= {"revision", "last_used", "events"}, f"the register changed beyond revision, last_used and the export event: {moved}"
        assert now["audits"] == before["audits"] and now["current_audit"] == before["current_audit"], "no audit was started by a trial"
    assert changed == 1, f"the export records itself in exactly one session register, {changed} changed"
    page.locator("#trial_discard").click()
    wait_shiny(page)


@pytest.mark.skipif(LAUNCH != "pipeline-exploration-simple", reason="run with SPARMVET_APP_FEATURES=pipeline-exploration-simple")
def test_without_the_audit_there_is_no_try(page: Page, shiny_app: ShinyAppProc):
    page.goto(shiny_app.url)                          # this app features file hides the recipe selector: the recipe is named by SPARMVET_DATA_ANALYSIS_RECIPE
    page.wait_for_selector("#nav_accordion", timeout=30_000)
    page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=120_000)
    _wait_shiny(page)
    _open_filters_panel(page)
    page.locator("#filter_add_row").wait_for(state="attached", timeout=30_000)
    assert page.locator("#step_try").count() == 0 and page.locator("#trial_discard").count() == 0
    expect(page.locator(".spv-trial-panel")).to_have_count(0)


@NEEDS_AUDIT
def test_a_figure_shown_keeps_the_staged_condition_and_a_try_sent_by_hand_is_refused_as_not_a_place(ready: Page, tables):
    """FLOW-1 review, as D-1456 leaves it: build on ResFinder (T1), Try, Show the plot built from it (the trial keeps the staged condition), press Try again by hand (the button is off): refused with one
    plain line ("is not a place where an audit step can be written"), no new trial, no step written.
    The guard "this condition was built on another table than the one shown" (`BUILT_ELSEWHERE_LINE`, `trial_handlers._try`) is NOT reached here: the refusal of a figure comes first, and showing another TABLE
    clears the staged condition (test_audit_shown_browser), so it has no path of a user left in the browser (it stays as a defence against a race). It is tested on the real handler in
    app/tests/test_audit_try.py::test_the_try_handler_refuses_a_condition_built_on_another_table_and_tries_nothing."""
    page = ready
    enter_audit(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    wait_preview_rows(page, tables["resfinder"].height, timeout=60_000)
    build_condition(page, "identity", "lt", tables["threshold"])
    press_try(page)
    expect(page.locator(PANEL)).to_be_visible(timeout=60_000)
    page.locator(f"{PANEL} summary:has-text('Show what they reach')").click()
    page.locator(f"{PANEL} li", has_text="AMR Heatmap").locator("button", has_text="Show").click()
    wait_shiny(page)
    expect(page.locator(AREA)).to_contain_text("Plot shown: AMR Heatmap", timeout=30_000)
    assert page.locator("#filter_remove_0").count() == 1, "the trial keeps the staged condition (the premise of the trace)"
    close_notices(page)
    expect(page.locator("#step_try")).to_be_disabled(timeout=15_000)       # a figure is shown: the button is off (D-1456), so no click can reach the guard
    page.evaluate("Shiny.setInputValue('step_try', Date.now(), {priority: 'event'})")      # a click sent by hand reaches the server guard: the condition belongs to another table than the one shown
    wait_shiny(page)
    expect(page.locator("#shiny-notification-panel")).to_contain_text("is not a place where an audit step can be written", timeout=15_000)
    assert "Nothing was tried" in notices(page)
    assert page.locator("[id^='t3_delete_']").count() == 0, "no step was written"
    page.locator("#trial_discard").click()
    wait_shiny(page)
