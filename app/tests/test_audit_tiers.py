"""The right panel of Audit mode per place (`app/modules/audit_tiers.py`; D-0779, D-1456): which places the item shown has, and the recipe's own steps of each, on a recipe in the `from:` form.

Mutation index (each seen failing): K3 `recipe_lines` lists the audit steps as the recipe's own (D-1280); K1 `tiers_of` adds a place that is not on the path; K2 `place_name` names a named place by its tier only.

# @deps
# consumes: app/modules/audit_tiers.py, app/tests/from_s5_recipes.py
# doc: .claude/knowledge/decision_ledger.md (D-0779)
# @end_deps
"""
import copy

import pytest

from app.modules.audit_tiers import file_audit_lines, place_name, recipe_lines, tier_title, tier_value, tiers_of, tiers_open
from app.tests.from_s5_recipes import raw as make_raw
from utils.recipe_graph import build_graph


@pytest.fixture()
def raw():
    return make_raw()


@pytest.fixture()
def graph(raw):
    return build_graph(raw)


def test_a_place_shown_has_the_places_that_lead_to_it_itself_last(graph):
    assert tiers_of(graph, "T1:T", "") == ("T", ("T1:T",))
    assert tiers_of(graph, "T3:t3a", "") == ("T", ("T1:T", "T2:t2a", "T3:t3a"))


def test_a_plot_shown_has_the_path_of_the_place_it_reads_and_a_plot_that_reads_a_table_has_only_its_tier_1(graph):
    assert tiers_of(graph, "", "p_3") == ("T", ("T1:T", "T2:t2a", "T3:t3a"))
    assert tiers_of(graph, "", "p_t") == ("T", ("T1:T",))


def test_nothing_shown_and_a_stale_node_give_no_places(graph):
    assert tiers_of(graph, "", "") == (None, ())
    assert tiers_of(graph, "T3:gone", "") == (None, ())
    assert tiers_of(graph, "", "no_such_plot") == (None, ())


def test_a_named_place_is_named_by_its_ui_label_and_a_tier_1_by_its_tier(graph, raw):
    assert place_name(graph, raw, "T1:T") == "Tier 1"
    assert place_name(graph, raw, "T2:t2a") == "T2: Group A only"
    assert place_name(graph, raw, "T3:t3a") == "T3: First three of A"


def test_the_recipes_own_steps_of_a_place_are_listed_and_a_place_with_none_lists_nothing(raw):
    assert len(recipe_lines(raw, "T2:t2a")) == 1 and recipe_lines(raw, "T2:t2a") == ["Keeps rows where group equals A; rows with no group records are removed"]
    assert recipe_lines(raw, "T1:T") == [] and recipe_lines(raw, "T3:gone") == []


def test_an_audit_step_the_file_holds_is_an_audit_line_and_never_the_recipes_own(raw):
    raw = copy.deepcopy(raw)
    raw["data_schemas"]["T"]["tier2"]["t2a"]["steps"].append({"action": "modif_filter", "column": "group", "op": "eq", "value": "B", "na": "remove", "id": "audit_0a1b2c3d_1", "comment": "why"})
    assert len(recipe_lines(raw, "T2:t2a")) == 1
    assert len(file_audit_lines(raw, "T2:t2a")) == 1 and "why" in file_audit_lines(raw, "T2:t2a")[0]


def test_the_title_counts_steps_and_the_panel_value_has_no_colon():
    assert tier_title("Tier 1", 3, 1) == "Tier 1 (3 recipe steps, 1 audit step)"
    assert ":" not in tier_value("T2:t2a") and tier_value("T2:t2a") != tier_value("T3:t2a")


def test_a_new_place_opens_and_a_place_the_user_folded_stays_folded():
    shown = ("T1:T", "T2:t2a")
    assert set(tiers_open(shown, None, None)) == {tier_value(p) for p in shown}
    assert tiers_open(shown, [tier_value("T1:T")], [tier_value("T2:t2a")]) == [tier_value("T2:t2a")]
