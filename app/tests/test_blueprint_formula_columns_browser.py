"""The list of column names offered while `pl.col('` is typed in a formula box of BLUEPRINT (D-1790), in a browser.

The first tests give the script alone texts as a box holds them and check what taking a name writes by reading it back as YAML and Python. The others type in the screen.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_formula_columns_browser.py -q

# @deps
# consumes: app/src/www/formula_columns.js, app/tests/blueprint_screen_app.py, app/blueprint/screen.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.6)
# @end_deps
"""
import ast
import html
import json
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

ODD = ["O'Doe", 'say "hi"', "blå bær ø", "fish 🐟", "<b>x</b>", "a, b", "x: y", "n #2", "back\\slash", "br[0]{1}?", "tab\there", "a\\new", "end\\"]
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
    assert _js(script_page, "offered", ["zsc", "Score", "a", "sc"], "sc") == ["sc", "Score", "zsc"]
    assert _js(script_page, "offered", ["score_2", "score"], "score") == ["score", "score_2"]                     # the exact name first
    assert _js(script_page, "offered", ["Score", "score_2", "score"], "score") == ["score", "Score", "score_2"]   # capitals count for that


@pytest.mark.parametrize("name", ["^a.*$", "^$", "^x\ny$"])
def test_a_name_that_polars_reads_as_a_pattern_is_not_written(script_page: Page, name):
    assert _js(script_page, "taken", "n: pl.col('", 12, name) is None
    assert _js(script_page, "taken", "n: pl.col('", 12, name[:-1]) is not None


# -- the list, on a box alone ----------------------------------------------------------------------------------------------------------------------------------
@pytest.fixture
def lone_box(browser):
    """A page with one formula box for the columns given, and a field after it; `keys` records what reaches the document after the box."""
    opened = []

    def make(columns):
        page = browser.new_page()
        opened.append(page)
        page.set_content(f'''<div data-formula-columns="{html.escape(json.dumps(columns))}"><textarea id="box"></textarea></div><input id="next">''')
        page.add_script_tag(path=str(SCRIPT))
        page.evaluate("() => { window.keys = []; document.addEventListener('keydown', e => window.keys.push(e.key + (e.defaultPrevented ? '!' : ''))); }")
        return page, page.locator("#box")
    yield make
    for page in opened:
        page.close()


def _caret(box, at: int) -> None:
    box.evaluate("(b, at) => { b.focus(); b.setSelectionRange(at, at); }", at)


@pytest.mark.parametrize("columns,typed", [(["score_2", "score"], "score"), (["Score", "score"], "score"), (["score", "Score"], "Score"), (["sc_old", "score"], "sc")])
@pytest.mark.parametrize("key", ["Enter", "Tab"])
def test_enter_and_tab_take_nothing_until_an_arrow_key_chose_a_line(lone_box, columns, typed, key):
    page, box = lone_box(columns)
    box.press_sequentially(f"pl.col('{typed}")
    expect(_options(page)).not_to_have_count(0)
    assert page.locator("[role='option'][aria-selected='true']").count() == 0
    box.press(key)
    expect(box).to_have_value(f"pl.col('{typed}" + ("\n" if key == "Enter" else ""))
    if key == "Tab":
        expect(page.locator("#next")).to_be_focused()
        expect(_options(page)).to_have_count(0)


def test_the_caret_inside_a_finished_name_and_enter_change_no_name(lone_box):
    page, box = lone_box(["sc_old", "score"])
    box.fill("pl.col('score')")
    _caret(box, len("pl.col('sc"))
    box.press("ArrowRight")
    box.press("ArrowLeft")                                            # the caret moved with a key: the list opens
    expect(_options(page)).to_have_text(["sc_old", "score"])
    box.press("Enter")
    expect(box).to_have_value("pl.col('sc\nore')")


def test_typing_on_and_arrow_down_reach_the_longer_name(lone_box):
    page, box = lone_box(["score_2", "score"])
    box.press_sequentially("pl.col('score")
    expect(_options(page).locator(".spv-formula-name")).to_have_text(["score", "score_2"])
    box.press("ArrowUp")                                              # from no line, up goes to the last
    expect(_options(page).nth(1)).to_have_attribute("aria-selected", "true")
    box.press("Enter")
    expect(box).to_have_value("pl.col('score_2')")


def test_escape_closes_the_list_and_passes_on_to_nothing_else(lone_box):
    page, box = lone_box(["score"])
    box.press_sequentially("pl.col('")
    page.evaluate("() => { window.keys = []; }")
    box.press("Escape")
    expect(_options(page)).to_have_count(0)
    assert page.evaluate("() => window.keys") == []
    box.press("Escape")                                               # with no list the key goes on as before
    assert page.evaluate("() => window.keys") == ["Escape"]


def test_there_is_no_list_while_text_is_selected(lone_box):
    page, box = lone_box(["score"])
    box.press_sequentially("pl.col('sc")
    expect(_options(page)).to_have_count(1)
    box.press("Shift+ArrowLeft")
    expect(_options(page)).to_have_count(0)
    box.press("ArrowRight")
    expect(_options(page)).to_have_count(1)


def test_a_pattern_name_is_shown_with_why_and_not_taken(lone_box):
    page, box = lone_box(["^a.*$"])
    box.press_sequentially("pl.col('")
    option = _options(page).first
    expect(option).to_have_attribute("aria-disabled", "true")
    expect(option).to_contain_text("as a pattern")
    box.press("ArrowDown")
    box.press("Enter")
    expect(box).to_have_value("pl.col('\n")
    box.fill("pl.col('")
    option.click(force=True)
    expect(box).to_have_value("pl.col('")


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
    box.press("ArrowDown")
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
    box.press("ArrowDown")
    box.press("Enter")
    box.press_sequentially(" * 2")
    page.click("#bp-step_save")
    _wait(page)
    expect(page.locator("#bp-message_text")).not_to_be_empty()
    saved = [path for path in Path(FOLDER).rglob("messy.yaml")]
    held = yaml.safe_load(saved[0].read_text(encoding="utf-8"))["data_schemas"]["T"]["tier1"]["steps"]
    assert held[-1]["named_exprs"] == {"n": "pl.col('score') * 2"}, held[-1]


def test_a_written_step_offers_the_columns_before_it(formula_page: Page):
    """A written step is shown as YAML in a text area; its names are those BEFORE the step."""
    page = formula_page
    page.locator("button:has-text('Edit')").nth(1).click()
    _wait(page)
    box = page.locator("#bp-sp_named_exprs")
    expect(box).to_be_visible(timeout=15000)
    text = box.input_value()
    at = text.index("pl.lit(1)")
    box.evaluate("(b, at) => { b.focus(); b.setSelectionRange(at, at); }", at)
    box.press_sequentially("pl.col('")
    names = _options(page).all_inner_texts()
    assert "score" in names and "O'Doe" not in names, names      # the step's own columns are not before it
    box.press("Escape")


def _add_form(page: Page) -> None:
    page.click("#bp-add_open")
    _wait(page)
    page.select_option("#bp-step_action", "polars_with_columns")
    _wait(page)


def test_after_a_change_in_another_window_the_names_are_those_of_the_form_as_drawn(formula_page: Page, screen_app, browser):
    page = formula_page
    page.click("#bp-step_cancel")
    _wait(page)
    _add_form(page)
    other = browser.new_page()
    other.goto(screen_app.url)
    other.locator("button:text-is('Open')").first.click()
    _wait(other)
    other.click(".spv-bp-node:has-text('Tier 1') >> nth=0")
    _wait(other)
    _add_form(other)
    other.locator("#bp-sp_named_exprs").fill("late_col: pl.lit(2)")
    _wait(other)
    other.click("#bp-step_save")
    _wait(other)
    saved = [path for path in Path(FOLDER).rglob("messy.yaml")]
    assert "late_col" in saved[0].read_text(encoding="utf-8")             # the draft did change
    other.close()
    _type(page, "n: pl.col('")
    names = _options(page).all_inner_texts()
    assert "score" in names and "late_col" not in names, names
    page.locator("#bp-sp_named_exprs").press("Escape")                    # the open list lies over the buttons below
    page.click("#bp-step_cancel")
    _wait(page)
    _add_form(page)
    _type(page, "n: pl.col('late")
    expect(_options(page).locator(".spv-formula-name")).to_have_text(["late_col"])      # a form drawn now knows it
    page.locator("#bp-sp_named_exprs").press("Escape")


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


TWO_PLACES = "a: pl.col('sc')\nc: pl.col('score"


def _choose_at_the_first_place(box) -> None:
    """The list is open for the first pl.col and its first line (sc_old) is chosen with an arrow key."""
    box.fill(TWO_PLACES)
    _caret(box, len("a: pl.col('sc"))
    box.press("ArrowRight")
    box.press("ArrowLeft")
    box.press("ArrowDown")
    expect(_options(box.page).first).to_have_attribute("aria-selected", "true")


def _move_by_page_down(box) -> None:
    box.press("PageDown")
    assert box.evaluate("b => b.selectionStart") == len(TWO_PLACES)


def _move_by_right_click(box) -> None:
    box.click(button="right", position={"x": 150, "y": 24})
    assert box.evaluate("b => b.selectionStart") != len("a: pl.col('sc")


def _move_without_an_event(box) -> None:
    _caret(box, len(TWO_PLACES))


@pytest.mark.parametrize("move", [_move_by_page_down, _move_by_right_click, _move_without_an_event])
@pytest.mark.parametrize("key", ["Enter", "Tab"])
def test_a_line_chosen_before_the_caret_moved_is_not_written(lone_box, move, key):
    page, box = lone_box(["sc_old", "score"])
    _choose_at_the_first_place(box)
    move(box)
    at = box.evaluate("b => b.selectionStart")
    box.press(key)
    expect(box).to_have_value(TWO_PLACES[:at] + "\n" + TWO_PLACES[at:] if key == "Enter" else TWO_PLACES)
    if key == "Tab":
        expect(page.locator("#next")).to_be_focused()


@pytest.mark.parametrize("change", ["b => b.setSelectionRange(b.value.length, b.value.length)", "b => { b.value = b.value + 'r'; }"])
def test_a_click_on_a_line_of_a_list_drawn_for_another_place_writes_nothing(lone_box, change):
    page, box = lone_box(["sc_old", "score"])
    _choose_at_the_first_place(box)
    box.evaluate(change)
    held = box.input_value()
    _options(page).first.click()
    expect(box).to_have_value(held)
    expect(_options(page)).to_have_count(0)
