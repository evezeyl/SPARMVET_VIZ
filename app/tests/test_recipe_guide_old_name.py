"""The guide is `<recipe id>_guide.md`; a file with the old name is told, never read; the size limit is a setting of the deployment (D-1763, D-1767, D-1768).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_old_name.py -q

# @deps
# consumes: libs/utils/src/utils/recipe_guide.py, app/modules/recipe_copy.py, app/modules/recipe_guide_view.py, app/modules/session_import.py, app/src/bootloader.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), config/deployment/templates/deployment_template.yaml
# @end_deps
"""
import ast
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.blueprint import guide_tab
from app.modules import recipe_copy as rc
from app.modules import recipe_guide_view as gv
from app.modules.session_import import imported_line
from app.modules.session_manager import SessionManager
from app.shared.guide_page import NO_GUIDE
from app.src.bootloader import Bootloader
from app.tests.test_bootloader_launch import _deployment, clean_launch_env  # noqa: F401  (the writer and the fixture of the launch tests)
from app.tests.test_session_flat_copy import DEMO, ROOT, _sync, _template, _view
from app.tests.test_recipe_guide_travels import BIG, _export, _store
from blueprint_arch.draft_session import DraftStore
from utils import recipe_guide as rg
from utils.table_keys import clear_data_analysis_recipe_cache

NEW_NAME, OLD_NAME = f"{DEMO}_guide.md", f"{DEMO}_readme.md"
TEXT = b"Written for recipe version: 1.8\nsecret words of the old file\n"


@pytest.fixture(autouse=True)
def _fresh():
    clear_data_analysis_recipe_cache()
    rg.set_max_kb(rg.DEFAULT_MAX_KB)
    yield
    rg.set_max_kb(rg.DEFAULT_MAX_KB)
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    for found in recipes.glob("*.md"):
        found.unlink()
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=SessionManager(tmp_path / "user"))


def test_the_names():
    assert rg.guide_name("x") == "x_guide.md" and rg.old_name_of("x") == "x_readme.md"
    line = rg.old_name_line("x")
    assert "x_readme.md" in line and "x_guide.md" in line and "\n" not in line


def test_a_file_with_the_old_name_is_told_and_not_read(tmp_path):
    recipe = tmp_path / "r.yaml"
    (tmp_path / "r_readme.md").write_bytes(TEXT)
    guide = rg.read_guide(rg.find_guide(recipe))
    assert (guide.problem, guide.text, guide.data, guide.unread) == (rg.old_name_line("r"), "", b"", True)


def test_the_new_name_and_the_notes_of_a_gallery_example_come_before_the_old_name(tmp_path):
    for name in ("r_readme.md", "r_guide.md"):
        (tmp_path / name).write_bytes(TEXT)
    assert rg.find_guide(tmp_path / "r.yaml").name == "r_guide.md"
    (tmp_path / f"{Path(rg.GALLERY_RECIPE).stem}_readme.md").write_bytes(TEXT)
    (tmp_path / rg.GALLERY_GUIDE).write_bytes(TEXT)
    assert rg.find_guide(tmp_path / rg.GALLERY_RECIPE).name == rg.GALLERY_GUIDE


def test_home_shows_the_one_line_for_a_template_with_the_old_name_and_a_new_session_records_it(world):
    (world.recipes / OLD_NAME).write_bytes(TEXT)
    view = _view(world.recipes, world.manager)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    assert not (folder / NEW_NAME).exists() and not (folder / OLD_NAME).exists()
    run = view.recipe_run(DEMO)
    page = gv.guide_view(view, DEMO, run, {})
    assert page.notices[0] == rg.old_name_line(DEMO) and NO_GUIDE not in page.notices and not page.text and not page.data
    assert [n for n in page.notices if "readme" in n] == [rg.old_name_line(DEMO)], "one line, not a second about copying"
    assert gv.readme_lines(page) == [f"  (no guide in this bundle: {' '.join(page.notices)})"]
    again = _view(world.recipes, world.manager)      # read again, as Restore does: the session holds no guide, the template still has the old name
    again.set_recipe_run(DEMO, world.manager.run_of_session(world.manager.read_register(register["session_id"])))
    shown = rc.guide_for(again, DEMO, again.recipe_run(DEMO))
    assert shown.guide.problem == rg.old_name_line(DEMO) and shown.note == "", "one line, and no note that this is the guide the recipe has now"


def test_a_session_made_before_holds_the_old_name_and_says_so_with_no_note_that_it_changed(world):
    (world.recipes / NEW_NAME).write_bytes(TEXT)
    view = _view(world.recipes, world.manager)
    sid = _sync(view, world.manager)["session_id"]
    folder = world.manager.folder_of(sid)
    (folder / NEW_NAME).rename(folder / OLD_NAME)      # as a session made before the rename holds it
    again = _view(world.recipes, world.manager)
    again.set_recipe_run(DEMO, world.manager.run_of_session(world.manager.read_register(sid)))
    run = again.recipe_run(DEMO)
    shown = rc.guide_for(again, DEMO, run)
    assert shown.guide.problem == rg.old_name_line(DEMO) and shown.note == ""
    assert not rc.guide_changed_in_session(run) and rc.newer_guide(run, world.template) is None


@pytest.mark.parametrize("name, told", [(OLD_NAME, True), (NEW_NAME, False)])
def test_the_report_of_an_import_says_that_the_zip_holds_a_guide_with_the_old_name(world, name, told):
    (world.recipes / NEW_NAME).write_bytes(TEXT)
    view = _view(world.recipes, world.manager)
    sid = _sync(view, world.manager)["session_id"]
    folder = world.manager.folder_of(sid)
    (folder / NEW_NAME).rename(folder / name)
    data = world.manager.export_session_zip(sid)
    other = SessionManager(world.tmp / "other")
    key = other.import_session_zip(data, limits=BIG)
    assert (rg.old_name_line(DEMO) in imported_line(other, key, sessions_offered=True)) is told


def test_blueprint_says_the_line_when_it_takes_a_recipe_in(tmp_path):
    source = tmp_path / "hers"
    source.mkdir()
    (source / "small.yaml").write_text("id: small\n", encoding="utf-8")
    (source / "small_readme.md").write_bytes(TEXT)
    done = DraftStore(tmp_path / "sessions").import_recipe(source / "small.yaml", name="t")
    assert f"The guide of the recipe was not copied: {rg.old_name_line('small')}" in done.notes
    assert not list(done.session.recipe_folder.glob("*.md"))


# -- both files there ------------------------------------------------------------------------------------------------------


def _note():
    return rg.old_name_not_read_line(DEMO)


def test_home_and_the_export_say_that_the_old_file_is_not_read_when_both_are_there(world):
    (world.recipes / NEW_NAME).write_bytes(TEXT)
    (world.recipes / OLD_NAME).write_bytes(b"edited by hand")
    view = _view(world.recipes, world.manager)
    sid = _sync(view, world.manager)["session_id"]
    page = gv.guide_view(view, DEMO, view.recipe_run(DEMO), {})
    assert page.text == TEXT.decode() and page.notices.count(_note()) == 1
    assert f"      {_note()}" in gv.readme_lines(page)
    again = _view(world.recipes, world.manager)      # the session holds its own guide only; the old file beside the template is still told
    again.set_recipe_run(DEMO, world.manager.run_of_session(world.manager.read_register(sid)))
    assert gv.guide_view(again, DEMO, again.recipe_run(DEMO), {}).notices.count(_note()) == 1
    (world.recipes / OLD_NAME).unlink()
    assert _note() not in gv.guide_view(again, DEMO, again.recipe_run(DEMO), {}).notices


def test_the_report_of_an_import_says_that_the_old_file_is_not_read_when_the_zip_holds_both(world):
    (world.recipes / NEW_NAME).write_bytes(TEXT)
    sid = _sync(_view(world.recipes, world.manager), world.manager)["session_id"]
    (world.manager.folder_of(sid) / OLD_NAME).write_bytes(b"old")
    other = SessionManager(world.tmp / "other")
    key = other.import_session_zip(world.manager.export_session_zip(sid), limits=BIG)
    line = imported_line(other, key, sessions_offered=True)
    assert _note() in line and rg.old_name_line(DEMO) not in line


def test_blueprint_names_the_new_file_to_write_and_says_when_the_old_one_lies_beside(tmp_path):
    source = tmp_path / "hers"
    source.mkdir()
    (source / "small.yaml").write_text("id: small\n", encoding="utf-8")
    (source / "small_readme.md").write_bytes(TEXT)
    store = DraftStore(tmp_path / "sessions")
    only_old = store.import_recipe(source / "small.yaml", name="t").session
    assert only_old.guide_origin() == source / "small_guide.md"
    model = SimpleNamespace(session=only_old, raw=lambda: {}, read_problems=lambda: [])
    assert str(source / "small_guide.md") in guide_tab._writer_note(model) and "_readme.md" not in guide_tab._writer_note(model)
    assert only_old.reread_guide().problem == rg.old_name_line("small")
    (source / "small_guide.md").write_bytes(TEXT)
    done = store.import_recipe(source / "small.yaml", name="u")
    assert rg.old_name_not_read_line("small") in done.notes
    model = SimpleNamespace(session=done.session, raw=lambda: {}, read_problems=lambda: [])
    assert rg.old_name_not_read_line("small") in guide_tab.draft_page(model).notices


def test_an_export_from_blueprint_says_that_the_old_file_is_not_read(world):
    (world.recipes / NEW_NAME).write_bytes(TEXT)
    made = _store(world).import_recipe(world.template, name="t")
    folder = made.session.recipe_folder
    (folder / OLD_NAME).write_bytes(b"old")
    exported = _export(world, folder / f"{DEMO}.yaml")
    assert any(rg.old_name_not_read_line(DEMO) in warning for warning in exported.warnings), exported.warnings


# -- the limit ------------------------------------------------------------------------------------------------------------


def test_a_guide_longer_than_the_limit_in_force_is_told_with_that_limit(tmp_path):
    guide = tmp_path / "r_guide.md"
    guide.write_bytes(b"a" * 2001)
    assert rg.read_guide(guide).text, "below the default"
    rg.set_max_kb(2)
    read = rg.read_guide(guide)
    assert read.text == "" and read.problem == "The guide r_guide.md is longer than 2 kB, so it is not shown." and read.unread
    rg.set_max_kb(2.5)
    assert rg.read_guide(guide).text
    rg.set_max_kb(rg.max_kb_from({"recipe_guide": {"max_kb": rg.HIGHEST_MAX_KB}}))
    assert rg.read_guide(guide).text, "the highest limit is read without a fault"


@pytest.mark.parametrize("value", [0, -1, "200", True, None, float("inf"), float("nan"), 10_001, 1e300, 10**400])
def test_a_limit_that_is_not_a_positive_number_is_refused_naming_the_key(value):
    with pytest.raises(ValueError) as error:
        rg.max_kb_from({"recipe_guide": {"max_kb": value}}, "/x/dep.yaml")
    text = str(error.value)
    assert "recipe_guide.max_kb" in text and "/x/dep.yaml" in text and "above 0 and at most 10000" in text and "\n" not in text and len(text) < 200


@pytest.mark.parametrize("block", [{"max_bytes": 5}, [], 7])
def test_an_unknown_key_or_no_block_is_refused(block):
    with pytest.raises(ValueError, match="recipe_guide"):
        rg.max_kb_from({"recipe_guide": block})


def test_without_the_block_or_the_key_the_limit_is_200_kb():
    assert rg.max_kb_from({}) == rg.max_kb_from({"recipe_guide": None}) == rg.max_kb_from({"recipe_guide": {}}) == 200


@pytest.mark.parametrize("value", [0, 10**400])
def test_the_app_refuses_a_wrong_value_at_start(tmp_path, monkeypatch, capsys, value):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", recipe_guide={"max_kb": value})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    with pytest.raises(SystemExit):
        Bootloader()
    told = capsys.readouterr()
    assert "recipe_guide.max_kb" in told.out + told.err


def test_the_app_takes_the_value_at_start_and_the_default_without_one(tmp_path, monkeypatch):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", recipe_guide={"max_kb": 7})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    Bootloader()
    assert rg.max_bytes() == 7000
    deployment, _ = _deployment(tmp_path, name="plain.yaml", default_app_features="qa")
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    Bootloader()
    assert rg.max_bytes() == 200_000


def test_the_template_and_the_deployment_guide_name_the_key_and_its_default():
    template = (ROOT / "config/deployment/templates/deployment_template.yaml").read_text(encoding="utf-8")
    lines = [line[2:] for line in template.splitlines() if re.match(r"# (recipe_guide:$|  max_kb:)", line)]
    assert yaml.safe_load("\n".join(lines)) == {"recipe_guide": {"max_kb": rg.DEFAULT_MAX_KB}}
    guide = (ROOT / "docs/deployment/deployment_guide.qmd").read_text(encoding="utf-8")
    assert "`recipe_guide.max_kb`" in guide and f"it is {rg.DEFAULT_MAX_KB}." in guide


# -- the name is spelled once ----------------------------------------------------------------------------------------------


def _code_strings(path: Path):
    """The string constants of a Python file, docstrings left out."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {id(node.body[0].value) for node in ast.walk(tree) if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    return [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs]


def test_no_other_code_spells_the_file_name():
    home = ROOT / "libs/utils/src/utils/recipe_guide.py"
    files = [p for folder in ("app", "libs", "assets/scripts") for p in (ROOT / folder).rglob("*.py") if "tests" not in p.parts]
    spelled = {p.relative_to(ROOT).as_posix() for p in files if p != home and any(s.endswith(("_guide.md", "_readme.md")) for s in _code_strings(p))}
    assert not spelled


def test_no_shipped_recipe_folder_holds_a_guide_with_the_old_name():
    assert not [p for folder in ("testing", "config", "assets") for p in (ROOT / folder).rglob("*_readme.md")]
