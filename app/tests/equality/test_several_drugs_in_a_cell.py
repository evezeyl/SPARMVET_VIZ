"""A ResFinder cell may name several drugs, separated by a comma with or without spaces ("drug a, drug b", "drug a,drug b"). The demo files have none, so the comparison on data
cannot see how such a cell is read: this test builds such cells and reads them with the three places of the recipe that split a cell (the multidrug join, the kind of a gene, the
figure by sequence type), with the shipped table of drug categories. ";" and "/" are not split (no source says that ResFinder writes them): the whole text is named in the note.

The expected numbers are written out too, so that the two sides cannot agree on a wrong reading.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/equality/test_several_drugs_in_a_cell.py -q
"""
import contextlib
import io

import polars as pl
import yaml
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
    "no_space_after_the_comma": [" Gentamicin,Ampicillin ,,Tetracycline, "],
    "other_separators": ["Gentamicin;Ampicillin", "Tetracycline/Doxycycline"],
    "no_hit": [None],
}
BETA = "Beta-lactams (Penicillins & 1st Gen Cephalosporins)"


def _lines() -> tuple[pl.DataFrame, pl.DataFrame]:
    rows = []
    for sample, cells in CASES.items():
        for i, cell in enumerate(cells):
            rows.append((sample, None if cell is None else f"g{i}", cell, None if cell is None else 95.0, None if cell is None else 85.0, False,
                         "sample line" if cell is None else "Detected"))
    resfinder = pl.DataFrame(rows, schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "identity": pl.Float64, "overlap": pl.Float64,
                                           "ResFinder_not_in_original_data": pl.Boolean, "status": pl.String}, orient="row")
    meta = pl.DataFrame({"sample_id": list(CASES), "source": "Layer", "year": [2024.0] * len(CASES), "country": "Norway"})
    return resfinder, meta


def _run(tables: dict, fragment: str | None = None) -> pl.DataFrame:
    """The shipped steps of `fragment` (default: the multidrug join) on `tables`, with the shipped table of drug categories read by the shipped steps of that table."""
    raw = pl.read_csv(formula.REFERENCE_FILE, separator="\t", infer_schema_length=0).rename(
        {"Predicted Phenotype": "phenotype_name", "AMR Category (Class)": "amr_class", "Kind": "drug_kind"}).select("phenotype_name", "amr_class", "drug_kind")
    steps = formula._steps() if fragment is None else formula._steps(formula.FOLDER / "wrangling" / fragment)
    with contextlib.redirect_stdout(io.StringIO()):
        lookup = DataAssembler({"r": raw.lazy()}, recipe_id="t", join_id="r").assemble(formula._steps(formula.REFERENCE_FRAGMENT)).collect()
        tables = {**{name: table.lazy() for name, table in tables.items()}, "AMR_phenotype_reference": lookup.lazy()}
        return DataAssembler(tables, recipe_id="t", join_id="t").assemble(steps).collect()


def _samples(meta: pl.DataFrame) -> pl.DataFrame:
    return meta.select("sample_id", pl.lit(False).alias("MLST_not_in_original_data"))


def _engine(resfinder: pl.DataFrame, meta: pl.DataFrame) -> pl.DataFrame:
    return _run({"MLST": _samples(meta), "ResFinder": resfinder, "metadata_schema": meta})


def test_a_cell_with_several_drugs_is_read_the_same_by_hand():
    resfinder, meta = _lines()
    hand = reference.resfinder_join(_samples(meta), resfinder, meta)
    assert_frame_equal(_engine(resfinder, meta), hand, check_column_order=False)
    answers = reference.one_row_per_sample(hand)
    shipped = yaml.safe_load((formula.FOLDER / "wrangling/one_row_per_sample.yaml").read_text())["steps"]
    with contextlib.redirect_stdout(io.StringIO()):
        engine_answers = DataAssembler({"t": _engine(resfinder, meta).lazy()}, recipe_id="t", join_id="t").assemble(shipped).collect()
    assert_frame_equal(engine_answers, answers, check_column_order=False)
    per_sample = {r["sample_id"]: (r["categories_per_sample"], r["predicted_mdr"]) for r in answers.to_dicts()}
    assert per_sample == {"two_categories": (3, "Yes"), "one_category": (2, "No"), "one_not_in_the_table": (3, "Yes"),
                          "sulfonamide_and_trimethoprim": (3, "Yes"), "no_space_after_the_comma": (3, "Yes"), "other_separators": (0, "No"), "no_hit": (0, "No")}
    unread = [r["category_note"] for r in hand.to_dicts() if r["sample_id"] == "other_separators"]
    assert unread == ["not in the reference table: Gentamicin;Ampicillin", "not in the reference table: Tetracycline/Doxycycline"]
    first = {r["sample_id"]: r for r in reversed(hand.to_dicts())}
    assert first["two_categories"]["amr_category"] == f"{BETA}, Tetracyclines" and first["one_category"]["amr_category"] == "Aminoglycosides"
    assert first["one_not_in_the_table"]["category_note"] == "not in the reference table: Amikacin"
    assert {r["sample_id"]: r["counted_category"] for r in answers.to_dicts()}["sulfonamide_and_trimethoprim"] == "Folate pathway inhibitors"
    assert hand.height == sum(len(cells) for cells in CASES.values()), "one line per hit, however many drugs its cell names"


# one hit per sample: (predicted phenotype, the compounds of the second column, used for unknown[...])
CELLS = {
    "both_kinds": ("Ampicillin,Chlorhexidine", None),
    "two_drugs": ("Gentamicin ,Ampicillin", None),
    "compounds": ("unknown[x_1_A]", "Ethidium Bromide,Chlorhexidine"),
    "semicolon": ("Gentamicin;Chlorhexidine", None),
}


def _one_hit_each() -> pl.DataFrame:
    return pl.DataFrame([(sample, f"g_{sample}", predicted, compounds) for sample, (predicted, compounds) in CELLS.items()],
                        schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "cge_predicted_phenotype": pl.String}, orient="row").with_columns(status=pl.lit("Detected"))


def test_the_kind_of_a_gene_reads_every_drug_of_the_cell():
    resfinder = _one_hit_each()
    meta = pl.DataFrame({"sample_id": list(CELLS), "country": "Norway"})
    engine = _run({"ResFinder": resfinder, "metadata_schema": meta}, "ResFinder_gene_kinds.yaml")
    kinds = dict(engine.select("sample_id", "gene_kind").rows())
    assert kinds == {"both_kinds": "antimicrobial and biocide", "two_drugs": "antimicrobial", "compounds": "biocide", "semicolon": "not in the drug table"}
    assert kinds == dict(reference.gene_kinds(resfinder, meta).select("sample_id", "gene_kind").rows())


def test_the_figure_by_sequence_type_reads_every_drug_of_the_cell():
    mlst = pl.DataFrame({"sample_id": list(CELLS), "sequence_type": "1"})
    table = _run({"MLST": mlst, "ResFinder": _one_hit_each()}, "ResFinder_by_ST_tier1.yaml")
    categories = {sample: set(table.filter(pl.col("sample_id") == sample)["amr_category"].drop_nulls()) for sample in CELLS}
    assert categories == {"both_kinds": {BETA}, "two_drugs": {"Aminoglycosides", BETA}, "compounds": set(), "semicolon": {"not in the reference table"}}
