"""BLUEPRINT says at a join how many lines became how many (D-1811, item 410), and at the other steps the rows before and after.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_join_lines.py -q
"""
import copy

import polars as pl
import pytest
import yaml

from app.blueprint import preview_service
from app.modules.app_root import FOLDERS
from app.blueprint.preview_service import Place, PreviewService, StepRows
from app.blueprint.screen_model import added_lines_words, step_count_lines
from app.tests.blueprint_recipe_fixture import CLEAN, M_DATA, T_DATA, write_source
from app.tests.test_blueprint_preview_service import _fresh_cache, quiet, session_of  # noqa: F401 - the fixture empties the recipe cache
from blueprint_arch.draft_session import DraftStore
from utils.example_data import example_data_text


def counted(tmp_path, place, **data):
    return quiet(PreviewService(session_of(tmp_path, CLEAN, **data)).step_rows, place)


def counted_with(tmp_path, steps, **data):
    return quiet(PreviewService(session_of(tmp_path, steps, **data)).step_rows, Place("C", 1))


def test_a_join_that_multiplies_lines_says_both_numbers(tmp_path):
    rows = counted(tmp_path, Place("C", 1), m_data=M_DATA + "S2\tNO\nS2\tNO\n")     # the metadata holds S2 three times; T has 6 lines in its file and one added for s9
    assert rows.failed is None
    assert step_count_lines(rows) == [f"Step 1 (polars_join): 7 lines became 9 at this join. {added_lines_words(rows.added[1], 9)}",
                                      "Step 2 (polars_sort): 9 rows before, 9 after (0 removed)."]


def test_a_join_that_keeps_the_number_of_lines_says_it_too(tmp_path):
    rows = counted(tmp_path, Place("C", 1))
    assert step_count_lines(rows)[0].startswith("Step 1 (polars_join): 7 lines became 7 at this join.")


def test_the_steps_of_a_table_are_said_in_numbers(tmp_path):
    """The screen wrote the whole count record where the number goes."""
    rows = counted(tmp_path, Place("c_clean", 2))
    start, filtered, ordered = (count for _number, _action, count in rows.rows)
    assert step_count_lines(rows) == [f"Step 1 (modif_filter): {start} rows before, {filtered} after ({start - filtered} removed).",
                                      f"Step 2 (polars_sort): {filtered} rows before, {ordered} after (0 removed)."]


@pytest.mark.parametrize("start, rows, said", [
    (None, ((1, "polars_join", 8),), ["Step 1 (polars_join): 8 rows after."]),          # the rows before are not known: no join line
    (1, ((1, "polars_join", 3),), ["Step 1 (polars_join): 1 line became 3 at this join."]),
    (None, ((1, "polars_join", 8), (2, "polars_join_asof", 5)), ["Step 1 (polars_join): 8 rows after.", "Step 2 (polars_join_asof): 8 lines became 5 at this join."]),
    (None, ((0, None, 2), (1, "polars_explode", 7)), ["Step 1 (polars_explode): 7 rows after."]),
    (None, ((0, None, 2),), []),
    (None, (), []),
])
def test_the_sentences(start, rows, said):
    assert step_count_lines(StepRows(Place("C", 1), rows, start=start)) == said


# --------------------------------------------------------------------------- the lines the completion of the ids added are no match

MARKED = '("missing in original table")'
NONE_ADDED = "".join(line for line in M_DATA.splitlines(keepends=True) if not line.startswith("s9")) + " s1\tNO\n"      # both tables hold the same ids


def test_a_join_says_how_many_of_its_lines_hold_an_added_line(tmp_path):
    """The data table lacks s9 and the metadata lacks " s1": a line is added to each, and both are in the joined table, where the second looks like a match."""
    rows = counted(tmp_path, Place("C", 1))
    assert rows.added == {1: 2}
    lines = step_count_lines(rows)
    assert lines[0] == f"Step 1 (polars_join): 7 lines became 7 at this join. 2 of the 7 lines hold a line added for an id that a table lacks {MARKED}: not a match between the files."
    assert "added" not in lines[1]


def test_a_join_with_nothing_added_says_nothing_about_it(tmp_path):
    rows = counted(tmp_path, Place("C", 1), m_data=NONE_ADDED)
    assert rows.added == {}
    assert step_count_lines(rows)[0] == "Step 1 (polars_join): 6 lines became 6 at this join."


def test_when_the_marking_column_was_dropped_before_the_join_it_is_said_in_words(tmp_path):
    """The steps of the data table drop the column that marks its added lines: the line is still in the join, and the number is not known from the result."""
    drop = {"action": "polars_drop", "columns": ["T_not_in_original_data"]}
    session = session_of(tmp_path, dict(CLEAN, t1=[*CLEAN["t1"], drop]))
    rows = quiet(PreviewService(session).step_rows, Place("C", 1))
    assert rows.failed is None and rows.added == {1: None}
    assert "The count may include lines added for ids that a table lacks" in step_count_lines(rows)[0]


@pytest.mark.parametrize("added, said", [
    (1, f"1 of the 9 lines holds a line added for an id that a table lacks {MARKED}: not a match between the files."),
    (None, f"The count may include lines added for ids that a table lacks {MARKED}: those are not matches between the files."),
])
def test_the_sentence_of_added_lines(added, said):
    counts = StepRows(Place("C", 1), ((1, "polars_join", 9),), start=8, added={1: added})
    assert step_count_lines(counts) == [f"Step 1 (polars_join): 8 lines became 9 at this join. {said}"]


# --------------------------------------------------------------------------- the count is information: it never fails a step and never blames the recipe

T_MARK = "T_not_in_original_data"
CAST_MARK = {"action": "polars_cast", "columns": [T_MARK], "dtype": "String"}
RENAME_MARK = {"action": "polars_rename", "mapping": {T_MARK: "was_added"}}


@pytest.mark.parametrize("steps", [dict(t1=[*CLEAN["t1"], CAST_MARK]), dict(t1=[*CLEAN["t1"], RENAME_MARK]),
                                   dict(c1=[{**CLEAN["c1"][0]}, CAST_MARK, *CLEAN["c1"][1:]])], ids=["cast-before", "renamed", "cast-after"])
def test_a_marking_column_that_a_step_changed_is_said_in_words(tmp_path, steps):
    session = session_of(tmp_path, dict(CLEAN, **steps))
    rows = quiet(PreviewService(session).step_rows, Place("C", 1))
    assert rows.failed is None, rows.failed.text
    assert len(rows.rows) == len(steps.get("c1", CLEAN["c1"]))
    if "c1" in steps:      # at the join itself the column is still true or false
        assert rows.added == {1: 2}
    else:
        assert rows.added == {1: None}


@pytest.mark.parametrize("fault", ["at the count", "before the count"])
def test_a_fault_of_the_count_is_said_in_words_and_fails_no_step(tmp_path, monkeypatch, fault):
    def broken(*_args):
        if fault == "before the count":
            raise RuntimeError("a fault of the app")
        return True, pl.col("no_such_column").sum()
    monkeypatch.setattr(preview_service, "_added_lines", broken)
    rows = counted(tmp_path, Place("C", 1))
    assert rows.failed is None
    assert [n for _k, _action, n in rows.rows] == [7, 7]
    assert rows.added == {1: None}


# --------------------------------------------------------------------------- which tables a step can hold added lines of

def test_a_table_joined_at_a_later_step_is_not_counted_before_it(tmp_path):
    """Only the metadata lacks an id, and it joins at step 2: nothing added can be in the table after step 1."""
    other = {"action": "polars_join", "right_ingredient": "U", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
    source = write_source(tmp_path / "source", dict(CLEAN, c1=[other, *CLEAN["c1"]]), t_data=T_DATA + "s9\tA\t1.0\n", m_data=M_DATA)
    raw = yaml.safe_load(source.read_text())
    table = copy.deepcopy(raw["data_schemas"]["T"])
    table["completion"] = {"marker": "U_not_in_original_data", "meaning": "no second result"}
    table["input_fields"] = {"sample_id": table["input_fields"]["sample_id"]}
    table["tier1"] = {"steps": []}
    raw["data_schemas"]["U"] = table
    raw["joins"]["C"]["from"] = ["T", "U", "metadata_schema"]
    source.write_text(yaml.safe_dump(raw, sort_keys=False))
    (source.parent / "data" / "U.tsv").write_text("".join(line.split("\t")[0] + "\n" for line in (T_DATA + "s9\tA\t1.0\n").splitlines()))
    (source.parent / "messy.data.yaml").write_text(example_data_text("messy", {"T": "data/T.tsv", "U": "data/U.tsv", "metadata_schema": "data/M.tsv"}))
    session = quiet(DraftStore(tmp_path / "app" / FOLDERS["blueprint"]).import_recipe, source).session
    rows = quiet(PreviewService(session).step_rows, Place("C", 1))
    assert rows.failed is None, rows.failed.text
    assert rows.added == {2: 1}      # " s1", which the metadata does not have
    assert "added" not in step_count_lines(rows)[0]


@pytest.mark.parametrize("suffix", [None, "_again"])
def test_a_table_joined_with_itself_counts_the_added_lines_of_both_sides(tmp_path, suffix):
    """A full join on the group: the added line of each side has no group, so it stands alone in the result, marked in the column of its own side only."""
    itself = {"action": "polars_join", "right_ingredient": "T", "on": ["group"], "how": "full", "maintain_order": "left_right", **({"suffix": suffix} if suffix else {})}
    rows = counted_with(tmp_path, dict(CLEAN, c1=[CLEAN["c1"][0], itself]))
    assert rows.failed is None, rows.failed.text
    assert rows.added[1] == 2
    assert rows.added[2] == 4      # " s1" (added to the metadata) matches two lines of the group A, and the added s9 stands alone once from each side


def test_the_marking_column_of_a_table_with_no_added_line_is_not_needed(tmp_path):
    drop = {"action": "polars_drop", "columns": [T_MARK]}
    only_metadata_lacks = M_DATA.replace("s9\tFI\n", "")
    rows = counted_with(tmp_path, dict(CLEAN, t1=[*CLEAN["t1"], drop]), m_data=only_metadata_lacks)
    assert rows.added == {1: 1}
