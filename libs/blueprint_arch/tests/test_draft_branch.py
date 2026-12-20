"""Branch actions in a draft session (slice BP-S12a, D-1145, D-1149; design of BLUEPRINT round 2, section 3 and 1.4): each branch is ONE change of the
journal (the new element and its fragment file), written at once, one undo, byte-exact, also after the session was closed and opened again; the
original recipe is never written; a session zip carries the new files with relative paths.

The proofs of the logic itself (what each place offers, the map, the check, the text) are in `libs/utils/tests/test_recipe_branch.py`.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/blueprint_arch/tests/test_draft_branch.py -q
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from blueprint_arch.draft_session import DraftSession, DraftStore
from utils import recipe_branch as rb
from utils.recipe_edit import AddKey, EditRefused, RemoveKey
from utils.recipe_factory import (minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema, recipe_text)
from utils.recipe_graph import build_graph

DEMO = "branch_demo"
HEAD = {"action": "polars_head", "n": 3}
TAKE = {"action": "polars_head", "n": 5}


def _tree(folder: Path) -> dict:
    """Every file with its bytes and every folder (an empty folder left by an undo would show)."""
    return {p.relative_to(folder).as_posix() + ("/" if p.is_dir() else ""): (b"" if p.is_dir() else p.read_bytes()) for p in sorted(folder.rglob("*"))}


def _demo_recipe() -> dict:
    """A recipe in the new form with the shapes the tests need: five source tables (MLST with three steps, ResFinder with a named T2), the join FastP_Quast_j
    and its plot miaou in the group Quality Control."""
    cols = {"id": "String", "v": "Int64"}
    schemas = {
        "FastP": minimal_schema(cols, entity_key="id", table_id="FastP", tier1=[HEAD]),
        "Quast": minimal_schema(cols, entity_key="id", table_id="Quast"),
        "Bracken": minimal_schema(cols, entity_key="id", table_id="Bracken"),
        "MLST": minimal_schema(cols, entity_key="id", table_id="MLST", tier1=[HEAD, TAKE, HEAD]),
        "ResFinder": minimal_schema(cols, entity_key="id", table_id="ResFinder", tier1=[HEAD, TAKE, HEAD],
                                    tier2={"res_clean": minimal_named_place("T2", "ResFinder", [HEAD], "Resistance, cleaned")}),
    }
    joins = {"FastP_Quast_j": minimal_join(["FastP", "Quast"], [], label="FastP + Quast")}
    plots = {"miaou": minimal_plot("FastP_Quast_j", {"x": "v"}, label="Miaou"),
             "amr_plot": minimal_plot("res_clean", {"x": "v"}, label="AMR")}
    recipe = minimal_recipe(DEMO, schemas=schemas, joins=joins, plots={})
    recipe["analysis_groups"] = {"Quality Control": {"ui_label": "Quality Control", "plots": {}}}
    for pid, entry in plots.items():
        recipe["analysis_groups"]["Quality Control"]["plots"][pid] = entry
    return recipe


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    proj = tmp_path_factory.mktemp("proj")
    (proj / "pyproject.toml").write_text("[project]\nname = 'p'\n")
    recipes = proj / "testing" / "recipes"
    recipes.mkdir(parents=True)
    (recipes / f"{DEMO}.yaml").write_text(recipe_text(_demo_recipe()), encoding="utf-8")
    return proj


@pytest.fixture
def store(tmp_path):
    return DraftStore(tmp_path / "blueprint")


@pytest.fixture
def session(project, store):
    return store.import_recipe(project / "testing" / "recipes" / f"{DEMO}.yaml").session


def _children(raw: dict) -> dict:
    graph = build_graph(raw)
    return {nid: graph.children(nid) for nid in graph.nodes()}


# -- one branch, one change, one undo

def test_a_branch_is_one_change_with_two_files_and_one_undo_that_leaves_no_trace(session):
    before = _tree(session.recipe_folder)
    line = session.branch("new_join", "T1:FastP", new_id="FastP_Quast", others=["Quast"])
    assert line["n"] == 1 and line["what"] == "branch from the tier 1 of table FastP: new join FastP_Quast (FastP + Quast)"
    assert set(line["files"]) == {f"{DEMO}.yaml", f"{DEMO}/assembly/FastP_Quast_assembly.yaml"}
    assert line["files"][f"{DEMO}/assembly/FastP_Quast_assembly.yaml"][0] is None          # the file did not exist before
    assert (session.recipe_folder / DEMO / "assembly" / "FastP_Quast_assembly.yaml").read_text() == "steps: []\n"       # written at once
    assert "FastP_Quast" in session.recipe()[0]["joins"] and len(session.changes()) == 1
    session.undo()
    assert _tree(session.recipe_folder) == before                       # the file and the folders the change made are gone
    assert not session.can_undo() and session.can_redo()
    session.redo()
    assert (session.recipe_folder / DEMO / "assembly" / "FastP_Quast_assembly.yaml").exists() and "FastP_Quast" in session.recipe()[0]["joins"]


def test_a_branch_in_a_folder_that_did_not_exist_is_undone_with_its_folder(store):
    """A new draft has no `<id>/assembly` or `<id>/plots` folder: the branch makes it and the undo takes it away."""
    session = store.new("fresh", "Fresh")
    session.apply(AddKey(("data_schemas",), "A", minimal_schema({"id": "String"}, table_id="A")))
    session.apply(AddKey(("data_schemas",), "B", minimal_schema({"id": "String"}, table_id="B")))
    before = _tree(session.recipe_folder)
    assert "fresh/" not in before
    session.branch("new_join", "T1:A", new_id="AB", others=["B"])
    assert (session.recipe_folder / "fresh" / "assembly").is_dir()
    session.undo()
    assert _tree(session.recipe_folder) == before and not (session.recipe_folder / "fresh").exists()


def test_a_draft_is_built_from_nothing_with_branches_and_every_step_reads(store):
    session = store.new("grow", "Grow")
    assert session.recipe()[0]["data_schemas"] == {}
    with pytest.raises(EditRefused, match="not a place"):
        session.branch_offers("T1:A")                                    # nothing to branch from yet
    for tid in ("A", "B"):
        session.apply(AddKey(("data_schemas",), tid, minimal_schema({"id": "String", "v": "Int64"}, entity_key="id", table_id=tid)))
    offers = session.branch_offers("T1:A")
    assert {a for a, why in offers.items() if why is None} == {"new_t2", "new_join", "new_plot"}
    session.branch("new_join", "T1:A", new_id="AB", others=["B"])
    session.branch("new_plot", "T1:AB", new_id="first_plot", group="main", group_label="Main", mapping={"x": "v"})
    session.branch("copy_plot", "P:first_plot", new_id="second_plot", label="Second look")
    raw, problems = session.recipe()
    assert problems == [] and list(raw["analysis_groups"]["main"]["plots"]) == ["first_plot", "second_plot"]
    assert raw["analysis_groups"]["main"]["plots"]["second_plot"]["ui_label"] == "Second look"
    children = _children(raw)
    assert "T1:AB" in children["T1:A"] and sorted(children["T1:AB"]) == ["P:first_plot", "P:second_plot"]
    assert [c["n"] for c in session.changes()][-3:] == [3, 4, 5]
    for _ in range(3):
        session.undo()
    assert "AB" not in session.recipe()[0].get("joins", {}) and not (session.recipe_folder / "grow" / "plots").exists()


def test_undo_keeps_an_empty_folder_that_was_there_before_the_change_and_removes_only_the_ones_it_made(session, store):
    """A folder the user made (empty) before the branch is not the change's: undo leaves it, also after the session was reopened."""
    (session.recipe_folder / DEMO / "assembly").mkdir(parents=True, exist_ok=True)
    (session.recipe_folder / DEMO / "assembly" / "sub").mkdir()                  # empty, made by hand, inside the folder the branch writes in
    (session.recipe_folder / "kept_empty").mkdir()                              # empty, elsewhere
    before = _tree(session.recipe_folder)
    line = session.branch("new_join", "T1:FastP", new_id="FastP_Quast", others=["Quast"])
    assert "folders" not in line                                                # nothing was made: the folder was there
    session.undo()
    assert _tree(session.recipe_folder) == before
    assert (session.recipe_folder / DEMO / "assembly" / "sub").is_dir() and (session.recipe_folder / "kept_empty").is_dir()
    session.redo()
    reopened = DraftStore(store.root).open(session.id)
    reopened.undo()
    assert _tree(reopened.recipe_folder) == before


def test_undo_removes_the_folder_the_change_made_but_not_the_one_it_found_beside_it(store):
    session = store.new("half", "Half")
    session.apply(AddKey(("data_schemas",), "A", minimal_schema({"id": "String"}, table_id="A")))
    session.apply(AddKey(("data_schemas",), "B", minimal_schema({"id": "String"}, table_id="B")))
    (session.recipe_folder / "half").mkdir()                                    # the recipe's folder is there (empty), `plots` and `assembly` are not
    before = _tree(session.recipe_folder)
    line = session.branch("new_join", "T1:A", new_id="AB", others=["B"])
    assert line["folders"] == ["half/assembly"]                                 # recorded: what the change made, nothing else
    session.undo()
    assert _tree(session.recipe_folder) == before and (session.recipe_folder / "half").is_dir()


def test_undo_of_a_branch_works_after_the_session_was_closed_and_opened_again(session, store):
    before = _tree(session.recipe_folder)
    session.branch("new_plot", "T2:res_clean", new_id="res_again", group="Quality Control")
    session.branch("copy_plot", "P:miaou", new_id="miaou_again")
    reopened = DraftStore(store.root).open(session.id)
    assert [c["n"] for c in reopened.changes()] == [1, 2]
    reopened.undo()
    reopened.undo()
    assert _tree(reopened.recipe_folder) == before


def test_undo_of_a_branch_is_refused_after_a_hand_edit_of_its_new_file_and_nothing_changes(session, store):
    session.branch("new_plot", "T1:FastP", new_id="by_hand", group="Quality Control")
    fragment = session.recipe_folder / DEMO / "plots" / "by_hand.yaml"
    fragment.write_text(fragment.read_text() + "# a note written by hand\n", encoding="utf-8")
    after_hand = _tree(session.recipe_folder)
    reopened = store.open(session.id)
    with pytest.raises(EditRefused, match="changed outside BLUEPRINT; undo stopped. Nothing was changed"):
        reopened.undo()
    assert _tree(reopened.recipe_folder) == after_hand and "by_hand" in reopened.recipe()[0]["analysis_groups"]["Quality Control"]["plots"]


def test_a_branch_that_a_place_does_not_offer_changes_nothing_and_is_not_in_the_journal(session):
    before = _tree(session.recipe_folder)
    for action, place, params in (("new_join", "T1:FastP_Quast_j", dict(new_id="j", others=["Bracken"])),           # a join reads source tables (J04)
                                  ("new_t3", "T1:ResFinder", dict(new_id="t3", label="L", steps=[HEAD])),         # D-1470: never at the end of a tier 1
                                  ("new_t2", "T2:res_clean", dict(new_id="t2", label="L", steps=[HEAD])),
                                  ("copy_plot", "T1:FastP", dict(new_id="p")),
                                  ("new_join", "T1:FastP", dict(new_id="FastP", others=["Quast"])),               # an id in use
                                  ("new_join", "T1:FastP", dict(new_id="fastp", others=["Quast"])),               # the same apart from capitals (N02)
                                  ("new_t2", "T1:FastP", dict(new_id="t2", label="", steps=[HEAD])),
                                  ("new_plot", "T1:FastP", dict(new_id="p", group="no such group"))):
        with pytest.raises(EditRefused):
            session.branch(action, place, **params)
    assert _tree(session.recipe_folder) == before and not session.can_undo() and session.changes() == []


def test_the_offers_of_the_session_are_those_of_its_recipe_as_it_reads_now(session):
    assert session.branch_offers("T2:res_clean")["new_t3"] is None and session.branch_offers("T1:ResFinder")["new_t3"] is not None
    session.apply(RemoveKey(("data_schemas", "ResFinder", "tier2", "res_clean")))
    with pytest.raises(EditRefused, match="cannot be drawn as a graph"):
        session.branch_offers("T2:res_clean")                                      # the plot that reads the place now reads nothing: no offer, with the reason


def test_a_named_t2_and_a_named_t3_are_written_by_a_branch_and_undone_in_turn(session):
    before = _tree(session.recipe_folder)
    line = session.branch("new_t2", "T1:MLST", new_id="mlst_clean", label="MLST cleaned", steps=[HEAD], why="a plot needs it")
    assert line["what"].startswith("branch from the end of MLST: new named T2 mlst_clean")
    assert set(line["files"]) == {f"{DEMO}.yaml", f"{DEMO}/wrangling/mlst_clean.yaml"}
    session.branch("new_t3", "T2:mlst_clean", new_id="mlst_final", label="MLST final", steps=[TAKE])
    raw, problems = session.recipe()
    assert problems == [] and raw["data_schemas"]["MLST"]["tier3"]["mlst_final"]["from"] == "mlst_clean"
    assert not _check(session).errors
    session.undo()
    session.undo()
    assert _tree(session.recipe_folder) == before


# -- a copy of a plot keeps the comments of its file; copied steps are one change that says what they are

def test_a_copy_of_a_plot_in_a_session_keeps_the_comments_of_the_plot_file(session):
    session.branch("new_plot", "T1:FastP", new_id="orig", group="Quality Control", mapping={"x": "v"})
    plot_file = session.recipe_folder / DEMO / "plots" / "orig.yaml"
    commented = "# why this plot exists\n" + plot_file.read_text(encoding="utf-8")
    plot_file.write_text(commented, encoding="utf-8")
    edit = session.branch_edit("copy_plot", "P:orig", new_id="miaou_text")
    change = session.change(edit)
    assert change.notes == ()                                                       # nothing is lost, nothing to say
    session.commit(change)
    copied = (session.recipe_folder / DEMO / "plots" / "miaou_text.yaml").read_text(encoding="utf-8")
    assert copied.startswith("# why this plot exists\n") and copied.count("(copy)") == 1
    assert plot_file.read_text(encoding="utf-8") == commented


def test_a_copy_of_an_inline_plot_says_that_comments_are_not_copied(store):
    session = store.new("inl", "Inline")
    session.apply(AddKey(("data_schemas",), "A", minimal_schema({"id": "String"}, table_id="A")))
    session.branch("new_plot", "T1:A", new_id="p1", group="g", group_label="G")          # written as a file; make an inline one by hand
    inline = {"ui_label": "Inline plot", "from": "A", "mapping": {"x": "id"}, "layers": [{"name": "plotnine_geom_bar"}]}
    session.apply(AddKey(("analysis_groups", "g", "plots"), "p2", inline))
    change = session.change(session.branch_edit("copy_plot", "P:p2", new_id="p3"))
    assert any("not copied" in n for n in change.notes)


def test_copy_steps_in_a_session_is_one_change_and_one_undo(session):
    before = _tree(session.recipe_folder)
    steps_before = session.recipe()[0]["data_schemas"]["MLST"]["tier1"]["steps"]
    change = session.change(session.copy_steps_edit("T1:MLST", "T1:Bracken"))
    assert any("repeated work" in n for n in change.notes)
    line = session.copy_steps("T1:MLST", "T1:Bracken", steps=[0, 2])
    assert line["what"] == "copy 2 steps from the tier 1 of MLST to the tier 1 of Bracken" and len(session.changes()) == 1
    assert session.recipe()[0]["data_schemas"]["Bracken"]["tier1"]["steps"] == [steps_before[0], steps_before[2]]
    session.undo()
    assert _tree(session.recipe_folder) == before
    # several steps into a tier that has steps: three inserts into one file, one journal line, one undo, byte-exact
    line = session.copy_steps("T1:ResFinder", "T1:MLST", steps=[0, 1, 2], at=1)
    assert line["n"] == 2 and len(session.recipe()[0]["data_schemas"]["MLST"]["tier1"]["steps"]) == len(steps_before) + 3
    session.undo()
    assert _tree(session.recipe_folder) == before


# -- the original, the zip, every offered branch in turn

def test_a_branch_never_writes_the_original(project, session):
    original = _tree(project)
    session.branch("new_join", "T1:FastP", new_id="J1", others=["Bracken"])
    session.branch("new_plot", "T2:res_clean", new_id="P1", group="Quality Control")
    session.copy_steps("T1:MLST", "T2:res_clean")
    session.undo()
    assert _tree(project) == original


def test_the_session_zip_carries_the_new_files_with_relative_paths_and_the_import_keeps_the_undo(session, store, tmp_path):
    session.branch("new_join", "T1:FastP", new_id="FastP_Quast", others=["Quast"])
    session.branch("copy_plot", "P:miaou", new_id="miaou_zip", group="Quality Control")
    target = store.export_session(session.id, tmp_path / "out" / "s.zip", include_data=True)
    with zipfile.ZipFile(target) as archive:
        names = archive.namelist()
        assert f"recipe/{DEMO}/assembly/FastP_Quast_assembly.yaml" in names and f"recipe/{DEMO}/plots/miaou_zip.yaml" in names
        for name in names:
            assert not name.startswith("/") and ".." not in name
            assert str(tmp_path) not in archive.read(name).decode("utf-8", errors="replace"), name
    copy = store.import_session(target).session
    assert _tree(copy.recipe_folder) == _tree(session.recipe_folder)
    copy.undo()
    copy.undo()
    assert not (copy.recipe_folder / DEMO / "assembly" / "FastP_Quast_assembly.yaml").exists() and "FastP_Quast" not in copy.recipe()[0]["joins"]
    assert "FastP_Quast" in session.recipe()[0]["joins"]                # never merged into the first session


def test_every_branch_the_demo_offers_in_turn_and_then_every_undo_gives_back_the_original_bytes(session):
    """The demo recipe, branched at every end of a tier it offers one action at (a join where a join is offered, a plot where a plot is, a copy at
    each plot of the first groups): every change reads, the check finds no error that the recipe did not have, and undoing them all in reverse gives
    the original bytes and folders."""
    original = _tree(session.recipe_folder)
    errors_before = {(p.code, p.path) for p in _check(session).errors}
    nodes = [n for n in build_graph(session.recipe()[0]).nodes() if not n.startswith("DS:")]
    done = 0
    for k, place in enumerate(nodes):
        offers = session.branch_offers(place)
        action = next((a for a in ("new_t3", "new_t2", "new_join", "new_plot", "copy_plot") if offers[a] is None), None)
        if action is None:
            continue
        name = f"extra_{k}"
        if action == "new_join":
            params = dict(new_id=name, others=rb.join_candidates(session.recipe()[0], place)[:1])
        elif action in ("new_t2", "new_t3"):
            params = dict(new_id=name, label=f"Extra {k}", steps=[HEAD])
        elif action == "new_plot":
            params = dict(new_id=name, group="Quality Control")
        else:
            params = dict(new_id=name)
        children_before = _children(session.recipe()[0])
        session.branch(action, place, **params)
        raw, problems = session.recipe()
        assert problems == [], (place, action)
        if action != "copy_plot":      # a copy is a sibling of the plot it copies
            assert len(_children(raw)[place]) == len(children_before[place]) + 1, (place, action)
        done += 1
    assert done >= 8
    assert {(p.code, p.path) for p in _check(session).errors} - errors_before == set()
    for _ in range(done):
        session.undo()
    assert _tree(session.recipe_folder) == original


def _check(session: DraftSession):
    from utils.recipe_check import check_recipe
    return check_recipe(session.recipe()[0], "build")


def test_the_journal_names_what_each_branch_did_in_plain_words(session):
    session.branch("new_plot", "T1:FastP", new_id="w1", group="Quality Control")
    session.branch("copy_plot", "P:miaou", new_id="w2")
    session.copy_steps("T1:MLST", "T1:Bracken", steps=[1])
    whats = [c["what"] for c in session.changes()]
    assert whats[0].startswith("branch from the end of FastP: new plot w1 in group Quality Control")
    assert whats[1].startswith("copy plot miaou as w2 in group")
    assert whats[2] == "copy 1 step from the tier 1 of MLST to the tier 1 of Bracken"
    assert all(c["origin"] == "form" for c in session.changes())
