"""The audit copy of a recipe in memory, in the ONE form of D-1280 and the `from:` form (S6 of the `from:` change): `utils.audit_copy`.

The form: an audit step is a plain step at the end of the `steps` of its PLACE (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`), the operation plus `id: audit_<8 hex>_<k>` and `comment: "<reason>"`; the
recipe's own steps are never touched and are told apart from the audit steps by the id alone. A step always lives at a place, never on a plot (D-1456). What is proved, on a small recipe (tables A, B, C, D,
a join AB, a named T2 and a named T3 of AB, and plots that read each kind of place):
- `start_audit` is a deep copy and the original is never changed, by any function;
- `add_step` writes ONE audit step after the recipe's own steps of its place, gives the id itself, and refuses, changing nothing (the counter too): a place that does not exist (a plot is not a place),
  an action that an audit may not use, an id, a comment or a key of the removed form already written in the step, a reason that is empty or not text;
- `add_step_for_plot` (D-1469): the plot is the only reader of its place -> the step goes into that place; other nodes read it -> the audit makes the empty place (a named T2 when the plot read a table, a
  named T3 when it read a named T2), with a unique id and a `ui_label`, and repoints the plot's `from:`; a plot that reads a shared named T3 gets `NoPlaceLeft` and nothing changes (the node of answer 263
  waits for the choice N4);
- `remove_step` takes ANY audit step out, refuses an original step, and takes a made place away with its last step, the plot's `from:` going back;
- the INVARIANT: the copy minus its audit steps, minus the places it made, with the `from:` restored, equals the original; it fails when a made place keeps an own step, when a `from:` is not restored, when a
  made place is left empty.

Mutation index (each seen failing, see the report): C1 `without_audit_steps` leaves an audit step; C2 `remove_step` removes any step, an original one included; C3 the counter goes down on a remove;
C4 `add_step` writes no reason; C5 `restored` does not set the plot's `from:` back; C6 `_unmake_empty_places` leaves the made place; C7 `plot_only_place` makes a place when the plot is the only reader.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_audit_copy.py -q
"""
import copy

import pytest

from utils import recipe_check, recipe_tiers
from utils.audit_copy import (
    AuditCopy, AuditCopyError, add_step, add_step_for_plot, all_audit_steps, audit_operation, base_of, integrity_errors, is_audit_id, parse_place,
    remove_step, restored, start_audit, with_audit_steps, without_empty_made_places, _holders)
from utils.recipe_check import check_recipe
from utils.recipe_tiers import OLD_AUDIT_LIST, OLD_AUDIT_REASON, audit_steps_of, author_steps, step_list, without_audit_steps

ACTIONS = {
    "modif_filter": {      # the parameters and rules of the real registration: app/tests/test_audit_copy_stand_in.py compares them
        "params": {
            "column": {"widget": "string", "required": True},
            "op": {"widget": "enum", "options": ["eq", "ne", "gt", "ge", "lt", "le", "in", "not_in", "between"], "required": True},
            "value": {"widget": "any", "required": True},
            "na": {"widget": "enum", "options": ["keep", "remove"], "required": True},
            "closed": {"widget": "enum", "options": ["both", "left", "right", "none"], "required": False},
        },
        "rules": [
            {"when": {"op": ["in", "not_in"]}, "shape": {"value": "list"}, "forbid": ["closed"]},
            {"when": {"op": "between"}, "shape": {"value": "pair"}},
            {"when": {"op": ["eq", "ne", "gt", "ge", "lt", "le"]}, "shape": {"value": "scalar"}, "forbid": ["closed"]},
        ],
    },
    "polars_drop": {
        "params": {"columns": {"widget": "column_selector", "multi": True, "required": True}},
    },
    "polars_join": {
        "params": {
            "right_ingredient": {"widget": "string", "required": True},
            "how": {"widget": "enum", "options": ["left", "inner"], "required": True},
            "on": {"widget": "string", "required": False},
        },
    },
}
CATALOGS = {
    "actions": ACTIONS,
    "components": {"plotnine_geom_col", "plotnine_geom_point", "modif_theme_bw"},
    "component_arguments": {"plotnine_geom_col": {"fill", "color"}, "plotnine_geom_point": None, "modif_theme_bw": None},
    "themes": {"theme_bw", "theme_light"},
    "old_action_names": {},
}

FILTER_V = {"action": "modif_filter", "column": "v", "op": "gt", "value": 1, "na": "remove"}
FILTER_W = {"action": "modif_filter", "column": "w", "op": "gt", "value": 2, "na": "remove"}
DROP_V = {"action": "polars_drop", "columns": ["v"]}
DROP_W = {"action": "polars_drop", "columns": ["w"]}      # no plot draws w; v is drawn, and a drop of a drawn column is refused (D-0782 b)
AUD = "1a2b3c4d"   # the audit id (8 hex) the tests give to start_audit
ID1, ID2, ID3, ID4 = f"audit_{AUD}_1", f"audit_{AUD}_2", f"audit_{AUD}_3", f"audit_{AUD}_4"
WHY = "the reason"


def table(name: str, **extra) -> dict:
    return {"ui_label": name, "description": "One row per sample.", "source": {"type": "local_tsv"},
            "null_values": [], "strip": True, "completion": {"marker": f"{name}_not_in_original_data", "meaning": "no result for this entity"},
            "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Float64"}, "w": {"type": "Int64"}},
            "tier1": {"steps": []}, **extra}


def plot(source: str, label: str = "P") -> dict:
    return {"ui_label": label, "description": "Drawn.", "from": source, "mapping": {"x": "id", "y": "v"}, "layers": [{"name": "plotnine_geom_col"}]}


def original() -> dict:
    """A and B joined into AB (a named T2 `ab_t2` and a named T3 `ab_t3` of it), a table C and a table D with a named T2 `d_t2`. Plots: p and p2 read the shared named T3; s reads the named T2
    that the named T3 also reads; q reads the table A that the join also reads; u reads C alone; w reads the named T2 of D alone; z reads the table D (the named T2 reads it too)."""
    raw = {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "What it answers", "contact": "me"},
        "data_schemas": {"A": table("A", tier1={"steps": [{"action": "polars_drop", "columns": ["nothing_here"]}]}), "B": table("B"), "C": table("C"),
                         "D": table("D", tier2={"d_t2": {"ui_label": "D filtered", "from": "D", "steps": [FILTER_V]}})},
        "joins": {
            "AB": {"ui_label": "AB", "description": "One row per sample, A with B.", "from": ["A", "B"],
                   "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]},
                   "tier2": {"ab_t2": {"ui_label": "AB cleaned", "from": "AB", "steps": [FILTER_W]}},
                   "tier3": {"ab_t3": {"ui_label": "AB summary", "from": "ab_t2", "steps": [FILTER_V]}}},
        },
        "analysis_groups": {"g": {"ui_label": "G", "description": "Question.", "plots": {
            "p": plot("ab_t3", "P"), "p2": plot("ab_t3", "P two"), "s": plot("ab_t2", "S"), "q": plot("A", "Q"), "u": plot("C", "U"), "w": plot("d_t2", "W"), "z": plot("D", "Z")}}},
    }
    return raw


@pytest.fixture
def base():
    return original()


@pytest.fixture
def snapshot(base):
    return copy.deepcopy(base)


def start(raw: dict) -> AuditCopy:
    return start_audit(raw, AUD)


def holder(raw, place):
    for found, container, key, _ in _holders(raw):
        if found == place:
            return container, key
    raise KeyError(place)


def steps_of(raw, place):
    """The recipe's OWN steps of a place (the steps with no audit id)."""
    container, key = holder(raw, place)
    return author_steps(container, key)


def audit_of(raw, place):
    """The audit steps of a place (the steps with an audit id)."""
    container, key = holder(raw, place)
    return audit_steps_of(container, key)


def written(step, step_id, reason=WHY):
    return {**step, "id": step_id, "comment": reason}


def put_audit(raw, place, *steps):
    """Hand-write audit steps at the end of a place (what a damaged session or a hand-edited file could hold)."""
    container, key = holder(raw, place)
    container[key]["steps"].extend(copy.deepcopy(list(steps)))


def plot_from_of(raw, plot_id):
    return recipe_tiers.plot_entry(raw, plot_id)["from"]


# =====================================================================================================================
# The copy and the places
# =====================================================================================================================


def test_the_original_of_these_tests_is_a_sound_recipe(base):
    assert check_recipe(base, "run", catalogs=CATALOGS).errors == []


def test_the_audit_copy_is_a_deep_copy_equal_to_the_original_and_independent_of_it(base, snapshot):
    audit = start(base)
    assert audit.recipe == base and audit.recipe is not base and audit.original == base and audit.original is not audit.recipe
    audit.recipe["data_schemas"]["A"]["tier1"]["steps"].append({"action": "x"})
    audit.recipe["info"]["ui_label"] = "changed"
    assert base == snapshot and audit.original == snapshot


def test_an_audit_starts_with_its_own_id_and_a_counter_at_zero(base):
    first, second = start_audit(base), start_audit(base)
    assert first.created == 0 and is_audit_id(f"audit_{first.audit_id}_1")
    assert first.audit_id != second.audit_id, "two audits are told apart by the 8 characters"
    assert start_audit(base, "00ff00ff").audit_id == "00ff00ff"
    for bad in ("1A2B3C4D", "1a2b3c4", "1a2b3c4d5", "zzzzzzzz", "", 12345678):
        with pytest.raises(AuditCopyError, match="not an audit identifier"):
            start_audit(base, bad)


def test_a_place_is_a_node_id_of_the_graph_and_anything_else_is_refused():
    assert parse_place("T1:A") == ("tier1", "A")
    assert parse_place("T2:ab_t2") == ("tier2", "ab_t2")
    assert parse_place("T3:ab_t3") == ("tier3", "ab_t3")
    for bad in ("T4:A", "A", "T1:", ":A", "", None, 3, "t1:A", "DS:A", "P:p"):
        with pytest.raises(AuditCopyError, match="not a place"):
            parse_place(bad)


def test_the_form_of_an_audit_id_is_written_once_and_the_old_key_names_are_only_for_the_refusal():
    """The id form lives in `recipe_tiers`; the copy and the checker ask it (`is_audit_step`), no second pattern."""
    assert recipe_tiers.AUDIT_ID.pattern == r"^audit_[0-9a-f]{8}_\d+$" and not hasattr(recipe_check, "_AUDIT_ID")
    assert (OLD_AUDIT_LIST, OLD_AUDIT_REASON) == ("audit_steps", "audit_comment")
    assert is_audit_id("audit_1a2b3c4d_12") and not is_audit_id("audit_1a2b3c4d") and not is_audit_id(None)


def test_audit_operation_is_the_step_without_its_id_and_its_reason():
    assert audit_operation({**FILTER_V, "id": ID1, "comment": "r"}) == FILTER_V


def test_the_places_of_a_copy_are_the_tier_1_of_each_table_then_the_named_places(base):
    assert [place for place, _, _, _ in _holders(base)] == ["T1:A", "T1:B", "T1:C", "T1:D", "T1:AB", "T2:d_t2", "T2:ab_t2", "T3:ab_t3"]


# =====================================================================================================================
# add_step: a step for ALL the readers of a place
# =====================================================================================================================


@pytest.mark.parametrize("place", ["T1:A", "T1:B", "T1:AB", "T2:ab_t2", "T2:d_t2", "T3:ab_t3"])
def test_a_step_is_written_after_the_own_steps_of_its_place_and_they_are_not_touched(base, snapshot, place):
    audit = start(base)
    step_id = add_step(audit, place, FILTER_V, WHY)
    assert step_id == ID1
    assert steps_of(audit.recipe, place) == steps_of(base, place), "the own steps are exactly the original's"
    assert audit_of(audit.recipe, place) == [written(FILTER_V, ID1)]
    container, key = holder(audit.recipe, place)
    assert step_list(container, key) == steps_of(base, place) + [written(FILTER_V, ID1)], "one list: the own steps, then the audit step"
    assert base == snapshot, "the original is never changed"
    assert [(m.place, m.step_id) for m in all_audit_steps(audit.recipe)] == [(place, ID1)]
    assert "audit_steps" not in str(audit.recipe) and "audit_comment" not in str(audit.recipe), "no trace of the removed form"
    assert integrity_errors(audit.recipe, base) == []


def test_the_number_counts_the_order_in_which_the_steps_were_created_in_the_audit_whatever_the_place(base):
    audit = start(base)
    assert add_step(audit, "T1:A", FILTER_V, WHY) == ID1
    assert add_step(audit, "T3:ab_t3", DROP_W, WHY) == ID2
    assert add_step(audit, "T1:A", FILTER_W, WHY) == ID3
    assert [s["id"] for s in audit_of(audit.recipe, "T1:A")] == [ID1, ID3], "the place holds them in the order they were added"
    assert audit.created == 3


def test_the_number_of_a_removed_step_is_never_given_again_in_the_same_audit(base):
    audit = start(base)
    first = add_step(audit, "T1:A", FILTER_V, WHY)
    second = add_step(audit, "T1:A", FILTER_W, WHY)
    remove_step(audit, second)
    assert add_step(audit, "T1:A", FILTER_W, WHY) == ID3 and first == ID1


@pytest.mark.parametrize("place, words", [
    ("T1:nothing", "no table or join"), ("T2:A", "no named T2"), ("T3:ab_t2", "no named T3"), ("T2:ab_t3", "no named T2"),
    ("T3:p", "no named T3"), ("T1:p", "no table or join"), ("T1:ab_t2", "no table or join"), ("T4:A", "not a place"), ("A", "not a place")])
def test_a_place_that_does_not_exist_is_refused_with_a_plain_message_and_nothing_changes(base, place, words):
    audit = start(base)
    before = copy.deepcopy(audit.recipe)
    with pytest.raises(AuditCopyError, match=words):
        add_step(audit, place, FILTER_V, WHY)
    assert audit.recipe == before and audit.created == 0


@pytest.mark.parametrize("step, reason, words", [
    ({"action": "polars_sort", "by": ["v"]}, WHY, "not one of them"),
    ({**FILTER_V, "id": "x"}, WHY, "already holds id"),
    ({**FILTER_V, "comment": "x"}, WHY, "already holds comment"),
    ({**FILTER_V, "audit_comment": "x"}, WHY, "audit_comment"),
    (FILTER_V, "", "needs its reason"), (FILTER_V, "   ", "needs its reason"), (FILTER_V, None, "needs its reason"), ("not a step", WHY, "mapping with an action")])
def test_a_step_that_an_audit_may_not_write_is_refused_and_nothing_changes_not_even_the_counter(base, step, reason, words):
    audit = start(base)
    before = copy.deepcopy(audit.recipe)
    with pytest.raises(AuditCopyError, match=words):
        add_step(audit, "T2:ab_t2", step, reason)
    assert audit.recipe == before and audit.created == 0


def test_the_reason_is_written_as_the_comment_of_the_step(base):
    audit = start(base)
    add_step(audit, "T2:ab_t2", FILTER_V, "Sample 7 failed QC")
    assert audit_of(audit.recipe, "T2:ab_t2")[0]["comment"] == "Sample 7 failed QC"


def test_the_step_given_is_copied_not_shared(base):
    audit = start(base)
    step = copy.deepcopy(FILTER_V)
    add_step(audit, "T1:A", step, WHY)
    step["value"] = "999"
    assert audit_of(audit.recipe, "T1:A")[0]["value"] == 1


def test_an_audit_step_is_written_after_all_the_own_steps_never_between_them(base):
    base["data_schemas"]["A"]["tier1"]["steps"].append(FILTER_V)
    audit = start(base)
    add_step(audit, "T1:A", FILTER_W, WHY)
    kinds = [recipe_tiers.is_audit_step(s) for s in audit.recipe["data_schemas"]["A"]["tier1"]["steps"]]
    assert kinds == [False, False, True]


def test_the_metadata_table_is_not_a_place_for_an_audit_step(base):
    base["metadata_schema"] = table("metadata_schema")
    audit = start(base)
    with pytest.raises(AuditCopyError, match="metadata"):
        add_step(audit, "T1:metadata_schema", FILTER_V, WHY)


# =====================================================================================================================
# add_step_for_plot: a step for ONE plot only (D-1456, D-1469)
# =====================================================================================================================


def test_a_plot_that_is_the_only_reader_of_its_table_gets_the_step_in_that_table(base):
    audit = start(base)
    place, step_id = add_step_for_plot(audit, "u", FILTER_V, WHY)
    assert (place, step_id) == ("T1:C", ID1)
    assert plot_from_of(audit.recipe, "u") == "C", "no place made, the plot still reads its table"
    assert [m.place for m in all_audit_steps(audit.recipe)] == ["T1:C"] and integrity_errors(audit.recipe, base) == []


def test_a_plot_that_is_the_only_reader_of_its_named_t2_gets_the_step_in_that_named_t2(base):
    """w reads d_t2 and nothing else does."""
    audit = start(base)
    place, _ = add_step_for_plot(audit, "w", FILTER_W, WHY)
    assert place == "T2:d_t2" and plot_from_of(audit.recipe, "w") == "d_t2"
    assert audit_of(audit.recipe, "T2:d_t2")[0]["column"] == "w" and integrity_errors(audit.recipe, base) == []


def test_a_plot_that_reads_a_table_other_nodes_read_gets_a_made_named_t2_and_its_from_is_repointed(base, snapshot):
    """q reads table A, which the join AB also reads: the step must not reach AB, so the audit makes a named T2 of A for q."""
    audit = start(base)
    place, step_id = add_step_for_plot(audit, "q", FILTER_V, WHY)
    assert place == "T2:audit_for_q" and step_id == ID1
    made = audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]
    assert made["ui_label"] == "steps for this plot" and made["from"] == "A" and made["steps"] == [written(FILTER_V, ID1)]
    assert plot_from_of(audit.recipe, "q") == "audit_for_q"
    assert steps_of(audit.recipe, "T1:A") == steps_of(base, "T1:A") and audit_of(audit.recipe, "T1:A") == [], "table A and the join that reads it are unchanged"
    assert base == snapshot and integrity_errors(audit.recipe, base) == []
    assert check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors == [], "the audit recipe is a valid recipe of the audit profile"


def test_a_plot_that_reads_a_named_t2_other_nodes_read_gets_a_made_named_t3(base):
    """s reads ab_t2, which the named T3 ab_t3 also reads."""
    audit = start(base)
    place, _ = add_step_for_plot(audit, "s", FILTER_V, WHY)
    assert place == "T3:audit_for_s" and plot_from_of(audit.recipe, "s") == "audit_for_s"
    made = audit.recipe["joins"]["AB"]["tier3"]["audit_for_s"]
    assert made["from"] == "ab_t2" and made["ui_label"] == "steps for this plot"
    assert integrity_errors(audit.recipe, base) == []
    assert check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors == []


def test_a_plot_that_reads_a_table_read_by_a_named_t2_gets_a_named_t2_beside_it(base):
    """z reads table D, which the named T2 d_t2 also reads (a named T2 reads the T1 of its table): the made named T2 sits beside d_t2."""
    audit = start(base)
    place, _ = add_step_for_plot(audit, "z", FILTER_V, WHY)
    assert place == "T2:audit_for_z" and list(audit.recipe["data_schemas"]["D"]["tier2"]) == ["d_t2", "audit_for_z"]
    assert integrity_errors(audit.recipe, base) == []


def test_a_plot_that_reads_a_shared_named_t3_gets_the_node_steps_for_this_plot_and_the_other_plot_is_unchanged(base):
    """D-1612: the node "steps for this plot" beside the shared named T3; p reads it, p2 still reads the T3."""
    audit = start(base)
    place, step_id = add_step_for_plot(audit, "p", FILTER_V, WHY)
    assert place == "PS:audit_for_p" and step_id == ID1
    assert plot_from_of(audit.recipe, "p") == "audit_for_p" and plot_from_of(audit.recipe, "p2") == "ab_t3"
    made = audit.recipe["joins"]["AB"]["tier3"]["audit_for_p"]
    assert made["from"] == "ab_t3" and made["ui_label"] == "steps for this plot" and made["steps"] == [written(FILTER_V, ID1)]
    assert [m.place for m in all_audit_steps(audit.recipe)] == ["PS:audit_for_p"]
    assert integrity_errors(audit.recipe, base) == []
    remove_step(audit, ID1)
    assert audit.recipe == base, "the last step removed: the node goes and the plot reads the T3 again"


def test_the_step_for_all_readers_of_the_shared_named_t3_reaches_both_plots_without_a_made_place(base):
    audit = start(base)
    add_step(audit, "T3:ab_t3", FILTER_V, WHY)
    assert plot_from_of(audit.recipe, "p") == plot_from_of(audit.recipe, "p2") == "ab_t3" and integrity_errors(audit.recipe, base) == []


def test_a_refused_step_for_a_plot_leaves_no_made_place_behind(base):
    audit = start(base)
    before = copy.deepcopy(audit.recipe)
    with pytest.raises(AuditCopyError):
        add_step_for_plot(audit, "q", {"action": "polars_sort", "by": ["v"]}, WHY)
    with pytest.raises(AuditCopyError):
        add_step_for_plot(audit, "q", FILTER_V, "")
    assert audit.recipe == before and "tier2" not in audit.recipe["data_schemas"]["A"]


def test_the_id_of_a_made_place_is_unique_in_the_one_name_space_and_the_audit_says_the_id_it_used(base):
    base["data_schemas"]["B"]["tier2"] = {"audit_for_q": {"ui_label": "taken", "from": "B", "steps": [FILTER_V]}}   # the id is taken by a named T2 of another table
    base["data_schemas"]["B"]["tier1"]["steps"] = []
    audit = start(base)
    place, _ = add_step_for_plot(audit, "q", FILTER_V, WHY)
    assert place == "T2:audit_for_q_2" and plot_from_of(audit.recipe, "q") == "audit_for_q_2"
    assert audit.recipe["data_schemas"]["B"]["tier2"]["audit_for_q"]["ui_label"] == "taken"
    assert integrity_errors(audit.recipe, base) == []


def test_a_second_step_for_the_same_plot_goes_into_the_place_the_audit_made(base):
    audit = start(base)
    add_step_for_plot(audit, "q", FILTER_V, WHY)
    place, step_id = add_step_for_plot(audit, "q", FILTER_W, WHY)
    assert place == "T2:audit_for_q" and step_id == ID2
    assert [s["id"] for s in audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]["steps"]] == [ID1, ID2]
    assert list(audit.recipe["data_schemas"]["A"]["tier2"]) == ["audit_for_q"], "one made place, not two"


def test_two_plots_made_places_do_not_meet(base):
    """q and a second plot on A each get their own made place and the other plot is not touched."""
    base["analysis_groups"]["g"]["plots"]["q2"] = plot("A", "Q two")
    audit = start(base)
    add_step_for_plot(audit, "q", FILTER_V, WHY)
    add_step_for_plot(audit, "q2", FILTER_W, WHY)
    assert plot_from_of(audit.recipe, "q") == "audit_for_q" and plot_from_of(audit.recipe, "q2") == "audit_for_q2"
    assert integrity_errors(audit.recipe, base) == []


def test_a_plot_or_a_plot_without_from_is_refused_in_plain_words(base):
    audit = start(base)
    with pytest.raises(AuditCopyError, match="no plot 'nope'"):
        add_step_for_plot(audit, "nope", FILTER_V, WHY)
    del audit.recipe["analysis_groups"]["g"]["plots"]["q"]["from"]
    with pytest.raises(AuditCopyError, match="the plot has"):
        add_step_for_plot(audit, "q", FILTER_V, WHY)


def test_a_plot_of_the_metadata_is_not_given_a_place(base):
    base["metadata_schema"] = table("metadata_schema")
    base["analysis_groups"]["g"]["plots"]["m"] = plot("metadata_schema", "M")
    with pytest.raises(AuditCopyError, match="metadata"):
        add_step_for_plot(start(base), "m", FILTER_V, WHY)


# =====================================================================================================================
# remove_step
# =====================================================================================================================


def test_removing_the_only_step_of_a_made_place_gives_the_original_back_exactly(base):
    audit = start(base)
    before = copy.deepcopy(audit.recipe)
    _, step_id = add_step_for_plot(audit, "q", FILTER_V, WHY)
    remove_step(audit, step_id)
    assert audit.recipe == before == base, "the made place, its `tier2` mapping and the repointed from: are gone"
    assert "tier2" not in audit.recipe["data_schemas"]["A"] and plot_from_of(audit.recipe, "q") == "A"


def test_removing_one_of_two_steps_of_a_made_place_keeps_the_place_and_the_repointed_plot(base):
    audit = start(base)
    first = add_step_for_plot(audit, "q", FILTER_V, WHY)[1]
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    remove_step(audit, first)
    assert [s["id"] for s in audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]["steps"]] == [ID2] and plot_from_of(audit.recipe, "q") == "audit_for_q"
    assert integrity_errors(audit.recipe, base) == []


def test_removing_the_last_step_of_a_place_the_original_wrote_keeps_the_place(base):
    audit = start(base)
    step_id = add_step(audit, "T2:ab_t2", FILTER_V, WHY)
    remove_step(audit, step_id)
    assert audit.recipe == base and "ab_t2" in audit.recipe["joins"]["AB"]["tier2"]


def test_removing_the_made_named_t3_goes_back_to_the_named_t2(base):
    audit = start(base)
    step_id = add_step_for_plot(audit, "s", FILTER_V, WHY)[1]
    remove_step(audit, step_id)
    assert audit.recipe == base and plot_from_of(audit.recipe, "s") == "ab_t2" and list(audit.recipe["joins"]["AB"]["tier3"]) == ["ab_t3"]


def test_any_audit_step_can_be_removed_the_first_a_middle_one_or_the_last(base):
    for victim in (ID1, ID2, ID3):
        audit = start(base)
        for _ in range(3):
            add_step(audit, "T1:A", FILTER_V, WHY)
        remove_step(audit, victim)
        assert [s["id"] for s in audit_of(audit.recipe, "T1:A")] == [i for i in (ID1, ID2, ID3) if i != victim]


def test_the_tier_1_of_a_table_is_never_removed_even_when_the_copy_made_its_only_step(base):
    audit = start(base)
    step_id = add_step(audit, "T1:B", FILTER_V, WHY)
    remove_step(audit, step_id)
    assert audit.recipe["data_schemas"]["B"]["tier1"] == {"steps": []}


def test_an_original_step_cannot_be_removed(base, snapshot):
    audit = start(base)
    with pytest.raises(AuditCopyError, match="not an audit id"):
        remove_step(audit, "polars_drop")
    with pytest.raises(AuditCopyError, match="not an audit id"):
        remove_step(audit, None)
    assert audit.recipe == snapshot


def test_removing_an_id_that_no_step_has_says_so(base):
    audit = start(base)
    with pytest.raises(AuditCopyError, match="No audit step of the copy has the id"):
        remove_step(audit, ID1)


@pytest.mark.parametrize("variant", ["all", "plot_q", "plot_s", "plot_u", "plot_w", "plot_z"])
def test_add_then_remove_gives_back_exactly_the_copy_for_every_kind_of_place(base, variant):
    audit = start(base)
    before = copy.deepcopy(audit.recipe)
    if variant == "all":
        step_id = add_step(audit, "T3:ab_t3", FILTER_V, WHY)
    else:
        step_id = add_step_for_plot(audit, variant[5:], FILTER_V, WHY)[1]
    remove_step(audit, step_id)
    assert audit.recipe == before


# =====================================================================================================================
# all_audit_steps, without_audit_steps, with_audit_steps
# =====================================================================================================================


def test_audit_steps_are_in_a_fixed_order_each_with_its_place(base):
    audit = start(base)
    add_step(audit, "T3:ab_t3", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    add_step(audit, "T1:B", FILTER_V, WHY)
    add_step(audit, "T1:A", FILTER_W, WHY)
    assert [(m.place, m.step_id) for m in all_audit_steps(audit.recipe)] == [("T1:A", ID4), ("T1:B", ID3), ("T2:audit_for_q", ID2), ("T3:ab_t3", ID1)]


def test_without_audit_steps_leaves_no_audit_step_and_keeps_the_made_places_empty(base, snapshot):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    stripped = without_audit_steps(audit.recipe)
    assert all_audit_steps(stripped) == []
    assert stripped["data_schemas"]["A"]["tier2"]["audit_for_q"]["steps"] == [], "the made place stays, empty: `restored` is what removes it"
    assert base_of(audit.recipe) == stripped
    assert base == snapshot


def test_with_audit_steps_puts_the_steps_as_written_into_the_base(base):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    rebuilt = with_audit_steps(base_of(audit.recipe), all_audit_steps(audit.recipe))
    assert rebuilt == audit.recipe
    assert with_audit_steps(base, [s for s in all_audit_steps(audit.recipe) if s.place == "T1:A"])["data_schemas"]["A"]["tier1"]["steps"][-1]["id"] == ID1
    with pytest.raises(AuditCopyError):
        with_audit_steps(base, all_audit_steps(audit.recipe)), "a made place the base does not hold is refused, not made up"


# =====================================================================================================================
# integrity_errors: the invariant
# =====================================================================================================================


def test_a_copy_with_no_step_and_a_copy_with_steps_added_properly_are_sound(base):
    audit = start(base)
    assert integrity_errors(audit.recipe, base) == []
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    add_step(audit, "T3:ab_t3", FILTER_V, WHY)
    assert integrity_errors(audit.recipe, base) == []


def test_the_invariant_the_copy_minus_audit_steps_and_made_places_with_from_restored_equals_the_original(base):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    add_step_for_plot(audit, "s", FILTER_W, WHY)
    add_step_for_plot(audit, "z", FILTER_W, WHY)
    assert restored(audit.recipe, base) == base
    assert audit.recipe != base


def test_the_invariant_fails_when_a_made_place_holds_a_step_that_is_not_an_audit_step(base):
    audit = start(base)
    add_step_for_plot(audit, "q", FILTER_V, WHY)
    audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]["steps"].insert(0, FILTER_W)
    errors = integrity_errors(audit.recipe, base)
    assert any("audit_for_q" in e and "not an audit step" in e for e in errors) and errors


def test_the_invariant_fails_when_the_from_of_a_plot_is_not_what_it_was(base):
    audit = start(base)
    add_step_for_plot(audit, "q", FILTER_V, WHY)
    audit.recipe["analysis_groups"]["g"]["plots"]["q"]["from"] = "B"
    assert any("from was changed" in e for e in integrity_errors(audit.recipe, base)), "q read A, the made place reads A: a plot now on B is not the original"


def test_the_invariant_fails_when_a_made_place_is_left_with_no_audit_step(base):
    audit = start(base)
    step_id = add_step_for_plot(audit, "q", FILTER_V, WHY)[1]
    audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]["steps"].clear()
    assert any("holds no audit step" in e for e in integrity_errors(audit.recipe, base)) and step_id


def test_a_made_place_without_a_ui_label_is_named(base):
    audit = start(base)
    add_step_for_plot(audit, "q", FILTER_V, WHY)
    del audit.recipe["data_schemas"]["A"]["tier2"]["audit_for_q"]["ui_label"]
    assert any("no ui_label" in e for e in integrity_errors(audit.recipe, base))


def test_a_place_made_by_hand_with_an_own_step_is_named_even_when_nothing_reads_it(base):
    audit = start(base)
    audit.recipe["data_schemas"]["B"]["tier2"] = {"extra": {"ui_label": "x", "from": "B", "steps": [FILTER_V]}}
    errors = integrity_errors(audit.recipe, base)
    assert any("extra" in e for e in errors)


def test_a_changed_original_step_is_named(base):
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"][0]["value"] = 99
    errors = integrity_errors(audit.recipe, base)
    assert any("Original step 1" in e and "changed" in e for e in errors), errors


def test_a_removed_original_step_is_named(base):
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"].clear()
    assert any("An original step was removed" in e for e in integrity_errors(audit.recipe, base))


def test_an_original_step_that_was_given_an_audit_id_is_a_removed_original_step(base):
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"][0]["id"] = ID1
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"][0]["comment"] = WHY
    assert any("An original step was removed" in e for e in integrity_errors(audit.recipe, base))


def test_a_reordered_original_list_is_named(base):
    base["joins"]["AB"]["tier2"]["ab_t2"]["steps"] = [FILTER_W, FILTER_V]
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"].reverse()
    assert any("were reordered" in e for e in integrity_errors(audit.recipe, base))


def test_a_step_added_to_the_copy_with_no_audit_id_is_named(base):
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"].append(FILTER_V)
    assert any("A step that is not an audit step was added" in e for e in integrity_errors(audit.recipe, base))


def test_an_audit_step_with_no_reason_or_an_action_not_allowed_is_named(base):
    audit = start(base)
    put_audit(audit.recipe, "T1:A", {**FILTER_V, "id": ID1}, {"action": "polars_sort", "by": ["v"], "id": ID2, "comment": WHY})
    errors = integrity_errors(audit.recipe, base)
    assert any("has no reason" in e for e in errors) and any("polars_sort" in e for e in errors)


def test_a_key_changed_added_or_removed_anywhere_else_is_named(base):
    audit = start(base)
    audit.recipe["info"]["ui_label"] = "other"
    audit.recipe["data_schemas"]["A"]["description"] = "other"
    del audit.recipe["data_schemas"]["B"]["strip"]
    audit.recipe["extra"] = 1
    errors = integrity_errors(audit.recipe, base)
    assert len(errors) == 4, errors


def test_a_table_added_or_removed_in_the_copy_is_named(base):
    audit = start(base)
    del audit.recipe["data_schemas"]["C"]
    audit.recipe["data_schemas"]["E"] = table("E")
    errors = integrity_errors(audit.recipe, base)
    assert any("C was removed" in e for e in errors) and any("E was added" in e for e in errors)


def test_an_id_used_twice_in_a_copy_is_named(base):
    audit = start(base)
    put_audit(audit.recipe, "T1:A", {**FILTER_V, "id": ID1, "comment": WHY})
    put_audit(audit.recipe, "T2:ab_t2", {**FILTER_W, "id": ID1, "comment": WHY})
    assert any("used twice" in e for e in integrity_errors(audit.recipe, base))


def test_an_original_that_already_holds_audit_steps_is_not_an_original(base):
    put_audit(base, "T1:A", {**FILTER_V, "id": ID1, "comment": WHY})
    assert any("not an original recipe" in e for e in integrity_errors(copy.deepcopy(base), base))


def test_an_audit_step_where_no_list_is_read_is_named_in_plain_words(base):
    audit = start(base)
    audit.recipe["analysis_groups"]["g"]["plots"]["q"]["tier3"] = {"steps": [{**FILTER_V, "id": ID1, "comment": WHY}]}
    errors = integrity_errors(audit.recipe, base)
    assert any("a plot holds no steps" in e for e in errors), errors


def test_the_metadata_table_is_not_a_place_for_an_audit_step_integrity(base):
    base["metadata_schema"] = table("metadata_schema")
    audit = start(base)
    audit.recipe["metadata_schema"]["tier1"]["steps"].append({**FILTER_V, "id": ID1, "comment": WHY})
    assert any("metadata" in e for e in integrity_errors(audit.recipe, base))


def test_a_copy_or_an_original_that_holds_the_removed_second_list_is_refused_with_the_new_form_named(base):
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"][OLD_AUDIT_LIST] = [FILTER_V]
    errors = integrity_errors(audit.recipe, base)
    assert any(OLD_AUDIT_LIST in e and "plain step" in e for e in errors), errors


def test_a_copy_with_an_audit_step_before_an_own_step_is_not_sound_and_one_after_is(base):
    audit = start(base)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"].insert(0, {**FILTER_V, "id": ID1, "comment": WHY})
    assert any("stands before one of the recipe's own steps" in e for e in integrity_errors(audit.recipe, base))
    ok = start(base)
    add_step(ok, "T2:ab_t2", FILTER_V, WHY)
    assert integrity_errors(ok.recipe, base) == []


# =====================================================================================================================
# The checker and the copy
# =====================================================================================================================


def test_a_copy_with_steps_passes_audit_but_a_plain_run_refuses_the_audit_id(base):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step_for_plot(audit, "q", FILTER_W, WHY)
    assert check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors == []
    for profile in ("run", "build", "gallery"):
        assert [p for p in check_recipe(audit.recipe, profile, catalogs=CATALOGS).errors if p.code == "AU05"], profile


def test_an_audit_step_is_judged_like_any_step_against_its_action(base):
    audit = start(base)
    add_step(audit, "T2:ab_t2", FILTER_V, WHY)
    audit.recipe["joins"]["AB"]["tier2"]["ab_t2"]["steps"][-1]["nonsense"] = 1
    assert any(p.code == "ST03" and p.path.endswith("nonsense") for p in check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors)


def test_a_part_of_the_steps_of_a_copy_is_tried_without_the_place_that_only_the_left_out_step_fills(base):
    """The run names the failing step by trying the steps one after the other: the copy with a made place and none of its steps is not a sound audit form, so the made place goes with it."""
    audit = start(base)
    add_step(audit, "T1:C", FILTER_V, WHY)
    place, _ = add_step_for_plot(audit, "q", FILTER_V, WHY)
    assert place == "T2:audit_for_q"
    steps = all_audit_steps(audit.recipe)
    first_only = [m for m in steps if m.place == "T1:C"]
    tried = without_empty_made_places(with_audit_steps(base_of(audit.recipe), first_only), base)
    assert integrity_errors(tried, base) == [], "the part is a sound audit form"
    assert "audit_for_q" not in str(tried) and plot_from_of(tried, "q") == "A", "the made place and the plot's new from: are not there"
    whole = without_empty_made_places(with_audit_steps(base_of(audit.recipe), steps), base)
    assert "audit_for_q" in str(whole) and integrity_errors(whole, base) == [], "a made place that holds its step stays"


# ---------------------------------------------------------------------------------------------------------------------
# AUDIT-FALSE-LINE-ORIGINAL-STEP-REMOVED: the line "An original step was removed" is said only when a step is gone
# ---------------------------------------------------------------------------------------------------------------------

REMOVED = "An original step was removed"


@pytest.mark.parametrize("place", ["T1:A", "T2:ab_t2", "T3:ab_t3"])
def test_an_original_that_holds_audit_steps_is_refused_without_saying_a_step_was_removed(place):
    """An audit recipe of an export taken as a recipe: it is refused as not being an original, and no step of it is said to be removed (none is)."""
    exported = original()
    put_audit(exported, place, written(FILTER_V, "audit_99999999_1"))
    audit = start(exported)
    add_step(audit, place, FILTER_W, WHY)
    errors = integrity_errors(audit.recipe, exported)
    assert any("already holds audit steps" in e for e in errors), errors
    assert not any(REMOVED in e for e in errors), errors


@pytest.mark.parametrize("place", ["T1:A", "T2:ab_t2", "T3:ab_t3"])
def test_no_removed_line_for_sound_or_added_steps(place):
    """Steps added after, two equal own steps, an audit step equal to an own step, and an own step written after an audit step or before it: none of them is a removal."""
    base = original()
    container, key = holder(base, place)
    container[key]["steps"].extend([copy.deepcopy(FILTER_V), copy.deepcopy(FILTER_V)])
    audit = start(base)
    add_step(audit, place, FILTER_V, WHY)
    add_step(audit, place, FILTER_V, WHY)
    assert integrity_errors(audit.recipe, base) == []
    for extra_at in (0, None):
        damaged = copy.deepcopy(audit.recipe)
        held, k = holder(damaged, place)
        held[k]["steps"].insert(extra_at if extra_at is not None else len(held[k]["steps"]), copy.deepcopy(FILTER_W))
        errors = integrity_errors(damaged, base)
        assert any("A step that is not an audit step was added" in e for e in errors), errors
        assert not any(REMOVED in e for e in errors), errors


def test_a_step_in_a_plot_entry_is_not_said_to_be_a_removed_step():
    base = original()
    damaged = copy.deepcopy(base)
    damaged["analysis_groups"]["g"]["plots"]["u"]["tier3"] = {"steps": [written(FILTER_V, ID1)]}
    errors = integrity_errors(damaged, base)
    assert errors and not any(REMOVED in e for e in errors), errors


def test_a_step_that_is_really_gone_is_still_said():
    base = original()
    damaged = copy.deepcopy(base)
    container, key = holder(damaged, "T2:ab_t2")
    del container[key]["steps"][0]
    assert any(REMOVED in e for e in integrity_errors(damaged, base))
