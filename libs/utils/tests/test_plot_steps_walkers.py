"""Everything that walks the recipe graph gives the right answer for the place "steps for this plot" (D-1514, D-1612): the walk of a column (`lineage_walk`), the lineage as data
(`lineage_data`), its words and map (`lineage_layout`), the rule of a key drop (`key_drop`) and the backward lineage of a plot (`recipe_structure`).

The recipe: table A, named T2 `t2`, named T3 `t3` read by the plots p, q and r; the place `audit_for_p` between `t3` and p. Proved: a step at `t3` reaches p, q and r; a step at `audit_for_p`
reaches p only; the place is in no other plot's path; its words name the plot.

Mutation index (each seen failing): MUTATION W1 the walk does not know the kind; MUTATION W2 a place for one plot with no steps is a place of the walk; MUTATION W3 the lineage draws the empty
place; MUTATION W4 the sentence is the one of a named T3; MUTATION W5 the tier of the place in the key drop is 1; MUTATION W6 the lineage of the plot stops at the place.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_plot_steps_walkers.py -q
"""
import copy

import yaml

from utils import lineage_layout
from utils.key_drop import DropGate, drop_facts
from utils.lineage_data import lineage_of
from utils.lineage_records import Start
from utils.lineage_walk import LineageIndex
from utils.plan_book import PlanBook
from utils.recipe_graph import build_graph
from utils.recipe_structure import build_plot_lineage

NODE = "PS:audit_for_p"
COLUMNS = [("id", "String"), ("v", "Int64")]


def keep(value, **extra):
    return {"action": "modif_filter", "column": "v", "op": "ge", "value": value, "na": "keep", **extra}


AUDIT = keep(5, id="audit_0a1b2c3d_1", comment="a bad measure")


def recipe(own=(AUDIT,), shared=(keep(3),)):
    def plot(source, label):
        return {"ui_label": label, "from": source, "mapping": {"x": "id"}, "layers": [{"name": "plotnine_geom_bar"}]}
    return {"id": "r", "data_schemas": {"A": {
        "ui_label": "Samples", "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Int64"}}, "tier1": {"steps": [keep(1)]},
        "tier2": {"t2": {"ui_label": "Two", "from": "A", "steps": [keep(2)]}},
        "tier3": {"t3": {"ui_label": "Three", "from": "t2", "steps": list(shared)}, "audit_for_p": {"ui_label": "steps for this plot", "from": "t3", "steps": list(own)}}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": plot("audit_for_p", "First"), "q": plot("t3", "Second"), "r": plot("t3", "Third")}}}}


def plans(raw):
    graph = build_graph(raw)
    return graph, PlanBook.of({(n, k): COLUMNS for n in graph.nodes() for k in range(len(graph.node(n).steps) + 1)})



def test_the_walk_offers_the_place_and_says_which_plots_each_place_reaches():          # MUTATION W1
    raw = recipe()
    graph, book = plans(raw)
    for start in ("P:p", NODE, "T1:A"):
        walk = LineageIndex(graph, book).walk(Start(start, "v"), levels=("T1", "T2", "T3"))
        assert [line.place for line in walk.lines if line.place in ("T1:A", "T2:t2", "T3:t3", NODE)] == ["T1:A", "T2:t2", "T3:t3", NODE], start
    below = {place: set(graph.below(place)) for place in ("T3:t3", NODE)}
    assert below == {"T3:t3": {NODE, "P:p", "P:q", "P:r"}, NODE: {"P:p"}}
    assert NODE in graph.lineage_back("P:p") and NODE not in graph.lineage_back("P:q")


def test_a_place_with_no_steps_is_no_place_of_the_walk_and_no_node_of_the_lineage():          # MUTATIONS W2, W3
    raw = recipe(own=())
    graph, book = plans(raw)
    walk = LineageIndex(graph, book).walk(Start("P:p", "v"), levels=("T1", "T2", "T3"))
    assert NODE not in [line.place for line in walk.lines]
    lineage = lineage_of(raw)
    assert NODE not in [n.id for n in lineage.nodes] and ("T3:t3", "P:p") in lineage.edges


def test_the_lineage_as_data_has_the_place_between_the_shared_t3_and_its_plot():          # MUTATION W4
    raw = recipe()
    lineage = lineage_of(raw)
    assert [e for e in lineage.edges if NODE in e] == [("T3:t3", NODE), (NODE, "P:p")]
    assert lineage.reach[NODE].results == ("P:p",) and set(lineage.reach["T3:t3"].results) == {"P:p", "P:q", "P:r"}
    (path,) = lineage.reach["T1:A"].paths["P:p"]
    assert path.nodes == ("T2:t2", "T3:t3", NODE, "P:p") and len(path.steps) == 3
    assert [p.nodes for p in lineage.reach["T1:A"].paths["P:q"]] == [("T2:t2", "T3:t3", "P:q")]
    node = lineage.node(NODE)
    assert node.kind == "PS" and node.tier == 3 and node.table == "A" and node.shown == "steps for this plot"
    assert "First" in node.what and "Three" in node.what and "no other plot reads it" in node.what


def test_the_words_and_the_map_know_the_place():
    lineage = lineage_of(recipe())
    text = lineage_layout.line_text(lineage.node(NODE))
    assert text.startswith("T3: steps for this plot")
    view = lineage_layout.view_data(lineage)
    assert NODE in repr(view) and "steps for one plot of an original table" in repr(view)
    assert NODE in lineage_layout.around_ids(lineage, "T3:t3") and NODE not in lineage_layout.around_ids(lineage, "P:q")


def test_a_drop_at_the_place_is_after_every_join():          # MUTATION W5
    raw = recipe()
    raw["data_schemas"]["B"] = {"ui_label": "B", "input_fields": {"id": {"type": "String", "is_entity_id": True}}, "tier1": {"steps": []}}
    raw["joins"] = {"J": {"ui_label": "J", "from": ["A", "B"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": ["id"], "how": "left", "maintain_order": "left_right"}]}}}
    graph, book = plans(raw)
    assert drop_facts(raw, "T1:A", "id", book).refused
    assert not drop_facts(raw, NODE, "id", book).refused
    assert DropGate(raw, book).facts(NODE, "id").place == NODE
    assert "steps for this plot" in DropGate(raw, book)._refusal_sentence(NODE, [("id", "is a key")]) and "T3" in DropGate(raw, book)._refusal_sentence(NODE, [("id", "is a key")])


def test_the_backward_lineage_of_the_plot_goes_through_the_place(tmp_path):          # MUTATION W6
    path = tmp_path / "r.yaml"
    path.write_text(yaml.safe_dump(recipe(), sort_keys=False))
    steps = [(s["type"], s["schema_id"]) for s in build_plot_lineage("p", str(path))]
    assert [s for s in steps if s[0] == "wrangling"][-3:] == [("wrangling", "t2"), ("wrangling", "t3"), ("wrangling", "audit_for_p")]
    assert "audit_for_p" not in [s["schema_id"] for s in build_plot_lineage("q", str(path))]
    label = [s["label"] for s in build_plot_lineage("p", str(path)) if s["schema_id"] == "audit_for_p"]
    assert label == ["audit_for_p / steps for this plot"]


def test_nothing_given_is_changed():
    raw = recipe()
    before = copy.deepcopy(raw)
    lineage_of(raw)
    plans(raw)
    assert raw == before
