"""The one big move, on the shipped recipes (D-0586, D-0610, D-0613): a joined table starts from a data table and the metadata comes in by a left join.

What is checked, on every shipped recipe of `testing/recipes/` and on the tables the move rewrote:
- no joined table has the metadata (`metadata_schema`) as its first ingredient, and no join step with the metadata is an inner join (a look-up list may be);
- the two QA tables made from the metadata alone are data schemas on the metadata file (same file, own name, own marker), not joins of one ingredient;
- VirulenceFinder is a data schema with a `completion` block (not an additional dataset) in the two recipes that read it;
- the tables built from the rewritten joins hold the same entities as before and the same rows (the demo: ST22_Anchor 230 rows and 42 entities; the QA tables
  113, 1834, 42 rows);
- MLST and VirulenceFinder keep their own marker column through their first step (the select names it);
- every shipped recipe passes the recipe check and the data check, and the load gate keeps every one of them (nothing rejected).

The recipe check refuses these forms since 2026-11-25 (J16, D-0633; `app/tests/test_metadata_join_rule.py`, `libs/utils/tests/test_recipe_check_metadata_join.py`). The function of this file
stays: it counts the joined tables by their form for the data-first measurements. A test that cannot fail proves nothing, so the last tests turn a recipe back to the old form and see the function find it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipes_data_first.py -q

# @deps
# consumes: testing/recipes/*.yaml, app/modules/orchestrator.py, app/src/bootloader.py
# doc: .claude/rules/rules_data_analysis_recipe_structure.md
# @end_deps
"""
import copy
import os
from pathlib import Path

import polars as pl
from app.tests.example_data_templates import has_example_data
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.shared.gate import validate_data_analysis_recipe
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_every_recipe_follows_the_spec import GALLERY_RECIPES, RECIPE_FILES
from app.tests.test_id_completion_in_the_app import DEMO, NOT_IN_ORIGINAL, PIPELINES, ROOT, quiet
from utils.recipe_loader import load_recipe

METADATA = "metadata_schema"
DEMO_FILE = ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml"
SHIPPED = sorted(p for p in PIPELINES.glob("*.yaml") if not p.name.endswith(".data.yaml"))      # an example-data file (`<id>.data.yaml`, D-1022) is not a recipe


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def raw_of(path: Path) -> dict:
    return load_data_analysis_recipe(path).raw


def starts_from_metadata(raw: dict) -> list:
    """The joined tables whose first ingredient is the metadata table."""
    return [j for j, spec in (raw.get("joins") or {}).items() if (spec.get("from") or [None])[0] == METADATA]


def inner_joins_with_the_metadata(raw: dict) -> list:
    """(joined table, tier) of every join step that brings the metadata in with `how: inner`."""
    found = []
    for j, spec in (raw.get("joins") or {}).items():
        # tier 1 holds the join steps; a named place (tier 2) is read too, so an inner join written there is found as well
        lists = [("tier1", (spec.get("tier1") or {}).get("steps") or [])]
        lists += [("tier2", (place or {}).get("steps") or []) for place in (spec.get("tier2") or {}).values()]
        for tier, steps in lists:
            for step in steps:
                if step.get("action") == "polars_join" and step.get("right_ingredient") == METADATA and step.get("how") == "inner":
                    found.append((j, tier))
    return found


# -- the rule on every shipped recipe -------------------------------------------------------------------

def test_the_list_of_shipped_recipes_is_not_empty():
    assert len(SHIPPED) >= 4, "the discovery would test nothing (4 recipes of testing/recipes after the four old templates were removed, D-0876)"


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.stem)
def test_no_shipped_joined_table_starts_from_the_metadata(path):
    assert starts_from_metadata(raw_of(path)) == []


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.stem)
def test_no_shipped_join_brings_the_metadata_in_with_an_inner_join(path):
    assert inner_joins_with_the_metadata(raw_of(path)) == []


def test_the_demo_tables_mark_the_listed_genes_and_do_not_drop_a_sample():
    """AR1 and ST22_Anchor mark the listed APEC/STEC genes with a left join, so that a sample with none of them stays (items 354 and 381,
    `test_virulence_genes_shape.py`). An inner join with a look-up list is not refused by the recipe check: only the metadata is (J16)."""
    for table in ("AR1_MLST_Serotype_Virulence", "ST22_Anchor"):
        steps = raw_of(PIPELINES / f"{DEMO}.yaml")["joins"][table]["tier1"]["steps"]
        assert [s["how"] for s in steps if s.get("right_ingredient") == "APEC_STEC_virulence_genes"] == ["left"]


# -- the check can fail ---------------------------------------------------------------------------------

def test_the_check_finds_a_joined_table_that_starts_from_the_metadata_again():
    raw = copy.deepcopy(raw_of(PIPELINES / f"{DEMO}.yaml"))
    tables = raw["joins"]["ST22_Anchor"]["from"]
    tables.sort(key=lambda name: name != METADATA)
    assert starts_from_metadata(raw) == ["ST22_Anchor"]


def test_the_check_finds_an_inner_join_with_the_metadata_again():
    raw = copy.deepcopy(raw_of(PIPELINES / f"{DEMO}.yaml"))
    for step in raw["joins"]["ResFinder_with_metadata"]["tier1"]["steps"]:
        if step.get("right_ingredient") == METADATA:
            step["how"] = "inner"
    assert inner_joins_with_the_metadata(raw) == [("ResFinder_with_metadata", "tier1")]


# -- the two QA tables, VirulenceFinder, the completion of 2_test and figshare --------------------------

def test_the_two_qa_tables_made_from_the_metadata_are_data_schemas_on_its_file():
    raw = raw_of(PIPELINES / f"{DEMO}.yaml")
    # W5 (D-0967): the files are named in the example-data file of the template; the two QA tables list the metadata's file
    from utils.example_data import example_data_file_of, read_example_data
    listed = {t: e.from_project for t, e in read_example_data(example_data_file_of(PIPELINES / f"{DEMO}.yaml"), DEMO, None).entries.items()}
    meta_path = listed[METADATA]
    for name in ("QA_year_types", "QA_aggregated_no_key"):
        assert name not in raw["joins"]
        schema = raw["data_schemas"][name]
        assert listed[name] == meta_path
        assert schema["completion"]["marker"] == f"{name}_not_in_original_data"
    targets = {p["from"] for g in raw["analysis_groups"].values() for p in g["plots"].values()}
    # the plot of QA_aggregated_no_key reads its named T2 `country_year_counts` (a plot reads a place, D-1425)
    assert {"QA_year_types", "country_year_counts"} <= targets
    assert raw["data_schemas"]["QA_aggregated_no_key"]["tier2"]["country_year_counts"]["from"] == "QA_aggregated_no_key"


def test_the_two_qa_tables_are_what_they_were_with_the_new_marker(tmp_path):
    orchestrator = DataOrchestrator(PIPELINES)
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, DEMO)
    work = tmp_path
    year = quiet(orchestrator.materialize_tier1, DEMO, "QA_year_types", work / "t_year.parquet", keys=keys).collect()
    assert year.height == 42 and year["sample_id"].n_unique() == 42 and year["QA_year_types_not_in_original_data"].sum() == 0
    assert year["year_label"].str.contains(r"\.0").sum() == 0
    agg1 = quiet(orchestrator.materialize_tier1, DEMO, "QA_aggregated_no_key", work / "t_agg.parquet", keys=keys).collect()
    agg2 = quiet(orchestrator.materialize_tier2, DEMO, "country_year_counts", work / "t_agg.parquet", keys=keys).collect()
    assert agg1.height == 42 and "sample_id" in agg1.columns
    assert agg2.height == 9 and "sample_id" not in agg2.columns and agg2["n_samples"].sum() == 42


def test_virulencefinder_is_a_data_schema_with_a_completion_block():
    raw = raw_of(PIPELINES / f"{DEMO}.yaml")
    assert "VirulenceFinder" in raw["data_schemas"] and "VirulenceFinder" not in (raw.get("additional_datasets_schemas") or {})
    assert raw["data_schemas"]["VirulenceFinder"]["completion"]["marker"] == "VirulenceFinder_not_in_original_data"
    assert "APEC_STEC_virulence_genes" in raw["additional_datasets_schemas"], "the look-up list stays a look-up"


@pytest.mark.parametrize("recipe,tables", [(DEMO, ["metadata_schema", "Summary", "Summary_quality", "Quality_metrics", "FastP", "Quast", "Bracken", "ResFinder", "PlasmidFinder", "MLST",
                                                   "VirulenceFinder", "QA_year_types", "QA_aggregated_no_key"]),
                                           ("figshare_integration", ["metadata_schema", "fg_phenotypes", "fg_genotypes"])])
def test_the_entity_id_is_declared_and_each_table_has_its_marker(recipe, tables):
    orchestrator = DataOrchestrator(PIPELINES)
    raw = raw_of(PIPELINES / f"{recipe}.yaml")
    report = quiet(orchestrator.id_report, recipe, raw)
    assert sorted(t.table for t in report.tables) == sorted(tables) and report.check3_ok
    for t in tables:
        schema = raw[t] if t == METADATA else raw["data_schemas"][t]
        assert schema["completion"]["marker"] == f"{t}_not_in_original_data"
        assert schema["input_fields"]["sample_id"]["is_entity_id"] is True


# -- the rewritten joined tables: the same entities and the same rows ----------------------------------

def built(work, recipe, collection, tier=1, place=None):
    """Tier 1 of `collection`; with `tier=2` the named T2 `place` of it (D-1452), or tier 1 again when no place is named (a tier with no steps equals the one before)."""
    orchestrator = DataOrchestrator(PIPELINES)
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, recipe)
    path = work / f"t_{recipe}_{collection}.parquet"
    t1 = quiet(orchestrator.materialize_tier1, recipe, collection, path, keys=keys).collect()
    if tier == 1 or place is None:
        return t1
    return quiet(orchestrator.materialize_tier2, recipe, place, path, keys=keys).collect()


# the named T2 each table's second level is read from; ResFinder_with_metadata and PlasmidFinder_with_metadata have named places that aggregate for a plot (42 and 34 rows):
# their second level for this test is tier 1 itself, as it was (no steps of their own), so no place is named
@pytest.mark.parametrize("collection,place,t1_rows,t2_rows", [("ST22_Anchor", "hits_by_virulence_count", 230, 230), ("QA_AMR_per_sample", "amr_genes_per_sample", 113, 42),
                                                                ("QA_fanout_exhibit", "joined_rows_per_sample", 1834, 42), ("QA_population_zscore", "n50_with_zscore", 42, 42),
                                                                ("ResFinder_with_metadata", None, 113, 113), ("PlasmidFinder_with_metadata", None, 164, 164)])
def test_the_rewritten_demo_tables_keep_their_rows_and_all_42_entities(collection, place, t1_rows, t2_rows, tmp_path):
    t1, t2 = built(tmp_path, DEMO, collection, 1), built(tmp_path, DEMO, collection, 2, place)
    assert (t1.height, t2.height) == (t1_rows, t2_rows)
    # D-0757, item 628: the ResFinder table keeps only the best hits (identity above 90, overlap above 80) and one sample line for every sample, so the tables that
    # start from ResFinder hold all 42 entities: 71 hits and 42 sample lines (PlasmidFinder: 122 hits and 42 sample lines).
    assert t1["sample_id"].n_unique() == 42 and t2["sample_id"].n_unique() == 42
    assert t1["sample_id"].null_count() == 0


def test_no_entity_of_the_demo_reads_detected_without_a_resfinder_line(tmp_path):
    """Read in the joined table `ResFinder_genes` (ST22_Anchor takes no ResFinder, D-1752)."""
    genes = built(tmp_path, DEMO, "ResFinder_genes")
    assert set(genes.filter(pl.col("sample_id").is_in(NOT_IN_ORIGINAL))["status"].to_list()) == {"sample line"}
    # Item 628: every sample keeps one sample line; 12 samples whose ResFinder hits all fail the thresholds have no other line, so they never read Detected.
    others = genes.filter(~pl.col("sample_id").is_in(NOT_IN_ORIGINAL))
    assert set(others["status"].to_list()) == {"Detected", "sample line"}
    lines = others.filter(pl.col("status") == "sample line")
    assert lines["sample_id"].n_unique() == 38 and lines.height == 38 and lines["gene"].null_count() == 38
    detected = set(others.filter(pl.col("status") == "Detected")["sample_id"].to_list())
    assert len(set(lines["sample_id"].to_list()) - detected) == 12


# -- the marker kept by the first step of MLST and VirulenceFinder ---------------------------------------

def test_resfinder_and_plasmidfinder_keep_their_own_marker_and_the_added_lines_are_sample_lines(tmp_path):
    """The samples a file does not know are added by the app (4 for ResFinder, 1 for PlasmidFinder); the marker stays through the first step and the added line is the sample line, never a hit (D-0788, item 628)."""
    for collection, marker, added_lines in (("ResFinder", "ResFinder_not_in_original_data", 4), ("PlasmidFinder", "PlasmidFinder_not_in_original_data", 1)):
        table = built(tmp_path, DEMO, collection)
        assert marker in table.columns
        added = table.filter(pl.col(marker))
        assert added.height == added_lines and added["status"].to_list() == ["sample line"] * added_lines, collection
        assert table.filter(~pl.col(marker)).height == table.height - added_lines


def test_virulencefinder_keeps_its_own_marker_and_one_sample_is_added_in_the_shipped_data(tmp_path):
    table = built(tmp_path, DEMO, "VirulenceFinder")
    assert "VirulenceFinder_not_in_original_data" in table.columns
    added = table.filter(pl.col("VirulenceFinder_not_in_original_data"))
    assert added["sample_id"].to_list() == ["74956817"] and added["VF_gene"].to_list() == [None], "the one sample that is in no line of the file"


# -- every shipped recipe passes the checks and the load gate ----------------------------------------------

@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: p.stem)
def test_every_shipped_recipe_passes_the_recipe_check(path):
    problems = validate_data_analysis_recipe(path, name_check=None)
    assert problems == [], "\n".join(str(p) for p in problems)


@pytest.mark.parametrize("path", [p for p in SHIPPED if has_example_data(p)], ids=lambda p: p.stem)      # no example data, no data to check (D-1022)
def test_every_shipped_pipeline_recipe_passes_the_data_check(path):
    check = quiet(check_data_analysis_recipe_data, path)
    assert check.problems == [] and check.ids_error is None


def test_the_load_gate_keeps_every_shipped_pipeline_recipe():
    from app.src.bootloader import Bootloader
    saved = {k: os.environ.pop(k, None) for k in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_DATA_ANALYSIS_RECIPE")}
    try:
        gate = quiet(Bootloader)
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v
    assert gate.rejected_data_analysis_recipes == {}
    assert {p.stem for p in SHIPPED} <= set(gate.available_data_analysis_recipes)


# -- no look-up table declares the entity id (also in the Gallery and the other recipe folders) --------------


def _look_up_tables_with_an_id(raw: dict) -> list[str]:
    """The tables of `additional_datasets_schemas` that declare `is_entity_id`: a look-up list is not a table of entities, it takes no part in the completion of the ids."""
    return [name for name, table in (raw.get("additional_datasets_schemas") or {}).items()
            if any((field or {}).get("is_entity_id") for field in (table.get("input_fields") or {}).values())]


@pytest.mark.parametrize("path", [*RECIPE_FILES, *GALLERY_RECIPES], ids=lambda p: f"{p.parent.name}/{p.stem}")
def test_no_shipped_look_up_table_declares_the_entity_id(path):
    raw, problems = load_recipe(path)
    assert raw is not None and not problems, problems
    assert _look_up_tables_with_an_id(raw) == []


def test_the_check_finds_a_look_up_table_that_declares_the_entity_id():
    raw, _ = load_recipe(DEMO_FILE)
    raw = copy.deepcopy(raw)
    name, table = next(iter(raw["additional_datasets_schemas"].items()))
    next(iter(table["input_fields"].values()))["is_entity_id"] = True
    assert _look_up_tables_with_an_id(raw) == [name]
