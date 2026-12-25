"""The page of the guide in HOME, without a browser: which notices it tells (D-1656, D-1657, D-1661, D-1662), that the places and steps are always there (D-1637), and that nothing a guide holds runs on the
page (the text is somebody else's).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_view.py -q

# @deps
# provides: test:recipe_guide_view
# consumes: app/modules/recipe_guide_view.py, app/handlers/recipe_guide_handlers.py (guide_page_ui, guide_button_ui), app/tests/test_session_flat_copy.py (the world of a template and its sessions)
# consumed_by: CI
# doc: .claude/design/spaces/HOME.md
# @end_deps
"""
from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.handlers.recipe_guide_handlers import BUTTON_ID, TEXT_BUTTON_ID, guide_page_ui, recipe_line_ui
from app.modules import recipe_copy as rc
from app.modules import recipe_guide_view as gv
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager
from app.tests.test_session_flat_copy import DEMO, ROOT, _template, _view
from utils.recipe_guide import FIRST_SENTENCE, guide_name
from utils.recipe_graph import RecipeGraphError
from utils.table_keys import clear_data_analysis_recipe_cache

# the version the demo recipe holds now: a guide of "its own" version is read from the recipe, so a change of the version does not break this test
DEMO_VERSION = re.search(r"^  version: '([^']+)'", (ROOT / "testing" / "recipes" / f"{DEMO}.yaml").read_text(encoding="utf-8"), re.MULTILINE).group(1)

HOSTILE = f"""Written for recipe version: {DEMO_VERSION} <script>window.ran = 1</script>

<script>window.ran = 1</script>
<img src=x onerror="window.ran = 1">
<iframe src="https://example.org"></iframe>
<a href="javascript:window.ran=1">raw</a>

[a link](javascript:window.ran=1) [data](data:text/html,x) [file](file:///etc/passwd)

![a picture](https://example.org/p.png) ![local](../../secret.png) ![inline](data:image/png;base64,AAAA)
"""


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, guide=recipes / guide_name(DEMO), manager=SessionManager(tmp_path / "user"))


def _page(world, text=None):
    if text is not None:
        world.guide.write_text(text, encoding="utf-8")
    return gv.page_view(_view(world.recipes, world.manager), DEMO)


def test_a_recipe_without_a_guide_says_so_and_still_shows_its_steps(world):
    view = _page(world)
    assert view.missing and view.notices == (gv.NO_GUIDE,) and gv.status_line(view) == "This recipe has no guide: its author wrote no overall explanation of it."
    html = str(guide_page_ui(view))
    assert gv.NO_GUIDE in html and re.search(r"<details[^>]* open", html), "nobody wrote a text, so the steps are open"
    assert "ResFinder (T1)" in html and "90" in html


def test_a_recipe_with_a_why_and_no_guide_does_not_say_that_nothing_explains_its_steps(world):
    """The author may give reasons at single places and steps without writing a guide: the words say only that the overall explanation is missing, and the reasons are on the page."""
    view = _page(world)
    reasons = [place.why for place in view.outline if place.why]
    assert view.missing and reasons, "the demo recipe holds `why` and has no guide here"
    html = str(guide_page_ui(view))
    assert f"Why: {reasons[0]}"[:40] in html
    said = gv.status_line(view) + " " + gv.WHY_A_GUIDE
    assert "nothing says why" not in said and "nothing in the author" not in said
    assert "no overall explanation" in gv.status_line(view) and "Reasons written at single steps are shown below" in gv.WHY_A_GUIDE


def test_a_guide_for_this_version_has_no_notice_and_stands_before_the_steps(world):
    view = _page(world, (ROOT / "testing" / "recipes" / guide_name(DEMO)).read_text(encoding="utf-8"))
    assert view.notices == () and gv.status_line(view) == "" and not view.missing
    html = str(guide_page_ui(view))
    assert html.index("The question this recipe answers") < html.index("read from the recipe") and "spv-guide-note" not in html
    assert not re.search(r"<details[^>]* open", html)


def test_another_version_and_a_missing_one_are_told(world):
    other = _page(world, f"Written for recipe version: 1.2\n\n{FIRST_SENTENCE}\n")
    assert f"version 1.2 of the recipe; the recipe is version {DEMO_VERSION}" in other.notices[0]
    none = _page(world, f"{FIRST_SENTENCE}\n")
    assert "does not name the version" in none.notices[0]
    assert any("wrote nothing under" in line for line in none.notices) and gv.status_line(none) == "There are 2 notes about this guide."


def test_nothing_in_a_hostile_guide_runs_or_loads(world):
    html = str(guide_page_ui(_page(world, HOSTILE)))
    page = html.split("<details", 1)[0]
    assert "<script" not in page and "<iframe" not in page and "<img" not in page
    assert not re.search(r"<[^>]*\bon\w+\s*=", page), "no tag holds an event attribute"
    assert not re.search(r"href\s*=\s*[\"']?\s*(javascript|data|file):", page, re.IGNORECASE)
    assert 'href="https://example.org/p.png"' in page and "&lt;script&gt;" in page, "a web picture is a link, and the HTML is shown as text"


def test_the_page_is_there_before_the_example_data_is_taken_and_opens_nothing(world):
    world.guide.write_text(f"Written for recipe version: {DEMO_VERSION}\n\n{FIRST_SENTENCE}\n", encoding="utf-8")
    view = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir(), example_base=ROOT)
    assert view.example_offer(DEMO)
    page = gv.page_view(view, DEMO)
    assert FIRST_SENTENCE in page.text and page.outline
    assert view._recipe_runs == {}, "reading the guide opens no run and no session"


def test_a_recipe_that_cannot_be_opened_says_where_the_reason_is(world, monkeypatch):
    view = _view(world.recipes, world.manager)
    monkeypatch.setattr(view, "recipe_run", lambda recipe_id: (_ for _ in ()).throw(rc.CopyError("gone")))
    assert gv.page_view(view, DEMO).notices == (gv.RECIPE_NOT_OPEN,)
    world.template.write_text("id: [", encoding="utf-8")
    clear_data_analysis_recipe_cache()
    offer = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir(), example_base=ROOT)
    assert gv.page_view(offer, DEMO).notices == (gv.RECIPE_NOT_OPEN,)


def test_a_template_that_cannot_be_read_raises_nothing_in_a_view_with_no_sessions_either(world):
    """The button opens the page from an effect: an error that leaves an effect ends the user's session."""
    world.template.write_text("id: [", encoding="utf-8")
    clear_data_analysis_recipe_cache()
    assert gv.page_view(DataOrchestrator(world.recipes), DEMO).notices == (gv.RECIPE_NOT_OPEN,)


@pytest.mark.parametrize("error", RECIPE_CANNOT_OPEN)
def test_every_way_a_recipe_cannot_be_opened_gives_the_sentence(world, monkeypatch, error):
    view = _view(world.recipes, world.manager)
    monkeypatch.setattr(view, "recipe_run", lambda recipe_id: (_ for _ in ()).throw(error([] if error is RecipeGraphError else "gone")))
    assert gv.page_view(view, DEMO).notices == (gv.RECIPE_NOT_OPEN,)


def test_the_line_has_both_buttons_and_stands_above_the_accordion_of_the_left_panel():
    html = str(recipe_line_ui())
    assert html.index(f'id="{TEXT_BUTTON_ID}"') < html.index(f'id="{BUTTON_ID}"'), "side by side: the recipe, then its guide"
    assert ">?Recipe</span>" in html and ">?Recipe guide</span>" in html
    source = (Path(ROOT) / "app" / "handlers" / "home_theater.py").read_text(encoding="utf-8")
    shell = source[source.index("def _build_left_sidebar("):]
    assert shell.index('ui.output_ui("recipe_line_ui") if workspace_key == "home"') < shell.index('id="nav_accordion"'), "visible also when Info is folded"


def test_no_recipe_chosen_asks_for_one():
    assert "Choose a recipe first" in str(guide_page_ui(None))


# -- links of a guide, and the JSON that carries a `why` into a page (RECIPE-GUIDE-FIXES, small a and b) -------------------------------------------------------------------------------------------
def _html_of(text):
    return str(guide_page_ui(gv.GuideView("r", "r_readme.md", text=text)))


def test_a_link_to_another_host_without_a_scheme_opens_in_a_new_tab_and_a_relative_link_is_only_its_text():
    html = _html_of("[net](//evil.example/x) [web](https://ok.example/y) [rel](other.md) [up](../x.md) [here](#heading) [mail](mailto:a@b.example) [js](javascript:alert(1))\n")
    assert re.search(r'<a href="//evil.example/x" target="_blank" rel="noopener noreferrer">net</a>', html)
    assert re.search(r'<a href="https://ok.example/y" target="_blank" rel="noopener noreferrer">web</a>', html)
    assert "<a" in html and 'href="#heading"' in html and 'href="mailto:a@b.example"' in html
    for gone in ('href="other.md"', 'href="../x.md"', 'href="javascript'):
        assert gone not in html, gone
    plain = re.sub(r"<[^>]+>", "", html)
    assert "rel up" in plain and ">rel</a>" not in html and ">up</a>" not in html, "the text of a relative link stays, with no link"


def test_the_json_of_the_map_and_of_the_lineage_list_cannot_open_a_comment_or_a_script_in_the_page():
    import json
    from app.blueprint.map_panel import _safe_json as map_json
    from app.handlers.lineage_handlers import _safe_json as lineage_json
    why = {"why": "<!--<script>alert(1)</script><!-- and </script> and <b>"}
    for make in (map_json, lineage_json):
        text = make(why)
        assert "<" not in text and "\\u003c" in text
        assert json.loads(text) == why, "the page reads back what the recipe wrote"
