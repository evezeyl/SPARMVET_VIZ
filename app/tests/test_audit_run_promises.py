"""The promises of the audit run (`app/modules/audit_run.py`) that nothing held after the recipe format changed, written again for the `from:` form (task CLINE-LOST-PROMISES, part A).

All of these pin a promise (README: "pins a promise" or "pins today's wording or guess"):
- A1 an interrupted run leaves nothing in the audit folder: the docstring of `run_audit` ("A run that does not finish (a refused step, any error, an interrupt) leaves in the audit
  folder nothing that it built") and `_rollback`;
- A2 the audit folder that is the normal folder, lies inside it or holds it is refused (`run_audit`: "raises `AuditRunError` when the folders are the same or one lies inside the other
  (symlinks followed)"); a folder BESIDE the normal one with the same beginning of the name is not nested and runs;
- A3 a refused run keeps the tables a previous good run left (`_rollback`: "a file that was there before and was not touched stays");
- A4 a changed data file builds again exactly the audit tables it feeds (the key of a table holds the files it reads, ADR-101);
- A5 the run hands the plan of the ORIGINAL to the check of the copy (`integrity_errors`; LBFB step 0b: the plan is the plan of the recipe WITHOUT its audit steps);
- A6 for every shipped recipe a copy with no step builds nothing new (`run_audit`: "a table whose key in the copy EQUALS its key in the original is not rebuilt").

Mutation index (each seen failing, see the handoff): AR1 `run_audit` rolls back on `Exception` only; AR2 the nested-folder check is left out; AR2b the nested check is a string prefix test;
AR3 `_rollback` removes every file of the audit folder; AR4 the key of a table leaves its data file out; AR5 the check of the copy gets no plan; AR5b it gets the plan of the copy;
AR6 a copy with no step rebuilds every table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_run_promises.py -q
"""
import hashlib
from pathlib import Path
from unittest import mock

import pytest
import yaml

from app.modules import audit_run
from app.modules.audit_places import audit_copy_for
from app.modules.audit_run import BUILT, FROM_AUDIT_STORE, FROM_ORIGINAL, AuditRunError, run_audit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from app.tests.from_s5_world import DATA_M, DATA_T, FromWorld
from utils.audit_copy import start_audit
from utils.errors import SPARMVET_Error
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RETEST = RECIPES / "retest"
RECIPE_ID = "tiny"

# The recipes that exist to have their FILE refused (`testing/recipes/retest/EXPECTED_REFUSALS.yml`): the original itself cannot be built.
REFUSED_ON_PURPOSE = {"retest_broken_header", "retest_bad_select_column"}


def shipped_recipes() -> list:
    """(folder, recipe id) of every recipe the project ships for the tests: `testing/recipes` and its `retest` folder (a `*.data.yaml` file holds example data, it is no recipe)."""
    found = []
    for folder in (RECIPES, RETEST):
        for path in sorted(folder.glob("*.yaml")):
            if path.name.endswith(".data.yaml") or path.name.startswith("app_surveillance"):
                continue
            found.append((folder, path.stem))
    return found


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def node(place, column="sample_id", value="s1", node_id="step_a", op="ne"):
    """A filter step written at `place` (a fixed id: the same list makes the same copy again)."""
    return make_audit_step("filter_row", {"column": column, "op": op, "value": value, "na": "keep"}, reason="resequenced", node_id=node_id, place=place, started_from="subtab_p_join")


def drop_node(place, column, node_id="step_d"):
    return make_audit_step("drop_column", {"column": column}, reason="not needed", node_id=node_id, place=place, started_from="subtab_p_join")


BAD_AT_J3 = make_audit_step("filter_row", {"column": "no_such_column", "op": "eq", "value": "x", "na": "remove"}, reason="a mistake", node_id="step_bad", place="T3:j3", started_from="subtab_p_join")


class Run:
    """The world of `from_s5_world` (tables T and M, a join J of them, a named T2 j2, a named T3 j3, four plots) and the helpers to run copies of it."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.world = FromWorld(self.root / "world")
        self.audit_dir = self.root / "audit_anchors"
        self.raw = load_data_analysis_recipe(self.world.data_analysis_recipes_dir / "tiny.yaml").raw

    @property
    def orch(self) -> DataOrchestrator:
        return self.world.orch

    @property
    def anchors(self) -> Path:
        return self.world.anchors

    def copy(self, *nodes) -> dict:
        return audit_copy_for(self.raw, list(nodes)).recipe

    def run(self, *nodes, audit_dir=None):
        return run_audit(self.orch, RECIPE_ID, self.copy(*nodes), self.anchors, audit_dir or self.audit_dir)

    def audit_bytes(self, folder=None) -> dict:
        folder = Path(folder or self.audit_dir)
        return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()} if folder.is_dir() else {}

    def original_hashes(self) -> dict:
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(self.anchors.glob("*.parquet"))}

    def change_data(self, which: str, text: str) -> None:
        (self.world.data_file if which == "T" else self.world.data_dir / "M.tsv").write_text(text)
        clear_data_analysis_recipe_cache()


@pytest.fixture()
def run(tmp_path):
    return Run(tmp_path)


def tree(folder: Path) -> dict:
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(folder.rglob("*"))} if folder.exists() else {}


def sources(done) -> dict:
    return {nid: place.source for nid, place in done.places.items()}


def interrupt_the_build_of_the_copy(run):
    """`materialize_tier2` raises KeyboardInterrupt when it builds the COPY (a handed recipe); the original's tables are built as always. Returns (the patch, what was on disk then)."""
    real = run.orch.materialize_tier2
    seen = {}

    def interrupted(*args, **kwargs):
        if kwargs.get("loaded") is not None:
            seen["on_disk"] = sorted(p.name for p in run.audit_dir.glob("*.parquet"))
            raise KeyboardInterrupt
        return real(*args, **kwargs)
    return mock.patch.object(run.orch, "materialize_tier2", side_effect=interrupted), seen


# ---------------------------------------------------------------------------------------------------------------------
# A1. An interrupted run leaves nothing in the audit folder
# ---------------------------------------------------------------------------------------------------------------------

def test_an_interrupt_in_the_middle_of_a_build_leaves_nothing_in_the_audit_folder_it_created(run):
    first = run.run(node("T1:T", value="s5"), audit_dir=run.root / "warm_up")        # the original is stored by a first run, in another folder
    assert first.built_tables, "the control: the step does build tables, so there is something to leave behind"
    before = run.original_hashes()
    patch, seen = interrupt_the_build_of_the_copy(run)
    with patch:
        with pytest.raises(KeyboardInterrupt):
            run.run(node("T1:T", value="s4"))
    assert seen["on_disk"], "the interrupt came after a table of the copy was written: the test is not about an empty folder"
    assert not run.audit_dir.exists(), "the folder this run created is gone with what it built"
    assert run.original_hashes() == before, "the original's stored tables are byte for byte what they were"


def test_an_interrupt_keeps_what_a_previous_good_run_left_and_removes_only_what_it_built(run):
    run.run(node("T1:T", value="s5"))
    kept = run.audit_bytes()
    assert kept, "the control: the first run left tables"
    patch, _ = interrupt_the_build_of_the_copy(run)
    with patch:
        with pytest.raises(KeyboardInterrupt):
            run.run(node("T1:T", value="s5"), node("T1:M", value="s4", node_id="step_b"))
    left = run.audit_bytes()
    assert set(left) <= set(kept) and all(left[name] == kept[name] for name in left), "nothing new is left, nothing old is changed"
    assert "tiny@T.parquet" in left


def test_a_run_with_nothing_to_build_and_an_interrupt_creates_no_folder(run):
    """Edge: a copy with no step builds nothing (the original is stored first); an interrupt in it leaves no folder behind."""
    with mock.patch.object(run.orch, "materialize_tier1", side_effect=KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            run.run()
    assert not run.audit_dir.exists()


# ---------------------------------------------------------------------------------------------------------------------
# A2. The audit folder is never the normal folder, inside it, or holding it
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how, message", [
    ("same", "never in the folder of the original"),
    ("inside", "one inside the other"),
    ("holds", "one inside the other"),
    ("inside_by_symlink", "one inside the other"),
    ("same_by_symlink", "never in the folder of the original"),
    ("holds_by_symlink", "one inside the other"),
])
def test_an_audit_folder_that_is_the_normal_folder_or_nested_with_it_is_refused_and_nothing_is_built(run, tmp_path, how, message):
    run.run()                                                                       # the original is stored: its folder exists and holds tables
    anchors, outer = run.anchors, run.anchors.parent
    if how == "same":
        audit = anchors
    elif how == "inside":
        audit = anchors / "audit_inside"
    elif how == "holds":
        audit = outer
    elif how == "inside_by_symlink":
        (tmp_path / "alias").symlink_to(anchors, target_is_directory=True)
        audit = tmp_path / "alias" / "audit_inside"
    elif how == "same_by_symlink":
        (tmp_path / "alias").symlink_to(anchors, target_is_directory=True)
        audit = tmp_path / "alias"
    else:
        (tmp_path / "alias").symlink_to(outer, target_is_directory=True)
        audit = tmp_path / "alias"
    before_anchors, before_outer = tree(anchors), tree(outer)
    with pytest.raises(AuditRunError, match=message):
        run_audit(run.orch, RECIPE_ID, run.copy(node("T1:T", value="s4")), anchors, audit)
    assert tree(anchors) == before_anchors, "the normal folder is untouched"
    assert tree(outer) == before_outer, "nothing was created anywhere"


def test_a_folder_beside_the_normal_one_with_the_same_beginning_of_its_name_is_not_nested_and_runs(run):
    beside = run.anchors.parent / (run.anchors.name + "_audit")
    done = run.run(node("T1:T", value="s4"), audit_dir=beside)
    assert done.places["T1:T"].source == BUILT and (beside / "tiny@T.parquet").exists()


# ---------------------------------------------------------------------------------------------------------------------
# A3. A refused run keeps the tables a previous good run left
# ---------------------------------------------------------------------------------------------------------------------

def test_a_refused_run_keeps_the_tables_a_previous_good_run_left_and_removes_only_its_own(run):
    good = (node("T1:T", value="s5"),)
    first = run.run(*good)
    kept = run.audit_bytes()
    table_j_then = first.place_lazy("T1:J").collect()
    assert sorted(kept) == ["tiny@J.parquet", "tiny@J__T2_j2.parquet", "tiny@T.parquet"], "the control: the good run left the tables of T, J and j2"
    before = run.original_hashes()
    with pytest.raises(AuditRunError) as caught:
        run.run(*good, node("T1:M", value="s4", node_id="step_b"), BAD_AT_J3)
    assert caught.value.place == "T3:j3" and caught.value.step_id.startswith("audit_") and caught.value.step_id.endswith("_3"), "the third step of the copy, at the named T3, is the one named"
    left = run.audit_bytes()
    assert "tiny@M.parquet" not in left, "the table this run built (M, a new key) is gone"
    assert set(left) <= set(kept), "nothing new is left"
    assert left["tiny@T.parquet"] == kept["tiny@T.parquet"], "the table the run only read is still there, byte for byte"
    assert run.original_hashes() == before
    again = run.run(*good)
    assert again.place_lazy("T1:J").collect().equals(table_j_then), "what the refused run replaced under the same name went with it: it is built again, never served stale"


def test_a_refused_run_that_built_nothing_new_changes_nothing_in_the_audit_folder(run):
    good = (node("T1:T", value="s5"),)
    run.run(*good)
    before, kept = tree(run.audit_dir), run.audit_bytes()
    with pytest.raises(AuditRunError):
        run.run(*good, BAD_AT_J3)
    assert tree(run.audit_dir) == before and run.audit_bytes() == kept, "same files, same sizes, same modification times"


def test_a_refused_run_with_no_earlier_run_leaves_no_audit_folder(run):
    """Edge: nothing was there before, so nothing is there after (the folder the run made is removed)."""
    with pytest.raises(AuditRunError):
        run.run(node("T1:T", value="s5"), BAD_AT_J3)
    assert not run.audit_dir.exists()


# ---------------------------------------------------------------------------------------------------------------------
# A4. A changed data file builds again exactly the audit tables it feeds, and no others
# ---------------------------------------------------------------------------------------------------------------------

def without_completion(run) -> None:
    """Take the tables out of the completion of the ids (D-0613: tables that take part read the files of ALL that take part): then a table reads its own files only."""
    path = run.world.data_analysis_recipes_dir / "tiny.yaml"
    written = yaml.safe_load(path.read_text())
    for table in written["data_schemas"].values():
        table.pop("completion", None)
        for field in table["input_fields"].values():
            field.pop("is_entity_id", None)
    path.write_text(yaml.safe_dump(written, sort_keys=False))
    clear_data_analysis_recipe_cache()
    run.raw = load_data_analysis_recipe(path).raw


STEPS = (node("T1:T", value="s5"), node("T1:M", value="s5", node_id="step_b"))
ALL_BUILT = {"T1:T": BUILT, "T1:M": BUILT, "T1:J": BUILT, "T2:j2": BUILT}


def test_a_changed_file_of_m_builds_again_m_and_what_reads_it_and_no_other_audit_table(run):
    without_completion(run)
    first = run.run(*STEPS)
    assert sources(first) == ALL_BUILT, "the control: the copy has four tables of its own"
    kept = run.audit_bytes()
    run.change_data("M", DATA_M + "s6\tz\n")
    second = run.run(*STEPS)
    assert sources(second) == {**ALL_BUILT, "T1:T": FROM_AUDIT_STORE}, "T does not read M.tsv: its stored audit table is served"
    assert run.audit_bytes()["tiny@T.parquet"] == kept["tiny@T.parquet"], "the table of T was not written again"
    assert "s6" in second.place_lazy("T1:M").collect()["sample_id"].to_list(), "the table of M is the table of the new file"


def test_a_changed_file_of_t_builds_again_t_and_what_reads_it_and_not_m(run):
    without_completion(run)
    run.run(*STEPS)
    kept = run.audit_bytes()
    run.change_data("T", DATA_T + "s6\tB\t1\n")
    second = run.run(*STEPS)
    assert sources(second) == {**ALL_BUILT, "T1:M": FROM_AUDIT_STORE}
    assert run.audit_bytes()["tiny@M.parquet"] == kept["tiny@M.parquet"]
    assert "s6" in second.place_lazy("T1:T").collect()["sample_id"].to_list()


def test_tables_that_take_part_in_the_completion_of_the_ids_read_each_others_files_so_the_change_of_one_file_builds_all_of_them_again(run):
    """The same change as the test above, on the recipe as shipped (T and M take part in the completion of the ids, D-0613): a table reads the files of every table that takes part."""
    run.run(*STEPS)
    run.change_data("M", DATA_M + "s6\tz\n")
    assert sources(run.run(*STEPS)) == ALL_BUILT


def test_a_file_written_again_with_the_same_text_builds_nothing_again(run):
    """Edge: nothing changed in content, so nothing is built again (the key is of the content of the file)."""
    run.run(*STEPS)
    run.change_data("T", DATA_T)
    run.change_data("M", DATA_M)
    assert sources(run.run(*STEPS)) == {**{n: FROM_AUDIT_STORE for n in ALL_BUILT}}


# ---------------------------------------------------------------------------------------------------------------------
# A5. The run hands the plan of the ORIGINAL to the check of the copy
# ---------------------------------------------------------------------------------------------------------------------

def test_the_run_hands_the_plan_of_the_original_and_not_of_the_copy_to_the_check_of_the_copy(run):
    copy = run.copy(node("T1:T", value="s5"))
    given = []
    real = audit_run.integrity_errors

    def watching(audit_recipe, original_recipe, plans=None):
        given.append((audit_recipe, original_recipe, plans))
        return real(audit_recipe, original_recipe, plans)

    with mock.patch.object(audit_run, "integrity_errors", side_effect=watching):
        run_audit(run.orch, RECIPE_ID, copy, run.anchors, run.audit_dir)
    assert len(given) == 1
    audit_recipe, original_recipe, plans = given[0]
    assert plans is not None, "a check with no plan reads only the names the recipe declares"
    original = load_data_analysis_recipe(run.world.data_analysis_recipes_dir / "tiny.yaml")
    expected = compose_plan_book(run.orch, RECIPE_ID, original)
    graph = build_graph(original.raw)
    keys = [(nid, k) for nid in graph.nodes() for k in range(len(graph.node(nid).steps) + 1)]
    assert keys and all(plans.has(*key) and plans.get(*key) == expected.get(*key) for key in keys), "the same plan, place by place, as the plan composed for the original"
    assert not plans.has("T1:T", len(graph.node("T1:T").steps) + 1), "the book has no entry for the audit step: it is the book of the recipe WITHOUT its audit steps"
    assert audit_recipe is copy and original_recipe == original.raw


def test_a_copy_made_by_hand_that_drops_the_key_of_a_join_is_refused_by_the_run_before_anything_is_built(run):
    """A copy written by hand (no `add_step`) with a drop of the column the join reads. (That the plan decides the answer where the recipe alone cannot is proved in
    `test_plan_reaches_every_caller.py`; here the world has no step the recipe cannot read.)"""
    copy = start_audit(run.raw, "1a2b3c4d")
    copy.recipe["data_schemas"]["T"]["tier1"]["steps"].append({"id": "audit_1a2b3c4d_1", "action": "polars_drop", "columns": ["sample_id"], "comment": "by hand"})
    with pytest.raises(AuditRunError) as caught:
        run_audit(run.orch, RECIPE_ID, copy.recipe, run.anchors, run.audit_dir)
    text = str(caught.value)
    assert "not the original plus audit steps" in text and "sample_id" in text and "join" in text, text
    assert not run.audit_dir.exists(), "refused before anything was built"


# ---------------------------------------------------------------------------------------------------------------------
# A6. For every shipped recipe a copy with no step builds nothing new
# ---------------------------------------------------------------------------------------------------------------------

def test_the_list_of_shipped_recipes_is_not_empty_and_holds_the_known_ones():
    names = [recipe_id for _, recipe_id in shipped_recipes()]
    assert names and len(set(names)) == len(names), "the folders hold recipes, each name once"
    with_data = {p.name[: -len(".data.yaml")] for folder in (RECIPES, RETEST) for p in folder.glob("*.data.yaml") if not p.name.startswith("app_surveillance")}
    assert with_data and with_data <= set(names), "every recipe that has a file of example data beside it is in the list (read from the folders, not a number)"
    assert REFUSED_ON_PURPOSE <= set(names)


@pytest.mark.parametrize("folder, recipe_id", shipped_recipes(), ids=[recipe_id for _, recipe_id in shipped_recipes()])
def test_a_copy_with_no_step_builds_nothing_new_for_every_shipped_recipe(tmp_path, folder, recipe_id):
    orch = DataOrchestrator(folder)
    original = load_data_analysis_recipe(folder / f"{recipe_id}.yaml")
    graph = build_graph(original.raw)
    anchors, audit_dir = tmp_path / "anchors", tmp_path / "audit"
    copy = start_audit(original.raw, "1a2b3c4d").recipe
    if recipe_id in REFUSED_ON_PURPOSE:
        # A fault of the recipe at a place no audit step needs does not stop the audit of the copy (the decision of c8964abfc): the copy with no step builds and writes nothing, and the
        # faulty original itself is still refused where it is built: said, never a table served.
        done = run_audit(orch, recipe_id, copy, anchors, audit_dir)
        assert done.built_tables == [] and not audit_dir.exists() or not any(audit_dir.rglob("*.parquet")), "no table was written in the audit's folder"
        with pytest.raises(SPARMVET_Error):
            orch.materialize_plot_table(recipe_id, next(iter(graph.plots())), anchors)
        return
    done = run_audit(orch, recipe_id, copy, anchors, audit_dir)
    tables = [nid for nid in graph.nodes() if graph.node(nid).kind == "T1"]
    assert tables and all(nid in done.places for nid in tables), "an empty result proves nothing: every table of the recipe is in the run"
    assert done.built_tables == [] and done.affected_plots == []
    assert {place.source for place in done.places.values()} <= {FROM_ORIGINAL, "none"}, {nid: p.source for nid, p in done.places.items()}
    assert sorted(done.plots) == sorted(graph.plots()) and all(plot.reused and not plot.affected for plot in done.plots.values())
    assert not audit_dir.exists() or not any(audit_dir.rglob("*.parquet")), "no table was written in the audit's folder"
    assert any(anchors.glob("*.parquet")), "the original was stored first, as the app does"
