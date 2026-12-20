"""The rule of places (D-0553, D-0555, D-0560): places, below, valid sets of chosen places, derived places. Pure graph, no engine."""
import pytest

from utils.recipe_graph import build_graph, chosen_places_problem, derived_places, places_of
from utils.recipe_graph import below as below_of
from utils.recipe_loader import load_recipe


def small():
    """A join J of A and B with a named T2 `s` and a named T3 `u` after it; the plot P reads `u` (D-1452, D-1470; a plot holds no steps, D-1426)."""
    def sch(cols):
        return {"source": {"type": "local_tsv", "path": "x.tsv"}, "input_fields": {c: {"type": "String"} for c in cols}, "tier1": {"steps": []}}
    return {"id": "r",
            "data_schemas": {"A": sch(["id", "a"]), "B": sch(["id", "b"])},
            "joins": {"J": {"from": ["A", "B"],
                            "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]},
                            "tier2": {"s": {"ui_label": "S", "from": "J", "steps": [{"action": "polars_sort", "by": ["id"], "maintain_order": True}]}},
                            "tier3": {"u": {"ui_label": "U", "from": "s", "steps": [{"action": "polars_sort", "by": ["id"], "maintain_order": True}]}}}},
            "analysis_groups": {"g": {"ui_label": "G", "plots": {
                "P": {"from": "u", "mapping": {"x": "id"}, "layers": [{"name": "plotnine_geom_col"}]}}}}}


def test_places_are_tier1_of_tables_and_the_named_tier2_and_tier3_places_never_the_files_or_the_plots():
    ids = places_of(small())
    assert ids == ["T1:A", "T1:B", "T1:J", "T2:s", "T3:u"]          # a table has no unnamed T2 or T3 place; DS nodes and the plot never
    assert not any(i.startswith(("DS:", "P:")) for i in ids)


def test_below_follows_join_named_place_and_plot_edges_and_not_the_place_itself():
    assert below_of(small(), "T1:A") == ["T1:J", "T2:s", "T3:u", "P:P"]     # the plot reads the named T3: it is below too, but it is no place
    assert below_of(small(), "T1:J") == ["T2:s", "T3:u", "P:P"]
    assert below_of(small(), "T2:s") == ["T3:u", "P:P"]
    assert below_of(small(), "T3:u") == ["P:P"]
    with pytest.raises(KeyError):
        below_of(small(), "T1:nope")


def test_the_tier1_places_of_the_original_tables_together_are_valid():
    assert chosen_places_problem(small(), ["T1:A", "T1:B"]) is None
    assert chosen_places_problem(small(), []) is None


def test_one_place_below_another_is_refused_with_both_named_in_either_order():
    for chosen in (["T1:A", "T1:J"], ["T1:J", "T1:A"], ["T1:A", "T3:u"], ["T2:s", "T3:u"]):
        sentence = chosen_places_problem(small(), chosen)
        assert sentence and all(f"'{n}'" in sentence for n in chosen)
    assert chosen_places_problem(small(), ["T1:A", "T1:A"]) is None        # the same place twice is one place


def test_an_unknown_id_a_first_node_and_an_unread_tier2_are_refused_in_plain_words():
    assert "not a place of this recipe" in chosen_places_problem(small(), ["T1:zzz"])
    assert "the file as read" in chosen_places_problem(small(), ["DS:A"])
    assert "not a place of this recipe" in chosen_places_problem(small(), ["T2:A"])       # a table has no unnamed T2
    assert "not a place of this recipe" in chosen_places_problem(small(), ["T3:P"])       # a plot holds no steps (D-1426): no place of its own


def test_derived_places_are_the_places_below_the_chosen_ones():
    assert derived_places(small(), ["T1:A"]) == ["T1:J", "T2:s", "T3:u"]
    assert derived_places(small(), ["T1:A", "T1:B"]) == ["T1:J", "T2:s", "T3:u"]
    assert derived_places(small(), ["T3:u"]) == []
    assert "P:P" not in derived_places(small(), ["T1:A"])                   # a node that is not a place is not listed


