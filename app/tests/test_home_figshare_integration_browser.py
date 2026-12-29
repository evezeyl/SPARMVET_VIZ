"""The shipped recipe `figshare_integration` opened from HOME in the browser: chosen in the selector, it opens with its group and its three plots and no error, and Audit mode
shows its lineage (Path of the data). Only data that is in the repository is used (`libs/transformer/tests/data/fg_*.tsv`, named by the recipe's example-data file); the page fixture
answers "Continue" to the example-data question (`conftest.page`).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_home_figshare_integration_browser.py -q

Mutation index (seen failing): MUTATION F1 `plot_a_phenotype_bar.yaml` maps `x` to a column that does not exist: the recipe no longer opens cleanly and the test fails.
"""
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import set_mode, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401 — re-exports fixture
from app.tests.test_lineage_view_browser import _open_panel
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _choose_recipe, _open_app, _wait_shiny
import os

RECIPE = "figshare_integration"
ROOT = Path(__file__).resolve().parents[2]
LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
PLOTS = ["plot_a_phenotype_bar", "plot_b_genotype_bar", "plot_c_resistance_class"]
ERROR_WORDS = ("Traceback", "Error:", "could not be drawn", "cannot be drawn", "is not available")


def _expected_lineage_lines() -> int:
    """Nodes the lineage panel lists: the lineage nodes, a source file for each original table but the metadata, a figure for each plot (the same sum as test_lineage_view_browser)."""
    from utils.lineage_data import lineage_of
    from utils.recipe_loader import load_recipe
    raw, problems = load_recipe(ROOT / "testing/recipes" / f"{RECIPE}.yaml")
    assert raw is not None and not problems, problems
    lineage = lineage_of(raw)
    return len(lineage.nodes) + len(lineage.sources) + sum(n.kind == "T3" for n in lineage.nodes)


@pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
def test_figshare_integration_opens_from_the_selector_with_its_plots_and_audit_shows_its_lineage(page: Page, shiny_app: ShinyAppProc):
    for name in ("fg_phenotypes.tsv", "fg_genotypes.tsv", "fg_metadata.tsv"):
        assert (ROOT / "libs/transformer/tests/data" / name).is_file(), f"the data of the recipe must be in the repository: {name}"
    _open_app(page, shiny_app.url)
    options = page.evaluate("() => Array.from(document.querySelectorAll('#data_analysis_recipe_id option')).map(o => o.value)")
    assert RECIPE in options, options
    _choose_recipe(page, RECIPE)
    _wait_shiny(page, 180_000)
    # the group of the recipe is drawn and no refusal or error text is in the centre
    group = page.locator("#dynamic_tabs .nav-link:has-text('AMR Phenotype')").first
    expect(group).to_be_visible(timeout=180_000)
    for plot in PLOTS:
        assert page.locator(f"[id*='{plot}']").count() >= 1, f"the plot {plot} is on the page"
    body = page.locator("#dynamic_tabs").inner_text()
    assert not any(w in body for w in ERROR_WORDS), body[:600]
    assert page.locator("#home_recipe_waiting_data").count() == 0 and page.locator("#home_no_recipe_chosen").count() == 0
    assert page.locator("#shiny-notification-panel .shiny-notification-error").count() == 0
    # Audit mode: the lineage panel lists every node of the recipe
    # large join (203,146 rows) and a slow render: entering Audit mode takes 10 to 30 s here
    set_mode(page, "audit", wait_timeout=60_000)
    _open_panel(page, wait_timeout=60_000)   # the 203,146-row join keeps Shiny busy for more than the default 10 s while the panel opens
    wait_shiny(page, 60_000)
    lines = page.locator("#lineage_root .spv-lin-line")
    assert lines.count() == _expected_lineage_lines() > 3, (lines.count(), _expected_lineage_lines())
    assert page.locator("#lineage_root .spv-lin-line[data-id='DS:fg_phenotypes']").count() == 1, page.locator("#lineage_root").inner_text()[:400]
    assert page.locator("#shiny-notification-panel .shiny-notification-error").count() == 0
