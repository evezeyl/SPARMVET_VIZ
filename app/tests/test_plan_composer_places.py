"""The plan of every place of a recipe in the `from:` form: it equals the real table, a failure stays where it is, each source is read once, an old plan is reused only when it is
still true, and a join with no step or a table with an empty tier 1 has the right plan (`app/modules/plan_composer.py`, D-0325, D-0176, D-0342).

These are the promises of the old `test_plan_composer.py` that nothing held after the recipe format changed (review of slice S5), written again for the new form:
- 1. on EVERY shipped recipe (`testing/recipes/*.yaml` and `testing/recipes/retest/`) the columns and types of the plan equal the table really built, at every place (a source,
  each T1, each named T2, each named T3, each plot) and after every step of the place; a place the plan cannot know is listed in `CANNOT_PLAN` with its reason, and the real build
  fails at exactly that place;
- 2. a place that cannot be planned fails that place and the places below it; the places above and beside it keep their plan; the places below say where it failed first;
- 3. each source table is read once for one plan, and the plan stores nothing;
- 4. a plan composed before (`compose(reuse=...)`) is used again only when it is still true: one test for each reason it must NOT be used again;
- 5. a join of several ingredients with no step has the failure the build gives, a join of one ingredient is that ingredient, a table with an empty tier 1 is its source.

Mutation index (each seen failing, see the handoff): MUTATION PC1 the plan of a step is the plan before it; PC2 a failed place leaves the places below it with a plan; PC3 a source is
read again for every place that asks; PC4a the definition of a place is not compared; PC4b the places a place reads are not asked; PC4c the recipe id is not compared; PC4d the engine of the
recipe is not compared; PC5 a join with no step takes the plan of its first ingredient.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plan_composer_places.py -q
"""
from __future__ import annotations

import copy
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pytest
import yaml

from app.modules import plan_composer
from app.modules.opening_build import plan_places
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose, compose_plan_book, composition_order
from app.shared.build import ingredient_parts, join_parts, schemas_of, tier1_path_for, tier2_parts, tier3_parts
from app.tests.from_s5_world import DATA_M, DATA_T, FromWorld
from utils.errors import SPARMVET_Error, TransformationError
from utils.plan_book import Plan, PlanFailure
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.recipe_tiers import join_from, place_node
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RETEST = RECIPES / "retest"


def shipped_recipes() -> list:
    """(folder, recipe id) of every recipe the project ships for the tests: `testing/recipes` and its `retest` folder (the `*.data.yaml` files hold example data, they are no recipes)."""
    found = []
    for folder in (RECIPES, RETEST):
        for path in sorted(folder.glob("*.yaml")):
            if path.name.endswith(".data.yaml") or path.name.startswith("app_surveillance"):
                continue
            found.append((folder, path.stem))
    return found


# The places the plan cannot know, with the reason: the recipe or its data is refused on purpose (`testing/recipes/retest/EXPECTED_REFUSALS.yml`). The plan says so as a failure value and
# the real build raises at the same place. Every other shipped recipe plans at every place.
CANNOT_PLAN = {
    "retest_broken_header": {
        "DS:Genes": "the data file has a renamed header: the declared column is not found in the file",
        "T1:Genes": "it reads that source",
        "T1:Genes_joined": "it reads that table",
        "P:broken_header_genes_bar": "the plot reads that join",
    },
    "retest_bad_select_column": {
        "T1:Genes": "its select step names a column the table does not have",
        "T1:Genes_joined": "it reads that table",
        "P:bad_select_genes_bar": "the plot reads that join",
    },
}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def pairs(schema) -> tuple:
    return tuple((name, str(kind)) for name, kind in schema.items())


def end_of(book, graph, nid):
    return book.get(nid, len(graph.node(nid).steps))


def entries_of(graph) -> list:
    return [(nid, k) for nid in graph.nodes() for k in range(len(graph.node(nid).steps) + 1)]


def failures_of(book, graph) -> set:
    return {key for key in entries_of(graph) if isinstance(book.get(*key), PlanFailure)}


def ns(raw: dict) -> SimpleNamespace:
    """A recipe for the plan (the plan reads `raw` only)."""
    return SimpleNamespace(raw=raw, is_audit_copy=False)


def edit_the_file(world, edit) -> None:
    """Apply the edit to the recipe FILE of the world (as a recipe maker would), so that the real build reads the same recipe the plan was made for."""
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    written = yaml.safe_load(path.read_text())
    edit(written)
    path.write_text(yaml.safe_dump(written, sort_keys=False))
    clear_data_analysis_recipe_cache()


# ---------------------------------------------------------------------------------------------------------------------
# 1. The plan equals the real table, at every place of every shipped recipe
# ---------------------------------------------------------------------------------------------------------------------

def real_table(orch, recipe_id, graph, nid, anchors):
    """The table of a place as the app builds it: the real data, the real build of that place (`materialize_*`), stored in `anchors`."""
    node = graph.node(nid)
    if node.kind == "T1":
        return orch.materialize_tier1(recipe_id, node.name, tier1_path_for(anchors, recipe_id, node.name))
    if node.kind == "T2":
        return orch.materialize_tier2(recipe_id, node.name, tier1_path_for(anchors, recipe_id, node.table))
    if node.kind in ("T3", "PS"):
        return orch.materialize_tier3(recipe_id, node.name, anchors)
    return orch.materialize_plot_table(recipe_id, node.name, anchors)


def real_columns_after(orch, recipe_id, loaded, graph, nid, k, anchors):
    """The columns of a place after k of its steps from a REAL run: the real table it starts from, the first k steps run on it, the result collected (nothing planned)."""
    raw, node = loaded.raw, graph.node(nid)
    schemas = schemas_of(raw)
    if node.kind == "T1" and node.collection_kind == "schema":
        lf, engine, rules = ingredient_parts(node.name, schemas[node.name], raw, orch.locator(recipe_id), orch.read_memo)
        return pairs(engine.wrangler().run(lf, copy.deepcopy(rules[:k])).collect().schema)
    if node.kind == "T1":
        spec = raw["joins"][node.name]
        ids = join_from(spec)
        frames = {ds: orch.prepare_ingredient(ds, schemas[ds], recipe_id, raw) for ds in ids}
        parts = join_parts(recipe_id, raw, node.name, spec, frames, schemas)
        if k == 0:
            return pairs(frames[ids[0]].collect().schema)
        return pairs(parts.new_assembler().assemble(copy.deepcopy(parts.steps[:k])).collect().schema)
    start = real_table(orch, recipe_id, graph, graph.parents(nid)[0], anchors)      # the table of the place it reads, as built
    if node.kind == "P":
        return pairs(start.collect().schema)
    if node.kind == "T2":
        engine, steps = tier2_parts(raw, node.name)
    else:
        _, _, engine, steps = tier3_parts(recipe_id, raw, node.name)
    return pairs(engine.wrangler().run(start, copy.deepcopy(steps[:k])).collect().schema)


def check_plan_against_real(orch, recipe_id, loaded, tmp_path, expected_failed):
    """Compose the plan of the recipe and compare it with the real tables. Returns (places compared, prefixes compared, sources compared)."""
    graph = build_graph(loaded.raw)
    book = compose_plan_book(orch, recipe_id, loaded, graph)
    assert {nid for nid in graph.nodes() if isinstance(end_of(book, graph, nid), PlanFailure)} == set(expected_failed), "the places the plan cannot know are exactly the listed ones"
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    places = prefixes = sources = 0
    for nid in graph.nodes():
        node = graph.node(nid)
        failing = nid in expected_failed
        if node.kind == "DS":
            if failing:
                with pytest.raises(SPARMVET_Error):
                    orch.read_source(recipe_id, node.name)
                continue
            # `read_source` is the file as read, WITHOUT the completion of the ids; the plan has the table as the build reads it, with the marker column the completion adds at the end
            as_read = pairs(orch.read_source(recipe_id, node.name).collect().schema)
            planned_columns = book.get(nid, 0).columns
            extra = planned_columns[len(as_read):]
            assert planned_columns[:len(as_read)] == as_read and all(name.endswith("_not_in_original_data") and kind == "Boolean" for name, kind in extra) and len(extra) <= 1, (recipe_id, nid)
            sources += 1
            continue
        if failing:
            with pytest.raises(SPARMVET_Error):
                real_table(orch, recipe_id, graph, nid, anchors).collect()
            continue
        assert end_of(book, graph, nid).columns == pairs(real_table(orch, recipe_id, graph, nid, anchors).collect_schema()), (recipe_id, nid)
        places += 1
        for k in range(len(node.steps) + 1):
            assert book.get(nid, k).columns == real_columns_after(orch, recipe_id, loaded, graph, nid, k, anchors), (recipe_id, nid, k)
            prefixes += 1
    assert places == len([n for n in graph.nodes() if graph.node(n).kind != "DS" and n not in expected_failed]), "no place was skipped"
    assert sources == len([n for n in graph.nodes() if graph.node(n).kind == "DS" and n not in expected_failed])
    return places, prefixes, sources


def test_the_list_of_shipped_recipes_holds_the_known_recipes_and_the_retest_ones():
    """A recipe that is not found cannot be compared: the list is counted, never empty."""
    names = [recipe_id for _, recipe_id in shipped_recipes()]
    assert len(names) >= 9 and len(set(names)) == len(names)
    assert {"1_test_data_ST22_dummy", "3_test_no_joins", "cgmlst_hamming", "figshare_integration", "retest_tier2"} <= set(names)
    assert set(CANNOT_PLAN) <= set(names), "a listed place belongs to a recipe that is still shipped"
    assert not any(name.startswith("app_surveillance") for name in names)


@pytest.mark.parametrize("folder, recipe_id", shipped_recipes(), ids=[recipe_id for _, recipe_id in shipped_recipes()])
def test_the_plan_equals_the_real_table_at_every_place_of_every_shipped_recipe(tmp_path, folder, recipe_id):
    """The columns and types of the plan equal those of the real table: at the end of every place and after every step of it. A place the plan cannot know is in CANNOT_PLAN."""
    loaded = load_data_analysis_recipe(folder / f"{recipe_id}.yaml")
    places, prefixes, sources = check_plan_against_real(DataOrchestrator(folder), recipe_id, loaded, tmp_path, CANNOT_PLAN.get(recipe_id, {}))
    nodes = list(build_graph(loaded.raw).nodes())
    assert places + sources + len(CANNOT_PLAN.get(recipe_id, {})) >= 1 and prefixes >= places, "an empty comparison cannot pass (a place the plan cannot know is compared as a failure of the real build)"
    if recipe_id not in CANNOT_PLAN:
        assert places + sources == len(nodes), "a shipped recipe plans at every place and every place was compared"


def test_the_demo_recipe_is_compared_at_every_kind_of_place():
    """The recipe with joins, named T2 and named T3: the comparison above is not empty where it matters (78 nodes on 2026-12-20)."""
    graph = build_graph(load_data_analysis_recipe(RECIPES / "1_test_data_ST22_dummy.yaml").raw)
    assert {graph.node(nid).kind for nid in graph.nodes()} >= {"DS", "T1", "T2", "T3", "P"}
    assert len([n for n in graph.nodes() if graph.node(n).kind != "DS"]) >= 60


def test_the_plan_equals_the_real_table_on_the_small_recipe_with_named_places_and_a_shared_t3(tmp_path):
    """The recipe of the world of the HOME tests: a join, a named T2 of the join, a named T3 that two plots read."""
    w = FromWorld(tmp_path / "world")
    loaded = load_data_analysis_recipe(w.data_analysis_recipes_dir / "tiny.yaml")
    places, prefixes, sources = check_plan_against_real(w.orch, "tiny", loaded, tmp_path, {})
    assert (places, sources) == (9, 2) and prefixes >= 12 and sorted(build_graph(loaded.raw).plots()) == ["p_join", "p_steps", "p_steps2", "p_table"]



# ---------------------------------------------------------------------------------------------------------------------
# 2. A failed place does not stop the others
# ---------------------------------------------------------------------------------------------------------------------

BAD_FILTER = {"action": "modif_filter", "column": "no_such_column", "op": "eq", "value": "x", "na": "remove"}


@pytest.fixture()
def world(tmp_path):
    return FromWorld(tmp_path / "world")


def raw_of(world) -> dict:
    return copy.deepcopy(load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").raw)


def without_completion(raw: dict) -> dict:
    """The tables take no part in the completion of the ids (no entity id, no completion block): the completion reads the files of every participant, so a missing file of one
    table would stop the others too (the test after the next one holds that)."""
    for table in raw["data_schemas"].values():
        table.pop("completion", None)
        for field in table["input_fields"].values():
            field.pop("is_entity_id", None)
    return raw


def planned(world, edit=None):
    raw = raw_of(world)
    if edit is not None:
        edit(raw)
    graph = build_graph(raw)
    return raw, graph, compose_plan_book(world.orch, "tiny", ns(raw), graph)


def test_a_clean_recipe_plans_at_every_place_and_the_book_has_an_entry_for_every_node_and_k(world):
    raw, graph, book = planned(world)
    assert failures_of(book, graph) == set() and all(book.has(*key) for key in entries_of(graph)) and len(entries_of(graph)) == 16
    order = composition_order(raw, graph)
    assert sorted(order) == sorted(graph.nodes()) and len(set(order)) == len(order), "every node once"
    opening = [f"P:{ident}" if kind == "plot" else f"T1:{ident}" if kind == "tier1" else place_node(raw, ident) for kind, ident, _ in plan_places(raw)]
    assert opening and order[:len(opening)] == opening, "the places the opening builds come first, in the opening's order: one ordering"


def test_a_step_of_a_named_t3_that_cannot_be_planned_fails_that_place_and_those_below_and_nothing_else(world):
    raw, graph, book = planned(world, lambda r: r["joins"]["J"]["tier3"]["j3"]["steps"].append(copy.deepcopy(BAD_FILTER)))
    assert failures_of(book, graph) == {("T3:j3", 3), ("P:p_steps", 0), ("P:p_steps2", 0)}
    first = book.get("T3:j3", 3)
    assert "no_such_column" in first.sentence and "step 3" in first.sentence and (first.node, first.step) == ("T3:j3", 3)
    for below in ("P:p_steps", "P:p_steps2"):
        assert book.get(below, 0) is first, "a place below says which place failed first, with the engine's sentence"
    for kept in (("T3:j3", 0), ("T3:j3", 1), ("T3:j3", 2), ("T2:j2", 1), ("T1:J", 1), ("P:p_join", 0), ("P:p_table", 0), ("T1:T", 1), ("DS:M", 0)):
        assert isinstance(book.get(*kept), Plan), kept
    edit_the_file(world, lambda r: r["joins"]["J"]["tier3"]["j3"]["steps"].append(copy.deepcopy(BAD_FILTER)))
    with pytest.raises(TransformationError, match="no_such_column"):
        world.orch.materialize_tier3("tiny", "j3", world.anchors)      # the build fails there too: the plan says what the build says


def test_a_step_of_a_named_t2_that_cannot_be_planned_fails_the_places_that_read_it_k_zero_too(world):
    raw, graph, book = planned(world, lambda r: r["joins"]["J"]["tier2"]["j2"]["steps"].append(copy.deepcopy(BAD_FILTER)))
    bad = failures_of(book, graph)
    assert bad == {("T2:j2", 2), ("T3:j3", 0), ("T3:j3", 1), ("T3:j3", 2), ("P:p_join", 0), ("P:p_steps", 0), ("P:p_steps2", 0)}
    first = book.get("T2:j2", 2)
    assert {book.get(*key).sentence for key in bad} == {first.sentence} and "no_such_column" in first.sentence
    assert all((book.get(*key).node, book.get(*key).step) == ("T2:j2", 2) for key in bad), "every place below says where it failed first"
    for kept in (("T2:j2", 0), ("T2:j2", 1), ("T1:J", 1), ("T1:T", 1), ("T1:M", 0), ("P:p_table", 0)):
        assert isinstance(book.get(*kept), Plan), kept


def test_a_step_of_a_tier_1_that_cannot_be_planned_fails_the_join_and_what_reads_it_and_not_the_table_beside_it(world):
    raw, graph, book = planned(world, lambda r: r["data_schemas"]["T"]["tier1"]["steps"].append(copy.deepcopy(BAD_FILTER)))
    bad = failures_of(book, graph)
    assert ("T1:T", 2) in bad and ("T1:T", 1) not in bad and {("T1:J", 0), ("T1:J", 1), ("T2:j2", 0), ("T2:j2", 1), ("T3:j3", 2), ("P:p_table", 0), ("P:p_join", 0)} <= bad
    assert all((book.get(*key).node, book.get(*key).step) == ("T1:T", 2) for key in bad)
    assert isinstance(book.get("DS:T", 0), Plan) and isinstance(book.get("T1:M", 0), Plan) and isinstance(book.get("DS:M", 0), Plan), "the sources and the table beside keep their plan"


def test_a_join_step_that_cannot_be_planned_fails_the_join_and_what_reads_it(world):
    raw, graph, book = planned(world, lambda r: r["joins"]["J"]["tier1"]["steps"][0].__setitem__("on", ["no_such_key"]))
    bad = failures_of(book, graph)
    assert ("T1:J", 1) in bad and ("T1:J", 0) not in bad and {("T2:j2", 0), ("T3:j3", 0), ("P:p_join", 0), ("P:p_steps", 0)} <= bad
    assert "no_such_key" in book.get("T1:J", 1).sentence
    assert isinstance(book.get("T1:T", 1), Plan) and isinstance(book.get("T1:M", 0), Plan) and isinstance(book.get("P:p_table", 0), Plan), "the tables that do not read the join are planned"


def test_a_missing_data_file_fails_that_source_and_only_what_depends_on_it(world):
    (world.data_dir / "M.tsv").unlink()
    raw, graph, book = planned(world, without_completion)
    bad = failures_of(book, graph)
    assert ("DS:M", 0) in bad and ("T1:M", 0) in bad and ("T1:J", 0) in bad and ("P:p_join", 0) in bad
    assert not any(nid.endswith(":T") or nid == "P:p_table" for nid, _ in bad), "the table that does not read the missing file keeps its plan"
    assert "'M'" in book.get("DS:M", 0).sentence and "no data file" in book.get("DS:M", 0).sentence


def test_a_damaged_data_file_fails_that_source_and_the_places_below_and_never_raises(world):
    (world.data_dir / "M.tsv").write_bytes(b"sample_id\tsite\n\xff\xfe\x00bad\n")      # not UTF-8 text
    raw, graph, book = planned(world, without_completion)
    bad = failures_of(book, graph)
    assert ("DS:M", 0) in bad and ("T1:J", 1) in bad and not any(nid in ("DS:T", "T1:T", "P:p_table") for nid, _ in bad)
    assert "UTF-8" in book.get("DS:M", 0).sentence and book.get("T1:J", 1).node == "DS:M"


def test_the_removed_audit_steps_key_fails_every_place_with_the_engines_sentence(world):
    raw = raw_of(world)
    raw["data_schemas"]["T"]["tier1"]["audit_steps"] = [{"action": "polars_drop", "columns": ["group"], "id": "audit_1a2b3c4d_1", "audit_comment": "x"}]
    graph = build_graph(raw)
    book = compose_plan_book(world.orch, "tiny", ns(raw), graph)
    assert failures_of(book, graph) == set(entries_of(graph)) and "audit" in book.get("T1:T", 0).sentence.lower()


def test_a_recipe_that_cannot_be_drawn_has_no_places_and_the_error_goes_up(world):
    raw = raw_of(world)
    raw["analysis_groups"]["g"]["plots"]["p_table"]["from"] = "nowhere"
    with pytest.raises(RecipeGraphError, match="cannot be drawn as a graph"):
        compose_plan_book(world.orch, "tiny", ns(raw))


def test_a_recipe_with_nothing_in_it_has_no_places_and_an_empty_book(world):
    found = compose(world.orch, "tiny", ns({}))
    assert list(found.graph.nodes()) == [] and found.book._entries == {} and found.frames == {}


# ---------------------------------------------------------------------------------------------------------------------
# 3. Each source is read once for one plan; the plan stores nothing
# ---------------------------------------------------------------------------------------------------------------------

def test_each_source_table_is_read_once_for_one_plan_and_nothing_is_stored(world):
    loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    with mock.patch("app.shared.build.write_anchor", side_effect=AssertionError("the plan stores nothing")), \
            mock.patch("app.modules.orchestrator.read_anchor_if_key", side_effect=AssertionError("the plan reads no stored table")), \
            mock.patch.object(plan_composer, "ingredient_parts", side_effect=ingredient_parts) as read:
        found = compose(world.orch, "tiny", loaded)
    assert failures_of(found.book, found.graph) == set()
    assert sorted(call.args[0] for call in read.call_args_list) == ["M", "T"], "each source once, though a place of each tier asks for it"
    assert list(world.anchors.iterdir()) == []


def test_each_source_table_of_the_demo_recipe_is_read_once_for_one_plan():
    """The demo recipe has 15 sources, joins and named places that read the same tables again and again: still one read of each."""
    orch = DataOrchestrator(RECIPES)
    loaded = load_data_analysis_recipe(RECIPES / "1_test_data_ST22_dummy.yaml")
    with mock.patch.object(plan_composer, "ingredient_parts", side_effect=ingredient_parts) as read:
        found = compose(orch, "1_test_data_ST22_dummy", loaded)
    read_ids = sorted(call.args[0] for call in read.call_args_list)
    sources = sorted(found.graph.node(n).name for n in found.graph.nodes() if found.graph.node(n).kind == "DS")
    assert read_ids == sources and len(sources) == 15 and len(set(read_ids)) == len(read_ids)



# ---------------------------------------------------------------------------------------------------------------------
# 4. An old plan is used again only when it is still true (`compose(reuse=...)`, plan_composer.py `_take`)
# ---------------------------------------------------------------------------------------------------------------------

def compose_counting(world, loaded, recipe_id="tiny", reuse=None):
    with mock.patch.object(plan_composer, "ingredient_parts", side_effect=ingredient_parts) as read:
        found = compose(world.orch, recipe_id, loaded, reuse=reuse)
    return found, sorted(call.args[0] for call in read.call_args_list)


def same_plans(a, b) -> bool:
    keys = entries_of(a.graph)
    return keys == entries_of(b.graph) and all(a.book.has(*key) == b.book.has(*key) and a.book.get(*key) == b.book.get(*key) for key in keys)


@pytest.fixture()
def base(world):
    return compose(world.orch, "tiny", load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml"))


def test_an_unchanged_recipe_takes_every_place_from_the_old_plan_and_reads_nothing(world, base):
    """The promise of the reuse is that it saves the work. The tests of the reasons not to reuse would pass too if nothing was ever reused."""
    reused, reads = compose_counting(world, ns(raw_of(world)), reuse=base)
    assert reads == [] and same_plans(reused, base) and failures_of(reused.book, reused.graph) == set()


def test_a_place_whose_own_definition_changed_is_not_taken_from_the_old_plan(world, base):
    raw = raw_of(world)
    raw["joins"]["J"]["tier3"]["j3"]["steps"][1] = {"action": "polars_drop", "columns": ["group"]}      # was: drop site
    fresh = compose(world.orch, "tiny", ns(copy.deepcopy(raw)))
    reused, reads = compose_counting(world, ns(raw), reuse=base)
    assert same_plans(reused, fresh) and reads == [], "the places that did not change are still taken"
    assert end_of(reused.book, reused.graph, "T3:j3").has("site") and not end_of(reused.book, reused.graph, "T3:j3").has("group")
    assert end_of(reused.book, reused.graph, "T3:j3") != end_of(base.book, base.graph, "T3:j3"), "the columns of the old table are not shown for the new place"
    assert end_of(reused.book, reused.graph, "P:p_steps") == end_of(reused.book, reused.graph, "T3:j3")


def test_a_table_with_an_engine_of_its_own_that_changed_is_not_taken_from_the_old_plan(world, base):
    raw = raw_of(world)
    raw["data_schemas"]["M"]["tier1"]["data_engine"] = "no-such-engine"
    fresh = compose(world.orch, "tiny", ns(copy.deepcopy(raw)))
    reused, _ = compose_counting(world, ns(raw), reuse=base)
    assert same_plans(reused, fresh) and isinstance(reused.book.get("T1:M", 0), PlanFailure) and isinstance(base.book.get("T1:M", 0), Plan)
    assert isinstance(reused.book.get("T1:T", 1), Plan), "a table whose definition did not change is taken"


def edit_table_above(raw):
    raw["data_schemas"]["T"]["tier1"]["steps"].append({"action": "polars_drop", "columns": ["group"]})


def edit_join_above(raw):
    raw["joins"]["J"]["tier1"]["steps"].append({"action": "polars_drop", "columns": ["site"]})


def edit_named_t2_above(raw):
    raw["joins"]["J"]["tier2"]["j2"]["steps"] = [{"action": "polars_drop", "columns": ["group"]}]


@pytest.mark.parametrize("edit", [edit_table_above, edit_join_above, edit_named_t2_above], ids=["a table above", "the join above", "the named T2 above"])
def test_a_place_written_as_before_whose_place_above_changed_is_not_taken_from_the_old_plan(world, base, edit):
    """j3 is written exactly as before; only what it reads changed, so its old plan is not true any more."""
    raw = raw_of(world)
    edit(raw)
    fresh = compose(world.orch, "tiny", ns(copy.deepcopy(raw)))
    reused, _ = compose_counting(world, ns(raw), reuse=base)
    assert same_plans(reused, fresh)
    assert end_of(reused.book, reused.graph, "T3:j3") != end_of(base.book, base.graph, "T3:j3"), "j3 does not have the plan of the old table"
    assert end_of(reused.book, reused.graph, "P:p_steps") == end_of(reused.book, reused.graph, "T3:j3")
    assert end_of(reused.book, reused.graph, "T1:M") == end_of(base.book, base.graph, "T1:M"), "a table beside is the same"



def test_a_plan_of_another_recipe_with_the_same_place_names_is_not_taken(world, base):
    """The data of a recipe is located by its id: the same names in the recipe `other` read other files. Its file for T has no column `score`."""
    (world.data_dir / "T_other.tsv").write_text("sample_id\tgroup\ns1\tA\n")
    (world.data_analysis_recipes_dir / "other.data.yaml").write_text("recipe_id: other\ntables:\n  T: {path: ../data/T_other.tsv}\n  M: {path: ../data/M.tsv}\n")
    loaded = ns(raw_of(world))
    fresh = compose(world.orch, "other", loaded)
    reused, reads = compose_counting(world, loaded, recipe_id="other", reuse=base)
    assert failures_of(fresh.book, fresh.graph), "the other recipe does not plan everywhere: its file lacks a declared column"
    assert same_plans(reused, fresh) and reused.recipe_id == "other" and reads == ["M", "T"], "every source is read again for the other recipe"
    assert isinstance(base.book.get("DS:T", 0), Plan) and isinstance(reused.book.get("DS:T", 0), PlanFailure)


def test_a_plan_made_with_another_data_engine_is_not_taken(world, base):
    raw = raw_of(world)
    raw["data_engine"] = "no-such-engine"
    fresh = compose(world.orch, "tiny", ns(copy.deepcopy(raw)))
    reused, reads = compose_counting(world, ns(raw), reuse=base)
    assert failures_of(fresh.book, fresh.graph) and same_plans(reused, fresh) and reads == ["M", "T"]
    assert isinstance(reused.book.get("T1:T", 0), PlanFailure) and isinstance(base.book.get("T1:T", 0), Plan), "the engine of the recipe is read again"


def test_the_recipe_wide_keys_that_decide_a_reuse_are_the_two_engines_only_and_no_version():
    """No test of 'another version of the engine': the code compares the NAMES of the two engines (`_RECIPE_WIDE_KEYS`) and no version, so there is nothing to set to another version.
    The reason is named in the handoff (open question); this test pins what the code compares today, so a later comparison of versions is a visible change."""
    assert plan_composer._RECIPE_WIDE_KEYS == ("data_engine", "plot_engine")


@pytest.mark.xfail(strict=True, reason="FAULT: compose(reuse=base) takes a source table from the old plan although its data file now lacks the declared column `score` (the file of T was "
                   "replaced after the base was composed): the new plan shows DS:T and everything below with the columns of the old file, a fresh plan fails at DS:T. The definition "
                   "of a source (`_Composer._definition`) holds no data. No app caller reuses a plan across a file change today (compose_candidate_plan_book is not called by the app): latent.")
def test_a_source_file_that_lost_a_declared_column_is_not_taken_from_the_old_plan(world, base):
    world.data_file.write_text("sample_id\tgroup\ns1\tA\n")
    clear_data_analysis_recipe_cache()
    loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    fresh = compose(world.orch, "tiny", loaded)
    reused, _ = compose_counting(world, loaded, reuse=base)
    assert isinstance(fresh.book.get("DS:T", 0), PlanFailure)
    assert same_plans(reused, fresh)


@pytest.mark.xfail(strict=True, reason="FAULT: compose(reuse=base) takes the failure of a source from the old plan although the file was corrected since (the old plan failed at DS:T because "
                   "the file lacked `score`; now it has it): the new plan still says the file cannot be read. Same cause as the case of the lost column.")
def test_a_source_file_that_was_corrected_is_not_taken_as_a_failure_from_the_old_plan(world):
    world.data_file.write_text("sample_id\tgroup\ns1\tA\n")
    clear_data_analysis_recipe_cache()
    broken = compose(world.orch, "tiny", load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml"))
    assert isinstance(broken.book.get("DS:T", 0), PlanFailure)
    world.data_file.write_text(DATA_T)
    clear_data_analysis_recipe_cache()
    loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    fresh = compose(world.orch, "tiny", loaded)
    reused, _ = compose_counting(world, loaded, reuse=broken)
    assert failures_of(fresh.book, fresh.graph) == set()
    assert same_plans(reused, fresh)


def test_a_file_with_an_extra_column_the_recipe_does_not_declare_gives_the_same_plan_so_the_old_one_is_true(world, base):
    """What the file holds that no input field declares is not imported: the plan does not move, so the old plan taken is the true one."""
    world.data_file.write_text("sample_id\tgroup\tscore\textra\ns1\tA\t1\tz\n")
    clear_data_analysis_recipe_cache()
    loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    fresh = compose(world.orch, "tiny", loaded)
    reused, _ = compose_counting(world, loaded, reuse=base)
    assert same_plans(reused, fresh) and same_plans(fresh, base)



# ---------------------------------------------------------------------------------------------------------------------
# 5. A join of several ingredients with no step, and a table with an empty tier 1
# ---------------------------------------------------------------------------------------------------------------------

def test_a_join_of_several_ingredients_with_no_step_has_no_plan_and_says_what_the_build_says(world):
    raw, graph, book = planned(world, lambda r: r["joins"]["J"]["tier1"].__setitem__("steps", []))
    bad = failures_of(book, graph)
    assert bad == {("T1:J", 0), ("T2:j2", 0), ("T2:j2", 1), ("T3:j3", 0), ("T3:j3", 1), ("T3:j3", 2), ("P:p_join", 0), ("P:p_steps", 0), ("P:p_steps2", 0)}
    assert "No step list and no ingredients" in book.get("T1:J", 0).sentence and book.get("T1:J", 0).node == "T1:J"
    assert all(isinstance(book.get(*key), Plan) for key in (("T1:T", 1), ("T1:M", 0), ("P:p_table", 0), ("DS:T", 0)))
    edit_the_file(world, lambda r: r["joins"]["J"]["tier1"].__setitem__("steps", []))
    with pytest.raises(TransformationError, match="No step list and no ingredients"):      # the build gives the same refusal
        world.orch.materialize_tier1("tiny", "J", world.anchors / "J.parquet")


def test_a_join_of_one_ingredient_with_no_step_is_that_ingredient_as_the_build_makes_it(world):
    def edit(r):
        r["joins"]["J"]["from"] = ["T"]
        r["joins"]["J"]["tier1"]["steps"] = []
        r["joins"]["J"]["tier3"]["j3"]["steps"] = r["joins"]["J"]["tier3"]["j3"]["steps"][:1]      # the second step drops `site`, a column of the other ingredient
    raw, graph, book = planned(world, edit)
    edit_the_file(world, edit)
    assert failures_of(book, graph) == set()
    assert book.get("T1:J", 0) == book.get("T1:T", 1) and book.get("T1:J", 0).names == ("sample_id", "group", "score", "T_not_in_original_data")
    real = world.orch.materialize_tier1("tiny", "J", world.anchors / "J.parquet").collect_schema()
    assert book.get("T1:J", 0).columns == pairs(real)


def test_a_table_with_an_empty_tier_1_is_its_source_as_the_build_reads_it(world):
    """`T1:M` has `steps: []`: its plan at k = 0 is the source with the marker column the completion adds, and equals the real table."""
    raw, graph, book = planned(world)
    assert len(graph.node("T1:M").steps) == 0
    plan = book.get("T1:M", 0)
    assert plan == book.get("DS:M", 0) and plan.names == ("sample_id", "site", "M_not_in_original_data")
    assert plan.columns == pairs(world.orch.materialize_tier1("tiny", "M", world.anchors / "M.parquet").collect_schema())


def test_a_table_with_no_tier_1_written_at_all_is_planned_as_its_source(world):
    raw, graph, book = planned(world, lambda r: r["data_schemas"]["M"].pop("tier1"))
    assert failures_of(book, graph) == set() and book.get("T1:M", 0) == book.get("DS:M", 0)


def test_a_table_with_a_header_and_no_row_is_planned_with_its_columns_and_types_as_the_build_gives_them(world):
    world.data_file.write_text("sample_id\tgroup\tscore\n")
    clear_data_analysis_recipe_cache()
    loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    found = compose(world.orch, "tiny", loaded)
    assert failures_of(found.book, found.graph) == set()
    built = world.orch.materialize_tier1("tiny", "T", world.anchors / "T.parquet")
    assert built.collect().height == 0 and found.book.get("T1:T", 1).columns == pairs(built.collect_schema())
    assert found.book.get("T1:T", 1).type_of("score") == "Int64"


def test_the_data_files_are_the_two_the_world_writes():
    """The fixtures of this file stand on these two files: a change of the world is seen here and not as a strange failure above."""
    assert DATA_T.splitlines()[0] == "sample_id\tgroup\tscore" and DATA_M.splitlines()[0] == "sample_id\tsite"

