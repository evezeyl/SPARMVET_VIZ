"""A ResFinder cell may name several drugs ("drug a, drug b"). The demo files have none, so the comparison on data cannot see how such a cell is read: this test builds three such
cases (and the sulfonamide + trimethoprim cell) and compares the engine's ResFinder_with_metadata with the hand-written reading, both with the shipped table of drug categories.

The expected numbers are written out too, so that the two sides cannot agree on a wrong reading.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/equality/test_several_drugs_in_a_cell.py -q
"""
import contextlib
import io

import polars as pl
from polars.testing import assert_frame_equal

from app.tests import test_amr_multiresistance_formula as formula
from app.tests.equality import reference_1_test_data_ST22_dummy as reference
from transformer.data_assembler import DataAssembler

# each sample holds one case; its other lines bring it to the threshold of 3 categories only when every drug of the cell is read
CASES = {
    "two_categories": ["Ampicillin, Tetracycline", "Gentamicin"],
    "one_category": ["Gentamicin, Kanamycin", "Ampicillin"],
    "one_not_in_the_table": ["Ampicillin, Amikacin", "Tetracycline", "Gentamicin"],
    "sulfonamide_and_trimethoprim": ["Sulfisoxazole, Trimethoprim", "Ampicillin", "Gentamicin"],
    "no_hit": [None],
}
BETA = "Beta-lactams (Penicillins & 1st Gen Cephalosporins)"


def _lines() -> tuple[pl.DataFrame, pl.DataFrame]:
    rows = []
    for sample, cells in CASES.items():
        for i, cell in enumerate(cells):
            rows.append((sample, None if cell is None else f"g{i}", cell, None if cell is None else 95.0, None if cell is None else 85.0, False,
                         "no hit" if cell is None else "Detected"))
    resfinder = pl.DataFrame(rows, schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "identity": pl.Float64, "overlap": pl.Float64,
                                           "ResFinder_not_in_original_data": pl.Boolean, "status": pl.String}, orient="row")
    meta = pl.DataFrame({"sample_id": list(CASES), "source": "Layer", "year": [2024.0] * len(CASES), "country": "Norway"})
    return resfinder, meta


def _engine(resfinder: pl.DataFrame, meta: pl.DataFrame) -> pl.DataFrame:
    """The shipped steps of the join, with the shipped table of drug categories read by the shipped steps of that table."""
    raw = pl.read_csv(formula.REFERENCE_FILE, separator="\t", infer_schema_length=0).rename(
        {"Predicted Phenotype": "phenotype_name", "AMR Category (Class)": "amr_class", "Kind": "drug_kind"}).select("phenotype_name", "amr_class", "drug_kind")
    with contextlib.redirect_stdout(io.StringIO()):
        lookup = DataAssembler({"r": raw.lazy()}, recipe_id="t", join_id="r").assemble(formula._steps(formula.REFERENCE_FRAGMENT)).collect()
        return DataAssembler({"ResFinder": resfinder.lazy(), "metadata_schema": meta.lazy(), "AMR_phenotype_reference": lookup.lazy()},
                             recipe_id="t", join_id="t").assemble(formula._steps()).collect()


def test_a_cell_with_several_drugs_is_read_the_same_by_hand():
    resfinder, meta = _lines()
    hand = reference.resfinder_join(resfinder, meta)
    assert_frame_equal(_engine(resfinder, meta), hand, check_column_order=False)
    per_sample = {r["sample_id"]: (r["categories_per_sample"], r["predicted_mdr"]) for r in hand.to_dicts()}
    assert per_sample == {"two_categories": (3, "Yes"), "one_category": (2, "No"), "one_not_in_the_table": (3, "Yes"),
                          "sulfonamide_and_trimethoprim": (3, "Yes"), "no_hit": (0, "No")}
    first = {r["sample_id"]: r for r in reversed(hand.to_dicts())}
    assert first["two_categories"]["amr_category"] == f"{BETA}, Tetracyclines" and first["one_category"]["amr_category"] == "Aminoglycosides"
    assert first["one_not_in_the_table"]["category_note"] == "not in the reference table: Amikacin"
    assert first["sulfonamide_and_trimethoprim"]["counted_category"] == "Folate pathway inhibitors"
    assert hand.height == sum(len(cells) for cells in CASES.values()), "one line per hit, however many drugs its cell names"
