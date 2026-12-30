"""The list of column names offered while `pl.col('` is typed in a formula box of BLUEPRINT (D-1790), in a browser.

The first tests give the script alone texts as a box holds them and check what taking a name writes by reading it back as YAML and Python. The others type in the screen.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_formula_columns_browser.py -q

# @deps
# consumes: app/src/www/formula_columns.js, app/tests/blueprint_screen_app.py, app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.6)
# @end_deps
"""
import ast
import shutil
from pathlib import Path

import pytest
import yaml
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, KEEP_ALL, write_source
from app.tests.test_blueprint_screen_browser import FOLDER, _wait

BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only
screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")
SCRIPT = Path(__file__).resolve().parents[1] / "src" / "www" / "formula_columns.js"

ODD = ["O'Doe", 'say "hi"', "blå bær ø", "fish 🐟", "<b>x</b>", "a, b", "x: y", "n #2", "back\\slash", "br[0]{1}?", "tab\there"]
# a box as the app shows it or a person types it, with | where the caret is
BOXES = ["n: pl.col('|", "n: pl.col(\"|", "n: pl.col('| * 2", "n: pl.col('|') * 2", "{n: pl.col('|') * 2}", "{n: 'pl.col(''|'') + 1'}", "{n: 'pl.col(\"|\")'}",
         "{n: \"pl.col('|')\"}", "{n: \"pl.col(\\\"|\\\")\"}", "- pl.col('|') > 1", "[\"pl.col('|') > 1\"]", "n: |-\n  pl.col('|') +\n  1",
         "a: pl.lit(1)\nb: pl.when(pl.col('a') > 1, pl.col('|'))"]


@pytest.fixture(scope="module")
def script_page(browser):
    page = browser.new_page()
    page.set_content("<html><body></body></html>")
    page.add_script_tag(path=str(SCRIPT))
    yield page
    page.close()


def _js(page: Page, function: str, *args):
    return page.evaluate(f"a => window.spvFormulaColumns.{function}(...a)", list(args))


def _col_names(value) -> list:
    """The names given to pl.col in every formula of a loaded box."""
    texts = list(value.values()) if isinstance(value, dict) else value
    found = []
    for text in texts:
        for node in ast.walk(ast.parse(str(text).replace("\n", " "), mode="eval")):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "col":
                found += [a.value for a in node.args]
    return found


@pytest.mark.parametrize("box", BOXES)
def test_a_taken_name_reads_back_as_exactly_that_column_in_every_way_of_writing(script_page: Page, box):
    caret = box.rindex("|")
    text = box[:caret] + box[caret + 1:]
    caret_js = len(text[:caret].encode("utf-16-le")) // 2
    taken_any = 0
    for name in ODD + ["score"]:
        result = _js(script_page, "taken", text, caret_js, name)
        if result is None:      # only an unquoted value may be unable to hold a name
            assert name in ("a, b", "x: y", "n #2", "br[0]{1}?"), (box, name)
            continue
        taken_any += 1
        loaded = yaml.safe_load(result["text"])
        assert name in _col_names(loaded), (box, name, result["text"])
    assert taken_any >= len(ODD) - 3


def test_what_was_typed_stays_and_only_the_name_and_its_end_are_written(script_page: Page):
    assert _js(script_page, "taken", "n: pl.col('sc * 2", 13, "score") == {"text": "n: pl.col('score') * 2", "caret": 18}
    assert _js(script_page, "taken", "n: pl.col('sc') * 2", 13, "score") == {"text": "n: pl.col('score') * 2", "caret": 17}
    assert _js(script_page, "taken", "n: pl.col('sc|x') * 2".replace("|", ""), 13, "score")["text"] == "n: pl.col('score') * 2"
    assert _js(script_page, "taken", "n: pl.col('sc', 'b')", 13, "score")["text"] == "n: pl.col('score', 'b')"


@pytest.mark.parametrize("text", ["n: pl.lit('", "n: pl.col('a') + '", "n: xpl.col('", "n: df.pl.col('", "n: \"pl.lit(\\\"pl.col('\\\")", "pl.col", "n: pl.col(",
                                  "n: pl.col('a')", "# pl.col('", "", "pl.col('", "n: 'pl.col(''a'')'"])
def test_outside_the_name_of_pl_col_there_is_nothing(script_page: Page, text):
    found = _js(script_page, "at", text, len(text))
    assert (found is None) == (text != "pl.col('"), (text, found)


def test_begin_with_comes_before_contain(script_page: Page):
    assert _js(script_page, "offered", ["zsc", "Score", "a", "sc"], "sc") == ["Score", "sc", "zsc"]


# -- the screen ----------------------------------------------------------------------------------------------------------------------------------------------
MADE = {"action": "polars_with_columns", "named_exprs": {name: "pl.lit(1)" for name in ("O'Doe", "<b>x</b>", "blå bær", "a, b")}}


@pytest.fixture(scope="module")
def formula_page(browser, screen_app, tmp_path_factory):
    shutil.rmtree(FOLDER, ignore_errors=True)
    source = write_source(tmp_path_factory.mktemp("formulasource"), dict(CLEAN, t1=[KEEP_ALL, MADE]))
    page = browser.new_page()
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-import_path")
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    _wait(page)
    expect(page.locator("#bp-check_line")).to_contain_text("errors", timeout=60000)
    page.click(".spv-bp-node:has-text('Tier 1') >> nth=0")
    _wait(page)
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_with_columns")
    _wait(page)
    yield page
    page.close()


def _options(page: Page):
    return page.locator(".spv-formula-option")


def _type(page: Page, text: str):
    box = page.locator("#bp-sp_named_exprs")
    box.fill("")
    box.press_sequentially(text)
    return box


def test_the_list_opens_inside_pl_col_and_a_name_is_taken_by_an_act(formula_page: Page):
    page = formula_page
    box = _type(page, "n: pl.col('sc")
    expect(_options(page)).to_have_text(["score"])
    expect(box).to_have_attribute("aria-expanded", "true")
    expect(box).to_have_attribute("role", "combobox")
    expect(page.get_by_role("listbox", name="Column names at this step")).to_be_visible()
    expect(box).to_have_value("n: pl.col('sc")                       # nothing is taken by itself
    box.press("Enter")
    expect(box).to_have_value("n: pl.col('score')")
    expect(_options(page)).to_have_count(0)
    box.press("Control+z")
    expect(box).to_have_value("n: pl.col('sc")


def test_arrows_tab_click_and_escape(formula_page: Page):
    page = formula_page
    box = _type(page, "n: pl.col('")
    names = _options(page).all_inner_texts()
    assert {"sample_id", "group", "score", "O'Doe", "<b>x</b>", "blå bær", "a, b"} <= set(names), names
    assert page.locator(".spv-formula-list b").count() == 0      # a name is text, never markup
    box.press("ArrowDown")
    expect(_options(page).nth(1)).to_have_attribute("aria-selected", "true")
    assert box.get_attribute("aria-activedescendant") == _options(page).nth(1).get_attribute("id")
    box.press("Tab")
    expect(box).to_have_value(f"n: pl.col('{names[1]}')")
    box = _type(page, "n: pl.col('")
    box.press("Escape")
    expect(_options(page)).to_have_count(0)
    expect(box).to_have_value("n: pl.col('")
    box.press_sequentially("O")
    page.locator(".spv-formula-option:has-text('Doe')").click()
    expect(box).to_have_value("n: pl.col('O\\'Doe')")
    expect(box).to_be_focused()


def test_no_list_outside_pl_col_and_enter_does_what_it_did(formula_page: Page):
    page = formula_page
    box = _type(page, "n: pl.lit('sc")
    expect(_options(page)).to_have_count(0)
    box.press("Enter")
    expect(box).to_have_value("n: pl.lit('sc")
    _type(page, "n: pl.col('no_such")
    expect(_options(page)).to_have_count(0)


def test_save_keeps_the_exact_text(formula_page: Page):
    page = formula_page
    box = _type(page, "n: pl.col('sc")
    box.press("Enter")
    box.press_sequentially(" * 2")
    page.click("#bp-step_save")
    _wait(page)
    expect(page.locator("#bp-message_text")).not_to_be_empty()
    saved = [path for path in Path(FOLDER).rglob("messy.yaml")]
    held = yaml.safe_load(saved[0].read_text(encoding="utf-8"))["data_schemas"]["T"]["tier1"]["steps"]
    assert held[-1]["named_exprs"] == {"n": "pl.col('score') * 2"}, held[-1]


def test_a_written_step_and_a_second_window(formula_page: Page, screen_app, browser):
    """A written step is shown as YAML in a text area; its names are those BEFORE the step, and those of the draft as the form was drawn."""
    page = formula_page
    page.locator("button:has-text('Edit')").nth(1).click()
    _wait(page)
    box = page.locator("#bp-sp_named_exprs")
    expect(box).to_be_visible(timeout=15000)
    text = box.input_value()
    at = text.index("pl.lit(1)")
    box.evaluate("(b, at) => { b.focus(); b.setSelectionRange(at, at); }", at)
    other = browser.new_page()
    other.goto(screen_app.url)
    other.wait_for_load_state("networkidle")
    box.press_sequentially("pl.col('")
    names = _options(page).all_inner_texts()
    assert "score" in names and "O'Doe" not in names, names      # the step's own columns are not before it
    other.close()
    box.press("Escape")


def test_a_name_that_cannot_be_written_is_shown_and_not_taken(formula_page: Page):
    page = formula_page
    page.locator("#bp-step_cancel").click()
    _wait(page)
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_with_columns")
    _wait(page)
    box = _type(page, "{n: pl.col('a")
    first = _options(page).first                      # "a, b" begins with what is typed, so it comes first
    expect(first).to_contain_text("a, b")
    expect(first).to_have_attribute("aria-disabled", "true")
    expect(first).to_contain_text("double quotation marks")
    box.press("Enter")
    expect(box).to_have_value("{n: pl.col('a")
    expect(_options(page)).to_have_count(0)
