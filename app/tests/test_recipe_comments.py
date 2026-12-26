"""A session keeps the comments of its recipe and shows them (item 667, question 107). The numbers and the checks of the recipe do not change.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_comments.py -q

# @deps
# provides: test:recipe_comments
# consumes: app/modules/recipe_copy.py, app/modules/recipe_guide_view.py (recipe_shown), app/shared/recipe_text_view.py, app/modules/session_manager.py (zip export and import), app/modules/flat_recipe.py
# doc: .claude/design/session_workspace.md (W2)
# @end_deps
"""
from pathlib import Path

import pytest

from app.modules import recipe_copy as rc
from app.modules import recipe_guide_view as gv
from app.modules import session_data
from app.modules import session_register as sr
from app.modules.flat_recipe import flat_recipe_of, recipe_text
from app.modules.session_manager import SessionManager
from app.shared.recipe_text_view import FOLD_LINES, recipe_text_ui
from app.tests.register_seed import data_files, tiny_recipe_text
from app.tests.test_session_flat_copy import DEMO, _edit_template, _sync, _template, _view, world  # noqa: F401 - `world` is a fixture
from app.tests.test_session_zip_s10 import BIG
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
MARK = "# item 667: a comment of the author"


def _comment_template(path: Path) -> None:
    path.write_text(f"{MARK}\n" + path.read_text(encoding="utf-8"), encoding="utf-8")


def test_the_copy_of_the_demo_keeps_the_comments_of_every_file_and_says_what_the_parsed_copy_said():
    template = ROOT / "testing/recipes" / f"{DEMO}.yaml"
    copy = rc.import_template(template)
    parsed = recipe_text(flat_recipe_of(load_data_analysis_recipe(template).raw))
    assert copy.comments_problem == ""
    for file in load_data_analysis_recipe(template).files:
        for line in Path(file).read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#"):
                assert line.strip() in copy.text, (file, line)
    assert copy.content_sha256 == rc.FlatCopy(DEMO, parsed).file_sha256, "the hash of what the recipe says is the one a session made before recorded"
    assert copy.file_sha256 != copy.content_sha256 and copy.sha256 == rc.recipe_sha256_of(DEMO, copy.file_sha256)


def test_a_change_of_a_comment_alone_is_no_change_of_the_template_and_the_session_keeps_its_own(world):
    _comment_template(world.template)
    first = _view(world.recipes, world.manager)
    register = _sync(first, world.manager)
    before = first.recipe_run(DEMO)
    world.template.write_text(world.template.read_text(encoding="utf-8").replace(MARK, "# another comment"), encoding="utf-8")
    again = _view(world.recipes, world.manager)
    assert _sync(again, world.manager)["session_id"] == register["session_id"]
    assert rc.fresh_template(world.template).content_sha256 == before.content_sha256
    assert MARK in gv.recipe_shown(again, DEMO).text and "# another comment" not in gv.recipe_shown(again, DEMO).text
    assert gv.FLAT_TEXT_NOTE in gv.recipe_shown(again, DEMO).notices
    _edit_template(world.template)
    assert rc.fresh_template(world.template).content_sha256 != before.content_sha256


def test_the_zip_an_import_and_the_read_again_keep_the_comments(world, tmp_path):
    _comment_template(world.template)
    view = _view(world.recipes, world.manager)
    register = _sync(view, world.manager)
    sid = register["session_id"]
    kept = (world.manager.folder_of(sid) / f"{DEMO}.yaml").read_bytes()
    assert MARK.encode() in kept
    other = SessionManager(tmp_path / "dst" / "user")
    new = other.import_session_zip(world.manager.export_session_zip(sid), limits=BIG)
    copy = rc.read_kept(other.folder_of(new), sr.copy_record(other.read_register(new)))
    assert copy.text.encode() == kept and copy.comments_problem == ""


def test_a_comment_changed_in_the_session_folder_by_hand_is_refused(world):
    _comment_template(world.template)
    register = _sync(_view(world.recipes, world.manager), world.manager)
    folder = world.manager.folder_of(register["session_id"])
    path = folder / f"{DEMO}.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace(MARK, "# changed by hand"), encoding="utf-8")
    with pytest.raises(rc.CopyError, match="changed outside the app"):
        rc.read_kept(folder, sr.copy_record(register))


def test_a_session_made_before_is_read_and_says_that_its_copy_holds_no_comments(world):
    view = _view(world.recipes, world.manager)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    plain = recipe_text(flat_recipe_of(load_data_analysis_recipe(world.template).raw))
    (folder / f"{DEMO}.yaml").write_text(plain, encoding="utf-8")
    old = rc.FlatCopy(DEMO, plain)
    record = {k: v for k, v in register["recipe_copy"].items() if k not in ("file_sha256", "comments")}
    register.update(recipe_copy={**record, "sha256": old.sha256, "content_sha256": old.content_sha256}, data_analysis_recipe_sha256=old.sha256)
    sr.write_register(folder, register)
    again = _view(world.recipes, world.manager)
    shown = gv.recipe_shown(again, DEMO)
    assert again.recipe_run(DEMO).held and gv.OLD_COPY_NOTE in shown.notices and gv.FLAT_TEXT_NOTE not in shown.notices
    assert [c["sha256"] for c in session_data.copies_of_register(register) if c["what"] == "recipe"] == [old.content_sha256]


def test_where_the_files_cannot_be_one_text_the_parsed_recipe_is_kept_and_the_page_says_why(world, monkeypatch):
    def refuse(path, recipe=None):
        raise rc.Unplaced("a reason")
    monkeypatch.setattr(rc, "one_text", refuse)
    view = _view(world.recipes, world.manager)
    shown = gv.recipe_shown(view, DEMO)
    assert gv.NO_COMMENTS_NOTE.format(why="a reason") in shown.notices and "#" not in shown.text.split("\n")[0]
    register = _sync(view, world.manager)
    assert register["recipe_copy"]["comments"] == "a reason"


def test_the_page_marks_comments_apart_folds_long_ones_and_runs_nothing():
    block = "".join(f"# line {n}\n" for n in range(FOLD_LINES + 1))
    html = str(recipe_text_ui(f"# <script>alert(1)</script>\nid: '# not one'  # <img src=x>\n\n{block}k: 1\n"))
    assert html.count('class="spv-recipe-comment"') == 3 and html.count('<details class="spv-recipe-fold">') == 1
    assert "<script>" not in html and "<img" not in html and "&lt;script&gt;" in html
    assert f"{FOLD_LINES + 1} comment lines" in html and "# not one" not in html.split('class="spv-recipe-comment">')[1].split("</span>")[0]
    assert "<details" not in str(recipe_text_ui("".join(f"# line {n}\n" for n in range(FOLD_LINES))))
