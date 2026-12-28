"""The engine of a tier is an argument of the key of that tier; the plot engine is in no table key (D-0240, D-0003, ADR-089).

The rule (one sentence): a key holds the engine of what it stores, and nothing else.
  - the tier-1 key of a table holds the effective tier-1 engine of that table and of everything upstream of it (the tier's own
    `data_engine`, else the recipe's); the engine of another table, one it does not read, is not in it (ADR-101);
  - the key of a named T2 holds the effective data engine of that place (its own `data_engine`, else the recipe's), and chains on the tier-1 key of its table (D-1473);
  - the plot engine (the recipe's or a plot entry's) is in no table key;
  - a later stage's engine never moves the key of an earlier stage.

The key functions only compare values, so a second engine is a stand-in string here ("engine-x"); the real engines of the app
are in `utils.engines`. Pure tests (a dictionary stands for the resolved recipe), then the same on recipe files.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_engine_keys.py -q
"""
import copy

import pytest

from utils import table_keys
from utils.table_keys import (
    TableKeyParts, canonical_hash, place_data_engine, place_key, table_key_parts, tier1_engines, tier1_key, tier1_material, tier2_key,
)

POLARS = "python-polars"
STAND_IN = "engine-x"
FILTER = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
DATA = "batch-1"


def recipe() -> dict:
    """Two tables (A, B), a join J of them with a named T2 `j2`, a table C with a named T2 `c2`, a plot on each named T2."""
    return {
        "id": "r",
        "data_engine": POLARS,
        "plot_engine": "python-plotnine",
        "data_schemas": {
            "A": {"input_fields": {"x": {"type": "utf8"}}, "tier1": {"steps": [FILTER]}},
            "B": {"input_fields": {"x": {"type": "utf8"}}, "tier1": {"steps": []}},
            "C": {"input_fields": {"x": {"type": "utf8"}}, "tier1": {"steps": []}, "tier2": {"c2": {"ui_label": "C2", "from": "C", "steps": [FILTER]}}},
        },
        "joins": {"J": {"from": ["A", "B"], "tier1": {"steps": []}, "tier2": {"j2": {"ui_label": "J2", "from": "J", "steps": [FILTER]}}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {
            "pj": {"ui_label": "pj", "from": "j2", "mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]},
            "pc": {"ui_label": "pc", "from": "c2", "mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}}}},
    }


def keys(raw: dict, data=DATA) -> dict:
    """What a session computes: the tier-1 key of each table (`A`, `B`, `C`, `J`) and the key of each named T2 (`J2` for `j2` of the join, `C2` for `c2` of the table C).
    Every source table has its own file content."""
    parts, _ = table_key_parts(raw)
    files = {ds: f"{data}:{ds}" for ds in ("A", "B", "C")}
    t1 = {table: tier1_key(parts[table], files) for table in ("A", "B", "C", "J")}
    return {**t1, "J2": place_key(raw, "j2", t1["J"]), "C2": place_key(raw, "c2", t1["C"])}


def moved(before: dict, after: dict) -> set:
    return {name for name in before if before[name] != after[name]}


# --- the engine of a tier is in the key of that tier ----------------------------------------------------------------------


def test_a_changed_tier1_engine_of_a_table_moves_its_key_and_the_keys_of_what_is_built_from_it_only():
    before = recipe()
    after = copy.deepcopy(before)
    after["data_schemas"]["A"]["tier1"]["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"A", "J", "J2"}


def test_a_changed_tier1_engine_of_a_join_moves_the_tier1_key_and_the_tier2_keys():
    before = recipe()
    after = copy.deepcopy(before)
    after["joins"]["J"]["tier1"]["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"J", "J2"}


def test_the_tier1_engine_of_a_table_moves_the_keys_of_the_tables_that_read_it_and_of_no_other_ADR_101():
    """The key is per table (ADR-101): the engine of table B moves B, the join J that reads it and the tier-2 key of J; table A,
    and table C that reads nothing of B (with its tier-2 key), keep theirs. Before ADR-101 one key per recipe moved them all."""
    before = recipe()
    after = copy.deepcopy(before)
    after["data_schemas"]["B"]["tier1"]["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"B", "J", "J2"}


def test_a_changed_tier2_engine_moves_only_the_tier2_key_of_that_collection():
    before = recipe()
    after = copy.deepcopy(before)
    after["joins"]["J"]["tier2"]["j2"]["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"J2"}


def test_a_changed_tier2_engine_of_a_table_plotted_directly_moves_only_its_tier2_key():
    before = recipe()
    after = copy.deepcopy(before)
    after["data_schemas"]["C"]["tier2"]["c2"]["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"C2"}


def test_a_tier2_engine_is_not_in_the_tier1_material_so_tier1_is_not_rebuilt_for_it():
    before = recipe()
    after = copy.deepcopy(before)
    after["joins"]["J"]["tier2"]["j2"]["data_engine"] = STAND_IN
    assert tier1_material(before) == tier1_material(after)
    assert tier1_engines(before) == tier1_engines(after)


def test_a_named_t2_with_no_steps_has_the_key_of_its_table_whatever_its_engine():
    """The place equals its table and nothing is stored (ADR-089 point 6): an engine written on a place with no step adds no part, the key of the place IS
    the key of its table (ADR-101 point 2: an empty part is left out). A place the recipe does not have has no key at all, never the key of the table."""
    raw = recipe()
    raw["joins"]["J"]["tier2"]["j2"].update({"data_engine": STAND_IN, "steps": []})
    assert place_key(raw, "j2", "T1") == "T1"
    raw["joins"]["J"].pop("tier2")
    with pytest.raises(KeyError):
        place_key(raw, "j2", "T1")


def recipe_with_t3() -> dict:
    """`recipe()` with a named T3 `c3` of the table C (it reads `c2`, has a step) and a plot `p3` that reads it."""
    raw = recipe()
    raw["data_schemas"]["C"]["tier3"] = {"c3": {"ui_label": "C3", "from": "c2", "steps": [FILTER]}}
    raw["analysis_groups"]["g"]["plots"]["p3"] = {"ui_label": "p3", "from": "c3", "mapping": {"x": "x"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    return raw


def keys_with_t3(raw: dict) -> dict:
    """`keys(raw)` and the key of the named T3 and of the plot that reads it, from the one function a session uses (`data_analysis_recipe_keys`)."""
    from types import SimpleNamespace
    from utils.table_keys import data_analysis_recipe_keys
    parts, coarse = table_key_parts(raw)
    loaded = SimpleNamespace(raw=raw, table_parts=parts, coarse_parts=coarse, data_analysis_recipe_sha256="r")
    held = data_analysis_recipe_keys(loaded, {ds: f"{DATA}:{ds}" for ds in ("A", "B", "C")})
    return {**keys(raw), "C3": held.place_key_of("c3"), "p3": held.plot_key_of("p3")}


def test_the_engine_of_a_named_t3_is_an_argument_of_its_own_key_and_of_the_keys_that_read_it_and_of_no_other():
    """The old promise 'the tier-3 engine of a plot entry is an argument of its `s3` part and of no other key', on the form with named places (D-1473): the engine written on the named T3
    `c3` moves `c3` and the plot that reads it, never the table C, the named T2 `c2` it reads, or any other key."""
    before = recipe_with_t3()
    after = copy.deepcopy(before)
    after["data_schemas"]["C"]["tier3"]["c3"]["data_engine"] = STAND_IN
    assert moved(keys_with_t3(before), keys_with_t3(after)) == {"C3", "p3"}


def test_a_named_t3_with_no_steps_has_the_key_of_the_named_t2_it_reads_whatever_its_engine():
    raw = recipe_with_t3()
    raw["data_schemas"]["C"]["tier3"]["c3"].update({"data_engine": STAND_IN, "steps": []})
    held = keys_with_t3(raw)
    assert held["C3"] == held["C2"] and held["p3"] == held["C2"], "no step, no part: the place and the plot that reads it have the key of the place it reads"


# --- the plot engine is in no table key ------------------------------------------------------------------------------------


def test_a_changed_plot_engine_of_the_recipe_moves_no_table_key():
    before = recipe()
    after = copy.deepcopy(before)
    after["plot_engine"] = STAND_IN
    assert keys(before) == keys(after)


def test_a_plot_engine_written_on_a_plot_entry_moves_no_table_key():
    before = recipe()
    after = copy.deepcopy(before)
    after["analysis_groups"]["g"]["plots"]["pj"]["plot_engine"] = STAND_IN
    assert keys(before) == keys(after)


def test_a_plot_engine_removed_from_the_recipe_moves_no_table_key():
    before = recipe()
    after = copy.deepcopy(before)
    del after["plot_engine"]
    assert keys(before) == keys(after)


# --- the recipe's engine is the default of a tier, and a later stage never moves an earlier key ----------------------------


def test_a_tier_with_no_engine_of_its_own_takes_the_recipes_and_the_key_is_the_same_as_when_it_is_written_on_the_tier():
    """The plan (3.2) says the key holds "the effective data engine" (the default and any override): the same value, written
    on the tier or inherited, is the same engine and so the same key. (Verified: `utils.engines.tier_engine`, also what the
    orchestrator runs.)"""
    inherited = recipe()
    written = copy.deepcopy(inherited)
    for table in written["data_schemas"].values():
        table["tier1"]["data_engine"] = POLARS
    written["joins"]["J"]["tier1"]["data_engine"] = POLARS
    written["joins"]["J"]["tier2"]["j2"]["data_engine"] = POLARS
    written["data_schemas"]["C"]["tier2"]["c2"]["data_engine"] = POLARS
    assert keys(inherited) == keys(written)


def test_the_recipe_engine_is_the_default_of_every_tier_so_changing_it_moves_every_key():
    before = recipe()
    after = copy.deepcopy(before)
    after["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"A", "B", "C", "J", "J2", "C2"}


def test_changing_the_recipe_engine_does_not_move_the_tier1_key_of_a_recipe_whose_tier1s_all_name_their_own():
    """A later stage's engine does not move an earlier key: when every tier 1 names its engine, the recipe's value only
    decides the tier-2 engines that name none."""
    before = recipe()
    for table in before["data_schemas"].values():
        table["tier1"]["data_engine"] = POLARS
    before["joins"]["J"]["tier1"]["data_engine"] = POLARS
    after = copy.deepcopy(before)
    after["data_engine"] = STAND_IN
    assert moved(keys(before), keys(after)) == {"J2", "C2"}


def test_a_recipe_whose_every_tier_names_its_own_engine_is_not_moved_by_the_recipe_engine():
    """The recipe's engine is only a default: where every tier writes its own, changing the default moves no key."""
    before = recipe()
    for table in before["data_schemas"].values():
        table["tier1"]["data_engine"] = POLARS
    before["joins"]["J"]["tier1"]["data_engine"] = POLARS
    before["joins"]["J"]["tier2"]["j2"]["data_engine"] = POLARS
    before["data_schemas"]["C"]["tier2"]["c2"]["data_engine"] = POLARS
    after = copy.deepcopy(before)
    after["data_engine"] = STAND_IN
    assert keys(before) == keys(after)


def test_a_named_t2_that_names_its_own_engine_follows_its_tier1_key_but_not_the_recipe_engine():
    """The key of a named T2 chains on the tier-1 key, so a tier 1 that takes the recipe's engine moves it; the engine of the place itself is
    its own value, not the recipe's."""
    before = recipe()
    before["joins"]["J"]["tier2"]["j2"]["data_engine"] = POLARS
    after = copy.deepcopy(before)
    after["data_engine"] = STAND_IN
    assert place_data_engine(before, "j2") == place_data_engine(after, "j2") == POLARS
    assert place_data_engine(after, "c2") == STAND_IN
    assert keys(before)["J2"] != keys(after)["J2"], "it still follows the tier-1 key of its join"


# --- the effective engines, read by the function the orchestrator runs ------------------------------------------------------


def test_the_effective_tier1_engines_are_listed_for_every_table_and_join():
    raw = recipe()
    raw["data_schemas"]["B"]["tier1"]["data_engine"] = STAND_IN
    assert tier1_engines(raw) == {"A": POLARS, "B": STAND_IN, "C": POLARS, "J": POLARS}


def test_the_effective_engine_of_a_named_place_is_its_own_else_the_recipes():
    raw = recipe()
    raw["joins"]["J"]["tier2"]["j2"]["data_engine"] = STAND_IN
    assert place_data_engine(raw, "j2") == STAND_IN
    assert place_data_engine(raw, "c2") == POLARS
    assert place_data_engine(raw, "not_a_place") is None, "a name the recipe does not hold has no engine, never the recipe's"


def test_a_recipe_that_names_no_engine_gives_a_key_that_says_so_and_never_a_default():
    """The checker refuses a recipe with no engine (T04); the key does not invent one: it holds None, so the same recipe with the
    engine written has another key."""
    bare = recipe()
    del bare["data_engine"]
    assert set(tier1_engines(bare).values()) == {None}
    assert all(keys(bare)[table] != keys(recipe())[table] for table in ("A", "B", "C", "J"))


def test_a_tier_written_as_a_list_or_not_at_all_does_not_break_the_keys():
    raw = recipe()
    raw["data_schemas"]["A"]["tier1"] = [FILTER]      # the old shape, refused by the checker, never keyed by a default
    del raw["data_schemas"]["B"]["tier1"]
    assert tier1_engines(raw)["A"] == POLARS and tier1_engines(raw)["B"] == POLARS
    assert isinstance(keys(raw)["A"], str)


# --- the key functions take the engine as an argument ----------------------------------------------------------------------


@pytest.mark.parametrize("name", ["tier1", "tier2"])
def test_every_key_function_changes_with_the_engine_it_is_given(name):
    if name == "tier1":
        one = tier1_key(TableKeyParts("A", canonical_hash({"A": POLARS}), "rC-x", ("A",)), {"A": DATA})
        other = tier1_key(TableKeyParts("A", canonical_hash({"A": STAND_IN}), "rC-x", ("A",)), {"A": DATA})
    else:
        one = tier2_key("T1", [FILTER], POLARS)
        other = tier2_key("T1", [FILTER], STAND_IN)
    assert one != other


def test_no_two_engines_give_the_same_key_for_the_same_steps():
    engines = ["python-polars", "engine-x", "engine-y", "", None]
    produced = {tier2_key("T1", [FILTER], e) for e in engines}
    assert len(produced) == len(engines)


def test_the_tier1_key_does_not_depend_on_the_order_the_engines_are_listed_in():
    one = TableKeyParts("J", canonical_hash({"A": POLARS, "B": STAND_IN}), "rC-x", ("A", "B"))
    other = TableKeyParts("J", canonical_hash({"B": STAND_IN, "A": POLARS}), "rC-x", ("A", "B"))
    assert tier1_key(one, {"A": DATA, "B": DATA}) == tier1_key(other, {"B": DATA, "A": DATA})


# --- the same recipe and data give the same keys, always -------------------------------------------------------------------


def test_the_same_recipe_and_data_give_the_same_keys_twice():
    assert keys(recipe()) == keys(recipe())
    assert keys(recipe()) == keys(copy.deepcopy(recipe()))


def test_the_same_recipe_with_another_key_order_gives_the_same_keys():
    shuffled = dict(reversed(list(recipe().items())))
    assert keys(recipe()) == keys(shuffled)


def test_other_data_gives_other_keys():
    assert moved(keys(recipe(), "d1"), keys(recipe(), "d2")) == {"A", "B", "C", "J", "J2", "C2"}


# --- the cache version ------------------------------------------------------------------------------------------------------


def test_the_cache_version_is_10_and_a_version_6_key_is_another_key(monkeypatch):
    assert table_keys.ENGINE_CACHE_VERSION == "10"
    raw = recipe()
    now = keys(raw)
    monkeypatch.setattr(table_keys, "ENGINE_CACHE_VERSION", "6")
    assert moved(now, keys(raw)) == {"A", "B", "C", "J", "J2", "C2"}
