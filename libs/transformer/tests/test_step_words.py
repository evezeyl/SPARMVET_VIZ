"""The line in words of every step (`utils.step_words`, item 579 S1), compared with what the step does to a small table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_step_words.py -q

Each case: the step runs through the registry, the result is compared with the table the line describes, and the line is compared with the words. A
registered action with no line, a line with no action, or an action with no case fails.
"""
import datetime as dt
import math

import polars as pl
import pytest

import transformer.actions  # noqa: F401  (registers the actions)
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.step_words import WORDED_ACTIONS, Known, step_words

NAN = float("nan")
T = {"id": ["s1", "s2", "s3", "s4"], "n": [3, 1, None, 1], "g": ["a", "b", "a", "b"]}
R = {"id": ["s1", "s3", "s9"], "x": [10, 30, 90]}
NUM = {"a": [1, None], "b": [5, 7]}
BOOL = {"a": [True, False, True], "b": [True, True, None]}
DATES = {"d": [dt.date(2024, 1, 3), dt.date(2024, 1, 20), dt.date(2024, 3, 2)], "g": ["x", "x", "x"], "z": [1, 2, 3]}
DAYS = {"d": [1, 2, 3], "z": [7, 8, 9]}
LISTS = {"l": [["a", "b", "c"], [], None], "k": [1, 2, 3]}
LONG = {"i": [1, 1, 2], "k": ["p", "q", "p"], "v": [1, 2, 3], "w": [4, 5, 6]}
WIDE = {"i": [1], "p": [2], "q": [3], "z": [4]}
TEXT = {"t": ["  a_b.c  ", "x_y"]}


def run(data, step, right=None):
    step = dict(step)
    if right is not None:
        step["__right_df__"] = pl.LazyFrame(right)
    return AVAILABLE_WRANGLING_ACTIONS[step["action"]](pl.LazyFrame(data), step).collect()


def S(action, **params):
    return {"action": action, **params}


def col(name):
    return lambda out: out[name].to_list()


def cols(out):
    return out.columns


def rows(out):
    return out.rows()


def F(op, value, na="remove", **more):
    return S("modif_filter", column="n", op=op, value=value, na=na, **more)


def J(how, **more):
    return S("polars_join", right_ingredient="meta", on=["id"], how=how, maintain_order="left_right", **more)


def U(keep, **more):
    return S("polars_unique", keep=keep, maintain_order=True, **more)


def A(action, data_col="n", **more):
    return S(action, columns=[data_col], **more)


N = {"n": [3, 1, None, 1, 4]}
_EMPTY_R = "; rows with no n records are removed"

# (name, data, step, the line, what to read from the result, what it must be)
CASES = [
    # the filter
    ("eq", N, F("eq", 1), "Keeps rows where n equals 1" + _EMPTY_R, col("n"), [1, 1]),
    ("ne keep", N, F("ne", 1, "keep"), "Keeps rows where n is not 1; rows with no n records are kept", col("n"), [3, None, 4]),
    ("gt", N, F("gt", 3), "Keeps rows where n is above 3" + _EMPTY_R, col("n"), [4]),
    ("ge", N, F("ge", 3), "Keeps rows where n is at least 3" + _EMPTY_R, col("n"), [3, 4]),
    ("lt", N, F("lt", 3), "Keeps rows where n is below 3" + _EMPTY_R, col("n"), [1, 1]),
    ("le", N, F("le", 3), "Keeps rows where n is at most 3" + _EMPTY_R, col("n"), [3, 1, 1]),
    ("in", N, F("in", [1, 4]), "Keeps rows where n is one of 1, 4" + _EMPTY_R, col("n"), [1, 1, 4]),
    ("not in", N, F("not_in", [1, 4]), "Keeps rows where n is not one of 1, 4" + _EMPTY_R, col("n"), [3]),
    ("between both", N, F("between", [1, 3]), "Keeps rows where n is between 1 and 3 (both ends included)" + _EMPTY_R, col("n"), [3, 1, 1]),
    ("between left", N, F("between", [1, 3], closed="left"), "Keeps rows where n is between 1 and 3 (the first end included, the second not)" + _EMPTY_R, col("n"), [1, 1]),
    ("between right", N, F("between", [1, 3], closed="right"), "Keeps rows where n is between 1 and 3 (the second end included, the first not)" + _EMPTY_R, col("n"), [3]),
    ("between none", N, F("between", [1, 4], closed="none"), "Keeps rows where n is between 1 and 4 (neither end included)" + _EMPTY_R, col("n"), [3]),
    # rows
    ("remove one", N, S("polars_remove", predicates=["pl.col('n') > 2"]), "Removes the rows that meet the condition", col("n"), [1, None, 1]),
    ("remove two", T, S("polars_remove", predicates=["pl.col('n') > 0", "pl.col('g') == 'b'"]), "Removes the rows that meet all 2 conditions", col("id"), ["s1", "s3"]),
    ("drop_nulls one", T, S("polars_drop_nulls", subset=["n"]), "Rows with no n records are removed", col("id"), ["s1", "s2", "s4"]),
    ("drop_nulls all", NUM, S("polars_drop_nulls"), "Rows with no record in at least one column are removed", col("a"), [1]),
    ("drop_nulls two", {"a": [1, None, 1], "b": [1, 1, None]}, S("polars_drop_nulls", subset=["a", "b"]), "Rows with no record in at least one of the columns a, b are removed", rows, [(1, 1)]),
    ("drop_nans", {"a": [1.0, NAN, None]}, S("polars_drop_nans", subset=["a"]), "Removes rows with NaN (not a number) in a", col("a"), [1.0, None]),
    ("drop_nans all", {"a": [1.0, NAN], "s": ["x", "y"]}, S("polars_drop_nans"), "Removes rows with NaN (not a number) in any column of decimal numbers", col("s"), ["x"]),
    ("unique first", T, U("first", subset=["g"]), "Keeps one row per g (the first)", col("id"), ["s1", "s2"]),
    ("unique last", T, U("last", subset=["g"]), "Keeps one row per g (the last)", col("id"), ["s3", "s4"]),
    ("unique none", T, U("none", subset=["n"]), "Removes every row whose n appears more than once", col("id"), ["s1", "s3"]),
    ("unique none two", {"a": [1, 1, 1], "b": [1, 1, 2]}, U("none", subset=["a", "b"]), "Removes every row whose combination of a, b appears more than once", rows, [(1, 2)]),
    ("unique none all", {"a": [1, 1, 2]}, U("none"), "Removes every row that appears more than once (equal in every column)", col("a"), [2]),
    ("unique all first", {"a": [1, 1, 2]}, U("first"), "Removes repeated rows (equal in every column), keeping the first", col("a"), [1, 2]),
    ("sort asc", N, S("polars_sort", by=["n"], maintain_order=True), "Sorts the rows by n (ascending)", col("n"), [None, 1, 1, 3, 4]),
    ("sort desc", T, S("polars_sort", by=["g", "id"], descending=True, maintain_order=True), "Sorts the rows by g, id (descending)", col("id"), ["s4", "s2", "s3", "s1"]),
    ("sort mixed", T, S("polars_sort", by=["g", "id"], descending=[False, True], maintain_order=True), "Sorts the rows by g (ascending), id (descending)", col("id"), ["s3", "s1", "s4", "s2"]),
    ("top_k", N, S("polars_top_k", k=2, by=["n"]), "Keeps the 2 highest rows by n", col("n"), [4, 3]),
    ("top_k reverse", N, S("polars_top_k", k=2, by=["n"], reverse=True), "Keeps the 2 lowest rows by n", col("n"), [1, 1]),
    ("bottom_k", N, S("polars_bottom_k", k=2, by=["n"]), "Keeps the 2 lowest rows by n", col("n"), [1, 1]),
    ("bottom_k reverse", N, S("polars_bottom_k", k=2, by=["n"], reverse=[True]), "Keeps the 2 highest rows by n", col("n"), [4, 3]),
    ("top_k mixed", T, S("polars_top_k", k=2, by=["n", "id"], reverse=[False, True]), "Keeps the first 2 rows when ordered by n (highest first), id (lowest first)", col("id"), ["s1", "s2"]),
    ("reverse", T, S("polars_reverse"), "Reverses the order of the rows", col("id"), ["s4", "s3", "s2", "s1"]),
    ("head", T, S("polars_head", n=2), "Keeps the first 2 rows", col("id"), ["s1", "s2"]),
    ("head one", T, S("polars_head", n=1), "Keeps the first row", col("id"), ["s1"]),
    ("limit", T, S("polars_limit", n=2), "Keeps the first 2 rows", col("id"), ["s1", "s2"]),
    ("tail", T, S("polars_tail", n=2), "Keeps the last 2 rows", col("id"), ["s3", "s4"]),
    ("first", T, S("polars_first"), "Keeps the first row", col("id"), ["s1"]),
    ("last", T, S("polars_last"), "Keeps the last row", col("id"), ["s4"]),
    ("slice", T, S("polars_slice", offset=1, length=2), "Keeps up to 2 rows after the first 1", col("id"), ["s2", "s3"]),
    ("slice from start", T, S("polars_slice", offset=0, length=2), "Keeps up to 2 rows from the start", col("id"), ["s1", "s2"]),
    ("slice to end", T, S("polars_slice", offset=3), "Removes the first 3 rows", col("id"), ["s4"]),
    ("slice all", T, S("polars_slice", offset=0), "Keeps every row", col("id"), ["s1", "s2", "s3", "s4"]),
    ("slice negative", T, S("polars_slice", offset=-2), "Keeps the last 2 rows", col("id"), ["s3", "s4"]),
    ("slice negative length", T, S("polars_slice", offset=-2, length=5), "Keeps up to 5 rows, starting at the 2nd row from the end", col("id"), ["s3", "s4"]),
    ("gather", T, S("polars_gather_every", n=2), "Keeps every 2nd row, starting with the 1st", col("id"), ["s1", "s3"]),
    ("gather offset", T, S("polars_gather_every", n=2, offset=1), "Keeps every 2nd row, starting with the 2nd", col("id"), ["s2", "s4"]),
    ("sample fraction", T, S("polars_sample", fraction=0.5, seed=1), "Keeps a random 50% of the rows (seed 1)", lambda o: o.height, 2),
    ("sample n", T, S("polars_sample", n=3, seed=1), "Keeps a random 3 rows (seed 1)", lambda o: (o.height, o["id"].n_unique()), (3, 3)),
    ("sample replacement", {"a": [1]}, S("polars_sample", n=3, seed=1, with_replacement=True), "Draws 3 rows at random, a row can be drawn more than once (seed 1)", col("a"), [1, 1, 1]),
    ("row index", T, S("polars_with_row_index", name="row", offset=1), "Numbers the rows in a new column row, starting at 1", col("row"), [1, 2, 3, 4]),
    # columns
    ("select", T, S("polars_select", exprs=["g", "id"]), "Keeps only columns g, id", cols, ["g", "id"]),
    ("select pattern", T, S("polars_select", exprs=["^i.*$"]), "Keeps only columns matching ^i.*$", cols, ["id"]),
    ("select all", T, S("polars_select", exprs=["*"]), "Keeps all columns", cols, ["id", "n", "g"]),
    ("drop", T, S("polars_drop", columns=["n"]), "Removes columns n", cols, ["id", "g"]),
    ("drop pattern", T, S("polars_drop", columns=["^[ng]$"]), "Removes columns matching ^[ng]$", cols, ["id"]),
    ("drop if there", T, S("polars_drop", columns=["n", "zz"], strict=False), "Removes columns n, zz (a column that is not there is passed over)", cols, ["id", "g"]),
    ("rename", T, S("polars_rename", mapping={"id": "sample", "g": "group"}), "Renames id to sample, g to group", cols, ["sample", "n", "group"]),
    ("rename if there", T, S("polars_rename", mapping={"id": "sample", "zz": "y"}, strict=False), "Renames id to sample, zz to y (a column that is not there is passed over)", cols, ["sample", "n", "g"]),
    ("cast", N, A("polars_cast", dtype="String"), "Changes the type of n to text", col("n"), ["3", "1", None, "1", "4"]),
    ("cast lenient", {"s": ["1", "x"]}, A("polars_cast", "s", dtype="Int64", strict=False), "Changes the type of s to whole numbers; values that cannot be converted become empty", col("s"), [1, None]),
    ("cast target", N, A("polars_cast", dtype="String", target_column="t"), "Makes t: n changed to text", col("t"), ["3", "1", None, "1", "4"]),
    ("fill_null value", {"s": ["a", None]}, A("polars_fill_null", "s", value="Unknown"), "Changes s: fills empty values with Unknown", col("s"), ["a", "Unknown"]),
    ("fill_null formula text", {"s": [None], "b": ["q"]}, A("polars_fill_null", "s", value="pl.col('b')"), "Changes s: fills empty values with pl.col('b')", col("s"), ["pl.col('b')"]),
    ("fill_null forward", {"n": [1, None, None]}, A("polars_fill_null", strategy="forward", limit=1), "Changes n: fills empty values with the value above (at most 1 in a row)", col("n"), [1, 1, None]),
    ("fill_null backward", {"n": [None, 2]}, A("polars_fill_null", strategy="backward"), "Changes n: fills empty values with the next value below", col("n"), [2, 2]),
    ("fill_null min", {"n": [3, None, 1]}, A("polars_fill_null", strategy="min"), "Changes n: fills empty values with the smallest value of the column", col("n"), [3, 1, 1]),
    ("fill_null max", {"n": [3, None, 1]}, A("polars_fill_null", strategy="max"), "Changes n: fills empty values with the largest value of the column", col("n"), [3, 3, 1]),
    ("fill_null mean", {"n": [1.0, None, 3.0]}, A("polars_fill_null", strategy="mean"), "Changes n: fills empty values with the mean of the column", col("n"), [1.0, 2.0, 3.0]),
    ("fill_null zero", {"n": [None, 2]}, A("polars_fill_null", strategy="zero"), "Changes n: fills empty values with 0", col("n"), [0, 2]),
    ("fill_null one", {"n": [None, 2]}, A("polars_fill_null", strategy="one"), "Changes n: fills empty values with 1", col("n"), [1, 2]),
    ("fill_null target", {"n": [None, 2]}, A("polars_fill_null", value=0, target_column="m"), "Makes m from n: fills empty values with 0", lambda o: (o["n"].to_list(), o["m"].to_list()), ([None, 2], [0, 2])),
    ("fill_nan", {"f": [NAN, None]}, A("polars_fill_nan", "f", value=0.0), "Changes f: replaces NaN (not a number) by 0.0", col("f"), [0.0, None]),
    ("shift", N, A("polars_shift", n=1), "Changes n: values moved 1 row down", col("n"), [None, 3, 1, None, 1]),
    ("shift up", N, A("polars_shift", n=-2, fill_value=0), "Changes n: values moved 2 rows up; the emptied places get 0", col("n"), [None, 1, 4, 0, 0]),
    ("cum_sum", N, A("polars_cum_sum"), "Changes n: running total", col("n"), [3, 4, None, 5, 9]),
    ("cum_sum reverse", N, A("polars_cum_sum", reverse=True), "Changes n: running total, counted from the last row up", col("n"), [9, 6, None, 5, 4]),
    ("cum_count", N, A("polars_cum_count"), "Changes n: running count of the filled values", col("n"), [1, 2, 2, 3, 4]),
    ("interpolate", {"n": [1.0, None, 3.0]}, A("polars_interpolate"), "Changes n: fills gaps between known values", col("n"), [1.0, 2.0, 3.0]),
    ("interpolate nearest", {"n": [1.0, None, None, 9.0]}, A("polars_interpolate", method="nearest"), "Changes n: fills gaps between known values with the nearest of them", col("n"), [1.0, 1.0, 9.0, 9.0]),
    ("round", {"f": [1.26]}, A("polars_round", "f", decimals=1), "Changes f: rounds to 1 decimal", col("f"), [1.3]),
    ("round zero", {"f": [2.5]}, A("polars_round", "f", decimals=0, target_column="r"), "Makes r from f: rounds to 0 decimals", col("r"), [2.0]),
    ("rank", N, A("polars_rank", method="min"), "Changes n: replaced by the rank, lowest first", col("n"), [3, 1, None, 1, 4]),
    ("rank descending", N, A("polars_rank", method="min", descending=True, target_column="place"), "Makes place from n: replaced by the rank, highest first", col("place"), [2, 3, None, 3, 1]),
    ("rank random", N, A("polars_rank", method="random", seed=1), "Changes n: replaced by the rank, lowest first (tied values in random order)", lambda o: sorted(v for v in o["n"] if v is not None), [1, 2, 3, 4]),
    ("replace literal", TEXT, A("polars_str_replace_all", "t", pattern="_", value="-", literal=True), "Changes t: replaces '_' by '-'", col("t"), ["  a-b.c  ", "x-y"]),
    ("replace pattern", TEXT, A("polars_str_replace_all", "t", pattern=".", value="-"), "Changes t: replaces the pattern '.' by '-'", col("t"), ["---------", "---"]),
    ("replace remove", TEXT, A("polars_str_replace_all", "t", pattern="_", value="", literal=True), "Changes t: removes '_'", col("t"), ["  ab.c  ", "xy"]),
    ("extract", {"t": ["ab12", "cd"]}, A("polars_str_extract", "t", pattern=r"(\d+)"), "Changes t: takes a part of the text by a pattern", col("t"), ["12", None]),
    ("split", {"t": ["a,b"]}, A("polars_str_split", "t", by=","), "Changes t: splits the text at ','", col("t"), [["a", "b"]]),
    ("split pattern inclusive", {"t": ["a1b"]}, A("polars_str_split", "t", by=r"\d", literal=False, inclusive=True), "Changes t: splits the text at the pattern '\\\\d'; the separator stays at the end of each part", col("t"), [["a1", "b"]]),
    ("splitn", {"t": ["a/b/c"]}, A("polars_str_splitn", "t", by="/", n=2, target_column="p"), "Makes p from t: splits the text at '/' into at most 2 parts", lambda o: list(o["p"][0].values()), ["a", "b/c"]),
    ("strip", TEXT, A("polars_str_strip_chars", "t"), "Changes t: removes spaces, tabs and line ends at both ends", col("t"), ["a_b.c", "x_y"]),
    ("strip characters", {"t": ["..a."]}, A("polars_str_strip_chars", "t", characters="."), "Changes t: removes the characters of '.' at both ends", col("t"), ["a"]),
    ("list_join", LISTS, A("polars_list_join", "l", separator=";"), "Changes l: list written as one text, joined by ';'", col("l"), ["a;b;c", "", None]),
    ("list_slice", LISTS, A("polars_list_slice", "l", offset=1, length=1), "Changes l: keeps a part of each list", col("l"), [["b"], [], None]),
    ("dt_truncate", DATES, A("polars_dt_truncate", "d", every="1mo"), "Changes d: date cut down to the start of its period of 1 month", col("d"), [dt.date(2024, 1, 1), dt.date(2024, 1, 1), dt.date(2024, 3, 1)]),
    # across columns
    ("coalesce", NUM, S("polars_coalesce", exprs=["a", "b"], target_column="c"), "Makes c: first filled value of a, b", col("c"), [1, 7]),
    ("sum_h", NUM, S("polars_sum_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: sum of a, b", col("t"), [6, 7]),
    ("sum_h strict", NUM, S("polars_sum_horizontal", exprs=["a", "b"], target_column="t", ignore_nulls=False), "Makes t: sum of a, b (empty when one of them is empty)", col("t"), [6, None]),
    ("mean_h", NUM, S("polars_mean_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: mean of a, b", col("t"), [3.0, 7.0]),
    ("mean_h strict", NUM, S("polars_mean_horizontal", exprs=["a", "b"], target_column="t", ignore_nulls=False), "Makes t: mean of a, b (empty when one of them is empty)", col("t"), [3.0, None]),
    ("min_h", NUM, S("polars_min_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: smallest of a, b", col("t"), [1, 7]),
    ("max_h", NUM, S("polars_max_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: largest of a, b", col("t"), [5, 7]),
    ("all_h", BOOL, S("polars_all_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: true when all are true of a, b", col("t"), [True, False, None]),
    ("any_h", BOOL, S("polars_any_horizontal", exprs=["a", "b"], target_column="t"), "Makes t: true when any is true of a, b", col("t"), [True, True, True]),
    ("with_columns", NUM, S("polars_with_columns", named_exprs={"b": "pl.col('b') * 2", "c": "pl.col('a')"}), "Changes b; makes c", lambda o: (o["b"].to_list(), o.columns), ([10, 14], ["a", "b", "c"])),
    # the whole table
    ("sum", NUM, S("polars_sum"), "Replaces the table by one row: the sum of each column", rows, [(1, 12)]),
    ("min", NUM, S("polars_min"), "Replaces the table by one row: the smallest value of each column", rows, [(1, 5)]),
    ("max", NUM, S("polars_max"), "Replaces the table by one row: the largest value of each column", rows, [(1, 7)]),
    ("mean", NUM, S("polars_mean"), "Replaces the table by one row: the mean of each column", rows, [(1.0, 6.0)]),
    ("median", NUM, S("polars_median"), "Replaces the table by one row: the median of each column", rows, [(1.0, 6.0)]),
    ("std", NUM, S("polars_std"), "Replaces the table by one row: the standard deviation of each column", lambda o: (o.height, round(o["b"][0], 3)), (1, 1.414)),
    ("std ddof", NUM, S("polars_std", ddof=0), "Replaces the table by one row: the standard deviation of each column (divided by the number of values, not by that number minus 1)", lambda o: o["b"][0], 1.0),
    ("var", NUM, S("polars_var"), "Replaces the table by one row: the variance of each column", lambda o: (o.height, o["b"][0]), (1, 2.0)),
    ("quantile", NUM, S("polars_quantile", quantile=0.5, interpolation="linear"), "Replaces the table by one row: the 50th percentile of each column", rows, [(1.0, 6.0)]),
    ("count", NUM, S("polars_count"), "Replaces the table by one row: the number of filled values of each column", rows, [(1, 2)]),
    ("null_count", NUM, S("polars_null_count"), "Replaces the table by one row: the number of empty values of each column", rows, [(1, 0)]),
    ("describe", NUM, S("polars_describe"), "Replaces the table by a summary of each column", cols, ["statistic", "a", "b"]),
    ("group_by", T, S("polars_group_by", by=["g"], maintain_order=True, named_aggs={"c": "pl.len()"}), "One row per g; computes c", rows, [("a", 2), ("b", 2)]),
    ("group_by whole", T, S("polars_group_by", by=[], maintain_order=True, named_aggs={"c": "pl.len()"}), "Replaces the table by one row; computes c", rows, [(4,)]),
    ("dynamic", DATES, S("polars_group_by_dynamic", index_column="d", every="1mo", closed="left", group_by=["g"], named_aggs={"c": "pl.len()"}),
     "One row per window of 1 month on d for each g; computes c", col("c"), [2, 1]),
    ("dynamic period", DAYS, S("polars_group_by_dynamic", index_column="d", every="1i", period="2i", closed="left", named_aggs={"c": "pl.len()"}),
     "One row per window of length 2 units, one starting every 1 unit, on d; computes c", lambda o: (o.columns, o["c"].to_list()), (["d", "c"], [2, 2, 1])),
    ("rolling right", DAYS, S("polars_rolling", index_column="d", period="2i", closed="right", named_aggs={"c": "pl.len()"}),
     "For each row, computes c over the last 2 units of d, the row's own included; keeps only d, c", rows, [(1, 1), (2, 2), (3, 2)]),
    ("rolling left", DAYS, S("polars_rolling", index_column="d", period="2i", closed="left", named_aggs={"c": "pl.len()"}),
     "For each row, computes c over the 2 units of d before the row's own, which is not counted; keeps only d, c", rows, [(1, 0), (2, 1), (3, 2)]),
    ("rolling both", DAYS, S("polars_rolling", index_column="d", period="1i", closed="both", named_aggs={"c": "pl.len()"}),
     "For each row, computes c over the last 1 unit of d, both ends included; keeps only d, c", rows, [(1, 1), (2, 2), (3, 2)]),
    ("rolling none", DAYS, S("polars_rolling", index_column="d", period="2i", closed="none", named_aggs={"c": "pl.len()"}),
     "For each row, computes c over the last 2 units of d, neither end included; keeps only d, c", rows, [(1, 0), (2, 1), (3, 1)]),
    ("rolling offset", DAYS, S("polars_rolling", index_column="d", period="2i", offset="0i", closed="right", named_aggs={"c": "pl.len()"}),
     "For each row, computes c over a window of 2 units on d that starts at 0 units from the row's own; keeps only d, c", rows, [(1, 2), (2, 1), (3, 0)]),
    ("pivot", LONG, S("polars_pivot", on=["k"], index=["i"], values=["v"]), "One row per i; turns the values of k into new columns, filled from v; removes the columns w", cols, ["i", "p", "q"]),
    ("pivot combined", LONG, S("polars_pivot", on=["k"], index=["i"], values=["v"], aggregate_function="sum"),
     "One row per i; turns the values of k into new columns, filled from v; several values for one place are combined (sum); removes the columns w", col("i"), [1, 2]),
    ("pivot len", LONG, S("polars_pivot", on=["k"], index=["i"], values=["v"], aggregate_function="len"),
     "One row per i; turns the values of k into new columns, filled from the number of rows of v; removes the columns w", col("p"), [1, 1]),
    ("pivot index only", LONG, S("polars_pivot", on=["k"], index=["i"]), "One row per i; turns the values of k into new columns, filled from the other columns", cols, ["i", "v_p", "v_q", "w_p", "w_q"]),
    ("pivot values only", LONG, S("polars_pivot", on=["k"], values=["v"]), "One row per combination of the other columns; turns the values of k into new columns, filled from v", cols, ["i", "w", "p", "q"]),
    ("unpivot both", WIDE, S("polars_unpivot", on=["p", "q"], index=["i"]), "Stacks columns p, q into variable and value; removes the columns z", cols, ["i", "variable", "value"]),
    ("unpivot no index", WIDE, S("polars_unpivot", on=["p"]), "Stacks columns p into variable and value; removes the columns i, q, z", cols, ["variable", "value"]),
    ("unpivot no on", WIDE, S("polars_unpivot", index=["i"], variable_name="kind", value_name="v"), "Stacks every column except i into kind and v", lambda o: o["kind"].to_list(), ["p", "q", "z"]),
    ("explode", LISTS, S("polars_explode", columns=["l"]), "One row for each item of l", col("k"), [1, 1, 1, 2, 3]),
    ("explode empty", LISTS, S("polars_explode", columns=["l"], empty_as_null=False), "One row for each item of l; rows with an empty list are removed", col("k"), [1, 1, 1, 3]),
    ("explode null", LISTS, S("polars_explode", columns=["l"], keep_nulls=False), "One row for each item of l; rows with no l records are removed", col("k"), [1, 1, 1, 2]),
    ("unnest", {"s": [{"x": 1, "y": 2}], "k": [0]}, S("polars_unnest", columns=["s"]), "Spreads the fields of s into columns of their own", cols, ["x", "y", "k"]),
    # joins (the second table is `meta`)
    ("join left", T, J("left"), "Adds the other columns of meta, matched on id (left join: every row is kept)", rows, [("s1", 3, "a", 10), ("s2", 1, "b", None), ("s3", None, "a", 30), ("s4", 1, "b", None)]),
    ("join inner", T, J("inner"), "Adds the other columns of meta, matched on id (inner join: only rows with a match in both are kept)", col("id"), ["s1", "s3"]),
    ("join right", T, J("right"), "Adds the other columns of meta, matched on id (right join: every row of meta is kept, rows with no match in meta are removed)", lambda o: sorted(o["id"].to_list()), ["s1", "s3", "s9"]),
    ("join full", T, J("full"), "Adds the other columns of meta, matched on id (full join: every row of both is kept)", lambda o: o.height, 5),
    ("join semi", T, J("semi"), "Keeps only rows that have a match in meta on id", lambda o: (o["id"].to_list(), o.columns), (["s1", "s3"], ["id", "n", "g"])),
    ("join anti", T, J("anti"), "Keeps only rows with no match in meta on id", lambda o: (o["id"].to_list(), o.columns), (["s2", "s4"], ["id", "n", "g"])),
    ("asof backward", {"d": [5, 10]}, S("polars_join_asof", right_ingredient="meta", on="d", strategy="backward"), "Adds the other columns of meta, matched on the last d at or before d", col("v"), [1, 2]),
    ("asof forward strict", {"d": [5, 10]}, S("polars_join_asof", right_ingredient="meta", on="d", strategy="forward", allow_exact_matches=False), "Adds the other columns of meta, matched on the first d after d", col("v"), [2, None]),
    ("asof nearest tolerance", {"d": [5, 7]}, S("polars_join_asof", right_ingredient="meta", on="d", strategy="nearest", tolerance=1), "Adds the other columns of meta, matched on the nearest d to d, at most 1 apart", col("v"), [1, None]),
    ("join_where", {"y": [2, 8]}, S("modif_join_where", right_ingredient="meta", predicates=["pl.col('y') >= pl.col('start')", "pl.col('y') <= pl.col('end')"]),
     "Keeps each pair of a row and a row of meta that meets all 2 conditions; a row with no such partner is left out", rows, [(2, 1, 3)]),
    # composite
    ("complete", {"a": ["x", "y"], "b": ["p", "q"]}, S("step_complete", columns=["a", "b"], new_column="added"), "Adds the missing combinations of a, b (marked in added)", lambda o: (o.height, o["added"].sum()), (4, 2)),
    ("top_n", {"v": ["x", "x", "y", "z", None]}, S("step_top_n_other", column="v", n=1, other_label="Other", new_column="t"), "Makes t: the most frequent value of v, the rest 'Other'", col("t"), ["x", "x", "Other", "Other", None]),
    ("top_n distinct", {"v": ["x", "x", "y", "y"], "s": [1, 1, 1, 2]}, S("step_top_n_other", column="v", n=1, other_label="Other", new_column="v", count_distinct="s"),
     "Changes v: the most frequent value of v (frequency counts the different values of s), the rest 'Other'", col("v"), ["Other", "Other", "y", "y"]),
]

RIGHT = {"join left": R, "join inner": R, "join right": R, "join full": R, "join semi": R, "join anti": R,
         "asof backward": {"d": [4, 10], "v": [1, 2]}, "asof forward strict": {"d": [4, 10], "v": [1, 2]}, "asof nearest tolerance": {"d": [4, 10], "v": [1, 2]},
         "join_where": {"start": [1], "end": [3]}}


def _known(data):
    """What the recipe would tell of a small table: its names, and which of them cannot hold NaN."""
    schema = pl.DataFrame(data).schema
    return Known(tuple(data), True, no_nan=frozenset(n for n, kind in schema.items() if not kind.is_float()), decimal=frozenset(n for n, kind in schema.items() if kind.is_float()))


@pytest.mark.parametrize("name, data, step, line, read, expected", CASES, ids=[c[0] for c in CASES])
def test_the_line_says_what_the_step_does(name, data, step, line, read, expected):
    out = run(data, step, RIGHT.get(name))
    assert read(out) == expected, out
    assert step_words(step, _known(data)) == line


def test_every_registered_action_has_a_line_and_a_case():
    registered = set(AVAILABLE_WRANGLING_ACTIONS)
    assert WORDED_ACTIONS == registered, (registered - WORDED_ACTIONS, WORDED_ACTIONS - registered)
    assert {c[2]["action"] for c in CASES} == registered


def test_a_cross_join_has_its_own_line():
    """The line is written for `how: cross`; the action itself refuses a cross join today (it wants `on` or `left_on`, and Polars refuses keys on a cross join)."""
    step = S("polars_join", right_ingredient="meta", how="cross", maintain_order="left_right")
    assert step_words(step) == "Pairs every row with every row of meta"
    with pytest.raises(Exception, match="exactly one of on, left_on"):
        run(T, step, R)


def test_an_action_without_words_is_said_so_and_a_broken_step_too():
    assert step_words({"action": "polars_new_thing"}) == "a step the app has no words for (polars_new_thing)"
    assert step_words("x") == step_words({"column": "a"}) == "a step the app cannot read (no action)"
    assert step_words({"action": "polars_slice"}) == "a step the app cannot read (the arguments of polars_slice)"
    assert step_words({"action": "modif_filter", "column": "a", "op": "between", "value": 3}) == "a step the app cannot read (the arguments of modif_filter)"


def test_makes_changes_or_both_by_what_is_known():
    step = S("polars_with_columns", named_exprs={"x": "pl.lit(1)"})
    assert step_words(step, Known(("x",), False)) == "Changes x"
    assert step_words(step, Known(("y",), True)) == "Makes x"
    assert step_words(step, Known(("y",), False)) == "Makes or changes x"
    assert step_words(step) == "Makes or changes x"


def test_removed_columns_are_named_when_all_columns_are_known():
    step = S("polars_unpivot", on=["p", "q"], index=["i"])
    assert step_words(step, Known(("i", "p", "q", "z"), True)).endswith("; removes the columns z")
    assert step_words(step, Known(("i", "p", "q"), True)) == "Stacks columns p, q into variable and value"


def test_long_values_are_shortened_in_a_line_and_whole_on_the_page():
    step = S("modif_filter", column="n", op="in", value=[f"s{i}" for i in range(9)], na="keep")
    assert "s0, s1, s2, s3 and 5 more" in step_words(step)
    assert "s8" in step_words(step, full=True) and "more" not in step_words(step, full=True)
    long = S("modif_filter", column="n", op="eq", value="y" * 200, na="keep")
    assert len(step_words(long)) < 130 and "y" * 200 in step_words(long, full=True)


@pytest.mark.parametrize("op, value", [("gt", 1.0), ("ge", 1.0), ("ne", 1.0), ("not_in", [1.0]), ("eq", 2.0), ("lt", 3.0), ("le", 3.0), ("in", [2.0]), ("between", [1.0, 3.0])])
@pytest.mark.parametrize("na", ["keep", "remove"])
def test_a_filter_says_nan_is_kept_exactly_where_the_step_keeps_it(op, value, na):
    step = S("modif_filter", column="f", op=op, value=value, na=na)
    kept = any(v is not None and math.isnan(v) for v in run({"f": [2.0, NAN, None]}, step)["f"])
    for known, words in ((None, "; if the column holds decimal numbers, values that are not a number (NaN) are kept too"),
                         (Known(("f",), True), "; if the column holds decimal numbers, values that are not a number (NaN) are kept too"),
                         (Known(("f",), True, decimal=frozenset({"f"})), "; values that are not a number (NaN) are kept too")):
        line = step_words(step, known)
        assert (words in line) == kept and ("NaN" in line) == kept, line
    assert "NaN" not in step_words(step, Known(("f",), True, no_nan=frozenset({"f"})))



@pytest.mark.parametrize("how, more, adds", [("left", {}, "no column"), ("inner", {}, "no column"), ("right", {}, "no column"), ("full", {"coalesce": True}, "no column"),
                                             ("full", {}, "the other columns"), ("left", {"coalesce": False}, "the other columns")])
def test_a_join_to_a_table_of_keys_only_adds_no_column_only_where_it_is_so(how, more, adds):
    step = J(how, **more)
    keys_only = {"id": R["id"]}
    added = [c for c in run(T, step, keys_only).columns if c not in T]
    assert (not added) == (adds == "no column"), added
    line = step_words(step, Known(tuple(T), True, Known(("id",), True)))
    assert line.startswith(f"Adds {adds} of meta, matched on id ("), line


def test_a_right_key_of_another_name_is_a_column_of_its_own_only_in_some_joins():
    for how, adds in (("left", "no column"), ("right", "the other columns")):
        step = S("polars_join", right_ingredient="meta", left_on=["id"], right_on=["k"], how=how, maintain_order="left_right")
        out = run(T, step, {"k": R["id"]})
        assert ([c for c in out.columns if c not in T] == []) == (adds == "no column"), out.columns
        assert step_words(step, Known(tuple(T), True, Known(("k",), True))).startswith(f"Adds {adds} of meta")


def test_an_asof_join_to_a_table_of_the_key_only_adds_no_column():
    step = S("polars_join_asof", right_ingredient="meta", on="d", strategy="backward")
    assert run({"d": [5]}, step, {"d": [4]}).columns == ["d"]
    assert step_words(step, Known(("d",), True, Known(("d",), True))).startswith("Adds no column of meta, matched on ")


def test_a_join_says_the_other_columns_when_the_joined_table_is_not_known():
    for known in (None, Known(("id",), True), Known(("id",), True, Known(("id",), False)), Known(("id",), True, Known(("id", "x"), True))):
        assert step_words(J("left"), known).startswith("Adds the other columns of meta")


def test_lengths_types_and_percentiles_in_words():
    def cut(every):
        return step_words(S("polars_dt_truncate", columns=["d"], every=every))
    assert cut("1h30m").endswith("its period of 1 hour 30 minutes") and cut("2w").endswith("2 weeks") and cut("1q").endswith("1 quarter")
    assert cut("fortnight").endswith("of fortnight"), "a text of another form stays as written"
    assert step_words(A("polars_cast", dtype="Int8")).endswith("to whole numbers (Int8)")
    assert step_words(S("polars_quantile", quantile=0.025, interpolation="linear")).endswith("the 2.5th percentile of each column")
    assert step_words(S("polars_std", ddof=2)).endswith("(divided by the number of values minus 2, not by that number minus 1)")


def test_rows_with_no_value_in_several_columns():
    step = S("polars_drop_nulls", subset=["n", "g"])
    assert run(T, step)["id"].to_list() == ["s1", "s2", "s4"]
    assert step_words(step) == "Rows with no record in at least one of the columns n, g are removed"


def test_strip_without_characters_takes_tabs_and_line_ends_too():
    assert run({"t": ["\t a \n"]}, A("polars_str_strip_chars", "t"))["t"].to_list() == ["a"]


def test_a_slice_past_the_end_keeps_fewer_rows_than_it_names():
    step = S("polars_slice", offset=3, length=2)
    assert run(T, step).height == 1 and step_words(step) == "Keeps up to 2 rows after the first 3"


@pytest.mark.parametrize("index", [["i"], ["^i$"]])
def test_an_unpivot_with_unknown_names_says_what_stays(index):
    step = S("polars_unpivot", on=["p"], index=index)
    assert "i" in run(WIDE, step).columns
    for known in (None, Known(("i",), False)):
        line = step_words(step, known)
        assert "removed" not in line and "keeps " in line and line.endswith("beside them"), line


def test_an_index_written_as_a_pattern_is_not_listed_as_removed():
    line = step_words(S("polars_unpivot", on=["p"], index=["^i$"]), Known(("i", "p", "q"), True))
    assert "removes" not in line, line


def test_a_pattern_in_an_unpivot_is_not_called_columns_twice():
    assert step_words(S("polars_unpivot", on=["^p$"], index=["i"]), _known(WIDE)).startswith("Stacks columns matching ^p$ into ")
