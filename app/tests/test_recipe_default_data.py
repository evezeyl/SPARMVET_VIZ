"""A shipped template reads the data files its example-data file lists, where there is no session (D-0425 part 1 moved by W5: D-0967, D-1022).

The owner's requirement (D-0425): "We need to ensure that the recipe read the test data as a default fallback". Since slice W5 a recipe names no data
file (D-0967): the test data of a template is listed in its example-data file `<template id>.data.yaml` (D-1022). In HOME it is copied into a session
only after "Continue" (W4b); where there is no session (a script, a test of the engine, BLUEPRINT's check) the engine reads the listed files themselves.
These tests check that, for every shipped template, every table reads exactly the file its example-data file lists, and that nothing else is ever
read in its place (D-0968: no file named after the table in a data folder, no path of the recipe).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_default_data.py -q
"""
from pathlib import Path
from textwrap import dedent

import polars as pl
from polars.testing import assert_frame_equal
import pytest

from app.modules.data_analysis_recipe_validator import find_data_analysis_recipes
from app.modules.home_data_check import validate_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from utils.table_keys import load_data_analysis_recipe
from ingestion.ingestor import ingest_file
from app.tests.example_data_templates import has_example_data
from app.tests.fresh_user_data import with_fresh_user_data
from utils.example_data import example_data_file_of, read_example_data
from utils.errors import IngestionError

REPO = Path(__file__).resolve().parents[2]
RECIPES_DIR = REPO / "testing" / "recipes"
SHIPPED = [p for p in find_data_analysis_recipes(RECIPES_DIR) if has_example_data(p)]      # a template without example data names no data to read (D-1022)
DEMO = "1_test_data_ST22_dummy"
# Recipes that are broken on purpose are not in this folder (the retest recipes have their own folder and tests,
# test_retest_data_analysis_recipes.py); a shipped recipe that the load gate rejects fails the per-recipe test below, with the gate's reason.


@pytest.fixture(scope="module")
def local(tmp_path_factory):
    """The Bootloader on the local development deployment, started from the repository root, and an orchestrator built as server.py builds it."""
    mp = pytest.MonkeyPatch()
    for var in ("SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE"):
        mp.delenv(var, raising=False)
    mp.setenv("SPARMVET_DEPLOYMENT", with_fresh_user_data("testing/deployments/local.yaml", tmp_path_factory.mktemp("deployment")))
    mp.chdir(REPO)
    from app.src.bootloader import Bootloader

    boot = Bootloader()
    # an orchestrator with no sessions (no copy opener): the files the example-data files list are read, as a script or a test of the engine reads them
    orchestrator = DataOrchestrator(data_analysis_recipes_dir=boot.get_location("data_analysis_recipes"), imports_dir=boot.get_imports_dir())
    yield boot, orchestrator
    mp.undo()


def test_the_shipped_recipes_were_found(capsys):
    print(f"shipped recipes found: {len(SHIPPED)}: {[p.stem for p in SHIPPED]}")
    assert SHIPPED, "no shipped recipe found: the discovery is broken, not the recipes"
    assert DEMO in [p.stem for p in SHIPPED]


def _listed(recipe_id: str) -> dict:
    """{table: path from the project root} of the example-data file of a shipped template (the file writes it from the recipe's folder, D-1148)."""
    read = read_example_data(example_data_file_of(RECIPES_DIR / f"{recipe_id}.yaml"), recipe_id, None, project=REPO)
    assert read.found and not read.problems, f"{recipe_id}: its example-data file: {read.problems or 'missing'}"
    return {table: entry.from_project for table, entry in read.entries.items()}


def test_the_local_deployment_has_no_lookup_of_its_own(local):
    boot, orchestrator = local
    assert not hasattr(boot, "data_lookup") and orchestrator.copy_opener is None


@pytest.mark.parametrize("recipe_path", SHIPPED, ids=lambda p: p.stem)
def test_each_table_reads_the_file_its_example_data_file_lists(local, recipe_path):
    boot, orchestrator = local
    recipe_id = recipe_path.stem
    # No recipe of the shipped pipelines/ folder is marked broken on purpose (the broken ones are the retest recipes, in their own folder
    # with their own tests): a shipped recipe that the load gate rejects here is a failure of D-0425, never a skip.
    if recipe_id in boot.rejected_data_analysis_recipes:
        reason = "; ".join(str(p) for p in boot.rejected_data_analysis_recipes[recipe_id]["problems"][:3])
        pytest.fail(f"the load gate rejects the shipped recipe '{recipe_id}' with the local development deployment: {reason}")
    schemas = orchestrator.dataset_schemas(recipe_id)
    assert schemas, f"'{recipe_id}' has no table"
    listed = _listed(recipe_id)
    assert set(listed) == set(schemas), f"{recipe_id}: tables with no listed file: {sorted(set(schemas) - set(listed))}"
    declared_tables = 0
    for table, schema in schemas.items():
        declared = listed[table]
        declared_tables += 1
        expected = (REPO / declared).resolve()
        located = orchestrator.locate_dataset_file(recipe_id, table, schema)
        assert located is not None, f"{recipe_id}/{table}: the file '{declared}' that the example-data file lists is not found"
        assert Path(located).resolve() == expected, f"{recipe_id}/{table}: reads {located}, the example-data file lists {declared}"
        assert expected.is_file(), f"{recipe_id}/{table}: {declared} does not exist"
        assert REPO in expected.parents, f"{recipe_id}/{table}: {declared} is outside the repository"
        # a path under testing/data is the repository's test data; the other examples (reference data, a library's test data) stay inside the repository
        if "testing/data" in str(declared):
            assert (REPO / "testing" / "data").resolve() in expected.parents
        # the file `get_source_files` hashes for the session key is that same file
        assert Path(orchestrator.get_source_files(recipe_id)[table]).resolve() == expected
    assert declared_tables, f"'{recipe_id}': no table lists a file"


def _text_fields(schema: dict) -> list[tuple[str, str, list]]:
    """(slug, name in the file, the texts that mean missing) of every declared field of a text type, in declared order."""
    out = []
    for slug, spec in (schema.get("input_fields") or {}).items():
        spec = spec or {}
        if spec.get("type") in ("String", "Categorical"):
            missing = spec.get("null_values", schema.get("null_values")) or []
            out.append((slug, spec.get("original_name") or slug, list(missing)))
    return out


@pytest.mark.parametrize("recipe_path", SHIPPED, ids=lambda p: p.stem)
def test_each_table_reads_the_rows_of_its_declared_file(local, recipe_path):
    """Content, not only paths: what the app reads for a table IS the declared file, on every declared column, in row order.

    Two comparisons that do not share their reading: (1) the table `read_source` returns equals the table the ingestion's own reader
    (`ingest_file`) gives from the declared path with the same declared fields (all columns, all rows, in order); (2) independent of the
    ingestion: the column names read are the declared ones, and up to three text columns equal the plain text read of the file, row by row,
    wherever the file's value is not one of the field's declared missing-value texts."""
    _, orchestrator = local
    recipe_id = recipe_path.stem
    compared = 0
    listed = _listed(recipe_id)
    for table, schema in orchestrator.dataset_schemas(recipe_id).items():
        declared = listed[table]
        path = REPO / declared
        got = orchestrator.read_source(recipe_id, table).collect()
        # (1) the ingestion's reader, called on the declared path
        reference = ingest_file(path, table, schema).collect()
        try:
            assert_frame_equal(got, reference)
        except AssertionError as error:
            raise AssertionError(f"{recipe_id}/{table}: the table read is not the table the ingestion reads from {declared}: {error}") from None
        # (2) independent of the ingestion
        assert sorted(got.columns) == sorted((schema.get("input_fields") or {})), (
            f"{recipe_id}/{table}: columns read {got.columns} are not the declared fields")
        direct = pl.read_csv(path, separator="\t", infer_schema=False)
        assert got.height == direct.height, f"{recipe_id}/{table}: {got.height} rows read, {direct.height} in {declared}"
        for slug, column, missing in _text_fields(schema)[:3]:
            want = direct[column]
            if schema.get("strip"):
                want = want.str.strip_chars()
            for row, (read, text) in enumerate(zip(got[slug].cast(pl.String).to_list(), want.to_list())):
                if text is None or text == "" or text in missing:
                    continue
                assert read == text, f"{recipe_id}/{table}: row {row}, '{slug}': read {read!r}, the file has {text!r} ({declared})"
            compared += 1
        # a table with no text column is compared by (1) and by the names and row count above only
    assert compared, f"{recipe_id}: no table had a text column to compare values by"


def test_every_discovered_recipe_is_available_to_the_checks(local):
    """The number of recipes the per-recipe cases go through equals the number discovered: none is rejected by the load gate, none is empty."""
    boot, orchestrator = local
    discovered = [p.stem for p in SHIPPED]
    checked = [r for r in discovered if r not in boot.rejected_data_analysis_recipes and orchestrator.dataset_schemas(r)]
    assert checked == discovered, f"left out: {sorted(set(discovered) - set(checked))}"
    print(f"recipes discovered {len(discovered)}, checked {len(checked)}")


def test_two_tables_that_name_the_same_file_read_the_same_file(local):
    _, orchestrator = local
    schemas = orchestrator.dataset_schemas(DEMO)
    a = orchestrator.locate_dataset_file(DEMO, "Summary", schemas["Summary"])
    b = orchestrator.locate_dataset_file(DEMO, "Summary_quality", schemas["Summary_quality"])
    assert a is not None and Path(a).resolve() == Path(b).resolve()


def test_the_demo_table_really_reads_the_declared_file(local):
    """A real read, not only a path: the rows and the sample ids that come out of the orchestrator are those of the declared file."""
    _, orchestrator = local
    schemas = orchestrator.dataset_schemas(DEMO)
    declared = REPO / _listed(DEMO)["Summary_quality"]
    direct = pl.read_csv(declared, separator="\t", infer_schema=False)
    assert direct.height >= 40  # the example is not a stub (42 rows today)
    recipe = load_data_analysis_recipe(RECIPES_DIR / f"{DEMO}.yaml").raw
    for lf in (
        orchestrator.read_source(DEMO, "Summary_quality"),
        # tier 1 of Summary_quality has no step: its T1 is the file as the ingestion reads it
        orchestrator.prepare_ingredient("Summary_quality", schemas["Summary_quality"], DEMO, recipe=recipe),
    ):
        got = lf.collect()
        assert got.height == direct.height
        assert sorted(got["sample_id"].cast(pl.String).to_list()) == sorted(direct["sample_id"].to_list())


# --- priority and edge cases -------------------------------------------------------------------------------------

def _world(tmp_path: Path, *, listed: bool = True, declared_exists: bool = True):
    """One table A, a recipe that names no file (W5), its example-data file listing `declared/a.tsv` (or no such file), and a decoy folder."""
    raw = tmp_path / "raw"
    raw.mkdir()
    declared = tmp_path / "declared" / "a.tsv"
    declared.parent.mkdir()
    if declared_exists:
        declared.write_text("sample_id\tcountry\ns1\tNO\ns2\tSE\n")
    recipes = tmp_path / "recipes"
    recipes.mkdir()
    (recipes / "proj.yaml").write_text(dedent("""
        id: proj
        data_engine: python-polars
        plot_engine: python-plotnine
        data_schemas:
          A:
            source: {type: local_tsv}
            null_values: []
            strip: false
            input_fields:
              sample_id: {type: Categorical}
              country: {type: Categorical}
            tier1:
              steps: []
        analysis_groups:
          g:
            ui_label: G
            plots:
              p:
                ui_label: P
                target_dataset: A
                mapping: {x: country}
                layers:
                  - name: geom_bar
        """))
    if listed:
        (recipes / "proj.data.yaml").write_text("recipe_id: proj\ntables:\n  A: {path: ../declared/a.tsv}\n")
    return recipes, raw, declared


def _orch(recipes, tmp_path, **kw):
    return DataOrchestrator(recipes, example_base=tmp_path, **kw)


def _ids(orchestrator):
    return sorted(orchestrator.read_source("proj", "A").collect()["sample_id"].cast(pl.String).to_list())


def test_with_no_session_the_listed_file_is_read_and_a_file_of_the_same_name_in_a_data_folder_is_ignored(tmp_path):
    recipes, raw, declared = _world(tmp_path)
    (raw / "A.tsv").write_text("sample_id\tcountry\nx1\tDK\n")  # a decoy: another file of the same table name
    orchestrator = _orch(recipes, tmp_path)
    assert Path(orchestrator.locate_dataset_file("proj", "A", orchestrator.dataset_schemas("proj")["A"])) == declared
    assert _ids(orchestrator) == ["s1", "s2"]


def test_a_recipe_imported_from_a_bundle_reads_the_folder_of_its_import_not_its_listing(tmp_path):
    recipes, raw, declared = _world(tmp_path)
    imports = tmp_path / "imports"
    (imports / "proj" / "data").mkdir(parents=True)
    (imports / "proj" / "data" / "A.tsv").write_text("sample_id\tcountry\nb1\tIS\n")
    assert _ids(_orch(recipes, tmp_path, imports_dir=imports)) == ["b1"]


def test_a_table_the_example_data_file_does_not_list_has_no_file_even_with_a_file_of_its_name_in_a_data_folder(tmp_path):
    recipes, raw, _ = _world(tmp_path, listed=False, declared_exists=False)
    (raw / "A.tsv").write_text("sample_id\tcountry\nr1\tSE\n")
    orchestrator = DataOrchestrator(recipes, example_base=raw)
    assert "A" not in orchestrator.get_source_files("proj")
    with pytest.raises(IngestionError, match="no example-data file"):
        orchestrator.read_source("proj", "A")


def test_a_listed_file_that_is_missing_is_never_replaced_by_a_file_of_the_same_table_name(tmp_path):
    recipes, raw, declared = _world(tmp_path, declared_exists=False)
    (raw / "A.tsv").write_text("sample_id\tcountry\nx1\tDK\n")  # the decoy that must NOT be read silently
    orchestrator = _orch(recipes, tmp_path)
    schema = orchestrator.dataset_schemas("proj")["A"]
    assert orchestrator.locate_dataset_file("proj", "A", schema) is None
    assert "A" not in orchestrator.get_source_files("proj")
    with pytest.raises(IngestionError) as error:
        orchestrator.read_source("proj", "A")
    assert "A" in str(error.value) and declared.name in str(error.value)


def test_the_data_check_names_the_table_and_the_listed_file_that_is_missing(tmp_path):
    recipes, raw, declared = _world(tmp_path, declared_exists=False)
    (raw / "A.tsv").write_text("sample_id\tcountry\nx1\tDK\n")
    problems = validate_data_analysis_recipe_data(recipes / "proj.yaml", example_base=tmp_path)
    assert problems, "a recipe whose listed data file is missing passed the data check"
    text = " ".join(str(p) for p in problems)
    assert "A" in text and declared.name in text and problems[0].kind == "missing_file", text


def test_every_shipped_template_has_every_file_it_lists(local):
    """The count the report quotes: tables with a listed file, over every shipped template, all exist."""
    _, orchestrator = local
    missing = []
    total = 0
    for path in SHIPPED:
        for table, declared in _listed(path.stem).items():
            total += 1
            if not (REPO / declared).is_file():
                missing.append(f"{path.stem}/{table}: {declared}")
    print(f"tables with a listed file: {total}")
    assert total > 0
    assert not missing, missing
