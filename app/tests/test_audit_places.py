"""The audit steps written at a place (HOME audit): `app/modules/audit_places.py`, in the `from:` form (FROM-KEYWORD-FORMAT S5; study 7.1, 9.3; D-1456, D-1469, D-1475).

A plot is never a place: a step lives at a tier 1, a named T2 or a named T3, and reaches every plot that reads that place or a place below it (D-1475). What is proved, on the recipe of
`app/tests/from_s5_recipes.py` (p_3 and p_3b both read the named T3 t3a):
- `plots_below` lists each plot once, in the order of the recipe, for every kind of place;
- a plot is reached by a step at the node its `from:` names and at every node above it, and by no other (a sibling place, another table, a place the recipe does not have);
- two plots on one shared named T3 are both reached by a step at it (the screen lists them before the step is added);
- a join reads the TIER 1 of its tables: a step at a named T2 of a table does not reach the join;
- the words and the records name a named place by its id and by its `ui_label`.

The audit copy that WRITES these steps (`utils.audit_copy`) is S6's: its tests stay strict xfail until S6 is merged.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_places.py -q
"""
import pytest

from app.modules.audit_places import (audit_copy_for, nodes_reaching_node, nodes_reaching_plot, place_line, place_step_records, place_words, plots_below,
                                      steps_changing_place, steps_changing_table)
from app.tests.from_s5_recipes import raw
from utils.recipe_graph import build_graph


def node(place, node_id=None):
    return {"id": node_id or f"n_{place}", "node_type": "filter_row", "place": place, "params": {"column": "group", "op": "ne", "value": "x", "na": "keep"}, "reason": "r",
            "created_at": "t", "active": True}


@pytest.fixture()
def graph():
    return build_graph(raw())


def test_plots_below_lists_each_plot_once_in_the_order_of_the_recipe(graph):
    assert plots_below(graph, ["T1:T"]) == ["p_t", "p_a", "p_3", "p_3b", "p_b", "p_j"]      # the table, its places and the join that reads its tier 1
    assert plots_below(graph, ["T2:t2a"]) == ["p_a", "p_3", "p_3b"]
    assert plots_below(graph, ["T3:t3a"]) == ["p_3", "p_3b"]
    assert plots_below(graph, ["T3:t3a", "T2:t2a", "T3:t3a"]) == ["p_a", "p_3", "p_3b"]
    assert plots_below(graph, ["T1:U"]) == ["p_j"]
    assert plots_below(graph, []) == []
    with pytest.raises(KeyError):
        plots_below(graph, ["T1:nope"])


def test_a_plot_is_never_a_place_so_reading_a_plot_gives_itself_only(graph):
    assert plots_below(graph, ["P:p_3"]) == ["p_3"]       # `plots_reading` of a figure: itself (a caller must not offer it as a place, `RecipeGraph.places`)
    assert "P:p_3" not in graph.places()


def test_a_plot_is_reached_by_the_node_its_from_names_and_by_every_node_above_it_and_by_no_other(graph):
    nodes = [node("T3:t3a"), node("T2:t2a"), node("T1:T"), node("T2:t2b"), node("T3:t3b"), node("T1:U"), node("T1:J")]
    assert [n["place"] for n in nodes_reaching_plot(graph, nodes, "p_3")] == ["T3:t3a", "T2:t2a", "T1:T"]
    assert [n["place"] for n in nodes_reaching_plot(graph, nodes, "p_a")] == ["T2:t2a", "T1:T"]
    assert [n["place"] for n in nodes_reaching_plot(graph, nodes, "p_t")] == ["T1:T"]
    assert [n["place"] for n in nodes_reaching_plot(graph, nodes, "p_b")] == ["T1:T", "T2:t2b", "T3:t3b"]
    assert [n["place"] for n in nodes_reaching_plot(graph, nodes, "p_j")] == ["T1:T", "T1:U", "T1:J"]
    assert nodes_reaching_plot(graph, [node("T1:nope"), node("T3:t3a")], "p_t") == [], "a place the recipe does not have, and a place below the table, reach nothing"
    assert nodes_reaching_plot(graph, [], "p_3") == []


def test_two_plots_on_one_shared_named_t3_are_both_reached_by_a_step_at_it(graph):
    step = [node("T3:t3a")]
    assert nodes_reaching_plot(graph, step, "p_3") == step and nodes_reaching_plot(graph, step, "p_3b") == step
    assert nodes_reaching_plot(graph, step, "p_a") == [], "the plot on the named T2 above it is not changed by a step below it"


def test_a_join_reads_the_tier1_of_its_tables_so_a_step_at_a_named_t2_does_not_reach_it(graph):
    assert nodes_reaching_node(graph, [node("T2:t2a")], "T1:J") == []
    assert [n["place"] for n in nodes_reaching_node(graph, [node("T1:T"), node("T2:t2a")], "T1:J")] == ["T1:T"]
    assert nodes_reaching_plot(graph, [node("T2:t2a")], "p_j") == []


def test_the_steps_changing_a_place_are_those_at_it_and_above_it(graph):
    nodes = [node("T1:T", "a"), node("T2:t2a", "b"), node("T3:t3a", "c"), node("T2:t2b", "d")]
    assert [n["id"] for n in steps_changing_place(graph, nodes, "T3:t3a")] == ["a", "b", "c"]
    assert [n["id"] for n in steps_changing_place(graph, nodes, "T2:t2b")] == ["a", "d"]
    assert [n["id"] for n in steps_changing_table(graph, nodes, "T", "T1")] == ["a"]
    with pytest.raises(ValueError):
        steps_changing_table(graph, nodes, "T", "T2")          # a table has no "T2": ask by the node of the named place
    with pytest.raises(KeyError):
        steps_changing_place(graph, nodes, "T2:nope")


def test_the_words_and_the_records_name_a_named_place(graph):
    assert place_words("T1:T") == "Table T (tier 1)" and place_words("T2:t2a") == "Place t2a (tier 2)" and place_words("T3:t3a") == "Place t3a (tier 3)"
    assert place_words("") == ""
    r = raw()
    assert place_line("T1:T", r) == "Table T: Table, T1"
    assert place_line("T3:t3a", r) == "First three of A: Place, T3"
    assert place_line("T2:gone", r) == "gone: Place, T2", "a place the recipe does not have keeps its readable id"
    records = place_step_records(graph, [node("T3:t3a", "x1"), node("T1:J", "x2")])
    assert [(x["id"], x["place_words"], x["plots"]) for x in records] == [("x1", "Place t3a (tier 3)", ["p_3", "p_3b"]), ("x2", "Table J (tier 1)", ["p_j"])]


@pytest.mark.xfail(strict=True, reason="S6: the audit copy writer (utils.audit_copy) writes the places of the from: form")
def test_a_step_at_a_named_t3_is_written_into_that_place_and_nowhere_else():
    r = raw()
    baked = audit_copy_for(r, [node("T3:t3a", "a1")], None).recipe
    assert [s["action"] for s in baked["data_schemas"]["T"]["tier3"]["t3a"]["steps"]][-1] == "modif_filter"
    assert len(baked["data_schemas"]["T"]["tier3"]["t3b"]["steps"]) == 1
