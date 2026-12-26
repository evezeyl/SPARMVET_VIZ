"""The heading and sentence of a group of steps (item 579): groups, checker codes, keys of the stored tables."""
import copy

import pytest

from utils.recipe_check import check_recipe
from utils.step_texts import recipe_texts, step_groups, without_step_texts
from utils.table_keys import canonical_hash, place_key, table_definition_for_key

STEPS = [{"action": "polars_drop", "columns": ["x"], "ui_label": "Keep the good hits", "description": "A sentence."},
         {"action": "polars_unique", "subset": ["a"], "keep": "first", "maintain_order": True}]

RECIPE = {
    "info": {"ui_label": "t"},
    "data_schemas": {"a": {"source": {}, "input_fields": {"id": {"type": "String", "is_entity_id": True}, "n": {"type": "Int64"}},
                           "tier1": {"steps": [{"action": "polars_drop", "columns": ["n"]}]},
                           "tier2": {"named": {"ui_label": "N", "from": "a", "steps": [{"action": "polars_unique", "subset": ["id"], "keep": "first", "maintain_order": True}]}}}},
}


def _with(recipe, where, **texts):
    out = copy.deepcopy(recipe)
    steps = out["data_schemas"]["a"]["tier1"]["steps"] if where == "tier1" else out["data_schemas"]["a"]["tier2"]["named"]["steps"]
    steps[0].update(texts)
    return out


def test_groups_run_from_a_heading_to_the_next_and_loose_steps_stand_alone():
    steps = [{"action": "a"}, {"action": "b"}, {"action": "c", "ui_label": "One"}, {"action": "d"}, {"action": "e", "ui_label": "Two", "description": "why"}]
    assert [(g.heading, g.sentence, g.start, g.end) for g in step_groups(steps)] == [("", "", 0, 1), ("", "", 1, 2), ("One", "", 2, 4), ("Two", "why", 4, 5)]
    assert step_groups([]) == []


def test_without_step_texts_keeps_every_other_key():
    assert without_step_texts(STEPS)[0] == {"action": "polars_drop", "columns": ["x"]}
    assert without_step_texts(STEPS)[1] == STEPS[1]
    assert STEPS[0]["ui_label"]      # the input is not changed
    assert without_step_texts(None) is None


@pytest.mark.parametrize("where", ["tier1", "tier2"])
def test_a_changed_text_changes_no_key(where):
    plain, a, b = RECIPE, _with(RECIPE, where, ui_label="One", description="first"), _with(RECIPE, where, ui_label="Two", description="second")
    assert table_definition_for_key(plain["data_schemas"]["a"]) == table_definition_for_key(a["data_schemas"]["a"]) == table_definition_for_key(b["data_schemas"]["a"])
    assert place_key(plain, "named", "p") == place_key(a, "named", "p") == place_key(b, "named", "p")
    assert canonical_hash(table_definition_for_key(a["data_schemas"]["a"])) == canonical_hash(table_definition_for_key(b["data_schemas"]["a"]))


def test_a_comment_still_changes_the_key_of_a_named_place():
    assert place_key(RECIPE, "named", "p") != place_key(_with(RECIPE, "tier2", comment="x"), "named", "p")


def _codes(recipe, profile="run"):
    return sorted({(p.code, p.path.rsplit(".", 1)[-1]) for p in check_recipe(recipe, profile=profile).problems if p.code.startswith(("ST2", "ST08"))})


def test_the_checker_judges_the_two_texts():
    assert _codes(_with(RECIPE, "tier1", ui_label="H", description="s")) == []
    assert _codes(_with(RECIPE, "tier1", ui_label="  ")) == [("ST24", "ui_label")]
    assert _codes(_with(RECIPE, "tier1", ui_label="H", description=3)) == [("ST24", "description")]
    assert _codes(_with(RECIPE, "tier1", description="s")) == [("ST25", "description")]


def test_an_audit_step_holds_no_heading():
    recipe = _with(RECIPE, "tier1", id="audit_0123abcd_1", comment="why", ui_label="H")
    recipe["data_schemas"]["a"]["tier1"]["steps"][0].update(action="polars_drop")
    assert ("ST08", "ui_label") in _codes(recipe, "audit")


def test_recipe_texts_lists_the_headed_groups_by_place():
    assert recipe_texts(RECIPE) == {}
    both = _with(_with(RECIPE, "tier1", ui_label="H1", description="s1"), "tier2", ui_label="H2")
    assert recipe_texts(both) == {"T1:a": [("H1", "s1")], "T2:named": [("H2", "")]}
