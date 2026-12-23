"""BLUEPRINT screen, slice BP-S18: "New recipe from data files" as the screen runs it (design 14.2; D-1366).

What is tested (the design expects, before the run): the files the user gave are read as text, the user picks the id of each table and the key and kind of each join,
the draft becomes a NEW session that holds its own copy of the recipe, the example-data file and the data files (nothing next to the user's files, nothing in HOME's folders);
a missing choice is refused with nothing written; a column the user gave another type keeps it in the session's recipe; the check line of the new session is clean.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_new_recipe_flow.py -q

# @deps
# consumes: app/blueprint/new_recipe_flow.py, app/blueprint/screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
from pathlib import Path

import pytest

from app.blueprint.new_recipe_flow import UploadedFiles, create_session
from app.blueprint.scaffold import JoinChoice, ScaffoldRefused, TableChoice
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

ISOLATES = "isolate\tpicked\tweight\tcode\n" + "".join(f"{i:03d}\t2024-01-{i % 28 + 1:02d}\t{i * 0.5}\tA{i}\n" for i in range(1, 21))
GENES = "strain\tgene\tidentity\n" + "".join(f"{i:03d}\tg{i % 3}\t{90 + i % 10}\n" for i in range(1, 16))


@pytest.fixture
def files():
    up = UploadedFiles()
    up.add("isolates.tsv", ISOLATES.encode())
    up.add("genes.tsv", GENES.encode())
    yield up
    up.close()


def test_the_files_are_read_with_their_columns(files):
    tables = files.read()
    assert [t.table_id for t in tables] == ["isolates", "genes"]
    assert [c.header for c in tables[0].columns] == ["isolate", "picked", "weight", "code"]
    assert tables[0].rows == 20
    assert tables[0].column("isolate").type == "String"      # leading zeros: a number would change the value


def test_a_new_session_holds_its_own_copy_of_everything(files, tmp_path):
    store = DraftStore(tmp_path / "bp")
    created = create_session(store, "iso", "Isolates", [TableChoice(files.folder / "isolates.tsv", "isolate"), TableChoice(files.folder / "genes.tsv", "strain")],
                             [JoinChoice("genes", "isolates", "isolate", "strain", "left")])
    session = created.session
    files.close()                                    # the user's scratch files are gone: the session still reads its own copies
    assert session.recipe_file.is_file()
    assert (session.recipe_folder / "data" / "isolates.tsv").is_file()
    model = ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    assert model.check_line().startswith("0 errors")
    sel = model.selection("fields:isolates")
    assert [r["name"] for r in model.fields_of(sel)] == ["isolate", "picked", "weight", "code"]
    assert not model.has_plot()                       # a draft from files has no plot yet (design 14.2)
    shown = model.preview(model.selection("tier:schema:isolates:tier1"))
    assert shown.rows == 20                           # and its tables can be shown before any plot is made (design 4: the preview of a half-built recipe)
    assert model.branch(model.selection("tier:schema:isolates:tier1"), "new_plot", new_id="p1", group="g", group_label="G").__class__.__name__ == "Done"
    assert model.preview(model.selection("tier:schema:isolates:tier1")).rows == 20


def test_home_still_refuses_the_draft_with_no_plot(files, tmp_path):
    """The preview reads a draft with no plot; HOME's gate does not change: it still refuses it."""
    store = DraftStore(tmp_path / "bp")
    created = create_session(store, "iso", None, [TableChoice(files.folder / "isolates.tsv", "isolate")], [])
    model = ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    assert not model.has_plot()
    assert model.home_says().refused


def test_a_missing_choice_is_refused_and_nothing_is_written(files, tmp_path):
    store = DraftStore(tmp_path / "bp")
    with pytest.raises(ScaffoldRefused):
        create_session(store, "iso", None, [TableChoice(files.folder / "isolates.tsv", "isolate"), TableChoice(files.folder / "genes.tsv", "strain")], [])
    assert store.list() == []


def test_the_type_the_user_changed_is_kept(files, tmp_path):
    store = DraftStore(tmp_path / "bp")
    created = create_session(store, "iso", None, [TableChoice(files.folder / "isolates.tsv", "isolate", types={"weight": "String"})], [])
    model = ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    rows = {r["name"]: r["type"] for r in model.fields_of(model.selection("fields:isolates"))}
    assert rows["weight"] == "String"


def test_a_new_plot_with_an_old_component_name_is_refused_with_the_new_name(files, tmp_path):
    """screen_model.branch() hands the real catalogue of old names to the factory: `geom_point` is refused, `plotnine_geom_point` works."""
    store = DraftStore(tmp_path / "bp")
    created = create_session(store, "iso", "Isolates", [TableChoice(files.folder / "isolates.tsv", "isolate")], [])
    model = ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    sel = model.selection("tier:schema:isolates:tier1")
    old = model.branch(sel, "new_plot", new_id="p_old", group="g", group_label="G", layers=[{"name": "geom_point"}])
    assert old.__class__.__name__ == "Refused" and "plotnine_geom_point" in old.text
    new = model.branch(sel, "new_plot", new_id="p_new", group="g", group_label="G", layers=[{"name": "plotnine_geom_point"}])
    assert new.__class__.__name__ == "Done"
