"""The input-field edits of a table (BP-S11c, design 2.5, D-1153): pre-fill from a data file, change a type, delete a field.

Each is an edit of `utils.recipe_edit`: computed and shown before it is applied (`change_for` writes nothing), written as ONE change
with ONE undo (byte-exact), comments kept.

# @deps
# consumes: libs/utils/src/utils/recipe_edit.py, libs/utils/src/utils/field_suggest.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (2.5)
# @end_deps
"""
import pytest
import yaml

from utils.recipe_edit import (AddKey, EditRefused, Journal, RemoveKey, SetValue, change_for, delete_field, prefill_input_fields,
                               set_field_type)

DATA = "Sample ID\tYear\tCountry\n" + "".join(f"s{i}\t{2000 + i}\tDK\n" for i in range(5))
TABLE = ("data_schemas", "T")


def make(tmp_path, body):
    folder = tmp_path / "r"
    (folder / "r").mkdir(parents=True)
    (folder / "r.yaml").write_text(body)
    (tmp_path / "t.tsv").write_text(DATA)
    return folder / "r.yaml", tmp_path / "t.tsv"


def read(path):
    return path.read_text()


EMPTY = "id: r\n# the table\ndata_schemas:\n  T:\n    ui_label: T  # keep me\n    tier1: {steps: []}\n"


def test_the_prefill_is_one_edit_shown_before_it_is_applied_and_undone_in_one_step(tmp_path):
    recipe, data = make(tmp_path, EMPTY)
    before = recipe.read_bytes()
    edit = prefill_input_fields(recipe, TABLE, data)
    assert isinstance(edit, AddKey)
    change = change_for(recipe, edit)
    assert recipe.read_bytes() == before                                   # shown, not written
    shown = yaml.safe_load(change.files[0].after)["data_schemas"]["T"]["input_fields"]
    assert list(shown) == ["sample_id", "year", "country"]
    assert shown["year"] == {"type": "Int64", "ui_label": "Year", "original_name": "Year"}
    assert all("is_entity_id" not in f for f in shown.values())             # no column is an id by its name (D-1181): the maker picks it
    assert shown["sample_id"]["type"] == "String" and shown["country"]["type"] == "String"      # text that is not a number, a boolean or a date is String (no Categorical)
    journal = Journal(recipe.parent, tmp_path / "j")
    journal.commit(change)
    assert "# the table" in read(recipe) and "# keep me" in read(recipe)
    assert yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"] == shown
    assert len(journal.changes()) == 1
    journal.undo()
    assert recipe.read_bytes() == before                                   # one undo, byte-exact


def test_the_prefill_of_a_table_with_an_empty_fields_key_sets_it(tmp_path):
    recipe, data = make(tmp_path, "id: r\ndata_schemas:\n  T:\n    input_fields: {}\n    tier1: {steps: []}\n")
    edit = prefill_input_fields(recipe, TABLE, data)
    assert isinstance(edit, SetValue)
    after = yaml.safe_load(change_for(recipe, edit).files[0].after)
    assert list(after["data_schemas"]["T"]["input_fields"]) == ["sample_id", "year", "country"]


def test_the_prefill_through_an_include_writes_the_fragment(tmp_path):
    recipe, data = make(tmp_path, "id: r\ndata_schemas:\n  T:\n    input_fields: !include r/f.yaml\n")
    (recipe.parent / "r" / "f.yaml").write_text("{}\n")
    change = change_for(recipe, prefill_input_fields(recipe, TABLE, data))
    assert [fc.file.name for fc in change.files] == ["f.yaml"]
    assert "original_name: Sample ID" in change.files[0].after.decode()


def test_the_prefill_never_replaces_fields_the_maker_wrote(tmp_path):
    recipe, data = make(tmp_path, "id: r\ndata_schemas:\n  T:\n    input_fields:\n      a: {type: String}\n")
    with pytest.raises(EditRefused, match="has input fields already") as refused:
        prefill_input_fields(recipe, TABLE, data)
    assert "delete" not in str(refused.value).lower()
    assert "only for a table with no input fields" in str(refused.value)


@pytest.mark.parametrize("path, words", [(("data_schemas", "Nope"), "is not in the recipe"), (("id",), "is not a table")])
def test_the_prefill_names_a_table_that_is_not_there(tmp_path, path, words):
    recipe, data = make(tmp_path, EMPTY)
    with pytest.raises(EditRefused, match=words):
        prefill_input_fields(recipe, path, data)


def test_the_prefill_of_a_file_that_cannot_be_read_or_has_no_column_is_refused(tmp_path):
    recipe, data = make(tmp_path, EMPTY)
    with pytest.raises(EditRefused, match="cannot be read"):
        prefill_input_fields(recipe, TABLE, tmp_path / "missing.tsv")
    empty = tmp_path / "e.tsv"
    empty.write_text("")
    with pytest.raises(EditRefused):
        prefill_input_fields(recipe, TABLE, empty)


FIELDS = ("id: r\ndata_schemas:\n  T:\n    input_fields:\n      year:\n        type: Int64  # the year\n        original_name: Year\n"
          "      country: {type: String, original_name: Country}\n")


def test_a_corrected_type_changes_that_value_only_and_keeps_the_comments(tmp_path):
    recipe, _ = make(tmp_path, FIELDS)
    change = change_for(recipe, set_field_type(TABLE, "year", "String"))
    after = change.files[0].after.decode()
    assert after.replace("type: String  # the year", "type: Int64  # the year") == FIELDS
    Journal(recipe.parent, tmp_path / "j").commit(change)
    assert yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"]["year"]["type"] == "String"


def test_a_type_that_a_text_file_cannot_hold_is_refused_with_the_list(tmp_path):
    with pytest.raises(EditRefused, match="Int64"):
        set_field_type(TABLE, "year", "integer")
    with pytest.raises(EditRefused, match="not a type"):
        set_field_type(TABLE, "year", "")


def test_a_type_for_a_field_that_is_not_there_is_refused(tmp_path):
    recipe, _ = make(tmp_path, FIELDS)
    with pytest.raises(EditRefused):
        change_for(recipe, set_field_type(TABLE, "nope", "String"))


def test_a_deleted_field_goes_with_its_lines_and_one_undo_brings_it_back(tmp_path):
    recipe, _ = make(tmp_path, FIELDS)
    before = recipe.read_bytes()
    journal = Journal(recipe.parent, tmp_path / "j")
    journal.commit(change_for(recipe, delete_field(TABLE, "year")))
    assert list(yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"]) == ["country"]
    journal.undo()
    assert recipe.read_bytes() == before


def test_deleting_the_last_field_and_a_field_that_is_not_there(tmp_path):
    recipe, _ = make(tmp_path, "id: r\ndata_schemas:\n  T:\n    input_fields:\n      a: {type: String}\n")
    after = yaml.safe_load(change_for(recipe, delete_field(TABLE, "a")).files[0].after)
    assert after["data_schemas"]["T"]["input_fields"] in ({}, None)
    with pytest.raises(EditRefused):
        change_for(recipe, delete_field(TABLE, "nope"))


def test_deleting_a_field_that_the_recipe_uses_is_not_blocked_the_checker_reports_it(tmp_path):
    import shutil
    from pathlib import Path
    from utils.recipe_loader import check_recipe_file
    source = Path(__file__).resolve().parents[3] / "testing" / "recipes"
    shutil.copytree(source / "1_test_data_ST22_dummy", tmp_path / "1_test_data_ST22_dummy")
    recipe = tmp_path / "1_test_data_ST22_dummy.yaml"
    shutil.copy(source / "1_test_data_ST22_dummy.yaml", recipe)
    before = {(p.code, p.path) for p in check_recipe_file(recipe).problems}
    change = change_for(recipe, delete_field(("data_schemas", "Summary"), "sample_id"), change_shared=True)   # the fragment is shared: said, then chosen
    Journal(tmp_path, tmp_path / "j").commit(change)                       # not blocked
    after = {(p.code, p.path) for p in check_recipe_file(recipe).problems}
    assert after - before                                                  # the checker names what the deletion broke


def test_a_leading_zero_field_is_prefilled_as_text_and_the_maker_can_change_it_D1188(tmp_path):
    recipe, _ = make(tmp_path, EMPTY)
    data = tmp_path / "z.tsv"
    data.write_text("Sample ID\tn\n007\t1\n008\t2\n")
    journal = Journal(recipe.parent, tmp_path / "j")
    journal.commit(change_for(recipe, prefill_input_fields(recipe, TABLE, data)))
    fields = yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"]
    assert fields["sample_id"]["type"] == "String" and fields["n"]["type"] == "Int64"
    journal.commit(change_for(recipe, set_field_type(TABLE, "sample_id", "Int64")))
    assert yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"]["sample_id"]["type"] == "Int64"


def test_the_prefill_reads_the_data_as_the_table_will_with_its_missing_words(tmp_path):
    body = "id: r\ndata_schemas:\n  T:\n    ui_label: T\n    null_values: [NA]\n    strip: false\n    tier1: {steps: []}\n"
    recipe, _ = make(tmp_path, body)
    data = tmp_path / "na.tsv"
    data.write_text("k\tn\na\t1\nb\tNA\n")
    shown = yaml.safe_load(change_for(recipe, prefill_input_fields(recipe, TABLE, data)).files[0].after)["data_schemas"]["T"]["input_fields"]
    assert shown["n"]["type"] == "Int64"                                   # NA is the table's word for missing: it does not vote
    recipe2, _ = make(tmp_path / "other", body.replace("[NA]", "[]"))
    shown = yaml.safe_load(change_for(recipe2, prefill_input_fields(recipe2, TABLE, data)).files[0].after)["data_schemas"]["T"]["input_fields"]
    assert shown["n"]["type"] == "String"                                  # no missing word: NA is a value, so the column is text


def test_a_type_the_maker_changed_is_kept_a_second_prefill_is_refused(tmp_path):
    recipe, data = make(tmp_path, EMPTY)
    journal = Journal(recipe.parent, tmp_path / "j")
    journal.commit(change_for(recipe, prefill_input_fields(recipe, TABLE, data)))
    journal.commit(change_for(recipe, set_field_type(TABLE, "year", "String")))
    with pytest.raises(EditRefused, match="has input fields already"):
        prefill_input_fields(recipe, TABLE, data)                          # the proposal is never made again over the maker's corrections
    assert yaml.safe_load(read(recipe))["data_schemas"]["T"]["input_fields"]["year"]["type"] == "String"
