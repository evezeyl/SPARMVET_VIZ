"""Lines of a data file that are there more than once, the same in every column (D-0747): found while the file is read, named, never removed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_repeated_lines.py -q
"""
import polars as pl
import pytest

from ingestion.ingestor import check_row_widths, ingest_file
from ingestion.repeated_lines import NUMBERS_NAMED, RepeatFinder, RepeatedLines, of_parquet
from utils.errors import IngestionError

SCHEMA = {"null_values": ["", "NA"], "strip": True, "input_fields": {"sample_id": {"type": "String"}, "score": {"type": "Int64"}}}


def found(tmp_path, text, schema=None, name="S.tsv"):
    path = tmp_path / name
    path.write_text(text)
    got: list = []
    frame = ingest_file(path, "S", schema or SCHEMA, repeats_to=got)
    assert len(got) <= 1
    return (got[0] if got else None), frame


def test_a_file_without_repeated_lines_says_nothing(tmp_path):
    assert found(tmp_path, "sample_id\tscore\ns1\t1\ns2\t1\ns1\t2\n")[0] is None


def test_the_lines_are_named_by_their_number_in_the_file_and_all_are_kept(tmp_path):
    got, frame = found(tmp_path, "sample_id\tscore\ns1\t1\ns2\t2\ns1\t1\ns3\t3\ns2\t2\ns2\t2\n")
    assert got == RepeatedLines((((2, 4), 2), ((3, 6, 7), 3)), 2, 5, "line")
    assert frame.collect().height == 6                       # nothing is removed
    said = got.words("S")
    assert "Table 'S': 5 lines" in said and "lines 2 and 4" in said and "lines 3, 6 and 7" in said and "2 group(s)" in said


def test_all_lines_equal_names_a_few_numbers_and_how_many_more(tmp_path):
    got, _ = found(tmp_path, "sample_id\tscore\n" + "s1\t1\n" * (NUMBERS_NAMED + 3))
    assert got.group_count == 1 and got.line_count == NUMBERS_NAMED + 3
    assert "(lines 2, 3, 4, 5, 6 and 3 more)" in got.words("S")


def test_more_groups_than_are_named_are_counted(tmp_path):
    rows = "".join(f"s{i}\t{i}\n" for i in range(5))
    got, _ = found(tmp_path, "sample_id\tscore\n" + rows + rows)
    assert got.group_count == 5 and got.line_count == 10 and len(got.groups) == 3 and "and 2 more group(s)" in got.words("S")


def test_two_lines_that_differ_only_in_a_column_the_recipe_does_not_declare_are_not_the_same(tmp_path):
    text = "sample_id\tscore\tnote\ns1\t1\ta\ns1\t1\tb\n"
    got, frame = found(tmp_path, text)
    assert got is None and frame.collect().to_dicts() == [{"sample_id": "s1", "score": 1}] * 2
    assert found(tmp_path, text.replace("\tb\n", "\ta\n"))[0].line_count == 2


def test_the_text_as_written_is_compared_not_the_value_after_strip_and_null_values(tmp_path):
    assert found(tmp_path, "sample_id\tscore\ns1\tNA\ns1\t\n")[0] is None
    assert found(tmp_path, "sample_id\tscore\ns1\t1\ns1 \t1\n")[0] is None


def test_missing_values_are_equal_to_each_other(tmp_path):
    got, _ = found(tmp_path, "sample_id\tscore\ns1\t\ns1\t\n")
    assert got.line_count == 2
    assert found(tmp_path, "sample_id\tscore\n\t\n\t\n")[0].line_count == 2


def test_a_quoted_field_over_two_lines_keeps_the_file_line_numbers(tmp_path):
    got, _ = found(tmp_path, 'sample_id\tscore\tnote\n"s0"\t0\t"a\nb"\ns1\t1\tx\ns1\t1\tx\n')
    assert got.groups == (((4, 5), 2),)


def test_a_field_that_holds_the_separator_is_not_taken_for_two_fields(tmp_path):
    assert found(tmp_path, 'sample_id\tscore\ta\tb\ns1\t1\t"x\x1fy"\tz\ns1\t1\tx\t"y\x1fz"\n')[0] is None


def test_one_column_and_its_empty_lines(tmp_path):
    schema = {"null_values": [], "strip": False, "input_fields": {"sample_id": {"type": "String"}}}
    got, frame = found(tmp_path, "sample_id\ns1\n\ns2\n\ns1\n", schema)
    assert got.groups == (((2, 6), 2), ((3, 5), 2)) and frame.collect().height == 5
    assert found(tmp_path, "sample_id\ns1\ns2\n", schema)[0] is None


def test_an_empty_table_says_nothing(tmp_path):
    assert found(tmp_path, "sample_id\tscore\n")[0] is None


def test_a_file_that_is_refused_is_refused_not_warned(tmp_path):
    path = tmp_path / "S.tsv"
    path.write_text("sample_id\tscore\ns1\t1\ns1\t1\ns2\n")
    got: list = []
    with pytest.raises(IngestionError, match="fewer fields"):
        check_row_widths(path, "S", "S.tsv", repeats_to=got)
    assert got == []


def test_rows_that_only_share_a_hash_are_not_reported():
    finder = RepeatFinder()
    rows = [(2, ["a\x1fb", "c"]), (3, ["a", "b\x1fc"])]     # the two rows give the same key and are not equal
    for _, row in rows:
        finder.add(row)
    assert finder.result(lambda: iter(rows)) is None


def test_the_file_is_read_a_second_time_only_when_a_row_came_back():
    finder = RepeatFinder()
    finder.add(["a"])
    finder.add(["b"])
    assert finder.result(lambda: pytest.fail("a second read")) is None


def test_a_parquet_file_is_compared_on_every_column(tmp_path):
    path = tmp_path / "S.parquet"
    pl.DataFrame({"sample_id": ["s1", "s2", "s1", None, None], "score": [1, 2, 1, None, None], "row": [0, 0, 0, 0, 0]}).write_parquet(path)
    got = of_parquet(path)
    assert got == RepeatedLines((((1, 3), 2), ((4, 5), 2)), 2, 4, "row")
    assert "rows 1 and 3" in got.words("S")
    said: list = []
    typed = {"null_values": [], "strip": False, "input_fields": {"sample_id": {"type": "String"}, "score": {"type": "Int64"}}}
    ingest_file(path, "S", typed, repeats_to=said)
    assert said == [got]
    pl.DataFrame({"sample_id": ["s1", "s1"], "score": [1, 1], "note": ["a", "b"]}).write_parquet(path)
    assert of_parquet(path) is None
    pl.DataFrame({"sample_id": [], "score": []}).write_parquet(path)
    assert of_parquet(path) is None


def test_the_words_do_not_call_a_repeated_line_an_error(tmp_path):
    said = found(tmp_path, "sample_id\tscore\ns1\t1\ns1\t1\n")[0].words("S").lower()
    assert "unless they are meant to repeat" in said and "error" not in said and "sample" not in said.replace("sample_id", "")
