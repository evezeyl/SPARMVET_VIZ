"""The foldable boxes of the right panel of HOME in Audit mode, in the browser (items 495, 578, 581 to 584, 637): folded at the start, opened by the event that changed them, the folds kept, a
warning on the title of a folded box, the keyboard, and no overflow at the widths of the panel.

Mutations seen failing: B1 the style sheet hides every warning of a title; B2 `section` forgets the folds (every box drawn closed); B3 the outputs of the panel are not on the list
of the outputs drawn again on a return to HOME.

# @deps
# consumes: app/handlers/audit_stack.py, app/modules/audit_sections.py, app/src/www/audit_folds.js, config/ui/theme.css
# doc: .claude/design/spaces/HOME.md section 13
# @end_deps

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_audit_folds_browser.py -q
"""
import os

import pytest
from playwright.sync_api import Page, expect
from shiny.run import ShinyAppProc

from app.tests.browser_view import demo_words, add_condition_step, set_mode, set_view, show_place, wait_shiny
from app.tests.conftest import shiny_app  # noqa: F401
from app.tests.test_shiny_smoke import _INTERACTIVE_APP_FEATURES, _load_data_analysis_recipe, _open_filters_panel

WORDS = demo_words()      # what the demo recipe calls what it counts
LAUNCH = os.environ.get("SPARMVET_APP_FEATURES", "developer")
pytestmark = pytest.mark.skipif(LAUNCH not in _INTERACTIVE_APP_FEATURES or LAUNCH == "pipeline-exploration-simple", reason="needs the audit")
SAMPLE = "10001321"        # a sample id of the demo ResFinder table
PANEL = "#audit_sidebar"
TIER = f"{PANEL} details[data-fold='audit_tier_T1_ResFinder']"
AUDIT_PART = f"{PANEL} details[data-fold='audit_tier_T1_ResFinder:audit']"
SAMPLES = f"{PANEL} details[data-fold='samples']"


@pytest.fixture(scope="module")
def ready(page: Page, shiny_app: ShinyAppProc):
    _load_data_analysis_recipe(page, shiny_app.url)
    _open_filters_panel(page)
    set_mode(page, "audit")
    set_view(page, "T3")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    yield page


def open_keys(page: Page) -> list:
    return sorted(page.locator(f"{PANEL} details[data-fold][open]").evaluate_all("els => els.map(e => e.dataset.fold)"))


def test_every_box_is_folded_at_the_start_and_the_guide_line_is_there(ready: Page):
    page = ready
    expect(page.locator(TIER)).to_be_attached(timeout=60_000)
    expect(page.locator(SAMPLES)).to_be_attached()
    assert open_keys(page) == []
    expect(page.locator(f"{PANEL} details[data-fold='step']")).to_have_count(0)          # "Step being added" only while a step is tried
    expect(page.locator("#recipe_guide_link_ui")).to_contain_text("guide")
    expect(page.locator(f"{TIER} > summary")).to_contain_text("T1: ResFinder")
    expect(page.locator(f"{TIER} > summary .spv-sec-sub")).to_contain_text("audit")
    expect(page.locator(f"{TIER} > summary .spv-sec-sub")).to_be_visible()


def test_an_added_step_opens_its_box_and_the_samples_note(ready: Page):
    page = ready
    add_condition_step(page, "sample_id", "ne", SAMPLE, "leave one sample out for this check", expected_places=1)
    show_place(page, "T1:ResFinder")
    for box in (TIER, AUDIT_PART, SAMPLES):
        expect(page.locator(box)).to_have_attribute("open", "", timeout=30_000)
    for box in (TIER, SAMPLES):      # open: the numbers are said inside the box, not on its title too
        expect(page.locator(f"{box} > summary .spv-sec-sub")).to_be_hidden()
    expect(page.locator(f"{PANEL} details[data-fold='audit_tier_T1_ResFinder:recipe']")).not_to_have_attribute("open", "")
    expect(page.locator(f"{SAMPLES} .spv-audit-samples")).to_contain_text("42 before, 41 after", timeout=30_000)
    expect(page.locator(f"{SAMPLES} > summary .spv-sec-warn").first).to_be_hidden()      # open: the warned thing is in sight


def test_a_folded_box_keeps_its_warning_in_the_title_and_stays_folded(ready: Page):
    page = ready
    page.locator(f"{SAMPLES} > summary").click()
    expect(page.locator(SAMPLES)).not_to_have_attribute("open", "")
    warning = page.locator(f"{SAMPLES} > summary .spv-sec-warn").first
    expect(warning).to_be_visible()
    expect(warning).to_contain_text(f"! Removed {WORDS.noun} still in 8 figures; may still be counted in 5 others")
    expect(page.locator(f"{SAMPLES} > summary")).to_contain_text(f"! 1 {WORDS.noun} no longer counted in 4 figures")
    before = open_keys(page)
    show_place(page, "T1:FastP", keep_chosen=False)          # another table
    wait_shiny(page)
    show_place(page, "T1:ResFinder", keep_chosen=False)
    set_mode(page, "exploration")
    set_mode(page, "audit")
    show_place(page, "T1:ResFinder", keep_chosen=False)
    expect(page.locator(SAMPLES)).to_be_attached(timeout=30_000)
    wait_shiny(page)
    assert open_keys(page) == before and SAMPLES not in before
    expect(page.locator(f"{SAMPLES} > summary .spv-sec-warn").first).to_be_visible()


def test_the_folds_are_kept_over_a_visit_to_another_user_space(ready: Page):
    page = ready
    page.locator(f"{AUDIT_PART} > summary").click()          # fold the steps the add opened
    expect(page.locator(AUDIT_PART)).not_to_have_attribute("open", "")
    wait_shiny(page)
    before = open_keys(page)
    for space in ("Gallery", "Home"):
        page.locator(f"#sidebar_nav input[value='{space}'], #sidebar_nav a[data-value='{space}']").first.click()
        wait_shiny(page, 60_000)
        page.wait_for_timeout(1500)
    expect(page.locator(SAMPLES)).to_be_attached(timeout=30_000)
    wait_shiny(page)
    assert open_keys(page) == before and TIER in [f"{PANEL} details[data-fold='{k}']" for k in before]
    expect(page.locator(f"{PANEL} details[data-fold]")).not_to_have_count(0)


def test_a_title_opens_and_folds_from_the_keyboard(ready: Page):
    page = ready
    head = page.locator(f"{SAMPLES} > summary")
    head.focus()
    page.keyboard.press("Enter")
    expect(page.locator(SAMPLES)).to_have_attribute("open", "")
    page.keyboard.press("Space")
    expect(page.locator(SAMPLES)).not_to_have_attribute("open", "")


@pytest.mark.parametrize("width", [170, 200, 270, 340])
def test_nothing_runs_out_of_the_panel_at_a_narrow_or_wide_width(ready: Page, width: int):
    page = ready
    page.evaluate("(w) => { document.querySelector('#audit_sidebar').closest('.bslib-sidebar-layout').style.setProperty('--_sidebar-width', w + 'px'); }", width)
    page.wait_for_timeout(600)
    for box in (SAMPLES, AUDIT_PART):
        if page.locator(box).get_attribute("open") is None:
            page.locator(f"{box} > summary").click()
    real = page.locator(PANEL).bounding_box()["width"]
    assert abs(real - width) <= 20, f"the panel is {real} px wide, wanted {width}"
    out = page.evaluate("""() => { const side = document.querySelector('#audit_sidebar'); const right = side.getBoundingClientRect().right + 1;
        return [...side.querySelectorAll('details, summary, .spv-sec-warn, .audit-node-tier3, .spv-audit-incomplete, .spv-audit-samples')]
          .filter(e => e.offsetParent && (e.getBoundingClientRect().right > right || e.scrollWidth > e.clientWidth + 1)).map(e => e.className); }""")
    assert out == [], out
    page.locator(f"{SAMPLES} > summary").click()      # folded: what remains in figures and what is gone are both said whole in the title
    expect(page.locator(SAMPLES)).not_to_have_attribute("open", "")
    warnings = page.locator(f"{SAMPLES} > summary .spv-sec-warn")
    expect(warnings.first).to_contain_text(f"still in 8 figures; may still be counted in 5 others")
    expect(warnings.filter(has_text="no longer counted in 4 figures")).to_be_visible()
    cut = warnings.evaluate_all("(found, right) => found.filter(e => !e.offsetParent || e.getBoundingClientRect().right > right || e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1).map(e => e.textContent)",
                                page.locator("#audit_sidebar").bounding_box()["x"] + page.locator("#audit_sidebar").bounding_box()["width"] + 1)
    assert cut == [], cut
