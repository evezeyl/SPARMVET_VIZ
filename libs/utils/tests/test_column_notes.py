"""Explanations of columns (D-2016, D-2017, D-2019; item 649): the two keys, their checks, where a column comes from, the lines said of it, and that the texts change no key of a stored table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_column_notes.py -q
"""
from copy import deepcopy

import pytest

from utils.column_notes import FROM_DATA, column_notes
from utils.recipe_check import check_recipe
from utils.recipe_uses import RecipeUses
from utils.step_texts import column_texts, without_recipe_step_texts
from utils.table_keys import table_definition_for_key, tier1_material


def _field(kind="String", **extra):
    return {"type": kind, **extra}


def _recipe() -> dict:
    """A table `a` of two columns (one under another header in the file), a table `b`, a step that makes `high`, a step that changes it, a rename, and a join."""
    a = {"ui_label": "Lab results", "input_fields": {"sample_id": _field(is_entity_id=True), "identity": _field("Float64", original_name="Identity (%)", description="Percent of identical bases.")},
         "tier1": {"steps": [
             {"action": "polars_with_columns", "named_exprs": {"high": "pl.col('identity') > 90"}, "column_descriptions": {"high": "A hit above 90."}},
             {"action": "polars_with_columns", "named_exprs": {"high": "pl.col('high') & pl.col('identity').is_not_null()"}},
             {"action": "polars_rename", "mapping": {"identity": "ident"}}]}}
    b = {"ui_label": "Sites", "input_fields": {"sample_id": _field(is_entity_id=True), "site": _field(description="Where it was taken.")}, "tier1": {"steps": []}}
    return {"data_schemas": {"a": a, "b": b},
            "joins": {"j": {"ui_label": "Both", "from": ["a", "b"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "b", "on": "sample_id", "how": "left"}]}}}}


def test_a_column_of_a_file_says_its_explanation_the_file_and_its_header():
    notes = column_notes(_recipe())
    assert notes["DS:a"]["identity"] == ["Percent of identical bases.", "From the file of Lab results.", 'In the file: "Identity (%)"']
    assert notes["DS:a"]["sample_id"] == ["From the file of Lab results."], "no text written, no header of its own"
    assert notes["DS:b"]["site"][0] == "Where it was taken."


def test_the_text_follows_a_rename_and_a_join():
    notes = column_notes(_recipe())
    assert notes["T1:a"]["ident"][:3] == ["Percent of identical bases.", "From the file of Lab results.", 'In the file: "Identity (%)"']
    joined = notes["T1:j"]
    assert joined["ident"][0] == "Percent of identical bases." and joined["site"][0] == "Where it was taken."


def test_a_made_column_says_its_step_and_an_explanation_older_than_a_change_says_so():
    lines = column_notes(_recipe())["T1:a"]["high"]
    assert lines[0] == "A hit above 90."
    assert lines[1].startswith("This explanation was written before the column was changed by step 2 of ")
    assert lines[2].startswith("Made in step 1 of ")


def test_a_newer_explanation_replaces_the_older_one_and_nothing_is_said_of_the_older():
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"][1]["column_descriptions"] = {"high": "Above 90 and known."}
    lines = column_notes(raw)["T1:a"]["high"]
    assert lines[0] == "Above 90 and known." and not any("written before" in line for line in lines)


def test_columns_named_by_the_data_say_so():
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"] = [{"action": "polars_pivot", "on": "identity", "index": "sample_id", "values": "identity", "aggregate_function": "len"}]
    raw["joins"] = {}
    uses = RecipeUses(raw, ())
    assert uses.origin("T1:a", "95.0").from_data and not uses.origin("T1:a", "sample_id").from_data
    assert uses.origin("T1:a", "sample_id").events[0].kind == "source"


def test_no_text_and_no_recipe_graph_give_no_explanation():
    assert column_notes({"data_schemas": {}}) == {}
    assert column_notes({"data_schemas": {"a": {"input_fields": {}, "tier1": {"steps": []}}}}) == {}
    assert column_notes({"joins": {"j": {"from": ["missing"], "tier1": {"steps": []}}}}) == {}


def test_the_texts_are_in_no_key_of_a_stored_table_and_a_column_named_description_stays():
    raw = _recipe()
    raw["data_schemas"]["b"]["input_fields"]["description"] = _field()
    changed = deepcopy(raw)
    changed["data_schemas"]["a"]["input_fields"]["identity"]["description"] = "Another."
    changed["data_schemas"]["a"]["tier1"]["steps"][0]["column_descriptions"] = {"high": "Another."}
    for table in ("a", "b"):
        assert table_definition_for_key(raw["data_schemas"][table]) == table_definition_for_key(changed["data_schemas"][table])
    assert tier1_material(raw) == tier1_material(changed)
    assert without_recipe_step_texts(raw) == without_recipe_step_texts(changed)
    assert "description" in without_recipe_step_texts(raw)["data_schemas"]["b"]["input_fields"]
    assert column_texts(raw) != column_texts(changed)


def test_the_texts_of_the_recipe_by_place():
    assert column_texts(_recipe()) == {"T1:a": [("identity", "Percent of identical bases."), ("high", "A hit above 90.")], "T1:b": [("site", "Where it was taken.")]}


def _codes(raw) -> list:
    return [(p.code, p.severity, p.path.rsplit(".", 1)[-1]) for p in check_recipe(raw).problems if p.code in ("FD01", "FD09", "ST08", "ST26", "ST27")]


def test_the_check_takes_the_two_keys():
    assert _codes(_recipe()) == []


@pytest.mark.parametrize("value", ["", "  ", 3, None])
def test_an_explanation_of_a_column_of_a_file_is_a_text(value):
    raw = _recipe()
    raw["data_schemas"]["a"]["input_fields"]["identity"]["description"] = value
    assert ("FD09", "E", "description") in _codes(raw)


@pytest.mark.parametrize("value", [{}, [], "text", {"high": ""}, {"high": 2}])
def test_explanations_of_a_step_are_a_mapping_of_texts(value):
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"][0]["column_descriptions"] = value
    assert ("ST26", "E", "column_descriptions") in _codes(raw)


def test_an_explanation_of_a_column_the_step_neither_makes_nor_changes_is_an_advice():
    raw = _recipe()
    steps = raw["data_schemas"]["a"]["tier1"]["steps"]
    steps[0]["column_descriptions"] = {"high": "A hit.", "identity": "Not changed here.", "nothing": "No such column."}
    assert [c for c in _codes(raw) if c[0] == "ST27"] == [("ST27", "A", "identity"), ("ST27", "A", "nothing")]
    paths = {p.path for p in check_recipe(raw).problems if p.code == "ST27"}
    assert all(".steps[1].column_descriptions." in path for path in paths), f"steps are counted from 1: {paths}"


def test_a_cast_and_a_join_change_the_columns_they_explain():
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"].append({"action": "polars_cast", "columns": ["ident"], "dtype": "Float32", "column_descriptions": {"ident": "As a small number."}})
    raw["joins"]["j"]["tier1"]["steps"][0]["column_descriptions"] = {"site": "Brought by the join."}
    assert _codes(raw) == []


def test_nothing_is_said_of_a_column_after_a_step_the_app_cannot_follow():
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"] = [{"action": "polars_unnest", "columns": "identity", "column_descriptions": {"anything": "From the data."}}]
    raw["joins"] = {}
    assert not [c for c in _codes(raw) if c[0] == "ST27"]


def test_a_column_changed_with_no_explanation_says_so():
    raw = _recipe()
    raw["data_schemas"]["a"]["tier1"]["steps"] = [{"action": "polars_cast", "columns": ["identity"], "dtype": "Float32"}]
    raw["joins"] = {}
    lines = column_notes(raw)["T1:a"]["identity"]
    assert lines[1].startswith("This explanation was written before the column was changed by step 1 of "), lines
    del raw["data_schemas"]["a"]["input_fields"]["identity"]["description"]
    lines = column_notes(raw)["T1:a"]["identity"]
    assert lines[0] == "From the file of Lab results." and lines[-1].startswith("Changed by step 1 of "), lines


def test_two_columns_that_swap_their_names_are_both_changed_by_the_rename_and_keep_their_texts():
    raw = _recipe()
    steps = [{"action": "polars_rename", "mapping": {"identity": "sample_id", "sample_id": "identity"}, "column_descriptions": {}}]
    raw["data_schemas"]["a"]["tier1"]["steps"] = steps
    raw["joins"] = {}
    uses = RecipeUses(raw, ())
    assert uses.changed_by("T1:a", 0) == {"identity", "sample_id"}
    assert column_notes(raw)["T1:a"]["sample_id"][0] == "Percent of identical bases."
    steps[0]["column_descriptions"] = {"identity": "Was the sample.", "sample_id": "Was the identity."}
    assert not [c for c in _codes(raw) if c[0] == "ST27"]


def _two(how, **join):
    """Tables `l` and `r` whose columns all have a text of their own, joined."""
    def table(label, key, other):
        return {"ui_label": label, "input_fields": {key: _field(description=f"{label} {key}."), other: _field(description=f"{label} {other}.")}, "tier1": {"steps": []}}
    keys = {"left_on": "id", "right_on": "code"} if join.pop("other_names", False) else {"on": "id"}
    step = {"action": "polars_join", "right_ingredient": "r", "how": how, "maintain_order": "left", **keys, **join}
    return {"data_schemas": {"l": table("Left", "id", "value"), "r": table("Right", "code" if "left_on" in keys else "id", "value")},
            "joins": {"j": {"from": ["l", "r"], "tier1": {"steps": [step]}}}}


def _first(raw) -> dict:
    return {column: lines[0] for column, lines in column_notes(raw)["T1:j"].items()}


@pytest.mark.parametrize("how", ["left", "inner"])
def test_a_column_that_holds_the_data_of_the_left_table_shows_its_text(how):
    assert _first(_two(how)) == {"id": "Left id.", "value": "Left value.", "value_right": "Right value."}
    assert _first(_two(how, other_names=True)) == {"id": "Left id.", "value": "Left value.", "value_right": "Right value."}
    kept = _first(_two(how, other_names=True, coalesce=False))
    assert kept["id"] == "Left id." and kept["code"] == "Right code."
    assert not any("Right" in line for line in column_notes(_two(how))["T1:j"]["id"])


def test_a_right_join_gives_the_key_of_the_right_table():
    assert _first(_two("right")) == {"value": "Left value.", "id": "Right id.", "value_right": "Right value."}


def test_a_full_join_that_merges_its_keys_shows_both_named_by_table():
    lines = column_notes(_two("full", coalesce=True))["T1:j"]["id"]
    assert lines == ["Left: Left id.", "Left: From the file of Left.", "Right: Right id.", "Right: From the file of Right."]
    apart = _first(_two("full"))
    assert apart["id"] == "Left id." and apart["id_right"] == "Right id."


def test_an_explanation_written_on_the_join_replaces_both():
    raw = _two("full", coalesce=True, column_descriptions={"id": "The id of either table."})
    assert column_notes(raw)["T1:j"]["id"] == ["The id of either table."]


def test_nothing_is_said_of_a_joined_column_the_left_table_may_hold_under_the_same_name():
    raw = _two("left")
    del raw["data_schemas"]["l"]["input_fields"]
    notes = column_notes(raw)["T1:j"]
    assert "value" not in notes, "the left table may hold a column `value`: then this one is the left's and the right's is value_right"


def _one_step(step: dict) -> dict:
    a = {"ui_label": "A", "input_fields": {"sample_id": _field(is_entity_id=True), "score": _field("Int64", description="Points, 1 is the weakest."),
                                           "g": _field(description="The group.")}, "tier1": {"steps": [step]}}
    return column_notes({"data_schemas": {"a": a}}).get("T1:a", {})


@pytest.mark.parametrize("step, column", [
    ({"action": "polars_describe"}, "score"),
    ({"action": "polars_count"}, "score"),
    ({"action": "polars_null_count"}, "score"),
    ({"action": "polars_std"}, "score"),
    ({"action": "polars_var"}, "score"),
    ({"action": "polars_rank", "columns": ["score"]}, "score"),
    ({"action": "polars_cum_count", "columns": ["score"]}, "score"),
    ({"action": "polars_unpivot", "on": ["score"], "index": ["sample_id"], "value_name": "g"}, "g"),
    ({"action": "polars_unpivot", "on": ["g"], "index": ["sample_id"], "variable_name": "score"}, "score"),
], ids=lambda v: v["action"] if isinstance(v, dict) else v)
def test_an_old_name_with_another_meaning_says_nothing_of_the_old(step, column):
    assert column not in _one_step(step)


def test_a_new_explanation_on_the_step_that_gives_another_meaning_is_said():
    lines = _one_step({"action": "polars_count", "column_descriptions": {"score": "Number of lines with points."}})["score"]
    assert lines == ["Number of lines with points."]


def test_a_sum_keeps_the_explanation_and_says_it_was_changed():
    lines = _one_step({"action": "polars_sum"})["score"]
    assert lines[0] == "Points, 1 is the weakest." and lines[1].startswith("This explanation was written before")


def test_a_rank_into_a_new_column_keeps_what_is_said_of_the_source():
    assert _one_step({"action": "polars_rank", "columns": ["score"], "target_column": "place"})["score"][0] == "Points, 1 is the weakest."
