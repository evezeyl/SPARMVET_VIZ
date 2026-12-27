"""The text edits of recipe files (`utils.recipe_edit`, D-1139, D-1155; design of BLUEPRINT round 2, sections 1.3 and 1.4).

Each test names the requirement it checks: only the edited lines change, comments stay where the design says, the edit reads
as the intended recipe or is refused with a reason, the journal undoes byte for byte. The property test over every shipped
file is `test_recipe_edit_property.py`.
"""
import random
import shutil
from pathlib import Path

import pytest
import yaml

from utils import recipe_edit as re_
from utils.recipe_edit import (AddFile, AddKey, EditRefused, InsertItem, Journal, MoveItem, RemoveItem, RemoveKey, ReplaceFile,
                               SetValue, SharedFragment, SplitInclude, change_for, include_places)
from utils.recipe_factory import Include

ROOT = Path(__file__).resolve().parents[3]

COMMENTED = """\
# header of the file
id: r
steps:
  # comment above step 1
  - action: a   # beside a
    x: 1
  # comment above step 2
  - action: b
    y: 2        # beside y
  # trailing comment below the list
other: 1
"""


def read(text):
    return re_.read_text(text)


def comments(text):
    return [line.split("#", 1)[1].strip() for line in text.splitlines() if "#" in line]


def outside_unchanged(old, edit):
    a, b = edit.region
    return edit.text[:a] == old[:a] and edit.text[len(edit.text) - (len(old) - b):] == old[b:]


# -- comments above, beside and below an edited step

def test_setting_a_value_changes_only_that_value_and_keeps_every_comment():
    edit = re_.set_value(COMMENTED, ("steps", 0, "x"), 5)
    assert edit.text == COMMENTED.replace("    x: 1", "    x: 5")
    assert comments(edit.text) == comments(COMMENTED)
    assert edit.removed_comments == ()


def test_removing_a_step_keeps_the_comment_above_and_names_the_comment_beside():
    edit = re_.remove_item(COMMENTED, ("steps",), 1)
    assert "# comment above step 2" in edit.text          # a comment line above a removed item stays (design 1.3)
    assert "# beside y" not in edit.text
    assert edit.removed_comments == ("# beside y",)
    assert "# trailing comment below the list" in edit.text
    assert read(edit.text)["steps"] == [{"action": "a", "x": 1}]


def test_removing_the_first_key_on_the_dash_line_moves_the_next_key_up():
    edit = re_.remove_key(COMMENTED, ("steps", 0, "action"))
    assert "  - x: 1\n" in edit.text
    assert edit.removed_comments == ("# beside a",)
    assert read(edit.text)["steps"][0] == {"x": 1}
    assert outside_unchanged(COMMENTED, edit)


def test_removing_the_first_key_on_the_dash_line_keeps_a_comment_line_under_it():
    text = "steps:\n  - action: a\n    # about x\n    x: 1\n"
    edit = re_.remove_key(text, ("steps", 0, "action"))
    assert "# about x" in edit.text
    assert read(edit.text) == {"steps": [{"x": 1}]}


def test_setting_the_first_key_on_the_dash_line_to_a_block_value():
    edit = re_.set_value(COMMENTED, ("steps", 0, "action"), {"name": "polars_cast", "dtype": "String"})
    assert read(edit.text)["steps"][0] == {"action": {"name": "polars_cast", "dtype": "String"}, "x": 1}
    assert "# beside a" in edit.text                      # the comment beside the key stays beside it
    assert outside_unchanged(COMMENTED, edit)


def test_inserting_a_step_puts_it_after_the_previous_step_and_before_the_comment_of_the_next():
    edit = re_.insert_item(COMMENTED, ("steps",), 1, {"action": "new"})
    assert edit.text.index("action: new") < edit.text.index("# comment above step 2") < edit.text.index("action: b")
    assert [s["action"] for s in read(edit.text)["steps"]] == ["a", "new", "b"]
    back = re_.remove_item(edit.text, ("steps",), 1)
    assert back.text == COMMENTED                           # insert then remove gives the same bytes


def test_moving_a_step_carries_the_comment_lines_directly_above_it():
    edit = re_.move_item(COMMENTED, ("steps",), 1, 0)
    assert [s["action"] for s in read(edit.text)["steps"]] == ["b", "a"]
    assert edit.text.index("# comment above step 2") < edit.text.index("action: b") < edit.text.index("action: a")
    assert sorted(comments(edit.text)) == sorted(comments(COMMENTED))
    assert re_.move_item(edit.text, ("steps",), 0, 1).text.count("\n") == COMMENTED.count("\n")


def test_replacing_a_whole_step_names_the_comments_that_were_inside_it():
    edit = re_.set_value(COMMENTED, ("steps", 1), {"action": "c"})
    assert edit.removed_comments == ("# beside y",)
    assert "# comment above step 2" in edit.text


def test_removing_a_key_keeps_the_comment_above_it():
    text = "a: 1\n# about b\nb:\n  c: 2  # inside\nd: 3\n"
    edit = re_.remove_key(text, ("b",))
    assert edit.text == "a: 1\n# about b\nd: 3\n"
    assert edit.removed_comments == ("# inside",)


def test_adding_a_key_goes_after_the_last_key_and_before_the_comments_that_follow():
    text = "m:\n  a: 1\n  # about the next part\nn: 2\n"
    edit = re_.add_key(text, ("m",), "b", [1, 2])
    assert edit.text == "m:\n  a: 1\n  b:\n  - 1\n  - 2\n  # about the next part\nn: 2\n"


# -- shapes of a new draft and special values

def test_flow_shapes_of_a_new_draft_are_written_again_in_block_style():
    text = "joins: {}\nt:\n  tier1: {steps: []}  # empty for now\n"
    edit = re_.insert_item(text, ("t", "tier1", "steps"), 0, {"action": "polars_select", "exprs": ["a"]})
    assert edit.mode == "flow rewritten as block"
    assert read(edit.text)["t"]["tier1"]["steps"] == [{"action": "polars_select", "exprs": ["a"]}]
    assert "# empty for now" in edit.text
    edit2 = re_.add_key(edit.text, ("joins",), "j", {"ingredients": []})
    assert read(edit2.text)["joins"] == {"j": {"ingredients": []}}
    edit3 = re_.add_key("p: {a: 1}\n", ("p",), "b", 2)
    assert read(edit3.text) == {"p": {"a": 1, "b": 2}}


def test_a_value_inside_a_flow_list_is_set_in_place_and_quoted_when_needed():
    text = "columns: [Year, Country]  # the two\n"
    edit = re_.set_value(text, ("columns", 0), "a, b")
    assert edit.text == "columns: ['a, b', Country]  # the two\n"
    assert edit.mode == "set"


def test_a_block_scalar_is_replaced_without_eating_the_next_line():
    text = "comment: |\n  line one\n  line two\n\n# next\nnext: 1\n"
    edit = re_.set_value(text, ("comment",), "short")
    assert edit.text == "comment: short\n\n# next\nnext: 1\n"
    assert read(re_.remove_key(text, ("comment",)).text) == {"next": 1}


def test_quoted_on_and_unquoted_on_are_two_different_keys():
    text = "step:\n  'on': [sample_id]\n  how: left\nflag:\n  on: 1\n"
    edit = re_.set_value(text, ("step", "on"), ["id"])
    assert read(edit.text)["step"] == {"on": ["id"], "how": "left"}
    assert "'on'" in edit.text
    edit2 = re_.set_value(text, ("flag", True), 2)        # an unquoted on is read as True: that is its key
    assert read(edit2.text)["flag"] == {True: 2}
    with pytest.raises(EditRefused):
        re_.set_value(text, ("flag", "on"), 2)


def test_a_new_value_that_looks_like_another_type_keeps_its_type():
    edit = re_.set_value("a: x\n", ("a",), "2024")
    assert read(edit.text) == {"a": "2024"}
    edit = re_.set_value("a: x\n", ("a",), "multi\nline")
    assert read(edit.text) == {"a": "multi\nline"} and edit.text.count("\n") == 1
    assert not re_.same_recipe({"a": True}, {"a": 1})
    assert not re_.same_recipe({"a": 1, "b": 2}, {"b": 2, "a": 1})      # the order of keys is part of a recipe


def test_an_include_value_keeps_its_tag_and_a_path_through_it_is_refused_in_one_file():
    text = "tier1: !include frag/a.yaml\n"
    edit = re_.set_value(text, ("tier1",), Include("frag/b.yaml"))
    assert read(edit.text) == {"tier1": Include("frag/b.yaml")}
    with pytest.raises(EditRefused, match="include"):
        re_.set_value(text, ("tier1", "steps"), [])


def test_the_last_line_without_a_line_break_stays_without_one():
    text = "l:\n- a\n- b"
    edit = re_.insert_item(text, ("l",), 2, "c")
    assert edit.text == "l:\n- a\n- b\n- c"
    edit = re_.add_key("m:\n  a: 1", ("m",), "b", 2)
    assert edit.text == "m:\n  a: 1\n  b: 2"
    edit = re_.move_item(text, ("l",), 1, 0)
    assert edit.text == "l:\n- b\n- a"


def test_crlf_line_endings_stay_crlf():
    text = COMMENTED.replace("\n", "\r\n")
    for edit in (re_.set_value(text, ("steps", 0, "x"), {"k": [1, 2]}), re_.add_key(text, (), "new", {"a": 1}),
                 re_.insert_item(text, ("steps",), 1, {"action": "n", "p": [1]}), re_.remove_item(text, ("steps",), 0),
                 re_.remove_key(text, ("steps", 0, "action")), re_.move_item(text, ("steps",), 1, 0)):
        assert "\n" not in edit.text.replace("\r\n", ""), edit.mode
        assert outside_unchanged(text, edit)


def test_a_byte_order_mark_stays_and_does_not_shift_the_columns():
    text = "\ufeffid: r\nm:\n  a: 1\n"
    edit = re_.add_key(text, (), "z", {"b": 2})
    assert edit.text.startswith("\ufeffid: r\n") and edit.text.endswith("z:\n  b: 2\n")
    assert read(edit.text) == {"id": "r", "m": {"a": 1}, "z": {"b": 2}}


# -- refusals: told, nothing written

@pytest.mark.parametrize("text, run, words", [
    ("a: &x {b: 1}\nc: *x\n", lambda t: re_.set_value(t, ("a", "b"), 2), "anchors"),
    ("a: 1\na: 2\n", lambda t: re_.set_value(t, ("a",), 3), "written 2 times"),
    ("a: 1\n---\nb: 2\n", lambda t: re_.set_value(t, ("a",), 3), "more than one YAML document"),
    ("a: 1\n", lambda t: re_.set_value(t, ("b",), 3), "no key"),
    ("a: [1]\n", lambda t: re_.remove_item(t, ("a",), 5), "no item"),
    ("a: 1\n", lambda t: re_.set_value(t, ("a",), (1, 2)), "tuple"),
    ("a: {b: 1}\n", lambda t: re_.add_key(t, ("a",), "b", 2), "already"),
    ("a: 1\n", lambda t: re_.insert_item(t, ("a",), 0, 1), "not a list"),
])
def test_an_edit_that_cannot_be_made_is_refused_with_a_reason(text, run, words):
    with pytest.raises(EditRefused, match=words):
        run(text)


def test_a_wrong_placement_is_refused_never_written(monkeypatch):
    """If a placement went wrong, the re-read check refuses the edit: the edit cannot silently change the recipe."""
    monkeypatch.setattr(re_, "_block", lambda value, indent, nl: "  broken: [\n")
    re_._DOCS.clear()
    with pytest.raises(EditRefused, match="could not be placed"):
        re_.insert_item(COMMENTED, ("steps",), 1, {"action": "new"})


# -- a recipe and its fragments

def _recipe(tmp_path):
    folder = tmp_path / "r"
    (folder / "r").mkdir(parents=True)
    (folder / "r" / "fields.yaml").write_text("# the fields\nsample_id:\n  type: String\n")
    (folder / "r" / "tier.yaml").write_text("steps:\n  - action: polars_select  # keep\n    exprs: [sample_id]\n")
    (folder / "r.yaml").write_text(
        "id: r\ndata_schemas:\n  A:\n    input_fields: !include r/fields.yaml\n    tier1: !include r/tier.yaml\n"
        "  B:\n    input_fields: !include r/fields.yaml\n")
    return folder / "r.yaml"


def test_an_edit_through_an_include_changes_only_the_fragment(tmp_path):
    recipe = _recipe(tmp_path)
    change = change_for(recipe, SetValue(("data_schemas", "A", "tier1", "steps", 0, "exprs"), ["sample_id", "x"]))
    assert [fc.file.name for fc in change.files] == ["tier.yaml"]
    assert change.files[0].after.decode() == "steps:\n  - action: polars_select  # keep\n    exprs:\n      - sample_id\n      - x\n"


def test_a_fragment_included_at_two_places_is_not_changed_silently(tmp_path):
    recipe = _recipe(tmp_path)
    edit = AddKey(("data_schemas", "A", "input_fields"), "value", {"type": "Float64"})
    with pytest.raises(SharedFragment) as refused:
        change_for(recipe, edit)
    assert refused.value.places == (("data_schemas", "A", "input_fields"), ("data_schemas", "B", "input_fields"))
    change = change_for(recipe, edit, change_shared=True)            # the user chose "change both"
    assert b"# the fields" in change.files[0].after


def test_split_include_gives_one_place_its_own_byte_identical_copy(tmp_path):
    recipe = _recipe(tmp_path)
    change = change_for(recipe, SplitInclude(("data_schemas", "B", "input_fields"), "r/fields_B.yaml"))
    journal = Journal(recipe.parent, tmp_path / "journal")
    journal.commit(change)
    assert (recipe.parent / "r" / "fields_B.yaml").read_bytes() == (recipe.parent / "r" / "fields.yaml").read_bytes()
    assert include_places(recipe)[recipe.parent / "r" / "fields_B.yaml"] == [("data_schemas", "B", "input_fields")]
    change_for(recipe, AddKey(("data_schemas", "B", "input_fields"), "value", {"type": "Float64"}))   # not shared any more
    journal.undo()
    assert not (recipe.parent / "r" / "fields_B.yaml").exists()


def test_add_file_and_replace_file_check_the_text(tmp_path):
    recipe = _recipe(tmp_path)
    with pytest.raises(EditRefused, match="does not read as YAML"):
        change_for(recipe, ReplaceFile("r/tier.yaml", "steps: [\n"))
    with pytest.raises(EditRefused, match="exists already"):
        change_for(recipe, AddFile("r/tier.yaml", "a: 1\n"))
    with pytest.raises(EditRefused, match="inside the recipe's folder"):
        change_for(recipe, AddFile("../outside.yaml", "a: 1\n"))
    change = change_for(recipe, AddFile("r/plots/p.yaml", "ui_label: P\n"))
    assert change.files[0].before is None


def test_the_shipped_demo_recipe_reports_its_shared_input_fields(tmp_path):
    source = ROOT / "testing" / "recipes"
    shutil.copytree(source / "1_test_data_ST22_dummy", tmp_path / "1_test_data_ST22_dummy")
    recipe = tmp_path / "1_test_data_ST22_dummy.yaml"
    shutil.copy(source / "1_test_data_ST22_dummy.yaml", recipe)
    places = include_places(recipe)
    shared = {f.name: p for f, p in places.items() if len(p) > 1}
    assert "Summary_input_fields.yaml" in shared and "metadata_schema_input_fields.yaml" in shared
    with pytest.raises(SharedFragment):
        change_for(recipe, SetValue(("data_schemas", "Summary", "input_fields", "sample_id", "type"), "Categorical"))


# -- the journal: undo, redo

def test_undo_is_byte_exact_redo_puts_it_back_and_a_new_change_clears_redo(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    recipe = folder / "r.yaml"
    original = ("\ufeff" + COMMENTED).replace("\n", "\r\n").encode("utf-8")
    recipe.write_bytes(original)
    journal = Journal(folder, tmp_path / "j")
    journal.commit(change_for(recipe, SetValue(("steps", 0, "x"), 7)), origin="form")
    after_first = recipe.read_bytes()
    journal.commit(change_for(recipe, InsertItem(("steps",), 2, {"action": "c"})), origin="text")
    journal.undo()
    assert recipe.read_bytes() == after_first
    journal.undo()
    assert recipe.read_bytes() == original
    with pytest.raises(EditRefused, match="nothing to undo"):
        journal.undo()
    journal.redo()
    assert recipe.read_bytes() == after_first
    journal.commit(change_for(recipe, RemoveItem(("steps",), 1)))
    with pytest.raises(EditRefused, match="Redo is no longer possible after a new change"):
        journal.redo()
    reopened = Journal(folder, tmp_path / "j")                # the journal is on disk: undo works after reopening
    reopened.undo()
    assert recipe.read_bytes() == after_first


def test_undo_stops_when_a_file_was_changed_outside_and_changes_nothing(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    recipe = folder / "r.yaml"
    recipe.write_text(COMMENTED)
    journal = Journal(folder, tmp_path / "j")
    journal.commit(change_for(recipe, RemoveKey(("other",))))
    recipe.write_text(recipe.read_text() + "# a hand edit\n")
    hand = recipe.read_bytes()
    with pytest.raises(EditRefused, match="changed outside BLUEPRINT; undo stopped. Nothing was changed."):
        journal.undo()
    assert recipe.read_bytes() == hand


def test_a_change_computed_before_a_hand_edit_is_not_written(tmp_path):
    folder = tmp_path / "f"
    folder.mkdir()
    recipe = folder / "r.yaml"
    recipe.write_text(COMMENTED)
    change = change_for(recipe, RemoveKey(("other",)))
    recipe.write_text(COMMENTED + "x: 1\n")
    with pytest.raises(EditRefused, match="changed since the edit was computed"):
        Journal(folder, tmp_path / "j").commit(change)
    assert recipe.read_text() == COMMENTED + "x: 1\n"


def test_undo_of_many_random_edits_gives_the_original_bytes(tmp_path):
    folder = tmp_path / "r"
    shutil.copytree(ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy", folder / "1_test_data_ST22_dummy")
    recipe = folder / "1_test_data_ST22_dummy.yaml"
    shutil.copy(ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml", recipe)
    before = {p: p.read_bytes() for p in folder.rglob("*.yaml")}
    journal = Journal(folder, tmp_path / "j")
    rng = random.Random(1210)
    raw = re_.read_text(recipe.read_text())
    group = next(iter(raw["analysis_groups"]))
    plots = list(raw["analysis_groups"][group]["plots"])
    edits = [SetValue(("info", "ui_label"), "renamed"), AddKey(("info",), "zz", [1, 2]),
             RemoveKey(("analysis_groups", group, "plots", plots[0], "ui_label")),
             SetValue(("analysis_groups", group, "plots", plots[-1], "ui_label"), "P: new")]
    for _ in range(12):
        edits.append(SetValue(("analysis_groups", group, "plots", rng.choice(plots), "ui_label"), f"label {rng.random()}"))
    edits.append(MoveItem(("data_schemas", "ResFinder", "tier1", "steps"), 0, 1))
    made = 0
    for edit in edits:
        try:
            journal.commit(change_for(recipe, edit))
            made += 1
        except EditRefused:
            pass
    assert made >= 10
    while journal.can_undo():
        journal.undo()
    assert {p: p.read_bytes() for p in folder.rglob("*.yaml")} == before


def test_a_change_of_a_file_outside_the_journal_folder_is_refused(tmp_path):
    (tmp_path / "f").mkdir()
    other = tmp_path / "other.yaml"
    other.write_text("a: 1\n")
    change = change_for(other, SetValue(("a",), 2))
    with pytest.raises(EditRefused, match="outside the folder"):
        Journal(tmp_path / "f", tmp_path / "j").commit(change)


def test_a_fragment_read_by_two_shipped_recipes_is_reported_when_the_other_recipe_is_named(tmp_path):
    """`1_test_data_ST22_dummy` and `3_test_no_joins` both include `MLST_wrangling.yaml` (verified in the shipped files).
    Named as another recipe, the second reader is reported, and with "change all" both recipes read the new step."""
    source = ROOT / "testing" / "recipes"
    shutil.copytree(source / "1_test_data_ST22_dummy", tmp_path / "1_test_data_ST22_dummy")
    for name in ("1_test_data_ST22_dummy.yaml", "3_test_no_joins.yaml"):
        shutil.copy(source / name, tmp_path / name)
    demo, other = tmp_path / "1_test_data_ST22_dummy.yaml", tmp_path / "3_test_no_joins.yaml"
    edit = InsertItem(("data_schemas", "MLST", "tier1", "steps"), 0, {"action": "polars_head", "n": 5})
    change_for(demo, edit)                                    # alone, the demo recipe reads the fragment once
    with pytest.raises(SharedFragment) as refused:
        change_for(demo, edit, other_recipes=[other])
    assert other in refused.value.others and "3_test_no_joins.yaml" in refused.value.reason
    change = change_for(demo, edit, other_recipes=[other], change_shared=True)
    assert [fc.file.name for fc in change.files] == ["MLST_wrangling.yaml"]


def test_add_key_before_a_key_places_it_there_keeps_the_comment_above_that_key_and_reads_back():
    text = "id: r\ndata_schemas:\n  a: {x: 1}\n# the joins\njoins:\n  j: 1\nanalysis_groups: {}\n"
    edit = re_.add_key(text, (), "metadata_schema", {"k": 2}, "joins")
    assert list(yaml.safe_load(edit.text)) == ["id", "data_schemas", "metadata_schema", "joins", "analysis_groups"]
    assert edit.text.index("metadata_schema") < edit.text.index("# the joins") < edit.text.index("joins:")
    assert edit.removed_comments == ()


def test_add_key_before_a_key_that_is_not_there_adds_at_the_end_and_before_the_first_key_works():
    text = "id: r\njoins: {}\n"
    assert list(yaml.safe_load(re_.add_key(text, (), "z", 1, "nothing").text)) == ["id", "joins", "z"]
    assert list(yaml.safe_load(re_.add_key(text, (), "z", 1, "id").text)) == ["z", "id", "joins"]
    with pytest.raises(EditRefused):
        re_.add_key(text, (), "joins", 1, "id")                           # a key that is there is still refused


# -- add_key before a key: an indented trailing comment stays with its own section (D-1484)

TRAILING = """\
a:
  x: 1
  # trailing comment of a
# comment above b
b:
  y: 2
"""


def test_add_key_before_a_key_leaves_the_indented_trailing_comment_of_the_section_above():
    edit = re_.add_key(TRAILING, (), "n", 5, before="b")
    assert edit.text == TRAILING.replace("# comment above b\n", "n: 5\n# comment above b\n")
    assert read(edit.text)["n"] == 5


# -- add_key at the end of a section: an indented trailing comment stays inside its own section (D-1484)

def test_add_key_at_the_end_of_a_section_keeps_its_indented_trailing_comment_in_that_section():
    text = "a:\n  x: 1\n  # trailing comment of a\nb:\n  y: 2\n"
    edit = re_.add_key(text, ("a",), "n", 5)
    assert edit.text == "a:\n  x: 1\n  n: 5\n  # trailing comment of a\nb:\n  y: 2\n"
    assert read(edit.text)["a"] == {"x": 1, "n": 5} and edit.removed_comments == ()


def test_add_key_keeps_a_trailing_comment_at_the_end_of_the_file_and_after_a_blank_line():
    at_end = "a:\n  x: 1\n  # tr end\n"
    assert re_.add_key(at_end, ("a",), "n", 5).text == "a:\n  x: 1\n  n: 5\n  # tr end\n"
    after_blank = "a:\n  x: 1\n  # tr\n\n  # more\nb: 2\n"
    assert re_.add_key(after_blank, ("a",), "n", 5).text == "a:\n  x: 1\n  n: 5\n  # tr\n\n  # more\nb: 2\n"


def test_add_key_before_a_key_after_a_blank_line_and_a_trailing_comment_leaves_both_above():
    text = "a:\n  x: 1\n  # tr\n\n# above b\nb: 1\n"
    assert re_.add_key(text, (), "n", 5, before="b").text == "a:\n  x: 1\n  # tr\n\nn: 5\n# above b\nb: 1\n"


def test_add_key_into_a_flow_mapping_keeps_the_comment_after_it():
    edit = re_.add_key("a: {x: 1}\n# c\nb: 1\n", ("a",), "n", 5)
    assert edit.text.endswith("# c\nb: 1\n") and read(edit.text)["a"] == {"x": 1, "n": 5}


# -- what ends a line: YAML (and so the edit) ends a line at more characters than "\n"

LINE_ENDS = pytest.mark.parametrize("end", ["\n", "\r\n", "\r", "\x85", "\u2028", "\u2029"], ids=["LF", "CRLF", "CR", "NEL", "LS", "PS"])


@LINE_ENDS
def test_a_comment_after_any_line_end_stays_and_so_does_every_other_character(end):
    nl = "\r\n" if end == "\r\n" else "\n"                                    # the line ends of lines the edit writes itself
    text = f"a: 1{end}# note{end}b: 2{end}"
    for made, expected in [
            (re_.remove_key(text, ("a",)), f"# note{end}b: 2{end}"),
            (re_.remove_key(text, ("b",)), f"a: 1{end}# note{end}"),
            (re_.set_value(text, ("a",), 5), f"a: 5{end}# note{end}b: 2{end}"),
            (re_.set_value(text, ("a",), {"k": 1}), f"a:{nl}  k: 1{end}# note{end}b: 2{end}"),
            (re_.add_key(text, (), "c", 3), f"a: 1{end}# note{end}b: 2{end}c: 3{nl}"),
            (re_.add_key(text, (), "c", 3, before="b"), f"a: 1{end}c: 3{nl}# note{end}b: 2{end}")]:
        assert made.text == expected and made.removed_comments == ()


@pytest.mark.parametrize("end", ["\x85", "\u2028", "\u2029", "\r"], ids=["NEL", "LS", "PS", "CR"])
def test_a_comment_in_a_file_that_mixes_line_ends_is_not_dropped(end):
    text = f"a: 1{end}# note\nb: 2\n"
    made = re_.remove_key(text, ("a",))
    assert made.text == "# note\nb: 2\n" and made.removed_comments == ()


@LINE_ENDS
def test_a_comment_removed_with_its_value_is_named_after_any_line_end(end):
    text = f"a:{end}  # inside{end}  k: 1{end}b: 2{end}"
    made = re_.remove_key(text, ("a",))
    assert made.text == f"b: 2{end}" and made.removed_comments == ("# inside",)


@LINE_ENDS
def test_list_edits_keep_the_comments_after_any_line_end(end):
    nl = "\r\n" if end == "\r\n" else "\n"
    text = f"- 1{end}# two{end}- 2{end}# three{end}- 3{end}"
    assert re_.remove_item(text, (), 0).text == f"# two{end}- 2{end}# three{end}- 3{end}"
    assert re_.remove_item(text, (), 2).text == f"- 1{end}# two{end}- 2{end}# three{end}"
    assert re_.insert_item(text, (), 1, 9).text == f"- 1{end}- 9{nl}# two{end}- 2{end}# three{end}- 3{end}"
    assert re_.insert_item(text, (), 3, 9).text == f"- 1{end}# two{end}- 2{end}# three{end}- 3{end}- 9{nl}"
    assert re_.move_item(text, (), 2, 0).text == f"# three{end}- 3{end}- 1{end}# two{end}- 2{end}"


@LINE_ENDS
def test_moving_items_of_a_file_without_a_last_line_end_keeps_its_characters(end):
    text = f"- 1{end}- 2"
    assert re_.move_item(text, (), 0, 1).text == f"- 2{end}- 1"


@pytest.mark.parametrize("char", ["\x0b", "\x0c"], ids=["VT", "FF"])
def test_a_vertical_tab_or_form_feed_is_refused_with_a_reason(char):
    text = f"a: 1{char}# note\nb: 2\n"
    with pytest.raises(re_.EditRefused, match="does not read as YAML"):
        re_.remove_key(text, ("a",))
