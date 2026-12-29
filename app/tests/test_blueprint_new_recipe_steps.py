"""BLUEPRINT, "New recipe from data files": what a refused file says (items 348 and 349 of Eve's questions) and the step by step way of making a recipe (item 350).

Part B (below): a file that is not UTF-8, or not a `.tsv`, is refused in HOME's words with the pointer to Test Lab where the deployment offers it; a refused file is not kept, so it never
blocks the files that come after it. The files are made up here.

# @deps
# consumes: app/blueprint/new_recipe_flow.py, app/blueprint/scaffold.py, app/shared/file_check.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
import re

import pytest

from app.blueprint.new_recipe_flow import UploadedFiles, card_key, id_clashes, id_column_choices
from app.blueprint.scaffold import ScaffoldRefused, column_note
from app.shared.file_check import TEST_LAB_CONVERT_POINTER, TEST_LAB_WAY_OUT, check_file, name_refusal

WINDOWS_SEMICOLON = "sample;place\ns1;Troms\u00f8\ns2;Oslo\n".encode("cp1252")      # the original of the report: Windows-1252, semicolons
UTF8_TAB = "sample\tplace\ns1\tTroms\u00f8\ns2\tOslo\n".encode("utf-8")              # the copy Test Lab writes: UTF-8, tabs
HOME_SCHEMA = {"amr": {"source": {"type": "local_tsv"}, "null_values": [], "strip": False,
                       "input_fields": {"sample": {"type": "String", "original_name": "sample"}, "place": {"type": "String", "original_name": "place"}}}}


@pytest.fixture()
def up():
    files = UploadedFiles(test_lab_offered=True)
    yield files
    files.close()


def test_a_csv_is_refused_by_name_and_points_to_test_lab_when_it_is_offered(up):
    with pytest.raises(ScaffoldRefused) as refused:
        up.add("amr.csv", WINDOWS_SEMICOLON)
    assert refused.value.reason == name_refusal("amr.csv", test_lab_offered=True)
    assert refused.value.reason.startswith(name_refusal("amr.csv")) and refused.value.reason.endswith(TEST_LAB_CONVERT_POINTER)
    assert "Prepare and check files" in refused.value.reason and up.names == []


def test_without_test_lab_the_words_are_the_ones_home_shows():
    plain = UploadedFiles()
    try:
        with pytest.raises(ScaffoldRefused) as refused:
            plain.add("amr.csv", WINDOWS_SEMICOLON)
        # HOME's rule, in the words of a screen that has no dataset and no Data Import panel
        assert refused.value.reason == name_refusal("amr.csv") and not check_file(plain.folder, "amr.csv", HOME_SCHEMA).ok
        assert "dataset" not in refused.value.reason and "Data Import" not in refused.value.reason
        assert "This dataset" in check_file(plain.folder, "amr.csv", HOME_SCHEMA).error
        assert "Prepare and check files" not in refused.value.reason
    finally:
        plain.close()


def test_a_tsv_that_is_not_utf8_is_refused_when_it_is_given_in_the_words_home_gives_and_is_not_kept(up, tmp_path):
    with pytest.raises(ScaffoldRefused) as refused:
        up.add("amr.tsv", "sample\tplace\ns1\tTroms\u00f8\n".encode("cp1252"))
    home = check_file(_write(tmp_path, "amr.tsv", "sample\tplace\ns1\tTroms\u00f8\n".encode("cp1252")), "amr.tsv", HOME_SCHEMA, test_lab_offered=True)
    assert not home.ok and refused.value.reason == home.error and TEST_LAB_WAY_OUT in refused.value.reason
    assert up.names == [] and not (up.folder / "amr.tsv").exists()      # nothing is left that could block the next file


def test_a_refused_file_does_not_block_the_right_files_that_come_after_it(up):
    with pytest.raises(ScaffoldRefused):
        up.add("amr.tsv", "sample\tplace\ns1\tTroms\u00f8\n".encode("cp1252"))
    up.add("amr.tsv", UTF8_TAB)      # the same name, the right bytes
    up.add("lookup.tsv", b"gene\tclass\na\tx\n")
    assert [i.table_id for i in up.read()] == ["amr", "lookup"]


def test_a_refused_new_version_leaves_the_file_already_taken_as_it_was(up):
    up.add("amr.tsv", UTF8_TAB)
    with pytest.raises(ScaffoldRefused):
        up.add("amr.tsv", "sample\tplace\ns1\tTroms\u00f8\n".encode("cp1252"))
    assert (up.folder / "amr.tsv").read_bytes() == UTF8_TAB and up.names == ["amr.tsv"]
    assert up.read()[0].rows == 2


def test_the_windows_1252_semicolon_file_and_its_utf8_tab_copy_in_blueprint_and_in_home(up, tmp_path):
    """Item 348 (a): what each does, side by side. The original is refused by its name (and, renamed to .tsv, as not UTF-8); the copy is taken. HOME says the same for both."""
    with pytest.raises(ScaffoldRefused):
        up.add("amr.csv", WINDOWS_SEMICOLON)
    with pytest.raises(ScaffoldRefused, match="UTF-8"):
        up.add("amr_renamed.tsv", WINDOWS_SEMICOLON)
    up.add("amr.tsv", UTF8_TAB)
    assert up.read()[0].rows == 2
    home_original = check_file(_write(tmp_path, "amr.csv", WINDOWS_SEMICOLON), "amr.csv", HOME_SCHEMA)
    home_copy = check_file(_write(tmp_path, "amr.tsv", UTF8_TAB), "amr.tsv", HOME_SCHEMA)
    assert not home_original.ok and "separated by semicolons" in home_original.error and home_copy.ok


def _write(folder, name, data):
    path = folder / name
    path.write_bytes(data)
    return path


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------
# Part C (item 350): the recipe is made from the tables only; the joins come later

import yaml

from app.blueprint.new_recipe_flow import PREVIEW_ROWS, create_session, preview_of
from app.blueprint.scaffold import KIND_ADDITIONAL, KIND_DATA, KIND_METADATA, JoinChoice, TableChoice, scaffold, scaffold_tables
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.blueprint import words
from app.blueprint.words import created_line
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

AMR = "sample\tgene\ns1\ta\ns2\tb\n"
META = "sample\tcountry\ns1\tNO\ns2\tSE\n"
LOOKUP = "gene\tclass\na\tx\nb\ty\n"


@pytest.fixture()
def three(up):
    up.add("amr.tsv", AMR.encode())
    up.add("metadata.tsv", META.encode())
    up.add("lookup.tsv", LOOKUP.encode())
    return up


def _choices(up, kinds=(KIND_DATA, KIND_METADATA, KIND_ADDITIONAL)):
    return [TableChoice(up.folder / "amr.tsv", "sample", kind=kinds[0]), TableChoice(up.folder / "metadata.tsv", "sample", kind=kinds[1]),
            TableChoice(up.folder / "lookup.tsv", "gene", kind=kinds[2])]      # an id column given for a look-up is dropped: it takes no part in the completion of the ids


def _model(session, tmp_path):
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def test_the_tables_are_written_in_their_own_sections_with_no_join(three, tmp_path):
    result = scaffold_tables("r", _choices(three), tmp_path / "out")
    recipe = yaml.safe_load(result.recipe_file.read_text(encoding="utf-8"))
    assert list(recipe["data_schemas"]) == ["amr"] and list(recipe["metadata_schema"]["input_fields"]) == ["sample", "country"]
    assert list(recipe["additional_datasets_schemas"]) == ["lookup"]
    assert "joins" not in recipe                                                      # no join: it is the next step
    assert [k for k in recipe if k in ("data_schemas", "metadata_schema", "additional_datasets_schemas")] == ["data_schemas", "metadata_schema", "additional_datasets_schemas"]
    look = recipe["additional_datasets_schemas"]["lookup"]
    assert "completion" not in look and not any(f.get("is_entity_id") for f in look["input_fields"].values())      # a look-up has no id column (E07)
    assert recipe["data_schemas"]["amr"]["input_fields"]["sample"]["is_entity_id"] is True
    assert set(result.recipe_ids) == {"amr", "metadata_schema", "lookup"}


def test_two_metadata_tables_or_an_unknown_kind_are_refused_and_nothing_is_written(three, tmp_path):
    with pytest.raises(ScaffoldRefused, match="only one metadata"):
        scaffold_tables("r", _choices(three, (KIND_METADATA, KIND_METADATA, KIND_ADDITIONAL)), tmp_path / "out")
    with pytest.raises(ScaffoldRefused, match="not a kind of table"):
        scaffold_tables("r", _choices(three, (KIND_DATA, "other", KIND_ADDITIONAL)), tmp_path / "out")
    assert not (tmp_path / "out").exists() or list((tmp_path / "out").iterdir()) == []


def test_a_new_session_of_source_tables_alone_is_valid_and_a_metadata_without_its_join_is_shown_not_hidden(three, tmp_path):
    store = DraftStore(tmp_path / "bp")
    alone = create_session(store, "plain", None, [_choices(three)[0], _choices(three)[2]])
    model = _model(alone.session, tmp_path)
    assert model.check_line().startswith("0 errors")                               # a recipe of source tables alone is valid
    with_meta = create_session(store, "withmeta", None, _choices(three))
    model = _model(with_meta.session, tmp_path)
    assert with_meta.notes and any("join" in n for n in with_meta.notes)           # the notes say the join comes next
    home = model.home_says()
    assert home.refused and "S11" in str(home.text if hasattr(home, "text") else home)      # HOME's gate refuses a metadata no join lists; BLUEPRINT holds it


def test_the_step_by_step_flow_ends_in_a_recipe_the_checker_accepts_once_the_join_is_added(three, tmp_path):
    store = DraftStore(tmp_path / "bp")
    created = create_session(store, "r", None, [_choices(three)[0], _choices(three)[1]])
    model = _model(created.session, tmp_path)
    sel = model.selection("tier:schema:amr:tier1")
    made = model.branch(sel, "new_join", new_id="amr_meta", others=["metadata_schema"], label="AMR with metadata", description="the isolates with their country")
    assert made.__class__.__name__ == "Done", getattr(made, "text", made)
    joined = model.selection("tier:join:amr_meta:tier1")
    step = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample"], "how": "left", "maintain_order": "left_right"}
    done = model.add_step(joined, step)
    assert done.__class__.__name__ == "Done", getattr(done, "text", done)
    assert model.check_line().startswith("0 errors"), model.check_line()
    assert "S11" not in str(model.home_says())


def test_the_old_way_with_joins_still_writes_them(three, tmp_path):
    """`scaffold` (the joins in one go) is kept for the callers that need it; it is not used by the screen any more."""
    result = scaffold("r", [TableChoice(three.folder / "amr.tsv", "sample"), TableChoice(three.folder / "lookup.tsv", None)],
                      [JoinChoice("lookup", "amr", "gene", "gene", "left")], tmp_path / "out")
    assert "joins" in yaml.safe_load(result.recipe_file.read_text(encoding="utf-8"))


def test_the_preview_shows_the_first_rows_as_read_and_the_proposed_type_of_each_column(up):
    assert PREVIEW_ROWS == 20
    rows = "".join(f"{i:03d}\t{i * 0.5}\tA{i}\n" for i in range(1, 31))
    up.add("long.tsv", ("isolate\tweight\tcode\n" + rows).encode())
    up.add("short.tsv", AMR.encode())
    long_one, short_one = up.read()
    pv = preview_of(long_one)
    assert len(pv.first_rows) == PREVIEW_ROWS and pv.rows == 30
    assert pv.first_rows[0] == ("001", "0.5", "A1") and pv.first_rows[-1][0] == "020"      # as the file reads: the leading zeros are kept, nothing is converted
    assert pv.headers == ("isolate", "weight", "code") and pv.types == ("String", "Float64", "String")
    short = preview_of(short_one)
    assert len(short.first_rows) == 2 and short.rows == 2
    assert "first 20 of 30" in words.preview_line(20, 30) and "All 2 rows" in words.preview_line(2, 2)
    assert len(preview_of(long_one, limit=5).first_rows) == 5


# -- the review fixes (H1, H2, M2, M3, the words)

def test_two_names_never_share_the_inputs_of_a_card():
    assert card_key("amr.tsv", ()) == "amr_tsv"
    first = card_key("a-b.tsv", ())
    assert card_key("a_b.tsv", (first,)) == "a_b_tsv_2" != first
    assert card_key("a b.tsv", (first, "a_b_tsv_2")) == "a_b_tsv_3"


def test_equal_table_ids_are_said_for_each_file_and_the_metadata_is_left_out():
    found = id_clashes([("a-b.tsv", "a_b", ""), ("a_b.tsv", "a_b", "data"), ("c.tsv", "c", "data")])
    assert set(found) == {"a-b.tsv", "a_b.tsv"} and "a-b.tsv and a_b.tsv" in found["a-b.tsv"]
    assert id_clashes([("x.tsv", "a", "metadata"), ("y.tsv", "a", "data")]) == {}
    assert id_clashes([("x.tsv", "", ""), ("y.tsv", "", "")]) == {}


def test_two_files_with_one_table_id_are_both_read_and_create_refuses_them(up, tmp_path):
    up.add("a-b.tsv", b"sample\tn\ns1\t1\n")
    up.add("a_b.tsv", b"sample\tn\ns1\t1\n")
    assert [i.table_id for i in up.read()] == ["a_b", "a_b"]
    with pytest.raises(ScaffoldRefused) as refused:
        create_session(DraftStore(tmp_path / "bp"), "x", None, [TableChoice(p, "sample") for p in up.paths()])
    assert "both give the table id 'a_b'" in refused.value.reason


def test_a_file_named_like_the_metadata_table_is_shown_and_does_not_hide_the_others(up):
    up.add("metadata_schema.tsv", b"sample\tn\ns1\t1\n")
    up.add("amr.tsv", b"sample\tn\ns1\t1\n")
    assert [i.table_id for i in up.read()] == ["metadata_schema", "amr"]


def test_the_preview_says_text_for_the_id_column_as_the_recipe_will(up):
    up.add("nums.tsv", b"sample\tn\n1\t5\n")
    info = up.read()[0]
    assert preview_of(info).types == ("Int64", "Int64")
    chosen = preview_of(info, id_column="sample", table_id="typed")
    assert chosen.types == ("String", "Int64") and chosen.table_id == "typed" and "written as text" in chosen.notes[0]


def test_a_file_with_a_header_only_says_nothing_about_every_row(up):
    up.add("empty.tsv", b"sample\tn\n")
    info = up.read()[0]
    assert info.rows == 0 and not any("every row" in column_note(c, info.rows) for c in info.columns)
    assert not any("every row" in n for n in preview_of(info).notes)


def test_the_metadata_line_stays_until_a_left_join_step_brings_the_metadata_in(three, tmp_path):
    session = create_session(DraftStore(tmp_path / "bp"), "w", None, _choices(three)).session
    model = _model(session, tmp_path)
    assert model.metadata_needs_join()
    assert model.branch(model.selection("tier:schema:amr:tier1"), "new_join", new_id="j", others=["metadata_schema"], label="J", description="d").__class__.__name__ == "Done"
    assert model.metadata_needs_join()                                       # a join with no step does not bring it in
    step = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample"], "how": "left", "maintain_order": "left_right"}
    assert model.add_step(model.selection("tier:join:j:tier1"), step).__class__.__name__ == "Done"
    assert not model.metadata_needs_join()
    assert created_line(3, True) == ""


def test_the_words_shown_to_the_user_hold_no_rule_code(three, tmp_path):
    result = scaffold_tables("codes", _choices(three), tmp_path / "out")
    shown = " ".join(result.notes) + words.METADATA_JOIN_LINE + words.NEXT_JOIN_LINE
    assert not re.search(r"\b(J|S|E|T|D-)\d{2,}\b", shown), shown


def test_the_line_after_create_for_each_kind_of_recipe():
    assert created_line(1, False) == words.NEXT_JOIN_LINE_ONE_TABLE and "plot" in created_line(1, False)
    assert created_line(3, False) == words.NEXT_JOIN_LINE
    assert created_line(2, True) == ""


def test_the_metadata_is_not_offered_a_table_with_no_id_column():
    """The recipe check refuses a metadata table without an id column (S13), so the choice is not offered for it; the other kinds, and a table whose kind is not chosen yet, keep it."""
    for kind in ("", KIND_DATA, KIND_ADDITIONAL):
        assert list(id_column_choices(["sample", "country"], kind)) == ["", words.NO_ID_CHOICE, "sample", "country"], kind
    assert list(id_column_choices(["sample", "country"], KIND_METADATA)) == ["", "sample", "country"]
    assert list(id_column_choices([], KIND_METADATA)) == [""]
