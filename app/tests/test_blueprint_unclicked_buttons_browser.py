"""BLUEPRINT, in a browser (qa app features): the buttons that no browser test had clicked (BUTTONS-NO-BROWSER-CLICK).

Each test clicks one button and asserts what the user sees and what is written, or not written, afterwards. The app is `blueprint_helper_app.py`: the BLUEPRINT screen with the Claude helper tab, a fake
Claude and a fake keyring (no call to any service, the keyring of the account is never read).

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_blueprint_unclicked_buttons_browser.py -q

# @deps
# consumes: app/tests/blueprint_helper_app.py, app/blueprint/screen.py, app/blueprint/used_panel.py, app/blueprint/helper_tab.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import json
import os
import re
import shutil
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect
from shiny.run._run import shiny_app_gen

from app.blueprint import used_lists, words
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.tests.conftest import own_run_folder
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import SetValue

REPO = Path(__file__).resolve().parents[2]
DEMO = REPO / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
FOLDER = own_run_folder("blueprint_unclicked")
BLUEPRINT_FOLDER = None      # set below for the app's process; conftest restores the variable at the end of the module
T2 = "one_row_per_sample"
T3 = "predicted_mdr_per_country"
KEY = "not-a-real-key"


def _wait(page: Page) -> None:
    page.wait_for_function("() => !document.documentElement.classList.contains('shiny-busy')", timeout=60000)
    page.wait_for_timeout(300)


@pytest.fixture(scope="module")
def app_url():
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    os.environ.update({"SPARMVET_TEST_BLUEPRINT_FOLDER": str(FOLDER), "SPARMVET_TEST_HELPER_MODE": "both", "SPARMVET_TEST_HELPER_LOG": str(FOLDER / "requests.jsonl")})
    generator = shiny_app_gen(Path(__file__).parent / "blueprint_helper_app.py", timeout_secs=90)
    proc = next(generator)
    yield proc.url
    generator.close()


@pytest.fixture
def page(browser, app_url):
    """A fresh page on an app whose session folder is empty."""
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    page = browser.new_page(viewport={"width": 1600, "height": 1000})
    page.goto(app_url)
    page.wait_for_selector("#bp-import_path", timeout=60000)
    _wait(page)
    yield page
    page.close()


def _files(root: Path) -> dict:
    """Every file of the sessions folder but the previews (`preview/`: tables built to be shown, drawn again when a place is opened)."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file() and "preview" not in p.relative_to(root).parts}


def _open_the_session(page: Page) -> None:
    page.reload()
    page.locator("[onclick*='bp-open_session']").first.click(timeout=60000)
    expect(page.locator(".spv-bp-tree")).to_contain_text("metadata_schema", timeout=60000)
    _wait(page)


def _demo_session(page: Page):
    session = DraftStore(FOLDER).import_recipe(DEMO, name="clicks").session
    _open_the_session(page)
    return session


def _select_place(page: Page, tier: str, ident: str) -> None:
    page.locator(f"button.spv-bp-node[onclick*='tier:named_{tier}:{ident}:tier{tier[-1]}']").click()
    _wait(page)
    expect(page.locator("#bp-place_rename_open")).to_be_visible(timeout=30000)


# -- import_cancel ------------------------------------------------------------------------------------------------------------------------------------------

def test_cancel_of_an_import_that_would_copy_outside_files_writes_nothing(page: Page, tmp_path):
    (tmp_path / "shared").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "shared" / "info.yaml").write_text("description: Ola Nordmann's test recipe\n", encoding="utf-8")
    recipe = tmp_path / "src" / "outside.yaml"
    recipe.write_text("id: outside\nrecipe_format: 1\ninfo: !include ../shared/info.yaml\n", encoding="utf-8")
    before = _files(FOLDER)

    page.fill("#bp-import_path", str(recipe))
    page.click("#bp-do_import")
    expect(page.locator("#bp-import_cancel")).to_be_visible(timeout=30000)
    expect(page.locator("#bp-outside_prompt")).to_contain_text("files outside its own folder")
    page.click("#bp-import_cancel")

    expect(page.locator("#bp-message_text")).to_contain_text("Import cancelled. Nothing was written.", timeout=30000)
    expect(page.locator("#bp-import_cancel")).to_have_count(0)
    expect(page.locator("#bp-sessions_list")).to_contain_text("No session yet.")
    assert DraftStore(FOLDER).list() == []
    assert _files(FOLDER) == before


# -- new_recipe (the button of the bar of an open session) -----------------------------------------------------------------------------------------------------

def test_new_recipe_from_the_bar_opens_an_empty_first_step_and_leaves_the_open_session_as_it_was(page: Page):
    session = _demo_session(page)
    before = _files(FOLDER)
    page.click("#bp-new_recipe")
    expect(page.locator("#bp-new_id")).to_be_visible(timeout=30000)
    expect(page.locator("#bp-new_id")).to_have_value("")
    expect(page.locator("#bp-data_files")).to_have_count(1)
    expect(page.locator("#bp-message_text")).to_contain_text("New recipe. Give it a short id")
    expect(page.locator("#bp-create_session")).to_have_count(0)      # no file is given: nothing can be created
    assert [e.id for e in DraftStore(FOLDER).list()] == [session.id]
    assert _files(FOLDER) == before


# -- guide_checked_do ------------------------------------------------------------------------------------------------------------------------------------------

def _guide_changed(session) -> bool:
    model = ScreenModel(DraftStore(FOLDER).open(session.id), BlueprintSettings(FOLDER, edit_text_enabled=False))
    return used_lists.old_texts(model).guide_changed


def test_i_checked_it_takes_the_warning_about_the_guide_away_and_keeps_that_on_disk(page: Page):
    session = DraftStore(FOLDER).import_recipe(DEMO, name="limit").session
    steps = session.recipe()[0]["data_schemas"]["ResFinder"]["tier1"]["steps"]
    index, step = next((i, s) for i, s in enumerate(steps) if "> 90" in str(s.get("named_exprs")))
    name, formula = next(iter(step["named_exprs"].items()))
    session.apply(SetValue(("data_schemas", "ResFinder", "tier1", "steps", index, "named_exprs", name), formula.replace("> 90", "> 95")))
    assert _guide_changed(session)
    recipe_before = session.recipe()[0]
    _open_the_session(page)
    warning = page.get_by_text(words.GUIDE_CHANGED)
    expect(warning).to_be_visible(timeout=60000)

    page.click("#bp-guide_checked_do")

    expect(warning).to_have_count(0, timeout=30000)
    expect(page.locator("#bp-guide_checked_do")).to_have_count(0)
    assert not _guide_changed(session)
    assert DraftStore(FOLDER).open(session.id).recipe()[0] == recipe_before      # the answer changes no recipe
    _open_the_session(page)      # kept: a page loaded again does not ask again
    expect(page.locator("#bp-old_texts_list")).to_be_visible(timeout=60000)
    expect(warning).to_have_count(0)


# -- place_rename_open, place_delete_open (the buttons of the box of a named place) ------------------------------------------------------------------------------

def test_rename_this_place_opens_the_form_with_the_id_and_cancel_changes_nothing(page: Page):
    _demo_session(page)
    before = _files(FOLDER)
    _select_place(page, "t2", T2)
    page.click("#bp-place_rename_open")
    expect(page.locator("#bp-place_new_id")).to_have_value(T2, timeout=30000)
    expect(page.locator("#bp-place_rename_do")).to_be_visible()
    expect(page.locator("#bp-place_delete_text")).to_have_count(0)
    page.click("#bp-place_op_cancel")
    expect(page.locator("#bp-place_new_id")).to_have_count(0, timeout=30000)
    expect(page.locator("#bp-message_text")).to_contain_text("Cancelled. Nothing was changed.")
    assert _files(FOLDER) == before


def test_delete_this_place_asks_first_and_names_the_reader_and_deletes_nothing(page: Page):
    _demo_session(page)
    before = _files(FOLDER)
    _select_place(page, "t3", T3)
    page.click("#bp-place_delete_open")
    expect(page.locator("#bp-place_delete_text")).to_contain_text("plot predicted_mdr_by_country", timeout=30000)
    expect(page.locator("#bp-place_new_id")).to_have_count(0)
    assert _files(FOLDER) == before
    page.click("#bp-place_op_cancel")
    expect(page.locator("#bp-place_delete_text")).to_have_count(0, timeout=30000)
    assert _files(FOLDER) == before


# -- helper_key_forget -------------------------------------------------------------------------------------------------------------------------------------------

def _remembered() -> list:
    file = FOLDER / "keyring.json"
    return list(json.loads(file.read_text(encoding="utf-8")).values()) if file.exists() else []


def test_forget_the_remembered_key_removes_it_from_the_keyring_and_from_the_session(page: Page):
    _demo_session(page)
    page.click("a[data-value='Claude']")
    page.locator("#bp-helper_on").check()
    page.select_option("#bp-helper_backend", "claude_api")
    state = page.locator("#bp-helper_key_state")
    expect(state).to_contain_text("No API key yet", timeout=30000)

    page.click("#bp-helper_key_forget")      # nothing is remembered: it says so without an error
    expect(page.locator(".spv-bp-helper")).to_contain_text("The remembered key is removed from this computer.", timeout=30000)
    expect(page.locator(".spv-bp-helper")).not_to_contain_text("did not remove")
    _wait(page)

    page.fill("#bp-helper_key", KEY)
    page.click("#bp-helper_key_use")
    expect(state).to_contain_text("typed in this session", timeout=30000)
    _wait(page)
    page.click("#bp-helper_key_remember")
    expect(page.locator(".spv-bp-helper")).to_contain_text("The key is remembered on this computer.", timeout=30000)
    assert _remembered() == [KEY]
    _wait(page)

    page.click("#bp-helper_key_forget")

    expect(state).to_contain_text("No API key yet", timeout=30000)      # neither the remembered key nor the typed one is used any more
    assert _remembered() == []
    assert not (FOLDER / "requests.jsonl").exists()      # nothing was sent to the (fake) Claude
