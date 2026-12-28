"""test_shiny_smoke.py — headless Playwright smoke tests for SPARMVET_VIZ.

Run (full suite, qa app features):
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa .venv/bin/python -m pytest app/tests/test_shiny_smoke.py -v

Run (developer app features — tests Gallery visibility):
    PYTHONPATH=. SPARMVET_APP_FEATURES=developer .venv/bin/python -m pytest app/tests/test_shiny_smoke.py::TestAppFeaturesMasking -v

Tests are grouped into four tiers:
  T1 — App startup and data analysis recipe load (always fast, always run)
  T2 — App features masking (sidebar nav visibility for the active launch app features)
  T3 — Filter pipeline + T3 audit promotion (highest-risk refactor surface)
  T4 — Data preview grid

Note on app features switching: the app app features is set at launch via SPARMVET_APP_FEATURES env var.
There is no runtime `#app_features_selector` dropdown; runtime switching is not currently wired
to a rendered input. T2 tests reflect the LAUNCH app features only.

The `qa` app features is recommended for CI (ghost_save OFF = deterministic).
"""

import os
import re
import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import give_a_value, open_left_panel, open_plot, panel_title, preview_rows, set_mode, set_view, show_the_plots_table, wait_preview_rows, wait_preview_rows_below
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
OPENING_WAIT_MS = 120_000   # the opening of a recipe builds every table and draws every plot once (D-0326)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _wait_session_groups_open(page: Page, label: str) -> None:
    """Wait until no group of the session panel is still opening, so that a click on a card button reaches the button.

    A group opens with a height animation of about 350 ms (class `collapsing`). While it runs the button is already visible, and
    a click on it can land on the card behind it: the page then never sends the click and no notice comes. The wait is for the
    end of the animation, not a pause."""
    try:
        page.wait_for_function("() => !document.querySelector('#session_groups_accordion .accordion-collapse.collapsing')",
                               timeout=10_000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"[{label}] a group of the session panel was still opening after 10 s") from exc


PLOT_READS = re.compile(r"^Plot reads T[123]")      # the badge names the place the plot reads (walk W2), never "Result"


def _wait_shiny(page: Page, timeout: int = 10_000) -> None:
    """Wait for Shiny to finish all reactive computations (busy indicator clears).

    A page that lost its connection keeps the busy class for ever: that is said at once, as what it is, and not after the
    whole wait as if the app were slow."""
    state = page.wait_for_function(
        "() => !document.documentElement.classList.contains('shiny-busy') ? 'idle'"
        " : (document.querySelector('#shiny-disconnected-overlay') ? 'lost' : false)",
        timeout=timeout
    ).json_value()
    assert state == "idle", "the page lost its connection to the app while it was busy: it can never become idle"


def _open_app(page: Page, base_url: str) -> None:
    """Load the app and wait until the default data analysis recipe has finished its first render.

    Selecting another recipe while that first render is still running let the late first render put the default back
    (found 2026-11-14: the selector showed the default after select_option; the test then waited for a plot that
    never came). The first render must be over before the test chooses.
    """
    page.goto(base_url)
    # the default recipe opens before the page is drawn (every table built, every plot drawn once, D-0326): about 30 s for the demo recipe
    page.wait_for_selector("#data_analysis_recipe_id", timeout=OPENING_WAIT_MS)
    # The page state first: the Shiny connection is up. Before it is, the busy class can be absent only because the first
    # computation has not started, and a wait for "not busy" would pass too early or fail on a loaded machine.
    page.wait_for_function("() => window.Shiny && Shiny.shinyapp && Shiny.shinyapp.isConnected()", timeout=OPENING_WAIT_MS)
    # Then the first render, with the same long wait as every other opening (D-0326): under a load average of 16 the build of
    # every table and plot of the default recipe took longer than the 60 s that stood here; the wait still ends at the state.
    _wait_shiny(page, OPENING_WAIT_MS)


# The page is at rest: the server is not working, no opening cover stands in the place of the theater, and no button that the harness clicked for the test is still there (`example_data_page`
# marks the button it clicks, "Continue" or "Continue this session"; the app takes the question away with the answer that follows the opening). Two pages with a button are at rest too: a question nobody answered (it waits for the test), and a Continue the app REFUSED (the list stays,
# and the app says why in an error notice).
_AT_REST = """() => !document.documentElement.classList.contains('shiny-busy') && !document.querySelector('#home_opening_cover')
  && (!document.querySelector('[data-spv-auto-answered]') || !!document.querySelector('.shiny-notification-error'))"""


def _choose_recipe(page: Page, recipe_id: str) -> None:
    """Select a data analysis recipe and wait until its opening is OVER and it is still the open one.

    "Not busy" alone is not the end of an opening: the app first draws the question of the example data or the list of the sessions and is idle, the harness answers it, and only then the opening
    starts (found 2026-12-19: a test clicked into a page that was still opening the recipe). The waits are on what the page shows: the server took the choice (it became busy after it), then the
    page is at rest."""
    selector = page.locator("#data_analysis_recipe_id")
    page.evaluate("(want) => { const now = document.querySelector('#data_analysis_recipe_id').value; window.__spvChoiceTaken = now === want;"
                  " if (now !== want) jQuery(document).one('shiny:busy', () => { window.__spvChoiceTaken = true; }); }", recipe_id)
    selector.select_option(recipe_id)
    expect(selector).to_have_value(recipe_id)
    page.wait_for_function("() => window.__spvChoiceTaken", timeout=OPENING_WAIT_MS)
    # The first selection of a recipe is its opening (D-0326): every table is built and every plot is drawn once before the theater shows, about 15 s on the
    # largest shipped recipe on an idle machine, so the wait is long.
    page.wait_for_function(_AT_REST, timeout=OPENING_WAIT_MS)
    page.wait_for_timeout(500)
    expect(selector).to_have_value(recipe_id)
    page.wait_for_function(_AT_REST, timeout=OPENING_WAIT_MS)


def _wait_for_fb_col_option(page: Page, value: str, timeout: int = 20_000) -> None:
    """Wait until a specific option appears in #fb_col before selecting it.

    filter_form_ui re-renders after active_home_subtab changes, but the columns
    come from a LazyFrame scan of the target dataset parquet. On first navigation
    to a plot, that parquet may not yet exist — the orchestrator materialises it
    asynchronously, then filter_form_ui re-renders with real columns. This helper
    waits for the option to be present rather than racing against materialisation.
    """
    js = (
        f"() => Array.from(document.querySelectorAll('#fb_col option'))"
        f".some(o => o.value === '{value}')"
    )
    page.wait_for_function(js, timeout=timeout)


def _choose_fb_op(page: Page, op: str, timeout: int = 20_000) -> None:
    """Choose a filter operator once the re-rendered #fb_op offers it.

    After a column is chosen the form is rebuilt and the operator list follows the column's type: an operator picked before
    the rebuilt list holds it is lost or times out. Waits for the option, not for a fixed time.
    """
    page.wait_for_function(
        "(op) => Array.from(document.querySelectorAll('#fb_op option')).some(o => o.value === op)", arg=op, timeout=timeout)
    page.locator("#fb_op").select_option(op)


def _load_data_analysis_recipe(page: Page, base_url: str, data_analysis_recipe_id: str = "1_test_data_ST22_dummy") -> None:
    """Navigate to app, select the test data analysis recipe, and wait for groups to render.

    If the data analysis recipe is already loaded (Quality Control nav visible), skips navigation
    so tests sharing a module-scoped page don't each trigger a fresh Shiny session
    and re-run T1 materialization.
    """
    qc = page.locator(".nav-link:has-text('Quality Control')")
    if qc.count() > 0 and qc.is_visible():
        _wait_shiny(page)
        return
    _open_app(page, base_url)
    _choose_recipe(page, data_analysis_recipe_id)
    # Wait for dynamic_tabs group nav pills — the first group in 1_test_data_ST22_dummy
    # is "Quality Control". This is the slowest step
    # (tier1 materialization + dynamic_tabs render). 60s covers cold-start scenarios.
    # The app says in plain text when the recipe or its data is refused (HOME shows the example-data question with "nothing would be imported: ..."
    # or a refused file): the wait ends at once on that text and fails with it, instead of a blind 60 s timeout.
    handle = page.wait_for_function(
        r"""() => {
            if (Array.from(document.querySelectorAll('.nav-link')).some(e => e.textContent.includes('Quality Control'))) return 'tabs';
            const m = document.body.innerText.match(/[^\n]*(nothing would be imported|lies outside the folders)[^\n]*/);
            return m ? m[0] : null;
        }""", timeout=60_000)
    outcome = handle.json_value()
    assert outcome == "tabs", f"the app refused the recipe or its data: {outcome}"
    _wait_shiny(page)


def _navigate_to_phenotype_plot(page: Page) -> None:
    """Navigate to the Curiosity group -> phenotype_genome_length_fragmentation plot
    (the only plot in 1_test_data_ST22_dummy with an inline jitter layer and no
    recipe-pinned random_state — REPRO-RESHUFFLE-1, #49)."""
    # the state is set here, not left to the tests that ran before: Audit mode draws no group tabs (slice 3b), so a module that ended in Audit mode would hide the tab
    set_mode(page, "exploration")
    curiosity_tab = page.locator(".nav-link:has-text('Curiosity')")
    try:
        curiosity_tab.first.wait_for(state="attached", timeout=20_000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError("The group tab 'Curiosity' is not on the page in Exploration mode: the recipe open now is not the demo recipe, or the page is not drawn") from exc
    curiosity_tab.first.click()
    _wait_shiny(page)
    plot_tab = page.locator(".nav-link:has-text('Phenotype Genome Length Fragmentation')")
    if plot_tab.count() > 0:
        plot_tab.first.click()
        _wait_shiny(page)


def _navigate_to_mlst_plot(page: Page) -> None:
    """Navigate to the AMR/Virulence group → mlst_bar plot (has 'year' numeric column).

    Group label: "💊 AMR and ☠️ Virulence" (from data analysis recipe description field).
    Plot tab: "MLST Bar" (from p_id.replace("_"," ").title() in dynamic_tabs).
    If the plot is not on the page this FAILS (a missing tab is a fault, not a reason to skip).
    """
    # open the plot by its id, whatever the order of the groups (RECIPES-CONSOLIDATE-ST22)
    set_mode(page, "exploration")   # Audit mode has no plot tabs (slice 3b): the state is set here, not left to the tests that ran before
    try:
        page.locator("a.nav-link[data-value='subtab_mlst_bar']").first.wait_for(state="attached", timeout=20_000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError("The plot tab 'MLST Bar' is not on the page in Exploration mode: the recipe open now is not the demo recipe, or the page is not drawn") from exc
    open_plot(page, "mlst_bar")


def _no_render_error(page: Page) -> None:
    """Assert no visible 'Render error' or Python traceback on the page."""
    expect(page.locator("body")).not_to_contain_text("Render error", timeout=5_000)
    expect(page.locator("body")).not_to_contain_text("Traceback", timeout=5_000)


def _open_filters_panel(page: Page) -> None:
    """Expand the Filters accordion panel in the left sidebar.

    The accordion initialises with only 'Data analysis templates' open (home_theater.py).
    The 'Filters' panel only renders when interactivity_enabled=true (developer/qa
    app features) and is collapsed by default — clicking the header expands it so
    #filter_add_row becomes visible.
    """
    open_left_panel(page, "Filters", "#filter_add_row")


# ---------------------------------------------------------------------------
# T1 — Startup
# ---------------------------------------------------------------------------

class TestStartup:
    def test_app_loads(self, page: Page, shiny_app: ShinyAppProc):
        """App responds and shows the project selector."""
        page.goto(shiny_app.url)
        expect(page.locator("#data_analysis_recipe_id")).to_be_visible(timeout=OPENING_WAIT_MS)

    def test_no_startup_errors(self, page: Page, shiny_app: ShinyAppProc):
        """No Python traceback or render errors at startup."""
        page.goto(shiny_app.url)
        page.wait_for_load_state("networkidle", timeout=OPENING_WAIT_MS)
        _no_render_error(page)

    def test_data_analysis_recipe_load(self, page: Page, shiny_app: ShinyAppProc):
        """Loading the data analysis recipe renders at least one navigation link."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _no_render_error(page)
        tabs = page.locator(".nav-link").all()
        assert len(tabs) > 0, "No navigation tabs found after data analysis recipe load"


# ---------------------------------------------------------------------------
# T2 — App features masking (tests the LAUNCH app features only — no runtime switching)
# ---------------------------------------------------------------------------

class TestAppFeaturesMasking:
    def test_sidebar_nav_renders(self, page: Page, shiny_app: ShinyAppProc):
        """sidebar_nav_ui renders and shows the Home tab for any app features."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        expect(page.locator("#sidebar_nav")).to_be_visible()

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("developer", "qa"),
        reason="Gallery only visible for developer/qa app features"
    )
    def test_developer_sees_gallery(self, page: Page, shiny_app: ShinyAppProc):
        """developer/qa app features: Gallery tab is visible in sidebar nav."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        expect(page.locator("#sidebar_nav").get_by_role("tab", name="Gallery", exact=True)).to_be_visible()

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("pipeline-static",),
        reason="Right sidebar hidden only for pipeline-static"
    )
    def test_static_hides_right_sidebar(self, page: Page, shiny_app: ShinyAppProc):
        """pipeline-static app features: right sidebar container excluded from DOM (ADR-052-§1)."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        # Container must be absent — not just empty. A present container still occupies 340px.
        assert page.locator("#audit_sidebar").count() == 0, \
            "Right sidebar container (#audit_sidebar) should be absent from DOM for pipeline-static"

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("pipeline-exploration-simple", "pipeline-static"),
        reason="Gallery/DevStudio visible for advanced+ app features files"
    )
    def test_simple_hides_gallery_and_devstudio(self, page: Page, shiny_app: ShinyAppProc):
        """pipeline-exploration-simple: no Gallery, no Test Lab."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        expect(page.get_by_text("Gallery")).not_to_be_visible()
        expect(page.get_by_text("Test Lab")).not_to_be_visible()


# ---------------------------------------------------------------------------
# T3 — Filter pipeline (highest-risk refactor surface)
# ---------------------------------------------------------------------------

class TestFilterPipeline:
    def test_filter_form_renders(self, page: Page, shiny_app: ShinyAppProc):
        """Filter sidebar renders with Add Row button after data analysis recipe load and panel open."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        expect(page.locator("#filter_add_row")).to_be_visible()

    def test_add_filter_row(self, page: Page, shiny_app: ShinyAppProc):
        """Clicking Add Row with year > 2000 produces a pending filter row.

        Navigates to Results → mlst_bar first (MLST_with_metadata has 'year').
        Note: filter contract correctness is in test_filter_operators.py (21 cases).
        This smoke test verifies the reactive wiring survives the refactor.
        """
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        # MLST_with_metadata parquet may not be ready on first navigation — wait
        # for the filter column picker to include "year" before selecting it.
        _wait_for_fb_col_option(page, "year")
        page.locator("#fb_col").select_option("year")
        _wait_shiny(page)
        _choose_fb_op(page, "gt")
        _wait_shiny(page)
        page.locator("#fb_value").fill("2000")
        page.wait_for_timeout(200)
        page.locator("#filter_add_row").click()
        _wait_shiny(page)
        expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)

    def test_apply_filter_no_crash(self, page: Page, shiny_app: ShinyAppProc):
        """Applying a pending filter does not produce a render error."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        page.locator("#fb_col").select_option(index=1)
        page.wait_for_timeout(300)
        page.locator("#filter_add_row").click()
        page.wait_for_timeout(500)
        page.locator("#filter_apply").click()
        page.wait_for_timeout(1_500)
        _no_render_error(page)

    def test_filter_reset_clears_rows(self, page: Page, shiny_app: ShinyAppProc):
        """Resetting filters clears pending rows (filter_remove_0 disappears)."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        # MLST_with_metadata parquet may not be ready on first navigation — wait
        # for the filter column picker to include "year" before selecting it.
        _wait_for_fb_col_option(page, "year")
        page.locator("#fb_col").select_option("year")
        _wait_shiny(page)
        _choose_fb_op(page, "gt")
        _wait_shiny(page)
        page.locator("#fb_value").fill("2000")
        page.wait_for_timeout(200)
        page.locator("#filter_add_row").click()
        _wait_shiny(page)
        expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)
        page.locator("#filter_reset").click()
        _wait_shiny(page)
        expect(page.locator("#filter_remove_0")).not_to_be_visible()


# ---------------------------------------------------------------------------
# T4-B — The reason gate at "Add to audit pipeline" (AUDIT-GATE-UI-1, FLOW-3): a tried step with no
# reason cannot be added ("Add to audit pipeline" is disabled and one line says why); typing the reason
# unblocks it. Replaces the removed test_reactive_shell.py::test_reactive_audit_gate and the Apply gate
# of the old way; the gate LOGIC is `audit_add.can_add`, this is the UI-level wiring check.
# ---------------------------------------------------------------------------

class TestAuditGate:
    def test_unreasoned_step_blocks_add_then_reason_unblocks_it(
            self, page: Page, shiny_app: ShinyAppProc):
        from app.tests.browser_view import stage_condition, try_staged
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)

        # Switch to Audit mode on T3 — Try only renders in Audit mode (slice B).
        set_mode(page, "audit")
        set_view(page, "T3")
        show_the_plots_table(page)    # a figure is never a place for a step (D-1456): show the table the plot reads

        stage_condition(page, "year", "gt", 2000)
        try_staged(page)

        add_btn = page.locator("button[id^='place_add_']")
        expect(add_btn).to_be_disabled(timeout=8_000)
        expect(page.locator(".spv-trial-add")).to_contain_text("Write a reason to add this step")

        reason_input = page.locator("input[id^='trial_reason_']").first
        expect(reason_input).to_be_visible(timeout=8_000)
        reason_input.fill("Test: dropping pre-2000 samples for AUDIT-GATE-UI-1.")
        reason_input.press("Tab")
        _wait_shiny(page)

        expect(add_btn).to_be_enabled(timeout=8_000)


# ---------------------------------------------------------------------------
# T4-C — HOM-08 (Eve, 2026-11-08): the header strip (slice B: the mode and the data choice)
# used a hardcoded default every time dynamic_tabs re-rendered
# for any reason — including a workspace switch — silently discarding
# whatever the user had actually picked. Fixed by reading the current choice (the reactive
# value the radio feeds), isolated.
# ---------------------------------------------------------------------------

class TestTierPersistence:
    def test_the_data_choice_and_the_mode_survive_a_workspace_switch(self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        set_mode(page, "exploration")       # a test before this one can leave the page in Audit mode, where "Table to view" is not drawn (slice 3a)
        page.wait_for_selector("#data_view", timeout=15_000)

        set_view(page, "T1")
        set_mode(page, "audit")
        expect(page.locator("#data_view")).to_have_count(0, timeout=10_000)       # slice 3a: "Table to view" is not drawn in Audit mode

        page.get_by_text("Gallery", exact=True).click()
        _wait_shiny(page)
        page.get_by_text("Home", exact=True).click()
        _wait_shiny(page)

        expect(page.locator("#home_mode input[value=audit]")).to_be_checked(timeout=8_000)
        set_mode(page, "exploration")
        page.wait_for_selector("#data_view", timeout=15_000)
        expect(page.locator("#data_view input[value=T1]")).to_be_checked(timeout=8_000)       # Exploration kept its own choice
        set_view(page, "T3")


class TestNoJoinsRecipe:
    """A data analysis recipe with no joins: block at all (plots target a bare data schema
    directly) used to fail HOME with "Data Assembly Failed: No assembly or data_schema
    'Untitled_Collection' found" (issue #24, Eve, 2026-11-08: "If there is no join in the
    recipe then well there is just no join. The plots can just be made by data that are not
    joined with anything else."). Fixed in active_collection_id() (app/src/server.py) —
    falls back to the first plot's bare target_dataset instead of the placeholder string,
    which materialize_tier1's Path A does recognise as a real dataset id."""

    def test_plots_render_without_a_join(self, page: Page, shiny_app: ShinyAppProc):
        # Load a different recipe first and deliberately wait it out — a leftover plot
        # image from this recipe must not let a loose "any .shiny-plot-output img exists"
        # assertion pass vacuously once we switch to the no-joins recipe below.
        _open_app(page, shiny_app.url)
        _choose_recipe(page, "1_test_data_ST22_dummy")
        _wait_shiny(page)
        page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=20_000)

        _choose_recipe(page, "3_test_no_joins")
        _wait_shiny(page)
        page.wait_for_timeout(1_000)  # let a failed assembly's error banner actually land

        expect(page.get_by_text("Data Assembly Failed", exact=False)).to_have_count(0)
        # Content unique to this recipe — can't be satisfied by a stale image left over
        # from the previous recipe the way a bare ".shiny-plot-output img" check could.
        expect(page.get_by_role("tab", name="No Joins")).to_be_visible(timeout=8_000)
        expect(page.get_by_role("tab", name="Sequence Type Counts")).to_be_visible(timeout=8_000)      # the role: the guide of the recipe holds the same words, hidden
        expect(page.get_by_role("img", name="Plot: sequence_type_counts")).to_be_visible(timeout=8_000)

        _choose_recipe(page, "1_test_data_ST22_dummy")
        _wait_shiny(page)


class TestRecipeSwitchPlotRender:
    """A data analysis recipe switch leaves the first plot sub-tab blank until clicked (found by
    Eve, 2026-11-08): `plots_card`'s selected= passed the OLD recipe's saved sub-tab id
    unconditionally, even when it matches none of the new recipe's plot_ids — so Bootstrap/Shiny
    never marks any pane genuinely active server-side. Fixed by guarding it the same way the
    outer group-level selected=_saved_group was already guarded."""

    def test_first_plot_renders_without_a_click_after_recipe_switch(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        # Deliberately NOT using _load_data_analysis_recipe's shared-session reuse — this
        # test needs a known-clean starting state (no stale active_plot_subtab from
        # whatever an earlier test in this module-scoped page left behind), so it does
        # its own fresh page.goto() regardless of where it runs in the file.
        _open_app(page, shiny_app.url)
        _choose_recipe(page, "1_test_data_ST22_dummy")
        page.wait_for_selector(".nav-link:has-text('Quality Control')", timeout=20_000)
        _wait_shiny(page)
        page.get_by_role("tab", name="QC Reads Horizontal Barplot").click()      # the role: the guide of the recipe names the plot too, hidden
        _wait_shiny(page)

        _choose_recipe(page, "3_test_no_joins")   # was 1_Abromics_general_pipeline (dropped 2026-11-29): RE-POINTED, NOT RUN in the builder session
        _wait_shiny(page)
        # No tab click here — the bug was that the plot stayed blank indefinitely without one.
        expect(page.get_by_role("img", name="Plot: sequence_type_counts")).to_be_visible(timeout=8_000)      # by name: not a picture left from the recipe before

        # Leave the shared page back on the suite's default recipe so later tests in
        # this module aren't affected by this test's recipe switch. Found live, 2026-11-10:
        # the other recipe of that time (`1_Abromics_general_pipeline`, dropped 2026-11-29) ALSO had a "Quality Control" group, so
        # _load_data_analysis_recipe's shared-session shortcut (checks only that the
        # "Quality Control" nav-link is visible) can't tell the two recipes apart — a
        # later test that relies on that shortcut can run against the wrong recipe if
        # this restore is still in flight. Wait for the selector's own value, not just a
        # tab label both recipes share.
        _choose_recipe(page, "1_test_data_ST22_dummy")
        expect(page.locator("#data_analysis_recipe_id")).to_have_value("1_test_data_ST22_dummy")
        # Wait for a plot sub-tab name unique to ST22 dummy (not just "Quality Control",
        # which both recipes have) — proof the DOM actually switched, not just the <select>.
        expect(page.get_by_role("tab", name="QC Reads Horizontal Barplot")).to_be_visible(timeout=20_000)
        _wait_shiny(page)


# ---------------------------------------------------------------------------
# T5 — Phase 25 sidebar panels (accordion structure, ADR-052)
# ---------------------------------------------------------------------------

_PIPELINE_APP_FEATURES = {"pipeline-static", "pipeline-exploration-simple"}
_INTERACTIVE_APP_FEATURES = {"pipeline-exploration-advanced", "standalone",
                         "developer", "qa"}


class TestPhase25Panels:
    def test_accordion_renders(self, page: Page, shiny_app: ShinyAppProc):
        """#nav_accordion is present after startup (Phase 25-E accordion structure)."""
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        expect(page.locator("#nav_accordion")).to_be_visible()

    def test_data_import_panel_visible_for_exploration_app_features(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """Data Import accordion panel is present for interactive/exploration app features files.

        For exploration app features files (developer, qa, advanced, independent),
        the panel shows upload controls in addition to the source-file listing.
        Phase 25-F wiring: data_import_ui output is registered and renders.
        """
        if _LAUNCH_APP_FEATURES in _PIPELINE_APP_FEATURES:
            pytest.skip("Data Import upload controls absent for pipeline app features files")
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        accordion = page.locator("#nav_accordion")
        expect(accordion.get_by_text("Data Import")).to_be_visible()

    def test_info_panel_shows_the_info_block_of_the_open_data_analysis_recipe(self, page: Page, shiny_app: ShinyAppProc):
        """The Info panel lists what is written under info: of the open data analysis recipe, and opening
        a data analysis recipe does not rebuild the sidebar (the Filters and Export panels keep working)."""
        _load_data_analysis_recipe(page, shiny_app.url)
        accordion = page.locator("#nav_accordion")
        accordion.get_by_text("Info", exact=True).first.click()
        expect(page.locator("#data_analysis_recipe_info_ui")).to_contain_text("ST22 Dummy Dataset")
        expect(page.locator("#data_analysis_recipe_info_ui")).to_contain_text("version")

    def test_test_lab_left_sidebar_shows_only_its_own_panels(self, page: Page, shiny_app: ShinyAppProc):
        """Test Lab's left sidebar is the menu of its tools (an accordion, one section per tool) and the alerts, not Home's slot list (finding F-01, .claude/tasks/uml_findings.md: switching
        to Test Lab once showed the full Home panel set, Filters, Export, Session, which have no meaning there).

        The test waits for the Test Lab menu itself. It used to wait for `#nav_accordion`, which Home's sidebar already holds: while the opening of Home's recipe was still running (about 20 s,
        the server is busy), the click on Test Lab had not drawn the new sidebar yet, so the test looked at Home's panels and failed (cause found 2026-12-20)."""
        if _LAUNCH_APP_FEATURES not in {"developer", "qa"}:
            pytest.skip("Test Lab is only enabled for developer and qa app features")
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
        left = page.locator("#nav_sidebar")
        expect(left.get_by_role("button", name="Prepare and check files", exact=True)).to_be_visible(timeout=OPENING_WAIT_MS)
        for home_panel in ("Filters", "Reproducibility bundle", "Session", "Data analysis templates", "Data Import"):
            expect(panel_title(left, home_panel)).not_to_be_visible(timeout=OPENING_WAIT_MS)      # HOME's panels leave when its sidebar is drawn again (the server is busy while HOME opens)

    def test_test_lab_right_sidebar_shows_only_the_decisions(self, page: Page, shiny_app: ShinyAppProc):
        """The right sidebar of Test Lab holds the decisions and nothing else (Eve, 2026-12-20): the list of the five earlier tools that issue #55 once put there is gone, the tools are chosen in
        the left panel. Before the opening ends, the right panel of the previous space may still be on the page, so the test waits for Test Lab's own line."""
        if _LAUNCH_APP_FEATURES not in {"developer", "qa"}:
            pytest.skip("Test Lab is only enabled for developer and qa app features")
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        page.locator("#sidebar_nav").get_by_text("Test Lab").first.click()
        right = page.locator("#audit_sidebar")
        expect(right).to_contain_text("Decisions appear here after the files are checked", timeout=OPENING_WAIT_MS)
        for tool_name in ("Dummy data", "Anonymise"):
            expect(right.get_by_text(tool_name, exact=True)).to_have_count(0)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("developer", "qa"),
        reason="Gallery only visible for developer/qa app features",
    )
    def test_gallery_left_sidebar_shows_alerts(self, page: Page, shiny_app: ShinyAppProc):
        """Alerts (notification_log) moved to Gallery's LEFT sidebar, 2026-11-08 (issue #33):
        Gallery's right sidebar is mostly empty/reserved for future modules, and alerts must
        stay reachable there regardless (same reasoning as Home's earlier fix)."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        page.locator("#sidebar_nav").get_by_text("Gallery", exact=True).first.click()
        page.wait_for_selector("#gallery_sidebar_accordion", timeout=OPENING_WAIT_MS)
        # each user space has an Alerts output of its own (fc57874e2); HOME's plain id must be gone, so that HOME's panel, still on the page for a moment, cannot stand in for this one
        panel = page.locator("#sidebar_tools_ui #notification_log_gallery_ui")
        expect(panel).to_be_visible(timeout=OPENING_WAIT_MS)      # the left panel is drawn when the server is free of the opening
        expect(panel.locator("#notification_log_accordion")).to_contain_text("Alerts (")
        expect(page.locator("#notification_log_panel_ui")).to_have_count(0, timeout=15_000)
        assert page.locator("#audit_sidebar #notification_log_gallery_ui").count() == 0, \
            "Alerts must not also render in the right sidebar (no duplicate DOM id, REG-10)"

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("developer", "qa"),
        reason="Blueprint only visible for developer/qa app features",
    )
    def test_blueprint_left_sidebar_shows_alerts(self, page: Page, shiny_app: ShinyAppProc):
        """Alerts (notification_log) in Blueprint's LEFT sidebar: BLUEPRINT's own Alerts panel, with its own lines only (D-1383, D-1412)."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=OPENING_WAIT_MS)
        page.locator("#sidebar_nav").get_by_text("Blueprint Architect").first.click()
        page.wait_for_selector(".spv-bp-screen", timeout=20_000)
        # each user space has an Alerts output of its own (fc57874e2); HOME's plain id must be gone, so that HOME's panel, still on the page for a moment, cannot stand in for this one
        panel = page.locator("#sidebar_tools_ui #notification_log_blueprint_ui")
        expect(panel).to_be_visible(timeout=OPENING_WAIT_MS)      # the left panel is drawn when the server is free of the opening
        expect(panel.locator("#notification_log_accordion")).to_contain_text("Alerts (")
        expect(page.locator("#notification_log_panel_ui")).to_have_count(0, timeout=15_000)
        assert page.locator("#audit_sidebar #notification_log_blueprint_ui").count() == 0, \
            "Alerts must not also render in the right sidebar (no duplicate DOM id, REG-10)"

    def test_global_export_panel_visible(self, page: Page, shiny_app: ShinyAppProc):
        """Export/Import accordion panel is always present (renamed from 'Global Export' in
        export redesign 2026-05-04; renamed again 'Export' -> 'Export / Import' issue #54)."""
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        accordion = page.locator("#nav_accordion")
        expect(accordion.get_by_text("Reproducibility bundle", exact=True)).to_be_visible()

    def test_import_a_bundle_block_is_findable_above_export_form(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """Regression guard for issue #54 (found live, twice, 2026-11-10): a bundle-import
        control that merely *exists in the DOM* passed every structural test while still being
        practically unfindable, buried below ~10 export-form fields. This asserts the thing a
        human actually experiences: opening the panel, "Import bundle" is the first heading
        seen, strictly above "Bundle label / name" (the first field of the Export form) in
        vertical position -- not just present somewhere in the accordion panel."""
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        accordion = page.locator("#nav_accordion")
        accordion.get_by_text("Reproducibility bundle", exact=True).click()
        import_heading = page.get_by_text("⬇ Import bundle", exact=True)
        export_heading = page.get_by_text("Bundle label / name", exact=False)
        # the panel is drawn when the first recipe is open: the answer to the example-data question starts that opening, so the wait is the opening's (the default 5 s is too short)
        expect(import_heading).to_be_visible(timeout=OPENING_WAIT_MS)
        expect(export_heading).to_be_visible()
        import_box = import_heading.bounding_box()
        export_box = export_heading.bounding_box()
        assert import_box["y"] < export_box["y"], (
            f"'Import bundle' (y={import_box['y']}) must appear above "
            f"'Bundle label / name' (y={export_box['y']}) -- it regressed back to being "
            "buried below the export form."
        )

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in ("pipeline-static", "pipeline-exploration-simple"),
        reason="Data analysis templates only absent for pipeline app features files"
    )
    def test_data_analysis_recipe_choice_hidden_for_pipeline_static(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """pipeline-static/simple: Data analysis templates panel excluded from accordion DOM.

        data_analysis_recipe_selector.visible=false means the panel is never added to the
        accordion panels list — it is structurally absent, not just CSS-hidden.
        """
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        accordion = page.locator("#nav_accordion")
        assert accordion.get_by_text("Data analysis templates").count() == 0, \
            "Data analysis templates panel should be absent from accordion for pipeline app features files"

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES,
        reason="Session panel only present for interactive app features files"
    )
    def test_session_management_panel_visible(self, page: Page, shiny_app: ShinyAppProc):
        """Session panel accordion panel present for interactive app features files (Phase 25-G)."""
        page.goto(shiny_app.url)
        # the page is drawn after the opening of the default recipe (D-0326): 19-20 s measured on 2026-12-02 on a cold app process
        page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
        accordion = page.locator("#nav_accordion")
        expect(accordion.get_by_text("Session", exact=True)).to_be_visible()


# ---------------------------------------------------------------------------
# HOM-53/HOM-54 — Session list refresh without reload + bulk delete
# ---------------------------------------------------------------------------

@pytest.mark.skipif(
    _LAUNCH_APP_FEATURES not in _INTERACTIVE_APP_FEATURES,
    reason="Session panel only present for interactive app features files"
)
@pytest.mark.usefixtures("no_stored_sessions")
class TestSessionListRefresh:
    """Seeds real session ghosts under the same `user_data` location the test app's
    own local-dev deployment resolves to (tmp/UI_TEST/user/), then drives the panel
    through the browser. Matches the production path: app/src/server.py builds
    SessionManager(bootloader.get_location("user_data"))."""

    def _make_session_manager(self):
        from app.src.bootloader import bootloader
        from app.modules.session_manager import SessionManager
        return SessionManager(bootloader.get_location("user_data"))

    def _seed_session(self, sm, tmp_path, label: str):
        from app.modules.session_manager import SessionManager
        recipe = tmp_path / f"{label}.yaml"
        recipe.write_text(
            f"id: {label}\n"
            "analysis_groups:\n  g:\n    label: G\n    plots:\n      p:\n        label: P\n"
            "        spec:\n          target_dataset: C\n          mapping: {x: a}\n"
            "          layers:\n            - name: plotnine_geom_bar\n"
        )
        data = tmp_path / f"{label}.tsv"
        data.write_text("a\tb\n1\t2\n")
        msig = SessionManager.compute_data_analysis_recipe_sha256(recipe)
        return sm.ensure_register(label, {"d": {"path": str(data), "sha256": SessionManager.compute_data_batch_hash({"d": data})}})["session_id"]

    def _home_loaded(self, page: Page) -> None:
        """Wait until HOME has drawn its plot area (the plot's accordion is on the page) and Shiny is idle. The Session panel is drawn again whenever `home_state` changes, and the
        plot accordion writes to it when it first appears (`_track_plot_collapse`): a test that opens a session group before that write finds the group closed again (found 2026-11-27 with
        slice 3b of the Audit flow, which draws the plot area one step later than the page; the panel used to redraw on any change of `home_state`; fixed in `session_handlers.py` (it reads only the session key and the apply count), the wait stays: it is also the end of the page's first draw)."""
        page.wait_for_selector(".spv-plot-accordion", timeout=90_000)
        _wait_shiny(page, 60_000)

    def _open_session_group(self, page: Page, label: str) -> None:
        """Sessions are grouped by data_analysis_recipe_id in a nested accordion
        (session_groups_accordion, 📁 {id}) — expand the group our seeded session
        belongs to before looking for its Delete button."""
        page.wait_for_selector("#session_groups_accordion", timeout=10_000)
        item = page.locator("#session_groups_accordion .accordion-item").filter(has=page.locator(".accordion-button", has_text=f"📁 {label}")).first
        expect(item).to_be_visible(timeout=10_000)
        # Open the group only when it is closed: a click on an open group closes it (the panel is drawn again when the list changes, and a group may be open when the helper arrives).
        if "collapsed" in (item.locator(".accordion-button").get_attribute("class") or ""):
            item.locator(".accordion-button").click()
            _wait_shiny(page)
        expect(item.locator(".accordion-collapse")).to_have_class(re.compile(r"\bshow\b"), timeout=10_000)
        _wait_session_groups_open(page, label)

    def test_delete_one_session_refreshes_without_reload(self, page: Page, shiny_app: ShinyAppProc, tmp_path):
        sm = self._make_session_manager()
        key = self._seed_session(sm, tmp_path, "hom53_single")
        try:
            page.goto(shiny_app.url)
            page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
            self._home_loaded(page)
            page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
            _wait_shiny(page)
            self._open_session_group(page, "hom53_single")

            safe_sk = key.replace(":", "_")
            delete_btn = page.locator(f"#session_delete_{safe_sk}")
            expect(delete_btn).to_be_visible(timeout=10_000)

            delete_btn.click()
            page.locator("#session_delete_one_confirm").click()   # D-0378: Delete asks first
            _wait_shiny(page)

            # No page.reload() — the fix is that the panel re-renders on its own.
            expect(page.locator(f"#session_delete_{safe_sk}")).to_have_count(0, timeout=8_000)
        finally:
            sm.delete_session(key)

    def test_delete_all_sessions_requires_confirm_then_clears_list(self, page: Page, shiny_app: ShinyAppProc, tmp_path):
        sm = self._make_session_manager()
        key_a = self._seed_session(sm, tmp_path, "hom54_a")
        key_b = self._seed_session(sm, tmp_path, "hom54_b")
        try:
            page.goto(shiny_app.url)
            page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
            self._home_loaded(page)
            page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
            _wait_shiny(page)
            self._open_session_group(page, "hom54_a")
            self._open_session_group(page, "hom54_b")

            expect(page.locator(f"#session_delete_{key_a.replace(':', '_')}")).to_be_visible(timeout=10_000)
            expect(page.locator(f"#session_delete_{key_b.replace(':', '_')}")).to_be_visible(timeout=10_000)

            page.locator("#session_delete_all_btn").click()
            _wait_shiny(page)

            # Confirm modal must appear — delete-all is gated, not immediate.
            confirm_btn = page.locator("#session_delete_all_confirm")
            expect(confirm_btn).to_be_visible(timeout=8_000)

            confirm_btn.click()
            _wait_shiny(page)

            expect(page.locator(f"#session_delete_{key_a.replace(':', '_')}")).to_have_count(0, timeout=8_000)
            expect(page.locator(f"#session_delete_{key_b.replace(':', '_')}")).to_have_count(0, timeout=8_000)
        finally:
            sm.delete_session(key_a)
            sm.delete_session(key_b)

    def test_session_label_saves_on_blur(self, page: Page, shiny_app: ShinyAppProc, tmp_path):
        """REPRO-SESSION-LABELS-1 (#50): typing a description and clicking away saves
        it — no separate Save button, and no session_list_version bump needed (the
        box already shows what was typed)."""
        sm = self._make_session_manager()
        key = self._seed_session(sm, tmp_path, "hom50_label")
        try:
            # D-0724, D-1708: a session has a default label that the user can edit (recipe and the day the session was made), so a fresh session is not unlabelled
            default_label = sm.get_session_label(key)
            assert default_label.startswith("hom50_label (20"), f"the default label is not the decided one: {default_label!r}"

            page.goto(shiny_app.url)
            page.wait_for_selector("#nav_accordion", timeout=OPENING_WAIT_MS)
            self._home_loaded(page)
            page.locator("#nav_accordion").get_by_text("Session", exact=True).first.click()
            _wait_shiny(page)
            self._open_session_group(page, "hom50_label")

            safe_sk = key.replace(":", "_")
            label_input = page.locator(f"#session_label_input_{safe_sk}")
            expect(label_input).to_be_visible(timeout=10_000)

            label_input.fill("ST22 outbreak analysis, dataset batch Jan2025")
            label_input.press("Tab")  # update_on="blur" — only commits once focus leaves
            _wait_shiny(page)

            # The label is written by the server after the blur reaches it: poll the file (a flake found 2026-11-14,
            # `_wait_shiny` can return before the server has started on the event).
            expected = "ST22 outbreak analysis, dataset batch Jan2025"
            assert expected != default_label
            for _ in range(50):
                if sm.get_session_label(key) == expected:
                    break
                page.wait_for_timeout(100)
            assert sm.get_session_label(key) == expected
        finally:
            sm.delete_session(key)


# ---------------------------------------------------------------------------
# Reshuffle control (REPRO-RESHUFFLE-1, #49)
# ---------------------------------------------------------------------------

class TestReshuffleControl:
    """The module-scoped page is shared with every other class in this file (same
    convention TestViewBadges documents): navigating to the Curiosity group here must
    not leave later tests (e.g. TestViewBadges._open_plot, which assumes Quality
    Control is the active group) stranded on a tab their own locators can't see."""

    def _restore_to_quality_control(self, page: Page) -> None:
        qc_tab = page.locator(".nav-link:has-text('Quality Control')")
        if qc_tab.count() > 0:
            qc_tab.first.click()
            _wait_shiny(page)

    def test_hidden_on_a_jitter_plot_whose_recipe_writes_its_seed(self, page: Page, shiny_app: ShinyAppProc):
        """The phenotype plot writes `random_state: 0` on its jitter layer (SEED-HOLDS-1): the recipe fixes the seed, so
        there is nothing to reshuffle. The control IS shown, and click-and-pin works, on a recipe that writes no seed:
        test_shiny_seed_places.py (it edits the plot file for its own app)."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _navigate_to_phenotype_plot(page)
        try:
            page.wait_for_selector("#plot_group_phenotype_genome_length_fragmentation", timeout=10_000)
            expect(
                page.locator("#plot_reshuffle_btn_phenotype_genome_length_fragmentation")
            ).to_have_count(0)
        finally:
            self._restore_to_quality_control(page)

    def test_absent_on_a_plot_with_no_jitter_layer(self, page: Page, shiny_app: ShinyAppProc):
        """Quality Control's assembly_quality_dotplot has no jitter layer at all —
        the control must not render there. Already ends on Quality Control."""
        _load_data_analysis_recipe(page, shiny_app.url)
        self._restore_to_quality_control(page)
        plot_tab = page.locator(".nav-link:has-text('Assembly Quality Dotplot')")
        assert plot_tab.count() > 0, "The sub-tab 'Assembly Quality Dotplot' is not on the page after the return to Quality Control"
        plot_tab.first.click()
        _wait_shiny(page)
        page.wait_for_selector("#plot_group_assembly_quality_dotplot", timeout=10_000)
        expect(page.locator("#plot_reshuffle_btn_assembly_quality_dotplot")).to_have_count(0)


# ---------------------------------------------------------------------------
# T4 — Data preview
# ---------------------------------------------------------------------------

class TestDataPreview:
    def test_data_preview_renders(self, page: Page, shiny_app: ShinyAppProc):
        """Data preview grid renders without errors after data analysis recipe load."""
        _load_data_analysis_recipe(page, shiny_app.url)
        page.wait_for_selector("#home_data_preview", timeout=15_000)
        _no_render_error(page)
        expect(page.locator("#home_data_preview")).to_be_visible()


# ---------------------------------------------------------------------------
# T5 — View badges (issue #17): what the plot and the data preview show now
# ---------------------------------------------------------------------------

class TestViewBadges:
    """A small HTML badge next to the plot and in the data preview title. The tests restore the
    choices at the end, because the module-scoped page is shared."""

    PLOT_BADGE = "[id^='plot_badge_'] .spv-view-badge"
    DATA_BADGE = "#home_data_preview_badge .spv-view-badge"

    def _open_plot(self, page: Page) -> None:
        """After a data analysis recipe switch no plot tab is selected (own finding), so click the first one."""
        page.locator(".nav-link:has-text('QC Reads Horizontal Barplot')").first.click()
        _wait_shiny(page)

    def _choose(self, page: Page, group: str, value: str) -> None:
        if group == "home_mode":
            set_mode(page, value)   # waits for the control and for the server, and clicks again when a redraw undid the click
            return
        _wait_shiny(page)
        page.locator(f"#{group} input[value={value}]").check(force=True)
        _wait_shiny(page)

    def test_the_plot_is_the_result_and_the_table_starts_on_t3(self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        self._open_plot(page)
        expect(page.locator(self.PLOT_BADGE).first).to_have_text(PLOT_READS, timeout=15_000)
        expect(page.locator(self.DATA_BADGE)).to_have_text("Viewing: T3", timeout=15_000)

    def test_plot_badge_follows_the_mode_and_says_when_the_audited_plot_is_the_result(
            self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        self._open_plot(page)
        self._choose(page, "home_mode", "audit")
        try:
            expect(page.locator(self.PLOT_BADGE).first).to_have_text("Plot: Audited", timeout=15_000)
            # no audited step yet: the audited plot is identical to the place it reads
            expect(page.locator("[id^='plot_badge_'] .spv-view-note").first).to_contain_text(re.compile(r"identical to T[123]"), timeout=15_000)
        finally:
            self._choose(page, "home_mode", "exploration")
        expect(page.locator(self.PLOT_BADGE).first).to_have_text(PLOT_READS, timeout=15_000)

    def test_data_badge_follows_the_data_choice_and_is_independent_of_the_plot(
            self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        self._open_plot(page)
        self._choose(page, "data_view", "T1")
        try:
            expect(page.locator(self.DATA_BADGE)).to_have_text("Viewing: T1", timeout=15_000)
            expect(page.locator(self.PLOT_BADGE).first).to_have_text(PLOT_READS)   # a plot is never drawn from T1
        finally:
            self._choose(page, "data_view", "T3")
        expect(page.locator(self.DATA_BADGE)).to_have_text("Viewing: T3", timeout=15_000)

    def test_the_badge_is_html_and_not_part_of_the_plot_image(self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        self._open_plot(page)
        badge = page.locator(self.PLOT_BADGE).first
        expect(badge).to_be_visible(timeout=15_000)
        # the badge is a sibling of the plot output, not inside the <img> the plot is drawn as
        assert badge.evaluate("e => !e.closest('img') && !!e.closest('[id^=plot_badge_]')")


# ---------------------------------------------------------------------------
# T6 - Exploration filters preview on every table of the data choice (ADR-098, issue #56, HOM-09; slice B)
# ---------------------------------------------------------------------------

class TestPreviewFiltersOnReferenceViews:
    """GUARDED: a filter must change what the user sees on the table of the view shown, whichever it is.
    The old gate (ADR-085) accepted the filter and silently showed unfiltered data."""

    GRID_ROWS = "#home_data_preview tbody tr"

    def _rows(self, page: Page) -> int:
        """The number of rows the preview says its table has (the badge, D-0488). The grid shows a window of at most 100 rows and has no
        summary line, so neither its row count nor its text can tell a filter applied from none; the badge's count can."""
        page.wait_for_selector(self.GRID_ROWS, timeout=15_000)
        return preview_rows(page)

    def test_filter_shrinks_the_result_preview_and_reset_restores_it(
            self, page: Page, shiny_app: ShinyAppProc):
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        page.locator(".nav-link:has-text('QC Reads Horizontal Barplot')").first.click()
        _wait_shiny(page)
        before = self._rows(page)
        page.locator("#fb_col").select_option(index=1)
        _wait_shiny(page)
        page.locator("#fb_op").select_option("ne")
        _wait_shiny(page)
        give_a_value(page)
        page.locator("#filter_add_row").click()
        _wait_shiny(page)
        page.locator("#filter_apply").click()
        _wait_shiny(page)
        expect(page.locator("#home_data_preview_badge .spv-view-note", has_text="preview filter")).to_contain_text(
            "preview filter(s) on, not saved", timeout=15_000)
        try:
            wait_preview_rows_below(page, before)
            assert 0 < preview_rows(page) < before
        finally:
            # trash, not Reset: Reset also clears the value widget, which the next test needs
            page.locator("#filter_remove_0").click()
            _wait_shiny(page)
        wait_preview_rows(page, before)   # removed: back to the first count

    def test_removing_an_applied_row_updates_the_view_without_apply(
            self, page: Page, shiny_app: ShinyAppProc):
        """GUARDED: the trash icon undoes a filter at once; the user does not press Apply again."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        page.locator(".nav-link:has-text('QC Reads Horizontal Barplot')").first.click()
        _wait_shiny(page)
        before = self._rows(page)
        page.locator("#fb_col").select_option(index=1)
        _wait_shiny(page)
        page.locator("#fb_op").select_option("ne")
        _wait_shiny(page)
        give_a_value(page)
        page.locator("#filter_add_row").click()
        expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)
        page.locator("#filter_apply").click()
        _wait_shiny(page)
        note = page.locator("#home_data_preview_badge .spv-view-note", has_text="preview filter")
        expect(note).to_be_visible(timeout=15_000)
        page.locator("#filter_remove_0").click()
        _wait_shiny(page)
        expect(note).to_have_count(0, timeout=15_000)
        wait_preview_rows(page, before)

    def test_a_preview_filter_never_changes_the_plot(self, page: Page, shiny_app: ShinyAppProc):
        """GUARDED (Eve, 2026-11-11; slice B, D-0019, D-0311, D-0327): Apply changes the table of the view shown, never a plot.
        Exploration has one plot, the Result. What protects "an exploration filter never changes the plot" are the picture asserts
        at one width (Exploration, every view). Switching to Audit mode removes the filters (with a notice, D-0311); the tail checks
        that nothing of the filter is left and that no audit step exists. The picture is not compared ACROSS the mode switch in this
        test only (the right panel opens, the width changes, so `src` differs for the same data; D-0465, D-0466); elsewhere a test
        that goes up to the plot compares the picture."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        page.locator(".nav-link:has-text('QC Reads Horizontal Barplot')").first.click()
        _wait_shiny(page)
        img = page.locator(".shiny-plot-output img").first
        expect(img).to_be_visible(timeout=15_000)
        src_before = img.get_attribute("src")
        page.wait_for_selector("#home_data_preview tbody tr", timeout=15_000)
        page.locator("#fb_col").select_option(index=1)
        _wait_shiny(page)
        page.locator("#fb_op").select_option("ne")
        _wait_shiny(page)
        give_a_value(page)
        page.locator("#filter_add_row").click()
        expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)
        page.locator("#filter_apply").click()
        _wait_shiny(page)
        try:
            page.wait_for_timeout(1_500)
            assert page.locator(".shiny-plot-output img").first.get_attribute("src") == src_before
            expect(page.locator("[id^='plot_badge_'] .spv-view-note", has_text="table only")).to_be_visible()
            for view in ("T1", "T3"):                # whatever table the plot offers is viewed (this plot offers no named T2), the plot is the Result
                set_view(page, view)
                page.wait_for_timeout(500)
                assert page.locator(".shiny-plot-output img").first.get_attribute("src") == src_before, view
            set_mode(page, "audit")                  # the filters do not exist in Audit mode: they are removed, and the user is told
            expect(page.locator("#shiny-notification-panel")).to_contain_text("The filters were removed", timeout=15_000)
            # Not compared with the Exploration picture (other width; D-0465, D-0375, D-0385). After the switch: no filter row is
            # left (D-0311), no audit step exists (badge "Plot: Audited", "identical to the Result"). The picture is not compared
            # here (D-0466, this test only; an Audit baseline at the same width was tried and failed 1 run in 8, so it was dropped).
            # The table text is NOT asserted: the grid is virtualised (24 row elements of the 42 rows in the page), so its text cannot
            # show the plot's table.
            expect(page.locator("#filter_remove_0")).to_have_count(0)
            expect(page.locator("[id^='plot_badge_'] .spv-view-badge").first).to_have_text("Plot: Audited", timeout=15_000)
            expect(page.locator("[id^='plot_badge_'] .spv-view-note").first).to_contain_text(re.compile(r"identical to T[123]"), timeout=15_000)
        finally:
            set_mode(page, "exploration")
            set_view(page, "T3")
            if page.locator("#filter_remove_0").count():
                page.locator("#filter_remove_0").click()
                _wait_shiny(page)

    def test_a_preview_filter_never_changes_a_plot_that_reads_a_named_t2(self, page: Page, shiny_app: ShinyAppProc):
        """The same guarantee on a plot that offers a NAMED T2 (D-1410, D-1420; the plot `mlst_bar` reads the named T2 `samples_with_era`, so its choices are Source, T1, `T2:samples_with_era`
        and `T3` = that T2): an Applied filter changes the table shown, never the plot, whichever of these places is viewed. The first test above covers a plot with no named T2."""
        _load_data_analysis_recipe(page, shiny_app.url)
        _open_filters_panel(page)
        _navigate_to_mlst_plot(page)
        set_view(page, "T2")                         # the one named T2 of this plot
        img = page.locator(".shiny-plot-output img[alt='Plot: mlst_bar']")
        expect(img).to_be_visible(timeout=15_000)
        src_before = img.get_attribute("src")
        page.wait_for_selector("#home_data_preview tbody tr", timeout=15_000)
        page.locator("#fb_col").select_option(index=1)
        _wait_shiny(page)
        page.locator("#fb_op").select_option("ne")
        _wait_shiny(page)
        give_a_value(page)
        page.locator("#filter_add_row").click()
        expect(page.locator("#filter_remove_0")).to_be_visible(timeout=5_000)
        page.locator("#filter_apply").click()
        _wait_shiny(page)
        try:
            expect(page.locator("#home_data_preview_badge .spv-view-note", has_text="preview filter")).to_be_visible(timeout=15_000)    # the table shown IS filtered
            page.wait_for_timeout(1_500)
            assert page.locator(".shiny-plot-output img[alt='Plot: mlst_bar']").get_attribute("src") == src_before, "the plot changed with the filter on the named T2"
            for view in ("T1", "T2", "T3"):
                set_view(page, view)
                page.wait_for_timeout(500)
                assert page.locator(".shiny-plot-output img[alt='Plot: mlst_bar']").get_attribute("src") == src_before, view
        finally:
            set_view(page, "T2")
            if page.locator("#filter_remove_0").count():
                page.locator("#filter_remove_0").click()
                _wait_shiny(page)
