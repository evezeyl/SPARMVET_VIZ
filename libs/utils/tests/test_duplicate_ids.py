"""A metadata file that repeats an entity id: what is found and how it is told (D-0775, D-0828; the words are PROVISIONAL).

What is checked, on small tables as read: the repeated ids with their lines in the FILE (the header is line 1), identical rows against rows that differ (and in which
columns), ids that differ only by a space are not repeats once read (strip is the reader's), a missing id or an empty text is never a repeat, a single row or an
empty table gives nothing, the order is that of the first line, the refusal names every id (up to the listed limit, then the count) and says what to do.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_duplicate_ids.py -q
"""
import polars as pl

from utils.id_completion import LISTED_DUPLICATE_IDS, duplicate_ids, duplicate_ids_refusal


def lf(ids, **cols):
    data = {"sample_id": ids, **cols}
    return pl.DataFrame(data, schema={k: pl.String for k in data}).lazy()


def test_an_id_on_two_lines_is_found_with_its_file_lines_header_counted():
    found = duplicate_ids(lf(["a", "b", "a"], v=["1", "2", "1"]), "sample_id")
    assert [(d.id, d.lines, d.identical, d.differing) for d in found] == [("a", (2, 4), True, ())]


def test_rows_that_differ_name_the_columns_that_differ():
    found = duplicate_ids(lf(["a", "a", "b"], year=["2020", "2021", "1"], country=["NO", "NO", "SE"], other=["x", "y", "z"]), "sample_id")
    assert found[0].identical is False and found[0].differing == ("year", "other")


def test_three_lines_of_one_id_and_two_ids_are_told_in_the_order_of_their_first_line():
    found = duplicate_ids(lf(["b", "a", "b", "a", "b"], v=list("12345")), "sample_id")
    assert [(d.id, d.lines) for d in found] == [("b", (2, 4, 6)), ("a", (3, 5))]


def test_no_repeat_gives_nothing_and_so_do_one_row_and_an_empty_table():
    assert duplicate_ids(lf(["a", "b", "c"], v=["1", "2", "3"]), "sample_id") == []
    assert duplicate_ids(lf(["a"], v=["1"]), "sample_id") == []
    assert duplicate_ids(lf([], v=[]), "sample_id") == []


def test_a_missing_id_and_an_empty_or_blank_text_are_never_a_repeat():
    found = duplicate_ids(lf([None, None, "", "", "  ", "  ", "a"], v=list("1234567")), "sample_id")
    assert found == []


def test_ids_are_compared_as_text_as_written_so_a_capital_letter_makes_another_id():
    assert duplicate_ids(lf(["s1", "S1"], v=["1", "2"]), "sample_id") == []


def test_null_cells_in_the_other_columns_count_as_equal_to_each_other_and_not_to_a_value():
    found = duplicate_ids(lf(["a", "a"], v=[None, None], w=[None, "x"]), "sample_id")
    assert found[0].differing == ("w",)


def test_the_refusal_names_each_id_its_lines_and_what_to_do():
    found = duplicate_ids(lf(["a", "b", "a", "b"], year=["1", "2", "1", "9"]), "sample_id")
    problem, way_out = duplicate_ids_refusal("sample_id", found)
    assert "2 id(s)" in problem and "'a' on lines 2, 4 (identical rows)" in problem and "'b' on lines 3, 5 (the rows differ in: year)" in problem
    assert "header is line 1" in problem
    assert way_out.startswith("Suggestion:") and "delete all but one" in way_out and "own id" in way_out and "not changed" in way_out


def test_a_long_list_is_cut_at_the_limit_and_the_count_stays_whole():
    n = LISTED_DUPLICATE_IDS + 5
    ids = [f"s{i}" for i in range(n)] * 2
    found = duplicate_ids(lf(ids, v=["1"] * len(ids)), "sample_id")
    problem, _ = duplicate_ids_refusal("sample_id", found)
    assert f"{n} id(s)" in problem and "and 5 more repeated id(s)" in problem and f"'s{LISTED_DUPLICATE_IDS - 1}'" in problem and f"'s{LISTED_DUPLICATE_IDS}'" not in problem


def test_lines_are_file_lines_when_a_quoted_cell_holds_a_line_break(tmp_path):
    import polars as pl
    from utils.id_completion import duplicate_ids
    f = tmp_path / "m.tsv"
    f.write_text('sample_id\tnote\nS1\t"a\nb\nc\nd"\nS2\tx\nS1\ty\n', encoding="utf-8")
    lf = pl.scan_csv(f, separator="\t", infer_schema=False)
    assert [(d.id, d.lines) for d in duplicate_ids(lf, "sample_id", f)] == [("S1", (2, 7))]
    assert duplicate_ids(lf, "sample_id")[0].lines == (2, 4)      # no file given: row numbers, as documented
