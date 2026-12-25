"""The completion of the ids and the three checks, through the real engine path (D-0572 to D-0599, D-0613).

What is checked, on the demo recipe `1_test_data_ST22_dummy` (the ResFinder file lists 38 of the 42 ids of the metadata, the PlasmidFinder and VirulenceFinder files 41: the completion adds the
missing lines to these three tables and to no other, and no data file is changed) and on small recipes written in a temporary folder: the lines are added in the table the build reads (before the
steps of tier 1), both ways (the metadata too), with no metadata the tables complete each other, a line with no usable id stays, a look-up table is untouched, the
Source view shows the file as read, the three checks and their numbers, check 3 passes on every shipped recipe, the cache key of a table moves when another table
that takes part changes (and does not move for a table that reads none of them), a recipe whose table has no `completion` block is not run, and the data check
returns the ids as warnings, never as a problem.

PROVISIONAL (D-0613): the form of the block, the marker as a yes/no column, the Source view without the added lines.

# @deps
# consumes: app/modules/orchestrator.py (id_report, locator, read_source), app/shared/build.py (read_table: the read the build calls), app/modules/data_analysis_recipe_validator.py (check_data_analysis_recipe_data), libs/utils/src/utils/id_completion.py, libs/utils/src/utils/table_keys.py
# doc: .claude/design/studies/whole_picture_2026-11/CAUSE_AND_SOLUTIONS_ZEROS.md
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_id_completion_in_the_app.py -q
"""
import contextlib
import hashlib
import io
from pathlib import Path

import polars as pl
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.home_data_check import check_data_analysis_recipe_data, validate_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import read_table
from utils.errors import DataAnalysisRecipeError
from utils.id_completion import report_lines
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing" / "recipes"
DEMO = "1_test_data_ST22_dummy"
NOT_IN_ORIGINAL = ["51388496", "63618007", "67484464", "96995091"]   # the ids of the metadata that the ResFinder file does not list
ADDED = {"ResFinder": set(NOT_IN_ORIGINAL), "PlasmidFinder": {"72917258"}, "VirulenceFinder": {"74956817"}}
MARKER = "ResFinder_not_in_original_data"   # the demo writes one marker per table (two tables never share one, E06)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def quiet(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


def home_read(orchestrator, name, schema, recipe_id, recipe):
    """A source table as HOME's build reads it (`app.shared.build.read_table`, with the files of this view: `DataOrchestrator.locator`), the ids completed when
    `recipe` is handed in: the read under `ingredient_parts` and `prepare_ingredient`."""
    locate = orchestrator.locator(recipe_id)
    return read_table(locate(name, schema), name, schema, recipe, locate, orchestrator.read_memo)


def demo():
    orchestrator = DataOrchestrator(PIPELINES)
    raw = load_data_analysis_recipe(PIPELINES / f"{DEMO}.yaml").raw
    return orchestrator, raw


# -- the demo ------------------------------------------------------------------------------------

def test_the_resfinder_file_lacks_4_of_the_42_ids_and_the_plasmidfinder_and_virulencefinder_files_one_each():
    orchestrator, raw = demo()
    report = quiet(orchestrator.id_report, DEMO, raw)
    by = {t.table: t for t in report.tables}
    assert report.union_count == 42 and report.has_metadata and report.completed
    assert set(by["ResFinder"].added) == set(NOT_IN_ORIGINAL) and by["ResFinder"].missing_from_table == tuple(sorted(NOT_IN_ORIGINAL))
    assert by["ResFinder"].not_in_metadata == ()
    assert {t.table: set(t.added) for t in report.tables if t.added} == ADDED, "every other table of the demo has all 42 ids"
    assert by["PlasmidFinder"].not_in_metadata == () and by["VirulenceFinder"].not_in_metadata == ()
    assert report.check3_ok and all(t.no_id_lines == 0 for t in report.tables)


def test_the_demo_has_thirteen_tables_that_take_part_and_the_look_up_does_not():
    """The metadata, the nine tables of the first stage, VirulenceFinder (moved under the data schemas, D-0610) and the two QA tables made from the metadata file
    (data schemas of their own, D-0610): 13. The APEC/STEC list is a look-up (`additional_datasets_schemas`) and is never completed."""
    orchestrator, raw = demo()
    report = quiet(orchestrator.id_report, DEMO, raw)
    names = [t.table for t in report.tables]
    assert names[0] == "metadata_schema" and len(names) == 13
    assert {"VirulenceFinder", "QA_year_types", "QA_aggregated_no_key"} <= set(names)
    assert "APEC_STEC_virulence_genes" not in names   # additional tables: never completed
    assert "VirulenceFinder" not in raw["additional_datasets_schemas"]


def test_the_table_the_build_reads_has_4_more_lines_marked_and_empty_except_the_id():
    orchestrator, raw = demo()
    schema = raw["data_schemas"]["ResFinder"]
    plain = quiet(orchestrator._read_plain, "ResFinder", schema, DEMO)[0].collect()
    done = quiet(home_read, orchestrator, "ResFinder", schema, DEMO, raw).collect()
    assert done.height == plain.height + 4 and done.columns == plain.columns + [MARKER]
    assert done.head(plain.height).drop(MARKER).equals(plain), "the own lines are unchanged and keep their order"
    added = done.filter(pl.col(MARKER))
    assert added["sample_id"].to_list() == sorted(NOT_IN_ORIGINAL)
    assert all(added[c].null_count() == 4 for c in plain.columns if c != "sample_id")
    assert done.filter(~pl.col(MARKER)).height == plain.height and done.schema[MARKER] == pl.Boolean


def test_a_table_that_is_complete_gets_the_marker_column_all_false_and_no_line():
    orchestrator, raw = demo()
    schema = raw["data_schemas"]["Quast"]
    plain = quiet(orchestrator._read_plain, "Quast", schema, DEMO)[0].collect()
    done = quiet(home_read, orchestrator, "Quast", schema, DEMO, raw).collect()
    assert done.height == plain.height and done["Quast_not_in_original_data"].to_list() == [False] * plain.height


def test_the_metadata_table_is_completed_with_its_own_marker_and_here_nothing_is_added():
    orchestrator, raw = demo()
    done = quiet(home_read, orchestrator, "metadata_schema", raw["metadata_schema"], DEMO, raw).collect()
    assert "metadata_schema_not_in_original_data" in done.columns and done["metadata_schema_not_in_original_data"].sum() == 0


def test_a_look_up_table_is_read_as_it_is():
    orchestrator, raw = demo()
    schema = raw["additional_datasets_schemas"]["APEC_STEC_virulence_genes"]
    plain = quiet(orchestrator._read_plain, "APEC_STEC_virulence_genes", schema, DEMO)[0].collect()
    done = quiet(home_read, orchestrator, "APEC_STEC_virulence_genes", schema, DEMO, raw).collect()
    assert done.equals(plain)


def test_the_source_view_shows_the_file_as_read_without_the_added_lines():
    orchestrator, _ = demo()
    shown = quiet(orchestrator.read_source, DEMO, "ResFinder").collect()
    plain = quiet(orchestrator._read_plain, "ResFinder", demo()[1]["data_schemas"]["ResFinder"], DEMO)[0].collect()
    assert shown.equals(plain) and MARKER not in shown.columns


def test_no_data_file_is_changed_by_the_build(tmp_path):
    orchestrator, raw = demo()
    files = orchestrator.get_source_files(DEMO)
    before = {k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in files.items()}
    quiet(orchestrator.materialize_tier1, DEMO, "ResFinder", tmp_path / "ResFinder.parquet")
    assert {k: hashlib.sha256(Path(v).read_bytes()).hexdigest() for k, v in files.items()} == before


def test_the_built_tier_1_of_resfinder_holds_the_four_added_lines(tmp_path):
    orchestrator, _ = demo()
    table = quiet(orchestrator.materialize_tier1, DEMO, "ResFinder", tmp_path / "ResFinder.parquet").collect()
    assert set(NOT_IN_ORIGINAL) <= set(table["sample_id"].to_list())


def test_an_entity_with_no_resfinder_result_has_only_its_sample_line_and_never_reads_detected(tmp_path):
    """The recipe says what an added ResFinder line means (the `completion` of ResFinder): the tool ran and reported no resistance gene, so the line is a sample line, not a
    detection (D-0613, D-0788; item 628: every sample has a sample line). Read in `ResFinder_with_metadata` (ST22_Anchor takes no ResFinder, D-1752): one line for
    each of the four entities; the others are the 71 best hits and the 38 sample lines of the other samples."""
    orchestrator, _ = demo()
    table = quiet(orchestrator.materialize_tier1, DEMO, "ResFinder_with_metadata", tmp_path / "ResFinder_with_metadata.parquet").collect()
    mine = table.filter(pl.col("sample_id").is_in(NOT_IN_ORIGINAL))
    assert mine["sample_id"].sort().to_list() == sorted(NOT_IN_ORIGINAL) and mine["status"].to_list() == ["sample line"] * 4
    others = table.filter(~pl.col("sample_id").is_in(NOT_IN_ORIGINAL))
    assert others.height == 71 + 38 and set(others["status"].to_list()) == {"Detected", "sample line"}
    lines = others.filter(pl.col("status") == "sample line")
    assert lines.height == 38 and lines["sample_id"].n_unique() == 38 and lines["gene"].null_count() == 38
    assert len(set(lines["sample_id"].to_list()) - set(others.filter(pl.col("status") == "Detected")["sample_id"].to_list())) == 12

def test_the_resfinder_table_counts_the_four_added_lines_as_zero_genes(tmp_path):
    """The named T2 `hits_by_gene_count` (count of genes per entity) counts the lines of the file only: an added line is not a gene (a count of rows would give 1)."""
    orchestrator, _ = demo()
    path = tmp_path / "ResFinder.parquet"
    quiet(orchestrator.materialize_tier1, DEMO, "ResFinder", path)
    table = quiet(orchestrator.materialize_tier2, DEMO, "hits_by_gene_count", path).collect()
    added = table.filter(pl.col(MARKER))
    assert added["sample_id"].sort().to_list() == sorted(NOT_IN_ORIGINAL) and added["total_gene_count"].to_list() == [0] * 4
    assert added["status"].to_list() == ["no reported result"] * 4
    assert sorted(table["status"].unique().to_list()) == ["Detected", "no reported result"]
    assert table.filter(pl.col("status") == "Detected")["total_gene_count"].min() >= 1
    # D-0776: the line of a sample with no reported result is not a gene either (12 samples with no hit above the thresholds and 2 with disinfectant genes only, which
    # this table does not show: 14 samples, 0 genes, gene and identity empty)
    no_hit = table.filter((pl.col("status") == "no reported result") & ~pl.col(MARKER))
    assert no_hit.height == 14 and no_hit["total_gene_count"].to_list() == [0] * 14
    assert no_hit["gene"].null_count() == 14 and no_hit["identity"].null_count() == 14 and no_hit["overlap"].null_count() == 14


def test_the_heatmap_table_has_every_sample_with_every_gene_and_the_four_added_entities_with_none(tmp_path):
    """The table of `amr_heatmap` (its own tier 3 steps, D-0623): 42 samples times 11 genes, one line each, plus one line in the column `no AMR gene reported` for each sample with no
    such gene (a sample that has one has no line there, item 532); the lines the step `step_complete` adds read "no reported result". The four entities with no ResFinder line have the one tile `no AMR gene reported`, like the 12 samples with
    no hit above the thresholds (D-0788) and the 2 with disinfectant genes only: 18 samples. The marker of the added lines is on every line of its sample. The ResFinder
    table the other plots read keeps its empty gene and its sample line."""
    orchestrator, _ = demo()
    heat = quiet(orchestrator.materialize_plot_table, DEMO, "amr_heatmap", tmp_path).collect()
    assert heat["gene"].null_count() == 0 and (heat["gene"] == "").sum() == 0
    assert heat.height == 42 * 11 + 18 == heat.unique(["sample_id", "gene"]).height and heat["gene"].n_unique() == 12
    found = heat.filter(pl.col("predicted_phenotype").cast(pl.String) != "no reported result")
    assert found.height == 58 + 18, "58 best hits of antimicrobial genes and the 18 tiles `no AMR gene reported`"
    assert heat[MARKER].null_count() == 0
    added = heat.filter(pl.col(MARKER))
    assert sorted(added["sample_id"].unique().to_list()) == sorted(NOT_IN_ORIGINAL) and added.height == 4 * 12
    assert found.filter(pl.col(MARKER))["gene"].to_list() == ["no AMR gene reported"] * 4
    without = found.filter(pl.col("gene") == "no AMR gene reported")
    assert without.height == 18 and without["sample_id"].n_unique() == 18 and set(without["status"].to_list()) == {"no reported result"}
    assert heat.filter(pl.col("status") == "Detected")["gene"].str.contains("no AMR gene").sum() == 0
    other = quiet(orchestrator.materialize_tier1, DEMO, "ResFinder", tmp_path / "ResFinder.parquet").collect()
    assert other.filter(pl.col(MARKER))["gene"].null_count() == 4, "ResFinder itself is unchanged: other tables read it"

def test_the_qa_amr_plot_table_has_42_entities_and_4_of_them_at_zero(tmp_path):
    """`qa_amr_genes_per_sample` reads QA_AMR_per_sample: 42 entities (the 26 that keep a best hit, the 12 with no hit and the 4 added), 18 with 0 genes (2 of the 26 have disinfectant genes only, which are not
    counted), 58 genes in total (D-0757, D-0776)."""
    orchestrator, _ = demo()
    path = tmp_path / "QA_AMR_per_sample.parquet"
    quiet(orchestrator.materialize_tier1, DEMO, "QA_AMR_per_sample", path)
    table = quiet(orchestrator.materialize_tier2, DEMO, "amr_genes_per_sample", path).collect()
    assert table.height == 42 and table["sample_id"].n_unique() == 42
    zero = table.filter(pl.col("n_amr_genes") == 0)["sample_id"].to_list()
    assert len(zero) == 18 and set(NOT_IN_ORIGINAL) <= set(zero)
    assert table["n_amr_genes"].sum() == 58


def test_the_data_check_returns_the_ids_as_warnings_and_never_as_a_problem():
    check = quiet(check_data_analysis_recipe_data, PIPELINES / f"{DEMO}.yaml")
    assert check.problems == [] and check.ids_error is None
    assert check.ids is not None and [t.table for t in check.ids.tables if t.added] == list(ADDED)
    assert any("ResFinder" in line and "4 line(s) were added" in line for line in report_lines(check.ids))
    assert all(any(name in line and "1 line(s) were added" in line for line in report_lines(check.ids)) for name in ("PlasmidFinder", "VirulenceFinder"))


def test_the_plain_data_check_does_not_make_the_checks_of_the_ids():
    assert quiet(validate_data_analysis_recipe_data, PIPELINES / f"{DEMO}.yaml") == []
    check = quiet(check_data_analysis_recipe_data, PIPELINES / f"{DEMO}.yaml", False)
    assert check.ids is None and check.problems == []


SHIPPED = sorted(p.stem for p in PIPELINES.glob("*.yaml") if not p.name.endswith(".data.yaml"))      # an example-data file (`<id>.data.yaml`, D-1022) is not a recipe


@pytest.mark.parametrize("recipe_id", SHIPPED)
def test_check_3_passes_on_every_shipped_recipe_and_nothing_is_a_problem(recipe_id):
    """After the completion every table that takes part holds the same ids: a difference is a bug of the app (D-0590)."""
    orchestrator = DataOrchestrator(PIPELINES)
    raw = load_data_analysis_recipe(PIPELINES / f"{recipe_id}.yaml").raw
    report = quiet(orchestrator.id_report, recipe_id, raw)
    if report is not None:
        assert report.check3_ok, report.as_dict()


def test_the_demo_has_no_line_without_an_id_and_the_completion_adds_the_missing_ids_to_three_tables():
    """The three lines with no usable id were removed from the shipped metadata file (D-0624): its report lists none; the behaviour itself is tested on a small file below.
    The demo recipe has 42 ids; ResFinder lacks 4 of them, PlasmidFinder 1 and VirulenceFinder 1, so the app adds those lines (it was the 12 lines of MLST in the dropped recipe `demo_abromics`)."""
    orchestrator = DataOrchestrator(PIPELINES)
    raw = load_data_analysis_recipe(PIPELINES / f"{DEMO}.yaml").raw
    report = quiet(orchestrator.id_report, DEMO, raw)
    by = {t.table: t for t in report.tables}
    assert by["metadata_schema"].no_id_lines == 0 and by["metadata_schema"].no_id_line_numbers == ()
    assert report.union_count == 42 and {name: set(by[name].added) for name in ADDED} == ADDED and report.check3_ok
    assert "no usable id" not in " ".join(report_lines(report))


def test_an_empty_a_dash_and_two_quote_marks_in_the_id_column_are_three_lines_with_no_usable_id(tmp_path):
    """Own small fixture (the shipped demo file no longer holds these lines): the id column declares `null_values: ["", "-"]`; two quote marks are an empty text."""
    data = tmp_path / "data"
    data.mkdir()
    (data / "meta.tsv").write_text("sample_id\tv\ns1\t1\n\t2\n-\t3\ns2\t4\n\"\"\t5\n")
    (data / "A.tsv").write_text("sample_id\tv\ns1\t1\n")
    meta = minimal_schema({"sample_id": "String", "v": "Float64"}, entity_key="sample_id", table_id="metadata_schema", label=Path(str(data / "meta.tsv")).stem)
    meta["input_fields"]["sample_id"]["null_values"] = ["", "-"]
    recipe = minimal_recipe("w", schemas={"A": minimal_schema({"sample_id": "String", "v": "Float64"}, entity_key="sample_id", label=Path(str(data / "A.tsv")).stem)})
    recipe["metadata_schema"] = meta
    write_recipe(tmp_path / "w.yaml", recipe, data={"A": "data/A.tsv", "metadata_schema": "data/meta.tsv"})
    orchestrator = DataOrchestrator(tmp_path, example_base=data)
    report = quiet(orchestrator.id_report, "w", recipe)
    by = {t.table: t for t in report.tables}
    assert by["metadata_schema"].no_id_lines == 3 and by["metadata_schema"].no_id_line_numbers == (2, 3, 5)
    assert report.union_count == 2 and "3 line(s) have no usable id" in " ".join(report_lines(report))


# -- small recipes -------------------------------------------------------------------------------

def world(tmp_path, tables, metadata=None, additional=None, blocks=True):
    """A recipe `w` with the data tables `tables` ({id: [ids]}), an optional metadata ({ids} or a list that may hold missing ids) and an optional look-up."""
    data = tmp_path / "data"
    data.mkdir(parents=True, exist_ok=True)

    def table(name, ids, entity=True, meta=False):
        (data / f"{name}.tsv").write_text("sample_id\tv\n" + "".join(f"{i if i is not None else ''}\t{k}\n" for k, i in enumerate(ids)))
        out = minimal_schema({"sample_id": "String", "v": "Float64"}, entity_key="sample_id" if entity else None, table_id="metadata_schema" if meta else None, label=Path(str(data / f"{name}.tsv")).stem)
        if not blocks:
            out.pop("completion", None)
        return out

    schemas = {name: table(name, ids) for name, ids in tables.items()}
    files = {name: f"data/{name}.tsv" for name in tables}
    recipe = minimal_recipe("w", schemas=schemas)
    if metadata is not None:
        recipe["metadata_schema"] = table("meta", metadata, meta=True)
        files["metadata_schema"] = "data/meta.tsv"
    if additional is not None:
        recipe["additional_datasets_schemas"] = {"L": table("L", additional, entity=False)}
        files["L"] = "data/L.tsv"
    write_recipe(tmp_path / "w.yaml", recipe, data=files)      # W5 (D-0967): the files are listed in the example-data file, the recipe names none
    return DataOrchestrator(tmp_path, example_base=data), recipe


def table_of(orchestrator, recipe, name):
    schema = recipe["metadata_schema"] if name == "metadata_schema" else recipe["data_schemas"][name]
    return quiet(home_read, orchestrator, name, schema, "w", recipe).collect()


def test_both_ways_the_metadata_gets_the_ids_of_the_data_and_the_data_get_the_ids_of_the_metadata(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1", "s2"], "B": ["s2", "s9"]}, metadata=["s1", "s2", "s3"])
    meta, a, b = (table_of(orchestrator, recipe, n) for n in ("metadata_schema", "A", "B"))
    assert meta["sample_id"].to_list()[3:] == ["s9"] and meta["metadata_schema_not_in_original_data"].to_list() == [False, False, False, True]
    assert a["sample_id"].to_list()[2:] == ["s3", "s9"] and b["sample_id"].to_list()[2:] == ["s1", "s3"]
    report = quiet(orchestrator.id_report, "w", recipe)
    by = {t.table: t for t in report.tables}
    assert by["B"].not_in_metadata == ("s9",) and by["B"].missing_from_table == ("s1", "s3") and report.check3_ok and report.union_count == 4


def test_with_no_metadata_the_data_tables_complete_each_other(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    assert table_of(orchestrator, recipe, "A")["sample_id"].to_list() == ["s1", "s2"]
    assert table_of(orchestrator, recipe, "B")["sample_id"].to_list() == ["s2", "s1"]
    report = quiet(orchestrator.id_report, "w", recipe)
    assert not report.has_metadata and report.check3_ok and report.tables[0].not_in_metadata is None


def test_a_line_with_no_usable_id_stays_is_listed_and_is_given_to_no_other_table(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"]}, metadata=["s1", None, "s2"])
    meta, a = table_of(orchestrator, recipe, "metadata_schema"), table_of(orchestrator, recipe, "A")
    assert meta.height == 3 and a["sample_id"].to_list() == ["s1", "s2"], "the empty id is not an id: it is not added to A"
    report = quiet(orchestrator.id_report, "w", recipe)
    assert report.tables[0].no_id_lines == 1 and report.tables[0].no_id_line_numbers == (2,) and report.union_count == 2 and report.check3_ok


def test_a_look_up_table_with_ids_is_not_completed_and_does_not_widen_the_union(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"]}, metadata=["s1"], additional=["zz1", "zz2"])
    done = quiet(home_read, orchestrator, "L", recipe["additional_datasets_schemas"]["L"], "w", recipe).collect()
    assert done["sample_id"].to_list() == ["zz1", "zz2"] and not [c for c in done.columns if c.endswith("not_in_original_data")]
    assert quiet(orchestrator.id_report, "w", recipe).union_count == 1


def test_an_empty_data_table_is_completed_to_the_whole_union(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": []}, metadata=["s1", "s2"])
    done = table_of(orchestrator, recipe, "A")
    assert done["sample_id"].to_list() == ["s1", "s2"] and done["A_not_in_original_data"].to_list() == [True, True]


def test_a_recipe_with_no_entity_id_is_read_as_before_and_has_no_report(tmp_path):
    data = tmp_path / "d"
    data.mkdir()
    (data / "t.tsv").write_text("x\n1\n")
    recipe = minimal_recipe("w", schemas={"T": minimal_schema({"x": "Int64"}, label=Path(str(data / "t.tsv")).stem)}, plots={})
    write_recipe(tmp_path / "w.yaml", recipe, data={"T": "d/t.tsv"})
    orchestrator = DataOrchestrator(tmp_path, example_base=data)
    assert quiet(orchestrator.id_report, "w", recipe) is None
    assert quiet(home_read, orchestrator, "T", recipe["data_schemas"]["T"], "w", recipe).collect().columns == ["x"]


def test_a_table_with_an_entity_id_and_no_block_is_not_read_by_the_engine(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"]}, blocks=False)
    with pytest.raises(DataAnalysisRecipeError) as error:
        quiet(home_read, orchestrator, "A", recipe["data_schemas"]["A"], "w", recipe)
    assert "completion" in str(error.value) and "'A'" in str(error.value)


def test_a_table_that_cannot_be_read_stops_the_completion_of_the_others_and_names_itself(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    (tmp_path / "data" / "B.tsv").unlink()
    with pytest.raises(Exception, match=r"The ids of the table 'B' could not be read, so the ids of the tables cannot be made equal") as error:
        quiet(home_read, orchestrator, "A", recipe["data_schemas"]["A"], "w", recipe)
    assert "'B'" in str(error.value) and "ids" in str(error.value)


def test_the_marker_column_is_a_normal_column_that_the_steps_of_tier_1_can_read(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"]}, metadata=["s1", "s2"])
    recipe["data_schemas"]["A"]["tier1"] = {"steps": [{"action": "polars_with_columns", "named_exprs": {"flag": "pl.col('A_not_in_original_data')"}}]}
    table = quiet(orchestrator.prepare_ingredient, "A", recipe["data_schemas"]["A"], "w", recipe).collect()
    assert table["sample_id"].to_list() == ["s1", "s2"] and table["flag"].to_list() == [False, True]


# -- the keys of the stored tables ---------------------------------------------------------------

def keys(orchestrator):
    clear_data_analysis_recipe_cache()
    return quiet(orchestrator.compute_data_analysis_recipe_keys, "w")


def test_a_change_in_another_table_that_takes_part_moves_the_key_of_a_table_that_reads_one_and_not_the_key_of_a_table_that_reads_none(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]}, metadata=["s1"], additional=["zz"])
    recipe["joins"] = {"J": {"ui_label": "J", "from": ["A"], "tier1": {"steps": []}}}
    recipe["data_schemas"]["B"]["tier1"] = {"steps": []}
    write_recipe(tmp_path / "w.yaml", recipe)
    before = keys(orchestrator)
    (tmp_path / "data" / "B.tsv").write_text("sample_id\tv\ns2\t0\ns7\t1\n")   # B takes part: A and J now lack a line for s7
    after = keys(orchestrator)
    assert after.tier1_key_of("A") != before.tier1_key_of("A") and after.tier1_key_of("J") != before.tier1_key_of("J")
    assert after.tier1_key_of("L") == before.tier1_key_of("L"), "a look-up reads no table that takes part: its stored table stays valid"


def test_a_change_of_the_meaning_or_the_marker_moves_the_key(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"]}, metadata=["s1"])
    before = keys(orchestrator)
    recipe["data_schemas"]["A"]["completion"]["meaning"] = "unknown"
    write_recipe(tmp_path / "w.yaml", recipe)
    assert keys(orchestrator).tier1_key_of("A") != before.tier1_key_of("A")


def test_a_table_that_reads_a_participant_depends_on_the_data_file_of_every_participant(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    parts = load_data_analysis_recipe(tmp_path / "w.yaml").table_parts
    assert set(parts["A"].datasets) == {"A", "B"} and set(parts["B"].datasets) == {"A", "B"}
