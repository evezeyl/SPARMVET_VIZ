"""The audit on a table that went through `step_complete` (item 514), with the real engine on a small recipe written to disk.

The tables: `hits` (one line per sample and gene) and the metadata. Sample s3 is the one that is removed; the gene tetA is found in s3 only, so it shows where the
lines a removal leaves or takes with it go. Two places for the completion: in the join (after the place of the hits, where an audit step is written, so the removal
comes FIRST) and in the tier 1 of the hits (an audit step at that place is written after it, so the removal comes SECOND).
"""
from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from utils.audit_copy import AuditCopyError, start_audit
from utils.recipe_check import check_recipe
from utils.recipe_graph import build_graph
from utils.remove_from_all import apply as remove_apply
from utils.remove_from_all import describe as remove_describe

from app.modules.audit_readers import AFTER_COMPLETE_SENTENCE, readers_notice
from app.tests.uncertain_drop_world import AUD, World, step_drop

COMPLETE = {"action": "step_complete", "columns": ["sample_id", "gene"], "new_column": "added_line"}
JOIN_METADATA = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
PLOT = {"Q": {"target_dataset": "J", "mapping": {"x": "sample_id", "y": "gene"}, "layers": [{"name": "geom_tile", "params": {}}]}}

# written by hand: the pairs of the three samples and the three genes
HITS = [("s1", "blaTEM", 99), ("s1", "sul2", 90), ("s2", "blaTEM", 80), ("s3", "tetA", 70)]


def _tables():
    return {"hits": pl.DataFrame(HITS, schema=["sample_id", "gene", "identity"], orient="row"),
            "metadata_schema": pl.DataFrame({"sample_id": ["s1", "s2", "s3"], "lab": ["north", "south", "east"]})}


def _world(tmp_path: Path, completion_in: str) -> World:
    hits = {"tier1": [dict(COMPLETE)]} if completion_in == "hits" else {}
    steps = [dict(COMPLETE), dict(JOIN_METADATA)] if completion_in == "join" else [dict(JOIN_METADATA)]
    return World(tmp_path, _tables(), {"hits": hits, "metadata_schema": {}},
                 joins={"J": {"ui_label": "J", "from": ["hits", "metadata_schema"], "tier1": {"steps": steps}}},
                 plots={name: dict(entry) for name, entry in PLOT.items()})


def _cells(frame: pl.DataFrame, *columns: str) -> set:
    return set(frame.select(columns).iter_rows())


def _condition(column: str, op: str, value, na: str = "remove") -> dict:
    return {"action": "modif_filter", "column": column, "op": op, "value": value, "na": na}


def _new_errors(world: World, audit) -> set:
    """What the check of a session's copy (profile `audit`, the recipe alone) says of the copy and did not say of the original."""
    said = {(p.code, p.path, p.message) for p in check_recipe(world.original.raw, profile="audit").errors}
    return {(p.code, p.path, p.message) for p in check_recipe(audit.recipe, profile="audit").errors} - said


def _built(world: World, audit):
    built = world.audit_built(audit)
    assert built.error is None, built.error
    return built.tables


def test_the_recipe_before_any_audit_step_has_every_pair_of_the_hits(tmp_path):
    world = _world(tmp_path, "join")
    table = world.original_built().tables["T1:J"]
    assert _cells(table, "sample_id", "gene", "identity", "added_line") == {
        ("s1", "blaTEM", 99, False), ("s1", "sul2", 90, False), ("s1", "tetA", None, True),
        ("s2", "blaTEM", 80, False), ("s2", "sul2", None, True), ("s2", "tetA", None, True),
        ("s3", "blaTEM", None, True), ("s3", "sul2", None, True), ("s3", "tetA", 70, False)}
    # the completion comes before the join of the metadata, so an added line has its sample's metadata
    assert _cells(table, "sample_id", "lab") == {("s1", "north"), ("s2", "south"), ("s3", "east")}


def test_a_sample_removed_before_the_completion_does_not_come_back(tmp_path):
    world = _world(tmp_path, "join")
    table = _built(world, world.copy_with("T1:hits", _condition("sample_id", "ne", "s3")))["T1:J"]
    # s3 has no line; tetA, which only s3 had, has no line either
    assert _cells(table, "sample_id", "gene") == {("s1", "blaTEM"), ("s1", "sul2"), ("s2", "blaTEM"), ("s2", "sul2")}


def test_remove_from_all_reaches_the_place_of_the_hits_and_the_sample_does_not_come_back(tmp_path):
    world = _world(tmp_path, "join")
    option = remove_describe(world.original.raw, "sample_id", plans=world.plans)
    assert option.offered and "T1:hits" in [p.place for p in option.places]
    audit = start_audit(world.original.raw, AUD)
    remove_apply(audit, option, ["s3"], "bad run", plans=world.plans)
    tables = _built(world, audit)
    assert _cells(tables["T1:J"], "sample_id", "gene") == {("s1", "blaTEM"), ("s1", "sul2"), ("s2", "blaTEM"), ("s2", "sul2")}
    assert _cells(tables["T1:hits"], "sample_id") == {("s1",), ("s2",)}


def test_a_removal_after_the_completion_keeps_the_empty_lines_of_the_other_samples_and_the_app_says_so(tmp_path):
    world = _world(tmp_path, "hits")
    table = _built(world, world.copy_with("T1:hits", _condition("sample_id", "ne", "s3")))["T1:J"]
    assert _cells(table, "sample_id", "gene", "identity") == {
        ("s1", "blaTEM", 99), ("s1", "sul2", 90), ("s1", "tetA", None),
        ("s2", "blaTEM", 80), ("s2", "sul2", None), ("s2", "tetA", None)}
    notice = readers_notice(build_graph(world.original.raw), ["T1:hits", "T1:J"], lambda node: node)
    assert [line for line in notice if AFTER_COMPLETE_SENTENCE in line] == [f"T1:hits: {AFTER_COMPLETE_SENTENCE}", f"T1:J: {AFTER_COMPLETE_SENTENCE}"]


def test_the_sentence_is_said_only_after_the_completion_and_only_for_a_condition(tmp_path):
    world = _world(tmp_path, "join")
    graph = build_graph(world.original.raw)
    assert AFTER_COMPLETE_SENTENCE not in " ".join(readers_notice(graph, ["T1:hits", "T1:metadata_schema"], lambda node: node))
    assert AFTER_COMPLETE_SENTENCE in " ".join(readers_notice(graph, ["T1:J"], lambda node: node))
    assert AFTER_COMPLETE_SENTENCE not in " ".join(readers_notice(graph, ["T1:J"], lambda node: node, kind_is_filter=False))


@pytest.mark.parametrize("na, expected", [
    ("remove", {("s1", "blaTEM"), ("s1", "sul2")}),                     # the added lines have no identity: the choice of the condition removes them
    ("keep", {("s1", "blaTEM"), ("s1", "sul2"), ("s1", "tetA"), ("s2", "sul2"), ("s2", "tetA"), ("s3", "blaTEM"), ("s3", "sul2")}),
])
def test_a_condition_after_the_completion_treats_an_added_line_as_an_empty_value(tmp_path, na, expected):
    world = _world(tmp_path, "join")
    table = _built(world, world.copy_with("T1:J", _condition("identity", "ge", 85, na)))["T1:J"]
    assert _cells(table, "sample_id", "gene") == expected


@pytest.mark.parametrize("completion_in, place, column", [
    ("join", "T1:hits", "identity"),     # before the completion
    ("join", "T1:J", "identity"),        # after it
    ("join", "T1:J", "added_line"),
    ("join", "T1:J", "lab"),
    ("hits", "T1:hits", "identity"),
    ("hits", "T1:J", "identity"),
    ("hits", "T1:J", "added_line"),
])
def test_a_column_the_step_does_not_name_can_be_dropped_with_the_engine_and_with_the_recipe_alone(tmp_path, completion_in, place, column):
    world = _world(tmp_path, completion_in)
    for with_plan in (True, False):
        facts = world.facts(place, column, with_plan=with_plan)
        assert not facts.refused, (with_plan, facts)
    audit = world.copy_with(place, step_drop(column))
    table = _built(world, audit)["T1:J"]
    assert column not in table.columns and table.height == 9
    # the check of a session's copy has the recipe alone: it must not refuse what HOME wrote with the engine's plan
    assert _new_errors(world, audit) == set()


@pytest.mark.parametrize("column", ["sample_id", "gene"])
def test_a_column_the_step_names_cannot_be_dropped_before_it(tmp_path, column):
    world = _world(tmp_path, "join")
    with pytest.raises(AuditCopyError) as refused:
        world.copy_with("T1:hits", step_drop(column))
    assert "step_complete" in str(refused.value) or "join" in str(refused.value)


def test_a_condition_on_the_marker_is_accepted_and_runs(tmp_path):
    world = _world(tmp_path, "join")
    audit = world.copy_with("T1:J", _condition("added_line", "eq", False))
    assert _built(world, audit)["T1:J"].height == len(HITS)
    assert _new_errors(world, audit) == set()
    run = world.run(audit)
    assert run is not None and AUD
