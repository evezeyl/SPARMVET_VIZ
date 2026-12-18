"""The one reading of a collection's tier-2 list (RECIPE-DATASET-TIER2-1, issue #77, DEC16).

Every table has T1, T2 and T3. A collection is a join or a schema that a plot reads directly; its tier-2 list is its
T2. Before issue #77 the tier-2 list of a schema plotted directly was ignored by the engine (only joins were read).
The readers of the form before `from:` (`tier2_steps`, `tier3_steps`, `plot_targets`; DEPRECATED, removal FROM-KEYWORD-FORMAT S2, S5,
S6) are tested on that form until they go; the readers of named places and `from:` are tested at the end of this file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_tiers.py -q
"""
from utils.recipe_tiers import (OLD_AUDIT_LIST, OLD_AUDIT_REASON, TWO_LIST_REMOVED, audit_before_own, audit_step_places, audit_steps_of, author_steps,
                               collection_bodies, collection_bodies_in_order, is_audit_step, is_old_tier_form, join_from, joins_reading, named_place_index, named_places,
                               old_form_places, place_parts, place_steps, plot_from, tables_hidden_from_joins, plot_targets, step_list, tier2_parts, tier2_steps, tier3_parts,
                               tier3_steps, without_audit_steps, without_data_engines, without_named_places)

STEP_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
STEP_B = {"action": "polars_sort", "by": ["group"], "descending": [False], "maintain_order": True}


def _recipe(*, t_tier2=None, j_tier2=None, targets=("T",), extra=None):
    raw = {
        "data_schemas": {
            "T": {"tier1": {"steps": []}, **({"tier2": {"steps": t_tier2}} if t_tier2 is not None else {})},
            "U": {"tier1": {"steps": []}},
        },
        "joins": {"J": {"ingredients": [{"dataset_id": "T"}, {"dataset_id": "U"}],
                        "tier1": {"steps": []}, **({"tier2": {"steps": j_tier2}} if j_tier2 is not None else {})}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {
            f"p_{t}": {"target_dataset": t} for t in targets}}},
    }
    raw.update(extra or {})
    return raw


# -- tier2_steps: the T2 list of one collection ------------------------------------------------

def test_a_schema_plotted_directly_has_its_own_tier2():
    assert tier2_steps(_recipe(t_tier2=[STEP_A]), "T") == [STEP_A]


def test_a_join_has_its_steps_tier2():
    assert tier2_steps(_recipe(j_tier2=[STEP_B]), "J") == [STEP_B]


def test_the_join_does_not_inherit_the_tier2_of_its_ingredient():
    """A join reads the T1 of its ingredients; the ingredient's own tier 2 belongs to its own T2 only."""
    assert tier2_steps(_recipe(t_tier2=[STEP_A]), "J") == []


def test_empty_or_absent_tier2_means_t2_equals_t1():
    assert tier2_steps(_recipe(t_tier2=[]), "T") == []
    assert tier2_steps(_recipe(), "T") == []
    assert tier2_steps(_recipe(), "J") == []


def test_an_unknown_collection_has_no_tier2():
    assert tier2_steps(_recipe(t_tier2=[STEP_A]), "nope") == []
    assert tier2_steps({}, "T") == []


def test_metadata_and_additional_schemas_are_collections_too():
    raw = {"metadata_schema": {"tier1": {"steps": []}, "tier2": {"steps": [STEP_A]}},
           "additional_datasets_schemas": {"X": {"tier1": {"steps": []}, "tier2": {"steps": [STEP_B]}}}}
    assert tier2_steps(raw, "metadata_schema") == [STEP_A]
    assert tier2_steps(raw, "X") == [STEP_B]


def test_the_list_returned_is_a_new_list():
    raw = _recipe(t_tier2=[STEP_A])
    tier2_steps(raw, "T").append("x")
    assert tier2_steps(raw, "T") == [STEP_A]


def test_step_list_reads_the_steps_of_one_tier_of_a_table_or_a_join():
    assert step_list({"tier1": {"steps": [STEP_A]}, "tier2": {"steps": [STEP_B]}}, "tier2") == [STEP_B]
    assert step_list({"tier1": {"steps": [STEP_A]}}, "tier2") == []
    assert step_list({"tier2": {"data_engine": "python-polars"}}, "tier2") == []  # no steps key: nothing to run
    assert step_list(None, "tier1") == []
    assert step_list({"tier1": [STEP_A]}, "tier1") == []  # a tier written as a list is the old shape (refused by the checker, S06/J07)
    assert step_list([STEP_A], "tier1") == []


# -- which tier-2 lists are run nowhere ---------------------------------------------------------

def test_plot_targets_lists_what_the_plots_read():
    assert plot_targets(_recipe(targets=("T", "J"))) == {"T", "J"}
    assert plot_targets({}) == set()


# -- without_named_places: what Tier 1 depends on ---------------------------------------------------

def _with_places(t2_steps=(), t3_steps=(), label="One"):
    raw = _recipe()
    body = raw["data_schemas"]["T"]
    body["tier2"] = {"t2a": {"ui_label": label, "why": label, "steps": list(t2_steps)}}
    body["tier3"] = {"t3a": {"ui_label": label, "from": "t2a", "steps": list(t3_steps)}}
    raw["joins"]["J"]["tier2"] = {"j2": {"ui_label": label, "steps": list(t2_steps)}}
    return raw


def test_without_named_places_removes_every_tier2_and_tier3_of_every_collection_and_nothing_else():
    raw = _with_places([STEP_A], [STEP_B])
    stripped = without_named_places(raw)
    for body in (stripped["data_schemas"]["T"], stripped["joins"]["J"]):
        assert "tier2" not in body and "tier3" not in body
    assert stripped["data_schemas"]["T"]["tier1"] == {"steps": []}
    assert stripped["analysis_groups"] == raw["analysis_groups"]
    # the recipe itself is not changed
    assert raw["data_schemas"]["T"]["tier2"]["t2a"]["steps"] == [STEP_A]
    assert raw["data_schemas"]["T"]["tier3"]["t3a"]["steps"] == [STEP_B]
    assert raw["joins"]["J"]["tier2"]["j2"]["steps"] == [STEP_A]


def test_without_named_places_gives_the_same_material_whatever_the_places_hold():
    """Steps, label and why of a place are not Tier 1 material (D-1473: a change of a place moves no table key)."""
    assert (without_named_places(_with_places([STEP_A], [STEP_B], "One")) == without_named_places(_with_places([STEP_B], [], "Two"))
            == without_named_places(_recipe()))


# --- the written data engines leave the Tier 1 material; the effective engine is a key argument (D-0240) ---------------------

def _engines_recipe():
    return {
        "data_engine": "python-polars",
        "plot_engine": "python-plotnine",
        "data_schemas": {"A": {"tier1": {"data_engine": "python-polars", "steps": [1]}, "tier2": {"data_engine": "x", "steps": [2]}}},
        "metadata_schema": {"tier1": {"data_engine": "python-polars", "steps": []}},
        "joins": {"J": {"tier1": {"data_engine": "python-polars", "steps": [3]}, "tier2": {"steps": [4]}}},
    }


def test_without_data_engines_drops_the_recipes_engine_and_the_engine_of_every_tier1_and_nothing_else():
    material = without_data_engines(_engines_recipe())
    assert "data_engine" not in material
    assert material["plot_engine"] == "python-plotnine"           # the plot engine is not this function's business
    assert material["data_schemas"]["A"]["tier1"] == {"steps": [1]}
    assert material["metadata_schema"]["tier1"] == {"steps": []}
    assert material["joins"]["J"]["tier1"] == {"steps": [3]}
    assert material["data_schemas"]["A"]["tier2"] == {"data_engine": "x", "steps": [2]}   # a tier 2 leaves with `without_tier2`


def test_without_data_engines_does_not_change_the_recipe_it_is_given():
    raw = _engines_recipe()
    without_data_engines(raw)
    assert raw == _engines_recipe()


def test_without_data_engines_leaves_a_tier_that_is_not_a_mapping_or_names_no_engine_as_it_is():
    raw = {"data_schemas": {"A": {"tier1": [1, 2]}, "B": {}, "C": {"tier1": {"steps": []}}}, "joins": {"J": "not a mapping"}}
    assert without_data_engines(raw) == raw


def test_collection_bodies_lists_every_table_and_join_and_a_join_wins_a_shared_id():
    raw = {"data_schemas": {"A": {"k": 1}, "S": {"k": "schema"}}, "additional_datasets_schemas": {"B": {"k": 2}},
           "metadata_schema": {"k": 3}, "joins": {"J": {"k": 4}, "S": {"k": "join"}}}
    found = collection_bodies(raw)
    assert set(found) == {"A", "S", "B", "metadata_schema", "J"}
    assert found["S"] == {"k": "join"}        # the order `collection_body` resolves an id in
    assert collection_bodies({}) == {}


# -- an audit step is a plain step of the tier with an audit id (D-1280): one list, told apart by the id ----------------------------------------------

AUDIT_1 = {"action": "modif_filter", "column": "v", "op": "gt", "value": 1, "na": "keep", "id": "audit_1a2b3c4d_1", "comment": "r"}
AUDIT_2 = {"action": "polars_drop", "columns": ["w"], "id": "audit_1a2b3c4d_2", "comment": "r"}


def _audit_recipe():
    raw = _recipe(t_tier2=[STEP_A], j_tier2=[STEP_B])
    raw["data_schemas"]["T"]["tier1"] = {"steps": [STEP_B, AUDIT_1]}
    raw["data_schemas"]["T"]["tier2"]["steps"].append(AUDIT_2)
    raw["analysis_groups"]["g"]["plots"]["p_T"]["tier3"] = {"steps": [STEP_A, AUDIT_1, AUDIT_2]}
    return raw


def test_a_step_is_an_audit_step_only_by_its_audit_id():
    assert is_audit_step(AUDIT_1) and not is_audit_step(STEP_A)
    for not_audit in ({**STEP_A, "id": "audit_1a2b3c4d"}, {**STEP_A, "id": "audit_1A2B3C4D_1"}, {**STEP_A, "id": "x_1a2b3c4d_1"}, {**STEP_A, "id": 5}, "audit_1a2b3c4d_1", None):
        assert not is_audit_step(not_audit), not_audit


def test_the_step_list_of_a_tier_is_every_step_as_written_and_each_kind_can_be_read_apart():
    body = _audit_recipe()["data_schemas"]["T"]
    assert step_list(body, "tier1") == [STEP_B, AUDIT_1]
    assert author_steps(body, "tier1") == [STEP_B] and audit_steps_of(body, "tier1") == [AUDIT_1]
    assert step_list(body, "tier2") == [STEP_A, AUDIT_2]
    assert step_list({"tier1": {"steps": [STEP_B]}}, "tier1") == [STEP_B] and audit_steps_of({"tier1": {"steps": [STEP_B]}}, "tier1") == []
    assert step_list(None, "tier1") == [] and step_list({}, "tier2") == [] and audit_steps_of("x", "tier1") == [] and author_steps(None, "tier1") == []


def test_audit_before_own_finds_the_audit_steps_that_stand_before_an_own_step():
    """D-1294: audit steps only, own steps only, audit after own: none; an audit step before or between own steps: found, in list order."""
    assert audit_before_own({"tier1": {"steps": [AUDIT_1, AUDIT_2]}}, "tier1") == []
    assert audit_before_own({"tier1": {"steps": [STEP_A, STEP_B]}}, "tier1") == []
    assert audit_before_own({"tier1": {"steps": [STEP_A, STEP_B, AUDIT_1, AUDIT_2]}}, "tier1") == []
    assert audit_before_own({"tier1": {"steps": [STEP_A, AUDIT_1, STEP_B, AUDIT_2]}}, "tier1") == [AUDIT_1]
    assert audit_before_own({"tier1": {"steps": [AUDIT_1, AUDIT_2, STEP_A]}}, "tier1") == [AUDIT_1, AUDIT_2]
    assert audit_before_own({"tier1": {"steps": [STEP_A]}}, "tier1") == [] and audit_before_own(None, "tier1") == []


def test_the_readers_of_a_collection_and_of_a_plot_run_the_steps_as_written():
    raw = _audit_recipe()
    assert tier2_steps(raw, "T") == [STEP_A, AUDIT_2] and tier2_parts(raw, "T") == ([STEP_A], [AUDIT_2])
    assert tier3_steps(raw, "p_T") == [STEP_A, AUDIT_1, AUDIT_2] and tier3_parts(raw, "p_T") == ([STEP_A], [AUDIT_1, AUDIT_2])
    assert tier2_parts(raw, "J") == ([STEP_B], []) and tier3_parts(raw, "nothing") == ([], [])


def test_a_tier_that_holds_only_audit_steps_is_a_tier_with_steps_to_run():
    raw = _recipe()
    raw["data_schemas"]["T"]["tier2"] = {"steps": [AUDIT_1]}
    assert tier2_steps(raw, "T") == [AUDIT_1] and tier2_parts(raw, "T") == ([], [AUDIT_1])


def _named_audit_recipe():
    """The `from:` form (FROM-KEYWORD-FORMAT): audit steps in a tier 1, a named T2 and a named T3."""
    raw = _recipe()
    raw["data_schemas"]["T"]["tier1"] = {"steps": [STEP_B, AUDIT_1]}
    raw["data_schemas"]["T"]["tier2"] = {"t_two": {"ui_label": "T2", "steps": [STEP_A, AUDIT_2]}}
    raw["data_schemas"]["T"]["tier3"] = {"t_three": {"ui_label": "T3", "from": "t_two", "steps": [STEP_A, AUDIT_1, AUDIT_2]}}
    return raw


def test_the_places_of_the_audit_steps_and_the_recipe_without_them():
    raw = _named_audit_recipe()
    assert audit_step_places(raw) == ["data_schemas.T.tier1", "data_schemas.T.tier2.t_two", "data_schemas.T.tier3.t_three"]
    assert audit_step_places(_recipe()) == [] and audit_step_places("x") == []
    stripped = without_audit_steps(raw)
    assert audit_step_places(stripped) == [] and step_list(stripped["data_schemas"]["T"], "tier1") == [STEP_B]
    assert stripped["data_schemas"]["T"]["tier2"]["t_two"]["steps"] == [STEP_A] and stripped["data_schemas"]["T"]["tier3"]["t_three"]["steps"] == [STEP_A]
    assert raw["data_schemas"]["T"]["tier1"]["steps"] == [STEP_B, AUDIT_1], "the recipe given is not changed"
    assert without_audit_steps(_recipe()) == _recipe(), "a recipe the audit has not touched is as it was"


def test_the_guard_still_finds_an_audit_step_in_a_form_before_named_places():
    """Found, never read: an old single-tier `tier2` (F02) and a plot's `tier3` (F06) are refused by the check, but an audit step there is still listed."""
    assert audit_step_places(_audit_recipe()) == ["data_schemas.T.tier1", "data_schemas.T.tier2", "plot p_T.tier3"]


def test_the_recipe_without_tier_2_loses_the_audit_steps_of_tier_2_with_it_and_keeps_those_of_tier_1():
    material = without_named_places(_audit_recipe())
    assert step_list(material["data_schemas"]["T"], "tier1") == [STEP_B, AUDIT_1] and "tier2" not in material["data_schemas"]["T"]


def test_the_places_of_audit_steps_include_a_tier_where_no_tier_reads_them():
    raw = _recipe()
    raw["data_schemas"]["T"]["tier3"] = {"steps": [AUDIT_1]}
    raw["analysis_groups"]["g"]["plots"]["p_T"]["tier1"] = {"steps": [AUDIT_2]}
    assert audit_step_places(raw) == ["data_schemas.T.tier3", "plot p_T.tier1"]


# -- the removed two-list form (D-1280) is found, never read --------------------------------------------------------

def test_the_keys_of_the_removed_form_are_named_once_and_the_refusal_sentence_names_the_new_form():
    assert (OLD_AUDIT_LIST, OLD_AUDIT_REASON) == ("audit_steps", "audit_comment")
    for word in ("audit_steps", "audit_comment", "D-1280", "steps", "id: audit_<8 hex>_<k>", "comment"):
        assert word in TWO_LIST_REMOVED, word


def test_old_form_places_finds_the_old_key_wherever_it_is_written_even_empty_and_the_old_key_is_not_read_as_steps():
    raw = _recipe()
    raw["data_schemas"]["T"]["tier1"] = {"steps": [STEP_B], OLD_AUDIT_LIST: [AUDIT_1]}
    raw["joins"]["J"]["tier2"] = {"steps": [], OLD_AUDIT_LIST: []}
    raw["analysis_groups"]["g"]["plots"]["p_T"]["tier1"] = {"steps": [], OLD_AUDIT_LIST: []}
    assert old_form_places(raw) == ["data_schemas.T.tier1", "joins.J.tier2", "plot p_T.tier1"]
    assert old_form_places(_audit_recipe()) == [] and old_form_places("x") == []
    assert step_list(raw["data_schemas"]["T"], "tier1") == [STEP_B], "the old list is not run and not listed as audit steps"
    assert audit_step_places(raw) == []


# -- the readers of the `from:` form (FROM-KEYWORD-FORMAT slice S1; D-1452, D-1454, D-1455, D-1425) ---------------------------------------------

def _from_recipe():
    return {
        "data_schemas": {"T": {"tier1": {"steps": []}, "tier2": {"t_two": {"ui_label": "T2", "steps": [STEP_A, AUDIT_1]}, "t_empty": {"ui_label": "E", "steps": []}}},
                         "U": {"tier1": {"steps": []}}},
        "metadata_schema": {"tier1": {"steps": []}},
        "joins": {"J": {"from": ["T", "U"], "tier1": {"steps": []},
                        "tier2": {"j_two": {"ui_label": "J2", "steps": [STEP_B]}},
                        "tier3": {"j_three": {"ui_label": "J3", "from": "j_two", "steps": [STEP_A]}}}},
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "j_three"}}}},
    }


def test_is_old_tier_form_tells_the_single_tier_form_from_named_places():
    assert is_old_tier_form({"steps": []}) and is_old_tier_form({"data_engine": "python-polars", "steps": [STEP_A]}) and is_old_tier_form([STEP_A])
    assert not is_old_tier_form({"a": {"ui_label": "A", "steps": []}}) and not is_old_tier_form(None)
    assert not is_old_tier_form({"steps": {"ui_label": "a place named steps", "steps": []}})   # a reserved name, refused by F09, not the old form


def test_named_places_reads_only_the_named_form_in_the_order_written():
    raw = _from_recipe()
    assert list(named_places(raw["data_schemas"]["T"], "tier2")) == ["t_two", "t_empty"]
    assert named_places({"tier2": {"steps": [STEP_A]}}, "tier2") == {}                      # the old form gives nothing
    assert named_places({"tier2": {"steps": {"ui_label": "x", "steps": []}, "ok": {"steps": []}}}, "tier2") == {"ok": {"steps": []}}   # reserved name skipped
    assert named_places({"tier2": {"bad": "not a mapping"}}, "tier2") == {} and named_places(None, "tier2") == {}


def test_join_from_and_plot_from_read_the_written_order_and_value():
    raw = _from_recipe()
    assert join_from(raw["joins"]["J"]) == ["T", "U"]
    assert join_from({"from": ["T", 3, "U"]}) == ["T", "U"] and join_from({"from": "T"}) == [] and join_from({}) == []
    assert plot_from(raw["analysis_groups"]["g"]["plots"]["p"]) == "j_three" and plot_from({}) is None and plot_from({"from": 5}) == 5


def test_named_place_index_and_the_steps_of_a_place():
    raw = _from_recipe()
    index = named_place_index(raw)
    assert list(index) == ["t_two", "t_empty", "j_two", "j_three"]
    assert index["j_three"][:2] == ("tier3", "J") and index["t_two"][:2] == ("tier2", "T")
    assert place_steps(raw, "t_two") == [STEP_A, AUDIT_1] and place_parts(raw, "t_two") == ([STEP_A], [AUDIT_1])
    assert place_steps(raw, "nothing") == [] and place_parts(raw, "nothing") == ([], [])
    place_steps(raw, "t_two").append("x")
    assert place_steps(raw, "t_two") == [STEP_A, AUDIT_1], "a copy is returned"


def test_collection_bodies_in_order_lists_tables_then_the_metadata_then_joins():
    assert list(collection_bodies_in_order(_from_recipe())) == ["T", "U", "metadata_schema", "J"]
    assert collection_bodies_in_order("x") == {}


def test_joins_reading_and_tables_hidden_from_joins_read_from():
    raw = _from_recipe()
    assert joins_reading(raw, "T") == ["J"] and joins_reading(raw, "metadata_schema") == []
    assert tables_hidden_from_joins(raw) == ["T"]                          # T has a named T2 with steps and J reads T
    raw["data_schemas"]["T"]["tier2"] = {"t_empty": {"ui_label": "E", "steps": []}}
    assert tables_hidden_from_joins(raw) == []                             # a named T2 without steps hides nothing
