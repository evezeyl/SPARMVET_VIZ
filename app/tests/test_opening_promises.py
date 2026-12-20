"""The promises of the opening of a recipe (`app/modules/opening_build.py`) that nothing held after the recipe format changed, written again for the `from:` form (task CLINE-LOST-PROMISES, part D).

All pin a promise (the module text and the docstrings of `opening_signature`, `run_opening`, `orphan_tier3_files`; D-0326, D-0334, D-0771); none pins a sentence:
- a recipe with no plot has only its tables and places, a recipe with nothing has an empty plan and an opening that does nothing;
- the signature moves when the recipe changes and when the data changes, each on its own part ("what an opening was done for: the recipe, its files and the data");
- the progress moves past an item that failed ("`progress(...)` is called after every item; the counts are from the plan");
- the opening reads each source it needs once, and a second opening reads none ("a later opening with equal keys builds nothing: each table is read from its stored file");
- the stored table of a place the recipe no longer has is removed, and the sweep never names a table that is planned (`orphan_tier3_files`: "a table whose own name holds `__T3_` is never an orphan");
- a file that changes while a table is built is told and the table is not stored ("A table built while its inputs changed was returned and not stored"); the check before a Tier 3 store reads only
  the files its table reads;
- for every shipped recipe the tables the opening stores equal the tables of a fresh build in another folder by another orchestrator (no golden file).

Mutation index (each seen failing, see the handoff): OP1 `collections_of` leaves out a table that holds a named place; OP2 the signature leaves the recipe hash out; OP3 the signature leaves the data hash
out; OP4 the progress is not called for an item that failed; OP5 a build reads every source of the recipe for every table; OP6 the sweep does not run; OP7 the sweep names a planned named T3; OP7b the sweep names every named T3; OP8 the notice of a change while a
table is built is dropped; OP9 the check before the store of a named T3 reads every file of the recipe (not the files of its table); OP10 the plan has no named T2.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_opening_promises.py -q
"""
import json
from pathlib import Path
from unittest import mock

import matplotlib
matplotlib.use("Agg")
import polars as pl
import pytest

import app.modules.orchestrator as orchestrator_module
from app.modules.opening_build import PLOT, TIER1, BuildItem, build_plan, collections_of, opening_signature, orphan_tier3_files, plan_places, run_opening
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import TIER1_KEY_META, named_place_path_for, tier1_path_for
from app.tests.plot_table_world import KEEP_FROM_2, T3_ID, Tier3World
from transformer.anchor import read_anchor_if_key
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RETEST = RECIPES / "retest"
REFUSED_ON_PURPOSE = {"retest_broken_header", "retest_bad_select_column"}      # `testing/recipes/retest/EXPECTED_REFUSALS.yml`: their FILE is refused, the opening says so


def shipped_recipes() -> list:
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


def no_draw(plot_id, table):
    return None


def open_world(world, **kwargs):
    return run_opening(world.orch, "tiny", world.raw(), world.keys(), world.anchors, draw=kwargs.pop("draw", no_draw), **kwargs)


def stored(world) -> list:
    return sorted(p.name for p in world.anchors.iterdir() if p.suffix == ".parquet")


def with_an_unused_source(world) -> None:
    """The recipe of `world` plus a table `U` (its own file) that no join and no plot reads."""
    (world.data_dir / "U.tsv").write_text("k\nx\ny\n")
    listing = world.data_analysis_recipes_dir / "tiny.data.yaml"
    listing.write_text(listing.read_text() + "  U: {path: ../data/U.tsv}\n")
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    unused = "  U:\n    source: {type: local_tsv}\n    null_values: []\n    strip: false\n    input_fields:\n      k: {original_name: k, type: String, ui_label: K}\n    tier1: {steps: []}\n"
    text = path.read_text()
    assert "joins:\n" in text
    path.write_text(text.replace("joins:\n", unused + "joins:\n", 1))
    clear_data_analysis_recipe_cache()


def sources_read_during(action) -> list:
    """The ids of the source tables the orchestrator reads while `action` runs, in order."""
    read: list = []
    real = DataOrchestrator.prepare_ingredient

    def counting(self, ds_id, *args, **kwargs):
        read.append(ds_id)
        return real(self, ds_id, *args, **kwargs)
    with mock.patch.object(DataOrchestrator, "prepare_ingredient", counting):
        action()
    return read


def edit_recipe(world, old: str, new: str) -> None:
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new))
    clear_data_analysis_recipe_cache()


# ---------------------------------------------------------------------------------------------------------------------
# The plan of a recipe with no plot and of an empty recipe
# ---------------------------------------------------------------------------------------------------------------------

def test_a_recipe_with_no_plot_has_only_its_tables_and_places_and_opens_with_no_plot_drawn(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    raw = world.raw()
    raw["analysis_groups"] = {}
    assert [(i.kind, i.ident) for i in build_plan(raw, world.keys())] == [(TIER1, "C"), ("tier2", "c_t2"), ("tier3", T3_ID)]
    drawn: list = []
    result = run_opening(world.orch, "tiny", raw, world.keys(), world.anchors, draw=lambda plot_id, table: drawn.append(plot_id))
    assert result.ok and drawn == [] and result.tables_done == 3
    assert stored(world) == ["tiny@C.parquet", "tiny@C__T2_c_t2.parquet", f"tiny@C__T3_{T3_ID}.parquet"]


def test_a_recipe_with_nothing_has_an_empty_plan_and_an_opening_that_does_nothing_and_says_nothing(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    raw = world.raw()
    raw["analysis_groups"], raw["joins"] = {}, {}
    assert build_plan(raw, world.keys()) == [] and collections_of(raw) == []
    seen: list = []
    result = run_opening(world.orch, "tiny", raw, world.keys(), world.anchors, draw=no_draw, progress=lambda *counts: seen.append(counts))
    assert result.ok and result.problems == [] and result.warnings == [] and result.swept == [] and result.tables_done == 0
    assert seen == [(0, 0, 0, 0)] and stored(world) == [], "one call with the zeros, nothing built, nothing stored"


def test_a_source_table_that_holds_a_named_place_with_steps_is_built_though_no_plot_and_no_join_reads_it(tmp_path):
    """D-1365: a table no plot reads is built when it holds a place with steps. A join is always a collection, so the case is a SOURCE table T with a named T2 of its own."""
    world = Tier3World(tmp_path)
    raw = world.raw()
    raw["analysis_groups"], raw["joins"] = {}, {}
    assert collections_of(raw) == [], "the control: with no named place, nothing reads T and nothing is built"
    raw["data_schemas"]["T"]["tier2"] = {"t_t2": {"ui_label": "T second tier", "from": "T", "steps": [dict(KEEP_FROM_2)]}}
    assert collections_of(raw) == ["T"]
    assert plan_places(raw) == [(TIER1, "T", None), ("tier2", "t_t2", "T")]
    raw["data_schemas"]["T"]["tier2"]["t_t2"]["steps"] = []
    assert plan_places(raw) == [(TIER1, "T", None)], "a named place with no steps is the place it reads: nothing is built for it, the table itself is still a collection"


# ---------------------------------------------------------------------------------------------------------------------
# The signature, the progress
# ---------------------------------------------------------------------------------------------------------------------

def test_the_signature_moves_when_the_recipe_changes_and_when_the_data_changes_each_on_its_own_part(tmp_path):
    world = Tier3World(tmp_path)
    before = opening_signature("tiny", world.keys())
    assert opening_signature("tiny", world.keys()) == before, "asked again, the same: the signature is not a clock"
    edit_recipe(world, "ui_label: Plain", "ui_label: Plain, with another label")
    after_recipe = opening_signature("tiny", world.keys())
    assert after_recipe[0] == before[0] and after_recipe[1] != before[1] and after_recipe[2] == before[2], "the recipe moved, the data did not"
    world.write_data("sample_id\tgroup\tscore\ns1\tA\t1\n")
    clear_data_analysis_recipe_cache()
    after_data = opening_signature("tiny", world.keys())
    assert after_data[1] == after_recipe[1] and after_data[2] != after_recipe[2], "the data moved, the recipe did not"
    assert opening_signature("other", world.keys())[0] == "other", "the signature names the recipe"


def test_the_progress_moves_past_an_item_that_failed_to_the_totals_of_the_plan(tmp_path):
    world = Tier3World(tmp_path, tier2=[{"action": "polars_drop", "columns": ["no_such_column"]}])
    seen: list = []
    result = open_world(world, progress=lambda *counts: seen.append(counts))
    assert result.problems, "the control: an item failed"
    assert seen[0] == (0, 3, 0, 2) and seen[-1] == (3, 3, 2, 2), "the counts of the plan: 3 tables, 2 plots; the failed table and the plots below it still move the line"
    assert len(seen) == 1 + 5 and all(a <= b for a, b in zip(seen, seen[1:])), "one call after each of the five items, the counts only go up"
    assert result.tables_done == 3


def test_the_progress_of_a_plan_with_nothing_failing_ends_at_the_totals_too(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    seen: list = []
    assert open_world(world, progress=lambda *counts: seen.append(counts)).ok
    assert seen[0] == (0, 3, 0, 2) and seen[-1] == (3, 3, 2, 2)


# ---------------------------------------------------------------------------------------------------------------------
# Each source is read once by the opening, none at the second opening
# ---------------------------------------------------------------------------------------------------------------------

def test_the_opening_reads_only_the_sources_the_recipe_uses_and_each_one_once(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    with_an_unused_source(world)
    read = sources_read_during(lambda: open_world(world))
    assert read == ["T"], f"the tables of C were built from one read of T; the unused table U is not read; it read {read}"


def test_the_positive_control_a_table_that_is_a_source_reads_that_source_and_only_that_one(tmp_path):
    """A build that reads nothing would pass the test above: this one shows that a needed source IS counted."""
    world = Tier3World(tmp_path)
    with_an_unused_source(world)
    read = sources_read_during(lambda: world.orch.materialize_tier1("tiny", "U", tier1_path_for(world.anchors, "tiny", "U"), keys=world.keys()))
    assert read == ["U"]


def test_a_second_opening_reads_no_source_and_builds_and_stores_nothing(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    with_an_unused_source(world)
    open_world(world)
    before = {p.name: p.stat().st_mtime_ns for p in world.anchors.glob("*.parquet")}
    assert before, "the control: the first opening stored the tables"
    again: list = []
    read = sources_read_during(lambda: again.append(open_world(world)))
    assert read == [] and again[0].ok, "every table is read from its stored file"
    assert {p.name: p.stat().st_mtime_ns for p in world.anchors.glob("*.parquet")} == before, "no file was written again"


# ---------------------------------------------------------------------------------------------------------------------
# What the recipe no longer has is removed; what is planned is never swept
# ---------------------------------------------------------------------------------------------------------------------

def test_the_stored_table_of_a_place_the_recipe_no_longer_has_is_removed_and_the_planned_ones_stay(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    open_world(world)
    named = f"tiny@C__T3_{T3_ID}.parquet"
    assert named in stored(world), "the control: the named T3 is stored"
    edit_recipe(world, f"{T3_ID}:", "p_renamed_t3:")
    edit_recipe(world, "from: p_steps_t3", "from: p_renamed_t3")
    result = open_world(world)
    assert result.ok and result.swept == [named], "the old file is named and removed"
    assert stored(world) == ["tiny@C.parquet", "tiny@C__T2_c_t2.parquet", "tiny@C__T3_p_renamed_t3.parquet"], "the file of the place that is in the recipe is stored"


def test_a_place_that_lost_all_its_steps_loses_its_stored_table(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    open_world(world)
    raw = world.raw()
    raw["joins"]["C"]["tier3"][T3_ID]["steps"] = []
    result = run_opening(world.orch, "tiny", raw, world.keys(), world.anchors, draw=no_draw)
    assert f"tiny@C__T3_{T3_ID}.parquet" in result.swept
    assert f"tiny@C__T3_{T3_ID}.parquet" not in stored(world)


def test_the_sweep_leaves_the_files_it_must_leave_and_never_names_a_planned_table(tmp_path):
    """Files of another recipe, of no recipe id, of a table the recipe does not have, and a TABLE whose own name holds the marker of a named T3 are nobody's orphans."""
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    open_world(world)
    folder = world.anchors
    for name in ("other@C__T3_x.parquet", "C__T3_x.parquet", "tiny@Z__T3_x.parquet", "tiny@C__T3_gone.parquet", "tiny@C__PS_gone_too.parquet"):
        (folder / name).write_bytes(b"x")
    plan = build_plan(world.raw(), world.keys())
    found = sorted(p.name for p in orphan_tier3_files(folder, "tiny", world.raw(), plan))
    assert found == ["tiny@C__PS_gone_too.parquet", "tiny@C__T3_gone.parquet"], found
    planned = {tier1_path_for(folder, "tiny", i.ident).name for i in plan if i.kind == TIER1}
    assert planned and not planned & set(found) and f"tiny@C__T3_{T3_ID}.parquet" not in found, "no table of the plan is named"
    tricky = [BuildItem(TIER1, "C", "k"), BuildItem(TIER1, "C__T3_p", "k")]
    (folder / "tiny@C__T3_p.parquet").write_bytes(b"x")
    assert "tiny@C__T3_p.parquet" not in [p.name for p in orphan_tier3_files(folder, "tiny", {"data_schemas": {"C": {}, "C__T3_p": {}}}, tricky)], "a table called C__T3_p is a table"


def test_a_folder_with_nothing_stored_has_no_orphan_and_the_opening_sweeps_nothing(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    assert orphan_tier3_files(world.anchors, "tiny", world.raw(), build_plan(world.raw(), world.keys())) == []
    assert open_world(world).swept == []


# ---------------------------------------------------------------------------------------------------------------------
# A file that changes between the check and the store is noticed
# ---------------------------------------------------------------------------------------------------------------------

def test_a_file_that_changes_while_a_table_is_built_is_told_and_what_is_stored_is_never_under_the_key_of_the_old_data(tmp_path):
    """The build that saw the change returns its table and stores nothing (it mixes two states of its inputs). The plot that reads the table afterwards builds it again, for the data as it is
    now, and stores THAT under the new key: what is on disk at the end is the table of the new file, never the old rows under the old key."""
    world = Tier3World(tmp_path, tier2=[], tier3=None)
    old_key = world.keys().tier1_key_of("C")
    real = world.orch.prepare_ingredient
    changed = []

    def read_then_the_file_changes(*args, **kwargs):
        frame = real(*args, **kwargs)
        if not changed:
            changed.append(True)
            world.write_data("sample_id\tgroup\tscore\ns1\tA\t1\n")
        return frame
    with mock.patch.object(world.orch, "prepare_ingredient", side_effect=read_then_the_file_changes):
        result = run_opening(world.orch, "tiny", world.raw(), world.keys(), world.anchors, draw=no_draw)
    assert result.inputs_changed and all("changed" in text for text in result.inputs_changed), "told, never silent: the data files changed"
    clear_data_analysis_recipe_cache()
    new_key = world.keys().tier1_key_of("C")
    assert new_key != old_key, "the control: the change moved the key"
    path = tier1_path_for(world.anchors, "tiny", "C")
    assert read_anchor_if_key(path, TIER1_KEY_META, old_key) is None, "nothing is stored under the key of the old data"
    assert read_anchor_if_key(path, TIER1_KEY_META, new_key) is not None and pl.read_parquet(path).height == 1, "what is stored is the table of the new file under the new key"


def test_a_file_that_changes_after_the_check_that_read_it_gives_another_key_at_the_next_opening_and_is_built_again(tmp_path):
    """The check before the store of a named T3 reads only the file of its table; the file changes right after the check read it. The table IS stored under the key of the data it was built from;
    the next opening (the data is another now) has another key and builds again."""
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    with_an_unused_source(world)
    keys = world.keys()
    real = orchestrator_module.dataset_file_hashes
    asked: list = []

    def hashes_then_change(files):
        found = real(files)
        asked.append(sorted(Path(p).name for p in files.values()))
        if set(files) == {"T"}:                                                    # the narrowed check of the named T3: the data changes right after it read the file
            world.write_data("sample_id\tgroup\tscore\ns1\tA\t9\n")
        return found
    told: list = []
    with mock.patch.object(orchestrator_module, "dataset_file_hashes", hashes_then_change):
        world.orch.materialize_tier3("tiny", T3_ID, world.anchors, keys=keys, on_inputs_changed=told.append)
    assert asked[-1] == ["T.tsv"], f"the narrowed check read only the file its table reads: {asked}"
    assert told == [] and f"tiny@C__T3_{T3_ID}.parquet" in stored(world)
    clear_data_analysis_recipe_cache()
    assert world.keys().place_key_of(T3_ID) != keys.place_key_of(T3_ID), "the key of the next opening is not the stored one"
    again = open_world(world)
    assert again.ok and again.tables_done == 3
    assert pl.read_parquet(world.anchors / f"tiny@C__T3_{T3_ID}.parquet").height == 1, "the table of the new file is built and stored"


# ---------------------------------------------------------------------------------------------------------------------
# For every shipped recipe the stored tables equal a fresh build in another folder
# ---------------------------------------------------------------------------------------------------------------------

def test_the_list_of_shipped_recipes_is_not_empty_and_holds_the_known_ones():
    names = [recipe_id for _, recipe_id in shipped_recipes()]
    assert names and len(set(names)) == len(names), "the folders hold recipes, each name once"
    with_data = {p.name[: -len(".data.yaml")] for folder in (RECIPES, RETEST) for p in folder.glob("*.data.yaml") if not p.name.startswith("app_surveillance")}
    assert with_data and with_data <= set(names), "every recipe that has a file of example data beside it is in the list (read from the folders, not a number)"
    assert REFUSED_ON_PURPOSE <= set(names)


def stored_path(raw: dict, anchors: Path, recipe_id: str, item) -> Path:
    """Where the opening stores the table of a plan item (the naming of the store, `app.shared.build`)."""
    if item.kind == TIER1:
        return tier1_path_for(anchors, recipe_id, item.ident)
    return named_place_path_for(raw, anchors, recipe_id, item.ident)


def fresh_table(orch: DataOrchestrator, recipe_id: str, item, anchors: Path) -> pl.DataFrame:
    """The table of a plan item built NEW by an orchestrator of its own into `anchors`, by the engine's own functions (not by `run_opening`)."""
    keys = orch.compute_data_analysis_recipe_keys(recipe_id)
    if item.kind == TIER1:
        return orch.materialize_tier1(recipe_id, item.ident, tier1_path_for(anchors, recipe_id, item.ident), keys=keys).collect()
    if item.kind == "tier2":
        return orch.materialize_tier2(recipe_id, item.ident, tier1_path_for(anchors, recipe_id, item.target), keys=keys).collect()
    return orch.materialize_tier3(recipe_id, item.ident, anchors, keys=keys).collect()


@pytest.mark.parametrize("folder, recipe_id", shipped_recipes(), ids=[recipe_id for _, recipe_id in shipped_recipes()])
def test_the_tables_the_opening_stores_equal_a_fresh_build_into_another_folder_for_every_shipped_recipe(tmp_path, folder, recipe_id):
    raw = load_data_analysis_recipe(folder / f"{recipe_id}.yaml").raw
    orch = DataOrchestrator(folder)
    keys = orch.compute_data_analysis_recipe_keys(recipe_id)
    opened_into, fresh_into = tmp_path / "opened", tmp_path / "fresh"
    result = run_opening(orch, recipe_id, raw, keys, opened_into, draw=no_draw)
    if recipe_id in REFUSED_ON_PURPOSE:
        assert result.problems and not result.ok, "the recipe is refused on purpose: the opening says so and stores no table of a place that failed"
        return
    assert result.ok, result.problems
    plan = [i for i in build_plan(raw, keys) if i.is_table]
    kinds = {i.kind for i in plan}
    assert plan and TIER1 in kinds, "an empty plan proves nothing"
    fresh_orch = DataOrchestrator(folder)
    for item in plan:
        path = stored_path(raw, opened_into, recipe_id, item)
        assert path.exists(), f"{recipe_id}: the opening stored the table of {item.kind} {item.ident}"
        opened = pl.read_parquet(path)
        fresh = fresh_table(fresh_orch, recipe_id, item, fresh_into)
        assert opened.equals(fresh) and opened.schema == fresh.schema, f"{recipe_id}: {item.kind} {item.ident} is not the table a fresh build gives"
    assert len(list(opened_into.glob("*.parquet"))) == len(plan), "and nothing else is stored"
