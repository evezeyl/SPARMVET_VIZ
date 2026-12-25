"""The recipe to read (items 638, 639): which text is shown, what is said about it, that it is shown as text only, and the places that use the one element for a recipe's text.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_text_page.py -q

# @deps
# provides: test:recipe_text_page
# consumes: app/modules/recipe_guide_view.py (recipe_shown, without_machine_paths), app/handlers/recipe_guide_handlers.py (recipe_page_ui, guide_page_ui), app/shared/recipe_text_view.py, app/blueprint/screen.py, app/handlers/gallery_handlers.py, app/tests/test_session_flat_copy.py
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md (the recipe and its guide)
# @end_deps
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.handlers.recipe_guide_handlers import guide_page_ui, recipe_page_ui
from app.modules import recipe_guide_view as gv
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.modules.session_manager import SessionManager
from app.shared.recipe_text_view import recipe_text_ui
from app.tests.test_session_flat_copy import DEMO, ROOT, _sync, _template, _view
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=_template(recipes), manager=SessionManager(tmp_path / "user"))


def test_the_text_is_the_recipe_with_its_included_files_in_place_and_holds_no_path(world):
    shown = gv.recipe_shown(_view(world.recipes, world.manager), DEMO)
    assert f"id: {DEMO}" in shown.text and "!include" not in shown.text
    assert str(world.tmp) not in shown.text and str(ROOT) not in shown.text
    assert shown.notices == (gv.READ_TEXT_NOTE, gv.FLAT_TEXT_NOTE)


def test_a_session_shows_its_own_copy_not_a_newer_file_beside_it(world):
    first = _view(world.recipes, world.manager)
    _sync(first, world.manager)
    before = gv.recipe_shown(first, DEMO)
    world.template.write_text(world.template.read_text(encoding="utf-8") + "\nadded_after_the_session: true\n", encoding="utf-8")
    clear_data_analysis_recipe_cache()
    assert "added_after_the_session" not in gv.recipe_shown(first, DEMO).text
    assert gv.recipe_shown(first, DEMO).text == before.text == first.recipe_run(DEMO).text


def test_a_restored_copy_says_that_it_is_the_session_s_own(world):
    first = _view(world.recipes, world.manager)
    register = _sync(first, world.manager)
    again = _view(world.recipes, world.manager)      # the same data and template: the session is found and its copy runs
    shown = gv.recipe_shown(again, DEMO)
    assert again.recipe_run(DEMO).held and register
    assert shown.notices[0] == gv.HELD_TEXT_NOTE.format(day=again.recipe_run(DEMO).taken_at[:10])


@pytest.mark.parametrize("error", RECIPE_CANNOT_OPEN)
def test_a_recipe_that_cannot_be_opened_gives_one_sentence_and_no_text(world, monkeypatch, error):
    view = _view(world.recipes, world.manager)
    monkeypatch.setattr(view, "recipe_run", lambda recipe_id: (_ for _ in ()).throw(error([] if error.__name__ == "RecipeGraphError" else "gone")))
    shown = gv.recipe_shown(view, DEMO)
    assert shown.text == "" and shown.notices == (gv.RECIPE_TEXT_NOT_OPEN,)


def test_a_folder_of_this_computer_written_in_a_text_is_not_shown():
    text = "why: see /home/someone/notes.txt and /home/someone/work/x\n"
    assert gv.without_machine_paths(text, ("/home/someone", "/home/someone/work")) == f"why: see {gv.HIDDEN_FOLDER}/notes.txt and {gv.HIDDEN_FOLDER}/x\n"
    assert gv.without_machine_paths("/app/file", ("/app", "/")) == "/app/file", "a folder one step below the top says nothing private"


def test_the_hidden_folder_is_told(world, monkeypatch):
    monkeypatch.setattr(gv, "without_machine_paths", lambda text: text + "x")
    assert gv.recipe_shown(_view(world.recipes, world.manager), DEMO).notices[-1] == gv.HIDDEN_NOTE


def test_text_of_a_recipe_is_shown_as_text_never_run_or_drawn_as_a_page():
    hostile = "id: <script>window.ran = 1</script>\nwhy: '# heading [x](javascript:1) <img src=x onerror=1>'\n"
    for html in (str(recipe_text_ui(hostile)), str(recipe_page_ui(gv.RecipeShown("r", hostile), audit=False))):
        assert "<script>" not in html and "<img" not in html and "&lt;script&gt;" in html and "href=" not in html
    assert 'tabindex="0"' in str(recipe_text_ui("a")), "the box can be scrolled with the keyboard"


def test_in_audit_mode_the_page_says_that_the_audit_steps_are_not_in_it():
    shown = gv.RecipeShown("r", "id: r\n", (gv.READ_TEXT_NOTE,))
    assert gv.AUDIT_TEXT_NOTE in str(recipe_page_ui(shown, audit=True))
    assert gv.AUDIT_TEXT_NOTE not in str(recipe_page_ui(shown, audit=False))
    assert "audit_steps.yaml" in gv.AUDIT_TEXT_NOTE
    assert "Choose a recipe first" in str(recipe_page_ui(None, audit=False))


def test_the_guide_page_of_a_recipe_without_a_guide_says_why_a_guide_matters():
    assert gv.WHY_A_GUIDE in str(guide_page_ui(gv.GuideView("r", "r_guide.md", missing=True)))
    assert gv.WHY_A_GUIDE not in str(guide_page_ui(gv.GuideView("r", "r_guide.md", text="words")))


def test_one_element_for_the_text_of_a_recipe():
    for path in ("app/handlers/recipe_guide_handlers.py", "app/blueprint/screen.py", "app/handlers/gallery_handlers.py"):
        assert "recipe_text_ui(" in (ROOT / path).read_text(encoding="utf-8"), path
    screen = (ROOT / "app/blueprint/screen.py").read_text(encoding="utf-8")
    assert 'input_action_button("show_recipe", "?Recipe"' in screen and 'update_navs("centre_tab", selected="Recipe text")' in screen
    assert "?Recipe guide" not in screen.replace('brings "?Recipe guide" here', ""), "no button that does nothing: a draft's guide has no view yet (item 634)"
