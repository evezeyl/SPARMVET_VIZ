"""BLUEPRINT in a browser: an open step form or layer form belongs to the step or layer it was opened on. What another click or another writer does to the list never
makes a Save write into another element, and a value typed and not saved never goes without a word.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_form_on_element_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/blueprint/open_forms.py, app/blueprint/screen.py, app/blueprint/form_panels.py
# @end_deps
"""
import shutil
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_new_forms_browser import _box, _choose, _node, _part, _save
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")
STEPS = "tier:schema:T:tier1"


class _Loader(yaml.SafeLoader):
    """Reads a recipe file without following its includes."""


_Loader.add_constructor("!include", lambda loader, node: str(node.value))


@pytest.fixture
def page(browser, screen_app, tmp_path_factory):
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("bpsource"), CLEAN)
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    yield page
    page.close()


def _recipes() -> list:
    found = [yaml.load(f.read_text(), Loader=_Loader) for f in FOLDER.rglob("*.yaml") if "/recipe/" in str(f) and "preview" not in str(f)]
    return [r for r in found if isinstance(r, dict)]


def _steps() -> list:
    return next(r for r in _recipes() if "data_schemas" in r)["data_schemas"]["T"]["tier1"]["steps"]


def _layers() -> list:
    for recipe in _recipes():
        for group in (recipe.get("analysis_groups") or {}).values():
            for plot in group.get("plots", {}).values():
                if isinstance(plot, dict):
                    return plot["layers"]
    return next(r for r in _recipes() if "layers" in r)["layers"]


def _not_saved(page: Page):
    return page.locator("#shiny-notification-spv-bp-not-saved")


def _click(page: Page, locator) -> None:
    locator.click()
    _wait(page)


def _row(page: Page, i: int):
    return page.locator(f"[data-layer='{i}']")


def _opacity(page: Page):
    return _part(page, "layer").locator(".shiny-input-container:has(label:has-text('Opacity')) input")


def _plot_with_two_layers(page: Page) -> None:
    _click(page, page.locator("button[onclick*='\"plot:']").first)
    _choose(_box(_part(page, "layers"), "Component to add"), "plotnine_geom_point")
    _click(page, page.locator("button:text-is('Add layer')"))
    expect(_part(page, "layer")).to_contain_text("geom_point", timeout=30000)


def test_what_was_typed_for_one_layer_is_not_shown_or_saved_in_another(page: Page):
    _plot_with_two_layers(page)
    _click(page, _row(page, 0).locator("button:text-is('Arguments')"))
    expect(_row(page, 0)).to_have_attribute("data-open", "true")    # `_wait` can return before the server says it is busy: the form of layer 2 would take the typing
    _opacity(page).fill("0.3")
    _wait(page)
    _click(page, _row(page, 1).locator("button:text-is('Arguments')"))
    expect(_part(page, "layer")).to_contain_text("layer 2")
    expect(_opacity(page)).to_have_value("")
    expect(_not_saved(page)).to_be_visible()
    _save(page, "layer")
    assert not any("alpha" in (layer.get("params") or {}) for layer in _layers()), _layers()


def test_the_layer_form_follows_its_layer_when_undo_moves_it(page: Page):
    _plot_with_two_layers(page)
    _click(page, _row(page, 1).locator("button:text-is('Up')"))       # the open form of the point goes with it
    expect(_part(page, "layer")).to_contain_text("layer 1")
    expect(_row(page, 0)).to_contain_text("geom_point")
    _opacity(page).fill("0.4")
    _wait(page)
    _click(page, page.locator("#bp-undo"))
    expect(_part(page, "layer")).to_contain_text("layer 2")
    expect(_part(page, "layer")).to_contain_text("geom_point")
    expect(_opacity(page)).to_have_value("0.4")
    _save(page, "layer")
    point, bar = (next(x for x in _layers() if x["name"].endswith(n)) for n in ("point", "bar"))
    assert str(point["params"]["alpha"]) == "0.4" and "alpha" not in (bar.get("params") or {}), _layers()


def test_the_layer_form_closes_when_its_layer_is_undone_and_says_so(page: Page):
    _plot_with_two_layers(page)
    _opacity(page).fill("0.7")
    _wait(page)
    _click(page, page.locator("#bp-undo"))
    expect(_part(page, "layer")).to_have_count(0)
    expect(_not_saved(page)).to_be_visible()


def _edit(page: Page, number: int, comment: str) -> None:
    _click(page, page.locator(".spv-bp-steps .spv-bp-row").nth(number).locator("button:text-is('Edit')"))
    page.locator("#bp-sp_comment").fill(comment)
    _wait(page)


def _step_button(page: Page, number: int, label: str) -> None:
    _click(page, page.locator(".spv-bp-steps .spv-bp-row").nth(number).locator(f"button:text-is('{label}')"))


def test_the_step_form_follows_its_step_when_it_is_moved(page: Page):
    _node(page, STEPS)
    first = _steps()[0]
    _edit(page, 1, "why I sort")
    _step_button(page, 1, "Up")
    expect(page.locator("#bp-sp_comment")).to_have_value("why I sort")
    _click(page, page.locator("#bp-step_save"))
    assert [s["action"] for s in _steps()] == ["polars_sort", first["action"]], _steps()
    assert _steps()[0]["comment"] == "why I sort" and _steps()[1] == first


def test_the_step_form_closes_when_its_step_is_deleted_and_adds_nothing(page: Page):
    _node(page, STEPS)
    _edit(page, 0, "typed")
    _step_button(page, 0, "Delete")
    expect(page.locator("#bp-step_save")).to_have_count(0)
    expect(_not_saved(page)).to_be_visible()
    assert [s["action"] for s in _steps()] == ["polars_sort"]


def test_a_save_after_another_window_wrote_the_draft_never_replaces_another_step(page: Page, browser, screen_app):
    _node(page, STEPS)
    _edit(page, 1, "why I sort")
    other = browser.new_page(viewport={"width": 1500, "height": 1000})
    other.goto(screen_app.url)
    _click(other, other.locator("button:text-is('Open')").first)
    _node(other, STEPS)
    _step_button(other, 0, "Delete")
    other.close()
    before = _steps()
    _click(page, page.locator("#bp-step_save"))
    assert _steps() == before, "nothing is written at the old number"
    _click(page, page.locator("#bp-step_save"))                     # the form followed its step
    assert len(_steps()) == 1 and _steps()[0]["comment"] == "why I sort", _steps()


def test_going_from_place_to_place_without_typing_says_nothing(page: Page):
    for key in ("table:T", "fields:T", STEPS, "table:metadata_schema", "join:C", "table:T"):
        _node(page, key)
    _click(page, page.locator("button[onclick*='\"plot:']").first)
    _click(page, _row(page, 0).locator("button:text-is('Arguments')"))
    _click(page, _row(page, 0).locator("button:text-is('Arguments')"))
    _node(page, STEPS)
    _click(page, page.locator(".spv-bp-steps button:text-is('Edit')").first)
    _click(page, page.locator(".spv-bp-steps button:text-is('Edit')").nth(1))
    _node(page, "table:T")
    expect(_not_saved(page)).to_have_count(0)
