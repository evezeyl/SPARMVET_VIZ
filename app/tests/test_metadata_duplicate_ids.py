"""A metadata file that repeats an entity id is refused as a FILE, the recipe stays (D-0775, D-0828, D-0763; the words are PROVISIONAL).

What is checked, through the real data check of a recipe (`check_data_analysis_recipe_data`) and the real Data Import check (`check_candidates`), on small recipes
written in a temporary folder and on the demo recipe: a repeated id in the metadata is a problem of kind `wrong_file` for the table `metadata_schema` (never of
the recipe), it names each id with its file lines (header counted) and whether the rows are identical or in which columns they differ, ids that differ only by
spaces are the same id as read when the table strips, a missing id is not a repeat, a repeat in a DATA table is not refused by this check (only the metadata
is), a clean metadata and the demo metadata give no problem, the file is not changed, and an upload with a repeat is refused at Data Import with the same words
and nothing is kept in the store (also when the upload is for another table that shares the metadata file). The reason it matters: a left join of a metadata with
a repeated id multiplies the rows of the data table (3 rows became 5), which the figure would show without a word.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_metadata_duplicate_ids.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.data_import_check import Candidate, apply_import, check_candidates
from app.modules.orchestrator import DataOrchestrator
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
COLUMNS = {"sample_id": "String", "year": "Int64"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def make(tmp_path, meta_text, data_text="sample_id\tyear\ns1\t1\n", strip=False, extra_table_on_meta_file=False):
    """A recipe `w`: one data table A and a metadata file with the text given; optionally a second data table that reads the metadata file."""
    d = tmp_path / "data"
    d.mkdir(exist_ok=True)
    (d / "A.tsv").write_text(data_text)
    (d / "meta.tsv").write_text(meta_text)
    schemas = {"A": minimal_schema(COLUMNS, entity_key="sample_id", strip=strip, label=Path(str(d / "A.tsv")).stem)}
    if extra_table_on_meta_file:
        schemas["B"] = minimal_schema(COLUMNS, entity_key="sample_id", strip=strip, label=Path(str(d / "meta.tsv")).stem)
    recipe = minimal_recipe("w", schemas=schemas)
    recipe["metadata_schema"] = minimal_schema(COLUMNS, entity_key="sample_id", strip=strip, table_id="metadata_schema", label=Path(str(d / "meta.tsv")).stem)
    files = {"A": "data/A.tsv", "metadata_schema": "data/meta.tsv", **({"B": "data/meta.tsv"} if extra_table_on_meta_file else {})}
    write_recipe(tmp_path / "w.yaml", recipe, data=files)      # W5 (D-0967): the files are listed in the example-data file
    return tmp_path / "w.yaml", d / "meta.tsv"


def check(path):
    with contextlib.redirect_stdout(io.StringIO()):
        return check_data_analysis_recipe_data(path, with_ids=False)


def test_a_repeated_id_refuses_the_metadata_file_not_the_recipe(tmp_path):
    path, meta = make(tmp_path, "sample_id\tyear\ns1\t1\ns2\t2\ns1\t1\ns2\t9\n")
    before = meta.read_bytes()
    problems = check(path).problems
    assert len(problems) == 1
    p = problems[0]
    assert (p.kind, p.table, p.location) == ("wrong_file", "metadata_schema", "metadata_schema") and p.file == str(meta)
    assert "'s1' on lines 2, 4 (identical rows)" in p.problem and "'s2' on lines 3, 5 (the rows differ in: year)" in p.problem
    assert "delete all but one" in p.tip and "own id" in p.tip
    assert meta.read_bytes() == before, "the file is never changed"


def test_a_clean_metadata_gives_no_problem(tmp_path):
    path, _ = make(tmp_path, "sample_id\tyear\ns1\t1\ns2\t2\n")
    assert check(path).problems == []


def test_ids_that_differ_only_by_spaces_are_the_same_id_when_the_table_strips(tmp_path):
    path, _ = make(tmp_path, "sample_id\tyear\ns1\t1\n s1 \t1\n", strip=True)
    assert "'s1' on lines 2, 3 (identical rows)" in check(path).problems[0].problem
    other = tmp_path / "other"
    other.mkdir()
    path2, _ = make(other, "sample_id\tyear\ns1\t1\n s1 \t1\n", strip=False)
    assert check(path2).problems == [], "without strip the two texts are two ids, as read"


def test_a_missing_id_is_not_a_repeat_and_an_empty_row_keeps_the_line_numbers(tmp_path):
    path, _ = make(tmp_path, "sample_id\tyear\n\t1\n\t2\ns1\t3\n\t\ns1\t3\n")
    problems = check(path).problems
    assert len(problems) == 1 and "'s1' on lines 4, 6 (identical rows)" in problems[0].problem, "a row of empty values is a line of the file (a blank line is refused, test_blank_line_inside_file.py)"


def test_a_repeated_id_in_a_data_table_is_not_refused_by_this_check(tmp_path):
    path, _ = make(tmp_path, "sample_id\tyear\ns1\t1\n", data_text="sample_id\tyear\ns1\t1\ns1\t2\n")
    assert check(path).problems == []


def test_a_single_row_and_an_empty_metadata_are_not_repeats(tmp_path):
    for text in ("sample_id\tyear\ns1\t1\n", "sample_id\tyear\n"):
        sub = tmp_path / str(len(text))
        sub.mkdir()
        path, _ = make(sub, text)
        assert not any("appear more than once" in p.problem for p in check(path).problems)


def test_a_left_join_of_a_repeated_id_multiplies_the_rows_which_is_why_the_file_is_refused(tmp_path):
    """The measured hazard: 3 rows of data, one id repeated in the metadata, a left join gives 4 rows (the figure would count a sample twice)."""
    data = pl.DataFrame({"sample_id": ["s1", "s2", "s3"]})
    meta = pl.DataFrame({"sample_id": ["s1", "s1", "s2"], "year": [1, 2, 3]})
    assert data.join(meta, on="sample_id", how="left").height == 4


def test_the_demo_recipe_is_not_refused(tmp_path):
    result = check_data_analysis_recipe_data(DEMO, with_ids=False)
    assert not [p for p in result.problems if "appear more than once" in p.problem]


# -- Data Import -------------------------------------------------------------------------------------------------

def candidate(tmp_path, text, ds_id):
    up = tmp_path / "up"
    up.mkdir(exist_ok=True)
    f = up / f"{len(list(up.iterdir()))}.tsv"
    f.write_text(text)
    return Candidate(name="meta.tsv", tmp_path=f, ds_id=ds_id)


def orch(tmp_path):
    return DataOrchestrator(tmp_path, example_base=tmp_path / "data")


def test_an_upload_of_a_metadata_with_a_repeated_id_is_refused_with_the_same_words_and_nothing_is_kept(tmp_path):
    make(tmp_path, "sample_id\tyear\ns1\t1\n")
    store = tmp_path / "store"
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(orch(tmp_path), "w", [candidate(tmp_path, "sample_id\tyear\ns1\t1\ns1\t2\n", "metadata_schema")], store)
    assert not out.ok and out.written == []
    error = out.verdicts[0].error
    assert "'s1' on lines 2, 3 (the rows differ in: year)" in error and "upload it again" in error
    assert not store.exists() or not [p for p in store.rglob("*") if p.is_file()]


def test_an_upload_of_a_clean_metadata_is_accepted(tmp_path):
    make(tmp_path, "sample_id\tyear\ns1\t1\n")
    with contextlib.redirect_stdout(io.StringIO()):
        verdicts = check_candidates(orch(tmp_path), "w", [candidate(tmp_path, "sample_id\tyear\ns1\t2\n", "metadata_schema")])
    assert verdicts[0].ok, verdicts[0].error      # S7: the same ids as the session (D-0986), other information


def test_an_upload_for_a_data_table_with_a_repeated_id_is_accepted(tmp_path):
    # the data file differs from the metadata file: W5 tells two tables that read one file by the content (D-0969), and two files of the very same bytes
    # would be one file (an upload for the one would then be read by the other, here the metadata, and refused)
    make(tmp_path, "sample_id\tyear\ns1\t1\n", data_text="sample_id\tyear\ns1\t5\n")
    with contextlib.redirect_stdout(io.StringIO()):
        verdicts = check_candidates(orch(tmp_path), "w", [candidate(tmp_path, "sample_id\tyear\ns1\t1\ns1\t2\n", "A")])
    assert verdicts[0].ok


def test_an_upload_for_another_table_that_shares_the_metadata_file_is_refused_too(tmp_path):
    make(tmp_path, "sample_id\tyear\ns1\t1\n", extra_table_on_meta_file=True)
    with contextlib.redirect_stdout(io.StringIO()):
        verdicts = check_candidates(orch(tmp_path), "w", [candidate(tmp_path, "sample_id\tyear\ns1\t1\ns1\t1\n", "B")])
    assert not verdicts[0].ok and "'s1' on lines 2, 3 (identical rows)" in verdicts[0].error


QUOTED = 'sample_id\tyear\n"s0\nx\ny\nz"\t1\ns2\t2\ns1\t1\ns1\t1\n'     # s1 is on file lines 7 and 8 (the quoted id of row 1 spans lines 2 to 5)


def test_the_repeat_is_told_on_file_lines_when_a_quoted_cell_holds_line_breaks_in_the_data_check(tmp_path):
    path, _ = make(tmp_path, QUOTED)
    problems = check(path).problems
    assert len(problems) == 1 and "'s1' on lines 7, 8" in problems[0].problem and "lines 5, 6" not in problems[0].problem


def test_the_repeat_is_told_on_file_lines_when_a_quoted_cell_holds_line_breaks_in_data_import(tmp_path):
    make(tmp_path, "sample_id\tyear\ns1\t1\n")
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(orch(tmp_path), "w", [candidate(tmp_path, QUOTED, "metadata_schema")], tmp_path / "store")
    assert not out.ok and "'s1' on lines 7, 8" in out.verdicts[0].error


def test_a_utf16_metadata_is_refused_as_a_file_with_the_encoding_named_in_both_places(tmp_path):
    text = "sample_id\tyear\ns1\t1\n"
    path, meta = make(tmp_path, text)
    meta.write_bytes(text.encode("utf-16"))
    problems = check(path).problems
    mine = [p for p in problems if p.table == "metadata_schema"]
    assert len(mine) == 1 and mine[0].kind == "wrong_file" and "UTF-16" in mine[0].problem and "not found" not in mine[0].problem
    other = tmp_path / "o"
    other.mkdir()
    make(other, "sample_id\tyear\ns1\t1\n")
    up = other / "up"
    up.mkdir()
    f = up / "0.tsv"
    f.write_bytes(text.encode("utf-16"))
    with contextlib.redirect_stdout(io.StringIO()):
        out = apply_import(orch(other), "w", [Candidate(name="meta.tsv", tmp_path=f, ds_id="metadata_schema")], other / "store")
    assert not out.ok and "UTF-16" in out.verdicts[0].error and "not found" not in out.verdicts[0].error
