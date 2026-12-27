"""The two removed keys (item 646): the `ui_label` of an input field and the `labels` of a joined table. Every profile refuses them with a line that says what to
write instead, and nothing that writes a recipe writes them."""

import pytest

from utils.field_suggest import ColumnSuggestion
from utils.recipe_check import check_recipe
from utils.recipe_factory import minimal_join

from test_recipe_check import valid

FIELD_LINE = "removed; a field has no display name: rename the field key (the file header goes in `original_name`), or write `description`"
JOIN_LINE = "removed; give the column its short name in the step that makes it"


def found(raw, profile):
    return {(p.path, p.fix): p for p in check_recipe(raw, profile=profile).problems if p.severity == "E"}


@pytest.mark.parametrize("profile", ["run", "build", "audit"])
@pytest.mark.parametrize("key", ["ui_label", "label"])
def test_a_field_display_name_is_refused_with_what_to_write(profile, key):
    raw = valid()
    raw["data_schemas"]["A"]["input_fields"]["id"][key] = "Sample"
    problems = found(raw, profile)
    assert (f"data_schemas.A.input_fields.id.{key}", FIELD_LINE) in problems
    assert f"{key} was removed" in problems[(f"data_schemas.A.input_fields.id.{key}", FIELD_LINE)].text()


@pytest.mark.parametrize("profile", ["run", "build", "audit"])
@pytest.mark.parametrize("written", [{"v": "Value"}, {}, None])
def test_the_display_names_of_a_joined_table_are_refused_even_when_empty(profile, written):
    raw = valid()
    raw["joins"]["AB"]["labels"] = written
    assert ("joins.AB.labels", JOIN_LINE) in found(raw, profile)


def test_the_valid_recipe_has_no_refusal_so_the_two_tests_above_see_the_keys():
    assert found(valid(), "run") == {}


def test_the_writers_of_recipes_write_neither_key():
    column = ColumnSuggestion(header="Sample ID", key="sample_id", type="String", reason="text", values=2, missing=0, all_different=True)
    assert column.field() == {"type": "String", "original_name": "Sample ID"}
    assert "labels" not in minimal_join(["A", "B"], [])
    with pytest.raises(TypeError):
        minimal_join(["A", "B"], [], labels={"v": "Value"})
