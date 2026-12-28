"""The keys of an audit copy: the audit parts `a1`, `a2`, `a3` (ADR-101 point 2, D-0025, D-1280), in the `from:` form (D-1473: the key of a place is the key of the place it reads plus its own part).

    T1 = E . rC . dC . [a1]       T2 = key(what it reads) . [s2] . [a2]       T3 = key(what it reads) . [s3] . [a3]       a plot has the key of the place its `from:` names

The audit steps of a copy (the steps with an audit id) are NOT part of the definition parts (`rC`, `s2`, `s3`: they hold the recipe's own steps only): they enter as the audit parts,
built from the audit operations of that place "without reasons, dates or initials" (the steps without their `id` and `comment`, in list order). An empty part is left out. An audit step at the tier 1 of a table
reaches the keys downstream of it the way an upstream definition does. Every audit step stands after the recipe's own steps (what the app writes).

What is proved, on a staged recipe (tables A, B and X; the join J of A and B with a named T2 `j_t2` and a named T3 `j_t3`; a named T2 `a_t2` and a named T3 `a_t3` of A; plots on `j_t3`, on `a_t3`, on X and
on A) and on EVERY shipped recipe:
- a copy with no audit step has exactly the keys of the original, for every table, place and plot;
- a step at a place moves the keys of that place and of everything built from it, and no other (the sets are read from the recipe graph, not from the code under test);
- the form of each key (the labelled parts, in order); the empty parts left out;
- a change of the reason, of the id or of a note only moves no key; a change of the operation, of its place or of the order of two steps does;
- two different audits never share a key (a pool of audits, the keys of every node compared);
- computing the keys never changes the copy (a reason is never lost on the way); removing the step gives the original keys back; the coarse (fail-safe) keys hold the audit steps too;
- a step for ONE plot gets the key of the place the audit made for it (`a2` alone after the key of the table it reads).

Mutation index (each seen failing): MUTATION K1 the audit parts are left out of the keys (a copy has the keys of the original); K2 the audit step is left IN the definition of a table (a copy has other keys than its
original).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_keys.py -q
"""
import copy
import glob
import re
from pathlib import Path

import pytest

from utils.config_loader import ConfigManager
from utils.audit_copy import AuditCopyError, add_step, add_step_for_plot, all_audit_steps, remove_step, start_audit
from utils.recipe_graph import RecipeGraph, RecipeGraphError, build_graph
from utils.recipe_tiers import audit_steps_of, collection_bodies, place_parts
from utils.table_keys import (
    LoadedDataAnalysisRecipe, ResolvedRecipe, clear_data_analysis_recipe_cache, data_analysis_recipe_keys, table_definition_for_key, table_key_parts)

ROOT = Path(__file__).resolve().parents[2]
SHIPPED = sorted(p for p in glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
                 + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml")) if not p.endswith(".data.yaml"))
HEX = "[0-9a-f]{32}"
T1_AUDIT = re.compile(rf"^E-{HEX}\.rC-{HEX}\.dC-{HEX}\.a1-{HEX}$")
FILTER_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
FILTER_B = {"action": "modif_filter", "column": "group", "op": "eq", "value": "B", "na": "remove"}
DROP = {"action": "polars_drop", "columns": ["note"]}      # a column no plot draws: a column a plot draws cannot be dropped through the audit (D-0782 b, D-0927)
FILES = {"A": "a1", "B": "b1", "X": "x1"}
AUD = "1a2b3c4d"
ID1 = f"audit_{AUD}_1"
WHY = "the reason"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def table(name: str) -> dict:
    return {"ui_label": name, "source": {"type": "local_tsv"}, "null_values": [], "strip": False,
            "completion": {"marker": f"{name}_not_in_original_data", "meaning": "no result for this entity"},
            "input_fields": {"id": {"original_name": "id", "type": "String", "is_entity_id": True},
                             "group": {"original_name": "group", "type": "Categorical"},
                             "note": {"original_name": "note", "type": "String"}},
            "tier1": {"steps": []}}


def plot(source: str) -> dict:
    return {"ui_label": "P", "from": source, "mapping": {"x": "group"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}


def staged_recipe() -> dict:
    a = table("A")
    a["tier2"] = {"a_t2": {"ui_label": "A cleaned", "from": "A", "steps": [FILTER_A]}}
    a["tier3"] = {"a_t3": {"ui_label": "A summary", "from": "a_t2", "steps": [FILTER_B]}}
    return {
        "id": "staged", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine", "info": {"ui_label": "Staged"},
        "data_schemas": {"A": a, "B": table("B"), "X": table("X")},
        "joins": {"J": {"ui_label": "J", "from": ["A", "B"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]},
                        "tier2": {"j_t2": {"ui_label": "J cleaned", "from": "J", "steps": [FILTER_A]}},
                        "tier3": {"j_t3": {"ui_label": "J summary", "from": "j_t2", "steps": [FILTER_B]}}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"pj": plot("j_t3"), "pa": plot("a_t3"), "px": plot("X"), "pq": plot("A")}}},
    }


def keys_of(raw: dict, files=None):
    parts, coarse = table_key_parts(raw)
    loaded = LoadedDataAnalysisRecipe(path="", config=ResolvedRecipe(raw), files=(), signature=(), data_analysis_recipe_sha256="x", table_parts=parts, coarse_parts=coarse)
    return data_analysis_recipe_keys(loaded, FILES if files is None else files)


def all_keys(raw: dict, files=None) -> dict:
    """{node id: key} of every table (`T1:`), named place (`T2:`, `T3:`, `PS:`) and plot (`P:`) of a recipe, computed as `data_analysis_recipe_keys` computes them."""
    keys = keys_of(raw, files)
    found = {}
    for node in build_graph(raw).nodes():
        kind, _, name = node.partition(":")
        if kind == "T1":
            found[node] = keys.tier1_key_of(name)
        elif kind in ("T2", "T3", "PS"):
            found[node] = keys.place_key_of(name)
        elif kind == "P":
            found[node] = keys.plot_key_of(name)
    return found


def moved(before: dict, after: dict) -> set:
    return {name for name in before if before[name] != after[name]}


def with_step(raw: dict, place: str, step=FILTER_B, comment=WHY) -> dict:
    audit = start_audit(raw, AUD)
    add_step(audit, place, step, comment)
    return audit.recipe


def with_steps(raw: dict, *added) -> dict:
    audit = start_audit(raw, AUD)
    for place, step in added:
        add_step(audit, place, step, WHY)
    return audit.recipe


def downstream(raw: dict, node: str) -> set:
    """The node and every table, place and plot that is built from it, from the recipe graph."""
    graph = build_graph(raw)
    return {node} | {n for n in graph.lineage_forward(node) if n.split(":")[0] in ("T1", "T2", "T3", "PS", "P")}


# =====================================================================================================================
# A copy with no audit step has the keys of the original
# =====================================================================================================================


def test_a_copy_with_no_audit_step_has_exactly_the_keys_of_the_original():
    raw = staged_recipe()
    assert all_keys(start_audit(raw, AUD).recipe) == all_keys(raw)


def test_the_audit_steps_are_out_of_the_definition_of_a_table():
    raw = staged_recipe()
    audit = with_step(raw, "T1:A")
    assert audit_steps_of(audit["data_schemas"]["A"], "tier1"), "the copy holds the step, in the steps of its tier"
    assert table_definition_for_key(audit["data_schemas"]["A"]) == table_definition_for_key(raw["data_schemas"]["A"])
    assert not audit_steps_of(table_definition_for_key(audit["data_schemas"]["A"]), "tier1")


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_on_every_shipped_recipe_a_copy_with_no_audit_step_has_the_keys_of_the_original(path):
    raw = ConfigManager(path).raw_config
    files = {ds: f"hash-{ds}" for ds in collection_bodies(raw)}
    audit = start_audit(raw, AUD).recipe
    assert all_audit_steps(audit) == []
    assert all_keys(audit, files) == all_keys(raw, files)
    assert table_key_parts(audit) == table_key_parts(raw)


# =====================================================================================================================
# Which keys a step moves, on the staged recipe
# =====================================================================================================================

MOVES = {
    "T1:A": {"T1:A", "T2:a_t2", "T3:a_t3", "T1:J", "T2:j_t2", "T3:j_t3", "P:pa", "P:pj", "P:pq"},
    "T1:B": {"T1:B", "T1:J", "T2:j_t2", "T3:j_t3", "P:pj"},
    "T1:J": {"T1:J", "T2:j_t2", "T3:j_t3", "P:pj"},
    "T1:X": {"T1:X", "P:px"},
    "T2:a_t2": {"T2:a_t2", "T3:a_t3", "P:pa"},
    "T2:j_t2": {"T2:j_t2", "T3:j_t3", "P:pj"},
    "T3:a_t3": {"T3:a_t3", "P:pa"},
    "T3:j_t3": {"T3:j_t3", "P:pj"},
}


@pytest.mark.parametrize("place", sorted(MOVES))
def test_a_step_moves_the_keys_after_it_and_no_other(place):
    """MUTATION K1: with the audit parts left out of the keys nothing moves and every case fails."""
    raw = staged_recipe()
    assert moved(all_keys(raw), all_keys(with_step(raw, place))) == MOVES[place]


def test_the_sets_of_the_staged_recipe_are_the_ones_the_recipe_graph_gives():
    raw = staged_recipe()
    for place, expected in MOVES.items():
        assert expected == downstream(raw, place), place


def test_a_step_at_tier_1_of_a_table_reaches_the_join_that_reads_it_as_an_upstream_definition_does():
    """The reach of `a1` is that of `rC`: the join's key moves for a step at either ingredient and at the join itself, and an unrelated table's does not."""
    raw = staged_recipe()
    changed_definition = copy.deepcopy(raw)
    changed_definition["data_schemas"]["A"]["tier1"]["steps"] = [FILTER_B]
    audit = with_step(raw, "T1:A")
    assert {n for n in moved(all_keys(raw), all_keys(changed_definition)) if n.startswith("T1:")} == {n for n in moved(all_keys(raw), all_keys(audit)) if n.startswith("T1:")}


# =====================================================================================================================
# The form of a key
# =====================================================================================================================


def test_the_audit_part_of_tier_1_comes_after_the_data_part_and_only_when_there_is_a_step():
    raw = staged_recipe()
    keys = all_keys(with_step(raw, "T1:A"))
    assert T1_AUDIT.match(keys["T1:A"]) and T1_AUDIT.match(keys["T1:J"])
    assert not T1_AUDIT.match(keys["T1:B"]) and not T1_AUDIT.match(keys["T1:X"])
    assert keys["T1:A"].startswith(all_keys(raw)["T1:A"] + ".a1-")


def test_the_audit_part_of_tier_2_comes_after_s2_and_a_tier_1_audit_part_comes_before_both():
    raw = staged_recipe()
    base = all_keys(raw)
    keys = all_keys(with_step(raw, "T2:j_t2"))
    assert re.fullmatch(rf"{re.escape(base['T2:j_t2'])}\.a2-{HEX}", keys["T2:j_t2"]), "after the s2 part"
    assert keys["T1:J"] == base["T1:J"], "a tier-2 step moves no tier-1 key"
    both = all_keys(with_steps(raw, ("T1:J", FILTER_B), ("T2:j_t2", FILTER_B)))["T2:j_t2"]
    assert re.fullmatch(rf"E-{HEX}\.rC-{HEX}\.dC-{HEX}\.a1-{HEX}\.s2-{HEX}\.a2-{HEX}", both), both


def test_the_audit_part_of_tier_3_comes_after_s3_and_after_a_tier_2_audit_part():
    raw = staged_recipe()
    base = all_keys(raw)
    assert re.fullmatch(rf"{re.escape(base['T3:a_t3'])}\.a3-{HEX}", all_keys(with_step(raw, "T3:a_t3"))["T3:a_t3"])
    every = with_steps(raw, ("T1:A", FILTER_B), ("T2:a_t2", FILTER_B), ("T3:a_t3", FILTER_B))
    keys = all_keys(every)
    assert re.fullmatch(rf"E-{HEX}\.rC-{HEX}\.dC-{HEX}\.a1-{HEX}\.s2-{HEX}\.a2-{HEX}\.s3-{HEX}\.a3-{HEX}", keys["T3:a_t3"]), keys["T3:a_t3"]
    assert keys["P:pa"] == keys["T3:a_t3"], "a plot has the key of the place its from: names"


def test_a_step_for_one_plot_gets_the_place_the_audit_made_and_its_key_is_the_table_key_and_the_audit_part_alone():
    """pq reads the table A, which the join and a_t2 also read: the audit makes a named T2 for pq, which holds no step of the author's."""
    raw = staged_recipe()
    audit = start_audit(raw, AUD)
    place, _ = add_step_for_plot(audit, "pq", FILTER_B, WHY)
    assert place == "T2:audit_for_pq"
    base, keys = all_keys(raw), all_keys(audit.recipe)
    assert re.fullmatch(rf"{re.escape(base['T1:A'])}\.a2-{HEX}", keys["T2:audit_for_pq"]), keys["T2:audit_for_pq"]
    assert keys["P:pq"] == keys["T2:audit_for_pq"]
    assert moved(base, keys) == {"P:pq"}, "the step reaches no other key: not the table A, not the join, not the plot beside it"


# =====================================================================================================================
# What the audit part is made of
# =====================================================================================================================


def test_a_change_of_the_reason_of_the_id_or_of_a_note_only_moves_no_key():
    raw = staged_recipe()
    one = with_step(raw, "T1:A", comment="first reason")
    other = copy.deepcopy(one)
    step = audit_steps_of(other["data_schemas"]["A"], "tier1")[-1]
    step["comment"] = "an entirely different reason"
    step["id"] = "audit_ffffffff_42"
    assert all_keys(one) == all_keys(other)
    assert [s.step["comment"] for s in all_audit_steps(one)] == ["first reason"], "the copy that was compared is not changed"


def test_computing_the_keys_never_changes_the_copy_so_a_reason_is_never_lost_on_the_way():
    raw = staged_recipe()
    audit = with_steps(raw, ("T1:A", FILTER_B), ("T2:j_t2", FILTER_A), ("T3:a_t3", DROP))
    before = copy.deepcopy(audit)
    all_keys(audit)
    table_key_parts(audit)
    table_definition_for_key(audit["data_schemas"]["A"])
    assert audit == before
    assert [s.step["comment"] for s in all_audit_steps(audit)] == [WHY] * 3


@pytest.mark.parametrize("place", sorted(MOVES))
def test_a_change_of_the_operation_moves_the_same_keys(place):
    raw = staged_recipe()
    first, second = with_step(raw, place, FILTER_A), with_step(raw, place, FILTER_B)
    assert moved(all_keys(first), all_keys(second)) == MOVES[place]


def test_the_place_is_part_of_the_key_the_same_step_at_two_places_is_two_keys():
    raw = staged_recipe()
    assert all_keys(with_step(raw, "T1:A"))["T1:A"] != all_keys(with_step(raw, "T1:B"))["T1:B"]
    assert all_keys(with_step(raw, "T2:j_t2"))["T2:j_t2"] != all_keys(with_step(raw, "T3:j_t3"))["T3:j_t3"]
    one, other = all_keys(with_step(raw, "T1:A")), all_keys(with_step(raw, "T2:a_t2"))
    assert one["T2:a_t2"] != other["T2:a_t2"], "the same step at tier 1 and at tier 2 of a table is not the same table"


def test_the_order_of_two_audit_steps_matters_and_two_steps_are_not_one():
    raw = staged_recipe()
    forward = with_steps(raw, ("T1:A", FILTER_B), ("T1:A", DROP))
    backward = with_steps(raw, ("T1:A", DROP), ("T1:A", FILTER_B))
    single = with_step(raw, "T1:A", FILTER_B)
    keys = [all_keys(x)["T1:A"] for x in (forward, backward, single)]
    assert len(set(keys)) == 3


def test_an_audit_step_and_an_original_step_that_look_alike_are_not_the_same_key():
    """The same operation written by the recipe's author (in the definition, `rC`) and added by the audit (`a1`) give different keys: the audit is visible in the key."""
    raw = staged_recipe()
    written = copy.deepcopy(raw)
    written["data_schemas"]["A"]["tier1"]["steps"].append(FILTER_B)
    assert all_keys(written)["T1:A"] != all_keys(with_step(raw, "T1:A", FILTER_B))["T1:A"]


def test_the_engine_of_the_place_is_an_argument_of_the_audit_part_of_tier_2_and_tier_3():
    raw = staged_recipe()
    audit = with_steps(raw, ("T2:a_t2", FILTER_B), ("T3:j_t3", FILTER_B))
    other = copy.deepcopy(audit)
    other["data_schemas"]["A"]["tier2"]["a_t2"]["data_engine"] = "engine-x"
    other["joins"]["J"]["tier3"]["j_t3"]["data_engine"] = "engine-y"
    assert {"T2:a_t2", "T3:a_t3", "T3:j_t3"} <= moved(all_keys(audit), all_keys(other))


# =====================================================================================================================
# Remove, and the fail-safe keys
# =====================================================================================================================


@pytest.mark.parametrize("place", sorted(MOVES))
def test_removing_the_step_gives_the_original_keys_back(place):
    raw = staged_recipe()
    audit = start_audit(raw, AUD)
    add_step(audit, place, FILTER_B, WHY)
    assert all_keys(audit.recipe) != all_keys(raw)
    remove_step(audit, ID1)
    assert all_keys(audit.recipe) == all_keys(raw)


def test_a_recipe_the_graph_cannot_draw_has_coarse_keys_that_hold_the_audit_steps_too():
    """The fail-safe form (ADR-101 point 3): the definition is the whole recipe; the audit part is that of every table."""
    raw = staged_recipe()
    raw["joins"]["J"]["from"].append("NOT_A_TABLE")
    with pytest.raises(RecipeGraphError):      # the graph cannot be drawn for THIS reason (a table the join reads does not exist), not for any other
        build_graph(raw)
    parts, _ = table_key_parts(raw)
    assert parts and all(p.coarse for p in parts.values())
    base = {t: p for t, p in parts.items()}
    audit_parts, _ = table_key_parts(with_step(raw, "T1:A"))
    assert all(p.audit for p in audit_parts.values()), "a coarse key holds every table's audit steps"
    assert not any(p.audit for p in base.values())
    first, _ = table_key_parts(with_step(raw, "T1:A", FILTER_A))
    second, _ = table_key_parts(with_step(raw, "T1:A", FILTER_B))
    assert first["A"].audit != second["A"].audit


# =====================================================================================================================
# Every shipped recipe: the sets of moved keys are the ones of the recipe graph
# =====================================================================================================================


def audit_places(graph: RecipeGraph) -> list:
    """The places a step may be written at: every table (not the metadata, D-0632) and every named T2 or T3 of the recipe."""
    return [n for n in graph.nodes() if n.split(":")[0] in ("T1", "T2", "T3") and graph.node(n).name != "metadata_schema"]


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_on_every_shipped_recipe_a_step_moves_the_keys_after_it_and_no_other(path):
    raw = ConfigManager(path).raw_config
    files = {ds: f"hash-{ds}" for ds in collection_bodies(raw)}
    base = all_keys(raw, files)
    for place in audit_places(build_graph(raw)):
        audit = start_audit(raw, AUD)
        try:
            add_step(audit, place, FILTER_B, WHY)
        except AuditCopyError:
            continue                    # a place the audit may not write at
        expected = {n for n in downstream(raw, place) if n in base}
        assert moved(base, all_keys(audit.recipe, files)) == expected, place
        remove_step(audit, ID1)
        assert all_keys(audit.recipe, files) == base, f"{place}: removing the step gives the original keys back"


# =====================================================================================================================
# Two audits never share a key, and the order inside a tier is the engine's: the author's steps, then the audit's
# =====================================================================================================================


def _staged_with_original_steps() -> dict:
    raw = staged_recipe()
    raw["data_schemas"]["A"]["tier1"]["steps"] = [DROP]
    raw["joins"]["J"]["tier1"]["steps"] = raw["joins"]["J"]["tier1"]["steps"] + [DROP]
    return raw


def _signature(audit: dict) -> tuple:
    """What an audit adds, as a comparable value: for every place the list of its audit operations in order (no id, no reason)."""
    return tuple((s.place, tuple(sorted((k, repr(v)) for k, v in s.step.items() if k not in ("id", "comment")))) for s in all_audit_steps(audit))


def test_two_different_audits_never_share_a_key():
    """The key says which audit steps the table has: the operations, their places and their order. A pool of audits over a recipe that has author's steps in the same tiers; every pair that differs
    in what it adds differs in at least one key, and equal additions give equal keys (the keys are not about the audit's id)."""
    raw = _staged_with_original_steps()
    pool = [
        [("T1:A", FILTER_A)], [("T1:A", FILTER_B)], [("T1:A", DROP)], [("T1:B", FILTER_A)], [("T1:J", FILTER_A)], [("T2:j_t2", FILTER_A)], [("T2:a_t2", FILTER_A)],
        [("T3:a_t3", FILTER_A)], [("T1:A", FILTER_A), ("T1:A", FILTER_B)], [("T1:A", FILTER_B), ("T1:A", FILTER_A)], [("T1:A", FILTER_A), ("T2:a_t2", FILTER_A)],
        [("T1:A", FILTER_A), ("T1:B", FILTER_A)], [("T1:A", FILTER_A), ("T1:A", FILTER_A)], [],
    ]
    audits = [with_steps(raw, *added) for added in pool]
    assert all_keys(audits[-1]) == all_keys(raw)
    audits.append(with_steps(raw, *pool[0]))          # one audit twice: without it no two signatures are equal and the check in the loop never runs
    assert len({_signature(a) for a in audits}) < len(audits)
    seen = {}
    for audit in audits:
        key = tuple(sorted(all_keys(audit).items()))
        signature = _signature(audit)
        if signature in seen:
            assert seen[signature] == key
        seen[signature] = key
    assert len(set(seen.values())) == len(seen), "two different audits gave the same keys"
    elsewhere = start_audit(raw, "ffffffff")
    add_step(elsewhere, "T1:A", FILTER_A, "another reason")
    assert all_keys(elsewhere.recipe) == all_keys(with_step(raw, "T1:A", FILTER_A)), "the audit id and the reason are in no key"


@pytest.mark.parametrize("place", ["T1:A", "T1:J", "T2:j_t2", "T3:a_t3"])
def test_an_operation_written_by_the_author_at_the_end_of_a_list_and_the_same_one_added_by_the_audit_are_two_keys(place):
    """The same operation in the author's list (in the definition) and in the audit list is two different recipes for the audit (the audit is visible in the key), and the author's list and the
    audit list are in different parts: there is no position to confuse."""
    raw = _staged_with_original_steps()
    written = copy.deepcopy(raw)
    kind, name = place.split(":")
    if kind == "T1":
        collection_bodies(written)[name]["tier1"]["steps"].append(FILTER_B)
    else:
        for body in collection_bodies(written).values():
            held = body.get("tier2" if kind == "T2" else "tier3") or {}
            if name in held:
                held[name]["steps"].append(FILTER_B)
    assert all_keys(written)[place] != all_keys(with_step(raw, place, FILTER_B))[place]


def test_a_step_moved_from_the_authors_list_to_the_audit_list_is_another_key():
    raw = _staged_with_original_steps()
    moved_copy = copy.deepcopy(raw)
    moved_copy["data_schemas"]["A"]["tier1"]["steps"] = [{**DROP, "id": ID1, "comment": WHY}]
    assert all_keys(moved_copy)["T1:A"] != all_keys(raw)["T1:A"]
    assert all_keys(moved_copy)["T1:A"] != all_keys(start_audit(raw, AUD).recipe)["T1:A"]


def test_with_the_author_steps_in_place_the_reason_and_the_id_move_no_key_and_removing_gives_the_original_back():
    raw = _staged_with_original_steps()
    base = all_keys(raw)
    for place in MOVES:
        one = all_keys(with_step(raw, place, comment="a"))
        assert one == all_keys(with_step(raw, place, comment="another reason")), place
        audit = start_audit(raw, AUD)
        add_step(audit, place, FILTER_B, WHY)
        remove_step(audit, ID1)
        assert all_keys(audit.recipe) == base, place


def test_the_own_steps_of_a_place_are_not_in_the_audit_part():
    """`place_parts` splits the steps of a place into the author's and the audit's: only the audit's enter `a2` and `a3`."""
    raw = with_step(staged_recipe(), "T2:j_t2")
    plain, audit = place_parts(raw, "j_t2")
    assert plain == [FILTER_A] and [step["action"] for step in audit] == ["modif_filter"]
