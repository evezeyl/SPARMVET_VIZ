"""The best hit per sample and gene of the demo recipe on made-up rows: a hit whose identity or overlap is NaN, and hits that are equal.

Rules: a NaN is never the best hit (D-0113, D-0757); every sample has one sample line beside its hit lines, so a sample whose hits all fail keeps it
and stays in the table (D-0776; item 628); with equal identity and
overlap (D-0111 for ResFinder, the same rule for PlasmidFinder, Eve's answer 421): the lowest accession in text order, then the first row of the file (D-0111). The rows are written as a tab-separated file and read by the
ingestion with the table's own schema, then the shipped tier 1 steps run.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_hit_tables_nan_and_ties.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401  (loads the registry)
from ingestion.ingestor import ingest
from transformer.data_assembler import DataAssembler
from utils.config_loader import ConfigManager

ROOT = Path(__file__).resolve().parents[2]
RECIPE = ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml"
TOOLS = {"ResFinder": ("Gene", "gene"), "PlasmidFinder": ("Plasmid", "plasmid_name")}


@pytest.fixture(scope="module")
def schemas():
    with contextlib.redirect_stdout(io.StringIO()):
        return ConfigManager(str(RECIPE)).raw_config["data_schemas"]


def _run(schemas, tmp_path, tool, hits):
    """The table of tier 1 of `tool` for the made-up `hits`, each (sample, name, identity text, overlap text, accession)."""
    header = ["sample_id", TOOLS[tool][0], "%Identity", "%Overlap", "Accession"] + (["Predicted Phenotype", "CGE Predicted Phenotype"] if tool == "ResFinder" else [])
    lines = ["\t".join(header)]
    for i, hit in enumerate(hits):
        lines.append("\t".join(list(hit) + ([f"row{i}", ""] if tool == "ResFinder" else [])))
    path = tmp_path / f"{tool}.tsv"
    path.write_text("\n".join(lines) + "\n")
    schema = schemas[tool]
    with contextlib.redirect_stdout(io.StringIO()):
        frame = ingest(path, tool, schema).with_columns(pl.lit(False).alias(f"{tool}_not_in_original_data"))
        return DataAssembler({tool: frame}, recipe_id="t", join_id=tool).assemble(schema["tier1"]["steps"]).collect()


SAMPLE_LINE = (None, "sample line", None, None, None)


def _rows(table, sample, name_column):
    """The lines of one sample, the sample line last (it has no name)."""
    rows = table.filter(pl.col("sample_id") == sample).sort(name_column, nulls_last=True)
    return rows.select(name_column, "status", "identity", "overlap", "accession").rows()


def _hit_lines(table):
    """The table without the sample lines; each sample has exactly one of them."""
    lines = table.filter(pl.col("status") == "sample line")
    assert sorted(lines["sample_id"]) == sorted(table["sample_id"].unique())
    return table.filter(pl.col("status") != "sample line")


def test_the_ingestion_reads_the_text_nan_as_a_number_that_is_not_a_number(schemas, tmp_path):
    """The case is real: without a step of the recipe the word NaN arrives as a float NaN, not as an empty cell."""
    path = tmp_path / "r.tsv"
    path.write_text("sample_id\tGene\t%Identity\t%Overlap\tAccession\tPredicted Phenotype\tCGE Predicted Phenotype\ns\tg\tNaN\t99\tA1\tx\ty\n")
    with contextlib.redirect_stdout(io.StringIO()):
        frame = ingest(path, "ResFinder", schemas["ResFinder"]).collect()
    assert frame["identity"].is_nan().to_list() == [True]


@pytest.mark.parametrize("tool", list(TOOLS))
@pytest.mark.parametrize("bad", [("NaN", "99"), ("99", "NaN"), ("NaN", "NaN")])
def test_a_nan_hit_is_never_the_best_hit(schemas, tmp_path, tool, bad):
    table = _run(schemas, tmp_path, tool, [("s", "g", bad[0], bad[1], "A1"), ("s", "g", "95", "90", "B1")])
    assert _rows(table, "s", TOOLS[tool][1]) == [("g", "Detected", 95.0, 90.0, "B1"), SAMPLE_LINE]


@pytest.mark.parametrize("tool", list(TOOLS))
def test_a_sample_whose_only_hits_are_nan_keeps_its_sample_line_only(schemas, tmp_path, tool):
    table = _run(schemas, tmp_path, tool, [("s", "g", "NaN", "99", "A1"), ("s", "h", "99", "NaN", "A2"), ("other", "g", "99", "99", "C1")])
    assert _rows(table, "s", TOOLS[tool][1]) == [SAMPLE_LINE]
    assert _rows(table, "other", TOOLS[tool][1]) == [("g", "Detected", 99.0, 99.0, "C1"), SAMPLE_LINE]


@pytest.mark.parametrize("tool", list(TOOLS))
def test_a_nan_hit_beside_a_passing_hit_of_another_gene_adds_no_line(schemas, tmp_path, tool):
    table = _run(schemas, tmp_path, tool, [("s", "g", "NaN", "99", "A1"), ("s", "h", "99", "99", "A2")])
    assert _rows(table, "s", TOOLS[tool][1]) == [("h", "Detected", 99.0, 99.0, "A2"), SAMPLE_LINE]


# -- the tie rule (D-0111; PlasmidFinder too, answer 421) ------------------------------------------------------------------

@pytest.mark.parametrize("tool", list(TOOLS))
def test_equal_identity_and_overlap_keep_the_lowest_accession_in_text_order(schemas, tmp_path, tool):
    """Text order: AB10 comes before AB9. The lowest one is the last row of the file, so file order cannot give the answer."""
    table = _run(schemas, tmp_path, tool, [("s", "g", "95", "90", "AB9"), ("s", "g", "95", "90", "AB10")])
    assert _hit_lines(table)["accession"].to_list() == ["AB10"]


def test_equal_accession_keeps_the_first_row_of_the_file(schemas, tmp_path):
    table = _run(schemas, tmp_path, "ResFinder", [("s", "g", "95", "90", "A1"), ("s", "g", "95", "90", "A1")])
    assert _hit_lines(table)["predicted_phenotype"].to_list() == ["row0"]


@pytest.mark.parametrize("tool", list(TOOLS))
def test_identity_and_overlap_come_before_the_accession(schemas, tmp_path, tool):
    table = _run(schemas, tmp_path, tool, [("s", "g", "95", "90", "A1"), ("s", "g", "96", "90", "Z1"),
                                           ("t", "g", "95", "90", "A1"), ("t", "g", "95", "91", "Z1")])
    assert dict(_hit_lines(table).select("sample_id", "accession").rows()) == {"s": "Z1", "t": "Z1"}


@pytest.mark.parametrize("tool", list(TOOLS))
@pytest.mark.parametrize("missing", ["", "   ", "-", " - "])
def test_a_missing_accession_does_not_win_a_tie(schemas, tmp_path, tool, missing):
    """Empty, only spaces and "-" all count as no accession."""
    table = _run(schemas, tmp_path, tool, [("s", "g", "95", "90", missing), ("s", "g", "95", "90", "Z1")])
    assert _hit_lines(table)["accession"].to_list() == ["Z1"]


def test_the_accession_is_declared_as_text(schemas):
    assert schemas["ResFinder"]["input_fields"]["accession"] == {"original_name": "Accession", "type": "String", "ui_label": "NCBI Accession"}
