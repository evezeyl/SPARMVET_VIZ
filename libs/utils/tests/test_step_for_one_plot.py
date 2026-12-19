"""Where a step for ONE plot goes, and the making and unmaking of that place (`utils.step_for_one_plot`; D-1456, D-1469, D-1514, D-1612).

Proved: the regular places first (the plot's own place, the empty tier 2, the empty tier 3), the node "steps for this plot" only between a shared named T3 and one plot, every later step of
that plot in the same place, which places the audit made and for which plot (`made_by_the_audit_for`), put in then take out gives back the recipe byte for byte (key order included), nothing given is changed, and what is refused.

Mutation index (each seen failing): MUTATION O1 a shared named T3 takes the step itself; MUTATION O2 the plot's `from:` is not set back; MUTATION O3 the emptied tier mapping stays;
MUTATION O4 the id is not made free; MUTATION O5 a place that still holds a step is taken out; MUTATION O6 the author's empty tier is dropped;
MUTATION O7 the id is not asked (a maker's place, or the place of another plot, is taken for one); MUTATION O8 the plot is cut out of the id; MUTATION O9 a place read by two plots, by none or by a join counts;
MUTATION O10 a place with a step of the recipe's maker counts.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_step_for_one_plot.py -q
"""
import copy
import json

import pytest

from utils import recipe_tiers
from utils.recipe_graph import build_graph
from utils.step_for_one_plot import ITSELF, NEW_PLOT_STEPS, NEW_T2, NEW_T3, AuditPlace, NoPlaceError, made_by_the_audit_for, place_for_one_plot, with_place_for_one_plot, without_audit_place

KEEP = {"action": "modif_filter", "column": "v", "op": "ge", "value": 1, "na": "keep"}
AUDIT = {"action": "modif_filter", "column": "v", "op": "ge", "value": 2, "na": "remove", "id": "audit_0a1b2c3d_1", "comment": "a bad measure"}


def plot(source):
    return {"ui_label": "P", "from": source, "why": "asked for", "mapping": {"x": "id"}, "layers": [{"name": "plotnine_geom_bar"}]}


def table(**tiers):
    return {"ui_label": "A", "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Int64"}}, "tier1": {"steps": []}, **tiers, "description": "last key"}


def recipe(plots, **tiers):
    return {"id": "r", "data_schemas": {"A": table(**tiers), "B": table()}, "analysis_groups": {"g": {"ui_label": "G", "plots": {name: plot(source) for name, source in plots.items()}}}}


T2 = {"a2": {"ui_label": "Counted", "from": "A", "steps": [KEEP]}}
T3 = {"a3": {"ui_label": "Shared", "from": "a2", "steps": [KEEP]}}


def text(raw):
    return json.dumps(raw)      # not sorted: the order of the keys is part of what must come back


CASES = {
    "itself_t1": ({"p": "A"}, {}, ITSELF, "T1:A", "T1:A"),
    "itself_t2": ({"p": "a2", "q": "A"}, {"tier2": T2}, ITSELF, "T2:a2", "T2:a2"),
    "itself_t3": ({"p": "a3", "q": "a2"}, {"tier2": T2, "tier3": T3}, ITSELF, "T3:a3", "T3:a3"),
    "new_t2": ({"p": "A", "q": "A"}, {}, NEW_T2, "T2:audit_for_p", "T1:A"),
    "new_t3": ({"p": "a2", "q": "a2"}, {"tier2": T2}, NEW_T3, "T3:audit_for_p", "T2:a2"),
    "new_t3_beside_a_t3": ({"p": "a2", "q": "a3"}, {"tier2": T2, "tier3": T3}, NEW_T3, "T3:audit_for_p", "T2:a2"),
    "new_plot_steps": ({"p": "a3", "q": "a3"}, {"tier2": T2, "tier3": T3}, NEW_PLOT_STEPS, "PS:audit_for_p", "T3:a3"),
}


@pytest.mark.parametrize("name", CASES)
def test_the_place_that_takes_the_step(name):          # MUTATION O1
    plots, tiers, case, node, reads = CASES[name]
    raw = recipe(plots, **copy.deepcopy(tiers))
    before = text(raw)
    plan = place_for_one_plot(raw, "p")
    assert (plan.case, plan.node, plan.reads, plan.table) == (case, node, reads, "A")
    assert plan.is_new is (case != ITSELF) and plan.place_id == node.split(":")[1]
    assert text(raw) == before


@pytest.mark.parametrize("name", CASES)
def test_put_in_and_take_out_give_the_recipe_back_byte_for_byte(name):          # MUTATIONS O2, O3
    plots, tiers, case, node, reads = CASES[name]
    raw = recipe(plots, **copy.deepcopy(tiers))
    before = text(raw)
    made, plan = with_place_for_one_plot(raw, "p")
    assert text(raw) == before
    if case == ITSELF:
        assert text(made) == before
        return
    assert text(made) != before
    graph = build_graph(made)
    assert graph.plot_from("p") == node and graph.parents(node) == [reads] and graph.children(node) == ["P:p"]
    assert build_graph(raw).plot_from("q") == graph.plot_from("q")          # the other plot reads what it read
    assert recipe_tiers.named_place_index(made)[plan.place_id][2] == {"ui_label": "steps for this plot", "from": reads.split(":")[1], "steps": []}
    assert text(without_audit_place(made, plan.place_id)) == before
    assert text(without_audit_place(made, plan.place_id, original=raw)) == before


def test_every_later_step_for_that_plot_goes_to_its_own_place():
    raw = recipe({"p": "a3", "q": "a3"}, tier2=T2, tier3=T3)
    made, plan = with_place_for_one_plot(raw, "p")
    again = place_for_one_plot(made, "p")
    assert (again.case, again.node) == (ITSELF, "PS:audit_for_p")


def test_two_plots_of_one_shared_t3_each_get_their_own_node():
    raw = recipe({"p": "a3", "q": "a3"}, tier2=T2, tier3=T3)
    one, _ = with_place_for_one_plot(raw, "p")
    both, plan = with_place_for_one_plot(one, "q")
    assert plan.node == "PS:audit_for_q" and plan.reads == "T3:a3"          # q still shares a3 with p, who reads it through its node
    assert build_graph(both).children("T3:a3") == ["PS:audit_for_p", "PS:audit_for_q"]
    assert text(without_audit_place(without_audit_place(both, "audit_for_p"), "audit_for_q")) == text(raw)
    assert text(without_audit_place(without_audit_place(both, "audit_for_q"), "audit_for_p")) == text(raw)


def test_an_id_that_is_taken_gets_a_number():          # MUTATION O4
    raw = recipe({"p": "a3", "q": "a3"}, tier2=T2, tier3=T3)
    raw["data_schemas"]["audit_for_p"] = table()
    made, plan = with_place_for_one_plot(raw, "p")
    assert plan.node == "PS:audit_for_p_2" and build_graph(made).plot_from("p") == "PS:audit_for_p_2"


def test_a_place_that_still_holds_a_step_is_not_taken_out():          # MUTATION O5
    made, plan = with_place_for_one_plot(recipe({"p": "a3", "q": "a3"}, tier2=T2, tier3=T3), "p")
    recipe_tiers.named_place_index(made)[plan.place_id][2]["steps"].append(AUDIT)
    with pytest.raises(NoPlaceError, match="still holds a step"):
        without_audit_place(made, plan.place_id)


@pytest.mark.parametrize("empty", [{}, None])
def test_an_empty_tier_the_author_wrote_stays(empty):          # MUTATION O6
    raw = recipe({"p": "A", "q": "A"}, tier2=empty)
    made, plan = with_place_for_one_plot(raw, "p")
    assert text(without_audit_place(made, plan.place_id, original=raw)) == text(raw)


def test_what_is_refused_in_plain_words():
    raw = recipe({"p": "a3", "q": "a3"}, tier2=T2, tier3=T3)
    with pytest.raises(NoPlaceError, match="no plot 'nobody'"):
        place_for_one_plot(raw, "nobody")
    for name in ("a3", "nowhere"):
        with pytest.raises(NoPlaceError, match="is not a place the audit made"):
            without_audit_place(raw, name)
    broken = recipe({"p": "nowhere"})
    with pytest.raises(NoPlaceError, match="cannot be read"):
        place_for_one_plot(broken, "p")
    meta = recipe({"p": "metadata_schema", "q": "A"})
    meta["metadata_schema"] = table()
    with pytest.raises(NoPlaceError, match="metadata table is not a place"):
        place_for_one_plot(meta, "p")


def test_a_node_that_a_second_plot_reads_takes_no_step():
    made, plan = with_place_for_one_plot(recipe({"p": "a3", "q": "a3", "r": "a3"}, tier2=T2, tier3=T3), "p")
    recipe_tiers.plot_entry(made, "q")["from"] = plan.place_id
    with pytest.raises(NoPlaceError, match="something else reads it too"):
        place_for_one_plot(made, "p")


MADE = {name: case for name, case in CASES.items() if case[2] != ITSELF}


@pytest.mark.parametrize("with_step", [False, True])
@pytest.mark.parametrize("name", MADE)
def test_a_place_the_audit_made_is_recognised_with_its_plot(name, with_step):          # MUTATION O8
    plots, tiers, _case, node, reads = MADE[name]
    made, plan = with_place_for_one_plot(recipe(plots, **copy.deepcopy(tiers)), "p")
    if with_step:
        recipe_tiers.named_place_index(made)[plan.place_id][2]["steps"].append(AUDIT)
    assert made_by_the_audit_for(made, plan.place_id) == AuditPlace("audit_for_p", "p", node, reads.split(":")[1], "A")
    others = set(recipe_tiers.collection_bodies_in_order(made)) | set(recipe_tiers.named_place_index(made)) - {plan.place_id}
    assert [other for other in sorted(others) if made_by_the_audit_for(made, other) is not None] == []


def test_a_place_of_the_recipe_maker_is_never_taken_for_one():          # MUTATION O7
    """A maker's own named T3 that one plot reads, beside a shared named T3 and, in a text nobody checked, reading it; and a name that only looks close."""
    own = {"ui_label": "steps for this plot", "from": "a2", "steps": []}
    for source in ("a2", "a3"):
        raw = recipe({"p": "own", "q": "a3", "s": "a3"}, tier2=T2, tier3={**T3, "own": {**own, "from": source}})
        assert made_by_the_audit_for(raw, "own") is None
    for name in ("audit_p", "audit_for_", "my_audit_for_p"):
        raw = recipe({"p": name, "q": "a3", "s": "a3"}, tier2=T2, tier3={**T3, name: {**own, "from": "a3"}})
        assert made_by_the_audit_for(raw, name) is None
    assert made_by_the_audit_for(recipe({"p": "A"}), "audit_for_p") is None          # the recipe has no such place
    assert made_by_the_audit_for(recipe({"p": "A"}), "A") is None and made_by_the_audit_for(recipe({"p": "A"}), None) is None


def test_a_place_with_a_step_of_the_recipe_maker_is_not_one():          # MUTATION O10
    raw = recipe({"p": "audit_for_p", "q": "a3", "s": "a3"}, tier2=T2, tier3={**T3, "audit_for_p": {"ui_label": "L", "from": "a3", "steps": [KEEP, AUDIT]}})
    assert made_by_the_audit_for(raw, "audit_for_p") is None


def test_the_plot_is_the_one_that_reads_the_place_not_the_text_of_the_id():          # MUTATIONS O7, O8
    node = {"ui_label": "L", "from": "a3", "steps": [AUDIT]}
    numbered = {**T3, "audit_for_p": node, "audit_for_p_2": node}
    raw = recipe({"p": "audit_for_p", "p_2": "audit_for_p_2", "q": "a3"}, tier2=T2, tier3=numbered)
    assert [made_by_the_audit_for(raw, name).plot_id for name in ("audit_for_p", "audit_for_p_2")] == ["p", "p_2"]
    raw = recipe({"p": "audit_for_p_2", "q": "audit_for_p"}, tier2=T2, tier3=numbered)
    assert made_by_the_audit_for(raw, "audit_for_p_2").plot_id == "p"          # the numbered id, taken because `audit_for_p` is there
    assert made_by_the_audit_for(raw, "audit_for_p") is None                   # the id of p, read by q


@pytest.mark.parametrize("plots", [{"p": "a3", "q": "a3"}, {"p": "audit_for_p", "q": "audit_for_p"}], ids=["no plot", "two plots"])
def test_a_place_not_read_by_one_plot_only_is_not_one(plots):          # MUTATION O9
    raw = recipe(plots, tier2=T2, tier3={**T3, "audit_for_p": {"ui_label": "L", "from": "a3", "steps": [AUDIT]}})
    assert made_by_the_audit_for(raw, "audit_for_p") is None


def test_a_place_that_a_join_or_another_place_reads_is_not_one():          # MUTATION O9
    made, plan = with_place_for_one_plot(recipe({"p": "A", "q": "A"}), "p")
    assert made_by_the_audit_for(made, plan.place_id) is not None
    joined = copy.deepcopy(made)
    joined["joins"] = {"J": {"ui_label": "J", "from": [plan.place_id, "B"], "tier1": {"steps": []}}}
    assert made_by_the_audit_for(joined, plan.place_id) is None
    nested = copy.deepcopy(made)
    nested["data_schemas"]["A"]["tier3"] = {"c3": {"ui_label": "C", "from": plan.place_id, "steps": []}}
    assert made_by_the_audit_for(nested, plan.place_id) is None
