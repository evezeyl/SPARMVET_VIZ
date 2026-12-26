"""BLUEPRINT controls, clicked in a browser and read back from the files they write (D-1799: a control that is shown does something).

Redo, a change of a shared file (for both places, or as an own copy), the join made by the form, the import of files that lie outside the recipe's folder, the session zip with and
without the copies of the data, and the delete of a session. Each test reads the draft's files (or the zip) after the click, not the screen.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_blueprint_effects_browser.py -q

# @deps
# consumes: app/tests/blueprint_screen_app.py, app/tests/blueprint_recipe_fixture.py, app/blueprint/screen.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# @end_deps
"""
import shutil
import zipfile
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.blueprint_recipe_fixture import CLEAN, T_DATA, write_source
from app.tests.conftest import own_run_folder
from utils.recipe_loader import load_recipe

FOLDER = own_run_folder("blueprint_effects_state")
BLUEPRINT_FOLDER = FOLDER      # conftest sets SPARMVET_TEST_BLUEPRINT_FOLDER to it for this module only, before the app starts, and restores it
TIMEOUT = 30_000

screen_app = create_app_fixture(str(Path(__file__).parent / "blueprint_screen_app.py"), scope="module")


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60_000)
    page.wait_for_timeout(300)


def _say(page: Page, locator, words: str) -> None:
    locator.click()
    expect(page.locator("#bp-message_text")).to_contain_text(words, timeout=60_000)
    _wait(page)


def _sessions() -> set:
    return {p for p in (FOLDER / "sessions").glob("*") if p.is_dir() and not p.name.startswith("~")}


def _recipe(session: Path, name: str = "messy") -> dict:
    raw, problems = load_recipe(session / "recipe" / f"{name}.yaml", include_root=session / "recipe")
    assert raw is not None, problems
    return raw


def _import(page: Page, recipe: Path) -> Path:
    """Import the recipe file through the start card; the folder of the new session."""
    before = _sessions()
    if page.locator("#bp-import_recipe").is_visible():
        page.click("#bp-import_recipe")
        _wait(page)
    page.fill("#bp-import_path", str(recipe))
    _say(page, page.locator("#bp-do_import"), "The original file is not changed")
    new = _sessions() - before
    assert len(new) == 1, new
    return new.pop()


@pytest.fixture(scope="module")
def page_(browser, screen_app):
    shutil.rmtree(FOLDER, ignore_errors=True)
    page = browser.new_page()
    page.goto(screen_app.url)
    page.wait_for_selector("#bp-start_new", timeout=120_000)
    yield page
    page.close()


def test_redo_writes_the_change_again(page_: Page, tmp_path):
    page = page_
    session = _import(page, write_source(tmp_path, CLEAN))
    before = (session / "recipe" / "messy.yaml").read_bytes()
    page.locator("""button.spv-bp-node[onclick*='"info"']""").click(timeout=TIMEOUT)
    expect(page.locator("#bp-right_view h5").first).to_have_text("Info card", timeout=TIMEOUT)
    _wait(page)
    page.fill("#bp-ef_ui_label", "Renamed card")
    _say(page, page.locator("#bp-elem_save"), "Change info card.")
    changed = (session / "recipe" / "messy.yaml").read_bytes()
    assert changed != before and _recipe(session)["info"]["ui_label"] == "Renamed card"
    _say(page, page.locator("#bp-undo"), "Undone")
    assert (session / "recipe" / "messy.yaml").read_bytes() == before
    _say(page, page.locator("#bp-redo"), "Done again")
    assert (session / "recipe" / "messy.yaml").read_bytes() == changed


def _shared_source(folder: Path) -> Path:
    """The messy recipe with a second table U whose input fields are the SAME included file as those of T."""
    recipe = write_source(folder, CLEAN)
    text = recipe.read_text()
    start, end = text.index("    input_fields:\n"), text.index("    tier1: {steps:")
    fields = text[start + len("    input_fields:\n"):end]
    (folder / "fields.yaml").write_text("".join(line[6:] for line in fields.splitlines(True)))
    text = text[:start] + "    input_fields: !include fields.yaml\n" + text[end:]
    start, end = text.index("  T:\n"), text.index("metadata_schema:\n")
    second = text[start:end].replace("  T:\n", "  U:\n", 1).replace("ui_label: T\n", "ui_label: U\n").replace("T_not_in_original_data", "U_not_in_original_data")
    second = second[:second.index("    tier1: {steps:")] + "    tier1: {steps: []}\n"
    recipe.write_text(text[:end] + second + text[end:])
    (folder / "data" / "U.tsv").write_text(T_DATA)
    listing = folder / "messy.data.yaml"
    listing.write_text(listing.read_text().replace("data/T.tsv", "data/T.tsv\n  U: data/U.tsv"))
    return recipe


def _field_types(session: Path) -> dict:
    raw = _recipe(session)
    return {t: raw["data_schemas"][t]["input_fields"]["group"]["type"] for t in ("T", "U")}


@pytest.mark.parametrize("button, expected", [("shared_both", {"T": "Categorical", "U": "Categorical"}), ("shared_own", {"T": "Categorical", "U": "String"})])
def test_a_change_of_a_shared_file_reaches_both_places_or_only_the_own_copy(page_: Page, tmp_path, button, expected):
    page = page_
    session = _import(page, _shared_source(tmp_path))
    assert _field_types(session) == {"T": "String", "U": "String"}
    page.click(".spv-bp-node:has-text('Fields') >> nth=0", timeout=TIMEOUT)
    expect(page.locator("#bp-fields_table")).to_be_visible(timeout=TIMEOUT)
    _wait(page)
    page.select_option("#bp-fields_table select[aria-label='Type of group']", "Categorical")
    expect(page.locator(f"#bp-{button}")).to_be_visible(timeout=TIMEOUT)
    assert _field_types(session) == {"T": "String", "U": "String"}      # nothing before the answer
    _say(page, page.locator(f"#bp-{button}"), "type of group")
    assert _field_types(session) == expected


def test_the_join_made_by_the_form_is_written_in_the_recipe(page_: Page, tmp_path):
    page = page_
    session = _import(page, write_source(tmp_path, CLEAN))
    page.locator("""button.spv-bp-node[onclick*='"tier:schema:T:tier1"']""").click(timeout=TIMEOUT)
    page.locator("#bp-right_view").get_by_role("button", name="New join").click(timeout=TIMEOUT)
    page.fill("#bp-br_id", "D")
    page.fill("#bp-br_label", "Joined again")
    box = page.locator("#bp-br_with + .selectize-control")
    box.locator(".selectize-input").click()
    box.locator(".selectize-dropdown-content [data-value='metadata_schema']").click()
    page.keyboard.press("Escape")
    _wait(page)
    assert "D" not in _recipe(session)["joins"]
    _say(page, page.locator("#bp-branch_do"), "new join D")
    join = _recipe(session)["joins"]["D"]
    assert join["from"] == ["T", "metadata_schema"] and join["ui_label"] == "Joined again" and join["tier1"] == {"steps": []}


def test_the_files_outside_the_recipe_folder_are_copied_into_the_draft(page_: Page, tmp_path):
    page = page_
    recipe = write_source(tmp_path / "rec", CLEAN)
    text = recipe.read_text()
    start = text.index("    tier1: {steps:")
    steps = text[start:text.index("\n", start)].replace("    tier1: ", "")
    (tmp_path / "shared").mkdir()
    (tmp_path / "shared" / "t1.yaml").write_text(steps.replace("{steps:", "steps:")[:-1] + "\n")
    recipe.write_text(text.replace("    tier1: " + steps, "    tier1: !include ../shared/t1.yaml", 1))
    original = recipe.read_bytes()
    before = _sessions()
    if page.locator("#bp-import_recipe").is_visible():
        page.click("#bp-import_recipe")
        _wait(page)
    page.fill("#bp-import_path", str(recipe))
    page.click("#bp-do_import")
    expect(page.locator("#bp-import_copy")).to_be_visible(timeout=TIMEOUT)
    assert _sessions() == before                                   # nothing is written before the answer
    _say(page, page.locator("#bp-import_copy"), "The original file is not changed")
    (session,) = _sessions() - before
    copy = session / "recipe" / "imported" / "t1.yaml"
    assert copy.read_bytes() == (tmp_path / "shared" / "t1.yaml").read_bytes()
    assert str(tmp_path) not in (session / "recipe" / "messy.yaml").read_text()
    assert _recipe(session)["data_schemas"]["T"]["tier1"]["steps"] == CLEAN["t1"]
    assert recipe.read_bytes() == original


def _export(page: Page, target: Path, with_data: bool) -> zipfile.ZipFile:
    page.click("#bp-export_session_open")
    expect(page.locator("#bp-export_with_data")).to_be_visible(timeout=TIMEOUT)
    _wait(page)
    page.set_checked("#bp-export_with_data", with_data)
    page.fill("#bp-export_session_target", str(target))
    _say(page, page.locator("#bp-export_session_do"), "Session exported to")
    page.click("#bp-export_close")
    _wait(page)
    (zipped,) = target.glob("*.zip")
    return zipfile.ZipFile(zipped)


def test_the_session_zip_holds_the_copies_of_the_data_only_when_asked(page_: Page, tmp_path):
    page = page_
    session = _import(page, write_source(tmp_path / "src", CLEAN))
    copies = {p.relative_to(session).as_posix(): p.read_bytes() for p in (session / "recipe" / "data").glob("*")}
    assert copies
    with _export(page, tmp_path / "with", True) as archive:
        assert {n: archive.read(n) for n in archive.namelist() if n.startswith("recipe/data/")} == copies
    with _export(page, tmp_path / "without", False) as archive:
        assert not [n for n in archive.namelist() if n.startswith("recipe/data/")] and "recipe/messy.yaml" in archive.namelist()


def test_delete_removes_that_session_and_no_other(page_: Page, tmp_path):
    page = page_
    first = _import(page, write_source(tmp_path / "a", CLEAN))
    second = _import(page, write_source(tmp_path / "b", CLEAN))
    others = _sessions() - {first}
    page.click("#bp-sessions")
    ask = page.locator(f"""button.spv-bp-btn[onclick*='delete_ask'][onclick*='{first.name}']""")
    ask.click(timeout=TIMEOUT)
    yes = page.locator(f"""button.spv-bp-danger[onclick*='delete_yes'][onclick*='{first.name}']""")
    expect(yes).to_be_visible(timeout=TIMEOUT)
    assert first.is_dir()                                          # the question alone deletes nothing
    _say(page, yes, "Session deleted")
    assert _sessions() == others and second.is_dir()
