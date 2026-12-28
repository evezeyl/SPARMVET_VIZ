"""BLUEPRINT writes, clicked in a browser and read back from the draft recipe on disk (item 402; `.claude/design/spaces/BLUEPRINT.md`).

Each test clicks on the screen, then reads the draft as the engine reads it (`utils.recipe_loader.load_recipe`) and compares the WHOLE recipe with the one before:
only what was asked may differ. Undo then gives the exact text of every file back. The screen is mounted alone (`blueprint_screen_app.py`) and the recipe
is the small messy one of `blueprint_recipe_fixture.py` (a table, metadata, a join, named T2 and T3, a plot).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_blueprint_screen_edits_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/tests/blueprint_recipe_fixture.py, app/blueprint/screen.py
# @end_deps
"""
import copy
import json
import re
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, KEEP_ALL, SORT_IDS_DOWN, T_DATA, write_source
from app.tests.conftest import own_run_folder
from utils.recipe_loader import load_recipe

FOLDER = own_run_folder("blueprint_edits_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it
TIMEOUT = 30_000

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60_000)
    page.wait_for_timeout(300)


class Draft:
    """The draft recipe of one session, read from disk."""

    def __init__(self, folder: Path):
        self.folder = folder                      # <session>/recipe
        self.file = folder / "messy.yaml"

    def texts(self) -> dict:
        """Every recipe and listing text file (the data copies are not part of undo)."""
        return {p.relative_to(self.folder).as_posix(): p.read_bytes() for p in sorted(self.folder.rglob("*.yaml"))}

    def raw(self) -> dict:
        raw, problems = load_recipe(self.file, include_root=self.folder)
        assert raw is not None, problems
        return raw


def _sessions() -> set:
    return {p for p in (FOLDER / "sessions").glob("*") if p.is_dir() and not p.name.startswith("~")}


def _import(page: Page, source: Path) -> Draft:
    before = _sessions()
    page.fill("#bp-import_path", str(source))
    page.click("#bp-do_import")
    expect(page.locator("#bp-message_text")).to_contain_text("The original file is not changed", timeout=60_000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("Groups and plots", timeout=TIMEOUT)
    _wait(page)
    new = _sessions() - before
    assert len(new) == 1, new
    return Draft(new.pop() / "recipe")


@pytest.fixture(scope="module")
def page_(browser, screen_app):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new", timeout=120_000)
    yield page
    page.close()


@pytest.fixture(scope="module")
def draft(page_, tmp_path_factory):
    page = page_
    return _import(page, write_source(tmp_path_factory.mktemp("src"), CLEAN))


def _pick(page: Page, key: str, heading: str) -> None:
    page.locator(f"""button.spv-bp-node[onclick*='"{key}"']""").click(timeout=TIMEOUT)
    expect(page.locator("#bp-right_view h5").first).to_have_text(heading, timeout=TIMEOUT)
    _wait(page)


def _click_and_say(page: Page, locator, says: str) -> None:
    locator.click()
    expect(page.locator("#bp-message_text")).to_contain_text(says, timeout=60_000)
    _wait(page)


def _undo(page: Page, draft: Draft, texts: dict, times: int = 1) -> None:
    for _ in range(times):
        previous = draft.texts()
        page.click("#bp-undo")
        expect(page.locator("#bp-message_text")).to_contain_text("Undone", timeout=60_000)
        _wait(page)
        assert draft.texts() != previous, "Undo wrote nothing"
    assert draft.texts() == texts, "Undo did not give the exact text back"


def _at(raw: dict, path: tuple):
    for key in path:
        raw = raw[key]
    return raw


# --------------------------------------------------------------------------- the Save button of each form

# (key of the tree, heading of the form, path in the recipe, {widget: (value typed or chosen, value written in the recipe)})
FORMS = {
    "info": ("info", "Info card", ("info",), {"ui_label": ("Renamed card", "Renamed card"), "description": ("Two lines of words", "Two lines of words")}),
    "table": ("table:T", "T", ("data_schemas", "T"), {"ui_label": ("Isolates", "Isolates"), "null_values": ("NA, -, unknown", ["NA", "-", "unknown"]), "strip": ("true", True)}),
    "join": ("join:C", "Join C", ("joins", "C"), {"ui_label": ("Joined", "Joined"), "why": ("to add the country", "to add the country")}),
    "named T2": ("tier:named_t2:t_clean:tier2", "Named T2 t_clean", ("data_schemas", "T", "tier2", "t_clean"), {"ui_label": ("Clean T", "Clean T"), "why": ("low scores out", "low scores out")}),
    "named T3": ("tier:named_t3:c_final:tier3", "Named T3 c_final", ("joins", "C", "tier3", "c_final"), {"ui_label": ("Final", "Final")}),
    "group": ("group:g", "Group g", ("analysis_groups", "g"), {"ui_label": ("Overview", "Overview")}),
    "plot": ("plot:p", "Plot p", ("analysis_groups", "g", "plots", "p"), {"ui_label": ("Counts", "Counts"), "description": ("by group", "by group"), "from": ("c_clean", "c_clean")}),
}


@pytest.mark.parametrize("kind", list(FORMS))
def test_save_writes_what_the_form_holds_and_nothing_else(page_: Page, draft: Draft, kind):
    page = page_
    key, heading, path, values = FORMS[kind]
    texts, before = draft.texts(), draft.raw()
    _pick(page, key, heading)
    for name, (typed, _) in values.items():
        box = page.locator(f"#bp-ef_{name}")
        if box.evaluate("e => e.tagName") == "SELECT":
            box.select_option(typed)
        else:
            box.fill(typed)
    _click_and_say(page, page.locator("#bp-elem_save"), "Change ")
    expected = copy.deepcopy(before)
    for name, (_, written) in values.items():
        _at(expected, path)[name] = written
    assert draft.raw() == expected, "the draft differs from the recipe before in more (or less) than what was saved"
    _undo(page, draft, texts, times=1)       # one Save is one change, whatever the number of boxes


@pytest.mark.parametrize("key,heading", [("info", "Info card"), ("join:C", "Join C"), ("plot:p", "Plot p"), ("group:g", "Group g")])
def test_save_with_nothing_touched_writes_nothing(page_: Page, draft: Draft, key, heading):
    texts = draft.texts()
    _pick(page_, key, heading)
    _click_and_say(page_, page_.locator("#bp-elem_save"), "Nothing changed.")
    assert draft.texts() == texts


def test_save_of_a_table_keeps_the_empty_cell_of_its_null_values(page_: Page, draft: Draft):
    """The table T of the recipe has `null_values: ["NA", ""]`: the box names the empty cell, and Save writes nothing."""
    texts = draft.texts()
    assert draft.raw()["data_schemas"]["T"]["null_values"] == ["NA", ""]
    _pick(page_, "table:T", "T")
    expect(page_.locator("#bp-ef_null_values")).to_have_value("NA, (empty cell)", timeout=TIMEOUT)
    page_.click("#bp-elem_save")
    expect(page_.locator("#bp-message_text")).to_contain_text("Nothing changed", timeout=60_000)
    _wait(page_)
    assert draft.texts() == texts


# --------------------------------------------------------------------------- the steps of a place

T1 = ("data_schemas", "T", "tier1", "steps")


def _step_button(page: Page, number: int, name: str):
    return page.locator("#bp-right_view .spv-bp-steps .spv-bp-row").nth(number).get_by_role("button", name=name, exact=True)


def _open_t1(page: Page) -> None:
    _pick(page, "tier:schema:T:tier1", "Tier 1 of table T")
    expect(page.locator("#bp-right_view .spv-bp-step")).to_have_count(2, timeout=TIMEOUT)


@pytest.mark.parametrize("button,number,order", [
    ("Up", 1, [SORT_IDS_DOWN, KEEP_ALL]),
    ("Down", 0, [SORT_IDS_DOWN, KEEP_ALL]),
    ("Delete", 0, [SORT_IDS_DOWN]),
    ("Delete", 1, [KEEP_ALL]),
])
def test_a_step_is_moved_or_deleted(page_: Page, draft: Draft, button, number, order):
    texts, before = draft.texts(), draft.raw()
    assert _at(before, T1) == [KEEP_ALL, SORT_IDS_DOWN]
    _open_t1(page_)
    _click_and_say(page_, _step_button(page_, number, button), "step" if button != "Delete" else "elete")
    expected = copy.deepcopy(before)
    _at(expected, T1[:-1])["steps"] = order
    assert draft.raw() == expected
    _undo(page_, draft, texts)


def test_a_step_is_edited_and_the_table_follows(page_: Page, draft: Draft):
    """The sort goes from descending to ascending: the step is written, and the first row of the table shown is the other end of the ids."""
    page = page_
    texts, before = draft.texts(), draft.raw()
    _open_t1(page)
    first_id = page.locator("#bp-table_body tbody tr").first.locator("td").first
    expect(first_id).to_have_text("s9", timeout=TIMEOUT)      # descending; s9 is an id of the metadata that the table lacks
    _step_button(page, 1, "Edit").click()
    box = page.locator("#bp-sp_descending")                    # a text box: true, false, or a list with one value per column
    expect(box).to_have_value(re.compile(r"^true\b"), timeout=TIMEOUT)
    box.fill("false")
    _click_and_say(page, page.locator("#bp-step_save"), "Change step 2")
    expected = copy.deepcopy(before)
    _at(expected, T1)[1]["descending"] = False
    assert draft.raw() == expected
    expect(first_id).to_have_text("s1", timeout=TIMEOUT)       # ascending: " s1", the space is part of the id
    _undo(page, draft, texts)


def test_a_step_is_edited_through_its_choice_boxes(page_: Page, draft: Draft):
    """One box that is a plain list (the operator) and one that is a list of columns: what is picked in each is what is written."""
    page = page_
    texts, before = draft.texts(), draft.raw()
    _open_t1(page)
    _step_button(page, 0, "Edit").click()
    expect(page.locator("#bp-sp_op")).to_have_value("ne", timeout=TIMEOUT)
    page.select_option("#bp-sp_op", "eq")
    _wait(page)
    _click_and_say(page, page.locator("#bp-step_save"), "Change step 1")
    expected = copy.deepcopy(before)
    _at(expected, T1)[0]["op"] = "eq"
    assert draft.raw() == expected
    _step_button(page, 1, "Edit").click()
    columns = page.locator("#bp-sp_by + .selectize-control")
    columns.locator(".selectize-input").click()
    columns.locator(".selectize-dropdown-content [data-value='group']").click()
    expect(columns.locator(".selectize-input .item[data-value='group']")).to_have_count(1)
    page.keyboard.press("Escape")
    _wait(page)
    _click_and_say(page, page.locator("#bp-step_save"), "Change step 2")
    _at(expected, T1)[1]["by"] = ["sample_id", "group"]
    assert draft.raw() == expected
    _undo(page, draft, texts, times=2)


def test_a_step_saved_with_nothing_touched_is_not_changed(page_: Page, draft: Draft):
    page = page_
    before = draft.raw()
    texts = draft.texts()
    _open_t1(page)
    _step_button(page, 1, "Edit").click()
    expect(page.locator("#bp-sp_descending")).to_be_visible(timeout=TIMEOUT)
    _wait(page)
    page.click("#bp-step_save")
    expect(page.locator("#bp-step_save")).to_have_count(0, timeout=60_000)      # the form closes when the save is done
    _wait(page)
    assert draft.raw() == before
    if draft.texts() != texts:                                                  # the writer may set the step again in its own layout: put the text back for the next tests
        _undo(page, draft, texts)


# --------------------------------------------------------------------------- the fields

def test_a_field_is_deleted(page_: Page, draft: Draft):
    page = page_
    texts, before = draft.texts(), draft.raw()
    _pick(page, "fields:T", "Fields of table T")
    row = page.locator("#bp-fields_table tbody tr", has_text="score")
    _click_and_say(page, row.get_by_role("button", name="Delete"), "Delete the field score")
    expected = copy.deepcopy(before)
    del expected["data_schemas"]["T"]["input_fields"]["score"]
    assert draft.raw() == expected
    _undo(page, draft, texts)


def test_an_uploaded_data_file_is_copied_listed_and_read(page_: Page, draft: Draft, tmp_path):
    page = page_
    content = b"sample_id\tgroup\tscore\nn1\tA\t1.0\nn2\tB\t2.0\n"
    source = tmp_path / "newer.tsv"
    source.write_bytes(content)
    _pick(page, "fields:T", "Fields of table T")
    page.set_input_files("#bp-table_file", str(source))
    expect(page.locator("#bp-message_text")).to_contain_text("newer.tsv", timeout=60_000)
    _wait(page)
    assert (draft.folder / "data" / "newer.tsv").read_bytes() == content
    listing = (draft.folder / "messy.data.yaml").read_text(encoding="utf-8")
    assert "data/newer.tsv" in listing and "data/T.tsv" not in listing, listing
    _pick(page, "tier:schema:T:tier1", "Tier 1 of table T")
    expect(page.locator("#bp-table_line")).to_contain_text("8 rows", timeout=TIMEOUT)      # n1, n2 and the six ids of the metadata the new file lacks
    expect(page.locator("#bp-table_body")).to_contain_text("n2", timeout=TIMEOUT)


def test_the_fields_of_an_empty_table_are_proposed_from_its_file(page_: Page, tmp_path):
    """A second recipe, whose table T has no field: the proposal writes one field per column of T.tsv; the rest of the recipe is untouched."""
    page = page_
    source = write_source(tmp_path / "empty", CLEAN)
    text = source.read_text(encoding="utf-8")
    start = text.index("    input_fields:\n")
    end = text.index("    tier1:", start)
    source.write_text(text[:start] + "    input_fields: {}\n" + text[end:], encoding="utf-8")
    page.click("#bp-import_recipe")
    _wait(page)
    draft = _import(page, source)
    texts, before = draft.texts(), draft.raw()
    assert not before["data_schemas"]["T"]["input_fields"]
    _pick(page, "fields:T", "Fields of table T")
    _click_and_say(page, page.locator("#bp-propose"), "Propose the fields of table T")
    after = draft.raw()
    fields = after["data_schemas"]["T"]["input_fields"]
    assert [v["original_name"] for v in fields.values()] == T_DATA.splitlines()[0].split("\t"), fields
    assert all(v["type"] for v in fields.values()), fields
    rest = copy.deepcopy(after)
    rest["data_schemas"]["T"]["input_fields"] = before["data_schemas"]["T"]["input_fields"]
    assert rest == before
    _undo(page, draft, texts)


def test_a_column_the_table_lacks_is_marked_in_the_box_and_kept_by_save(page_: Page, tmp_path):
    """The step sorts by a column that is not there, in an order that is not the order of the table: the box marks it as not a column, and Save writes nothing."""
    page = page_
    step = {"action": "polars_sort", "by": ["score", "gone", "sample_id"], "maintain_order": True}
    source = write_source(tmp_path / "unknown", dict(CLEAN, t1=[step]))
    page.click("#bp-import_recipe")
    _wait(page)
    draft = _import(page, source)
    texts = draft.texts()
    _pick(page, "tier:schema:T:tier1", "Tier 1 of table T")
    _step_button(page, 0, "Edit").click()
    expect(page.locator("#bp-step_save")).to_be_visible(timeout=TIMEOUT)
    expect(page.locator("#bp-right_view")).to_contain_text("gone (not a column here)", timeout=TIMEOUT)
    _wait(page)
    page.click("#bp-step_save")
    expect(page.locator("#bp-step_save")).to_have_count(0, timeout=60_000)
    _wait(page)
    assert draft.texts() == texts


# --------------------------------------------------------------------------- two quick clicks on Undo and Redo

def _journal(draft: Draft) -> list:
    """The words of the journal of the session: change, undo and redo, in their order."""
    log = draft.folder.parent / "journal" / "journal.jsonl"
    return [json.loads(line)["event"] for line in log.read_text().splitlines() if line.strip()]


def _settle(page: Page) -> None:
    _wait(page)
    page.wait_for_timeout(1500)
    _wait(page)


@pytest.mark.parametrize("gap_ms", [0, 40, 400])
def test_two_quick_clicks_on_undo_undo_one_or_two_steps_and_redo_brings_every_one_back(page_: Page, tmp_path, gap_ms):
    page = page_
    if page.locator("#bp-import_recipe").count():      # a session is open; alone, the page is still on the start screen
        page.click("#bp-import_recipe")
        _wait(page)
    draft = _import(page, write_source(tmp_path / "src", CLEAN))       # its own session: the journal read is the one the page writes
    start = draft.texts()
    states = [start]
    for key, heading, words in (("info", "Info card", f"card {gap_ms}"), ("table:T", "T", f"table {gap_ms}")):
        _pick(page, key, heading)
        page.locator("#bp-ef_ui_label").fill(words)
        _click_and_say(page, page.locator("#bp-elem_save"), "Change ")
        states.append(draft.texts())

    def twice(button: str) -> int:
        word = button.split("-")[1]
        before = _journal(draft).count(word)
        page.evaluate("""([id, gap]) => new Promise(done => {
            document.getElementById(id).click();
            if (gap === 0) { document.getElementById(id).click(); done(); return; }
            setTimeout(() => { document.getElementById(id).click(); done(); }, gap);
        })""", [button, gap_ms])
        _settle(page)
        return _journal(draft).count(word) - before

    undone = twice("bp-undo")
    print(f"gap {gap_ms}: {undone} undone")
    assert undone in (1, 2)
    assert draft.texts() == states[2 - undone]
    redone = twice("bp-redo")
    print(f"gap {gap_ms}: {redone} redone")
    assert redone in (1, 2) and redone <= undone
    assert draft.texts() == states[2 - undone + redone]
    for _ in range(undone - redone):
        _click_and_say(page, page.locator("#bp-redo"), "Done again")
    assert draft.texts() == states[2], "Redo did not bring back every undone change"
    _undo(page, draft, start, times=2)


# --------------------------------------------------------------------------- the rows at each step (D-1811)

def test_the_join_says_how_many_lines_became_how_many(page_: Page, draft: Draft):
    _pick(page_, "tier:join:C:tier1", "Tier 1 of join C")
    notes = page_.locator("#bp-right_view .spv-bp-nodenote")
    expect(page_.locator("text=Step 1 (polars_join): 7 lines became 7 at this join. 2 of the 7 lines hold a line added for an id")).to_be_visible(timeout=TIMEOUT)
    expect(page_.locator("text=Step 2 (polars_sort): 7 rows before, 7 after (0 removed).")).to_be_visible(timeout=TIMEOUT)
    assert notes.count() >= 2
