"""The data analysis recipe data check, and the loud failure of a dataset that cannot be loaded (issue #18).

Before: a declared field that matches no column stayed silent, and a dataset that failed to load
was dropped from the assembly with one console line (its join steps were skipped). In format 1 a value that does
not fit its declared type is reported here too (the declared Polars types are applied at ingestion), and a schema has
no `output_fields` any more.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_data_analysis_recipe_data_check.py -q
"""
from pathlib import Path
from textwrap import dedent

from app.tests.example_data_templates import has_example_data
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.data_analysis_recipe_validator import find_data_analysis_recipes
from app.modules.home_data_check import validate_data_analysis_recipe_data as _validate
from app.tests.listed_data import list_data
from app.modules.orchestrator import DataOrchestrator
from utils.errors import IngestionError

ROOT = Path(__file__).resolve().parents[2]
DATA_ANALYSIS_RECIPES_DIR = ROOT / "testing" / "recipes"


@pytest.mark.parametrize("path", [p for p in find_data_analysis_recipes(DATA_ANALYSIS_RECIPES_DIR) if has_example_data(p)], ids=lambda p: p.name)      # no example data, no data to check (D-1022)
def test_shipped_data_analysis_recipes_declare_only_columns_their_datasets_have(path):
    problems = validate_data_analysis_recipe_data(path)
    assert problems == [], "\n".join(str(p) for p in problems)


# --- small data analysis recipes written for the test ---------------------------------------------------

_ANALYSIS = """
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: A
        mapping: {x: a}
        layers:
          - name: geom_bar
"""


def validate_data_analysis_recipe_data(path):
    return _validate(path)


def _validate_listed(recipe: Path):
    """The data check of a test recipe whose paths moved into its example-data file, relative to its folder."""
    return _validate(recipe, example_base=recipe.parent)


def _listed(recipe: Path) -> Path:
    """W5 (D-0967): the recipe names no data file; its paths move into its example-data file, relative to its folder (the check is told that base)."""
    list_data(recipe, base=recipe.parent)
    return recipe


def _make_data_analysis_recipe(tmp_path: Path, *, reads_header="sample_id\treads", reads_rows=("s1\t10", "s2\t20"),
             reads_type="Float64") -> Path:
    """A data analysis recipe with two datasets (A, B) and a collection J joining B onto A."""
    (tmp_path / "a.tsv").write_text("sample_id\tcountry\ns1\tNO\ns2\tSE\n")
    (tmp_path / "b.tsv").write_text(reads_header + "\n" + "\n".join(reads_rows) + "\n")
    data_analysis_recipe = tmp_path / "proj.yaml"
    data_analysis_recipe.write_text(dedent(f"""
        id: proj
        data_engine: python-polars
        plot_engine: python-plotnine
        data_schemas:
          A:
            source: {{type: local_tsv, path: {tmp_path / 'a.tsv'}}}
            null_values: []
            strip: false
            input_fields:
              sample_id: {{type: Categorical}}
              country: {{type: Categorical}}
          B:
            source: {{type: local_tsv, path: {tmp_path / 'b.tsv'}}}
            null_values: []
            strip: false
            input_fields:
              sample_id: {{type: Categorical}}
              reads: {{type: {reads_type}}}
        joins:
          J:
            ingredients:
              - dataset_id: A
              - dataset_id: B
            tier1:
              steps:
                - action: polars_join
                  right_ingredient: B
                  'on': [sample_id]
                  how: left
                  maintain_order: left_right
          OnlyA:
            ingredients:
              - dataset_id: A
            tier1:
              steps: []
        """) + _ANALYSIS)
    return data_analysis_recipe


def test_a_consistent_data_analysis_recipe_has_no_problems(tmp_path):
    data_analysis_recipe = _make_data_analysis_recipe(tmp_path)
    assert _validate_listed(_listed(data_analysis_recipe)) == []


def test_a_missing_input_column_is_reported_as_a_dataset_that_cannot_be_loaded(tmp_path):
    data_analysis_recipe = _make_data_analysis_recipe(tmp_path, reads_header="sample_id\tread_count")
    [problem] = _validate_listed(_listed(data_analysis_recipe))
    assert problem.location == "data_schemas.B"
    assert "cannot be loaded" in problem.problem and "not found in the source file" in problem.problem
    assert "reads" in problem.problem


def test_a_value_that_does_not_fit_the_declared_type_is_reported_with_the_column_and_the_value(tmp_path):
    """The declared Polars types are applied at ingestion, so the data check sees a text in a Float64 column (issue #11)."""
    data_analysis_recipe = _make_data_analysis_recipe(tmp_path, reads_rows=("s1\tabc", "s2\t20"))
    [problem] = _validate_listed(_listed(data_analysis_recipe))
    assert problem.location == "data_schemas.B"
    assert "The column 'reads' is declared as Float64" in problem.problem and "'abc'" in problem.problem


def test_a_missing_data_file_is_reported(tmp_path):
    data_analysis_recipe = _make_data_analysis_recipe(tmp_path)
    (tmp_path / "b.tsv").unlink()
    [problem] = _validate_listed(_listed(data_analysis_recipe))
    assert problem.location == "data_schemas.B" and "cannot be loaded" in problem.problem


# --- a step that cannot run on its declared type (issue #71) ---------------------------------------------

def _recipe_with_a_split_step(tmp_path: Path, code_type: str) -> Path:
    """Dataset B declares `code` as <code_type> and splits it on "/" in tier 1 (needs text, not categorical)."""
    (tmp_path / "b.tsv").write_text("sample_id\tcode\ns1\t1/2\ns2\t3/4\n")
    recipe = tmp_path / "split.yaml"
    recipe.write_text(dedent(f"""
        id: split
        data_engine: python-polars
        plot_engine: python-plotnine
        data_schemas:
          B:
            source: {{type: local_tsv, path: {tmp_path / 'b.tsv'}}}
            null_values: []
            strip: false
            input_fields:
              sample_id: {{type: Categorical}}
              code: {{type: {code_type}}}
            tier1:
              steps:
                - action: polars_str_split
                  columns: [code]
                  by: "/"
        joins:
          OnlyB:
            ingredients:
              - dataset_id: B
            tier1:
              steps: []
        """) + _ANALYSIS.replace("target_dataset: A", "target_dataset: OnlyB"))
    return recipe


def test_a_step_that_cannot_run_on_the_declared_type_is_reported(tmp_path):
    """Found 2026-11-11: Detailed_summary declared a column categorical and split it as text; the check
    passed (it only planned the query) while the dataset could not be built."""
    recipe = _recipe_with_a_split_step(tmp_path, "Categorical")
    [problem] = _validate_listed(_listed(recipe))
    assert problem.location == "data_schemas.B"
    assert "wrangling cannot run" in problem.problem and "code" in problem.problem


def test_the_same_step_on_a_text_column_has_no_problem(tmp_path):
    recipe = _recipe_with_a_split_step(tmp_path, "String")
    assert _validate_listed(_listed(recipe)) == []


def _recipe_with_a_cast_step(tmp_path: Path, expression: str) -> Path:
    """Dataset B holds the texts 1/2 and 3/4 in `code`; tier 1 adds a column from `expression`."""
    (tmp_path / "b.tsv").write_text("sample_id\tcode\ns1\t1/2\ns2\t3/4\n")
    recipe = tmp_path / "castit.yaml"
    recipe.write_text(dedent(f"""
        id: castit
        data_engine: python-polars
        plot_engine: python-plotnine
        data_schemas:
          B:
            source: {{type: local_tsv, path: {tmp_path / 'b.tsv'}}}
            null_values: []
            strip: false
            input_fields:
              sample_id: {{type: Categorical}}
              code: {{type: String}}
            tier1:
              steps:
                - action: polars_with_columns
                  named_exprs:
                    x: "{expression}"
        joins:
          OnlyB:
            ingredients:
              - dataset_id: B
            tier1:
              steps: []
        """) + _ANALYSIS.replace("target_dataset: A", "target_dataset: OnlyB"))
    return recipe


def test_a_step_that_fails_on_the_values_is_reported_not_passed_in_silence(tmp_path):
    """D-0050: the check ran the step on one row and swallowed every Polars error that was not a schema or column error,
    so a recipe whose step fails on its own data passed the check and failed when it was built."""
    recipe = _recipe_with_a_cast_step(tmp_path, "pl.col('code').cast(pl.Int64)")
    [problem] = _validate_listed(_listed(recipe))
    assert problem.location == "data_schemas.B"
    assert "wrangling cannot run" in problem.problem and "code" in problem.problem
    assert problem.tip and problem.tip.startswith("Suggestion:")


def test_the_same_step_on_values_that_fit_has_no_problem(tmp_path):
    recipe = _recipe_with_a_cast_step(tmp_path, "pl.col('code').str.len_chars()")
    assert _validate_listed(_listed(recipe)) == []


# --- the build ---------------------------------------------------------------------------------

def _build(tmp_path: Path, collection: str):
    _listed(tmp_path / "proj.yaml")
    clear_data_analysis_recipe_cache()
    orchestrator = DataOrchestrator(tmp_path, example_base=tmp_path)
    return orchestrator.materialize_tier1("proj", collection, tmp_path / f"{collection}.parquet",
                                          keys=orchestrator.compute_data_analysis_recipe_keys("proj"))


def test_the_build_works_when_every_dataset_loads(tmp_path):
    _make_data_analysis_recipe(tmp_path)
    assert _build(tmp_path, "J").collect().columns == ["sample_id", "country", "reads"]


def test_the_build_fails_loudly_when_a_dataset_it_needs_cannot_be_loaded(tmp_path):
    _make_data_analysis_recipe(tmp_path, reads_header="sample_id\tread_count")
    with pytest.raises(IngestionError) as err:
        _build(tmp_path, "J")
    assert "'B'" in str(err.value) and "'J'" in str(err.value) and "not found in the source file" in str(err.value)


def test_a_broken_dataset_that_the_collection_does_not_use_does_not_stop_the_build(tmp_path):
    _make_data_analysis_recipe(tmp_path, reads_header="sample_id\tread_count")
    assert _build(tmp_path, "OnlyA").collect().columns == ["sample_id", "country"]
