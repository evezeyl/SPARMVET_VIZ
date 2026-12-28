"""The guide of a recipe travels like the example-data file (D-1634, D-1662): into the session beside the session's copy of the recipe, into the zips of the session, through an import and a
Restore, into a BLUEPRINT draft and out of it. It never stops a road: a recipe without a guide, or with one that cannot be read, travels all the same (D-1656).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_travels.py -q

# @deps
# provides: test:recipe_guide_travels
# consumes: app/modules/recipe_copy.py (guide_for, keep), app/modules/session_manager.py, app/blueprint/export_service.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/src/utils/recipe_guide.py
# consumed_by: CI
# doc: .claude/design/session_register.md
# @end_deps
"""
from __future__ import annotations

import io
import shutil
import zipfile
from datetime import date
from types import SimpleNamespace

import pytest

from app.blueprint import export_service
from app.blueprint.check_service import CheckService
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.modules.name_budget import name_problem
from app.modules.session_manager import SessionImportLimits, SessionManager, files_now
from app.tests.test_session_flat_copy import DEMO, RECIPES, ROOT, _sync, _template, _view
from blueprint_arch.draft_session import DraftStore
from utils.recipe_guide import guide_name, max_bytes
from utils.table_keys import clear_data_analysis_recipe_cache

BIG = SessionImportLimits(max_zip_bytes=10**8, max_unpacked_bytes=10**9, where="the test")
GUIDE = guide_name(DEMO)
OLD, NEW = b"Written for recipe version: 1.8\nthe first text\n", b"Written for recipe version: 9\nthe second text\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    guide = recipes / GUIDE
    guide.write_bytes(OLD)
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, guide=guide, manager=SessionManager(tmp_path / "user"))


def _shown(view):
    return rc.guide_for(view, DEMO, view.recipe_run(DEMO))


def _session(world):
    view = _view(world.recipes, world.manager)
    return view, _sync(view, world.manager)["session_id"]


def _reopened(world, manager=None, sid=None):
    """A view that reads the session again, as Restore does: the register, the copy of the recipe and what lies beside it."""
    manager = manager or world.manager
    view = _view(world.recipes, manager)
    view.set_recipe_run(DEMO, manager.run_of_session(manager.read_register(sid)))
    return view


def test_a_new_session_holds_the_guide_and_keeps_it_when_the_recipe_gets_another(world):
    view, sid = _session(world)
    assert _shown(view).guide.data == OLD and _shown(view).note == ""
    assert (world.manager.folder_of(sid) / GUIDE).read_bytes() == OLD
    record = sr.copy_record(world.manager.read_register(sid))["guide"]
    assert record["stored"] is True and record["name"] == GUIDE
    world.guide.write_bytes(NEW)
    shown = _shown(_reopened(world, sid=sid))
    assert shown.guide.data == OLD and shown.note == ""


def test_the_guide_goes_through_the_zip_of_the_session_and_its_import(world):
    _, sid = _session(world)
    data = world.manager.export_session_zip(sid)
    assert zipfile.ZipFile(io.BytesIO(data)).read(f"{sid}/{GUIDE}") == OLD
    other = SessionManager(world.tmp / "other")
    assert other.import_session_zip(data, limits=BIG) == sid
    world.guide.unlink()
    shown = _shown(_reopened(world, other, sid))
    assert shown.guide.data == OLD and shown.note == ""


def test_a_session_without_a_guide_shows_the_one_the_recipe_has_now_and_says_so(world):
    world.guide.unlink()
    view, sid = _session(world)
    assert _shown(view).guide is None and _shown(view).note == ""
    assert not (world.manager.folder_of(sid) / GUIDE).exists()
    world.guide.write_bytes(NEW)
    shown = _shown(_reopened(world, sid=sid))
    assert shown.guide.data == NEW and shown.note == rc.CURRENT_GUIDE_NOTE
    assert not (world.manager.folder_of(sid) / GUIDE).exists(), "showing it writes nothing"


def test_a_guide_changed_or_removed_in_the_folder_of_the_session_is_told(world):
    _, sid = _session(world)
    kept = world.manager.folder_of(sid) / GUIDE
    kept.write_bytes(NEW)
    shown = _shown(_reopened(world, sid=sid))
    assert shown.guide.data == NEW and shown.note == rc.CHANGED_GUIDE_NOTE
    kept.unlink()
    shown = _shown(_reopened(world, sid=sid))
    assert shown.guide.data == OLD and rc.LOST_GUIDE_NOTE in shown.note and rc.CURRENT_GUIDE_NOTE in shown.note
    world.guide.unlink()
    shown = _shown(_reopened(world, sid=sid))
    assert shown.guide is None and shown.note == rc.LOST_GUIDE_NOTE


def test_a_guide_that_cannot_be_kept_stops_no_session(world, monkeypatch):
    world.guide.write_bytes(b"x" * (max_bytes() + 1))
    _, sid = _session(world)
    record = sr.copy_record(world.manager.read_register(sid))["guide"]
    assert record["stored"] is False and "longer than" in record["reason"]
    real = rc.session_data.write_once
    monkeypatch.setattr(rc.session_data, "write_once", lambda target, write: (_ for _ in ()).throw(OSError(28, "No space left on device")) if target.name == GUIDE else real(target, write))
    copy = rc.FlatCopy(recipe_id=DEMO, text="id: x\n", guide=rc.Guide(GUIDE, OLD, OLD.decode()))
    record = rc.keep(world.tmp / "s_full", copy, "2026-12-20T10:00:00")
    assert record["stored"] is True and record["guide"]["stored"] is False and "No space left" in record["guide"]["reason"]


def test_a_session_path_of_the_register_is_never_used_for_the_guide(world):
    """The register of an imported zip is text from somebody else: the guide is read at its fixed name only."""
    _, sid = _session(world)
    folder = world.manager.folder_of(sid)
    secret = world.tmp / "secret.md"
    secret.write_text("secret")
    record = {**sr.copy_record(world.manager.read_register(sid)), "guide": {"name": str(secret), "stored": True, "sha256": "0" * 64, "reason": ""}}
    assert rc.run_on_session(folder, rc.read_kept(folder, record), record, sid).guide.data == OLD
    (folder / GUIDE).unlink()
    (folder / GUIDE).symlink_to(secret)
    guide = rc.run_on_session(folder, rc.read_kept(folder, record), record, sid).guide
    assert guide.text == "" and "outside the folder" in guide.problem


def test_the_template_remembered_follows_its_guide(world):
    assert rc.import_template(world.template).guide.data == OLD
    world.guide.write_bytes(NEW)
    assert rc.import_template(world.template).guide.data == NEW
    world.guide.unlink()
    assert rc.import_template(world.template).guide is None


# -- BLUEPRINT -------------------------------------------------------------------------------------------------------------

def _store(world):
    return DraftStore(world.tmp / "blueprint", data_folders=(world.tmp, ROOT))


def _export(world, recipe):
    check = CheckService(name_check=name_problem, data_folders=(world.tmp, ROOT))
    result = export_service.export_for_home(recipe, world.tmp / "exports", date(2026, 12, 20), check=check)
    assert isinstance(result, export_service.Exported), result
    return result


def test_blueprint_takes_the_guide_in_and_out_and_works_without_one(world):
    made = _store(world).import_recipe(world.template)
    folder = made.session.recipe_folder
    assert (folder / GUIDE).read_bytes() == OLD and not any("guide" in note for note in made.notes)
    exported = _export(world, folder / f"{DEMO}.yaml")
    assert (exported.folder / GUIDE).read_bytes() == OLD
    (folder / GUIDE).unlink()
    shutil.rmtree(exported.folder)
    exported = _export(world, folder / f"{DEMO}.yaml")
    assert not (exported.folder / GUIDE).exists() and not any("guide" in warning for warning in exported.warnings)


def test_blueprint_says_when_a_guide_cannot_be_copied(world):
    world.guide.write_bytes(b"\xff\xfe\x00")
    made = _store(world).import_recipe(world.template)
    assert any("guide" in note and "not copied" in note for note in made.notes)
    assert not (made.session.recipe_folder / GUIDE).exists()
    (made.session.recipe_folder / GUIDE).write_bytes(b"")
    exported = _export(world, made.session.recipe_folder / f"{DEMO}.yaml")
    assert any("guide" in warning and "empty" in warning for warning in exported.warnings) and not (exported.folder / GUIDE).exists()


def test_the_guidance_of_a_gallery_example_becomes_the_guide_of_the_draft(world):
    example = ROOT / "assets" / "gallery_data" / "bar_simple"
    made = _store(world).import_recipe(example / "data_analysis_recipe.yaml")
    assert (made.session.recipe_folder / guide_name("data_analysis_recipe")).read_bytes() == (example / "example_meta.md").read_bytes()


# -- a register comes from a zip of somebody else: a record that is not what this app writes is told, never raised (RECIPE-GUIDE-FIXES M2) ---------------------------------------------------------
WRONG_RECORDS = {"a text": "a guide", "a list": ["a"], "a number": 7, "stored as text": {"name": GUIDE, "stored": "yes", "sha256": "x", "reason": ""},
                 "no sha256": {"name": GUIDE, "stored": True}, "sha256 a number": {"name": GUIDE, "stored": True, "sha256": 5, "reason": ""}, "reason a list": {"name": GUIDE, "stored": False, "sha256": "x", "reason": ["a"]}}


def _run_with_record(world, sid, guide_value, whole=None):
    """The run of the session as `run_of_session` makes it, from a register whose `guide` record is `guide_value` (or whose whole `recipe_copy` record is `whole`)."""
    register = world.manager.read_register(sid)
    record = sr.copy_record(register)
    record["guide"] = guide_value
    folder = world.manager.folder_of(sid)
    run = rc.run_on_session(folder, rc.read_kept(folder, sr.copy_record(register)), record, sid)
    if whole is not None:
        import dataclasses
        run = dataclasses.replace(run, record=whole)
    return run


@pytest.mark.parametrize("name", sorted(WRONG_RECORDS))
def test_a_register_with_a_wrong_guide_record_is_told_and_raises_nothing(world, name):
    view, sid = _session(world)
    run = _run_with_record(world, sid, WRONG_RECORDS[name])
    shown = rc.guide_for(view, DEMO, run)
    assert rc.UNREADABLE_RECORD_NOTE in shown.note
    assert shown.guide is not None and shown.guide.data == OLD, "the guide in the session's folder is still shown"
    from app.modules import recipe_guide_view as gv
    page = gv.guide_view(view, DEMO, run, rc.FlatCopy(DEMO, run.text).raw)
    assert rc.UNREADABLE_RECORD_NOTE in page.notices


def test_a_run_whose_whole_record_is_not_a_mapping_is_told_too_and_raises_nothing(world):
    view, sid = _session(world)
    for whole in ("text", ["a"], 3):
        run = _run_with_record(world, sid, None, whole=whole)
        assert rc.guide_for(view, DEMO, run).guide is not None, whole


def test_a_session_whose_guide_was_too_long_says_it_was_not_copied_and_why(world):
    world.guide.write_bytes(b"x" * (max_bytes() + 1))
    _, sid = _session(world)
    world.guide.write_bytes(NEW)
    shown = rc.guide_for(_reopened(world, sid=sid), DEMO, _reopened(world, sid=sid).recipe_run(DEMO))
    assert "was not copied into this session" in shown.note and "longer than" in shown.note
    assert rc.CURRENT_GUIDE_NOTE not in shown.note, "it is not true that the session 'holds no guide of its own' as if there had been none"
    assert shown.guide.data == NEW
