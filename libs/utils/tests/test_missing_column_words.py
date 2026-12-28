"""A step that names a column the table has not is told in plain words, without the engine's plan (REFUSAL-RAW-PLAN, D-0338).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_missing_column_words.py -q
"""
import polars as pl

from utils.build_failure import short_engine_text

COLUMNS = [f"col_{n:02d}" for n in range(1, 13)] + ["predicted_phenotype"]


def said(name: str, columns: list) -> str:
    try:
        pl.LazyFrame({c: ["a"] for c in columns}).select(name).collect()
    except pl.exceptions.ColumnNotFoundError as exc:
        return short_engine_text(exc)
    raise AssertionError("no error")


def test_the_column_and_the_closest_names_first_at_most_ten():
    words = said("phenotype", COLUMNS)
    assert words.startswith("the column 'phenotype' is not in the table at this step; the columns there are, the closest names first: 'predicted_phenotype', ")
    assert words.count("'") == 2 * (1 + 10) and words.endswith(" and 3 more")
    assert "plan" not in words.lower() and "valid columns" not in words


def test_a_short_table_lists_every_column_and_no_more():
    words = said("vale", ["id", "value"])
    assert words.endswith("'value', 'id'")
