"""The step_complete action: a line for every combination of the named columns that the table lacks (item 514 part 2: a step that completes the combinations and keeps all columns).

The case it is made for: a table of hits (one line per sample and gene, with identity, overlap, phenotype), completed over sample and gene, drawn as a heatmap with an empty cell for each missing pair.
The first test runs a small recipe on disk through the app's own read and wrangle and compares with a result written by hand, then with a direct Polars calculation of another form (a grid joined to the table).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_step_complete.py -q
"""
import polars as pl
import pytest
import yaml
from polars.testing import assert_frame_equal

import transformer.actions  # noqa: F401
from ingestion.ingestor import ingest
from transformer.actions.base import ACTION_SCHEMAS, AVAILABLE_WRANGLING_ACTIONS
from transformer.data_wrangler import DataWrangler
from utils.errors import TransformationError

COMPLETE = AVAILABLE_WRANGLING_ACTIONS["step_complete"]

HITS_TSV = ("sample_id\tgene\tidentity\toverlap\tphenotype\n"
            "s2\tblaTEM\t99.5\t100.0\tampicillin\n"
            "s1\ttet(A)\t98.0\t90.0\ttetracycline\n"
            "s1\tblaTEM\t100.0\t100.0\tampicillin\n"
            "s3\tsul2\t97.0\t80.0\tsulfonamide\n")

RECIPE = """
id: hits
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
input_fields:
  sample_id: {type: String, label: sample}
  gene: {type: String, label: gene}
  identity: {type: Float64, label: identity}
  overlap: {type: Float64, label: overlap}
  phenotype: {type: String, label: phenotype}
source: {type: local_tsv}
null_values: ['']
strip: false
tier1:
  steps:
  - action: step_complete
    columns: [sample_id, gene]
    new_column: added_line
"""

COLUMNS = ["sample_id", "gene", "identity", "overlap", "phenotype", "added_line"]
SCHEMA = {"sample_id": pl.String, "gene": pl.String, "identity": pl.Float64, "overlap": pl.Float64, "phenotype": pl.String, "added_line": pl.Boolean}


def by_hand() -> pl.DataFrame:
    """The four lines of the file as they are, then the five missing pairs of 3 samples and 3 genes, ordered by sample, then gene (the order of `columns`)."""
    return pl.DataFrame([
        ("s2", "blaTEM", 99.5, 100.0, "ampicillin", False),
        ("s1", "tet(A)", 98.0, 90.0, "tetracycline", False),
        ("s1", "blaTEM", 100.0, 100.0, "ampicillin", False),
        ("s3", "sul2", 97.0, 80.0, "sulfonamide", False),
        ("s1", "sul2", None, None, None, True),
        ("s2", "sul2", None, None, None, True),
        ("s2", "tet(A)", None, None, None, True),
        ("s3", "blaTEM", None, None, None, True),
        ("s3", "tet(A)", None, None, None, True),
    ], schema=SCHEMA, orient="row")


def _run_recipe(tmp_path, recipe_text=RECIPE, tsv=HITS_TSV) -> tuple:
    """(the table as read, the table after the recipe's steps): the recipe and its data are files, read by the ingestion and run by the wrangler as the app runs them."""
    path = tmp_path / "hits.tsv"
    path.write_text(tsv)
    recipe = yaml.safe_load(recipe_text)
    before = ingest(str(path), "hits", recipe).collect()
    after = DataWrangler().run(before.lazy(), DataWrangler.tier_steps(recipe, "tier1")).collect()
    return before, after


def test_the_heatmap_table_equals_the_result_written_by_hand(tmp_path):
    _, after = _run_recipe(tmp_path)
    assert_frame_equal(after, by_hand())


def test_it_equals_a_direct_polars_calculation(tmp_path):
    before, after = _run_recipe(tmp_path)
    grid = before.select("sample_id").unique().join(before.select("gene").unique(), how="cross")
    direct = grid.join(before.with_columns(pl.lit(False).alias("added_line")), on=["sample_id", "gene"], how="left").with_columns(pl.col("added_line").fill_null(True))
    key = ["sample_id", "gene"]
    assert_frame_equal(after.sort(key), direct.select(COLUMNS).sort(key))


def test_every_column_and_type_stays_and_the_marker_is_the_only_new_one(tmp_path):
    before, after = _run_recipe(tmp_path)
    assert after.columns == before.columns + ["added_line"]
    assert dict(after.schema) == {**dict(before.schema), "added_line": pl.Boolean}


def _complete(frame: pl.DataFrame, **spec) -> pl.DataFrame:
    return COMPLETE(frame.lazy(), {"action": "step_complete", **spec}).collect()


def test_the_lines_of_the_table_come_first_unchanged_and_no_marker_is_added_when_none_is_asked():
    frame = pl.DataFrame({"a": ["y", "x"], "b": ["2", "1"], "v": [1, 2]})
    out = _complete(frame, columns=["a", "b"])
    assert out.columns == ["a", "b", "v"]
    assert_frame_equal(out.head(2), frame)
    assert out.tail(2).rows() == [("x", "2", None), ("y", "1", None)]


def test_the_added_lines_are_ordered_by_the_columns_as_listed():
    frame = pl.DataFrame({"a": ["x", "y", "z"], "b": ["1", "2", "3"]})
    by_a = _complete(frame, columns=["a", "b"]).tail(6).rows()
    by_b = _complete(frame, columns=["b", "a"]).tail(6).select("a", "b").rows()
    assert by_a == [("x", "2"), ("x", "3"), ("y", "1"), ("y", "3"), ("z", "1"), ("z", "2")]
    assert by_b == [("y", "1"), ("z", "1"), ("x", "2"), ("z", "2"), ("x", "3"), ("y", "3")]


def test_the_added_lines_do_not_depend_on_the_order_of_the_table():
    frame = pl.DataFrame({"a": [f"s{i:02d}" for i in range(40)], "b": [f"g{i % 7}" for i in range(40)]})
    first = _complete(frame, columns=["a", "b"], new_column="m")
    second = _complete(frame.reverse(), columns=["a", "b"], new_column="m")
    assert_frame_equal(first.filter("m"), second.filter("m"))
    assert_frame_equal(second.head(40).drop("m"), frame.reverse())


def test_three_columns_give_every_combination_of_the_three():
    frame = pl.DataFrame({"a": ["x", "y"], "b": ["1", "2"], "c": ["p", "q"], "v": [1, 2]})
    out = _complete(frame, columns=["a", "b", "c"], new_column="m")
    assert out.height == 8 and out.filter("m").height == 6
    assert out.select("a", "b", "c").unique().height == 8


def test_an_empty_value_makes_no_combination_and_its_line_stays():
    frame = pl.DataFrame({"sample": ["s1", "s2", "s3", None], "gene": ["g1", "g2", None, "g3"], "v": [1, 2, 3, 4]})
    out = _complete(frame, columns=["sample", "gene"], new_column="m")
    assert_frame_equal(out.head(4).drop("m"), frame)
    added = out.filter("m")
    assert added["sample"].null_count() == 0 and added["gene"].null_count() == 0
    # s3 has no gene and g3 has no sample: both count as values of their column (3 samples x 3 genes, minus s1/g1 and s2/g2)
    assert added.height == 7
    assert ("s3", "g3") in added.select("sample", "gene").rows()


def test_nan_is_a_value_and_gets_lines_and_an_empty_value_does_not():
    frame = pl.DataFrame({"a": [1.0, float("nan"), None], "b": ["x", "y", "x"]})
    added = _complete(frame, columns=["a", "b"], new_column="m").filter("m")
    assert added.height == 2 and added.filter(pl.col("a").is_nan())["b"].to_list() == ["x"]
    assert added.filter(pl.col("a") == 1.0)["b"].to_list() == ["y"] and added["a"].null_count() == 0
    assert "NaN" in ACTION_SCHEMAS["step_complete"]["description"]


def test_a_column_with_only_empty_values_adds_nothing():
    frame = pl.DataFrame({"a": ["x", "y"], "b": pl.Series([None, None], dtype=pl.String)})
    assert_frame_equal(_complete(frame, columns=["a", "b"]), frame)


def test_repeated_combinations_are_kept_and_none_is_added_for_them():
    frame = pl.DataFrame({"a": ["x", "x", "y"], "b": ["1", "1", "2"], "v": [1, 2, 3]})
    out = _complete(frame, columns=["a", "b"], new_column="m")
    assert_frame_equal(out.head(3).drop("m"), frame)
    assert out.tail(out.height - 3).select("a", "b").rows() == [("x", "2"), ("y", "1")]


def test_a_complete_table_gets_no_line():
    frame = pl.DataFrame({"a": ["x", "x"], "b": ["1", "2"]})
    out = _complete(frame, columns=["a", "b"], new_column="m")
    assert out.rows() == [("x", "1", False), ("x", "2", False)]


def test_an_empty_table_stays_empty_with_its_columns():
    frame = pl.DataFrame(schema={"a": pl.String, "b": pl.Int64, "v": pl.Float64})
    out = _complete(frame, columns=["a", "b"], new_column="m")
    assert out.height == 0
    assert dict(out.schema) == {"a": pl.String, "b": pl.Int64, "v": pl.Float64, "m": pl.Boolean}


def test_an_enum_keeps_its_type_and_order_and_a_value_that_is_not_present_is_not_added():
    kind = pl.Enum(["late", "early", "never"])
    frame = pl.DataFrame({"when": pl.Series(["early", "late"], dtype=kind), "who": pl.Series(["b", "a"], dtype=pl.Categorical)})
    out = _complete(frame, columns=["when", "who"], new_column="m")
    assert out.schema["when"] == kind and out.schema["who"] == pl.Categorical
    assert out.filter("m").select(pl.col("when").cast(pl.String), pl.col("who").cast(pl.String)).rows() == [("late", "b"), ("early", "a")]
    assert "never" not in out["when"].cast(pl.String).to_list()


def test_numbers_dates_and_true_false_can_be_the_columns():
    frame = pl.select(year=pl.Series([2021, 2020]), flag=pl.Series([True, False]), day=pl.Series(["2020-01-02", "2020-01-01"]).str.to_date())
    out = _complete(frame, columns=["year", "flag", "day"], new_column="m")
    assert out.height == 8 and dict(out.schema)["day"] == pl.Date
    assert out.filter("m")["year"].to_list() == [2020, 2020, 2020, 2021, 2021, 2021]


def test_the_number_of_lines_is_the_product_of_the_numbers_of_values():
    frame = pl.DataFrame({"a": [f"a{i}" for i in range(500)], "b": [f"b{i % 300}" for i in range(500)]})
    assert _complete(frame, columns=["a", "b"]).height == 500 * 300


def test_the_step_stays_lazy():
    """The step only extends the plan: asking for the columns runs no data (the lineage asks the plan of every place)."""
    def boom(_):
        raise AssertionError("the data was read")
    lf = pl.LazyFrame({"a": ["x"], "b": ["y"]}).map_batches(boom, schema={"a": pl.String, "b": pl.String})
    out = COMPLETE(lf, {"action": "step_complete", "columns": ["a", "b"], "new_column": "m"})
    assert out.collect_schema().names() == ["a", "b", "m"]


BAD = [
    ({}, "columns"),
    ({"columns": []}, "columns"),
    ({"columns": ["a"]}, "at least 2"),
    ({"columns": "a"}, "list"),
    ({"columns": ["a", "a"]}, "twice"),
    ({"columns": ["a", "nothing"]}, "'nothing'"),
    ({"columns": ["a", "^b.*$"]}, "not a column"),
    ({"columns": ["a", "b"], "new_column": "v"}, "already"),
    ({"columns": ["a", "b"], "new_column": "a"}, "already"),
    ({"columns": ["a", "b"], "new_column": "  "}, "new_column"),
    ({"columns": ["a", "b"], "new_column": 3}, "new_column"),
    ({"columns": ["a", "b"], "values": "all"}, "values"),
]


@pytest.mark.parametrize("spec, said", BAD, ids=[f"{i}-{said}" for i, (_, said) in enumerate(BAD)])
def test_a_step_that_cannot_be_done_is_refused_with_the_reason(spec, said):
    frame = pl.LazyFrame({"a": ["x"], "b": ["y"], "v": [1]})
    with pytest.raises(TransformationError) as refused:
        COMPLETE(frame, {"action": "step_complete", **spec}).collect()
    assert "step_complete" in str(refused.value) and said in str(refused.value)
