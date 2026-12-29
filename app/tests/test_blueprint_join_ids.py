"""BLUEPRINT: how many ids match while a join is designed (BLUEPRINT-JOIN-ID-COUNT, D-1791), without Shiny.

What is tested (the design expects, before the run): the counts are those of the key of the table BEFORE the step against the second table, on the example data as the join sees them (the
lines the completion added are said); each value counted once; missing values apart; keys of different types not counted; a table that cannot be built says why in one line.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_join_ids.py -q

# @deps
# consumes: app/blueprint/join_ids.py, app/blueprint/screen_model.py, app/tests/blueprint_recipe_fixture.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import polars as pl

from app.blueprint import screen_model
from app.blueprint.join_ids import count_keys, count_lines, key_problem
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CAST_GROUP, CLEAN, JOIN_META, KEEP_ALL, M_DATA, NOT_GROUP_B, SORT_IDS, T_DATA, write_source
from blueprint_arch.draft_session import DraftStore
from utils.entity_words import EntityWords

WORDS = EntityWords("sample", "samples")


def lf(**columns):
    return pl.LazyFrame(columns)


def counts(left, right, keys=("id",), **kw):
    return count_keys(left, right, keys, keys, **kw)


def test_each_value_is_counted_once_both_ways():
    c = counts(lf(id=["a", "a", "a", "b", "c"]), lf(id=["a", "b", "b", "z", "y"]))
    assert (c.left.values, c.left.found) == (3, 2)
    assert (c.right.values, c.right.found) == (4, 2)


def test_missing_values_are_counted_apart_and_match_nothing():
    c = counts(lf(id=["a", None, None]), lf(id=[None, "a"]))
    assert (c.left.values, c.left.found, c.left.missing) == (1, 1, 2)
    assert (c.right.values, c.right.found, c.right.missing) == (1, 1, 1)


def test_nulls_equal_makes_missing_a_value():
    c = counts(lf(id=["a", None]), lf(id=pl.Series([None], dtype=pl.String)), nulls_equal=True)
    assert (c.left.values, c.left.found, c.left.missing) == (2, 1, 0)
    assert "nulls_equal" in " ".join(count_lines(c, ["id"], "R", WORDS, True, nulls_equal=True))


def test_all_missing_and_no_match_and_an_empty_table():
    c = counts(lf(id=pl.Series([None, None], dtype=pl.String)), lf(id=["a"]))
    assert (c.left.values, c.left.found, c.left.missing, c.right.found) == (0, 0, 2, 0)
    none = counts(lf(id=["a"]), lf(id=["b"]))
    assert (none.left.found, none.right.found) == (0, 0)
    empty = counts(lf(id=pl.Series([], dtype=pl.String)), lf(id=["b"]))
    assert (empty.left.values, empty.right.values, empty.right.found) == (0, 1, 0)


def test_a_key_of_two_columns_counts_combinations():
    left = lf(a=["x", "x", "y"], b=["1", "2", "1"])
    right = lf(c=["x", "y"], d=["1", "2"])
    c = count_keys(left, right, ["a", "b"], ["c", "d"])
    assert (c.left.values, c.left.found, c.right.values, c.right.found) == (3, 1, 2, 1)
    assert count_lines(c, ["a", "b"], "R", WORDS, False)[0].startswith("Different combinations of a, b in this table, also found in R: 1 of 3.")


def test_the_words_use_the_entity_word_only_for_the_entity_id():
    c = counts(lf(id=["a", "b"]), lf(id=["a"]))
    assert count_lines(c, ["id"], "R", WORDS, True) == ["Samples in this table, also found in R: 1 of 2. (Example data, each value once.)",
                                                        "Samples in R, also found in this table: 1 of 1."]
    assert count_lines(c, ["gene"], "R", WORDS, False)[0].startswith("Different values of gene in this table")


def test_missing_values_have_a_line_only_when_there_are_any_and_there_are_at_most_four_lines():
    left = lf(id=["a", "b", None])
    right = lf(id=["a", "b"], added=[True, False])
    lines = count_lines(count_keys(left, right, ["id"], ["id"], right_markers=["added"]), ["id"], "R", WORDS, True)
    assert len(lines) == 4 and lines[3] == "Lines with no value in the key, which match nothing: 1 in this table, 0 in R."


def test_values_found_only_on_added_lines_are_said():
    left = lf(id=["a", "b"])
    right = lf(id=["a", "b", "b"], added=[True, True, False])      # b also has an original line, a has only an added one
    c = counts(left, right, right_markers=["added"])
    assert (c.left.found, c.left.added, c.right.added) == (2, 1, 0)
    assert count_lines(c, ["id"], "R", WORDS, True)[2] == "Of those found, only on lines the app added for samples missing in an original table: 1 in R."


def test_added_lines_that_cannot_be_told_are_said_and_not_counted_as_none():
    c = count_keys(lf(id=["a"]), lf(id=["a"]), ["id"], ["id"], right_markers=None)
    assert (c.left.added, c.right.added) == (None, 0)
    assert "cannot tell how many of those found in R are only on lines it added" in count_lines(c, ["id"], "R", WORDS, True)[2]
    none = count_keys(lf(id=["a"]), lf(id=["b"]), ["id"], ["id"], left_markers=None, right_markers=None)
    assert (none.left.added, none.right.added) == (0, 0)      # nothing found: nothing to tell
    assert len(count_lines(none, ["id"], "R", WORDS, True)) == 2


def test_keys_that_cannot_be_counted_say_why():
    assert key_problem(lf(id=["a"]), lf(id=["a"]), ["id"], ["id"], "R") == ""
    assert "(J09)" in key_problem(lf(id=["a"]), lf(id=[1]), ["id"], ["id"], "R")
    assert "'nope' is not a column of R" in key_problem(lf(id=["a"]), lf(id=["a"]), ["id"], ["nope"], "R")
    assert "differ in length" in key_problem(lf(id=["a"]), lf(id=["a"]), ["id"], [], "R")


# ---- through the screen's model, on a draft with example data

def model(tmp_path, t_data=T_DATA, m_data=M_DATA, **steps):
    recipe = write_source(tmp_path / "src", dict(CLEAN, **steps), t_data=t_data, m_data=m_data)
    session = DraftStore(tmp_path / "bp").import_recipe(recipe, name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def selection(m, start):
    return m.selection(next(n.key for n in m.tree() if n.key.startswith(start)))


def join_of(m, index=0, **step):
    return m.join_id_lines(selection(m, "tier:join:C:tier1"), index, dict(JOIN_META, **step))


def test_the_counts_of_the_join_are_those_of_the_tables_as_the_join_sees_them(tmp_path):
    lines = join_of(model(tmp_path))
    # T holds " s1", S2, s3 to s6 and, added by the completion, s9; the metadata holds S2 to s6 and s9 and, added, " s1": both tables hold the same 7 ids
    assert lines == ["Entities in this table, also found in the metadata (metadata_schema): 7 of 7. (Example data, each value once.)",
                     "Entities in the metadata (metadata_schema), also found in this table: 7 of 7.",
                     "Of those found, only on lines the app added for entities missing in an original table: 1 in the metadata (metadata_schema), 1 in this table."]


def test_the_left_table_is_the_table_after_the_steps_before_the_join(tmp_path):
    m = model(tmp_path)
    lines = m.join_id_lines(selection(m, "tier:join:C:tier1"), 2, JOIN_META)      # after the join of the recipe and its sort
    assert lines[0].endswith("7 of 7. (Example data, each value once.)")
    m2 = model(tmp_path / "two", t1=[NOT_GROUP_B, SORT_IDS])                      # T's own tier 1 removes the rows of group B (and the rows with no group)
    lines = join_of(m2)
    assert lines[0].startswith("Entities in this table, also found in the metadata (metadata_schema): 3 of 3.")
    assert lines[1] == "Entities in the metadata (metadata_schema), also found in this table: 3 of 7."
    assert lines[2].endswith("original table: 1 in the metadata (metadata_schema).")


def select(*columns):
    return {"action": "polars_select", "exprs": list(columns)}


def test_a_step_before_the_join_that_drops_the_marker_is_said(tmp_path):
    lines = join_of(model(tmp_path, t1=[KEEP_ALL, select("sample_id", "group", "score")]))
    assert lines[0].startswith("Entities in this table, also found in the metadata (metadata_schema): 7 of 7.")
    assert "1 in the metadata (metadata_schema)." in lines[2] and "cannot tell how many of those found in this table are only on lines it added for entities" in lines[2]
    assert "1 in this table" not in lines[2]


def test_a_group_by_before_the_join_drops_the_marker_too(tmp_path):
    group = {"action": "polars_group_by", "by": ["sample_id"], "named_aggs": {"n": "pl.len()"}, "maintain_order": True}
    lines = join_of(model(tmp_path, t1=[group]))
    assert "cannot tell how many of those found in this table" in lines[2], lines


def test_a_marker_dropped_in_the_second_table_or_by_an_earlier_step_of_the_join_is_said(tmp_path):
    m = model(tmp_path, c1=[JOIN_META, select("sample_id", "group", "score", "country"), SORT_IDS])
    later = m.join_id_lines(selection(m, "tier:join:C:tier1"), 2, JOIN_META)
    assert "cannot tell how many of those found in this table" in later[2], later
    m = model(tmp_path / "two")
    raw_step = select("sample_id", "country")
    m.add_step(m.selection(next(n.key for n in m.tree() if n.key.startswith("tier:metadata") or n.key == "tier:schema:metadata_schema:tier1")), raw_step)
    lines = join_of(m)
    assert "cannot tell how many of those found in the metadata (metadata_schema)" in lines[2], lines


def test_a_join_of_a_join_and_a_named_place(tmp_path):
    m = model(tmp_path, t1=[NOT_GROUP_B, SORT_IDS])      # the joined table C holds only the rows T keeps, and the steps of the named place keep the rows with a score: the left table is the one after them
    sel = selection(m, "tier:named_t2:c_clean")
    lines = m.join_id_lines(sel, None, {"action": "polars_join", "right_ingredient": "C", "on": ["sample_id"], "how": "left"})
    assert lines[0].startswith("Entities in this table, also found in C: 2 of 2.")


def test_a_failed_step_before_the_join_is_said_in_the_apps_words(tmp_path):
    lines = join_of(model(tmp_path, t1=[KEEP_ALL, CAST_GROUP]))
    assert lines == ["Not counted: the table before this step cannot be built: step 2 of tier 1 of T fails. Its Table tab says why."]


def test_a_failed_step_of_the_join_before_this_one_has_no_engine_text(tmp_path):
    m = model(tmp_path, c1=[JOIN_META, CAST_GROUP])
    lines = m.join_id_lines(selection(m, "tier:join:C:tier1"), 2, JOIN_META)
    assert len(lines) == 1 and lines[0].startswith("Not counted:") and "Its Table tab says why." in lines[0], lines
    assert not any(word in lines[0] for word in ("conversion", "strict_cast", "col(")), lines


def test_above_the_limit_one_line_says_that_the_ids_are_not_counted(tmp_path, monkeypatch):
    m = model(tmp_path)
    monkeypatch.setattr(screen_model, "COUNT_ROWS_LIMIT", 11)      # T and the metadata hold 6 rows each
    assert join_of(m) == ["The ids are not counted for tables of this size: the data files of the tables of this step hold 12 rows (counted up to 11)."]
    monkeypatch.setattr(screen_model, "COUNT_ROWS_LIMIT", 12)
    assert join_of(m)[0].startswith("Entities in this table")


def test_the_rows_of_the_data_files_are_counted_without_a_last_line_end(tmp_path):
    m = model(tmp_path, t_data=T_DATA.rstrip("\n"), m_data="sample_id\tcountry\n")
    assert m.preview_service.data_rows(["T", "metadata_schema", "T"]) == 6
    assert m.preview_service.data_rows(["nothing"]) == 0


def test_nothing_is_counted_again_until_something_that_matters_changes(tmp_path, monkeypatch):
    m = model(tmp_path)
    first = join_of(m)
    built: list = []
    real = m.preview_service.frame
    monkeypatch.setattr(m.preview_service, "frame", lambda place: built.append(place) or real(place))
    assert join_of(m) == first and not built
    m.write_values([(("analysis_groups", "g", "plots", "p", "ui_label"), "Other name")], "Rename the plot")
    assert join_of(m) == first and not built, "the name of a plot changes no table"
    assert join_of(m, **{"nulls_equal": True}) != first and built, "another choice is counted"
    built.clear()
    data = next(m.session.recipe_folder.rglob("T.tsv"))
    data.write_text(data.read_text() + "s77\tA\t1.0\n")
    assert "8 of 8" in join_of(m)[0] and built, "other data is counted"


def test_nothing_chosen_and_an_other_kind_of_join(tmp_path):
    m = model(tmp_path)
    sel = selection(m, "tier:join:C:tier1")
    assert m.join_id_lines(sel, 0, {"action": "polars_join"}) == ["Choose the second table and the key columns to see how many ids match."]
    assert "polars_join only" in m.join_id_lines(sel, 0, {"action": "modif_join_where", "right_ingredient": "metadata_schema"})[0]
    assert m.join_id_lines(sel, 0, {"action": "polars_sort"}) == []


def test_a_key_column_that_is_not_there_and_different_types(tmp_path):
    m = model(tmp_path)
    assert "'nope' is not a column of the metadata (metadata_schema)" in join_of(m, **{"on": ["nope"]})[0]
    assert "(J09)" in m.join_id_lines(selection(m, "tier:join:C:tier1"), 1, {"action": "polars_join", "right_ingredient": "T", "left_on": ["score"], "right_on": ["sample_id"]})[0]


def test_a_metadata_table_that_cannot_be_built_is_named_as_the_metadata(tmp_path):
    m = model(tmp_path)
    m.add_step(m.selection(next(n.key for n in m.tree() if n.key == "tier:schema:metadata_schema:tier1")), {"action": "polars_cast", "columns": ["country"], "dtype": "Int64"})
    lines = join_of(m)
    assert len(lines) == 1 and lines[0].startswith("Not counted: the metadata (metadata_schema) cannot be built"), lines


def test_no_example_data_gives_one_line_and_no_error(tmp_path):
    m = model(tmp_path)
    for path in (m.session.recipe_folder).rglob("*.tsv"):
        path.unlink()
    lines = join_of(m)
    assert len(lines) == 1 and lines[0].startswith("Not counted:") and "\n" not in lines[0], lines
