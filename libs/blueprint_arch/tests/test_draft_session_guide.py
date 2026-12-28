"""Reading the guide again where the recipe came from (item 678): what the draft records, what is written and what is never read.

# @deps
# consumes: libs/blueprint_arch/src/blueprint_arch/draft_session.py
# doc: .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
import os
import zipfile

import pytest

from blueprint_arch.draft_session import DraftStore, SessionRefused
from utils.recipe_guide import guide_name, max_bytes

OLD = "Keep what is above 90.\n"
NEW = "Keep what is above 95.\n"


@pytest.fixture()
def made(tmp_path):
    source = tmp_path / "hers"
    source.mkdir()
    recipe = source / "small.yaml"
    recipe.write_text("id: small\n", encoding="utf-8")
    guide = source / guide_name("small")
    guide.write_text(OLD, encoding="utf-8")
    store = DraftStore(tmp_path / "sessions")
    session = store.import_recipe(recipe, name="t").session
    return store, session, recipe, guide


def _copy(session):
    return (session.recipe_folder / guide_name(session.recipe_id)).read_text(encoding="utf-8")


def _files(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_the_corrected_guide_is_read_into_the_draft_only(made):
    _, session, recipe, guide = made
    assert session.guide_origin() == guide and session.reread_guide().outcome == "same"
    guide.write_text(NEW, encoding="utf-8")
    hers, recipe_text = _files(recipe.parent), (session.recipe_folder / "small.yaml").read_bytes()
    assert _copy(session) == OLD
    done = session.reread_guide()
    assert (done.outcome, done.file, _copy(session)) == ("read", guide, NEW)
    assert _files(recipe.parent) == hers, "nothing is written where the guide is read"
    assert (session.recipe_folder / "small.yaml").read_bytes() == recipe_text


def test_a_file_that_is_gone_or_unusable_leaves_the_copy(made, tmp_path):
    _, session, _, guide = made
    guide.unlink()
    assert session.reread_guide().outcome == "gone" and _copy(session) == OLD
    for data in (b"", b"\xff\xfe\x00", b"x" * (max_bytes() + 1)):
        guide.write_bytes(data)
        done = session.reread_guide()
        assert done.outcome == "problem" and done.problem and _copy(session) == OLD, data[:10]
    other = tmp_path / "secret.txt"
    other.write_text("not for the draft", encoding="utf-8")
    guide.unlink()
    os.symlink(other, guide)
    done = session.reread_guide()
    assert done.outcome == "problem" and "outside" in done.problem and _copy(session) == OLD


def test_a_guide_written_after_the_import_is_read(made):
    store, _, recipe, guide = made
    guide.unlink()
    session = store.import_recipe(recipe, name="without").session
    assert session.guide_origin() == guide and not (session.recipe_folder / guide_name("small")).exists()
    assert session.reread_guide().outcome == "gone"
    guide.write_text(NEW, encoding="utf-8")
    assert session.reread_guide().outcome == "read" and _copy(session) == NEW


def test_a_session_file_gives_no_place_to_read_from(made, tmp_path):
    store, session, _, guide = made
    archive = store.export_session(session.id, tmp_path / "out.zip")
    received = store.import_session(archive).session
    assert received.card["imported_from"]["name"] == "small.yaml" and "path" not in received.card["imported_from"]
    guide.write_text(NEW, encoding="utf-8")
    assert received.guide_origin() is None
    with pytest.raises(SessionRefused):
        received.reread_guide()
    assert _copy(received) == OLD


def test_a_session_file_that_names_a_path_does_not_make_the_app_read_it(made, tmp_path):
    store, session, recipe, _ = made
    archive = store.export_session(session.id, tmp_path / "out.zip")
    hostile = tmp_path / "hostile.zip"
    with zipfile.ZipFile(archive) as old, zipfile.ZipFile(hostile, "w") as new:
        for item in old.infolist():
            data = old.read(item.filename)
            if item.filename.endswith("session.yaml"):
                text = data.decode("utf-8")
                assert "imported_from:" in text
                data = text.replace("imported_from:\n", f"imported_from:\n  path: {recipe}\n").encode("utf-8")
            new.writestr(item.filename, data)
    received = store.import_session(hostile).session
    assert received.guide_origin() is None and "path" not in received.card["imported_from"]


def test_the_scratch_file_of_a_new_recipe_is_not_recorded(made, tmp_path):
    store, _, recipe, _ = made
    session = store.import_recipe(recipe, name="new", record_origin=False).session
    assert "imported_from" not in session.card and session.guide_origin() is None


def test_an_older_new_recipe_that_recorded_its_scratch_file_has_no_place(made):
    import tempfile
    from pathlib import Path

    _, session, _, _ = made
    session.card["imported_from"] = {"name": "small.yaml", "path": str(Path(tempfile.gettempdir()) / "bp_scaffold_abc" / "small.yaml")}
    assert session.guide_origin() is None
    session.card["imported_from"] = {"name": "other.yaml", "path": str(Path("/nowhere/other.yaml"))}
    assert session.guide_origin() is None, "a path that is not the file of this recipe"
    session.card["imported_from"] = {"path": "relative/small.yaml"}
    assert session.guide_origin() is None


def test_the_read_copy_goes_out_with_the_session(made, tmp_path):
    store, session, _, guide = made
    guide.write_text(NEW, encoding="utf-8")
    session.reread_guide()
    archive = store.export_session(session.id, tmp_path / "out.zip")
    received = store.import_session(archive).session
    assert _copy(received) == NEW
