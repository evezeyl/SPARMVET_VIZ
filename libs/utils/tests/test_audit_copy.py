"""The audit copy of a recipe, in memory, in the ONE form of D-1280: `utils.audit_copy`.

The form: an audit step is a plain step at the end of the `steps` of its tier, the operation plus `id: audit_<8 hex>_<k>` and `comment: "<reason>"`; the recipe's own steps are
never touched and are told apart from the audit steps by the id alone (there is no second list and no `audit_comment`: D-0329 and D-0332 are replaced). What is proved, on a
small recipe (tables A and B, a join AB, a plot on the join and a plot on A):
- `start_audit` is a deep copy and the original is never changed, by any function;
- `add_step` writes ONE audit step after the recipe's own steps of its place (they stay equal to the original's), gives the id itself (`k` counts the steps ever created in
  this audit, so the number of a removed step is never given again), creates a tier that does not exist (`steps: [<the step>]`, no engine), and refuses, changing nothing (the
  counter too): a place that does not exist, an action that an audit may not use, an id, a comment or a key of the removed form already written in the step, a reason that is
  empty or not text;
- `remove_step` takes ANY audit step out (the one undo control), refuses an original step, removes a tier the add created, so that add then remove gives back exactly the
  dictionary as it was;
- `all_audit_steps` is in a fixed order; `without_audit_steps` leaves no audit step and changes nothing else;
- `integrity_errors` is empty for a sound copy and names what differs otherwise: an original step changed, removed, reordered or added; an audit step with no reason, with an
  action not allowed, with an id used twice; a key changed anywhere else; an original that already holds audit steps; a key of the removed two-list form in either recipe;
- a reason can never be lost: it is the `comment` of the step, required by the copy and by the integrity check.

Mutation index (each seen failing, see the report): C1 `without_audit_steps` leaves an audit step; C2 `remove_step` removes any step, an original one included;
C3 the counter goes down on a remove (the number of a removed step is given again); C4 `add_step` writes no reason.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_audit_copy.py -q
"""
import copy

import pytest

from utils import recipe_check, recipe_tiers
from utils.audit_copy import (
    AuditCopy, AuditCopyError, add_step, all_audit_steps, audit_operation, integrity_errors, is_audit_id, parse_place, remove_step,
    start_audit, with_audit_steps, _holders)
from utils.recipe_check import check_recipe
from utils.recipe_tiers import OLD_AUDIT_LIST, OLD_AUDIT_REASON, audit_steps_of, author_steps, step_list, without_audit_steps

ACTIONS = {
    "modif_filter": {
        "context": ["t1", "t2", "t3"],
        "params": {
            "column": {"widget": "column_selector", "required": True},
            "op": {"widget": "enum", "options": ["eq", "ne", "gt", "ge", "lt", "le"], "required": True},
            "value": {"widget": "string", "required": True},
            "na": {"widget": "enum", "options": ["keep", "remove"], "required": True},
        },
    },
    "polars_drop": {
        "context": ["t1", "t2", "t3"],
        "params": {"columns": {"widget": "column_selector", "multi": True, "required": True}},
    },
    "polars_join": {
        "context": ["assembly"],
        "params": {
            "right_ingredient": {"widget": "string", "required": True},
            "how": {"widget": "enum", "options": ["left", "inner"], "required": True},
            "on": {"widget": "string", "required": False},
        },
    },
}
CATALOGS = {
    "actions": ACTIONS,
    "components": {"geom_col", "geom_point", "theme_bw"},
    "component_arguments": {"geom_col": {"fill", "color"}, "geom_point": None, "theme_bw": None},
    "themes": {"theme_bw", "theme_light"},
    "old_action_names": {},
}

FILTER_V = {"action": "modif_filter", "column": "v", "op": "gt", "value": "1", "na": "remove"}
FILTER_W = {"action": "modif_filter", "column": "w", "op": "gt", "value": "2", "na": "remove"}
DROP_V = {"action": "polars_drop", "columns": ["v"]}
AUD = "1a2b3c4d"   # the audit id (8 hex) the tests give to start_audit
ID1, ID2, ID3, ID4 = f"audit_{AUD}_1", f"audit_{AUD}_2", f"audit_{AUD}_3", f"audit_{AUD}_4"
WHY = "the reason"


def original() -> dict:
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "What it answers", "contact": "me"},
        "data_schemas": {
            "A": {"ui_label": "A", "description": "One row per sample.", "source": {"type": "local_tsv"},
                  "null_values": [], "strip": True, "completion": {"marker": "A_not_in_original_data", "meaning": "no result for this entity"},
                  "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Float64"}},
                  "tier1": {"steps": [{"action": "polars_drop", "columns": ["nothing_here"]}]}},
            "B": {"ui_label": "B", "description": "One row per sample.", "source": {"type": "local_tsv"},
                  "null_values": ["NA"], "strip": False, "completion": {"marker": "B_not_in_original_data", "meaning": "no result for this entity"},
                  "input_fields": {"id": {"type": "String", "is_entity_id": True}, "w": {"type": "Int64"}},
                  "tier1": {"steps": []}},
        },
        "joins": {
            "AB": {"ui_label": "AB", "description": "One row per sample, A with B.", "ingredients": [{"dataset_id": "A"}, {"dataset_id": "B"}],
                   "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]},
                   "tier2": {"steps": [FILTER_W]}, "labels": {"v": "Value"}},
        },
        "analysis_groups": {"g": {"ui_label": "G", "description": "Question.", "plots": {
            "p": {"ui_label": "P", "description": "Drawn.", "target_dataset": "AB", "mapping": {"x": "id", "y": "v"}, "layers": [{"name": "geom_col"}]},
            "q": {"ui_label": "Q", "description": "Drawn.", "target_dataset": "A", "mapping": {"x": "id", "y": "v"}, "layers": [{"name": "geom_col"}]}}}},
    }


@pytest.fixture
def base():
    return original()


@pytest.fixture
def snapshot(base):
    return copy.deepcopy(base)


def start(raw: dict) -> AuditCopy:
    return start_audit(raw, AUD)


def owner_of(raw, owner):
    return raw["joins"][owner] if owner in raw.get("joins", {}) else raw["data_schemas"][owner]


def steps_of(raw, owner, tier):
    """The recipe's OWN steps of a tier (the steps with no audit id)."""
    return author_steps(owner_of(raw, owner), tier)


def audit_of(raw, owner, tier):
    """The audit steps of a tier (the steps with an audit id)."""
    return audit_steps_of(owner_of(raw, owner), tier)


def written(step, step_id, reason=WHY):
    return {**step, "id": step_id, "comment": reason}


def put_audit(raw, owner, tier, *steps):
    """Hand-write audit steps at the end of a tier (what a damaged session or a hand-edited file could hold)."""
    body = owner_of(raw, owner)
    body.setdefault(tier, {"steps": []})["steps"].extend(copy.deepcopy(list(steps)))


# =====================================================================================================================
# The copy and the places
# =====================================================================================================================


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
    assert parse_place("T2:AB") == ("tier2", "AB")
    assert parse_place("T3:p") == ("tier3", "p")
    for bad in ("T4:A", "A", "T1:", ":A", "", None, 3, "t1:A", "DS:A"):
        with pytest.raises(AuditCopyError, match="not a place"):
            parse_place(bad)


def test_the_form_of_an_audit_id_is_written_once_and_the_old_key_names_are_only_for_the_refusal():
    """The id form lives in `recipe_tiers`; the copy and the checker ask it (`is_audit_step`), no second pattern."""
    assert recipe_tiers.AUDIT_ID.pattern == r"^audit_[0-9a-f]{8}_\d+$" and not hasattr(recipe_check, "_AUDIT_ID")
    assert (OLD_AUDIT_LIST, OLD_AUDIT_REASON) == ("audit_steps", "audit_comment")
    assert is_audit_id("audit_1a2b3c4d_12") and not is_audit_id("audit_1a2b3c4d") and not is_audit_id(None)


def test_audit_operation_is_the_step_without_its_id_and_its_reason():
    assert audit_operation({**FILTER_V, "id": ID1, "comment": "r"}) == FILTER_V


# =====================================================================================================================
# add_step
# =====================================================================================================================


@pytest.mark.parametrize("place, owner, tier", [("T1:A", "A", "tier1"), ("T1:B", "B", "tier1"), ("T1:AB", "AB", "tier1"), ("T2:AB", "AB", "tier2")])
def test_a_step_is_written_after_the_own_steps_of_its_place_and_they_are_not_touched(base, snapshot, place, owner, tier):
    audit = start(base)
    step_id = add_step(audit, place, FILTER_V, WHY)
    assert step_id == ID1
    assert steps_of(audit.recipe, owner, tier) == steps_of(base, owner, tier), "the own steps are exactly the original's"
    assert audit_of(audit.recipe, owner, tier) == [written(FILTER_V, ID1)]
    assert step_list(owner_of(audit.recipe, owner), tier) == steps_of(base, owner, tier) + [written(FILTER_V, ID1)], "one list: the own steps, then the audit step"
    assert base == snapshot, "the original is never changed"
    assert [(m.place, m.step_id) for m in all_audit_steps(audit.recipe)] == [(place, ID1)]
    assert "audit_steps" not in str(audit.recipe) and "audit_comment" not in str(audit.recipe), "no trace of the removed form"


def test_the_number_counts_the_order_in_which_the_steps_were_created_in_the_audit_whatever_the_place(base):
    audit = start(base)
    assert add_step(audit, "T1:A", FILTER_V, WHY) == ID1
    assert add_step(audit, "T3:p", DROP_V, WHY) == ID2
    assert add_step(audit, "T1:A", FILTER_W, WHY) == ID3
    assert [s["id"] for s in audit_of(audit.recipe, "A", "tier1")] == [ID1, ID3], "the tier holds them in the order they were added"
    assert audit.created == 3


def test_the_number_of_a_removed_step_is_never_given_again_in_the_same_audit(base):
    """MUTATION C3: a remove that lowers the counter, or a number taken as 'the highest present plus 1', gives _3 again after _3 was removed."""
    audit = start(base)
    for place in ("T1:A", "T1:B", "T1:AB"):
        add_step(audit, place, FILTER_V, WHY)
    remove_step(audit, ID3)                      # the highest number: the case where "highest present + 1" fails
    assert add_step(audit, "T1:AB", DROP_V, WHY) == ID4
    remove_step(audit, ID1)
    remove_step(audit, ID2)
    remove_step(audit, ID4)                      # nothing is left
    assert all_audit_steps(audit.recipe) == [] and audit.created == 4
    assert add_step(audit, "T1:A", FILTER_V, WHY) == f"audit_{AUD}_5"
    # whatever the sequence of adds and removes, the ids that were ever given are all different
    given, held = [], []
    audit = start(base)
    for action in "aarararaarrrarrraa":
        if action == "a":
            held.append(add_step(audit, "T1:B", FILTER_V, WHY))
            given.append(held[-1])
        elif held:
            remove_step(audit, held.pop(0 if len(held) % 2 else -1))
    assert len(given) == len(set(given)) and given == [f"audit_{AUD}_{n}" for n in range(1, len(given) + 1)]


def test_two_audits_of_one_recipe_give_ids_that_differ_in_their_eight_characters(base):
    a, b = start_audit(base, "00000000"), start_audit(base, "ffffffff")
    assert add_step(a, "T1:A", FILTER_V, WHY) != add_step(b, "T1:A", FILTER_V, WHY)


def test_a_step_is_written_at_the_tier_3_of_a_plot_and_the_tier_is_created_when_absent(base):
    audit = start(base)
    plot = audit.recipe["analysis_groups"]["g"]["plots"]["p"]
    assert "tier3" not in plot
    add_step(audit, "T3:p", FILTER_V, "why")
    assert plot["tier3"] == {"steps": [written(FILTER_V, ID1, "why")]}
    add_step(audit, "T3:p", DROP_V, WHY)
    assert [s["id"] for s in plot["tier3"]["steps"]] == [ID1, ID2]
    assert "tier3" not in audit.recipe["analysis_groups"]["g"]["plots"]["q"], "the other plot is untouched"


def test_a_tier_2_that_does_not_exist_is_created_with_the_step_and_no_engine_written(base):
    audit = start(base)
    assert "tier2" not in audit.recipe["data_schemas"]["A"]
    add_step(audit, "T2:A", FILTER_V, WHY)
    assert audit.recipe["data_schemas"]["A"]["tier2"] == {"steps": [written(FILTER_V, ID1)]}


def test_the_step_given_is_copied_not_shared(base):
    audit = start(base)
    step = {"action": "polars_drop", "columns": ["v"]}
    add_step(audit, "T1:B", step, WHY)
    audit_of(audit.recipe, "B", "tier1")[0]["columns"].append("w")
    assert step == {"action": "polars_drop", "columns": ["v"]}


def test_an_audit_step_is_written_after_all_the_own_steps_never_between_them(base):
    """The app writes an audit step at the END of the tier (D-1280), so the own steps keep their order and their number."""
    raw = original()
    raw["data_schemas"]["B"]["tier1"]["steps"] = [DROP_V, FILTER_W]
    audit = start(raw)
    add_step(audit, "T1:B", FILTER_V, WHY)
    add_step(audit, "T1:B", FILTER_W, WHY)
    assert steps_of(audit.recipe, "B", "tier1") == [DROP_V, FILTER_W]
    assert step_list(audit.recipe["data_schemas"]["B"], "tier1") == [DROP_V, FILTER_W, written(FILTER_V, ID1), written(FILTER_W, ID2)]
    assert author_steps(audit.recipe["data_schemas"]["B"], "tier1") == [DROP_V, FILTER_W]
    assert audit_steps_of(audit.recipe["data_schemas"]["B"], "tier1") == [written(FILTER_V, ID1), written(FILTER_W, ID2)]


@pytest.mark.parametrize("place, words", [
    ("T1:nothing", "no table or join 'nothing'"),
    ("T2:nothing", "no table or join 'nothing'"),
    ("T3:nothing", "no plot 'nothing'"),
    ("T3:A", "no plot 'A'"),
    ("T1:p", "no table or join 'p'"),
    ("T2:B", "No plot reads 'B'"),
    ("tier1:A", "not a place"),
])
def test_a_place_that_does_not_exist_is_refused_with_a_plain_message_and_nothing_changes(base, place, words):
    audit = start(base)
    with pytest.raises(AuditCopyError, match=words):
        add_step(audit, place, FILTER_V, WHY)
    assert audit.recipe == base and audit.created == 0


@pytest.mark.parametrize("step, reason, words", [
    ({"column": "v"}, WHY, "action"),
    ("modif_filter", WHY, "action"),
    ({"action": 3}, WHY, "action"),
    ({"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}, WHY, "is not one of them"),
    ({"action": "polars_sort", "by": ["v"]}, WHY, "is not one of them"),
    ({**FILTER_V, "id": ID3}, WHY, "already holds id"),
    ({**FILTER_V, "comment": "mine"}, WHY, "already holds comment"),
    ({**FILTER_V, "audit_comment": "x"}, WHY, "audit_comment are not used any more"),
    ({**FILTER_V, "audit_steps": []}, WHY, "audit_steps and audit_comment are not used any more"),
    (FILTER_V, None, "reason"),
    (FILTER_V, "", "reason"),
    (FILTER_V, "   ", "reason"),
    (FILTER_V, 5, "reason"),
])
def test_a_step_that_an_audit_may_not_write_is_refused_and_nothing_changes_not_even_the_counter(base, step, reason, words):
    audit = start(base)
    with pytest.raises(AuditCopyError, match=words):
        add_step(audit, "T1:B", step, reason)
    assert audit.recipe == base and audit.created == 0


def test_a_tier_that_is_not_a_mapping_with_a_list_is_refused(base):
    audit = start(base)
    audit.recipe["data_schemas"]["B"]["tier1"] = []
    with pytest.raises(AuditCopyError, match="not written as a mapping"):
        add_step(audit, "T1:B", FILTER_V, WHY)
    audit.recipe["data_schemas"]["B"]["tier1"] = {"steps": "x"}
    with pytest.raises(AuditCopyError, match="not written as a mapping"):
        add_step(audit, "T1:B", FILTER_V, WHY)
    assert audit.created == 0


def test_the_reason_is_written_as_the_comment_of_the_step(base):
    """MUTATION C4: a reason that is not written would be lost from the keys, the checker, the run and the export."""
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, "excluded: poor quality")
    step = audit_of(audit.recipe, "A", "tier1")[0]
    assert step["comment"] == "excluded: poor quality" and "audit_comment" not in step


# =====================================================================================================================
# remove_step
# =====================================================================================================================


def test_removing_the_only_step_of_a_created_tier_gives_the_original_back_exactly(base):
    audit = start(base)
    add_step(audit, "T3:p", FILTER_V, WHY)
    add_step(audit, "T2:A", FILTER_V, WHY)
    assert audit.recipe != base
    remove_step(audit, ID1)
    remove_step(audit, ID2)
    assert audit.recipe == base


def test_removing_one_of_two_steps_keeps_the_other_in_its_tier(base):
    audit = start(base)
    add_step(audit, "T1:B", FILTER_V, WHY)
    add_step(audit, "T1:B", DROP_V, WHY)
    remove_step(audit, ID1)
    assert audit_of(audit.recipe, "B", "tier1") == [written(DROP_V, ID2)]


def test_any_audit_step_can_be_removed_the_first_a_middle_one_or_the_last(base):
    """The one undo control (D-0314): the user picks any step, no 'remove last' only."""
    for removed in (ID1, ID2, ID3):
        audit = start(base)
        for place in ("T1:A", "T1:A", "T1:A"):
            add_step(audit, place, FILTER_V, WHY)
        remove_step(audit, removed)
        assert [s["id"] for s in audit_of(audit.recipe, "A", "tier1")] == [i for i in (ID1, ID2, ID3) if i != removed]
        assert steps_of(audit.recipe, "A", "tier1") == steps_of(base, "A", "tier1")


def test_the_tier_1_of_a_table_is_never_removed_even_when_the_copy_made_its_only_step(base):
    audit = start(base)
    add_step(audit, "T1:B", FILTER_V, WHY)
    remove_step(audit, ID1)
    assert audit.recipe["data_schemas"]["B"]["tier1"] == {"steps": []}


def test_an_original_step_cannot_be_removed(base, snapshot):
    """MUTATION C2: a remove that takes any step would take the original step (shown by the first case)."""
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    keep = copy.deepcopy(audit.recipe)
    for refused in ("polars_drop", "modif_filter", "T1:A", "0", "1", "", None, "audit_1", "audit_deadbeef_7"):
        with pytest.raises(AuditCopyError):
            remove_step(audit, refused)
    assert audit.recipe == keep and steps_of(audit.recipe, "A", "tier1")[0] == {"action": "polars_drop", "columns": ["nothing_here"]}
    assert base == snapshot


def test_removing_an_id_that_no_step_has_says_so(base):
    with pytest.raises(AuditCopyError, match="No audit step of the copy has the id"):
        remove_step(start(base), ID1)


def test_an_empty_tier_that_the_original_wrote_stays_after_an_add_and_a_remove():
    """The original wrote `tier2: {steps: []}`; the copy adds a step and takes it out: the tier is still there, exactly as before the add. A tier the add
    created goes. A tier with an engine written is never removed."""
    raw = original()
    raw["data_schemas"]["A"]["tier2"] = {"steps": []}
    raw["data_schemas"]["B"]["tier2"] = {"data_engine": "python-polars", "steps": []}
    audit = start(raw)
    before = copy.deepcopy(audit.recipe)
    add_step(audit, "T2:A", FILTER_V, WHY)
    remove_step(audit, ID1)
    assert audit.recipe["data_schemas"]["A"]["tier2"] == {"steps": []}
    assert audit.recipe == before and integrity_errors(audit.recipe, raw) == []
    assert audit.recipe["data_schemas"]["B"]["tier2"] == {"data_engine": "python-polars", "steps": []}


def _every_place(raw: dict) -> list:
    """Every place of the recipe where `add_step` accepts a step (found by trying on a copy)."""
    found = []
    for place, _, _, _ in _holders(raw):
        try:
            add_step(start(raw), place, FILTER_V, WHY)
        except AuditCopyError:
            continue
        found.append(place)
    return found


def _written_empty_tiers(raw: dict) -> dict:
    """The recipe with an empty `{steps: []}` written for every tier2 and tier3 that is absent."""
    out = copy.deepcopy(raw)
    for _, tier, _, body in _holders(out):
        if tier in ("tier2", "tier3") and tier not in body:
            body[tier] = {"steps": []}
    return out


@pytest.mark.parametrize("variant", ["as written", "every empty tier written"])
def test_add_then_remove_gives_back_exactly_the_copy_for_every_place(variant):
    """MUTATION F3: a remove that deletes every empty tier2 or tier3 fails the variant in which the original wrote them."""
    raw = original() if variant == "as written" else _written_empty_tiers(original())
    places = _every_place(raw)
    assert {"T1:A", "T2:A", "T3:p", "T1:AB"} <= set(places) and len(places) >= 6
    for place in places:
        audit = start(raw)
        before = copy.deepcopy(audit.recipe)
        add_step(audit, place, FILTER_V, WHY)
        assert audit.recipe != before, place
        remove_step(audit, ID1)
        assert audit.recipe == before, place
        assert integrity_errors(audit.recipe, raw) == [], place


def test_the_copy_minus_its_audit_steps_equals_the_original_also_where_the_audit_created_the_tier():
    """An absent tier and a created tier that holds only an empty `steps` are the same for the integrity check: the engine runs nothing for either."""
    raw = original()
    place = next(p for p in _every_place(raw) if p.startswith("T2:") and "tier2" not in dict((pl, b) for pl, _, _, b in _holders(raw))[p])
    audit = start(raw)
    add_step(audit, place, FILTER_V, WHY)
    stripped = without_audit_steps(audit.recipe)
    assert all_audit_steps(stripped) == [] and stripped != raw, "an empty created tier stays in the stripped copy"
    _, name = place.split(":")
    assert (stripped["data_schemas"].get(name) or stripped["joins"][name])["tier2"] == {"steps": []}
    assert integrity_errors(audit.recipe, raw) == []


# =====================================================================================================================
# all_audit_steps, without_audit_steps, with_audit_steps
# =====================================================================================================================


def test_audit_steps_are_in_a_fixed_order_each_with_its_place(base):
    audit = start(base)
    add_step(audit, "T3:q", DROP_V, WHY)
    add_step(audit, "T2:AB", FILTER_V, WHY)
    add_step(audit, "T1:B", FILTER_W, WHY)
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step(audit, "T1:A", DROP_V, WHY)
    found = all_audit_steps(audit.recipe)
    assert [(m.place, m.step_id) for m in found] == [("T1:A", ID4), ("T1:A", "audit_%s_5" % AUD), ("T1:B", ID3), ("T2:AB", ID2), ("T3:q", ID1)]
    assert found[0].step == written(FILTER_V, ID4)


def test_without_audit_steps_leaves_no_audit_step_and_changes_nothing_else(base, snapshot):
    """MUTATION C1: a strip that leaves an audit step is caught here."""
    audit = start(base)
    add_step(audit, "T1:B", FILTER_V, WHY)
    add_step(audit, "T1:AB", DROP_V, WHY)
    add_step(audit, "T3:p", DROP_V, WHY)
    keep = copy.deepcopy(audit.recipe)
    stripped = without_audit_steps(audit.recipe)
    assert audit.recipe == keep, "the argument is not changed"
    assert all_audit_steps(stripped) == []
    assert not recipe_tiers.audit_step_places(stripped)
    assert stripped["data_schemas"]["B"]["tier1"] == {"steps": []}
    assert stripped["joins"]["AB"]["tier1"] == snapshot["joins"]["AB"]["tier1"]
    assert stripped["info"] == snapshot["info"] and stripped["data_schemas"]["A"] == snapshot["data_schemas"]["A"]
    assert without_audit_steps(base) == snapshot, "an original has nothing to strip"


def test_with_audit_steps_puts_the_steps_as_written_into_a_copy_of_the_original(base, snapshot):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, "r1")
    add_step(audit, "T3:p", DROP_V, "r2")
    add_step(audit, "T1:A", FILTER_W, "r3")
    found = all_audit_steps(audit.recipe)
    rebuilt = with_audit_steps(base, found[:2])
    assert [m.step_id for m in all_audit_steps(rebuilt)] == [found[0].step_id, found[1].step_id]
    assert with_audit_steps(base, found) == audit.recipe, "all of them gives the copy back"
    assert base == snapshot
    audit_of(rebuilt, "A", "tier1")[0]["value"] = "changed"
    assert found[0].step["value"] == "1", "the steps are copied"


# =====================================================================================================================
# integrity_errors
# =====================================================================================================================


def test_a_copy_with_no_step_and_a_copy_with_steps_added_properly_are_sound(base):
    audit = start(base)
    assert integrity_errors(audit.recipe, base) == []
    add_step(audit, "T1:A", FILTER_V, WHY)
    add_step(audit, "T1:AB", DROP_V, WHY)
    add_step(audit, "T2:AB", FILTER_V, WHY)
    add_step(audit, "T3:p", FILTER_V, WHY)
    assert integrity_errors(audit.recipe, base) == []


def test_a_changed_original_step_is_named(base):
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"]["steps"][0]["columns"] = ["other"]
    errors = integrity_errors(audit.recipe, base)
    assert len(errors) == 1 and "Original step 1 of data_schemas.A.tier1.steps was changed" in errors[0]


def test_a_removed_original_step_is_named(base):
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"]["steps"].clear()
    errors = integrity_errors(audit.recipe, base)
    assert len(errors) == 1 and "An original step was removed from data_schemas.A.tier1.steps" in errors[0]


def test_an_original_step_that_was_given_an_audit_id_is_a_removed_original_step(base):
    """With one list, the mark of an audit step is its id: an original step that is given one is no longer the original's, and it is named."""
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"]["steps"][0].update(id=ID1, comment=WHY)
    errors = integrity_errors(audit.recipe, base)
    assert any("An original step was removed from data_schemas.A.tier1.steps" in e for e in errors), errors


def test_a_reordered_original_list_is_named():
    raw = original()
    raw["data_schemas"]["B"]["tier1"]["steps"] = [DROP_V, FILTER_W]
    audit = start(raw)
    audit.recipe["data_schemas"]["B"]["tier1"]["steps"].reverse()
    errors = integrity_errors(audit.recipe, raw)
    assert len(errors) == 1 and "The original steps of data_schemas.B.tier1.steps were reordered" in errors[0]


def test_a_step_added_to_the_copy_with_no_audit_id_is_named(base):
    audit = start(base)
    audit.recipe["data_schemas"]["B"]["tier1"]["steps"].append(DROP_V)
    errors = integrity_errors(audit.recipe, base)
    assert len(errors) == 1 and "not an audit step was added to data_schemas.B.tier1.steps" in errors[0]


def test_an_audit_step_with_no_reason_or_an_action_not_allowed_is_named(base):
    audit = start(base)
    put_audit(audit.recipe, "A", "tier1",
              {**FILTER_V, "id": ID1},                                                # no reason
              {**FILTER_V, "id": ID2, "comment": "  "},                               # empty reason
              {**FILTER_V, "id": ID3, "comment": 5},                                  # the reason is not text
              {"action": "polars_sort", "by": ["v"], "id": ID4, "comment": WHY})      # not an audit action
    errors = integrity_errors(audit.recipe, base)
    assert any("step 2 of T1:A (" + ID1 + ") has no reason" in e for e in errors), errors
    assert any("step 3 of T1:A (" + ID2 + ") has no reason" in e for e in errors), errors
    assert any("step 4 of T1:A (" + ID3 + ") has no reason" in e for e in errors), errors
    assert any("step 5 of T1:A (" + ID4 + ") is 'polars_sort'" in e for e in errors), errors


def test_a_key_changed_added_or_removed_anywhere_else_is_named(base):
    audit = start(base)
    audit.recipe["info"]["ui_label"] = "other"
    audit.recipe["data_schemas"]["A"]["strip"] = False
    del audit.recipe["data_schemas"]["A"]["null_values"]
    audit.recipe["joins"]["AB"]["labels"] = {"v": "Value", "w": "W"}
    audit.recipe["extra"] = 1
    errors = integrity_errors(audit.recipe, base)
    assert any("info.ui_label was changed" in e for e in errors)
    assert any("data_schemas.A.strip was changed" in e for e in errors)
    assert any("data_schemas.A.null_values was removed from the copy" in e for e in errors)
    assert any("joins.AB.labels" in e for e in errors)
    assert any("extra was added to the copy outside the audit steps" in e for e in errors)


def test_a_table_added_or_removed_in_the_copy_is_named(base):
    audit = start(base)
    del audit.recipe["data_schemas"]["B"]
    audit.recipe["data_schemas"]["C"] = copy.deepcopy(base["data_schemas"]["B"])
    errors = integrity_errors(audit.recipe, base)
    assert any("data_schemas.B was removed from the copy" in e for e in errors)
    assert any("data_schemas.C was added to the copy" in e for e in errors)


def test_an_id_used_twice_in_a_copy_is_named(base):
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, WHY)
    put_audit(audit.recipe, "B", "tier1", written(DROP_V, ID1))
    errors = integrity_errors(audit.recipe, base)
    assert any(f"The id {ID1} is used twice (T1:A and T1:B)" in e for e in errors)


def test_an_original_that_already_holds_audit_steps_is_not_an_original(base):
    held = start(base)
    add_step(held, "T1:A", FILTER_V, WHY)
    errors = integrity_errors(held.recipe, held.recipe)
    assert any("The original recipe already holds audit steps (steps with an audit id) at data_schemas.A.tier1" in e for e in errors)


def test_an_audit_step_where_no_tier_reads_it_is_named_in_plain_words(base):
    """A tier 3 of a table or a join, a tier 1 or tier 2 of a plot: nothing runs those steps, so it is said, not left to show as 'a tier was added'."""
    audit = start(base)
    put_audit(audit.recipe, "B", "tier3", written(FILTER_V, ID1))
    plot = audit.recipe["analysis_groups"]["g"]["plots"]["q"]
    plot["tier1"] = {"steps": [written(FILTER_V, ID2)]}
    errors = integrity_errors(audit.recipe, base)
    assert any("An audit step is written at B.tier3, where no tier reads it (a table or a join has no tier 3)" in e for e in errors), errors
    assert any("An audit step is written at plot q.tier1, where no tier reads it (a plot has a tier 3 only)" in e for e in errors), errors


def test_the_metadata_table_is_not_a_place_for_an_audit_step():
    raw = original()
    raw["metadata_schema"] = copy.deepcopy(raw["data_schemas"]["B"])
    with pytest.raises(AuditCopyError, match="metadata table is not a place"):
        add_step(start(raw), "T1:metadata_schema", FILTER_V, WHY)
    forged = copy.deepcopy(raw)
    forged["metadata_schema"]["tier1"]["steps"].append(written(FILTER_V, ID1))
    assert any("metadata table is not a place" in e for e in integrity_errors(forged, raw))


def test_a_key_drop_the_rule_refuses_is_refused_by_the_copy_and_named_by_the_integrity_check(base):
    """The rule of a key drop (utils.key_drop) is asked where the app writes an audit step and where it judges a copy: the checker no longer judges it."""
    raw = original()
    raw["data_schemas"]["B"]["tier1"]["steps"] = []
    audit = start(raw)
    with pytest.raises(AuditCopyError, match="id"):
        add_step(audit, "T1:B", {"action": "polars_drop", "columns": ["id"]}, WHY)
    assert audit.recipe == raw and audit.created == 0
    forged = start(raw)
    put_audit(forged.recipe, "B", "tier1", written({"action": "polars_drop", "columns": ["id"]}, ID1))
    assert any("id" in e and ID1 in e for e in integrity_errors(forged.recipe, raw)), integrity_errors(forged.recipe, raw)


# -- the removed two-list form (D-1280): refused with the new form named, never read ----------------------------------------------------------

def test_a_copy_or_an_original_that_holds_the_removed_second_list_is_refused_with_the_new_form_named(base):
    for which in ("copy", "original"):
        copy_ = start(base)
        target = copy_.recipe if which == "copy" else copy.deepcopy(base)
        target["data_schemas"]["A"]["tier1"][OLD_AUDIT_LIST] = []          # even an empty list
        errors = integrity_errors(target, base) if which == "copy" else integrity_errors(copy_.recipe, target)
        assert any(OLD_AUDIT_LIST in e and "data_schemas.A.tier1" in e and "plain step" in e and "comment" in e for e in errors), (which, errors)


def test_a_step_of_the_old_form_is_not_listed_as_an_audit_step(base):
    """The old list is not read as audit steps and its steps do not run: it is refused, never silently skipped."""
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"][OLD_AUDIT_LIST] = [{**FILTER_V, "id": ID1, OLD_AUDIT_REASON: WHY}]
    assert all_audit_steps(audit.recipe) == [] and step_list(audit.recipe["data_schemas"]["A"], "tier1") == steps_of(base, "A", "tier1")
    assert integrity_errors(audit.recipe, base), "and it is refused"


# =====================================================================================================================
# The checker
# =====================================================================================================================


def test_the_original_passes_run_and_a_copy_with_steps_passes_audit_but_a_plain_run_refuses_the_audit_id(base):
    assert check_recipe(base, "run", catalogs=CATALOGS).errors == []
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, "a reason")
    add_step(audit, "T1:AB", DROP_V, WHY)
    add_step(audit, "T2:AB", FILTER_V, WHY)
    add_step(audit, "T2:A", FILTER_V, WHY)
    add_step(audit, "T3:p", FILTER_V, "why")
    assert [p for p in check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors] == []
    for profile in ("run", "build", "gallery"):
        problems = [p for p in check_recipe(audit.recipe, profile, catalogs=CATALOGS).errors if p.code == "AU05"]
        assert len(problems) == 5 and all("only inside a session" in p.message for p in problems), (profile, problems)
    assert check_recipe(start(base).recipe, "audit", catalogs=CATALOGS).errors == []


def test_a_copy_that_names_its_original_is_refused_by_the_profile_run_and_accepted_by_the_profile_audit(base):
    """D-1290 (it replaces the test that let the exported audit recipe pass `run`): `info.audit_of` and the audit steps belong to a session; the recipes folder (`run`) refuses both."""
    audit = start(base)
    add_step(audit, "T1:A", FILTER_V, "a reason")
    audit.recipe["info"]["audit_of"] = "other_recipe"
    assert [p for p in check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors] == []
    assert sorted(p.path for p in check_recipe(audit.recipe, "run", catalogs=CATALOGS).errors if p.code == "AU05") == ["data_schemas.A.tier1.steps[2].id", "info.audit_of"]


def test_an_audit_step_is_judged_like_any_step_against_its_action(base):
    """The parameters of an audit step are checked as for every step (here a parameter that `modif_filter` does not have)."""
    audit = start(base)
    add_step(audit, "T1:A", {**FILTER_V, "nonsense": 1}, WHY)
    assert any(p.code == "ST03" and p.path.endswith("steps[2].nonsense") for p in check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors)


def test_the_removed_second_list_and_the_old_reason_key_are_refused_by_the_checker_in_every_profile(base):
    audit = start(base)
    audit.recipe["data_schemas"]["A"]["tier1"][OLD_AUDIT_LIST] = [{**FILTER_V, "id": ID1, OLD_AUDIT_REASON: WHY}]
    for profile in ("run", "build", "audit", "gallery"):
        found = [p for p in check_recipe(audit.recipe, profile, catalogs=CATALOGS).errors if p.path == "data_schemas.A.tier1.audit_steps"]
        assert len(found) == 1 and "plain step" in found[0].fix, profile
    old_reason = start(base)
    add_step(old_reason, "T1:A", FILTER_V, WHY)
    audit_of(old_reason.recipe, "A", "tier1")[0][OLD_AUDIT_REASON] = "x"
    assert any(p.code == "ST03" and p.path.endswith(OLD_AUDIT_REASON) and "comment" in p.fix for p in check_recipe(old_reason.recipe, "audit", catalogs=CATALOGS).errors)


def test_a_tier_2_step_of_a_table_no_plot_reads_fails_the_checker_so_it_is_refused_before(base):
    audit = start(base)
    audit.recipe["data_schemas"]["B"]["tier2"] = {"steps": [written(FILTER_V, ID1)]}
    assert any(p.code == "S07" for p in check_recipe(audit.recipe, "audit", catalogs=CATALOGS).errors)
    with pytest.raises(AuditCopyError, match="No plot reads 'B'"):
        add_step(start(base), "T2:B", FILTER_V, WHY)


def test_a_copy_with_an_audit_step_before_an_own_step_is_not_sound_and_one_after_is(base):
    """D-1294: the app writes an audit step after every own step; a hand-made file with one before an own step is refused."""
    raw = original()
    raw["data_schemas"]["B"]["tier1"]["steps"] = [DROP_V]
    after = copy.deepcopy(raw)
    put_audit(after, "B", "tier1", written(FILTER_V, ID1))
    assert integrity_errors(after, raw) == []
    before = copy.deepcopy(raw)
    before["data_schemas"]["B"]["tier1"]["steps"] = [written(FILTER_V, ID1), DROP_V]
    errors = integrity_errors(before, raw)
    assert any("stands before one of the recipe's own steps" in line and ID1 in line for line in errors), errors
