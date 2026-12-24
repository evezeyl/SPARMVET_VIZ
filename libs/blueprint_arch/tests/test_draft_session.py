"""BLUEPRINT's draft sessions (slice S12, D-1144, D-1142; design of BLUEPRINT round 2, 1.3, 1.4, 6.1, 6.3, 6.4).

The proofs of the slice: import never writes the original; undo after reopening; undo refused after a hand edit; a session zip
holds no key and no absolute path; an import with an include outside the recipe's folder is told. With them: every verb of a
session (new, import, rename, restore, delete, export and import), each change written at once, only the changed file read again.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/blueprint_arch/tests/test_draft_session.py -q
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from pathlib import Path

import pytest
import yaml

from blueprint_arch.draft_session import CARD, DraftSession, DraftStore, OutsideIncludes, SessionRefused
from utils.recipe_edit import EditRefused, InsertItem, RemoveKey, SetValue, include_places
from utils.recipe_factory import Include

ROOT = Path(__file__).resolve().parents[3]
DEMO = "1_test_data_ST22_dummy"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(folder: Path) -> dict:
    """Every file below `folder` with its SHA-256 (what 'never written' compares)."""
    return {p.relative_to(folder).as_posix(): _sha(p) for p in sorted(folder.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    """A copy of the demo recipe, its fragments, its example-data file and its data, in a project of its own (a pyproject.toml
    marks the project root, which the paths of the example-data file start at)."""
    proj = tmp_path_factory.mktemp("proj")
    (proj / "pyproject.toml").write_text("[project]\nname = 'p'\n")
    recipes = proj / "testing" / "recipes"
    recipes.mkdir(parents=True)
    for name in (f"{DEMO}.yaml", f"{DEMO}.data.yaml"):
        shutil.copy(ROOT / "testing" / "recipes" / name, recipes / name)
    shutil.copytree(ROOT / "testing" / "recipes" / DEMO, recipes / DEMO)
    shutil.copytree(ROOT / "testing" / "data" / DEMO, proj / "testing" / "data" / DEMO)
    ref = Path("config/references/amr_phenotypes/test_amr_categories_phenotype.tsv")
    (proj / ref).parent.mkdir(parents=True)
    shutil.copy(ROOT / ref, proj / ref)
    return proj


@pytest.fixture
def store(tmp_path, project):
    # D-1596: the project the demo copy lives in is a folder the deployment allows (the test names it as the app names the folders of a deployment)
    return DraftStore(tmp_path / "blueprint", data_folders=(project,))


def _demo(project: Path) -> Path:
    return project / "testing" / "recipes" / f"{DEMO}.yaml"


# -- new, list, rename, open, delete

def test_new_session_holds_a_recipe_that_reads(store):
    session = store.new("my_recipe", "My recipe", description="d")
    assert session.recipe_file == store.sessions / session.id / "recipe" / "my_recipe.yaml"
    raw, problems = session.recipe()
    assert raw["id"] == "my_recipe" and raw["info"]["ui_label"] == "My recipe" and problems == []
    card = yaml.safe_load((session.folder / CARD).read_text())
    assert card["session_format"] == 1 and card["recipe_id"] == "my_recipe" and card["name"] == "My recipe"
    assert [e.id for e in store.list()] == [session.id]
    assert not session.can_undo()


@pytest.mark.parametrize("bad", ["", "../x", "a b", "a@b", "_x"])
def test_a_new_recipe_with_an_id_that_is_not_a_file_name_is_refused_and_nothing_written(store, bad):
    with pytest.raises(SessionRefused, match="form of a recipe id"):
        store.new(bad, "Label")
    assert not store.sessions.exists() or list(store.sessions.iterdir()) == []


def test_rename_changes_the_name_not_the_recipe(store):
    session = store.new("r1", "R")
    store.rename(session.id, "  Run of Monday ")
    again = store.open(session.id)
    assert again.name == "Run of Monday" and again.recipe_id == "r1"
    with pytest.raises(SessionRefused, match="needs a name"):
        store.rename(session.id, "  ")


def test_list_puts_the_last_changed_first_and_names_a_broken_session(tmp_path):
    ticks = iter(range(10, 99))
    store = DraftStore(tmp_path / "blueprint", clock=lambda: f"2026-12-11T10:00:{next(ticks)}+01:00")   # times to the second can tie
    first = store.new("r1", "R1")
    second = store.new("r2", "R2")
    first.apply(SetValue(("info", "ui_label"), "changed later"))
    ids = [e.id for e in store.list()]
    assert ids[0] == first.id and second.id in ids
    (second.folder / CARD).write_text("session_format: 99\nid: x\n")
    broken = [e for e in store.list() if e.id == second.id][0]
    assert broken.problem and "another version" in broken.problem
    with pytest.raises(SessionRefused, match="another version"):
        store.open(second.id)


def test_open_empties_the_preview_folder(store):
    session = store.new("r1", "R")
    (session.folder / "preview" / "old.parquet").write_bytes(b"x")
    store.open(session.id)
    assert list((session.folder / "preview").iterdir()) == []


def test_delete_removes_the_session_and_refuses_an_id_that_is_not_a_session(store, tmp_path):
    session = store.new("r1", "R")
    store.delete(session.id)
    assert not session.folder.exists() and store.list() == []
    (tmp_path / "keep").mkdir()
    for bad in ("..", "../keep", "s_x", session.id):
        with pytest.raises(SessionRefused):
            store.delete(bad)
    assert (tmp_path / "keep").exists()


# -- import of a recipe

def test_import_never_writes_the_original(project, store):
    before = _tree(project)
    result = store.import_recipe(_demo(project))
    session = result.session
    session.apply(SetValue(("info", "ui_label"), "Changed"))
    session.apply(SetValue(("data_schemas", "FastP", "ui_label"), "Fast P"))
    session.undo()
    session.redo()
    store.rename(session.id, "x")
    store.export_session(session.id, store.root / "s.zip", include_data=True)
    store.delete(session.id)
    assert _tree(project) == before


def test_import_copies_the_fragments_and_the_example_data(project, store):
    result = store.import_recipe(_demo(project))
    session = result.session
    assert result.notes == ()
    original = project / "testing" / "recipes"
    included = [p.relative_to(original).as_posix() for p in include_places(_demo(project))]
    assert len(included) > 50
    for rel in included:                     # every file the recipe includes, at the same relative path; the others are not copied
        assert (session.recipe_folder / rel).read_bytes() == (original / rel).read_bytes(), rel
    assert not (session.recipe_folder / DEMO / "wrangling" / "ResFinder_Abromics_wrangling.yaml").exists()
    assert session.recipe_file.read_bytes() == _demo(project).read_bytes()
    raw, problems = session.recipe()
    assert problems == [] and raw["id"] == DEMO
    listing = yaml.safe_load(session.example_data_file.read_text())
    assert listing["recipe_id"] == DEMO and len(listing["tables"]) == 15
    for table, entry in listing["tables"].items():
        assert entry["path"].startswith("data/"), table        # paths start at the recipe's folder (D-1148)
        assert (session.recipe_folder / entry["path"]).is_file(), table
    assert "relative to the recipe's folder" in session.example_data_file.read_text()
    card = yaml.safe_load((session.folder / CARD).read_text())
    assert card["imported_from"]["name"] == f"{DEMO}.yaml" and card["imported_from"]["sha256"] == _sha(_demo(project))


def test_an_import_with_an_include_outside_the_recipe_folder_is_told(tmp_path, store):
    proj = tmp_path / "p"
    (proj / "recipes").mkdir(parents=True)
    (proj / "shared").mkdir()
    (proj / "shared" / "fields.yaml").write_text("# shared fields\nsample_id: {type: String}\n")
    recipe = proj / "recipes" / "r.yaml"
    recipe.write_text("id: r\ninfo: {ui_label: R}\ndata_schemas:\n  A:\n    input_fields: !include ../shared/fields.yaml\n")
    with pytest.raises(OutsideIncludes) as told:
        store.import_recipe(recipe)
    assert "../shared/fields.yaml" in told.value.reason and "data_schemas.A.input_fields" in told.value.reason
    assert "Nothing was written" in told.value.reason
    assert not store.sessions.exists() or list(store.sessions.iterdir()) == []

    before = _tree(proj)
    result = store.import_recipe(recipe, copy_outside=True)
    assert any("imported/fields.yaml" in note for note in result.notes)
    session = result.session
    assert "imported/fields.yaml" in session.recipe_file.read_text() and "shared" not in session.recipe_file.read_text()
    assert (session.recipe_folder / "imported" / "fields.yaml").read_bytes() == (proj / "shared" / "fields.yaml").read_bytes()
    raw, problems = session.recipe()
    assert problems == [] and raw["data_schemas"]["A"]["input_fields"] == {"sample_id": {"type": "String"}}
    assert not session.can_undo()            # the copy is the draft's first state, not a change of the journal
    assert _tree(proj) == before


@pytest.mark.parametrize("copy_outside", [False, True])
def test_an_import_with_a_missing_include_outside_the_recipe_folder_is_refused(tmp_path, store, copy_outside):
    """Finding A: a kept include line would put the absolute path of this computer in the draft and in the session zip."""
    proj = tmp_path / "p"
    (proj / "recipes").mkdir(parents=True)
    recipe = proj / "recipes" / "r.yaml"
    gone = proj / "gone" / "fields.yaml"
    recipe.write_text(f"id: r\ninfo: {{ui_label: R}}\ndata_schemas:\n  A:\n    input_fields: !include {gone}\n")
    with pytest.raises(SessionRefused, match="not found") as told:
        store.import_recipe(recipe, copy_outside=copy_outside)
    assert "Nothing was written" in told.value.reason and "data_schemas.A.input_fields" in told.value.reason
    assert not store.sessions.exists() or list(store.sessions.iterdir()) == []


def test_an_import_of_a_file_that_is_not_a_recipe_is_refused(tmp_path, store):
    (tmp_path / "r.data.yaml").write_text("recipe_id: r\n")
    (tmp_path / "bad name.yaml").write_text("id: x\n")
    (tmp_path / "broken.yaml").write_text("a: [\n")
    for name, words in (("r.data.yaml", "not a recipe file"), ("bad name.yaml", "form of a recipe id"), ("broken.yaml", "cannot be read")):
        with pytest.raises(SessionRefused, match=words):
            store.import_recipe(tmp_path / name)
    assert not store.sessions.exists() or list(store.sessions.iterdir()) == []


# -- changes, undo, redo

def test_each_change_is_written_at_once_and_undo_works_after_reopening(project, store):
    session = store.import_recipe(_demo(project)).session
    files = {p: p.read_bytes() for p in session.recipe_folder.rglob("*.yaml")}
    session.apply(SetValue(("info", "ui_label"), "One"))
    assert "ui_label: One" in session.recipe_file.read_text()          # written at once
    session.apply(SetValue(("data_schemas", "FastP", "ui_label"), "Two"))
    session.apply(InsertItem(("data_schemas", "FastP", "tier1", "steps"), 0,
                             {"action": "polars_drop", "columns": ["x"]}))
    del session                                                          # closed

    again = DraftStore(store.root).open(store.list()[0].id)
    assert [c["n"] for c in again.changes()] == [1, 2, 3]
    assert again.recipe()[0]["data_schemas"]["FastP"]["ui_label"] == "Two"
    for _ in range(3):
        again.undo()
    assert {p: p.read_bytes() for p in again.recipe_folder.rglob("*.yaml")} == files
    assert again.recipe()[0]["info"]["ui_label"] != "One"
    again.redo()
    assert again.recipe()[0]["info"]["ui_label"] == "One"
    again.apply(SetValue(("info", "ui_label"), "Three"))
    with pytest.raises(EditRefused, match="no longer possible after a new change"):
        again.redo()


def test_undo_is_refused_after_a_hand_edit_and_changes_nothing(store):
    session = store.new("r1", "R")
    session.apply(SetValue(("info", "ui_label"), "By the form"))
    hand = session.recipe_file.read_text().replace("By the form", "By hand")
    session.recipe_file.write_text(hand)
    again = store.open(session.id)
    with pytest.raises(EditRefused, match="changed outside BLUEPRINT; undo stopped. Nothing was changed"):
        again.undo()
    assert again.recipe_file.read_text() == hand
    assert again.recipe()[0]["info"]["ui_label"] == "By hand"


def test_only_the_changed_file_is_read_again(project, store):
    session = store.import_recipe(_demo(project)).session
    steps_before = session.recipe()[0]["data_schemas"]["FastP"]["tier1"]["steps"]
    first = session.read_cache.parsed
    assert first > 50                                   # every included file once
    place = ("data_schemas", "FastP", "tier1")
    session.apply(InsertItem(place + ("steps",), 0, {"action": "polars_drop", "columns": ["x"]}))
    raw, _ = session.recipe()
    assert raw["data_schemas"]["FastP"]["tier1"]["steps"][0] == {"action": "polars_drop", "columns": ["x"]}
    assert session.read_cache.parsed == first + 1        # the fragment of FastP's tier 1, and nothing else
    session.undo()
    assert session.recipe()[0]["data_schemas"]["FastP"]["tier1"]["steps"] == steps_before


def test_a_refused_edit_writes_nothing(store):
    session = store.new("r1", "R")
    before = session.recipe_file.read_bytes()
    with pytest.raises(EditRefused):
        session.apply(RemoveKey(("no_such_key",)))
    assert session.recipe_file.read_bytes() == before and not session.can_undo()


# -- export and import of a session

def test_a_session_zip_holds_no_key_and_no_absolute_path(tmp_path, store, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-0123456789")
    proj = tmp_path / "p"
    (proj / "recipes").mkdir(parents=True)
    outside = tmp_path / "far" / "fields.yaml"
    outside.parent.mkdir()
    outside.write_text("sample_id: {type: String}\n")
    recipe = proj / "recipes" / "r.yaml"
    recipe.write_text(f"id: r\ninfo: {{ui_label: R}}\ndata_schemas:\n  A:\n    input_fields: !include {outside}\n")   # an absolute include
    session = store.import_recipe(recipe, copy_outside=True).session
    session.apply(SetValue(("info", "ui_label"), "Edited"))
    target = store.export_session(session.id, tmp_path / "out" / "session.zip", include_data=True)
    forbidden = [str(tmp_path), str(Path.home()), "sk-ant-", "ANTHROPIC_API_KEY", "api_key", str(outside)]
    with zipfile.ZipFile(target) as archive:
        for info in archive.infolist():
            assert not info.filename.startswith("/") and ".." not in info.filename
            data = archive.read(info).decode("utf-8", errors="replace")
            for word in forbidden:
                assert word not in data, (info.filename, word)
        card = yaml.safe_load(archive.read(CARD))
    assert card["imported_from"] == {"name": "r.yaml", "sha256": _sha(recipe)}
    assert "preview/" not in " ".join(zipfile.ZipFile(target).namelist())


def test_export_then_import_makes_a_new_session_with_its_undo(project, store, tmp_path):
    session = store.import_recipe(_demo(project)).session
    session.apply(SetValue(("info", "ui_label"), "Edited"))
    with_data = store.export_session(session.id, tmp_path / "a.zip", include_data=True)
    without = store.export_session(session.id, tmp_path / "b.zip")
    with pytest.raises(SessionRefused, match="already there"):
        store.export_session(session.id, tmp_path / "a.zip")
    assert not any(n.startswith("recipe/data/") for n in zipfile.ZipFile(without).namelist())

    result = store.import_session(with_data)
    copy = result.session
    assert result.notes == () and copy.id != session.id and copy.name == session.name
    assert _tree(copy.recipe_folder) == _tree(session.recipe_folder)
    assert copy.recipe()[0]["info"]["ui_label"] == "Edited"
    copy.undo()                                          # the journal travels with the session
    assert copy.recipe_file.read_bytes() == _demo(project).read_bytes()
    assert session.recipe()[0]["info"]["ui_label"] == "Edited"      # never merged into the first session
    assert yaml.safe_load((copy.folder / CARD).read_text())["imported_session"]["id"] == session.id

    told = store.import_session(without).notes
    assert any("not in the session file" in n and "give the data files again" in n for n in told)


def test_an_imported_session_file_that_differs_is_told(store, tmp_path):
    session = store.new("r1", "R")
    original = store.export_session(session.id, tmp_path / "s.zip")
    changed = tmp_path / "changed.zip"
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(changed, "w") as dst:
        for info in src.infolist():
            data = src.read(info)
            if info.filename == "recipe/r1.yaml":
                data += b"# a line added by hand\n"
            dst.writestr(info, data)
        dst.writestr("recipe/extra.yaml", "a: 1\n")
    notes = store.import_session(changed).notes
    assert any("recipe/r1.yaml differs from what the session recorded" in n for n in notes)
    assert any("recipe/extra.yaml is in the session file but not in its list" in n for n in notes)


@pytest.mark.parametrize("member, words", [
    ("../evil.yaml", "leaves the session folder"),
    ("/etc/evil", "absolute path"),
    ("recipe/../../evil", "leaves the session folder"),
    ("other/x.yaml", "not part of a session"),
    ("C:/x.yaml", "absolute path"),
])
def test_a_session_file_with_a_member_outside_the_session_is_refused(store, tmp_path, member, words):
    session = store.new("r1", "R")
    original = store.export_session(session.id, tmp_path / "s.zip")
    bad = tmp_path / "bad.zip"
    shutil.copy(original, bad)
    with zipfile.ZipFile(bad, "a") as archive:
        archive.writestr(member, "x")
    count = len(store.list())
    with pytest.raises(SessionRefused, match=words):
        store.import_session(bad)
    assert len(store.list()) == count and not (tmp_path / "evil.yaml").exists()


def test_a_session_file_of_another_format_or_not_a_zip_is_refused(store, tmp_path):
    session = store.new("r1", "R")
    original = store.export_session(session.id, tmp_path / "s.zip")
    other = tmp_path / "other.zip"
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(other, "w") as dst:
        for info in src.infolist():
            data = src.read(info)
            if info.filename == CARD:
                data = data.replace(b"session_format: 1", b"session_format: 2")
            dst.writestr(info, data)
    with pytest.raises(SessionRefused, match="another version of BLUEPRINT"):
        store.import_session(other)
    (tmp_path / "text.zip").write_text("not a zip")
    with pytest.raises(SessionRefused, match="cannot be read as a session file"):
        store.import_session(tmp_path / "text.zip")
    assert len(store.list()) == 1


def test_a_link_in_a_session_file_is_refused(store, tmp_path):
    session = store.new("r1", "R")
    bad = store.export_session(session.id, tmp_path / "s.zip")
    info = zipfile.ZipInfo("recipe/link.yaml")
    info.external_attr = (0o120777 << 16)
    with zipfile.ZipFile(bad, "a") as archive:
        archive.writestr(info, "/etc/passwd")
    with pytest.raises(SessionRefused, match="is a link"):
        store.import_session(bad)
    assert len(store.list()) == 1


# -- the length of the paths (D-1115, D-1117)

def test_a_session_whose_paths_are_too_long_for_windows_is_refused_before_anything_is_written(tmp_path):
    deep = tmp_path / ("d" * 220)
    store = DraftStore(deep, windows=True)
    with pytest.raises(SessionRefused, match="Windows stops at"):
        store.new("a_recipe_with_a_long_enough_id", "R")
    assert [p for p in store.sessions.iterdir()] == [] if store.sessions.exists() else True


def test_a_session_folder_without_card_is_not_a_session(tmp_path):
    folder = tmp_path / "s_20260101T000000_abcdef"
    folder.mkdir()
    with pytest.raises(SessionRefused, match="not a BLUEPRINT session"):
        DraftSession(folder)
