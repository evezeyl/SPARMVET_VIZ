"""The input-field edits of BLUEPRINT give the verdict of HOME's own read (BP-S11c, design 2.5, D-1153).

The table the edits produce is read with `ingestion.ingestor.ingest_file`, the read HOME's Data Import gate and data check end in: a
corrected type changes its result as the edit says, and a deleted field gives the "not imported" warning that names the same columns as
`utils.field_suggest.columns_not_imported`. Nothing of HOME is touched.

# @deps
# consumes: libs/utils/src/utils/recipe_edit.py, libs/utils/src/utils/field_suggest.py, libs/ingestion/src/ingestion/ingestor.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (2.5)
# @end_deps
"""
import contextlib
import io

import pytest
import yaml
from ingestion.ingestor import IngestionError, ingest_file

from utils.field_suggest import columns_not_imported, not_imported_sentence
from utils.recipe_edit import Journal, change_for, delete_field, prefill_input_fields, set_field_type

DATA = "Sample ID\tYear\tCountry\n" + "".join(f"s{i}\t{2000 + i}\tDK\n" for i in range(5))
TABLE = ("data_schemas", "T")


@pytest.fixture
def world(tmp_path):
    folder = tmp_path / "r"
    folder.mkdir()
    recipe = folder / "r.yaml"
    recipe.write_text("id: r\ndata_schemas:\n  T:\n    source: {type: local_tsv}\n    null_values: []\n    strip: true\n    tier1: {steps: []}\n")
    data = tmp_path / "t.tsv"
    data.write_text(DATA)
    journal = Journal(folder, tmp_path / "j")

    class W:
        pass

    w = W()
    w.recipe, w.data, w.journal = recipe, data, journal
    w.apply = lambda edit: journal.commit(change_for(recipe, edit))
    w.schema = lambda: yaml.safe_load(recipe.read_text())["data_schemas"]["T"]
    w.read = lambda: ingest_file(data, "T", w.schema()).collect()
    w.apply(prefill_input_fields(recipe, TABLE, data))
    return w


def run(call):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = call()
    return result, out.getvalue()


def test_the_prefilled_fields_are_read_by_home_as_the_suggestion_says(world):
    got, out = run(world.read)
    assert got.columns == ["sample_id", "year", "country"] and got["year"].to_list() == [2000, 2001, 2002, 2003, 2004]
    assert got.schema["year"].is_integer() and "not imported" not in out


def test_a_wrong_type_is_a_read_problem_and_the_corrected_type_reads(world):
    world.apply(set_field_type(TABLE, "country", "Int64"))
    with pytest.raises(IngestionError):
        run(world.read)                                              # HOME's read refuses what the type says
    world.apply(set_field_type(TABLE, "country", "String"))
    got, _ = run(world.read)
    assert got["country"].to_list() == ["DK"] * 5
    world.journal.undo()
    with pytest.raises(IngestionError):
        run(world.read)                                              # one undo: the wrong type is back, and so is the refusal


def test_a_deleted_field_gives_the_not_imported_line_and_home_says_the_same(world):
    world.apply(delete_field(TABLE, "year"))
    world.apply(delete_field(TABLE, "country"))
    schema = world.schema()
    left = columns_not_imported(["Sample ID", "Year", "Country"], schema["input_fields"])
    assert left == ["Year", "Country"]
    assert not_imported_sentence(left) == "2 columns of the file are not imported: Year, Country."
    got, out = run(world.read)                                       # the verdict of HOME: read, with a warning
    assert got.columns == ["sample_id"]
    assert "2 file columns of 'T' are not declared in input_fields and were not imported: ['Year', 'Country']" in out


def test_no_deleted_field_no_line(world):
    assert not_imported_sentence(columns_not_imported(["Sample ID", "Year", "Country"], world.schema()["input_fields"])) == ""
