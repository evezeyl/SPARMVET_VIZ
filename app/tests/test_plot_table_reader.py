"""The engine reads the table a plot reads, in the `from:` form (S5; D-1425, D-1426, D-1473).

A plot holds no steps and stores no table: it reads the table of the place its `from:` names (a table, a named T2, a named T3). Proved, headless, on a staged recipe
(`app/tests/plot_table_world.py`: a join C, its named T2 `c_t2`, a named T3 `p_steps_t3` with the steps of one plot, and two plots, one on the named T3 and one on the place before):
- the table: the steps of the named T3 are applied after the named T2, to the plot that reads it only;
- the key: a plot has the key of the place it reads, a named T3 has the key of its named T2 plus one `s3` part, an empty named T3 adds none, a change of a step moves that place
  and what reads it only, an upstream change moves it, the data engine of a place is in its key and the plot engine in no key;
- a step that cannot be applied raises, naming the place and the step; never skipped;
- HOME's audit steps apply on top of the place the plot reads;
- every plot of every shipped recipe has the key of the place its `from:` names.

Mutation index (each seen failing): R1 the reader ignores the steps; R2 the `s3` part is left out of the key of a named T3.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_plot_table_reader.py -q
"""
import copy
import glob
import re
from pathlib import Path

import pytest

from app.modules.audit_run import AuditRunError
from app.modules.audit_view import PlaceAudit
from app.tests.audit_nodes import filter_nodes
from app.tests.plot_table_world import DATA, DROP_GROUP, KEEP_FROM_2, KEEP_FROM_3, KEEP_UP_TO_4, T2_ID, T3_ID, Tier3World, ids
from utils.errors import DataAnalysisRecipeError, TransformationError
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, data_analysis_recipe_keys, load_data_analysis_recipe
from utils.recipe_tiers import plot_entries

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = sorted(p for p in      # an example-data file (`<id>.data.yaml`, D-1022) is not a recipe
    glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
    + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
    + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")) if not p.endswith(".data.yaml"))
HEX = "[0-9a-f]{32}"
T1_FORM = re.compile(rf"^E-{HEX}\.rC-{HEX}\.dC-{HEX}$")
T3_FORM = re.compile(rf"^E-{HEX}\.rC-{HEX}\.dC-{HEX}(\.s2-{HEX})?\.s3-{HEX}$")


def test_the_steps_of_the_place_a_plot_reads_are_applied_and_the_other_plot_is_untouched(tmp_path):
    """MUTATION R1: the reader ignores the steps; this fails (five rows and the column `group` come back)."""
    world = Tier3World(tmp_path)
    with_steps, plain = world.table("p_steps"), world.table("p_plain")
    assert ids(with_steps) == ["s3", "s4", "s5"], "the filter of the named T3 (score at least 3) ran"
    assert "group" not in with_steps.columns, "the column drop of the named T3 ran"
    assert ids(plain) == ["s1", "s2", "s3", "s4", "s5"] and "group" in plain.columns, "the plot on the place before reads it as it is"


def test_a_plot_on_a_place_with_no_steps_reads_the_table_before_and_stores_nothing_of_its_own(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2])
    plain = world.table("p_plain")
    assert plain.equals(world.orch.materialize_tier2("tiny", T2_ID, world.anchors / "tiny@C.parquet", keys=world.keys()).collect())
    assert not [p for p in world.anchors.iterdir() if "p_plain" in p.name], "a plot has no file of its own (D-1426)"


def test_the_named_t3_runs_after_the_named_t2_in_that_order(tmp_path):
    world = Tier3World(tmp_path, tier2=[KEEP_FROM_2], tier3=[KEEP_UP_TO_4])
    assert ids(world.table("p_steps")) == ["s2", "s3", "s4"], "the named T2 keeps scores 2 to 5, the named T3 keeps up to 4"
    assert ids(world.table("p_plain")) == ["s2", "s3", "s4", "s5"]


def test_the_steps_are_applied_in_the_order_written(tmp_path):
    ok = Tier3World(tmp_path / "ok", tier3=[KEEP_FROM_3, {"action": "polars_drop", "columns": ["score"]}])
    assert ids(ok.table("p_steps")) == ["s3", "s4", "s5"]
    bad = Tier3World(tmp_path / "bad", tier3=[{"action": "polars_drop", "columns": ["score"]}, KEEP_FROM_3])
    with pytest.raises(TransformationError) as error:
        bad.table("p_steps")
    assert "step 2" in str(error.value)


def test_a_named_t3_that_removes_every_row_gives_an_empty_table_not_an_error(tmp_path):
    world = Tier3World(tmp_path, tier3=[{**KEEP_FROM_3, "value": 99}])
    assert world.table("p_steps").height == 0
    assert world.table("p_plain").height == 5


def test_an_empty_steps_list_and_no_named_t3_at_all_read_the_table_as_it_is(tmp_path):
    for label, tier3 in (("empty", []), ("absent", None)):
        world = Tier3World(tmp_path / label, tier3=tier3)
        assert ids(world.table("p_steps")) == ["s1", "s2", "s3", "s4", "s5"], label


def test_a_step_that_cannot_be_applied_raises_naming_the_step_and_is_never_skipped(tmp_path):
    for label, steps, number, action in (
            ("a column that is not there", [KEEP_FROM_3, {"action": "polars_drop", "columns": ["nope"]}], 2, "polars_drop"),
            ("an action that is not registered", [{"action": "polars_no_such_action"}], 1, "polars_no_such_action"),
            ("a filter on a column that is not there", [{**KEEP_FROM_3, "column": "nope"}], 1, "modif_filter"),
            ("a step with no action", [{"columns": ["group"]}], 1, "None")):
        world = Tier3World(tmp_path / re.sub(r"\W", "_", label), tier3=steps)
        with pytest.raises(TransformationError) as error:
            world.table("p_steps")
        message = str(error.value)
        assert f"step {number}" in message and f"'{action}'" in message, (label, message)
        assert world.table("p_plain").height == 5, "the failing place does not touch the plot on the place before"


def test_a_plot_the_recipe_does_not_name_or_a_plot_with_no_from_is_an_error(tmp_path):
    world = Tier3World(tmp_path)
    with pytest.raises(DataAnalysisRecipeError, match="no plot 'ghost'"):
        world.orch.materialize_plot_table("tiny", "ghost", world.anchors, keys=world.keys())
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("        from: C\n        mapping: {x: group}", "        mapping: {x: group}"))
    clear_data_analysis_recipe_cache()
    with pytest.raises(DataAnalysisRecipeError, match="names no `from:`"):
        world.orch.materialize_plot_table("tiny", "p_plain", world.anchors, keys=world.keys())


def test_a_data_engine_this_app_has_no_library_for_is_refused_also_when_there_are_no_steps(tmp_path):
    for steps in ([], [KEEP_FROM_3]):
        world = Tier3World(tmp_path / str(len(steps)), tier3=steps, tier3_engine="engine-x")
        with pytest.raises(DataAnalysisRecipeError, match="no library for this engine in this app"):
            world.table("p_steps")


def test_the_recipe_in_memory_is_not_changed_by_a_read(tmp_path):
    world = Tier3World(tmp_path)
    before = copy.deepcopy(world.raw())
    world.table("p_steps")
    world.table("p_steps")
    assert world.raw() == before


# --- the key (ADR-101, D-1473) ---------------------------------------------------------------------------------------


def test_the_key_of_a_named_t3_is_the_key_of_the_named_t2_and_one_more_labelled_part(tmp_path):
    """MUTATION R2: the `s3` part is left out; this fails."""
    keys = Tier3World(tmp_path).keys()
    key = keys.plot_key_of("p_steps")
    assert key == keys.place_key_of(T3_ID) and T3_FORM.match(key), key
    assert key.startswith(keys.place_key_of(T2_ID) + ".s3-"), "the key of the place it reads, then s3"
    assert T1_FORM.match(keys.tier1_key_of("C"))


def test_an_empty_named_t3_adds_no_part_so_the_key_of_the_plot_is_the_key_of_the_place_before(tmp_path):
    no_t2 = Tier3World(tmp_path / "a", tier3=None)
    keys = no_t2.keys()
    assert keys.plot_key_of("p_plain") == keys.tier1_key_of("C") == keys.plot_key_of("p_steps"), "no steps anywhere: the plot has the key of the table"
    with_t2 = Tier3World(tmp_path / "b", tier2=[KEEP_FROM_2])
    keys = with_t2.keys()
    assert keys.plot_key_of("p_plain") == keys.place_key_of(T2_ID) != keys.tier1_key_of("C")
    assert keys.plot_key_of("p_steps").startswith(keys.place_key_of(T2_ID) + ".s3-")
    emptied = Tier3World(tmp_path / "c", tier3=[])
    assert emptied.keys().plot_key_of("p_steps") == emptied.keys().place_key_of(T2_ID), "an empty list is no part, as an absent named T3"


def test_a_change_of_a_step_moves_that_places_key_and_no_other_key(tmp_path):
    world = Tier3World(tmp_path)
    before = world.keys()
    world.write(tier3=[{**KEEP_FROM_3, "value": 4}, DROP_GROUP])
    after = world.keys()
    assert after.plot_key_of("p_steps") != before.plot_key_of("p_steps")
    assert after.plot_key_of("p_plain") == before.plot_key_of("p_plain")
    assert after.tier1_keys == before.tier1_keys and after.place_key_of(T2_ID) == before.place_key_of(T2_ID), "no key above the place moves"
    first = after.plot_key_of("p_steps")
    world.write(tier3=[DROP_GROUP, {**KEEP_FROM_3, "value": 4}])
    assert world.keys().plot_key_of("p_steps") != first, "the order of the steps moves the key"


def test_an_upstream_change_moves_the_key_of_the_plot(tmp_path):
    world = Tier3World(tmp_path)
    base = world.keys()
    world.write(tier2=[KEEP_FROM_2])
    changed_t2 = world.keys()
    assert changed_t2.plot_key_of("p_steps") != base.plot_key_of("p_steps")
    assert changed_t2.plot_key_of("p_plain") != base.plot_key_of("p_plain")
    assert changed_t2.tier1_key_of("C") == base.tier1_key_of("C"), "a named-T2 step does not move a tier-1 key"
    world.write_data(DATA + "s6\tB\t6\n")
    changed_data = world.keys()
    assert changed_data.plot_key_of("p_steps") != changed_t2.plot_key_of("p_steps")
    assert changed_data.plot_key_of("p_plain") != changed_t2.plot_key_of("p_plain")


def test_the_data_engine_of_a_named_t3_is_in_its_key_and_in_no_other_key(tmp_path):
    base = Tier3World(tmp_path / "a").keys()
    same = Tier3World(tmp_path / "b", tier3_engine="python-polars").keys()
    assert same.place_key_of(T3_ID) == base.place_key_of(T3_ID), "the engine written equals the one it inherits: an argument, not text"
    other = Tier3World(tmp_path / "c", tier3_engine="engine-x").keys()
    assert other.place_key_of(T3_ID) != base.place_key_of(T3_ID) and other.place_key_of(T2_ID) == base.place_key_of(T2_ID)


def test_the_plot_engine_is_in_no_key(tmp_path):
    world = Tier3World(tmp_path)
    before = world.keys()
    world.write(plot_engine_on_entry="python-plotnine", recipe_plot_engine="engine-y")
    after = world.keys()
    assert after.plot_keys == before.plot_keys and after.tier1_keys == before.tier1_keys and after.place_keys == before.place_keys


def test_a_plot_or_a_place_the_recipe_does_not_name_has_no_key(tmp_path):
    keys = Tier3World(tmp_path).keys()
    with pytest.raises(KeyError, match="no plot 'ghost'"):
        keys.plot_key_of("ghost")
    with pytest.raises(KeyError, match="no named place 'ghost'"):
        keys.place_key_of("ghost")
    assert keys.tier1_key_of("Ghost") == keys.coarse_tier1_key


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_every_plot_of_every_shipped_recipe_has_the_key_of_the_place_its_from_names(path):
    if not Path(path).read_text().strip():
        pytest.skip("an empty file holds no recipe")
    loaded = load_data_analysis_recipe(path)
    tables = [*(loaded.raw.get("data_schemas") or {}), *(loaded.raw.get("additional_datasets_schemas") or {}), *(["metadata_schema"] if loaded.raw.get("metadata_schema") else [])]
    keys = data_analysis_recipe_keys(loaded, {table: "h" for table in tables})
    for plot_id, entry in plot_entries(loaded.raw).items():
        source = entry["from"]
        expected = keys.place_keys[source] if source in keys.place_keys else keys.tier1_key_of(source)
        assert keys.plot_key_of(plot_id) == expected, (path, plot_id)


# --- HOME's audit steps apply on top of the place the plot reads ------------------------------------------------------


def _audited(world, plot, nodes, place):
    audit = PlaceAudit(world.orch, world.anchors, world.root / "audit_anchors")
    placed = [{**n, "place": place} for n in nodes]
    lazy = audit.plot_lazy("tiny", plot, placed)
    return lazy if lazy is not None else world.orch.materialize_plot_table("tiny", plot, world.anchors, keys=world.keys())


def test_the_audit_steps_apply_on_top_of_the_place_the_plot_reads(tmp_path):
    world = Tier3World(tmp_path)
    nodes = filter_nodes([{"column": "score", "op": "le", "value": 4, "dtype": "Int64", "na": "remove"}])
    assert ids(_audited(world, "p_steps", nodes, f"T3:{T3_ID}").collect()) == ["s3", "s4"], "the recipe's s3..s5, then the audited score <= 4"


def test_an_audit_step_on_a_column_the_named_t3_dropped_is_an_error_naming_the_place(tmp_path):
    world = Tier3World(tmp_path)
    nodes = filter_nodes([{"column": "group", "op": "eq", "value": "A", "dtype": "String", "na": "remove"}])
    with pytest.raises(AuditRunError) as error:
        _audited(world, "p_steps", nodes, f"T3:{T3_ID}")
    assert "T3: Own steps of p_steps" in str(error.value)
    assert ids(_audited(world, "p_plain", nodes, "T1:C").collect()) == ["s1", "s2"], "the place before still has the column"


def test_the_graph_of_the_staged_recipe_has_the_plot_below_its_place(tmp_path):
    graph = build_graph(Tier3World(tmp_path).raw())
    assert graph.plot_from("p_steps") == f"T3:{T3_ID}" and graph.plot_from("p_plain") == "T1:C"
