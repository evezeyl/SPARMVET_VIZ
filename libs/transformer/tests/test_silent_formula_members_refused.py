"""Item 558, beyond `strict`: a formula member that loses a value without a word is refused, and the way out that the message names works."""
import datetime

import polars as pl
import pytest

from transformer.data_wrangler import DataWrangler
from utils.formula_check import cast_problems, formula_problems

TEXT = pl.LazyFrame({"a": ["4", "abc"], "n": [4.0, 9.0], "d": [datetime.datetime(2024, 1, 1), datetime.datetime(3000, 1, 1)]})


def run(formula):
    step = {"action": "polars_with_columns", "named_exprs": {"out": formula}}
    return DataWrangler().run(TEXT, [step]).collect()


@pytest.mark.parametrize("formula, named", [
    ("pl.col('a').str.to_decimal(scale=2)", ".cast(pl.Decimal(10, 2))"),
    ("pl.col('d').dt.cast_time_unit('ns')", ".cast(pl.Datetime('ms'))"),
    ("pl.col('d').dt.epoch('ns')", ".cast(pl.Datetime('ns'))"),
    ("pl.col('d').dt.timestamp(time_unit='ns')", ".cast(pl.Datetime('ns'))"),
    ("pl.col('d').dt.replace_time_zone('Europe/Oslo', non_existent='null')", "ambiguous='earliest'"),
    ("pl.col('d').dt.replace_time_zone('Europe/Oslo', ambiguous='null')", "ambiguous='earliest'"),
    ("pl.col('d').dt.replace_time_zone('Europe/Oslo', ambiguous=pl.lit('null'))", "ambiguous='earliest'"),
])
def test_refused_without_the_data(formula, named):
    problems = " ".join(formula_problems(formula))
    assert named in problems, problems
    with pytest.raises(Exception, match="refused"):
        run(formula)


@pytest.mark.parametrize("member", ["sqrt()", "cbrt()", "exp()", "log()", "log10()", "log1p()", "pct_change()", "cut([2])", "qcut(2)", "ewm_mean(alpha=0.5)",
                                    "ewm_std(alpha=0.5)", "ewm_var(alpha=0.5)", "rolling_mean(1)", "rolling_median(1)", "rolling_std(2)", "rolling_var(2)",
                                    "rolling_quantile(0.5, window_size=1)"])
def test_a_calculation_on_a_text_is_refused_and_on_numbers_is_not(member):
    with pytest.raises(Exception, match="would become empty"):
        run(f"pl.col('a').{member}")
    assert cast_problems(f"pl.col('n').{member}", TEXT.collect_schema()) == []
    assert cast_problems(f"pl.col('a').cast(pl.Float64).{member}", TEXT.collect_schema()) == []


def test_epoch_of_a_text_is_refused():
    with pytest.raises(Exception, match="empty value in every row"):
        run("pl.col('a').dt.epoch()")
    assert run("pl.col('d').dt.epoch()")["out"].null_count() == 0


def test_the_way_out_of_each_stops_on_the_bad_value():
    with pytest.raises(Exception, match="abc"):
        run("pl.col('a').cast(pl.Decimal(10, 2))")
    with pytest.raises(Exception, match="abc"):
        run("pl.col('a').cast(pl.Float64).sqrt()")
    with pytest.raises(Exception, match="d"):
        run("pl.col('d').cast(pl.Datetime('ns')).cast(pl.Int64)")
    assert run("pl.col('d').dt.replace_time_zone('Europe/Oslo', ambiguous='earliest')")["out"].null_count() == 0


def test_adding_the_word_to_the_column_keeps_the_others(tmp_path):
    """The sentence of the refusal as written: the list of a column takes the place of the list of the table."""
    from ingestion.declared import apply_declared
    path = tmp_path / "t.tsv"
    path.write_text("x\n1\nNA\nn/a\n")
    schema = {"null_values": ["", "NA"], "strip": True, "input_fields": {"x": {"type": "Int64", "null_values": ["", "NA", "n/a"]}}}
    assert apply_declared(pl.scan_csv(path, separator="\t", infer_schema=False), "t", schema, schema["input_fields"]).collect()["x"].null_count() == 2
