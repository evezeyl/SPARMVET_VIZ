"""The heatmap "Genes reported by ResFinder by sequence type" of the demo recipe: its shipped steps on a small made table.

The demo data holds no gene whose drugs belong to two categories, so that case (items 383, 384, 432) is made here.
"""
from pathlib import Path

import polars as pl
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler

FOLDER = Path(__file__).resolve().parents[2] / "testing/recipes/1_test_data_ST22_dummy/wrangling"


def _steps(tier):
    return yaml.safe_load((FOLDER / f"ResFinder_by_ST_tier{tier}.yaml").read_text(encoding="utf-8"))["steps"]


def _tables():
    mlst = pl.DataFrame({"sample_id": ["a", "b", "c"], "sequence_type": ["10", "10", "22"]}).lazy()
    # The shape of ResFinder (T1): one sample line (no gene) for every sample, then the hits.
    resfinder = pl.DataFrame({
        "sample_id": ["a", "a", "a", "b", "b", "c"],
        "gene": [None, "two", "disinfectant", None, "one", None],
        "status": ["sample line", "Detected", "Detected", "sample line", "Detected", "sample line"],
        "predicted_phenotype": [None, "unknown[two_1]", "unknown[disinfectant_1]", None, "ampicillin", None],
        # two drugs of two categories; a biocide; and two drugs of one category (one line, not two)
        "cge_predicted_phenotype": [None, "Ampicillin, Chloramphenicol", "Chlorhexidine", None, "Ampicillin, Amoxicillin", None],
    }).lazy()
    reference = pl.DataFrame({
        "phenotype_key": ["ampicillin", "chloramphenicol", "chlorhexidine"],
        "amr_class": ["Beta-lactams (Penicillins)", "Phenicols / Others", "Biocides (QAC)"],
        "drug_kind": ["antimicrobial", "antimicrobial", "biocide"],
    }).lazy()
    return {"MLST": mlst, "ResFinder": resfinder, "AMR_phenotype_reference": reference}


def _figure_table():
    assembled = DataAssembler(_tables(), recipe_id="made", join_id="ResFinder_by_ST").assemble(_steps(1))
    counted = DataWrangler().run(assembled, _steps(2))
    return DataWrangler().run(counted, _steps(3)).collect()


def test_a_gene_of_two_categories_is_in_both_panels():
    table = _figure_table()
    panels = {r["category_heading"] for r in table.filter(pl.col("gene") == "two", pl.col("samples_with_gene") > 0).to_dicts()}
    assert panels == {"Beta-lactams", "Phenicols /\nOthers"}


def test_a_biocide_gene_is_not_in_the_figure():
    table = _figure_table()
    assert "disinfectant" not in table["gene"].to_list() and "Biocides" not in table["category_heading"].cast(pl.String).to_list()


def test_every_sample_is_counted_and_an_empty_cell_stays():
    table = _figure_table()
    rows = {(r["sequence_type"], r["category_heading"], r["gene"]): r for r in table.to_dicts()}
    assert rows[("10", "Beta-lactams", "one")]["samples_with_gene"] == 1
    assert rows[("10", "Beta-lactams", "one")]["share_of_samples_pct"] == 50.0
    assert rows[("22", "No AMR gene reported", "No AMR gene reported")]["samples_with_gene"] == 1
    empty = rows[("22", "Beta-lactams", "one")]
    assert empty["samples_with_gene"] is None and empty["tile_count_label"] == ""
    assert table.height == 2 * 4, "two sequence types times four cells (gene in panel)"
