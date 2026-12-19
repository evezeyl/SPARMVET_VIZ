"""Who reads a place, said before a step is added (DESIGN 9.3; D-1456, D-1475, D-1520, D-1521). Words PROVISIONAL: the tests check what is named, not the sentences."""
import copy

from app.modules.audit_readers import readers_notice
from app.modules.audit_try import panel_model
from app.tests.from_s5_recipes import raw
from utils.recipe_graph import build_graph


def graph_of(mutate=None):
    r = raw()
    if mutate:
        mutate(r)
    return build_graph(r)


def name_of(node):
    return node


def test_a_shared_named_t3_lists_both_plots_that_read_it():
    lines = readers_notice(graph_of(), ["T3:t3a"], name_of)
    text = " ".join(lines)
    assert "P:p_3" in text and "P:p_3b" in text
    assert "P:p_b" not in text and "P:p_t" not in text


def test_a_place_with_a_plot_below_a_table_lists_it_as_below():
    lines = readers_notice(graph_of(), ["T2:t2a"], name_of)
    text = " ".join(lines)
    # p_a reads t2a directly; p_3 and p_3b read the named T3 built from it
    assert "directly: P:p_a" in text
    assert "below it: P:p_3, P:p_3b" in text


def test_a_place_no_plot_reads_says_so():
    def add_unread(r):
        r["data_schemas"]["U"]["tier2"] = {"u2": {"ui_label": "U2", "from": "U", "steps": []}}
    lines = readers_notice(graph_of(add_unread), ["T2:u2"], name_of)
    assert len(lines) >= 1 and "no figure changes" in lines[0].lower()


def test_joins_read_t1_and_not_the_named_place():
    lines = readers_notice(graph_of(), ["T2:t2a"], name_of)
    assert any("joins read the tier 1" in line and "T1:J" in line and "T1:T" in line for line in lines)


def test_no_joins_line_at_t1_or_for_a_table_no_join_reads():
    assert not any("joins read" in l for l in readers_notice(graph_of(), ["T1:T"], name_of))
    def add_unread(r):
        r["data_schemas"]["V"] = copy.deepcopy(r["data_schemas"]["U"])
        r["data_schemas"]["V"]["tier2"] = {"v2": {"ui_label": "V2", "from": "V", "steps": []}}
    assert not any("joins read" in l for l in readers_notice(graph_of(add_unread), ["T2:v2"], name_of))


def test_a_deduplicated_place_is_named_p3():
    def dedupe(r):
        r["data_schemas"]["T"]["tier2"]["t2b"]["steps"] = [{"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}]
    g = graph_of(dedupe)
    assert any("removes duplicate rows" in l for l in readers_notice(g, ["T2:t2b"], name_of))
    assert any("removes duplicate rows" in l for l in readers_notice(g, ["T3:t3b"], name_of)), "a place below inherits it"
    assert not any("removes duplicate rows" in l for l in readers_notice(g, ["T2:t2a"], name_of))


def test_an_aggregating_place_names_p1_only_for_a_row_filter():
    def agg(r):
        r["data_schemas"]["T"]["tier2"]["t2b"]["steps"] = [{"action": "polars_group_by", "by": ["group"], "aggs": {}}]
    g = graph_of(agg)
    assert any("after an aggregation" in l for l in readers_notice(g, ["T2:t2b"], name_of, True))
    assert not any("after an aggregation" in l for l in readers_notice(g, ["T2:t2b"], name_of, False))


def test_an_unknown_place_is_skipped_and_nothing_is_refused():
    assert readers_notice(graph_of(), ["T3:nothing"], name_of) == ()


class _R:
    def __init__(self, places):
        self.error = ""
        self.effects = [type("E", (), {"place": p, "rows_removed": 1, "rows_before": 5, "state": "trial", "columns_removed": (), "columns_before": ()})() for p in places]
        self.reaches = []


def test_the_trial_panel_carries_the_readers_only_when_the_graph_is_given():
    g = graph_of()
    with_graph = panel_model(_R(["T3:t3a"]), [], name_of, graph=g)
    assert any("P:p_3b" in line for line in with_graph.readers)
    assert panel_model(_R(["T3:t3a"]), [], name_of).readers == ()


JOIN_STEP = {"action": "polars_join", "right_ingredient": "U", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
UNIQUE_STEP = {"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}
GROUP_STEP = {"action": "polars_group_by", "by": ["group"], "aggs": {}}


def _joined(ingredient_step, after_join=()):
    def mutate(r):
        r["data_schemas"]["U"]["tier1"]["steps"] = [ingredient_step]
        r["joins"]["J"]["tier1"]["steps"] = [dict(JOIN_STEP), *after_join]
    return graph_of(mutate)


def test_a_joined_place_is_not_said_deduplicated_because_an_ingredient_is():
    g = _joined(dict(UNIQUE_STEP))
    assert not any("removes duplicate rows" in l for l in readers_notice(g, ["T1:J"], name_of))
    assert any("removes duplicate rows" in l for l in readers_notice(g, ["T1:U"], name_of)), "the ingredient itself is still said"


def test_a_unique_step_after_the_join_is_said_at_the_join_and_below():
    g = _joined(dict(UNIQUE_STEP), after_join=[dict(UNIQUE_STEP)])
    assert any("removes duplicate rows" in l for l in readers_notice(g, ["T1:J"], name_of))


def test_the_aggregation_line_survives_a_join_of_an_aggregated_table():
    g = _joined(dict(GROUP_STEP))
    assert any("after an aggregation" in l for l in readers_notice(g, ["T1:J"], name_of, True))
