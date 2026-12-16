"""test_shiny_smoke_blueprint.py — Playwright smoke tests for the BLUEPRINT workspace.

New test infrastructure for BP-SMOKE-1 (existing suite covers HOME only).

Run:
    PYTHONPATH=. SPARMVET_APP_FEATURES=qa .venv/bin/python -m pytest \
        app/tests/test_shiny_smoke_blueprint.py -v

Tests are grouped into four tiers:
  T1-BP — Navigation into the Blueprint workspace (Wrangle Studio sidebar)
  T2-BP — Data analysis recipe loading and sidebar panel rendering
  T3-BP — YAML escape hatch round-trip and Validate panel (BP-ESCAPE-1, BP-VALIDATE-1)
  T4-BP — Groups & Plots + Data analysis recipe Info panels (BP-GROUPS-1, BP-META-1)

Notes:
  - qa app features: blueprint_enabled=true, data_analysis_recipe_edit_enabled=true, ghost_save=false.
  - All tests require the app to render the Blueprint sidebar after loading a data analysis recipe.
  - `_wait_shiny` must follow every Shiny-reactive interaction to avoid DOM race conditions.
  - Emoji in accordion headers require :has-text selectors (role-based matching fails).
"""

import os
import re

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture

_LAUNCH_APP_FEATURES = os.environ.get("SPARMVET_APP_FEATURES", "developer")
_BLUEPRINT_APP_FEATURES_REQUIRED = {"developer", "qa"}


# ---------------------------------------------------------------------------
# Helpers (mirrors test_shiny_smoke.py conventions)
# ---------------------------------------------------------------------------

def _wait_shiny(page: Page, timeout: int = 10_000) -> None:
    page.wait_for_function(
        "() => !document.documentElement.classList.contains('shiny-busy')",
        timeout=timeout,
    )


def _no_render_error(page: Page) -> None:
    expect(page.locator("body")).not_to_contain_text("Render error", timeout=5_000)
    expect(page.locator("body")).not_to_contain_text("Traceback", timeout=5_000)


def _navigate_to_blueprint(page: Page, base_url: str) -> None:
    """Navigate to the Wrangle Studio (Blueprint) workspace.

    Selects the first available data analysis recipe in the dropdown, waits for the
    Blueprint sidebar accordion to render.  Skips the navigation if the
    accordion is already visible (so tests sharing a module-scoped page
    don't each trigger a full re-mount).
    """
    acc = page.locator("#wrangle_sidebar_accordion")
    if acc.count() > 0 and acc.is_visible():
        _wait_shiny(page)
        return

    page.goto(base_url)
    page.wait_for_selector("#sidebar_nav", timeout=120_000)   # the default recipe opens first (about 30 s for the demo recipe, D-0326)
    _wait_shiny(page, timeout=60_000)  # first render over before clicking, as in test_shiny_smoke._open_app

    # Click the "Blueprint Architect" nav pill (value="Wrangle Studio")
    page.locator("#sidebar_nav").get_by_text("Blueprint Architect").first.click()
    _wait_shiny(page)

    # Wait for the data analysis recipe selector to populate (auto-discovery runs on nav)
    page.wait_for_function(
        "() => {"
        "  var sel = document.querySelector('#stored_data_analysis_recipe_selector');"
        "  return sel && sel.options.length > 1;"
        "}",
        timeout=15_000,
    )

    # Select the first real data analysis recipe (index 1 — index 0 is the placeholder)
    page.evaluate(
        "() => {"
        "  var sel = document.querySelector('#stored_data_analysis_recipe_selector');"
        "  if (sel && sel.options.length > 1) {"
        "    sel.selectedIndex = 1;"
        "    sel.dispatchEvent(new Event('change', {bubbles: true}));"
        "  }"
        "}"
    )
    _wait_shiny(page, timeout=20_000)


def _expand_accordion(page: Page, label_text: str, timeout: int = 8_000) -> None:
    """Click a Blueprint sidebar accordion panel by its label text."""
    panel = page.locator(
        f"#wrangle_sidebar_accordion .accordion-button:has-text('{label_text}')"
    ).first
    if panel.count() == 0:
        pytest.skip(f"Accordion panel '{label_text}' not found")
    is_collapsed = "collapsed" in (panel.get_attribute("class") or "")
    if is_collapsed:
        panel.click()
        page.wait_for_timeout(300)
        _wait_shiny(page, timeout=timeout)


# ---------------------------------------------------------------------------
# T1-BP — Navigation into the Blueprint workspace
# ---------------------------------------------------------------------------

class TestBlueprintNavigation:
    def test_wrangle_studio_nav_tab_exists(self, page: Page, shiny_app: ShinyAppProc):
        """The 'Blueprint Architect' tab is present in the sidebar nav."""
        page.goto(shiny_app.url)
        page.wait_for_selector("#sidebar_nav", timeout=120_000)   # the default recipe opens first (about 30 s for the demo recipe, D-0326)
        expect(page.locator("#sidebar_nav").get_by_text("Blueprint Architect")).to_be_visible()

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    @pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
    def test_navigate_to_blueprint_renders_sidebar(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """Clicking Wrangle Studio renders the Blueprint sidebar accordion."""
        _navigate_to_blueprint(page, shiny_app.url)
        expect(page.locator("#wrangle_sidebar_accordion")).to_be_visible()
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    @pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
    def test_blueprint_right_sidebar_shows_its_panels(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """Blueprint's right sidebar renders its real panel set (issue #42 Phase 3:
        blueprint_standard_right.yaml used to declare [blueprint_logic,
        blueprint_agent_chat] -- neither matched what actually rendered, since the
        branch that built this sidebar ignored the file entirely). Checks the two
        panels present in every developer/qa run regardless of gated flags."""
        _navigate_to_blueprint(page, shiny_app.url)
        right = page.locator("#audit_sidebar")
        expect(right.get_by_text("Blueprint Surgeon", exact=True)).to_be_visible(timeout=8_000)
        expect(right.get_by_text("Action Help", exact=True)).to_be_visible()
        expect(right.get_by_text("Plot Defaults", exact=True)).to_be_visible()

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    @pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
    def test_no_startup_errors_in_blueprint(self, page: Page, shiny_app: ShinyAppProc):
        """No render errors or tracebacks after navigating to Blueprint."""
        _navigate_to_blueprint(page, shiny_app.url)
        _no_render_error(page)


# ---------------------------------------------------------------------------
# T2-BP — Data analysis recipe loading and sidebar panel rendering
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
class TestBlueprintDataAnalysisRecipeLoad:
    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_data_analysis_recipe_selector_has_options(self, page: Page, shiny_app: ShinyAppProc):
        """The data analysis recipe selector populates with at least one YAML option."""
        _navigate_to_blueprint(page, shiny_app.url)
        count_js = (
            "() => {"
            "  var sel = document.querySelector('#stored_data_analysis_recipe_selector');"
            "  return sel ? Array.from(sel.options)"
            "      .filter(o => o.value.endsWith('.yaml')).length : 0;"
            "}"
        )
        count = page.evaluate(count_js)
        assert count >= 1, "No .yaml data analysis recipes found in stored_data_analysis_recipe_selector"

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_data_analysis_recipe_selector_shows_id_not_path(self, page: Page, shiny_app: ShinyAppProc):
        """Option text is the data analysis recipe id (file name), not the full path —
        CONFIG-BLUEPRINT-ID-DISPLAY-1 (issue #34). The option value stays the path
        (needed downstream); only the visible label changed."""
        _navigate_to_blueprint(page, shiny_app.url)
        labels_js = (
            "() => {"
            "  var sel = document.querySelector('#stored_data_analysis_recipe_selector');"
            "  return sel ? Array.from(sel.options)"
            "      .filter(o => o.value.endsWith('.yaml'))"
            "      .map(o => o.textContent) : [];"
            "}"
        )
        labels = page.evaluate(labels_js)
        assert labels, "No .yaml options found"
        for label in labels:
            assert "/" not in label, f"Option label still shows a path: {label!r}"
            assert not label.endswith(".yaml"), f"Option label still shows the .yaml suffix: {label!r}"

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_groups_plots_panel_renders(self, page: Page, shiny_app: ShinyAppProc):
        """After data analysis recipe load, Groups & Plots panel renders without error."""
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Groups")
        content = page.locator("#bp_groups_inventory_ui")
        expect(content).to_be_visible(timeout=8_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_data_analysis_recipe_info_panel_renders(self, page: Page, shiny_app: ShinyAppProc):
        """After data analysis recipe load, Data analysis recipe Info panel renders without error."""
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Data analysis recipe Info")
        content = page.locator("#bp_meta_form_ui")
        expect(content).to_be_visible(timeout=8_000)
        _no_render_error(page)


# ---------------------------------------------------------------------------
# T3-BP — YAML escape hatch round-trip + Validate panel (BP-ESCAPE-1, BP-VALIDATE-1)
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
class TestBlueprintEscapeAndValidate:
    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_escape_hatch_panel_renders(self, page: Page, shiny_app: ShinyAppProc):
        """YAML Escape Hatch panel renders with content after data analysis recipe load."""
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "YAML Escape")
        content = page.locator("#bp_yaml_escape_ui")
        expect(content).to_be_visible(timeout=8_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_escape_hatch_shows_yaml_content(self, page: Page, shiny_app: ShinyAppProc):
        """The escape hatch textarea/pre contains YAML text (not empty).

        (a) Validates that the escape hatch surface is populated after loading a data analysis recipe.
        For read-round-trip correctness: content must include at least one YAML keyword.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "YAML Escape")
        page.wait_for_selector("#bp_yaml_escape_ui", timeout=8_000)
        _wait_shiny(page)
        # Wait for the escape hatch to populate — accordion expansion triggers the
        # reactive, but the textarea value may lag behind the Shiny busy flag.
        # inner_text() skips <textarea> values, so poll via JS.
        page.wait_for_function(
            """() => {
                var el = document.querySelector('#bp_yaml_escape_ui');
                if (!el) return false;
                var ta = el.querySelector('textarea');
                if (ta && ta.value.length > 20) return true;
                var pre = el.querySelector('pre');
                if (pre && pre.innerText.length > 20) return true;
                return false;
            }""",
            timeout=15_000,
        )
        content_text = page.evaluate("""
            () => {
                var el = document.querySelector('#bp_yaml_escape_ui');
                if (!el) return '';
                var ta = el.querySelector('textarea');
                if (ta) return ta.value;
                var pre = el.querySelector('pre');
                if (pre) return pre.innerText;
                return el.innerText;
            }
        """)
        yaml_keywords = ["data_schemas", "info", "analysis_groups", "joins"]
        found = any(kw in content_text for kw in yaml_keywords)
        assert found, (
            f"Escape hatch does not contain expected YAML content. "
            f"Got: {content_text[:200]!r}"
        )

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_escape_hatch_parse_error_reaches_the_screen(self, page: Page, shiny_app: ShinyAppProc):
        """A YAML syntax error in the escape hatch shows the structured inline card
        (problem + fix + who), not just a generic toast (ADR-079/ADR-094,
        PIPELINE-ERROR-WIRE-2). The PipelineError was already built and printed to the
        server console before this was wired — this proves it now reaches the screen.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "YAML Escape")
        page.wait_for_selector("#bp_yaml_escape_ui", timeout=8_000)
        _wait_shiny(page)
        textarea = page.locator("#bp_yaml_escape_ui textarea")
        expect(textarea).to_be_visible(timeout=8_000)
        textarea.fill("id: broken\n  bad indent: [unclosed")
        page.locator("#btn_bp_save_yaml").click()
        _wait_shiny(page, timeout=15_000)
        # Wait for the card itself: `_wait_shiny` can return before the server has started on the click (the same race
        # as in test_validate_runs_and_shows_result, found 2026-11-14).
        card = page.locator("#bp_yaml_escape_ui")
        expect(card).to_contain_text("YAML escape hatch parse error", timeout=20_000)
        expect(card).to_contain_text("Fix", timeout=8_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_validate_panel_renders(self, page: Page, shiny_app: ShinyAppProc):
        """Validate panel renders the 'Run validation' button after data analysis recipe load."""
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Validate")
        expect(page.locator("#btn_bp_validate")).to_be_visible(timeout=8_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_validate_runs_and_shows_result(self, page: Page, shiny_app: ShinyAppProc):
        """Clicking 'Run validation' shows PASS or FAIL result within 30 s.

        This is the BP-VALIDATE-1 smoke verification — the validation (the shared gate and the data check, D-1222) must complete without crashing and render a result badge.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Validate")
        page.locator("#btn_bp_validate").click()
        # Allow up to 30 s
        _wait_shiny(page, timeout=35_000)
        result_el = page.locator("#bp_validate_ui")
        # Wait for the badge itself: `_wait_shiny` can return before the server has started on the click (a race found
        # 2026-11-14 when the validation got slower with the strict recipe checker), and the button text is read instead.
        expect(result_el).to_contain_text(re.compile("PASS|FAIL"), timeout=40_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_validate_runs_the_data_contract_check(self, page: Page, shiny_app: ShinyAppProc):
        """'Run validation' also runs validate_data_analysis_recipe_data (VALIDATE-UI-1, 2026-11-08).

        Before this date the data-vs-contract check (reads real data, catches a renamed column
        the engine would otherwise silently skip) was written and tested but never called from
        the running app. This asserts the 'data vs contract' check row is actually rendered —
        not just that the older structure-only checks still pass.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Validate")
        page.locator("#btn_bp_validate").click()
        _wait_shiny(page, timeout=35_000)
        expect(page.locator("#bp_validate_ui")).to_contain_text("data vs contract", timeout=30_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_validate_runs_the_real_engine_load_check(self, page: Page, shiny_app: ShinyAppProc):
        """'Run validation' also calls validate_data_analysis_recipe() -- the real
        ConfigManager-backed load path HOME's own load gate (ADR-094) uses -- not just the
        hand-rolled static coherence script (issue #53, 2026-11-10).

        Before this fix, Validate could PASS a recipe with `id:` != file name (ADR-092) or a
        flat (non-tiered) wrangling list (LEGACY-FLAT-WRANGLING-1) -- both hard rejections at
        real load time -- because neither check path it ran touched the engine. Asserts the
        'recipe rules' check row is actually rendered, not just the pre-existing structure and
        data-contract rows.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        _expand_accordion(page, "Validate")
        page.locator("#btn_bp_validate").click()
        _wait_shiny(page, timeout=35_000)
        expect(page.locator("#bp_validate_ui")).to_contain_text("recipe rules", timeout=30_000)
        _no_render_error(page)


# ---------------------------------------------------------------------------
# T4-BP — Save/Export → HOME round-trip (c) and help panel check (b)
# ---------------------------------------------------------------------------

@pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
class TestBlueprintRoundTrip:
    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_save_internal_does_not_crash(self, page: Page, shiny_app: ShinyAppProc):
        """Clicking the hidden Save button (btn_save_internal) does not raise an error.

        (c) Partial smoke for the Save → HOME round-trip: the save action must not
        produce a traceback. Full HOME reload verification is covered by TestStartup
        in the HOME smoke suite.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        # The Save button is hidden in #blueprint_hidden_controls — trigger via JS
        page.evaluate(
            "() => {"
            "  var btn = document.querySelector('#btn_save_internal');"
            "  if (btn) btn.click();"
            "}"
        )
        _wait_shiny(page, timeout=15_000)
        _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_blueprint_switch_back_to_home_no_error(
        self, page: Page, shiny_app: ShinyAppProc
    ):
        """Switching from Blueprint back to Home does not crash the app.

        (c) Verifies the workspace switch is clean and HOME can render after
        BLUEPRINT was active.  A broken workspace teardown would produce a
        render error visible in the page body.
        """
        _navigate_to_blueprint(page, shiny_app.url)
        # Switch back to Home via sidebar nav
        page.locator("#sidebar_nav").get_by_text("Home").first.click()
        _wait_shiny(page, timeout=15_000)
        _no_render_error(page)


# ---------------------------------------------------------------------------
# T5-BP — A click on a TubeMap join node and on a plot node (review of step 4, D-0250)
# ---------------------------------------------------------------------------

def _tap_first_node_of_role(page: Page, role: str) -> str:
    """Fire the cytoscape `tap` (what the user's click fires) on the first TubeMap node of a role; returns its id.

    The wait, the choice of the node and the `tap` are ONE call in the page. They were three calls (wait, read the id, emit) and a click on a
    node, or the first draw of the map, replaces `window._cyInstance` between them: the id was read from one map and the tap sent to another
    (flaky in the full runs; the same hazard as in `_tap_node`). Waiting for a node of THIS role matters too: a map left by an earlier test
    (another recipe) already has nodes."""
    handle = page.wait_for_function(
        "(role) => { var cy = window._cyInstance; if (!cy || !document.body.contains(cy.container())) return false;"
        " var n = cy.nodes().filter(function(x) { return x.data('role') === role; });"
        " if (!n.length) return false; var id = n[0].id(); n[0].emit('tap'); return id; }",
        arg=role, timeout=60_000)
    node_id = handle.json_value()
    assert node_id, f"the TubeMap has no node of role {role!r} to click"
    return node_id


@pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
class TestBlueprintNodeClick:
    """The click on a join node reads its steps through `DataWrangler.tier_steps` (wrangle_studio.py) and loads its data.

    The plot preview of the Blueprint centre (`architect_active_plot`) is not mounted in the page today (no `output_plot` of it
    exists, see `test_shiny_plot_errors.py`), so a drawn plot cannot be seen here: the preview dict is covered headless by
    `test_blueprint_plot_preview_engine.py`. What the browser can show is the data status line above the Live Data Glimpse.
    """

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    @pytest.mark.parametrize("role", ["branch", "plot"])
    def test_clicking_a_join_or_a_plot_node_loads_its_data_and_shows_no_error(self, page: Page, shiny_app: ShinyAppProc, role: str):
        _navigate_to_blueprint(page, shiny_app.url)
        _select_recipe(page, _DEMO_RECIPE)       # the first recipe of the list is not always one with joins (3_test_no_joins has no join node)
        _tap_first_node_of_role(page, role)
        _wait_shiny(page, timeout=60_000)
        expect(page.locator("#architect_data_status_ui")).to_contain_text(re.compile(r"\d[\d,]* rows"), timeout=60_000)
        _no_render_error(page)
        expect(page.locator("body")).not_to_contain_text("Could not load node", timeout=3_000)


# ---------------------------------------------------------------------------
# T6-BP — A click on a plot node opens the plot (recipe format 1, D-0252)
# ---------------------------------------------------------------------------

_DEMO_RECIPE = "1_test_data_ST22_dummy"


def _demo_plots() -> list[tuple[str, dict]]:
    """(plot id, entry read from its own file) of every plot of the demo recipe, read straight from the files on disk."""
    import yaml
    from pathlib import Path

    class _Loader(yaml.SafeLoader):
        pass

    _Loader.add_constructor("!include", lambda loader, node: loader.construct_scalar(node))
    pipelines = Path("testing/recipes")
    recipe = yaml.load((pipelines / f"{_DEMO_RECIPE}.yaml").read_text(encoding="utf-8"), Loader=_Loader)
    plots = []
    for group in recipe["analysis_groups"].values():
        for plot_id, include in group["plots"].items():
            plots.append((plot_id, include, yaml.safe_load((pipelines / include).read_text(encoding="utf-8"))))
    return plots


def _select_recipe(page: Page, stem: str) -> None:
    """Select a recipe of Blueprint by its name (the first recipe of the list is not always the one a test is about)."""
    page.evaluate(
        "(stem) => { var sel = document.querySelector('#stored_data_analysis_recipe_selector');"
        " for (var i = 0; i < sel.options.length; i++) { if (sel.options[i].text.trim() === stem) { sel.selectedIndex = i;"
        " sel.dispatchEvent(new Event('change', {bubbles: true})); return; } }"
        " throw new Error('recipe not in the list: ' + stem); }", stem)
    _wait_shiny(page, timeout=60_000)
    page.wait_for_function("() => window._cyInstance && window._cyInstance.nodes().length > 0", timeout=30_000)


def _tap_node(page: Page, node_id: str) -> None:
    """Fire the cytoscape `tap` on the node with this id, when the map on the page holds exactly that node and is attached.

    WHY a wait and not a plain evaluate: a click on a node makes the server redraw the map (to highlight the node), which replaces
    `window._cyInstance`; a plain `page.evaluate` made right after could meet the map that was being replaced and never returned.
    Here a map that is not ready makes the wait try again, and a map that never gets ready is a timeout with a message.
    """
    page.wait_for_function(
        "(id) => { var cy = window._cyInstance; if (!cy || !document.body.contains(cy.container())) return false;"
        " var n = cy.getElementById(id); if (n.length !== 1) return false; n.emit('tap'); return true; }",
        arg=node_id, timeout=60_000)


@pytest.mark.skip(reason="BP-S21: drives the old BLUEPRINT screen (Wrangle Studio), replaced at once by the new screen in BP-S18 (D-1368); the map and the node click are on the new screen since BP-S19 (test_blueprint_map_browser.py replaces the node-click tests; plot and recipe-text tests are in test_blueprint_screen_browser.py and test_blueprint_map_browser.py), the helper comes in BP-S20, and BP-S21 removes this test with the old code; the new screen is tested in test_blueprint_screen_browser.py and test_blueprint_screen_wired_browser.py")
class TestBlueprintPlotOpen:
    """A click on a plot node shows the plot: its mapping, its layers and the glimpse of its table (run under the `qa` app features).

    The earlier node-click test asserted only that a data status line with a row count appeared and that no error text showed:
    it passed while the stack of the plot was empty ("Imported 0 steps"). Here the stack, the opened file and the form are
    asserted. A node is selected through the page's own event on its id (nodes overlap at the default zoom, a mouse click can
    land on a neighbour), and the opened component is checked to be the one asked for.
    """

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_every_plot_of_the_demo_recipe_opens_with_its_mapping_its_layers_and_its_data(self, page: Page, shiny_app: ShinyAppProc):
        _navigate_to_blueprint(page, shiny_app.url)
        _select_recipe(page, _DEMO_RECIPE)
        plots = _demo_plots()
        assert len(plots) == 20   # 17 until RECIPES-CONSOLIDATE-ST22 (2026-11-29); NOT RUN in the builder session

        for plot_id, include, entry in plots:
            _tap_node(page, plot_id)
            _wait_shiny(page, timeout=60_000)
            wanted = [layer["name"] for layer in entry["layers"]]
            stack = page.locator("#logic_stack_ui")
            # Wait for THIS plot's stack, not for any stack: the stack of the previous plot also holds "mapping (aes)" and stays
            # on the page until Blueprint has switched (seen under parallel load: "3. coord_flip" of the previous plot read
            # where "3. labs" was wanted). The condition is the plot's own numbered layers and mapping columns.
            numbered = [f"{i + 2}. {layer}" for i, layer in enumerate(wanted)]
            columns = list(entry["mapping"].values())
            # each node card has its label ("2. geom_x") in its own bold span: compare whole labels, so "2. geom_x" is never
            # found inside "12. geom_x" or "2. geom_xy"
            beyond = f"{len(numbered) + 2}. "
            try:
                page.wait_for_function(
                    "([numbered, columns, beyond]) => { const root = document.querySelector('#logic_stack_ui');"
                    " if (!root) return false; const t = root.innerText || '';"
                    " const labels = Array.from(root.querySelectorAll('.fw-bold')).map(e => e.textContent.trim());"
                    " return t.includes('mapping (aes)') && numbered.every(n => labels.includes(n)) && columns.every(c => t.includes(c))"
                    " && !labels.some(l => l.startsWith(beyond)); }",
                    arg=[numbered, columns, beyond], timeout=30_000)
            except Exception as error:
                seen = stack.inner_text()
                raise AssertionError(f"{plot_id}: the stack of this plot did not appear (wanted {numbered}, columns {columns}); "
                                     f"stack text seen: {seen!r}; wait error: {type(error).__name__}") from error
            text = stack.inner_text()
            assert f"{len(wanted) + 1}. {wanted[-1]}" in text, f"{plot_id}: the layers {wanted} are not all in the stack: {text!r}"
            for layer in wanted:
                assert layer in text, f"{plot_id}: layer {layer} missing from the stack"
            for aesthetic, column in entry["mapping"].items():
                assert column in text, f"{plot_id}: mapping {aesthetic}={column} missing from the stack"
            assert page.locator("#dataset_pipeline_selector").input_value() == include, f"{plot_id}: another component was opened"
            expect(page.locator("#architect_data_status_ui")).to_contain_text(re.compile(r"\d[\d,]* rows"), timeout=60_000)
            expect(page.locator("body")).not_to_contain_text("Imported 0 steps", timeout=1_000)
            _no_render_error(page)

    @pytest.mark.skipif(
        _LAUNCH_APP_FEATURES not in _BLUEPRINT_APP_FEATURES_REQUIRED,
        reason="Blueprint requires developer or qa app features",
    )
    def test_the_mapping_form_of_a_plot_shows_its_columns_and_the_glimpse_has_rows(self, page: Page, shiny_app: ShinyAppProc):
        _navigate_to_blueprint(page, shiny_app.url)
        _select_recipe(page, _DEMO_RECIPE)
        _tap_node(page, "mlst_bar")
        _wait_shiny(page, timeout=60_000)
        expect(page.locator("#logic_stack_ui")).to_contain_text("mapping (aes)", timeout=30_000)
        expect(page.locator("#architect_data_status_ui")).to_contain_text(re.compile(r"\d[\d,]* rows"), timeout=60_000)

        page.locator("#logic_stack_ui .bp-node-card").first.click()      # the mapping is the first node of the stack
        _wait_shiny(page, timeout=20_000)

        expect(page.locator("#bp_map_x")).to_have_value("sequence_type", timeout=10_000)
        expect(page.locator("#bp_map_fill")).to_have_value("country", timeout=10_000)
        entry = next(e for pid, _inc, e in _demo_plots() if pid == "mlst_bar")
        expect(page.locator("#logic_stack_ui .bp-node-card")).to_have_count(1 + len(entry["layers"]))    # the mapping and each layer
