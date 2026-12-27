"""A session keeps the comments of its recipe and shows them (item 667, question 107). The numbers and the checks of the recipe do not change.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_comments.py -q

# @deps
# provides: test:recipe_comments
# consumes: app/modules/recipe_copy.py, app/modules/recipe_guide_view.py (recipe_shown), app/shared/recipe_text_view.py, app/modules/session_manager.py (zip export and import), app/modules/flat_recipe.py
# doc: .claude/design/session_workspace.md (W2)
# @end_deps
"""
import hashlib
import html as html_text
import re
import shutil
from pathlib import Path

import pytest
from shiny import reactive

import app.handlers.home_theater as home_theater
from app.modules import recipe_copy as rc
from app.modules import recipe_guide_view as gv
from app.modules import session_data
from app.modules import session_register as sr
from app.modules.flat_recipe import flat_recipe_of, recipe_text
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager, data_source_of, files_now
from app.shared.recipe_text_view import FOLD_CHARS, FOLD_LINES, recipe_text_ui
from app.tests.register_seed import data_files, tiny_recipe_text
from app.tests.test_restore_round_trip import RID, Page, recipes  # noqa: F401 - `recipes` is a fixture
from app.tests.test_session_flat_copy import DEMO, _edit_template, _sync, _template, _view, world  # noqa: F401 - `world` is a fixture
from app.tests.test_session_zip_s10 import BIG
from utils.recipe_edit import same_recipe
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe, table_key_parts

ROOT = Path(__file__).resolve().parents[2]
MARK = "# item 667: a comment of the author"
SHIPPED = sorted(p for p in [*ROOT.glob("testing/recipes/*.yaml"), *ROOT.glob("testing/recipes/retest/retest_*.yaml"), *ROOT.glob("assets/gallery_data/*/data_analysis_recipe.yaml")]
                 if not p.name.endswith(".data.yaml"))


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
    assert rc.import_template(world.template).content_sha256 == before.content_sha256
    assert MARK in gv.recipe_shown(again, DEMO).text and "# another comment" not in gv.recipe_shown(again, DEMO).text
    assert gv.FLAT_TEXT_NOTE in gv.recipe_shown(again, DEMO).notices
    _edit_template(world.template)
    assert rc.import_template(world.template).content_sha256 != before.content_sha256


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


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.parent.name if p.name == "data_analysis_recipe.yaml" else p.stem)
def test_every_shipped_recipe_keeps_its_comments_and_reads_as_the_same_recipe_with_the_same_table_keys(path, tmp_path):
    copy = rc.import_template(path, path.stem)
    assert copy.comments_problem == ""
    written = tmp_path / path.name
    written.write_text(copy.text, encoding="utf-8")
    template, kept = load_data_analysis_recipe(path), load_data_analysis_recipe(written)
    assert same_recipe(flat_recipe_of(kept.raw), flat_recipe_of(template.raw))
    assert table_key_parts(kept.raw) == table_key_parts(template.raw)
    assert copy.content_sha256 == rc.FlatCopy(path.stem, recipe_text(flat_recipe_of(template.raw))).file_sha256


def test_a_session_made_before_is_judged_by_its_file_also_when_writing_it_again_would_change_it(world):
    """U+0085 in a value: the parsed recipe written again is not the same bytes, so the hash an older app recorded is judged on the file, never on a second writing."""
    view = _view(world.recipes, world.manager)
    register = _sync(view, world.manager)
    folder = world.manager.folder_of(register["session_id"])
    plain = recipe_text({**flat_recipe_of(load_data_analysis_recipe(world.template).raw), "info": {"ui_label": "a\x85b"}})
    (folder / f"{DEMO}.yaml").write_bytes(plain.encode("utf-8"))
    sha = hashlib.sha256(plain.encode("utf-8")).hexdigest()
    old = {k: v for k, v in register["recipe_copy"].items() if k not in ("file_sha256", "comments")}
    old.update(content_sha256=sha, sha256=rc.recipe_sha256_of(DEMO, sha))
    assert rc.FlatCopy(DEMO, plain).content_sha256 != sha, "the case needs a text that changes when written again"
    assert rc.read_kept(folder, old).text == plain


def test_home_reads_again_when_it_moves_to_a_session_whose_copy_differs_in_comments_only_and_builds_no_table(recipes, tmp_path, monkeypatch):
    """The "?Recipe" page and the keys of the view follow the file that runs. The tables are keyed by what the recipe says: same keys, so nothing is built again."""
    folder = tmp_path / "recipes"
    shutil.copytree(recipes, folder)
    clear_data_analysis_recipe_cache()
    version, data = reactive.Value(0), reactive.Value(0)
    real = home_theater.define_server
    monkeypatch.setattr(home_theater, "define_server", lambda *a, **kw: real(*a, **{**kw, "recipe_run_version": version, "data_refresh_trigger": data}))
    page = Page(folder, tmp_path / "u")
    try:
        page.open_session()
        first = page.orch.recipe_run(RID)
        template = folder / f"{RID}.yaml"
        template.write_text("# a comment written later\n" + template.read_text(encoding="utf-8"), encoding="utf-8")
        later = rc.import_template(template, RID)
        assert later.content_sha256 == first.content_sha256 and later.file_sha256 != first.file_sha256
        second = page.sm.ensure_register(RID, files_now(page.orch, RID), copy=later, new=True, source=data_source_of(page.orch, RID),
                                         intake=session_intake(page.orch.session_files(RID)) or None)["session_id"]
        keys = page.orch.compute_data_analysis_recipe_keys(RID)
        with reactive.isolate():
            before = (version.get(), data.get())
        page.orch.use_session(RID, second)
        page.effect("_sync_session_provenance")
        run = page.orch.recipe_run(RID)
        assert run.session_id == second and "# a comment written later" in run.text
        with reactive.isolate():
            assert version.get() > before[0] and data.get() > before[1], "the page is not read again"
        now = page.orch.compute_data_analysis_recipe_keys(RID)
        assert all(now.tier1_key_of(t) == keys.tier1_key_of(t) for t in page.raw()["data_schemas"])
    finally:
        page.close()


# -- line ends, folds, hashes, the export --------------------------------------------------------------------------------------

def _outside_comments(html: str) -> str:
    """The text of the page without the comment spans and without the folds."""
    html = re.sub(r"<details.*?</details>", "", html, flags=re.S)
    return html_text.unescape(re.sub(r'<span class="spv-recipe-comment">.*?</span>', "", html, flags=re.S))


@pytest.mark.parametrize("sep", ["\n", "\r\n", "\r", "\x85", "\u2028", "\u2029"], ids=ascii)
def test_the_page_ends_a_comment_where_yaml_ends_the_line(sep):
    for comment in ("# short", "# " + "x" * FOLD_CHARS):
        page = str(recipe_text_ui(f"a: 1  {comment}{sep}b: 2\n"))
        assert "b: 2" in _outside_comments(page)
        assert ("<details" in page) == (len(comment) > FOLD_CHARS)
    lines = sep.join(f"# line {n}" for n in range(FOLD_LINES + 1))
    assert f"{FOLD_LINES + 1} comment lines" in str(recipe_text_ui(f"{lines}{sep}k: 1\n"))


def test_one_long_comment_is_folded_and_its_first_line_is_shown_as_text():
    long = "# <img src=x> & " + "y" * FOLD_CHARS
    page = str(recipe_text_ui(f"{long}\nk: 1\n"))
    summary = page.split("<summary")[1].split("</summary>")[0]
    assert "<img" not in summary and "&lt;img src=x&gt; &amp;" in summary
    assert "<details" not in str(recipe_text_ui("# " + "y" * (FOLD_CHARS - 2) + "\nk: 1\n"))


def test_the_kept_copy_is_refused_when_only_the_recorded_content_hash_is_wrong(world):
    _comment_template(world.template)
    register = _sync(_view(world.recipes, world.manager), world.manager)
    folder = world.manager.folder_of(register["session_id"])
    record = sr.copy_record(register)
    assert rc.read_kept(folder, record).text
    with pytest.raises(rc.CopyError):
        rc.read_kept(folder, {**record, "content_sha256": "0" * 64})


def _as_made_before(world) -> str:
    """A session in the form an earlier version wrote: the parsed recipe, no record of comments."""
    register = _sync(_view(world.recipes, world.manager), world.manager)
    folder = world.manager.folder_of(register["session_id"])
    plain = recipe_text(flat_recipe_of(load_data_analysis_recipe(world.template).raw))
    (folder / f"{DEMO}.yaml").write_text(plain, encoding="utf-8")
    old = rc.FlatCopy(DEMO, plain)
    record = {k: v for k, v in register["recipe_copy"].items() if k not in ("file_sha256", "comments")}
    register.update(recipe_copy={**record, "sha256": old.sha256, "content_sha256": old.content_sha256}, data_analysis_recipe_sha256=old.sha256)
    sr.write_register(folder, register)
    return register["session_id"]


def test_a_session_made_before_is_exported_and_imported_without_saying_it_holds_comments(world, tmp_path):
    sid = _as_made_before(world)
    view = _view(world.recipes, world.manager)
    assert rc.comments_travel_words(view.recipe_run(DEMO)) == ""
    other = SessionManager(tmp_path / "dst" / "user")
    new = other.import_session_zip(world.manager.export_session_zip(sid), limits=BIG)
    assert "comments" not in sr.copy_record(world.manager.read_register(sid)) and "comments" not in sr.copy_record(other.read_register(new))
    copy = rc.read_kept(other.folder_of(new), sr.copy_record(other.read_register(new)))
    assert copy.comments_problem is None and "comments" not in rc.fresh_record(copy, "2026-01-01")


def test_the_export_says_comments_travel_only_for_a_copy_that_keeps_them(world, monkeypatch):
    _comment_template(world.template)
    kept = _view(world.recipes, world.manager).recipe_run(DEMO)
    assert rc.comments_travel_words(kept) == rc.COMMENTS_TRAVEL

    def refuse(path, recipe=None):
        raise rc.Unplaced("a reason")
    monkeypatch.setattr(rc, "one_text", refuse)
    clear_data_analysis_recipe_cache()
    rc.forget_made_texts()      # the same files were read above: their text is remembered
    other = _view(world.recipes, SessionManager(world.tmp / "other"))
    assert rc.comments_travel_words(other.recipe_run(DEMO)) == ""


def test_the_words_of_a_run_name_the_hash_of_the_method_and_the_hash_of_the_file_apart(world):
    _comment_template(world.template)
    run = _view(world.recipes, world.manager).recipe_run(DEMO)
    words = rc.recipe_run_words(rc.run_record(run, DEMO, ""))
    assert f"comments not counted: {run.content_sha256[:12]}" in words
    assert f"comments included: {run.file_sha256[:12]}" in words and run.content_sha256 != run.file_sha256
