"""The guide of the recipe is ONE accordion panel of the right panel (item 302, Eve 2026-12-21): the mount, its open or folded state, and the wiring that keeps the state over a redraw.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_accordion.py -q

# @deps
# provides: test:recipe_guide_accordion
# consumes: app/handlers/recipe_guide_handlers.py (guide_card_ui, ACCORDION_ID), app/modules/home_return.py
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md (the guide of the recipe)
# @end_deps
"""
from pathlib import Path

from shiny import ui

from app.handlers import recipe_guide_handlers as h
from app.modules import home_return

SOURCE = (Path(__file__).resolve().parents[1] / "handlers" / "recipe_guide_handlers.py").read_text()


def _html(expanded, audit=False):
    return str(h.guide_card_ui(ui.p("PAGE"), expanded=expanded, audit=audit))


def test_the_guide_is_one_accordion_panel_with_its_page_and_its_buttons():
    html = _html(True)
    assert f'id="{h.ACCORDION_ID}"' in html and html.count("accordion-item") == 1
    assert "Recipe guide" in html and "PAGE" in html
    assert 'id="recipe_guide_larger"' in html and 'id="recipe_guide_close"' in html


def test_the_state_is_drawn_open_or_folded():
    open_html, folded_html = _html(True), _html(False)
    assert 'class="accordion-button collapsed"' not in open_html
    assert 'class="accordion-button collapsed"' in folded_html
    assert 'class="accordion-collapse collapse show"' in open_html
    assert 'class="accordion-collapse collapse show"' not in folded_html


def test_the_audit_class_follows_the_mode():
    assert "spv-guide-card-audit" in _html(True, audit=True)
    assert "spv-guide-card-audit" not in _html(True, audit=False)


def test_a_redraw_does_not_depend_on_the_fold_it_reads_isolated_and_the_return_counter_is_read():
    body = SOURCE[SOURCE.index("def recipe_guide_panel_ui"):SOURCE.index("def _remember_fold")]
    assert "reactive.isolate()" in body and "guide_expanded.get()" in body.split("reactive.isolate()")[1]
    assert "home_visits()" in body
    assert "recipe_guide_panel_ui" in home_return.RETURN_OUTPUTS


def test_the_button_opens_it_unfolded_and_the_fold_comes_from_the_page_script_only():
    assert "guide_expanded.set(True)" in SOURCE.split("def _open_guide")[1].split("def _open_larger")[0]
    remember = SOURCE.split("def _remember_fold")[1]
    assert "input.recipe_guide_fold()" in remember and "if now is not None and guide_expanded.get() != now" in remember
    assert "accordion_values" not in SOURCE      # the value of the accordion input also changes when the panel is taken away
    js = (Path(__file__).resolve().parents[1] / "src" / "www" / "guide_fold.js").read_text()
    assert "show.bs.collapse" in js and "hide.bs.collapse" in js and "recipe_guide_fold" in js and ".spv-guide-accordion" in js
    assert "guide_fold.js" in (Path(__file__).resolve().parents[1] / "src" / "ui.py").read_text()
