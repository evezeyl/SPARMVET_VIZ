"""The explanation of a column in the browser (items 645, 649): pointed at with the mouse, and reached with the Tab key."""
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect

from app.tests.conftest import own_run_folder
from app.tests.fresh_user_data import ONE_USER
from app.tests.subprocess_env import app_command, app_env
from app.tests.test_shiny_smoke import _open_app, _wait_shiny
from utils.example_data import example_data_text
from utils.recipe_factory import minimal_plot, minimal_recipe, minimal_schema

REPO = Path(__file__).resolve().parents[2]
WORK = own_run_folder("browser_column_notes")
PLOT = "per_year"
N = 30
SENTENCE = "Points of the assay, 1 is the weakest"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def staged_app():
    """The app on a deployment of its own, with a table whose rows are 1..30 and a plot that counts samples per year."""
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "t.tsv").write_text("sample_id\tyear\tscore\n" + "".join(f"s{i}\t{2000 + i % 3}\t{i}\n" for i in range(1, N + 1)), encoding="utf-8")
    schema = minimal_schema({"sample_id": "String", "year": "Int64", "score": "Int64"}, entity_key="sample_id", label='t')
    schema["description"] = "One row per sample."
    schema["input_fields"]["score"]["description"] = SENTENCE
    plot = minimal_plot("t", {"x": "year"}, [{"name": "plotnine_geom_bar", "params": {}}], label="per year")
    plot["description"] = "The number of samples per year."
    recipe = minimal_recipe("t", label="T", schemas={"t": schema}, plots={PLOT: plot})
    recipe["info"]["description"] = "A table of 30 samples and one plot, for a browser test of the audit step order."
    group = recipe["analysis_groups"].pop("main")
    group.update({"ui_label": "TG", "description": "The one group."})
    recipe["analysis_groups"] = {"tg": group}
    recipes = WORK / "recipes"
    recipes.mkdir(exist_ok=True)
    (recipes / "t.yaml").write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")
    # W5 (D-0967, D-1022): the recipe names no data file; its example-data file does (the page fixture answers "Continue")
    (recipes / "t.data.yaml").write_text(example_data_text("t", {"t": "../t.tsv"}), encoding="utf-8")
    locations = {"data_analysis_recipes": str(recipes),
                 "user_data": str(WORK / "user"), "gallery": str(REPO / "assets" / "gallery_data")}
    Path(locations["user_data"]).mkdir(exist_ok=True)
    deployment = WORK / "deployment.yaml"
    deployment.write_text(yaml.safe_dump({"deployment_type": "filesystem", "locations": locations,
                                          "default_data_analysis_recipe": "t", "default_app_features": "qa", **ONE_USER}), encoding="utf-8")
    port = _free_port()
    env = app_env(SPARMVET_APP_FEATURES="qa", SPARMVET_DEPLOYMENT=str(deployment))
    with open(WORK / "server.log", "w") as out:
        proc = subprocess.Popen(app_command(port),
                                cwd=REPO, env=env, stdout=out, stderr=subprocess.STDOUT)
        try:
            url = f"http://127.0.0.1:{port}/"
            for _ in range(90):
                try:
                    urllib.request.urlopen(url, timeout=2)
                    break
                except Exception:
                    time.sleep(1)
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=20)


def _header(page: Page, column: str):
    return page.locator("#home_data_preview thead th", has_text=column)


def _open(page: Page, url: str) -> None:
    _open_app(page, url)
    _wait_shiny(page)
    expect(page.locator("#home_data_preview thead th[data-column-note]", has_text="score")).to_be_visible(timeout=20_000)


def _after_scroll(page: Page) -> None:
    """Two drawn frames: the scroll events of what was done before have been handled."""
    page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 50))))")


def _beside(tip, name) -> None:
    """The box touches its column name, under it or over it."""
    box, at = tip.bounding_box(), name.bounding_box()
    assert min(abs(box["y"] - (at["y"] + at["height"] - 1)), abs(box["y"] + box["height"] - (at["y"] + 1))) <= 2, (box, at)


def test_pointing_at_a_column_name_shows_its_explanation_and_leaving_hides_it(page: Page, staged_app):
    _open(page, staged_app)
    tip = page.locator("#spv-colnote-tip")
    name = _header(page, "score")
    name.hover()      # as a person does it: the page is scrolled to the name and the pointer rests on it
    expect(tip).to_be_visible()
    expect(tip).to_contain_text(SENTENCE)
    _after_scroll(page)
    expect(tip).to_be_visible()
    _beside(tip, name)
    page.locator("#data_analysis_recipe_id").hover()
    expect(tip).to_be_hidden()


def test_the_tab_key_reaches_a_column_name_and_shows_its_explanation(page: Page, staged_app):
    _open(page, staged_app)
    page.locator("#home_data_preview thead th", has_text="sample_id").focus()
    for _ in range(5):
        page.keyboard.press("Tab")
        if page.evaluate("() => (document.activeElement.textContent || '').trim()") == "score":
            break
    focused = page.locator("#home_data_preview thead th:focus")
    expect(focused).to_have_text("score")
    expect(focused).to_have_attribute("aria-describedby", "spv-colnote-tip")
    expect(page.locator("#spv-colnote-tip")).to_contain_text(SENTENCE)
    page.keyboard.press("Escape")
    expect(page.locator("#spv-colnote-tip")).to_be_hidden()


def test_the_tab_key_to_a_name_outside_the_view_shows_its_explanation_beside_it(page: Page, staged_app):
    """The browser scrolls the name into view by itself; the box stays, beside the name."""
    page.set_viewport_size({"width": 1280, "height": 500})
    _open(page, staged_app)
    name = _header(page, "score")
    _header(page, "year").evaluate("e => e.focus({preventScroll: true})")
    assert name.bounding_box()["y"] > 500, "the name must be outside the view for this test to say anything"
    page.keyboard.press("Tab")
    expect(page.locator("#home_data_preview thead th:focus")).to_have_text("score")
    assert name.bounding_box()["y"] < 500
    _after_scroll(page)
    tip = page.locator("#spv-colnote-tip")
    expect(tip).to_be_visible()
    expect(tip).to_contain_text(SENTENCE)
    _beside(tip, name)


def test_the_box_goes_with_its_name_when_the_page_scrolls(page: Page):
    """A page of its own with a part that scrolls: the box follows the name, is hidden while the name is out of view or
    once the pointer has left it, and comes back to a name that has the focus."""
    page.set_viewport_size({"width": 900, "height": 600})
    page.set_content('<div id="part" style="height:300px;margin-top:100px;overflow:auto"><div style="height:1500px;padding-top:200px">'
                     f'<span tabindex="0" class="spv-colnote" data-column-note="{SENTENCE}">score</span></div></div>')
    page.add_style_tag(path=str(REPO / "config" / "ui" / "theme.css"))
    page.add_script_tag(path=str(REPO / "app" / "src" / "www" / "column_notes.js"))
    name, tip = page.locator(".spv-colnote"), page.locator("#spv-colnote-tip")

    def scroll_to(top: int) -> None:
        page.evaluate("top => { document.getElementById('part').scrollTop = top; }", top)
        _after_scroll(page)

    name.focus()
    scroll_to(150)
    expect(tip).to_be_visible()
    _beside(tip, name)
    scroll_to(250)      # the name is above the part that scrolls, but still inside the window: only the part cuts it off
    assert name.bounding_box()["y"] > 0
    expect(tip).to_be_hidden()
    scroll_to(100)
    expect(tip).to_be_visible()
    _beside(tip, name)
    page.keyboard.press("Escape")
    scroll_to(150)
    expect(tip).to_be_hidden()
    name.blur()

    name.hover()
    expect(tip).to_be_visible()
    at = name.bounding_box()
    page.mouse.wheel(0, 100)      # the name leaves the pointer
    page.wait_for_function("() => document.getElementById('part').scrollTop >= 200")
    assert name.bounding_box()["y"] < at["y"] - at["height"]
    expect(tip).to_be_hidden()


def test_after_the_pointer_visits_another_name_the_box_of_the_focused_name_comes_back(page: Page):
    """A page of its own: the focus stays on one name while the pointer visits another; after Escape nothing comes back."""
    page.set_viewport_size({"width": 900, "height": 600})
    page.set_content('<p style="margin-top:50px"><span id="a" tabindex="0" data-column-note="first note">one</span></p>'
                     '<p style="margin-top:200px"><span id="b" tabindex="0" data-column-note="second note">two</span></p>')
    page.add_style_tag(path=str(REPO / "config" / "ui" / "theme.css"))
    page.add_script_tag(path=str(REPO / "app" / "src" / "www" / "column_notes.js"))
    first, second, tip = page.locator("#a"), page.locator("#b"), page.locator("#spv-colnote-tip")

    first.focus()
    second.hover()
    expect(tip).to_have_text("second note")
    page.mouse.move(880, 5)
    expect(tip).to_be_visible()
    expect(tip).to_have_text("first note")
    expect(first).to_have_attribute("aria-describedby", "spv-colnote-tip")
    _beside(tip, first)

    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()
    second.hover()
    expect(tip).to_have_text("second note")
    page.mouse.move(880, 5)
    expect(tip).to_be_hidden()


def test_a_text_higher_than_the_box_can_be_read_to_its_end_with_the_mouse_and_with_the_keyboard(page: Page):
    """The script and the style sheet of the app on a page of their own (no app is started): a long explanation scrolls."""
    note = "&#10;".join(f"line {i}" for i in range(1, 121))
    page.set_viewport_size({"width": 900, "height": 600})
    page.set_content(f'<div style="height:2000px"><p><span tabindex="0" class="spv-colnote" data-column-note="{note}">score</span></p></div>')
    page.add_style_tag(path=str(REPO / "config" / "ui" / "theme.css"))
    page.add_script_tag(path=str(REPO / "app" / "src" / "www" / "column_notes.js"))
    name, tip = page.locator(".spv-colnote"), page.locator("#spv-colnote-tip")
    top = "() => document.getElementById('spv-colnote-tip').scrollTop"
    at_end = "() => { const b = document.getElementById('spv-colnote-tip'); return Math.ceil(b.scrollTop + b.clientHeight) >= b.scrollHeight; }"

    name.focus()
    expect(tip).to_be_visible()
    assert page.evaluate("() => { const b = document.getElementById('spv-colnote-tip'); return b.scrollHeight > b.clientHeight; }")
    page.keyboard.press("ArrowDown")
    assert page.evaluate(top) > 0
    page.keyboard.press("End")
    assert page.evaluate(at_end) and page.evaluate("() => window.scrollY") == 0, "the box scrolls, not the page"
    page.keyboard.press("Home")
    assert page.evaluate(top) == 0
    page.keyboard.press("Escape")
    expect(tip).to_be_hidden()
    name.blur()

    name.hover()
    tip.hover()
    page.mouse.wheel(0, 5000)
    page.wait_for_function(at_end)
    expect(tip).to_be_visible()
    page.mouse.move(880, 5)
    expect(tip).to_be_hidden()

