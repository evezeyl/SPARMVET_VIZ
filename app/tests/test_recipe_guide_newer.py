"""A recipe whose guide was changed after a session was made (item 636): the session keeps its own copy, the app says that the recipe has another guide and lets the user read it.

What the design expects (each point is a test below):
- the CONTENT is compared: the same bytes written again say nothing; other bytes say so; a recipe that has no guide now says nothing;
- the page shows the session's own guide, a note and the other text to read; the line under "?Recipe guide" says it too; looking writes nothing, and the export keeps the session's own guide;
- "newer" for a session made here; "different" for one that came in from a zip, where the app cannot know which is newer;
- the other guide says for which recipe version it was written when that is another one than the session runs;
- a session without a guide of its own already shows the recipe's guide of now: the line says it, and the page does not show the same text twice;
- when the recipe changed too, the notice of the changed template says it in one line, and the line under the button stays quiet while that notice stands.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_newer.py -q
"""
from __future__ import annotations

from dataclasses import replace

from app.modules import recipe_copy as rc
from app.modules import recipe_guide_view as gv
from app.modules import session_register as sr
from app.modules import template_notice as tn
from app.modules.session_manager import SessionManager
from app.tests.test_recipe_guide_travels import BIG, GUIDE, NEW, OLD, _fresh_cache, _reopened, _session, world  # noqa: F401 - fixtures
from app.tests.test_template_notice import DEMO, _edit_template, _passes, _sync as _data_sync, _tree, _view as _data_view
from utils.table_keys import clear_data_analysis_recipe_cache


def test_the_same_guide_written_again_says_nothing_and_another_one_is_told(world):
    _, sid = _session(world)
    world.guide.write_bytes(OLD)
    view = _reopened(world, sid=sid)
    page = gv.page_view(view, DEMO, world.manager)
    assert page.newer is None and page.newer_word == "" and "guide. Press" not in gv.status_line(page)
    world.guide.write_bytes(NEW)
    page = gv.page_view(view, DEMO, world.manager)
    assert page.newer_word == "newer" and page.text == OLD.decode(), "the session's own guide stays on the page"
    assert page.newer.text == NEW.decode() and "newer guide" in page.newer.note and "export holds its own guide" in page.newer.note
    assert gv.status_line(page) == "The recipe has a newer guide. Press ?Recipe guide to read it. There are 3 notes about this guide."
    world.guide.unlink()
    page = gv.page_view(view, DEMO, world.manager)
    assert page.newer is None and page.newer_word == ""


def test_looking_writes_nothing_and_the_export_keeps_the_guide_of_the_session(world):
    _, sid = _session(world)
    world.guide.write_bytes(NEW)
    view = _reopened(world, sid=sid)
    before = _tree(world.manager.folder_of(sid))
    gv.page_view(view, DEMO, world.manager)
    assert _tree(world.manager.folder_of(sid)) == before
    exported = gv.guide_view(view, DEMO, view.recipe_run(DEMO), {})
    assert exported.text == OLD.decode() and exported.newer is None, "the export reads `guide_view`, which never holds another guide"


def test_a_session_from_a_zip_is_told_that_the_guide_is_different(world):
    _, sid = _session(world)
    other = SessionManager(world.tmp / "other")
    other.import_session_zip(world.manager.export_session_zip(sid), limits=BIG)
    world.guide.write_bytes(NEW)
    page = gv.page_view(_reopened(world, other, sid), DEMO, other)
    assert page.newer_word == "different" and "different guide" in page.newer.note


def test_the_other_guide_names_the_recipe_version_it_was_written_for(world):
    _, sid = _session(world)
    world.guide.write_bytes(NEW)
    page = gv.page_view(_reopened(world, sid=sid), DEMO, world.manager)
    assert page.newer.version_line.startswith("Written for recipe version 9. This session runs ")


def test_a_session_without_a_guide_is_told_on_the_line_and_shows_the_text_once(world):
    world.guide.unlink()
    _, sid = _session(world)
    world.guide.write_bytes(NEW)
    page = gv.page_view(_reopened(world, sid=sid), DEMO, world.manager)
    assert page.text == NEW.decode() and page.newer is None and page.newer_word == "newer"
    assert "newer guide" in gv.status_line(page)


def test_a_guide_that_differs_only_in_its_line_ends_is_the_same_guide(world):
    """A recipe folder copied to Windows and back changes nothing a reader sees. MUTATION: the byte comparison -> fails."""
    _, sid = _session(world)
    world.guide.write_bytes(OLD.replace(b"\n", b"\r\n"))
    assert world.guide.read_bytes() != OLD
    page = gv.page_view(_reopened(world, sid=sid), DEMO, world.manager)
    assert page.newer is None and page.newer_word == ""


def test_the_newer_guide_line_does_not_hide_the_other_lines(world):
    """MUTATION: return as soon as the newer line is written -> fails."""
    _, sid = _session(world)
    world.guide.write_bytes(NEW)
    page = gv.page_view(_reopened(world, sid=sid), DEMO, world.manager)
    with_note = replace(page, notices=("one note",))
    assert gv.status_line(with_note) == "The recipe has a newer guide. Press ?Recipe guide to read it. There is 1 note about this guide."
    assert gv.status_line(with_note, tell_newer=False) == "There is 1 note about this guide."


def test_one_notice_when_the_recipe_and_the_guide_both_changed(world):
    view = _data_view(world.recipes, world.manager)
    sid = _data_sync(view, world.manager)["session_id"]
    run = view.recipe_run(DEMO)
    register = world.manager.read_register(sid)
    _edit_template(world.template)
    notice = tn.check(run, world.template, register, _passes)
    assert not notice.other_guide and not any("guide" in line for line in tn.notice_lines(notice, sessions_offered=True))
    world.guide.write_bytes(NEW)
    clear_data_analysis_recipe_cache()
    notice = tn.check(run, world.template, register, _passes)
    assert notice.other_guide
    assert [line for line in tn.notice_lines(notice, sessions_offered=True) if "guide" in line] == ["The recipe's guide has changed too; '?Recipe guide' shows it."]
    page = gv.page_view(view, DEMO, world.manager)
    assert "guide. Press" not in gv.status_line(page, tell_newer=tn.pending(world.manager, view, DEMO, _passes) is None)
    assert page.newer is not None and sr.copy_record(register)["guide"]["sha256"] != rc.newer_guide(run, world.template).sha256
