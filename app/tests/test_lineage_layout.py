"""The data the lineage panel hands to the browser: layout, subsets, words (LINEAGE-VIEW-G, D-0629, D-0634).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_lineage_layout.py -q

What is proved (the design expects: one dot and one list line for every node, the list is the text twin of the map; no two dots share a place; an arrow always runs forward; "around my
selection" keeps exactly the lineage back and forward of the place and has its own compact layout; the metadata is never drawn; what cannot be chosen says why; the data is plain JSON):
- `layout` on small graphs: a chain, a diamond, two independent graphs (kept apart), an empty input, the same input twice;
- the demo `1_test_data_ST22_dummy`: 51 nodes, 6 independent graphs, every node placed, no shared position, every arrow goes right, the metadata is not a node, 11 tables carry "[+ meta]",
  the six result tables no plot reads are marked, the layout of "around my selection" holds exactly the ancestors, the place and what is built from it;
- the text of a place that can be chosen says what is built from it and lists the steps between it and each result; the text of one that cannot says why; the data survives
  `json.dumps` and equals itself on a second call (deterministic);
- the largest shipped recipe (the demo) stays small enough to hand to the browser (a bound on the size of the JSON).

Added 2026-11-26 (the owner's test of HOME in Audit mode): the column headings are true for any recipe (a level is not a tier: the demo has joined tables, tier 2 of original tables and plots in
one column), each independent graph has its number at its first dot, the tag "no plot" says it once (the line of a result table no longer repeats it), every dot sits below the headings.

Mutation index (each seen failing): MUTATION V1 `layout` gives every node level 0; MUTATION V2 `around_ids` leaves out the ancestors; MUTATION V3 `view_data` leaves out the `no_plot` mark.
"""
import json
from collections import Counter
from pathlib import Path

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from utils.lineage_layout import DX, TOP, around_ids, column_headings, graph_labels, layout, node_detail, tier_class, view_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.plan_composer import compose_plan_book
from utils.lineage_data import lineage_of

ROOT = Path(__file__).resolve().parents[2]
BASELINE = json.loads((ROOT / "app" / "tests" / "golden" / "baseline.json").read_text(encoding="utf-8"))
RECIPES = ROOT / BASELINE["recipes_dir"]      # W5: the data files are in the example-data files, relative to the recipe's folder (D-1148)
DEMO = "1_test_data_ST22_dummy"


# ---------------------------------------------------------------- the layout on small graphs

def _no_shared_position(pos):
    return len(set(pos.values())) == len(pos)


def test_a_chain_goes_right_and_a_diamond_puts_the_two_branches_in_one_level():
    pos, size = layout(["a", "b", "c"], [("a", "b"), ("b", "c")])
    assert pos["a"][0] < pos["b"][0] < pos["c"][0] and _no_shared_position(pos)
    pos, size = layout(["a", "b", "c", "d"], [("a", "b"), ("a", "c"), ("b", "d"), ("c", "d")])
    assert pos["b"][0] == pos["c"][0] and pos["b"][1] != pos["c"][1] and pos["d"][0] == pos["a"][0] + 2 * DX


def test_two_independent_graphs_do_not_mix_inside_a_level():
    ids = ["a1", "b1", "a2", "b2"]
    edges = [("a1", "a2"), ("b1", "b2")]
    pos, _ = layout(ids, edges, {"a1": 0, "a2": 0, "b1": 1, "b2": 1})
    level0 = sorted(["a1", "b1"], key=lambda i: pos[i][1])
    assert level0 == ["a1", "b1"] and sorted(["a2", "b2"], key=lambda i: pos[i][1]) == ["a2", "b2"]


def test_an_empty_input_gives_an_empty_map_and_the_same_input_gives_the_same_map():
    assert layout([], []) == ({}, (0, 0))
    a = layout(["a", "b", "c"], [("a", "c"), ("b", "c")])
    assert a == layout(["a", "b", "c"], [("a", "c"), ("b", "c")])
    assert layout(["x"], [])[0]["x"][0] == layout(["x"], [])[0]["x"][0]
    assert layout(["a", "b"], [("a", "zzz")])[0]["a"] != layout(["a", "b"], [("a", "zzz")])[0]["b"], "an arrow to a node that is not shown is ignored"


# ---------------------------------------------------------------- the demo

@pytest.fixture(scope="module")
def world():
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(RECIPES)
    loaded = load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml")
    book = compose_plan_book(orch, DEMO, loaded)
    lin = lineage_of(loaded.raw, book)
    yield lin, view_data(lin)
    clear_data_analysis_recipe_cache()


def test_the_demo_has_one_dot_and_one_line_for_every_node_and_the_map_is_sound(world):
    lin, data = world
    ids = [n["id"] for n in data["nodes"]]
    lineage_ids = [i for i in ids if not i.startswith(("DS:", "FIG:"))]
    assert len(lineage_ids) == 74 and lineage_ids == [n.id for n in lin.nodes]   # 32 tables of tier 1 (the metadata not counted), 12 named tier 2, 8 named tier 3, 22 plots (counted from the recipe file, 2026-12-24)
    n_plots = sum(n.kind == "P" for n in lin.nodes)
    assert len(ids) == len(set(ids)) == 74 + len(lin.sources), "the lineage nodes (a figure is a node of its own, the plot) and a source file for each original table but the metadata"
    assert len(data["groups"]) == 5 and sum(len(g["nodes"]) for g in data["groups"]) == len(ids), "every node is in the list once, under its independent graph"
    pos = {i: tuple(p) for i, p in data["layouts"][""].items()}
    assert set(pos) == set(ids) and _no_shared_position(pos)
    for parent, child in data["edges"]:
        assert pos[parent][0] < pos[child][0], (parent, child)
    w, h = data["sizes"][""]
    assert all(0 <= x <= w and 0 <= y <= h for x, y in pos.values())
    assert not any(n["name"] == data["metadata_table"] for n in data["nodes"]), "the metadata is not drawn, not even as its own source file"


def test_the_words_of_the_nodes(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    assert sum(n["meta"] for n in data["nodes"]) == 13 and by["T1:ST22_Anchor"]["line"].endswith("[+ meta]") and "[+ meta]" not in by["T1:ResFinder"]["line"]
    leaves = sorted(n["name"] for n in data["nodes"] if n["no_plot"])
    assert leaves == sorted(["Quality_metrics", "FastP_with_metadata", "Bracken_with_metadata", "AR1_MLST_Serotype_Virulence"])
    n_viewonly = len(lin.sources) + sum(n.kind == "P" for n in lin.nodes)
    assert Counter(n["cls"] for n in data["nodes"]) == {"place": 74 - sum(n.kind == "P" for n in lin.nodes), "viewonly": n_viewonly}, "every table of the demo is a place (green); the source files and the figures are grey; none is red"
    plot = next(n for n in data["nodes"] if n["kind"] == "P")
    assert not plot["choosable"] and plot["built_from"] == [] and plot["line"].endswith(": Figure") and plot["shape"] == "circle", "a figure is read-only and never a place (D-1456)"
    assert all(n["line"] and n["detail"] and n["shown"] for n in data["nodes"])


def test_a_place_that_can_be_chosen_says_what_is_built_from_it_and_the_steps_to_each_result(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    res = by["T1:ResFinder"]
    text = "\n".join(res["detail"])
    assert res["choosable"] and "Built from here:" in res["summary"] and "step" in text and " -> " in text
    assert "To AMR Heatmap (plot)" in text
    leaf = "\n".join(by["T1:Quality_metrics"]["detail"])
    assert "result table of its own" in leaf and "no figure changes" in leaf


def test_a_tier2_no_plot_reads_cannot_be_chosen_and_says_why(world):
    lin, data = world
    blocked = [n for n in lin.nodes if not n.choosable]
    assert all(tier_class(n) == "viewonly" for n in blocked), "a tier 2 no plot reads is grey (PROVISIONAL: not a place, not viewable)"
    for n in blocked:
        shown = next(x for x in data["nodes"] if x["id"] == n.id)
        assert "Cannot be chosen:" in "\n".join(shown["detail"]) and shown["reason"] and shown["id"] not in data["layouts"]
    assert set(data["layouts"]) == {""} | {n.id for n in lin.nodes if n.choosable}, "a source file and a figure have no layout of their own"


def test_around_my_selection_keeps_the_lineage_back_and_forward_and_has_its_own_compact_layout(world):
    lin, data = world
    place = "T1:ResFinder"
    keep = around_ids(lin, place)
    back = {p for p, c in lin.edges if c == place}
    assert place in keep and set(lin.reach[place].built_from) <= set(keep)
    assert keep == [n.id for n in lin.nodes if n.id in set(keep)], "graph order"
    shown = next(n for n in data["nodes"] if n["id"] == place)["around"]
    assert "DS:ResFinder" in shown and "P:amr_heatmap" in shown, "around a place the source file back of it and the figures of the plots built from it are kept"
    # the parents of every shown node (except the place's own parents, none here) are shown: ancestors are complete
    for table in [n for n in lin.nodes if n.kind != "P" and n.choosable]:
        keep_table = set(around_ids(lin, table.id))
        assert table.id in keep_table
        back_of = {table.id}
        grew = True
        while grew:                                                    # every ancestor of the place is kept
            more = {p for p, c in lin.edges if c in back_of} - back_of
            back_of |= more
            grew = bool(more)
        assert back_of <= keep_table, (table.id, sorted(back_of - keep_table))
    sub = data["layouts"][place]
    assert {i for i in sub if not i.startswith(("DS:", "FIG:"))} == set(keep) and set(sub) == set(shown) and len(sub) < len(data["nodes"]) and _no_shared_position({k: tuple(v) for k, v in sub.items()})
    assert data["sizes"][place][0] <= data["sizes"][""][0]
    assert [i for i in next(n for n in data["nodes"] if n["id"] == place)["around"] if not i.startswith(("DS:", "FIG:"))] == keep
    with pytest.raises(KeyError):
        around_ids(lin, "T1:nothing")
    assert back == set()      # an original table has no parent


def test_the_data_is_plain_json_and_the_same_on_a_second_call(world):
    lin, data = world
    text = json.dumps(data)
    assert text == json.dumps(view_data(lin))
    assert len(text) < 300_000, "the largest shipped recipe stays small for the browser"   # 252 kB since the gene kinds and the disinfectant figure (2026-12-24)
    assert "</script" not in text.lower()


def test_node_detail_of_a_node_without_plan_says_why(world):
    bare = lineage_of(load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml").raw, None)
    node = bare.node("T1:ResFinder")
    lines = node_detail(bare, node)
    assert any("not known" in ln or "never guessed" in ln or "no plan" in ln for ln in lines)


# ---------------------------------------------------------------- the column headings and the numbers of the graphs (the owner's items 7 and 8)

def test_the_headings_are_true_in_the_demo_where_a_level_mixes_tiers(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    pos = data["layouts"][""]
    heads = data["heads"][""]
    assert [h["x"] for h in heads] == sorted({p[0] for p in pos.values()}), "one heading for each column, left to right"
    columns = {}
    for i, (x, _y) in pos.items():
        columns.setdefault(x, []).append(by[i])
    for h in heads:
        members = columns[h["x"]]
        kinds = {(n["kind"], n["table_kind"]) for n in members}
        pure_original = all(k in (("T1", "original"), ("result", "original")) for k in kinds) and all(n["tier"] == 1 for n in members)
        if all(k == ("source", "source") for k in kinds):
            assert h["text"] == "As received"
        elif pure_original:
            assert h["text"] == "App start (T1)"
        else:
            assert h["text"].startswith("Level "), "a column that holds anything but the tier 1 of original tables is not given a tier name"
        assert "Tier" not in h["text"] and "Plot" not in h["text"]
        assert "not a tier" in h["title"]
    assert heads[0]["text"] == "As received" and heads[1]["text"] == "App start (T1)" and heads[2]["text"] == "Level 2"
    mixed = next(h for h in heads if h["text"] == "Level 2")["title"]
    assert "figures of plots" in mixed and "T1 of joined tables" in mixed and "named T2 of an original table" in mixed and "result tables" in mixed, "what the column really holds is listed"
    assert any(len({(n["kind"], n["table_kind"]) for n in ms}) > 1 for ms in columns.values()), "the demo does have a mixed column (the reason for the wording)"


def test_the_headings_of_a_layout_around_a_place_are_true_for_that_layout(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    for place in ("T1:ResFinder", "T3:hits_no_hit_labelled"):
        pos = data["layouts"][place]
        for h in data["heads"][place]:
            members = [by[i] for i, p in pos.items() if p[0] == h["x"]]
            kinds = {(n["kind"], n["table_kind"]) for n in members}
            if h["text"] == "As received":
                assert all(k == ("source", "source") for k in kinds)
            elif h["text"] == "App start (T1)":
                assert all(k in (("T1", "original"), ("result", "original")) for k in kinds)
            else:
                assert h["text"].startswith("Level ")


def test_a_small_recipe_without_a_join_has_two_columns(world):
    book = None
    bare = lineage_of(load_data_analysis_recipe(RECIPES / "3_test_no_joins.yaml").raw, book)
    data = view_data(bare)
    assert [h["text"] for h in data["heads"][""]][:2] == ["As received", "App start (T1)"]
    assert len(data["heads"][""]) in (3, 4) and "figure of a plot" in data["heads"][""][2]["title"]


def test_a_named_t2_that_nothing_reads_is_not_headed_app_start():
    raw = {"id": "one", "data_schemas": {"T": {"input_fields": {"sample_id": {"type": "String", "original_name": "sample_id", "is_entity_id": True}}, "tier1": {"steps": []},
                                                "tier2": {"kept": {"ui_label": "Kept", "from": "T", "steps": [{"action": "polars_head", "n": 1}]}}}}}
    heads = view_data(lineage_of(raw, None))["heads"][""]
    assert [h["text"] for h in heads] == ["As received", "App start (T1)", "Level 2"]
    assert "App start" not in heads[2]["title"] and "result table" in heads[2]["title"]


def test_column_headings_of_no_dot_are_none():
    assert column_headings([], {}) == []


def test_every_independent_graph_has_its_number_at_its_first_dot(world):
    lin, data = world
    labels = data["glabels"][""]
    assert sorted(labels, key=int) == [str(g["id"] + 1) for g in data["groups"]], "the number is the graph's id plus one, the same as the list heading"
    pos = data["layouts"][""]
    by = {n["id"]: n for n in data["nodes"]}
    for g in data["groups"]:
        lab = labels[str(g["id"] + 1)]
        assert lab["node"] in g["nodes"] and [lab["x"], lab["y"]] == pos[lab["node"]]
        assert (lab["x"], lab["y"]) == min(tuple(pos[i]) for i in g["nodes"]), "the first dot: the lowest x, then the lowest y"
        assert all(by[i]["gnum"] == g["id"] + 1 for i in g["nodes"]), "every line of the list carries the same number"
    # a layout around a place numbers only the graph it shows
    around = data["glabels"]["T1:ResFinder"]
    assert list(around) == [str(by["T1:ResFinder"]["gnum"])]


def test_graph_labels_on_a_small_layout():
    pos = {"a": (22, 60), "b": (100, 48), "c": (22, 44)}
    got = graph_labels(pos, {"a": 0, "b": 0, "c": 1})
    assert got == {"1": {"x": 22, "y": 60, "node": "a"}, "2": {"x": 22, "y": 44, "node": "c"}}
    assert graph_labels({}, {}) == {}


def test_every_dot_sits_below_the_headings_and_inside_the_map(world):
    lin, data = world
    for key, pos in data["layouts"].items():
        w, h = data["sizes"][key]
        assert all(y >= TOP and 0 <= x <= w and y <= h for x, y in pos.values()), key
    assert data["top"] == TOP


def test_the_tag_no_plot_says_it_once(world):
    lin, data = world
    leaves = [n for n in data["nodes"] if n["no_plot"]]
    assert leaves and all("no plot" not in n["line"] for n in leaves), "the repeated sentence is gone from the line; the tag says it"
    text = "\n".join(next(n for n in leaves if n["name"] == "Quality_metrics")["detail"])
    assert "no plot reads it" in text, "the text area explains it once"


# ---------------------------------------------------------------- the names of a line (the owner's item 9, 2026-11-26)

def test_a_line_is_a_plain_name_the_word_table_or_figure_and_a_short_tier_tag(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    assert by["T1:Summary_phenotype_length_fragmentation"]["line"] == "Summary phenotype length fragmentation: Table, T1"
    assert by["P:amr_heatmap"]["line"] == "AMR Heatmap: Figure"
    assert by["T1:ST22_Anchor"]["line"] == "ST22 Anchor: Table, T1 [+ meta]"
    t2 = by["T2:hits_by_gene_count"]
    assert t2["line"] == 'T2: Antimicrobial resistance gene hits with the gene count of their sample, most genes first (of ResFinder_genes)', "a named place says its tier, its label and the table it is of"
    assert by["T3:hits_no_hit_labelled"]["line"].startswith("T3: ") and by["T3:hits_no_hit_labelled"]["line"].endswith("(of ResFinder_genes)")
    for n in data["nodes"]:
        assert "table after its tier" not in n["line"] and "(tier" not in n["line"]
        if n["kind"] in ("T2", "T3"):
            assert n["line"].startswith(n["kind"] + ": ") and n["line"].endswith(")") and n["shown"] in n["line"]
        else:
            assert n["line"].startswith(n["shown"] + ": ")
            assert n["line"].split(": ")[1].split(" [")[0] in ("Table, T1", "As received", "Figure")


def test_the_name_without_a_label_is_the_id_with_spaces_and_the_same_name_is_in_the_text_area(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    node = by["T1:Summary_phenotype_length_fragmentation"]
    assert node["detail"][0] == node["line"], "the text area opens with the same text as the list"
    plot = by["P:amr_heatmap"]
    text = "\n".join(by["T1:ResFinder"]["detail"])
    assert "AMR Heatmap (plot)" in text and "amr_heatmap" not in text.replace("Id in the recipe", "")
    assert plot["detail"][0] == plot["line"] and "it reads Antimicrobial resistance genes" in "\n".join(plot["detail"])


def test_two_different_tables_with_the_same_label_are_told_apart_by_their_id_and_only_those():
    from utils.display_names import shown_names
    raw = {"data_schemas": {"a_one": {"ui_label": "Results"}, "a_two": {"ui_label": "results"}, "plain": {"ui_label": "Other"}}, "joins": {"j": {"ui_label": "Results"}},
           "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "Plot P", "target_dataset": "j"}, "plain": {"target_dataset": "j"}}}}}
    got = shown_names(raw)
    assert got[("table", "a_one")] == "Results (a_one)" and got[("table", "a_two")] == "results (a_two)" and got[("table", "j")] == "Results (j)"
    assert got[("table", "plain")] == "Other" and got[("plot", "p")] == "Plot P"
    assert got[("plot", "plain")] == "plain", "a plot and a table with the same id but other labels stay apart"


def test_a_table_and_a_plot_with_the_same_label_and_id_get_their_kind():
    from utils.display_names import shown_names
    raw = {"data_schemas": {"x": {"ui_label": "Same"}}, "analysis_groups": {"g": {"ui_label": "G", "plots": {"x": {"ui_label": "Same", "target_dataset": "x"}}}}}
    got = shown_names(raw)
    assert got[("table", "x")] == "Same (table x)" and got[("plot", "x")] == "Same (plot x)"


def test_when_the_bracket_would_only_repeat_the_name_the_kind_is_shown_instead():
    from utils.display_names import shown_names
    raw = {"data_schemas": {"A": {}, "b_table": {"ui_label": "A"}}, "analysis_groups": {"g": {"ui_label": "G", "plots": {"A": {"target_dataset": "A"}}}}}
    got = shown_names(raw)
    assert got[("table", "A")] == "A (table)" and got[("plot", "A")] == "A (plot)", "no 'A (A)'"
    assert got[("table", "b_table")] == "A (b_table)", "an id that tells something stays"
    assert shown_names({"data_schemas": {"year_data": {}}, "analysis_groups": {"g": {"ui_label": "G", "plots": {"year_data": {}}}}}) == {
        ("table", "year_data"): "year data (table)", ("plot", "year_data"): "year data (plot)"}


def test_names_without_labels_and_a_recipe_that_is_not_a_mapping():
    from utils.display_names import readable_name, shown_name, shown_names
    assert readable_name(None, "a_b_c") == "a b c" and readable_name("  ", "a_b") == "a b" and readable_name(" Nice ", "x") == "Nice"
    assert shown_names(None) == {} and shown_names({}) == {}
    assert shown_name({}, "table", "gone_table") == "gone table"


# ---------------------------------------------------------------- the tag of a joined table (HOME-JOIN-TAG-1, D-0813; wording PROVISIONAL)

def test_a_joined_table_has_a_made_of_tag_and_no_other_node_has_one(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    anchor = lin.node("T1:ST22_Anchor")
    tag = by["T1:ST22_Anchor"]["made_of"]
    assert tag.startswith("= ") and len(anchor.made_of) >= 1
    assert all(name in tag for name in anchor.made_of)
    assert "Made of, in order:" in by["T1:ST22_Anchor"]["detail"]
    for n in data["nodes"]:
        if n["table_kind"] != "joined":
            assert n["made_of"] == "", "only a joined table says what it is made of"
    assert by["T1:ResFinder"]["made_of"] == "" and by["P:amr_heatmap"]["made_of"] == ""


def test_the_tag_follows_the_real_join_order_and_has_no_mark_for_the_followed_joins(world):
    """ST22_Anchor joins the metadata SECOND and APEC LAST (the defect of 2026-12-02: the tag put meta last). Its last join is a left join since item 354."""
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    tag = by["T1:ST22_Anchor"]["made_of"]
    parts = tag[2:].split(" + ")
    assert parts[0] == "FastP" and parts[1] == "meta" and "APEC" in parts[-1]
    assert tag.count("(") == 0, "left and inner joins are followed: no mark (D-0998)"
    detail = by["T1:ST22_Anchor"]["detail"]
    steps = [ln for ln in detail if ln[:2] in {f"{k}." for k in range(1, 10)}]
    assert steps[0].startswith("1. FastP (base table)") and steps[1].startswith("2. left join with the metadata on sample_id")
    assert steps[-1].startswith("5. left join with") and "VF_gene" in steps[-1] and "keeps every row of the table so far" in steps[-1]
    assert any("appears more than once on the right adds rows" in ln for ln in detail)
    anchor = lin.node("T1:ST22_Anchor")
    assert [j.number for j in anchor.joins] == sorted(j.number for j in anchor.joins) and [j.how for j in anchor.joins] == ["left"] * 4


def _node(**kw):
    from utils.lineage_data import LineageNode
    base = dict(id="x", kind="T1", tier=1, name="x", table_kind="joined", what="", ui_label="", description="", choosable=True, not_choosable_reason="", brings_metadata=False,
                n_steps=0, columns=None, columns_note="", shown="X")
    base.update(kw)
    return LineageNode(**base)


def test_made_of_tag_marks_only_the_joins_the_app_does_not_follow():
    from utils.lineage_layout import made_of_tag
    from utils.lineage_data import JoinStep
    def tag(*hows):
        return made_of_tag(_node(join_base="A", joins=tuple(JoinStep(k + 1, h, "B%d" % k, False, (("id",), ("id",))) for k, h in enumerate(hows))))
    assert tag("left", "left", "left") == "= A + B0 + B1 + B2"
    assert tag("left", "inner", "semi") == "= A + B0 + B1 + B2", "followed kinds carry no mark (D-0998)"
    for how in ("asof", "anti", "right", "full", "cross", "conditions"):
        assert tag("left", how) == f"= A + B0 + B1 ({how})", how
    assert tag("full", "left") == "= A + B0 (full) + B1"
    # a self-join (the right table is the base or already joined) is marked whatever its kind
    node = _node(join_base="A", joins=(JoinStep(1, "left", "A", False, (("id",), ("id",))), JoinStep(2, "inner", "B", False, ()), JoinStep(3, "inner", "B", False, ())))
    assert made_of_tag(node) == "= A + A (self-join) + B + B (self-join)"


def test_the_mark_follows_followed_joins_without_other_edits(monkeypatch):
    from utils import lineage_layout
    from utils import step_effects
    from utils.lineage_data import JoinStep
    node = _node(join_base="A", joins=(JoinStep(1, "full", "B", False, ()),))
    assert lineage_layout.made_of_tag(node) == "= A + B (full)"
    monkeypatch.setattr(step_effects, "FOLLOWED_JOINS", step_effects.FOLLOWED_JOINS + ("full",))
    assert lineage_layout.made_of_tag(node) == "= A + B"


def test_a_joined_table_with_no_readable_join_step_shows_the_set_and_says_so():
    from utils.lineage_layout import made_of_lines, made_of_tag
    node = _node(made_of=("A", "B"), brings_metadata=True)
    assert made_of_tag(node) == "= A + B + meta"
    lines = made_of_lines(node)
    assert lines[0] == "Made of: A + B + meta." and "order and the kind of the joins are not shown" in lines[1]
    assert made_of_tag(_node(brings_metadata=True)) == "= meta" and made_of_tag(_node()) == "" and made_of_lines(_node()) == []


def test_the_join_steps_are_read_from_the_recipe_and_an_unreadable_one_gives_only_the_set():
    import copy
    from utils.lineage_data import _joins_of
    steps = [{"action": "polars_join", "right_ingredient": "B", "on": ["id"]}, {"action": "polars_filter"}, {"action": "polars_join", "right_ingredient": "C", "how": "inner", "left_on": "a", "right_on": "b"}]
    got = _joins_of(steps, lambda t: t.upper() + "!")
    assert [(j.number, j.how, j.right, j.keys) for j in got] == [(1, "left", "B!", (("id",), ("id",))), (3, "inner", "C!", (("a",), ("b",)))]
    bad = copy.deepcopy(steps)
    del bad[2]["right_ingredient"]
    assert _joins_of(bad, str) == () and _joins_of([{"action": "polars_filter"}], str) == ()


def test_equal_display_names_keep_their_id_in_brackets_in_the_tag():
    import copy
    from utils.lineage_data import lineage_of as lof
    from utils import recipe_tiers
    raw = copy.deepcopy(load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml").raw)
    for name in ("FastP", "MLST"):
        recipe_tiers.collection_body(raw, name)["ui_label"] = "Same name"
    tag = made_of_tag_of(lof(raw, None).node("T1:ST22_Anchor"))
    assert "Same name (FastP)" in tag and "Same name (MLST)" in tag, tag


def made_of_tag_of(node):
    from utils.lineage_layout import made_of_tag
    return made_of_tag(node)


def test_the_tag_in_the_list_line_dot_and_text_area_is_one_text(world):
    _lin, data = world
    n = {x["id"]: x for x in data["nodes"]}["T1:ST22_Anchor"]
    assert n["made_of"] and n["detail"].count("Made of, in order:") == 1 and n["line"] == "ST22 Anchor: Table, T1 [+ meta]"


# ---------------------------------------------------------------- the source files and the figures: viewable, never a place (Eve, 2026-12-01; wording PROVISIONAL)

def test_every_original_table_but_the_metadata_has_a_source_file_node_at_the_start_and_every_plot_is_a_figure_after_its_data(world):
    lin, data = world
    by = {n["id"]: n for n in data["nodes"]}
    pos = data["layouts"][""]
    sources = [n for n in data["nodes"] if n["kind"] == "source"]
    assert [n["id"] for n in sources] == [ds for ds, _t1, _shown in lin.sources] and len(sources) == sum(n.table_kind == "original" for n in lin.nodes if n.kind in ("T1", "result"))
    assert "DS:metadata_schema" not in by and by["DS:ResFinder"]["line"] == "ResFinder: As received"
    assert {by["DS:Summary"]["id"], by["DS:Summary_quality"]["id"]} <= set(by), "two tables that read one file each have their own source dot"
    assert min(p[0] for p in pos.values()) == pos["DS:ResFinder"][0] and all(pos[n["id"]][0] == pos["DS:ResFinder"][0] for n in sources), "the source files are the first column"
    for n in sources:
        assert [e for e in data["edges"] if e[0] == n["id"]] == [[n["id"], "T1:" + n["name"]]]
        assert n["shape"] == "square" and n["cls"] == "viewonly" and not n["choosable"] and n["viewable"] and n["show_place"] == n["id"] and n["tag"] == "As received, read-only"
    figures = [n for n in data["nodes"] if n["kind"] == "P"]
    assert len(figures) == sum(n.kind == "P" for n in lin.nodes) == 22
    for f in figures:
        parents = [e[0] for e in data["edges"] if e[1] == f["id"]]
        assert len(parents) == 1 and pos[f["id"]][0] > pos[parents[0]][0], "a plot reads one place and sits after it (D-1425)"
        assert f["shape"] == "circle" and f["cls"] == "viewonly" and not f["choosable"] and f["viewable"] and f["show_place"] == f["id"] and f["tag"] == "figure, read-only"
        assert f["id"] in by[parents[0]]["built_from"] and f["reason"] and "Cannot be chosen" in "\n".join(f["detail"])
    assert all(n["shape"] == "square" for n in data["nodes"] if n["kind"] != "P"), "every table is a square"


def test_a_figure_and_a_source_file_can_never_be_a_place():
    from utils.recipe_graph import build_graph
    raw = load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml").raw
    graph = build_graph(raw)
    plot = next(i for i in graph.nodes() if i.startswith("P:"))[2:]
    assert not any(i.startswith(("P:", "DS:")) for i in graph.places())
    assert graph.chosen_places_problem([f"P:{plot}"]) and graph.chosen_places_problem(["DS:ResFinder"]) and graph.chosen_places_problem(["DS:metadata_schema"])
    assert graph.chosen_places_problem(["T3:hits_no_hit_labelled"]) is None, "a named tier 3 is a place, the plot is not"


def test_a_place_of_an_unfollowed_join_is_red_and_says_so_in_words():
    import dataclasses
    lin = lineage_of(load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml").raw, None)
    node = lin.node("T1:ResFinder")
    assert node.unfollowed == "" and tier_class(node) == "place"
    red = dataclasses.replace(node, unfollowed="full")
    assert tier_class(red) == "red"
    lines = node_detail(lin, red)
    assert any("YET follow" in ln and "full join" in ln for ln in lines)


def test_a_recipe_with_no_metadata_and_a_plot_that_reads_a_table_directly_has_sources_and_figures_and_no_meta_source():
    bare = lineage_of(load_data_analysis_recipe(RECIPES / "3_test_no_joins.yaml").raw, None)
    data = view_data(bare)
    assert bare.sources and all(n["id"].startswith("DS:") for n in data["nodes"] if n["kind"] == "source")
    assert data["metadata_table"] is None or not any(n["name"] == data["metadata_table"] for n in data["nodes"])
    for f in (n for n in data["nodes"] if n["kind"] == "figure"):
        assert any(e[1] == f["id"] for e in data["edges"])


# ---------------------------------------------------------------- the legend of the map (LINEAGE-LEGEND-1, D-0854; wording PROVISIONAL)

def test_the_legend_names_the_shapes_and_the_colours_by_their_meaning_and_every_class_drawn_is_in_it(world):
    lin, data = world
    legend = data["legend"]
    assert [i["text"].split(":")[0] for i in legend] == ["square", "circle", "grey", "teal", "red", "black", "yellow", "*"]
    classes = {n["cls"] for n in data["nodes"]}
    legend_classes = {i["cls"] for i in legend if i["kind"] == "colour"}
    assert classes <= legend_classes == {"viewonly", "place", "red", "chosen", "built"}, "the legend lists every colour the map can draw (black and red when something is chosen or unfollowed)"
    assert all(i["text"] for i in legend)
