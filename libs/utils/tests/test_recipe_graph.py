"""The recipe graph (ADR-099 point 16(d), 16(i); ADR-101 point 3): every shape of recipe gives the right map.

The graph is built from a resolved recipe (a dictionary) and answers, without reading data: which table feeds which
tier, join and plot; the columns of every node, and where they are not known from the recipe alone; the plots that depend
on a node. The tests cover each recipe shape, the plain errors, the columns, the checker's J08 contract, and every shipped
recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_graph.py -q
"""
import glob
from pathlib import Path

import polars as pl
import pytest

from utils.recipe_check import check_recipe
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.recipe_loader import load_recipe

FILTER = {"action": "modif_filter", "column": "a", "op": "eq", "value": "x", "na": "remove"}
SORT = {"action": "polars_sort", "by": ["a"], "maintain_order": True}
JOIN = {"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}


def t2(steps):
    """A named T2 (D-1452): its `from:` (its table) is filled in by recipe() (D-1515)."""
    return {"ui_label": "T2", "steps": list(steps)}


def t3(source, steps):
    """A named T3: it reads a named T2 of its own table (D-1470)."""
    return {"ui_label": "T3", "from": source, "steps": list(steps)}


def schema(columns, tier1=None, tier2=None, tier3=None, **extra):
    body = {"source": {"type": "local_tsv"}, "input_fields": {c: {"type": "String"} for c in columns},
            "tier1": {"steps": list(tier1 or [])}, **extra}
    if tier2 is not None:
        body["tier2"] = tier2
    if tier3 is not None:
        body["tier3"] = tier3
    return body


def join(tables, steps=None, tier2=None, tier3=None):
    body = {"from": list(tables), "tier1": {"steps": list(steps or [])}}
    if tier2 is not None:
        body["tier2"] = tier2
    if tier3 is not None:
        body["tier3"] = tier3
    return body


def plot(source, **extra):
    return {"from": source, "mapping": {"x": "id"}, "layers": [{"name": "plotnine_geom_col"}], **extra}


def recipe(schemas=None, joins=None, plots=None, **extra):
    raw = {"id": "r", "data_schemas": schemas if schemas is not None else {"A": schema(["id", "a"])}}
    if joins is not None:
        raw["joins"] = joins
    if plots is not None:
        raw["analysis_groups"] = {"g": {"ui_label": "G", "plots": plots}}
    raw.update(extra)
    tables = {**raw["data_schemas"], **(joins or {}), **({"metadata_schema": extra["metadata_schema"]} if "metadata_schema" in extra else {})}
    for table_id, body in tables.items():
        for place in body["tier2"].values() if isinstance(body.get("tier2"), dict) else ():
            if isinstance(place, dict) and "ui_label" in place:
                place.setdefault("from", table_id)
    return raw


# ---------------------------------------------------------------- the shapes of recipe ------------------------

def test_no_join_one_table_one_plot():
    graph = build_graph(recipe(plots={"p": plot("A")}))
    assert graph.nodes() == ["DS:A", "T1:A", "P:p"]                 # an unwritten T2 is no node: it equals T1 (259.5a)
    assert graph.edges() == [("DS:A", "T1:A"), ("T1:A", "P:p")]
    assert graph.plots() == ["p"] and graph.plot_from("p") == "T1:A" and graph.plot_table("p") == "A"
    assert graph.collections() == ["A"]


def test_a_recipe_with_no_plot_has_tables_only():
    graph = build_graph(recipe())
    assert graph.nodes() == ["DS:A", "T1:A"] and graph.plots() == []
    assert graph.node("T1:A").read_by_plot is False


def test_an_empty_recipe_gives_an_empty_graph():
    graph = build_graph({})
    assert graph.nodes() == [] and graph.edges() == [] and graph.plots() == [] and graph.collections() == []
    assert graph.nodes_with_column("id") == [] and graph.key_families() == []


def test_a_recipe_that_is_not_a_mapping_is_refused():
    with pytest.raises(RecipeGraphError, match="mapping"):
        build_graph(["not", "a", "recipe"])


def test_one_join_reads_the_tier1_of_each_table_of_its_from_in_the_written_order():
    raw = recipe({"A": schema(["id"]), "B": schema(["id", "b"])}, {"J": join(["B", "A"], [JOIN])}, {"p": plot("J")})
    graph = build_graph(raw)
    assert graph.parents("T1:J") == ["T1:B", "T1:A"]            # the order of from: the first is the base (D-1454)
    assert graph.parents("P:p") == ["T1:J"] and graph.plot_table("p") == "J"
    assert graph.collections() == ["A", "B", "J"]
    assert graph.node("T1:J").collection_kind == "join" and graph.node("T1:A").collection_kind == "schema"
    assert graph.source_tables("P:p") == ["DS:A", "DS:B"]           # graph order, not the order of from:


def test_a_join_of_joins_is_a_chain_of_tier1_nodes():
    """The checker refuses a joined table in from: (F05, D-0344); the graph still draws it."""
    raw = recipe({"A": schema(["id"]), "B": schema(["id"]), "C": schema(["id"])},
                 {"J1": join(["A", "B"]), "J2": join(["J1", "C"])}, {"p": plot("J2")})
    graph = build_graph(raw)
    assert graph.parents("T1:J2") == ["T1:J1", "T1:C"]
    assert graph.lineage_back("P:p") == ["DS:A", "T1:A", "DS:B", "T1:B", "DS:C", "T1:C", "T1:J1", "T1:J2"]
    assert graph.source_tables("P:p") == ["DS:A", "DS:B", "DS:C"]


def test_a_table_used_in_two_joins_feeds_both_and_every_plot_downstream():
    raw = recipe({"A": schema(["id"]), "B": schema(["id"]), "C": schema(["id"])},
                 {"J1": join(["A", "B"]), "J2": join(["A", "C"])},
                 {"p1": plot("J1"), "p2": plot("J2")})
    graph = build_graph(raw)
    assert graph.children("T1:A") == ["T1:J1", "T1:J2"]
    assert graph.plots_reading("T1:A") == ["p1", "p2"]
    assert graph.plots_reading("T1:B") == ["p1"] and graph.plots_reading("T1:C") == ["p2"]
    assert graph.plots_reading("DS:A") == ["p1", "p2"]
    assert graph.lineage_forward("T1:B") == ["T1:J1", "P:p1"]


def test_a_named_t2_reads_its_tables_tier1_and_a_plot_reads_it_by_from():
    raw = recipe({"A": schema(["id", "a"], tier2={"a_two": t2([FILTER])})}, plots={"p": plot("a_two")})
    graph = build_graph(raw)
    node = graph.node("T2:a_two")
    assert node.steps == (FILTER,) and node.read_by_plot is True and node.table == "A" and node.path == "data_schemas.A.tier2.a_two"
    assert node.steps_path == "data_schemas.A.tier2.a_two.steps" and node.collection_kind == "schema"
    assert graph.parents("T2:a_two") == ["T1:A"] and graph.plots_reading("T2:a_two") == ["p"]
    assert graph.plot_from("p") == "T2:a_two" and graph.plot_table("p") == "A"


def test_a_named_t3_reads_its_named_t2_and_two_plots_may_read_it():   # D-1466, D-1470
    raw = recipe({"A": schema(["id", "a"], tier2={"a_two": t2([SORT])}, tier3={"a_three": t3("a_two", [FILTER])})},
                 plots={"p": plot("a_three"), "q": plot("a_three")})
    graph = build_graph(raw)
    assert graph.parents("T3:a_three") == ["T2:a_two"] and graph.node("T3:a_three").table == "A"
    assert graph.children("T3:a_three") == ["P:p", "P:q"] and graph.plots_reading("T2:a_two") == ["p", "q"]
    assert graph.nodes() == ["DS:A", "T1:A", "T2:a_two", "T3:a_three", "P:p", "P:q"]


def _with_steps_for_p1(own=()):
    """Two plots on the named T3 `n`; `p1` reads it through its own place "steps for this plot", written BEFORE `n` under `tier3`."""
    mine = {**t3("n", list(own)), "ui_label": "steps for this plot"}
    return recipe(schemas={"A": schema(["id", "a", "b"], tier2={"t": t2([])}, tier3={"audit_for_p1": mine, "n": t3("t", [])})}, plots={"p1": plot("audit_for_p1"), "p2": plot("n")})


def test_the_place_steps_for_this_plot_stands_between_a_shared_t3_and_one_plot():   # D-1514, D-1612
    graph = build_graph(_with_steps_for_p1())
    node = graph.node("PS:audit_for_p1")
    assert (node.kind, node.name, node.table, node.path) == ("PS", "audit_for_p1", "A", "data_schemas.A.tier3.audit_for_p1")
    assert graph.parents("PS:audit_for_p1") == ["T3:n"] and graph.children("PS:audit_for_p1") == ["P:p1"]
    assert graph.plot_from("p1") == "PS:audit_for_p1" and graph.plot_from("p2") == "T3:n"
    assert graph.places() == ["T1:A", "T2:t", "T3:n", "PS:audit_for_p1"]          # parents first, whatever the order in the file
    assert graph.place_entry("PS:audit_for_p1")["from"] == "n"
    assert graph.lineage_back("P:p1") == ["DS:A", "T1:A", "T2:t", "T3:n", "PS:audit_for_p1"]
    assert graph.lineage_forward("T3:n") == ["PS:audit_for_p1", "P:p1", "P:p2"]
    # which plots a step at each place reaches: both through the shared T3, only p1 through its own place
    assert [graph.plots_reading(nid) for nid in ("T1:A", "T2:t", "T3:n", "PS:audit_for_p1")] == [["p1", "p2"]] * 3 + [["p1"]]


def test_the_steps_for_one_plot_change_the_columns_of_that_plot_only():
    graph = build_graph(_with_steps_for_p1([{"action": "polars_drop", "columns": ["b"], "strict": True, "id": "audit_0a1b2c3d_1", "comment": "not needed"}]))
    assert graph.columns_of("T3:n") == graph.columns_of("P:p2") == ("id", "a", "b")
    assert graph.columns_of("PS:audit_for_p1") == graph.columns_of("P:p1") == ("id", "a")


def test_a_place_for_one_plot_that_reads_another_tables_t3_or_another_such_place_is_no_place():   # D-1612: never nested, never across tables
    other = recipe(schemas={"A": schema(["id"], tier2={"t": t2([])}, tier3={"n": t3("t", [])}), "B": schema(["id"], tier3={"audit_for_p1": t3("n", [])})}, plots={"p1": plot("audit_for_p1")})
    nested = recipe(schemas={"A": schema(["id"], tier2={"t": t2([])}, tier3={"n": t3("t", []), "audit_for_p1": t3("n", []), "audit_for_p2": t3("audit_for_p1", [])})},
                    plots={"p1": plot("audit_for_p1"), "p2": plot("audit_for_p2")})
    for raw in (other, nested):
        with pytest.raises(RecipeGraphError, match="a named T3 reads a named T2 of its own table"):
            build_graph(raw)


def test_several_named_t2s_of_one_table_are_siblings():   # D-1429
    raw = recipe({"A": schema(["id", "a"], tier2={"one": t2([SORT]), "two": t2([FILTER])})}, plots={"p": plot("one")})
    graph = build_graph(raw)
    assert graph.children("T1:A") == ["T2:one", "T2:two"]
    assert graph.node("T2:one").read_by_plot is True and graph.node("T2:two").read_by_plot is False   # a place no plot reads is valid (D-1430)


def test_a_join_does_not_read_the_named_t2_of_a_table_of_its_from():
    raw = recipe({"A": schema(["id", "a"], tier2={"a_two": t2([FILTER])}), "B": schema(["id"])}, {"J": join(["A", "B"])}, {"p": plot("J")})
    graph = build_graph(raw)
    assert "T2:a_two" not in graph.lineage_back("P:p")
    assert graph.plots_reading("T2:a_two") == [] and graph.node("T2:a_two").read_by_plot is False


def test_every_named_place_is_a_place_and_a_plot_never_is():
    """D-1456: an audit step lives at a place, never on a plot. MUTATION: places() that keeps P nodes, or that drops T2/T3, fails here."""
    raw = recipe({"A": schema(["id", "a"], tier2={"a_two": t2([FILTER])}, tier3={"a_three": t3("a_two", [SORT])}), "B": schema(["id"])},
                 {"J": join(["A", "B"])}, {"p": plot("J")})
    graph = build_graph(raw)
    assert graph.places() == ["T1:A", "T1:B", "T1:J", "T2:a_two", "T3:a_three"]
    assert graph.chosen_places_problem(["T2:a_two"]) is None
    assert "plot" in graph.chosen_places_problem(["P:p"])


def test_the_metadata_and_additional_schemas_are_tables_too():
    raw = recipe({"A": schema(["id"])}, additional_datasets_schemas={"X": schema(["id"])}, metadata_schema=schema(["id", "m"]))
    graph = build_graph(raw)
    assert graph.collections() == ["A", "X", "metadata_schema"]
    assert "DS:metadata_schema" in graph.nodes() and graph.node("T1:X").collection_kind == "schema"


def test_a_named_place_of_the_metadata_is_not_a_place():   # D-0632
    raw = recipe({"A": schema(["id"])}, metadata_schema=schema(["id", "m"], tier2={"m_two": t2([FILTER])}))
    graph = build_graph(raw)
    assert graph.is_metadata_node("T2:m_two") and "T2:m_two" not in graph.places() and "T1:metadata_schema" not in graph.places()


def test_plots_of_two_groups_keep_the_recipe_order():
    raw = recipe(plots={"p1": plot("A")})
    raw["analysis_groups"]["h"] = {"ui_label": "H", "plots": {"p0": plot("A")}}
    assert build_graph(raw).plots() == ["p1", "p0"]
    assert build_graph(raw).node("P:p0").path == "analysis_groups.h.plots.p0"


def test_the_order_is_deterministic_and_parents_come_first():
    raw = recipe({"A": schema(["id"], tier2={"a_two": t2([SORT])}, tier3={"a_three": t3("a_two", [SORT])}), "B": schema(["id"])},
                 {"J": join(["B", "A"])}, {"p": plot("J"), "q": plot("a_three")})
    one, two = build_graph(raw), build_graph(raw)
    assert one.nodes() == two.nodes() and one.edges() == two.edges()
    position = {n: i for i, n in enumerate(one.nodes())}
    assert all(position[a] < position[b] for a, b in one.edges())


# ---------------------------------------------------------------- plain errors ----------------------------------

def problems_of(raw):
    with pytest.raises(RecipeGraphError) as caught:
        build_graph(raw)
    return caught.value


def test_a_join_that_names_an_unknown_table_is_named():
    error = problems_of(recipe(joins={"J": join(["A", "Nope"])}))
    assert [p.path for p in error.problems] == ["joins.J.from[2]"]
    assert "Nope" in str(error) and "joins.J.from[2]" in str(error)


def test_a_cycle_of_joins_is_named():
    raw = recipe({"A": schema(["id"])}, {"J1": join(["A", "J2"]), "J2": join(["A", "J1"])})
    error = problems_of(raw)
    assert "cycle" in str(error) and "J1" in str(error) and "J2" in str(error)


def test_a_join_that_reads_itself_is_a_cycle():
    error = problems_of(recipe({"A": schema(["id"])}, {"J": join(["A", "J"])}))
    assert "cycle" in str(error) and "J" in str(error)


def test_a_plot_whose_from_names_nothing_is_named():
    error = problems_of(recipe(plots={"p": plot("Nope")}))
    assert error.problems[0].path == "analysis_groups.g.plots.p.from"
    assert "Nope" in str(error)


def test_a_plot_with_no_from_is_named():
    entry = plot("A")
    del entry["from"]
    error = problems_of(recipe(plots={"p": entry}))
    assert error.problems[0].path == "analysis_groups.g.plots.p" and "from" in str(error)


def test_the_old_forms_make_no_graph():
    """FROM-KEYWORD-FORMAT: `target_dataset`, `ingredients`, a plot's `tier3` and a single-tier `tier2` are the form before `from:` (the checker: F02, F06)."""
    entry = plot("A")
    entry["target_dataset"] = entry.pop("from")
    assert "target_dataset" in problems_of(recipe(plots={"p": entry})).problems[0].path
    assert problems_of(recipe(plots={"p": plot("A", tier3={"steps": [FILTER]})})).problems[0].path == "analysis_groups.g.plots.p.tier3"
    assert problems_of(recipe({"A": schema(["id"], tier2={"steps": [FILTER]})})).problems[0].path == "data_schemas.A.tier2"
    old_join = {"ingredients": [{"dataset_id": "A"}], "tier1": {"steps": []}}
    assert problems_of(recipe(joins={"J": old_join})).problems[0].path == "joins.J.ingredients"


def test_a_named_t3_that_does_not_read_a_named_t2_of_its_table_is_named():   # D-1470
    error = problems_of(recipe({"A": schema(["id"], tier3={"a_three": t3("A", [SORT])})}))
    assert error.problems[0].path == "data_schemas.A.tier3.a_three.from"
    other = recipe({"A": schema(["id"], tier2={"a_two": t2([SORT])}), "B": schema(["id"], tier2={"b_two": t2([SORT])}, tier3={"b_three": t3("a_two", [SORT])})})
    assert problems_of(other).problems[0].path == "data_schemas.B.tier3.b_three.from"


def test_a_named_t2_that_does_not_read_its_own_table_is_named():   # D-1515
    wrong = {**t2([SORT]), "from": "B"}
    assert problems_of(recipe({"A": schema(["id"], tier2={"a_two": wrong}), "B": schema(["id"])})).problems[0].path == "data_schemas.A.tier2.a_two.from"
    raw = recipe({"A": schema(["id"], tier2={"a_two": t2([SORT])})})
    del raw["data_schemas"]["A"]["tier2"]["a_two"]["from"]   # recipe() filled it in
    assert problems_of(raw).problems[0].path == "data_schemas.A.tier2.a_two.from"


def test_one_id_for_two_places_is_refused():   # D-1463
    error = problems_of(recipe({"A": schema(["id"], tier2={"B": t2([SORT])}), "B": schema(["id"])}))
    assert "share one name space" in str(error)
    error = problems_of(recipe({"A": schema(["id"], tier2={"same": t2([SORT])}), "B": schema(["id"], tier2={"same": t2([SORT])})}))
    assert error.problems[0].path == "data_schemas.B.tier2.same"


def test_one_id_for_a_schema_and_a_join_is_refused():
    error = problems_of(recipe({"A": schema(["id"]), "B": schema(["id"])}, {"A": join(["B"])}))
    assert "A" in str(error) and "schema" in str(error) and "join" in str(error)


def test_one_plot_id_in_two_groups_is_refused():
    raw = recipe(plots={"p": plot("A")})
    raw["analysis_groups"]["h"] = {"ui_label": "H", "plots": {"p": plot("A")}}
    assert "p" in str(problems_of(raw)) and "twice" in str(problems_of(raw))


def test_a_from_item_that_is_not_text_is_refused():
    raw = recipe({"A": schema(["id"])}, {"J": {"from": [{"dataset_id": "A"}], "tier1": {"steps": []}}})
    error = problems_of(raw)
    assert error.problems[0].path == "joins.J.from[1]" and "text" in str(error)


def test_every_problem_is_reported_together():
    raw = recipe(joins={"J": join(["A", "Nope"])}, plots={"p": plot("Gone")})
    assert len(problems_of(raw).problems) == 2


# ---------------------------------------------------------------- queries ---------------------------------------

def three_tables():
    raw = recipe({"A": schema(["id"]), "B": schema(["id"])}, {"J": join(["A", "B"], tier2={"j_two": t2([SORT])})}, {"p": plot("j_two")})
    return build_graph(raw)


def test_lineage_back_and_forward_in_graph_order():
    graph = three_tables()
    assert graph.lineage_back("T2:j_two") == ["DS:A", "T1:A", "DS:B", "T1:B", "T1:J"]
    assert graph.lineage_forward("DS:A") == ["T1:A", "T1:J", "T2:j_two", "P:p"]
    assert graph.lineage_forward("P:p") == [] and graph.lineage_back("DS:A") == []


def test_plots_reading_a_plot_node_is_the_plot_itself():
    assert three_tables().plots_reading("P:p") == ["p"]


def test_an_unknown_node_is_a_plain_error():
    graph = three_tables()
    with pytest.raises(KeyError, match="T1:Nope"):
        graph.lineage_back("T1:Nope")
    assert graph.has_node("T1:J") and not graph.has_node("T1:Nope")


def test_a_node_hands_out_its_recipe_place():
    graph = three_tables()
    assert graph.node("DS:A").path == "data_schemas.A" and graph.node("T1:J").path == "joins.J"
    assert graph.node("T1:J").kind == "T1" and graph.node("T1:J").name == "J"


# ---------------------------------------------------------------- columns ---------------------------------------

def test_the_source_and_the_tier1_of_a_table_without_steps_have_the_declared_columns():
    graph = build_graph(recipe({"A": schema(["id", "a", "b"])}))
    for node in ("DS:A", "T1:A"):
        assert graph.column_info(node).names == ("id", "a", "b")
    assert graph.column_info("DS:A").how == "declared"
    assert graph.columns_of("A") == ("id", "a", "b")              # a collection id means its tier 1 (the checker's call)
    assert graph.columns_of("T1:A") == ("id", "a", "b")


def test_steps_that_only_choose_or_order_rows_keep_the_columns():
    graph = build_graph(recipe({"A": schema(["id", "a"], tier1=[FILTER, SORT])}))
    assert graph.columns_of("T1:A") == ("id", "a")


def test_a_join_step_leaves_the_columns_unknown_and_says_where():
    raw = recipe({"A": schema(["id", "a"]), "B": schema(["id", "b"])}, {"J": join(["A", "B"], [JOIN])})
    info = build_graph(raw).column_info("T1:J")
    assert info.names is None and info.how == "unknown"
    assert "joins.J.tier1.steps[1]" in info.reason and "polars_join" in info.reason
    assert build_graph(raw).columns_of("J") is None


def test_a_select_at_the_end_of_a_tier_fixes_the_columns_whatever_came_before():
    select = {"action": "polars_select", "exprs": ["b", "id"]}
    raw = recipe({"A": schema(["id", "a"]), "B": schema(["id", "b"])}, {"J": join(["A", "B"], [JOIN, select])})
    info = build_graph(raw).column_info("T1:J")
    assert info.names == ("b", "id") and info.how == "select"       # in the order written (DEC23, DEC37)


def test_a_drop_removes_columns_when_the_ones_before_are_known():
    drop = {"action": "polars_drop", "columns": ["a"]}
    assert build_graph(recipe({"A": schema(["id", "a", "b"], tier1=[drop])})).columns_of("T1:A") == ("id", "b")


def test_a_drop_after_an_unknown_step_stays_unknown():
    drop = {"action": "polars_drop", "columns": ["a"]}
    raw = recipe({"A": schema(["id", "a"], tier1=[{"action": "polars_unpivot", "on": ["a"]}, drop])})
    assert build_graph(raw).columns_of("T1:A") is None


def test_a_select_with_a_pattern_or_a_formula_is_not_a_list_of_names():
    for item in ("^a.*$", "*", {"expr": "x"}):
        select = {"action": "polars_select", "exprs": ["id", item]}
        assert build_graph(recipe({"A": schema(["id", "a"], tier1=[select])})).columns_of("T1:A") is None, item


def test_a_table_without_declared_fields_has_unknown_columns():
    raw = recipe({"A": schema([])})
    info = build_graph(raw).column_info("DS:A")
    assert info.names is None and "input_fields" in info.reason


def test_named_t2_and_t3_and_the_plot_flow_on_from_the_node_before():
    select = {"action": "polars_select", "exprs": ["id"]}
    raw = recipe({"A": schema(["id", "a"], tier2={"a_two": t2([select])}, tier3={"a_three": t3("a_two", [{"action": "polars_drop", "columns": ["id"]}])})},
                 plots={"p": plot("a_three")})
    graph = build_graph(raw)
    assert graph.columns_of("T1:A") == ("id", "a") and graph.columns_of("T2:a_two") == ("id",) and graph.columns_of("T3:a_three") == ()
    assert graph.columns_of("P:p") == ()


def test_an_id_the_recipe_does_not_have_has_no_columns_and_has_node_tells_it_apart():
    graph = build_graph(recipe())
    assert graph.columns_of("Nope") is None and not graph.has_node("T1:Nope")


def test_a_provider_fills_what_the_recipe_cannot_say_and_the_columns_flow_on():
    raw = recipe({"A": schema(["id", "a"]), "B": schema(["id", "b"])}, {"J": join(["A", "B"], [JOIN], tier2={"j_two": t2([FILTER])})})
    asked = []

    def provider(node_id):
        asked.append(node_id)
        return ["id", "a", "b"] if node_id == "T1:J" else None

    graph = build_graph(raw, columns_provider=provider)
    info = graph.column_info("T1:J")
    assert info.names == ("id", "a", "b") and info.how == "provider"
    assert graph.columns_of("T2:j_two") == ("id", "a", "b")       # the filter keeps what the provider said
    assert set(asked) == {"T1:J"}                                 # the provider is asked where the recipe cannot say, never elsewhere


def test_a_provider_that_does_not_know_leaves_it_unknown():
    raw = recipe({"A": schema(["id"]), "B": schema(["id"])}, {"J": join(["A", "B"], [JOIN])})
    assert build_graph(raw, columns_provider=lambda node: None).columns_of("T1:J") is None


def test_nodes_with_column_lists_only_the_nodes_that_certainly_have_it():
    raw = recipe({"A": schema(["id", "a"]), "B": schema(["id", "b"])}, {"J": join(["A", "B"], [JOIN])}, {"p": plot("J")})
    graph = build_graph(raw)
    assert graph.nodes_with_column("a") == ["DS:A", "T1:A"]
    assert graph.nodes_with_column("id") == ["DS:A", "T1:A", "DS:B", "T1:B"]
    assert graph.column_presence("b") == {"DS:A": "no", "T1:A": "no", "DS:B": "yes", "T1:B": "yes", "T1:J": "unknown", "P:p": "unknown"}
    assert graph.nodes_with_unknown_columns() == ["T1:J", "P:p"]


def test_shared_columns_of_two_nodes_in_the_order_of_the_first():
    graph = build_graph(recipe({"A": schema(["id", "a", "z"]), "B": schema(["z", "id", "b"])}))
    assert graph.shared_columns("T1:A", "T1:B") == ("id", "z")
    assert graph.shared_columns("A", "B") == ("id", "z")


def test_shared_columns_is_none_when_one_side_is_unknown():
    raw = recipe({"A": schema(["id"]), "B": schema(["id"])}, {"J": join(["A", "B"], [JOIN])})
    assert build_graph(raw).shared_columns("T1:A", "T1:J") is None


def test_the_columns_a_plot_uses():
    entry = plot("A", mapping={"x": "id", "fill": "a", "y": {"not": "a name"}}, facet_by="b", filters=[{"column": "c", "op": "eq", "value": 1}])
    graph = build_graph(recipe({"A": schema(["id", "a", "b", "c"])}, plots={"p": entry}))
    assert graph.plot_columns("p") == ("id", "a", "b", "c")       # mapping values, facet_by, filters: in that order, once each


def test_the_columns_a_plot_uses_include_its_facet_layers():
    layers = [{"name": "plotnine_geom_bar", "params": {}},
              {"name": "plotnine_facet_wrap", "params": {"facets": "~ w1 + w2"}},
              {"name": "modif_facet_grid", "params": {"rows": "g1", "cols": ["g2"]}},
              {"name": "plotnine_labs", "params": {"title": "g3"}}]
    entry = plot("A", mapping={"x": "id"}, layers=layers)
    graph = build_graph(recipe({"A": schema(["id", "w1", "w2", "g1", "g2", "g3"])}, plots={"p": entry}))
    assert graph.plot_columns("p") == ("id", "w1", "w2", "g1", "g2")     # facet layers read; a title is not a column


def test_a_facet_formula_with_both_sides_names_both_columns():
    entry = plot("A", mapping={"x": "id"}, layers=[{"name": "modif_facet_grid", "params": {"facets": "g1 ~ g2"}}])
    graph = build_graph(recipe({"A": schema(["id", "g1", "g2"])}, plots={"p": entry}))
    assert graph.plot_columns("p") == ("id", "g1", "g2")


# ---------------------------------------------------------------- key families and T1 definitions ------------

def test_key_families_link_the_declared_keys_through_the_join_columns():
    a = schema(["sample_id", "v"])
    a["input_fields"]["sample_id"]["is_entity_id"] = True
    b = schema(["isolate", "w"])
    b["input_fields"]["isolate"]["is_entity_id"] = True
    c = schema(["other", "z"])
    step = {"action": "polars_join", "right_ingredient": "B", "left_on": "sample_id", "right_on": "isolate", "how": "left"}
    graph = build_graph(recipe({"A": a, "B": b, "C": c}, {"J": join(["A", "B"], [step])}))
    assert graph.key_families() == [("isolate", "sample_id")]       # linked by the join; never found from names alone
    assert graph.key_family_of("sample_id") == ("isolate", "sample_id") and graph.key_family_of("v") is None


def test_declared_keys_of_two_unlinked_tables_are_two_families():
    a, b = schema(["ka"]), schema(["kb"])
    a["input_fields"]["ka"]["is_entity_id"] = True
    b["input_fields"]["kb"]["is_entity_id"] = True
    assert build_graph(recipe({"A": a, "B": b})).key_families() == [("ka",), ("kb",)]


def test_a_join_on_an_undeclared_column_makes_no_family():
    step = {"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}
    graph = build_graph(recipe({"A": schema(["id"]), "B": schema(["id"])}, {"J": join(["A", "B"], [step])}))
    assert graph.key_families() == []


def _no_source(columns, **kw):
    body = schema(columns, **kw)
    del body["source"]
    return body


SAME = {"A": "h1", "B": "h1", "C": "h1"}      # the content hash of the file each table reads (D-0969): A, B and C read one file


def test_two_tables_with_the_same_tier1_definition_and_the_same_file_are_recognised_whatever_their_descriptions():
    one = schema(["id", "a"], tier1=[FILTER], label="One", description="first")
    two = schema(["id", "a"], tier1=[FILTER], label="Two", description="second")
    three = schema(["id", "a"], tier1=[SORT])
    graph = build_graph(recipe({"A": one, "B": two, "C": three}))
    assert graph.same_t1_definition("A", "B", SAME) is True        # the files they read have the same content (D-0969)
    assert graph.same_t1_definition("A", "C", SAME) is False
    assert graph.same_t1_definition("A", "A") is True


def test_two_schema_ids_are_never_the_same_without_the_content_of_their_files(tmp_path):
    """W5 (D-0969): whether two tables read the same file is told by the content (SHA-256) of the files the session reads, never by a path (a recipe names
    none, D-0967). Without that mapping, or when one table has no file yet, two schema ids are never the same."""
    graph = build_graph(recipe({"A": schema(["id", "a"]), "B": schema(["id", "a"])}))
    assert graph.same_t1_definition("A", "B") is False
    assert graph.same_t1_definition("A", "B", {"A": "h1"}) is False                 # B has no file yet
    assert graph.same_t1_definition("A", "B", {"A": "h1", "B": "h2"}) is False     # other content
    assert graph.same_t1_definition("A", "B", {"A": "h1", "B": "h1"}) is True      # the same content
    assert graph.same_t1_definition("A", "A") is True


def test_a_source_path_in_the_text_decides_nothing():
    """A path written in a source (refused by the checker, S05) is not an identity: the content decides."""
    one, two = schema(["id"]), schema(["id"])
    one["source"] = {"type": "local_tsv", "path": "same.tsv"}
    two["source"] = {"type": "local_tsv", "path": "same.tsv"}
    graph = build_graph(recipe({"A": one, "B": two}))
    assert graph.same_t1_definition("A", "B") is False
    assert graph.same_t1_definition("A", "B", {"A": "h1", "B": "h1"}) is True


def test_two_tables_with_equal_text_and_no_source_are_not_the_same_definition_without_their_files():
    graph = build_graph(recipe({"A": _no_source(["id", "a"]), "B": _no_source(["id", "a"])}))
    assert graph.same_t1_definition("A", "B") is False
    assert graph.same_t1_definition("A", "A") is True


def test_a_difference_in_null_values_alone_makes_two_tables_differ():
    one, two = schema(["id"], null_values=["NA"]), schema(["id"], null_values=["NA", "-"])
    graph = build_graph(recipe({"A": one, "B": two, "C": schema(["id"], null_values=["NA"])}))
    assert graph.same_t1_definition("A", "B", SAME) is False
    assert graph.same_t1_definition("A", "C", SAME) is True


def test_a_join_and_a_schema_never_share_a_definition_and_the_named_places_are_not_part_of_it():
    raw = recipe({"A": schema(["id"], tier2={"a_two": t2([SORT])}), "B": schema(["id"])}, {"J": join(["A", "B"])})
    graph = build_graph(raw)
    assert graph.same_t1_definition("A", "B", SAME) is True        # only a named T2 differs: T1 is the same (the same file, by content)
    assert graph.same_t1_definition("A", "J") is False


# ---------------------------------------------------------------- order of columns, select, join steps -------

def test_the_order_of_a_declared_table_is_marked_as_not_known():
    info = build_graph(recipe({"A": schema(["id", "a"])})).column_info("DS:A")
    assert info.how == "declared" and info.order_known is False     # the file's order wins in the engine


def test_the_order_after_a_select_is_known_and_a_drop_after_a_select_keeps_it():
    select = {"action": "polars_select", "exprs": ["b", "id", "a"]}
    drop = {"action": "polars_drop", "columns": ["id"]}
    graph = build_graph(recipe({"A": schema(["id", "a", "b"], tier1=[select, drop])}))
    assert graph.column_info("T1:A").order_known is True and graph.columns_of("T1:A") == ("b", "a")


def test_a_drop_after_declared_columns_keeps_the_order_unknown_and_a_provider_is_a_known_order_of_nothing():
    drop = {"action": "polars_drop", "columns": ["a"]}
    graph = build_graph(recipe({"A": schema(["id", "a", "b"], tier1=[drop])}))
    assert graph.column_info("T1:A").order_known is False


def test_unknown_columns_have_no_order_claim():
    raw = recipe({"A": schema(["id"], tier1=[{"action": "polars_unpivot", "on": ["id"]}])})
    assert build_graph(raw).column_info("T1:A").order_known is False


@pytest.mark.parametrize("item", ["a b", "a.b", "pl.col('a')", "sum(a)"])
def test_every_text_of_a_select_that_is_not_a_pattern_is_a_column_name(item):
    """The engine gives the text to `pl.col`, so a name with a space, a dot or brackets is a name like another (the drop rule read past such a name before, D-0927)."""
    select = {"action": "polars_select", "exprs": ["id", item]}
    assert build_graph(recipe({"A": schema(["id", item], tier1=[select])})).column_info("T1:A").names == ("id", item)
    assert pl.DataFrame({"id": [1], item: [2]}).select(["id", item]).columns == ["id", item]


@pytest.mark.parametrize("item", ["*", "^a.*$"])
def test_a_select_text_that_is_a_pattern_gives_unknown_columns(item):
    select = {"action": "polars_select", "exprs": ["id", item]}
    info = build_graph(recipe({"A": schema(["id", "a"], tier1=[select])})).column_info("T1:A")
    assert info.names is None and info.how == "unknown"


def test_a_select_with_keys_the_engine_does_not_expose_gives_unknown_columns():
    select = {"action": "polars_select", "exprs": ["id"], "named_exprs": {"z": "pl.lit(1)"}}
    assert build_graph(recipe({"A": schema(["id", "a"], tier1=[select])})).columns_of("T1:A") is None


def test_a_plain_select_still_gives_the_names():
    select = {"action": "polars_select", "exprs": ["id", "a_1"]}
    assert build_graph(recipe({"A": schema(["id", "a_1"], tier1=[select])})).columns_of("T1:A") == ("id", "a_1")


def test_a_join_step_that_names_a_table_that_is_not_in_from_is_named():
    step = {"action": "polars_join", "right_ingredient": "C", "on": "id", "how": "left"}
    raw = recipe({"A": schema(["id"]), "B": schema(["id"]), "C": schema(["id"])}, {"J": join(["A", "B"], [step])})
    with pytest.raises(RecipeGraphError) as error:
        build_graph(raw)
    problem = error.value.problems[0]
    assert problem.path == "joins.J.tier1.steps[1]" and "'C'" in problem.message


def test_a_join_step_on_a_table_listed_in_from_is_fine():
    step = {"action": "polars_join", "right_ingredient": "B", "on": "id"}
    build_graph(recipe({"A": schema(["id"]), "B": schema(["id"])}, {"J": join(["A", "B"], [step])}))


# ---------------------------------------------------------------- the checker's J08 --------------------------

def test_the_checker_finds_j08_from_the_graph_and_not_when_the_key_is_the_only_shared_column():
    from test_recipe_check import CATALOGS, valid
    raw = valid()
    raw["data_schemas"]["B"]["input_fields"]["v"] = {"type": "Float64"}     # `v` is now in A and in B and is not the key
    result = check_recipe(raw, "run", catalogs=CATALOGS, graph=build_graph(raw))
    assert "J08" in result.codes() and "columns" in result.coverage
    clean = valid()
    assert "J08" not in check_recipe(clean, "run", catalogs=CATALOGS, graph=build_graph(clean)).codes()


# ---------------------------------------------------------------- every shipped recipe -----------------------


def test_declared_entity_keys_are_the_declaration_only():
    raw = {"data_schemas": {"A": {**schema(["sample_id", "x"]), "input_fields": {"sample_id": {"type": "String", "is_entity_id": True}, "x": {"type": "String"}}},
                            "B": schema(["id"])},
           "joins": {"J": join(["A", "B"])}, "analysis_groups": {"g": {"plots": {"P": plot("J")}}}}
    graph = build_graph(raw)
    assert graph.declared_entity_keys("A") == ("sample_id",)
    assert graph.declared_entity_keys("B") == () and graph.declared_entity_keys("J") == ()      # a join declares none; a column named like a key is not one
    with pytest.raises(KeyError):
        graph.declared_entity_keys("nope")


# ---------------------------------------------------------------- the audit steps of a tier (D-1280: plain steps with an audit id, after the author's) ------------------------

def _add_audit(tier, step):
    """An audit step is a plain step at the end of the `steps` of its tier (D-1280)."""
    tier["steps"] = list(tier.get("steps") or []) + [step]


def _audit(step, number=1):
    return {**step, "id": f"audit_1a2b3c4d_{number}", "comment": "why"}


def test_an_audit_filter_keeps_the_columns_and_an_audit_drop_removes_a_named_column():
    """The graph reads the tier the way the engine runs it: the author's steps, then the audit steps. A filter keeps the columns; a drop removes the one it names."""
    raw = recipe(schemas={"A": schema(["id", "a", "b"])}, plots={"p": plot("A")})
    assert build_graph(raw).columns_of("T1:A") == ("id", "a", "b")
    _add_audit(raw["data_schemas"]["A"]["tier1"], _audit(FILTER))
    assert build_graph(raw).columns_of("T1:A") == ("id", "a", "b")
    _add_audit(raw["data_schemas"]["A"]["tier1"], _audit({"action": "polars_drop", "columns": ["b"]}, 2))
    graph = build_graph(raw)
    assert graph.columns_of("T1:A") == ("id", "a")
    assert graph.columns_of("P:p") == ("id", "a")


def test_an_audit_drop_comes_after_the_authors_select_and_a_drop_of_an_absent_column_changes_nothing():
    select = {"action": "polars_select", "exprs": ["id", "a"]}
    raw = recipe(schemas={"A": schema(["id", "a", "b"], tier1=[select])}, plots={"p": plot("A")})
    _add_audit(raw["data_schemas"]["A"]["tier1"], _audit({"action": "polars_drop", "columns": ["a"]}))
    assert build_graph(raw).columns_of("T1:A") == ("id",)
    raw["data_schemas"]["A"]["tier1"]["steps"] = [select, _audit({"action": "polars_drop", "columns": ["b"]})]
    assert build_graph(raw).columns_of("T1:A") == ("id", "a")


def test_an_audit_step_at_a_named_t2_and_t3_changes_the_columns_of_those_nodes_only():
    raw = recipe(schemas={"A": schema(["id", "a"], tier2={"a_two": t2([SORT])}, tier3={"a_three": t3("a_two", [SORT])})}, plots={"p": plot("a_three")})
    _add_audit(raw["data_schemas"]["A"]["tier2"]["a_two"], _audit({"action": "polars_drop", "columns": ["a"]}))
    _add_audit(raw["data_schemas"]["A"]["tier3"]["a_three"], _audit({"action": "polars_drop", "columns": ["id"]}, 2))
    graph = build_graph(raw)
    assert graph.columns_of("T1:A") == ("id", "a") and graph.columns_of("T2:a_two") == ("id",) and graph.columns_of("T3:a_three") == ()


def test_an_audit_step_the_recipe_cannot_describe_makes_the_columns_unknown_with_its_place_named():
    raw = recipe(schemas={"A": schema(["id", "a"])}, plots={"p": plot("A")})
    raw["data_schemas"]["A"]["tier1"]["steps"] = [_audit({"action": "polars_sort", "by": ["a"], "maintain_order": True}, 1),
                                                  _audit({"action": "polars_with_columns", "exprs": []}, 2)]
    info = build_graph(raw).column_info("T1:A")
    assert info.names is None and "polars_with_columns" in info.reason
