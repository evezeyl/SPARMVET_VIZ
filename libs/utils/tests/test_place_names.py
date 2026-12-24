"""The one name of a place in text a person reads (`utils.place_names`, D-1704, D-1766): "T1: <table>", "T2: <ui_label>", "T3: <ui_label>".

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_place_names.py -q
MUTATION N1: `_label_taken` returns False -> two places with one label get one name. MUTATION N2: `place_name` returns the node id for a T2 -> the label test fails.
"""
from utils.place_names import place_name, place_namer
from utils.recipe_graph import build_graph

_HEAD = {"action": "polars_head", "n": 5}

RAW = {
    "data_schemas": {
        "Prøver": {"ui_label": "Prøver fra Ås", "tier1": {"steps": []}, "tier2": {"one": {"ui_label": "Én per prøve", "from": "Prøver", "steps": [_HEAD]},
                                                                                   "bare": {"from": "Prøver", "steps": [_HEAD]}},
                   "tier3": {"same_a": {"ui_label": "Top", "from": "one", "steps": [_HEAD]}, "same_b": {"ui_label": "TOP", "from": "one", "steps": [_HEAD]},
                             "audit_for_p": {"ui_label": "steps for this plot", "from": "same_a", "steps": [_HEAD]}}},
        "a": {"ui_label": "Same", "tier1": {"steps": []}},
        "b": {"ui_label": "Same", "tier1": {"steps": []}},
    },
    "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"from": "same_a"}}}},
}


def test_a_place_is_named_by_its_tier_and_its_label_nordic_letters_included():
    assert place_name(RAW, "T1:Prøver") == "T1: Prøver fra Ås"
    assert place_name(RAW, "T2:one") == "T2: Én per prøve (of Prøver)"


def test_a_place_with_no_label_is_named_by_its_id():
    assert place_name(RAW, "T2:bare") == "T2: bare (of Prøver)"


def test_two_places_of_one_tier_with_one_label_say_their_ids_capitals_do_not_tell_them_apart():
    assert place_name(RAW, "T3:same_a") == "T3: Top (same_a) (of Prøver)"
    assert place_name(RAW, "T3:same_b") == "T3: TOP (same_b) (of Prøver)"


def test_two_tables_with_one_label_are_told_apart():
    assert place_name(RAW, "T1:a") == "T1: Same (a)" and place_name(RAW, "T1:b") == "T1: Same (b)"


def test_the_place_steps_for_this_plot_says_the_plot():
    assert place_name(RAW, "PS:audit_for_p") == "T3: steps for this plot (p) (of Prøver)"


def test_what_is_not_a_place_of_the_recipe_keeps_its_id_and_is_never_another_place():
    for node_id in ("P:p", "DS:Prøver", "T1:nope", "T2:nope", "T3:one", "PS:nope", "garbage"):
        assert place_name(RAW, node_id) == node_id, node_id
    assert place_name(RAW, "") == ""
    assert place_name(None, "T2:one") == "T2:one"


def test_a_graph_holds_the_places_the_recipe_dictionary_does_not():
    graph = build_graph(RAW)
    assert place_name(None, "T2:one", graph) == "T2: Én per prøve (of Prøver)"
    assert place_namer(RAW, graph)("T2:one") == "T2: Én per prøve (of Prøver)"


def test_a_screen_text_inside_its_table_leaves_the_table_out():
    assert place_name(RAW, "T2:one", table=False) == "T2: Én per prøve"


def test_one_label_on_two_tables_is_told_apart_by_the_table_not_by_the_id():
    raw = {"data_schemas": {n: {"tier1": {"steps": []}, "tier2": {f"{n}_2": {"ui_label": "Per sample", "from": n, "steps": [_HEAD]}}} for n in ("x", "y")}}
    assert place_name(raw, "T2:x_2") == "T2: Per sample (of x)" and place_name(raw, "T2:y_2") == "T2: Per sample (of y)"
