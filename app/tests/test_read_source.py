"""The Source reader: one source table of a recipe as the ingestion reads it, before any tier-1 step (D-0310, HOME design: Source).

`DataOrchestrator.read_source` is lazy, writes nothing, touches no key, and is the SAME read the tier-1 build uses (`app.shared.build.read_plain`, under `read_table` and `ingredient_parts`).
`utils.recipe_graph.source_tables_of_plot` lists the source tables that feed a plot, from the recipe graph.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_read_source.py -q
"""
import contextlib
import io
import json
import os
from pathlib import Path

import polars as pl
from app.tests.example_data_templates import has_example_data
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.orchestrator import DataOrchestrator
from ingestion.ingestor import ingest
from app.tests.test_cache_chain import FILTER_A, World, bump
from utils.errors import DataAnalysisRecipeError, IngestionError
from utils.recipe_graph import RecipeGraphError, build_graph, source_tables_of_plot, source_tables_of_table

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _tree(folder: Path) -> set:
    return {str(p.relative_to(folder)) for p in folder.rglob("*")} if folder.exists() else set()


# The recipes that must load and draw as a graph. A recipe that drops out fails the test (it is not skipped). A recipe that is expected not
# to draw would be named in EXPECTED_NOT_TO_DRAW with its reason; none is today.
SHIPPED = ["1_test_data_ST22_dummy", "3_test_no_joins", "cgmlst_hamming", "figshare_integration", "stress_test_master"]
EXPECTED_NOT_TO_DRAW: dict[str, str] = {}


def _shipped():
    return [r for r in SHIPPED if has_example_data(RECIPES / f"{r}.yaml")]      # no example data, no source table to read (D-1022)


# -- the shipped recipes -----------------------------------------------------------------------

def test_the_pinned_shipped_recipes_are_exactly_the_recipes_of_the_folder_that_load_and_draw():
    on_disk = sorted(p.stem for p in RECIPES.glob("*.yaml") if not p.name.endswith(".data.yaml"))      # an example-data file (`<id>.data.yaml`, D-1022) is not a recipe
    assert sorted(SHIPPED + list(EXPECTED_NOT_TO_DRAW)) == on_disk, "a recipe was added or removed: update SHIPPED"
    for recipe_id in SHIPPED:
        with contextlib.redirect_stdout(io.StringIO()):
            raw = load_data_analysis_recipe(RECIPES / f"{recipe_id}.yaml").raw
            build_graph(raw)


@pytest.mark.parametrize("recipe_id", _shipped())
def test_every_plot_of_a_shipped_recipe_has_readable_source_tables_equal_to_the_ingestion(recipe_id):
    orch = DataOrchestrator(RECIPES, example_base=ROOT)
    with contextlib.redirect_stdout(io.StringIO()):
        raw = load_data_analysis_recipe(RECIPES / f"{recipe_id}.yaml").raw
        graph = build_graph(raw)
        schemas = orch.dataset_schemas(recipe_id)
        for plot in graph.plots():
            listed = source_tables_of_plot(graph, plot)
            assert listed, f"{recipe_id}: plot {plot} lists no source table"
            assert len(listed) == len(set(listed))
            for table in listed:
                got = orch.read_source(recipe_id, table).collect()
                located = orch.locate_dataset_file(recipe_id, table, schemas[table])
                expected = ingest(located, table, schemas[table]).collect()
                assert got.columns == expected.columns and got.dtypes == expected.dtypes
                assert got.equals(expected)


# -- Source against T1 --------------------------------------------------------------------------

def test_a_table_without_tier1_steps_has_a_source_equal_to_its_t1_apart_from_the_marker_of_the_completion(tmp_path):
    """The Source view shows the file as read; T1 is the same table with the marker column of the completion of the ids (here no id is added: the table is complete)."""
    world = World(tmp_path)
    src = world.orch.read_source("tiny", "T").collect()
    t1 = world.orch.materialize_tier1("tiny", "T", world.anchor.with_name("T.parquet")).collect()
    assert t1.columns == src.columns + ["not_in_original_data"] and t1["not_in_original_data"].to_list() == [False] * 3
    t1 = t1.drop("not_in_original_data")
    assert src.equals(t1) and src.dtypes == t1.dtypes and src.columns == t1.columns
    assert src.rows() == [("s1", "A"), ("s2", "A"), ("s3", "B")]


def test_a_table_with_tier1_steps_that_change_it_differs_from_its_source(tmp_path):
    world = World(tmp_path)
    world.write_data_analysis_recipe(wrangling_tier1=[FILTER_A])
    src = world.orch.read_source("tiny", "T").collect()
    t1 = world.orch.materialize_tier1("tiny", "T", world.anchor.with_name("T.parquet")).collect()
    assert src.height == 3 and t1.height == 2
    assert set(src["group"]) == {"A", "B"}


def test_source_keeps_the_declared_type(tmp_path):
    world = World(tmp_path)
    assert world.orch.read_source("tiny", "T").collect_schema()["group"] == pl.Categorical
    world.write_data_analysis_recipe(group_type="String")
    clear_data_analysis_recipe_cache()
    assert world.orch.read_source("tiny", "T").collect_schema()["group"] == pl.String


def test_the_returned_frame_is_a_lazy_scan_of_the_file_not_a_collected_table(tmp_path):
    world = World(tmp_path)
    frame = world.orch.read_source("tiny", "T")
    plan = frame.explain()
    assert "SCAN" in plan and "T.tsv" in plan
    assert "DF [" not in plan                      # the plan of an eagerly collected frame
    assert "DF [" in frame.collect().lazy().explain()   # the check can tell the two apart


def test_the_call_validates_the_file_before_any_collect(tmp_path):
    world = World(tmp_path)
    world.write_data("sample_id\tother\ns1\tA\n")
    with pytest.raises(IngestionError):
        world.orch.read_source("tiny", "T")   # no .collect()


# -- the plain errors and edge cases ------------------------------------------------------------

def test_an_unknown_table_id_fails_and_names_it_and_the_known_ones(tmp_path):
    world = World(tmp_path)
    with pytest.raises(DataAnalysisRecipeError, match="No_Such.*Known: T"):
        world.orch.read_source("tiny", "No_Such")


def test_an_unknown_recipe_fails(tmp_path):
    world = World(tmp_path)
    with pytest.raises(FileNotFoundError, match="nothing"):
        world.orch.read_source("nothing", "T")


def test_a_missing_file_fails_like_the_tier1_build_and_names_the_table(tmp_path):
    world = World(tmp_path)
    world.data_file.unlink()
    with pytest.raises(IngestionError, match="Source table 'T' could not be read.*T.tsv"):
        world.orch.read_source("tiny", "T").collect()
    with pytest.raises(IngestionError, match="Dataset 'T' could not be loaded"):
        world.orch.materialize_tier1("tiny", "T", world.anchor.with_name("T.parquet"))


def test_an_empty_file_gives_an_error_or_an_empty_table_the_same_as_the_tier1_build(tmp_path):
    world = World(tmp_path)
    world.write_data("")
    try:
        got = world.orch.read_source("tiny", "T").collect()
        outcome = ("table", got.height)
    except Exception as exc:  # noqa: BLE001
        outcome = ("error", type(exc).__name__)
    try:
        t1 = world.orch.materialize_tier1("tiny", "T", world.anchor.with_name("T.parquet")).collect()
        expected = ("table", t1.height)
    except Exception as exc:  # noqa: BLE001
        expected = ("error", type(exc).__name__)
    assert outcome == expected


def test_a_file_with_only_the_header_gives_an_empty_table_with_the_declared_types(tmp_path):
    world = World(tmp_path)
    world.write_data("sample_id\tgroup\n")
    src = world.orch.read_source("tiny", "T").collect()
    assert src.height == 0 and src.columns == ["sample_id", "group"] and src.dtypes == [pl.Categorical, pl.Categorical]


def test_a_missing_declared_column_fails_with_a_plain_error(tmp_path):
    world = World(tmp_path)
    world.write_data("sample_id\tother\ns1\tA\n")
    with pytest.raises(IngestionError, match=r"Source table 'T' could not be read.*group"):
        world.orch.read_source("tiny", "T").collect()


def test_a_value_that_does_not_fit_its_declared_type_fails_and_names_the_table_and_the_column(tmp_path):
    world = World(tmp_path)
    world.write_data_analysis_recipe(group_type="Int64")
    clear_data_analysis_recipe_cache()
    with pytest.raises(IngestionError, match=r"Source table 'T' could not be read.*group"):
        world.orch.read_source("tiny", "T").collect()


# -- it writes nothing and moves no key -----------------------------------------------------------

def test_reading_source_writes_no_file_and_changes_no_key(tmp_path):
    world = World(tmp_path)
    before_keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    before_tree = _tree(tmp_path)
    world.orch.read_source("tiny", "T").collect()
    assert _tree(tmp_path) == before_tree
    after = world.orch.compute_data_analysis_recipe_keys("tiny")
    assert after == before_keys


def test_reading_the_shipped_sources_leaves_the_keys_of_the_recipes_as_they_were():
    orch = DataOrchestrator(RECIPES, example_base=ROOT)
    for recipe_id in _shipped():
        with contextlib.redirect_stdout(io.StringIO()):
            before = orch.compute_data_analysis_recipe_keys(recipe_id)
            for table in orch.dataset_schemas(recipe_id):
                try:
                    orch.read_source(recipe_id, table).collect()
                except Exception:  # noqa: BLE001 - a table the tier-1 build cannot read either
                    pass
            assert orch.compute_data_analysis_recipe_keys(recipe_id) == before


# -- a pinned recipe, the import folder, by_dataset_id --------------------------------------------

def _pinned(world, mutate):
    """A pinned recipe made from the one on disk, changed by `mutate`; the file on disk is not changed.

    It is a recipe HANDED to the reader (the engine reads that text, not the file), NOT an audit copy: an audit copy may only add audit steps, and `read_source`
    holds an audit copy to that (see `test_a_source_read_through_an_audit_copy_goes_through_the_guard_of_the_builds`). These tests are about pinning, which
    changes the source path or the tables, so the handed recipe is not marked as an audit copy."""
    import copy
    import dataclasses
    from types import SimpleNamespace
    original = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    raw = copy.deepcopy(dict(original.raw))
    mutate(raw)
    return dataclasses.replace(original, config=SimpleNamespace(raw_config=raw, loaded_files=()))


def _audit_copy(world, *steps):
    """A real audit copy (`utils.audit_copy`) of the recipe on disk, as `loaded_from_resolved` hands it to the engine."""
    from utils.table_keys import loaded_from_resolved
    from utils.audit_copy import add_step, start_audit
    original = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    audit = start_audit(original.raw, "1a2b3c4d")
    for place, step in steps:
        add_step(audit, place, step, "because")
    return audit, loaded_from_resolved(original, audit.recipe)


def test_a_pinned_recipe_with_other_declarations_gives_the_table_of_the_pinned_text_from_the_same_file(tmp_path):
    """W5 (D-0967): a recipe names no data file, so a pinned text changes how the file is read, never which file is read."""
    world = World(tmp_path)
    pinned = _pinned(world, lambda raw: raw["data_schemas"]["T"].update(null_values=["A"]))
    assert world.orch.read_source("tiny", "T", loaded=pinned).collect()["group"].to_list() == [None, None, "B"]
    assert world.orch.read_source("tiny", "T").collect()["group"].to_list() == ["A", "A", "B"]   # the recipe on disk is unchanged


def test_a_pinned_recipe_can_hold_a_table_the_file_on_disk_does_not_have(tmp_path):
    world = World(tmp_path)
    extra = tmp_path / "extra.tsv"
    extra.write_text("sample_id\tgroup\nq1\tA\n")

    def add(raw):
        raw["data_schemas"]["X"] = dict(raw["data_schemas"]["T"])
    # the example-data file names the file of X (W5: the recipe names none, D-0967)
    world.orch.example_base = world.data_dir.parent
    (world.data_analysis_recipes_dir / "tiny.data.yaml").write_text(f"recipe_id: tiny\ntables:\n  T: {{path: ../data/T.tsv}}\n  X: {{path: ../{extra.relative_to(world.data_dir.parent).as_posix()}}}\n")
    pinned = _pinned(world, add)
    assert world.orch.read_source("tiny", "X", loaded=pinned).collect().rows() == [("q1", "A")]
    with pytest.raises(DataAnalysisRecipeError, match="No source table 'X'"):
        world.orch.read_source("tiny", "X")


def test_a_pinned_recipe_does_not_need_a_recipe_file_on_disk(tmp_path):
    world = World(tmp_path)
    pinned = _pinned(world, lambda raw: None)
    (world.data_analysis_recipes_dir / "tiny.yaml").unlink()
    assert world.orch.read_source("tiny", "T", loaded=pinned).collect().height == 3
    with pytest.raises(FileNotFoundError):
        world.orch.read_source("tiny", "T")


def test_an_unknown_table_in_a_pinned_recipe_gives_the_plain_error(tmp_path):
    world = World(tmp_path)
    pinned = _pinned(world, lambda raw: raw["data_schemas"].pop("T") and None)
    with pytest.raises(DataAnalysisRecipeError, match="No source table 'T'.*Known: none"):
        world.orch.read_source("tiny", "T", loaded=pinned)


def test_a_table_not_in_the_import_folder_fails_and_raw_data_is_never_read(tmp_path):
    world = World(tmp_path)
    imports = tmp_path / "imports"
    (imports / "tiny" / "data").mkdir(parents=True)
    orch = DataOrchestrator(world.data_analysis_recipes_dir, example_base=tmp_path, imports_dir=imports)
    assert world.data_file.exists()   # the example-data file names a file for T that exists
    with pytest.raises(IngestionError, match="has no file in the data folder of the import of 'tiny'") as caught:
        orch.read_source("tiny", "T")
    assert "Source table 'T' could not be read" in str(caught.value)
    (imports / "tiny" / "data" / "T.tsv").write_text("sample_id\tgroup\nonly\tA\n")
    assert orch.read_source("tiny", "T").collect().rows() == [("only", "A")]   # now the import's file, not the example data's


# -- the source tables of a plot: the graph ------------------------------------------------------

def _schema(cols):
    return {"source": {"type": "local_tsv"}, "input_fields": {c: {"type": "String"} for c in cols}, "tier1": {"steps": []}}


def _plot(target):
    return {"target_dataset": target, "mapping": {"x": "id"}, "layers": [{"name": "geom_bar", "params": {}}]}


def _recipe(joins, plots):
    return {"id": "r", "data_schemas": {"A": _schema(["id"]), "B": _schema(["id"]), "C": _schema(["id"])},
            "joins": joins, "analysis_groups": {"g": {"plots": plots}}}


def test_a_join_lists_both_source_tables_a_table_used_twice_once_and_a_direct_plot_its_table():
    join = lambda *names: {"ingredients": [{"dataset_id": n} for n in names], "tier1": {"steps": []}}
    graph = build_graph(_recipe({"J": join("A", "B"), "K": join("A", "B", "C")},
                                {"pj": _plot("J"), "pa": _plot("A"), "pk": _plot("K")}))
    assert source_tables_of_plot(graph, "pj") == ["A", "B"]
    assert source_tables_of_plot(graph, "pa") == ["A"]
    assert source_tables_of_plot(graph, "pk") == ["A", "B", "C"]
    assert source_tables_of_table(graph, "J") == ["A", "B"]
    assert source_tables_of_table(graph, "B") == ["B"]


def test_a_table_reached_through_two_paths_is_listed_once():
    join = lambda *names: {"ingredients": [{"dataset_id": n} for n in names], "tier1": {"steps": []}}
    graph = build_graph(_recipe({"J": join("A", "B"), "K": join("J", "A")}, {"p": _plot("K")}))
    assert source_tables_of_plot(graph, "p") == ["A", "B"]


def test_the_list_follows_the_graph_order_not_the_order_the_ingredients_are_written_in():
    """Graph order: the order the tables are declared in `data_schemas` (a table after those it depends on)."""
    join = lambda *names: {"ingredients": [{"dataset_id": n} for n in names], "tier1": {"steps": []}}
    ab = build_graph(_recipe({"J": join("A", "B")}, {"p": _plot("J")}))
    ba = build_graph(_recipe({"J": join("B", "A")}, {"p": _plot("J")}))
    assert source_tables_of_plot(ab, "p") == source_tables_of_plot(ba, "p") == ["A", "B"]
    reordered = _recipe({"J": join("A", "B")}, {"p": _plot("J")})
    reordered["data_schemas"] = {k: reordered["data_schemas"][k] for k in ("C", "B", "A")}
    assert source_tables_of_plot(build_graph(reordered), "p") == ["B", "A"]


def test_an_unknown_plot_or_table_fails_with_a_plain_message():
    graph = build_graph(_recipe({}, {"p": _plot("A")}))
    with pytest.raises(KeyError, match="The recipe has no plot 'nope'"):
        source_tables_of_plot(graph, "nope")
    with pytest.raises(KeyError, match="The recipe has no table or join 'nope'"):
        source_tables_of_table(graph, "nope")
    with pytest.raises(KeyError, match="no table or join 'p'"):
        source_tables_of_table(graph, "p")   # a plot id is not a table id
    with pytest.raises(KeyError, match="no plot 'A'"):
        source_tables_of_plot(graph, "A")


def test_a_plot_with_no_target_table_makes_the_whole_graph_fail_so_no_list_is_given():
    # build_graph refuses the recipe (RecipeGraphError); the lister never sees such a plot. What the Source view should show
    # for a recipe that cannot be drawn is NOT decided: reported to the coordinator.
    bad = _recipe({}, {"p": {"mapping": {"x": "id"}, "layers": []}})
    with pytest.raises(RecipeGraphError, match="no target_dataset"):
        build_graph(bad)


def test_a_source_read_through_an_audit_copy_goes_through_the_guard_of_the_builds(tmp_path):
    """`read_source(..., loaded=copy)` asks `refuse_audit_steps_outside_an_audit` first, as `materialize_tier1/2/3` do: a sound copy (the original plus audit steps)
    is read (the source table has no tier-1 step applied, so an audit step changes nothing of it); a copy that is not sound is refused with the plain error and
    nothing is read; a recipe that is not an audit copy but holds an `audit_steps` list is refused too."""
    from types import SimpleNamespace
    import dataclasses
    world = World(tmp_path)
    audit, sound = _audit_copy(world, ("T1:C", FILTER_A))
    assert world.orch.read_source("tiny", "T", loaded=sound).collect().height == 3
    broken = audit.recipe
    broken["data_schemas"]["T"]["tier1"]["steps"].append({"action": "polars_drop", "columns": ["group"]})
    from utils.table_keys import loaded_from_resolved
    with pytest.raises(DataAnalysisRecipeError, match="not the original plus sound audit steps"):
        world.orch.read_source("tiny", "T", loaded=loaded_from_resolved(load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml"), broken))
    unsound = _audit_copy(world, ("T1:C", FILTER_A))[1]
    ordinary = dataclasses.replace(unsound, config=SimpleNamespace(raw_config=unsound.raw, loaded_files=()))
    with pytest.raises(DataAnalysisRecipeError, match="only an audit recipe has audit steps"):
        world.orch.read_source("tiny", "T", loaded=ordinary)



def test_the_verdict_on_an_audit_copy_follows_its_content_not_the_object(tmp_path):
    """The guard's answer is kept per copy, keyed on the content it judged: the SAME object, changed by hand after it passed, is judged again. A sound copy passes;
    after a hand-appended audit step of an action an audit may not use, and after an injected author step, the same object is refused with the plain sentence; put back, it passes again.
    ADAPTED (D-0358): the first change was a `polars_drop` of the key column at the join C; a key is refused by PLACE now and nothing reads it after C, so the hand-made step is a `polars_sort`."""
    world = World(tmp_path)
    audit, sound = _audit_copy(world, ("T1:C", FILTER_A))
    assert world.orch.read_source("tiny", "T", loaded=sound).collect().height == 3
    tier = audit.recipe["joins"]["C"]["tier1"]
    tier["audit_steps"].append({"action": "polars_sort", "by": ["sample_id"], "id": "audit_1a2b3c4d_9", "audit_comment": "by hand"})
    with pytest.raises(DataAnalysisRecipeError, match="not the original plus sound audit steps"):
        world.orch.read_source("tiny", "T", loaded=sound)
    tier["audit_steps"].pop()
    assert world.orch.read_source("tiny", "T", loaded=sound).collect().height == 3
    tier["steps"].append({"action": "polars_drop", "columns": ["group"]})
    with pytest.raises(DataAnalysisRecipeError, match="not the original plus sound audit steps"):
        world.orch.read_source("tiny", "T", loaded=sound)
