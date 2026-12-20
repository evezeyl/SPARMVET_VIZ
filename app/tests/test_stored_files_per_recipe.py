"""PLOT-FILES-PER-RECIPE (D-0771; Eve, Q-008 point b): the hazards of two recipes that use the same table id and the same plot id in ONE folder of stored tables.

The stored tables of every recipe of a deployment live in one folder (`<app folder>/tables`); a file is named by the table (`<table>.parquet`, `<table>__T2.parquet`,
`<table>__T3_<plot>.parquet`). Her decision: the recipe id goes into the file name and into the clean-up at opening; plot ids stay as the author wrote them and two recipes
may use the same ones. She asked for the hazards to be tested first, "including functioning of recipe and recipe with audit steps ... no mixing ... include edge cases".

BUILT (D-0771, task PLOT-FILES-PER-RECIPE): the stored files carry the recipe id, `<recipe id>@<table>[__T2|__T3_<plot>].parquet` (the form is PROVISIONAL), through ONE helper
(`app.shared.build.tier1_path_for`, `tier2_path_for`, `tier3_path_for`). The tests below hold the hazards of two recipes in one folder; the last section holds the naming, the old files and the audit copy.

What these tests showed on the code before the build (verified by running):
- NO MIXING of results, today: two recipes with the same table id and the same plot id, built into one folder in turn and again, always give each its own rows (the stored file
  carries its key; a file of the other recipe has another key and is rebuilt, never served). These tests pass and must keep passing after the files carry the recipe id.
- WHAT WAS NOT RIGHT before the build (the two tests of the decided state, `xfail` until the recipe id was in the file name):
  the two recipes share the SAME file, so each opening of the other rebuilds it (the stored table is not kept per recipe), and the clean-up at the opening of one recipe removes
  the stored tier-3 file of the other recipe when it names a table of the same id and no plot of that id.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_stored_files_per_recipe.py -q
"""
import contextlib
import io
from pathlib import Path

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.opening_build import run_opening
from app.modules.orchestrator import DataOrchestrator
from utils.recipe_factory import minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema, write_recipe

KEEP = {"action": "modif_filter", "column": "v", "op": "ge", "value": 0, "na": "remove"}
SMALL = {"action": "modif_filter", "column": "v", "op": "lt", "value": 100, "na": "remove"}
BIG = {"action": "modif_filter", "column": "v", "op": "ge", "value": 100, "na": "remove"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class Two:
    """Two recipes `r1` and `r2` in one recipes folder, each with a table `A` (other data) and a plot, sharing ONE folder of stored tables."""

    def __init__(self, root: Path, plot_ids=("p", "p"), steps=((SMALL,), (BIG,))):
        self.root = root
        self.recipes, self.anchors, self.data = root / "recipes", root / "anchors", root / "data"
        for folder in (self.recipes, self.anchors, self.data):
            folder.mkdir()
        self.ids = ("r1", "r2")
        (self.data / "r1.tsv").write_text("sample_id\tv\ns1\t1\ns2\t2\ns3\t500\n")
        (self.data / "r2.tsv").write_text("sample_id\tv\ns7\t7\ns8\t800\n")
        for rid, plot_id, step in zip(self.ids, plot_ids, steps):
            schema = minimal_schema({"sample_id": "String", "v": "Float64"}, entity_key="sample_id", label=Path(str(self.data / f"{rid}.tsv")).stem)
            t2 = {"J_t2": minimal_named_place("T2", "J", [KEEP], "Second")}
            t3 = {f"{plot_id}_t3": minimal_named_place("T3", "J_t2", list(step), "Steps of the plot")}
            join = minimal_join(["A"], [], label="A", tier2=t2, tier3=t3)
            plot = minimal_plot(f"{plot_id}_t3", {"x": "sample_id"})
            write_recipe(self.recipes / f"{rid}.yaml", minimal_recipe(rid, schemas={"A": schema}, joins={"J": join}, plots={plot_id: plot}), data={"A": f"../data/{rid}.tsv"})
        self.orch = DataOrchestrator(self.recipes, example_base=root)

    def table(self, rid: str, plot_id: str = "p"):
        with contextlib.redirect_stdout(io.StringIO()):
            keys = self.orch.compute_data_analysis_recipe_keys(rid)
            lf = self.orch.materialize_plot_table(rid, plot_id, self.anchors, keys=keys)
        return lf.collect()

    def opening(self, rid: str):
        with contextlib.redirect_stdout(io.StringIO()):
            from utils.table_keys import load_data_analysis_recipe
            raw = load_data_analysis_recipe(self.recipes / f"{rid}.yaml").raw
            keys = self.orch.compute_data_analysis_recipe_keys(rid)
            return run_opening(self.orch, rid, raw, keys, self.anchors, draw=lambda plot_id, table: None)

    def files(self) -> list:
        return sorted(p.name for p in self.anchors.iterdir() if p.suffix == ".parquet")


R1_ROWS, R2_ROWS = ["s1", "s2"], ["s8"]    # what each recipe's own steps leave of its own data


def test_two_recipes_with_the_same_table_and_plot_id_never_mix_results_in_one_folder(tmp_path):
    two = Two(tmp_path)
    for _ in range(3):                                      # in turn and again: a file of the other recipe is rebuilt, never served
        assert two.table("r1")["sample_id"].to_list() == R1_ROWS
        assert two.table("r2")["sample_id"].to_list() == R2_ROWS


def test_an_opening_of_each_never_mixes_either_and_every_table_is_the_recipes_own(tmp_path):
    two = Two(tmp_path)
    assert two.opening("r1").ok and two.opening("r2").ok and two.opening("r1").ok
    assert two.table("r1")["sample_id"].to_list() == R1_ROWS and two.table("r2")["sample_id"].to_list() == R2_ROWS


def test_the_same_plot_id_with_other_steps_gives_each_recipe_its_own_steps(tmp_path):
    two = Two(tmp_path, steps=((KEEP,), (KEEP,)))           # same step: the rows differ only by the data
    assert two.table("r1")["sample_id"].to_list() == ["s1", "s2", "s3"] and two.table("r2")["sample_id"].to_list() == ["s7", "s8"]


def test_each_recipe_keeps_its_own_stored_files(tmp_path):
    two = Two(tmp_path)
    two.table("r1")
    first = set(two.files())
    two.table("r2")
    assert first <= set(two.files()) and len(two.files()) == 2 * len(first), "the files of r1 are still there and r2 has files of its own"


def test_the_clean_up_at_the_opening_of_one_recipe_leaves_the_stored_files_of_the_other(tmp_path):
    two = Two(tmp_path, plot_ids=("p", "q"))                # r1 has the plot p, r2 has a plot q on a table of the same id
    two.opening("r1")
    before = set(two.files())
    assert any("__T3_p" in name for name in before)
    result = two.opening("r2")
    assert result.ok and any("__T3_p" in name for name in two.files()), "the opening of r2 removed the tier-3 file of r1"


# ---------------------------------------------------------------------------------------------------------------------
# The naming, in one helper
# ---------------------------------------------------------------------------------------------------------------------


def test_the_helper_names_every_stored_file_with_the_recipe_id(tmp_path):
    from app.shared.build import tier1_path_for, tier2_path_for, tier3_path_for
    t1 = tier1_path_for(tmp_path, "r1", "A")
    assert t1.name == "r1@A.parquet" and tier2_path_for(t1, "c_t2").name == "r1@A__T2_c_t2.parquet" and tier3_path_for(tmp_path, "r1", "A", "p_t3").name == "r1@A__T3_p_t3.parquet"
    assert tier1_path_for(tmp_path, "r2", "A") != t1, "the same table id of two recipes is two files"


@pytest.mark.parametrize("recipe_id,table", [("r@1", "A"), ("r1", "A@B"), ("", "A"), ("r1", "")])
def test_an_id_that_could_make_two_pairs_one_name_is_refused_in_plain_words(tmp_path, recipe_id, table):
    from app.shared.build import tier1_path_for
    with pytest.raises(ValueError, match="cannot be used to name a stored table"):
        tier1_path_for(tmp_path, recipe_id, table)


def test_every_file_a_build_stores_is_named_with_its_recipe_and_nothing_else_is_in_the_folder(tmp_path):
    two = Two(tmp_path)
    two.opening("r1")
    two.opening("r2")
    assert two.files() and all(name.split("@")[0] in two.ids and "@J" in name for name in two.files()), two.files()


# ---------------------------------------------------------------------------------------------------------------------
# The files of the older naming (no recipe id in the name) are removed when they are found
# ---------------------------------------------------------------------------------------------------------------------


def _flat_file(folder: Path, name: str = "A.parquet") -> Path:
    """A stored table of the older naming: our footer key, no recipe id in its name."""
    import polars as pl
    path = folder / name
    pl.DataFrame({"x": [1]}).write_parquet(path, metadata={"sparmvet_decision_hash": "k", "sparmvet_tier1_key": "k"})
    return path


def test_the_opening_removes_the_stored_tables_of_the_older_naming_and_keeps_every_named_file_and_every_foreign_file(tmp_path):
    import polars as pl
    two = Two(tmp_path)
    old = [_flat_file(two.anchors, "A.parquet"), _flat_file(two.anchors, "A__T2.parquet"), _flat_file(two.anchors, "A__T3_p.parquet")]
    pl.DataFrame({"x": [1]}).write_parquet(two.anchors / "not_ours.parquet")          # no key of ours: not a stored table, left alone
    (two.anchors / "notes.txt").write_text("keep")
    result = two.opening("r1")
    assert result.ok and sorted(result.unnamed) == ["A.parquet", "A__T2.parquet", "A__T3_p.parquet"]
    assert not any(path.exists() for path in old)
    assert (two.anchors / "not_ours.parquet").exists() and (two.anchors / "notes.txt").exists()
    assert {"r1@J.parquet", "r1@J__T3_p_t3.parquet"} <= set(two.files())
    again = two.opening("r1")
    assert again.unnamed == [], "a second opening finds none"
    assert two.table("r1")["sample_id"].to_list() == R1_ROWS


def test_the_stored_tables_of_the_older_naming_are_removed_at_the_start_in_both_folders(tmp_path, monkeypatch):
    from transformer.anchor import remove_tables_without_separator
    folder = tmp_path / "tables"
    folder.mkdir()
    old, named = _flat_file(folder), _flat_file(folder, "r1@A.parquet")
    assert remove_tables_without_separator(folder, "@") == ["A.parquet"]
    assert not old.exists() and named.exists()
    assert remove_tables_without_separator(tmp_path / "missing_folder", "@") == []


# ---------------------------------------------------------------------------------------------------------------------
# The audit copy and the recipe itself never share a stored file; the audit copies of two recipes do not either
# ---------------------------------------------------------------------------------------------------------------------


def _audit(two: Two, rid: str, audit_dir: Path):
    from app.modules.audit_run import run_audit
    from utils.table_keys import load_data_analysis_recipe
    from utils.audit_copy import add_step, start_audit
    original = load_data_analysis_recipe(two.recipes / f"{rid}.yaml").raw
    audit = start_audit(original, "1a2b3c4d")
    add_step(audit, "T1:A", {"action": "modif_filter", "column": "v", "op": "lt", "value": 10, "na": "remove"}, "because")
    with contextlib.redirect_stdout(io.StringIO()):
        return run_audit(two.orch, rid, audit.recipe, two.anchors, audit_dir)


def test_an_audit_copy_and_its_recipe_never_share_a_stored_file_and_the_originals_are_not_touched(tmp_path):
    import hashlib
    two = Two(tmp_path)
    two.opening("r1")
    two.opening("r2")
    originals = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in two.anchors.glob("*.parquet")}
    audit_dir = tmp_path / "audit_tables"
    run = _audit(two, "r1", audit_dir)
    assert run.built_tables, "the step changes the table, so the copy builds its own"
    audit_names = sorted(p.name for p in audit_dir.glob("*.parquet"))
    assert audit_names and all(name.startswith("r1@") for name in audit_names), audit_names
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in two.anchors.glob("*.parquet")}
    assert {n: h for n, h in after.items() if n in originals} == originals, "the recipes' own stored files are byte-identical"
    assert all(n.startswith("r1@") for n in set(after) - set(originals)), "a table the run reads from the original (the source table the step sits on) is stored under the original's own name, never mixed"
    assert two.table("r2")["sample_id"].to_list() == R2_ROWS


def test_the_audit_copies_of_two_recipes_with_the_same_table_id_share_one_audit_folder_without_mixing(tmp_path):
    two = Two(tmp_path)
    two.opening("r1")
    two.opening("r2")
    audit_dir = tmp_path / "audit_tables"
    run1, run2 = _audit(two, "r1", audit_dir), _audit(two, "r2", audit_dir)
    names = sorted(p.name for p in audit_dir.glob("*.parquet"))
    assert any(n.startswith("r1@") for n in names) and any(n.startswith("r2@") for n in names), names
    import polars as pl
    assert pl.read_parquet(run1.places["T1:A"].path)["sample_id"].to_list() == ["s1", "s2"]
    assert pl.read_parquet(run2.places["T1:A"].path)["sample_id"].to_list() == ["s7"]
    run1_again = _audit(two, "r1", audit_dir)                          # the second recipe's run did not remove the first one's files
    assert run1_again.built_tables == []


# ---------------------------------------------------------------------------------------------------------------------
# HOME's reader of an audited plot (one `PlaceAudit`, one audit folder, as HOME has) on two recipes with the same plot id (D-0771, D-1168)
# ---------------------------------------------------------------------------------------------------------------------


def test_the_same_audit_step_at_the_shared_plot_id_of_two_recipes_gives_each_recipe_its_own_audited_plot_table(tmp_path):
    """HOME keeps ONE `PlaceAudit` with one audit folder for every recipe (`home_theater.py`, `get_app_folder("audit_tables")`). The same step (same id, same place `T3:p_t3`)
    in two recipes that both have a plot `p` gives each recipe its own audited table, in turn and again: the memo of the run is keyed by the recipe too (MUTATION P1: the recipe id
    left out of the signature of `PlaceAudit.run_of` makes the second recipe read the first one's run)."""
    from app.modules.audit_view import PlaceAudit
    from app.modules.session_manager import make_audit_step
    two = Two(tmp_path)
    two.opening("r1")
    two.opening("r2")
    audit = PlaceAudit(two.orch, two.anchors, tmp_path / "audit_tables")
    node = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "s1", "dtype": "String", "na": "keep"}, reason="resequenced", place="T3:p_t3",
                           started_from="subtab_p")
    with contextlib.redirect_stdout(io.StringIO()):
        for _ in range(2):
            assert audit.plot_lazy("r1", "p", [node]).collect()["sample_id"].to_list() == ["s2"], "r1: its own step removes s1 from its own rows"
            assert audit.plot_lazy("r2", "p", [node]).collect()["sample_id"].to_list() == R2_ROWS, "r2: the same step on its own rows (no s1 there)"
    assert two.table("r1")["sample_id"].to_list() == R1_ROWS and two.table("r2")["sample_id"].to_list() == R2_ROWS, "the originals are untouched"
