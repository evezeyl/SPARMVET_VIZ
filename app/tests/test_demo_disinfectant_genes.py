"""Disinfectant and stress-tolerance genes in the demo recipe (Eve, 2026-12-24, item 518): a gene whose drugs are biocides is not an antimicrobial resistance gene.

The drug table says which drug or compound is an antimicrobial and which a biocide (column `Kind`). A gene is marked in `wrangling/ResFinder_gene_kinds.yaml`
(joined tables `ResFinder_genes` and `QA_AMR_per_sample`). Biocide genes leave the resistance heatmap, the figure by sequence type and the number of genes per sample, and have a
heatmap of their own. A gene that is both stays with the resistance genes and is in the other heatmap too. A gene whose drugs are not in the table stays and is said to be
not in the table. A sample with only biocide genes stays in every figure.

The first tests run the shipped steps on small made-up tables where the rule decides the answer. The others compare the engine on the shipped data with a count written
here from the raw files with plain Polars.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_disinfectant_genes.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from app.modules.orchestrator import DataOrchestrator
from transformer.data_assembler import DataAssembler
from utils.table_keys import clear_data_analysis_recipe_cache

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing/recipes"
DEMO = "1_test_data_ST22_dummy"
WRANGLING = RECIPES / DEMO / "wrangling"
RAW = ROOT / "testing/data/1_test_data_ST22_dummy"
REFERENCE_FILE = ROOT / "config/references/amr_phenotypes/test_amr_categories_phenotype.tsv"

# the made-up drug table: two antimicrobials and one biocide
DRUGS = {"Ampicillin": "antimicrobial", "Tetracycline": "antimicrobial", "Chlorhexidine": "biocide"}

# {sample: [(gene, predicted phenotype, second phenotype column)]}; an empty list is a sample with one line and no gene
CASES = {
    "amr": [("blaA", "Ampicillin", "Ampicillin")],
    "disinfectant_only": [("qacX", "unknown[qacX_1]", "Chlorhexidine")],
    "both_kinds": [("twoX", "Ampicillin, Chlorhexidine", "Ampicillin, Chlorhexidine")],
    "not_in_table": [("newX", "Amikacin", "Amikacin")],
    "no_gene": [],
    "mixed": [("blaA", "Ampicillin", "Ampicillin"), ("qacX", "unknown[qacX_1]", "Chlorhexidine")],
}


def _quiet(call, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return call(*args, **kwargs)


def _steps(name):
    return yaml.safe_load((WRANGLING / name).read_text())["steps"]


def _run(tables, steps):
    assembler = DataAssembler({k: v.lazy() for k, v in tables.items()}, recipe_id="t", join_id=next(iter(tables)))
    return _quiet(assembler.assemble, steps).collect()


def _made_tables():
    rows = []
    for sample, hits in CASES.items():
        for gene, predicted, second in [(None, None, None), *hits]:       # as ResFinder (T1): the sample line of each sample first, then its hits
            value = None if gene is None else 95.0
            rows.append((sample, gene, predicted, value, value, gene and f"{gene}_acc", second, False, "sample line" if gene is None else "Detected"))
    resfinder = pl.DataFrame(rows, orient="row", schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "identity": pl.Float64,
                                                          "overlap": pl.Float64, "accession": pl.String, "cge_predicted_phenotype": pl.String,
                                                          "ResFinder_not_in_original_data": pl.Boolean, "status": pl.String})
    meta = pl.DataFrame({"sample_id": list(CASES), "source": "Layer", "year": [2024.0] * len(CASES), "country": "Norway"})
    reference = pl.DataFrame({"phenotype_name": list(DRUGS), "amr_class": [f"class of {n}" for n in DRUGS], "drug_kind": list(DRUGS.values())})
    reference = _run({"AMR_phenotype_reference": reference}, _steps("AMR_phenotype_reference_wrangling.yaml"))
    return resfinder, meta, reference


@pytest.fixture(scope="module")
def made():
    resfinder, meta, reference = _made_tables()
    genes = _run({"ResFinder": resfinder, "metadata_schema": meta, "AMR_phenotype_reference": reference}, _steps("ResFinder_gene_kinds.yaml"))
    return {"resfinder": resfinder, "meta": meta, "reference": reference, "genes": genes,
            "amr": _run({"ResFinder_genes": genes}, _steps("ResFinder_wrangling_tier2.yaml")),
            "disinfectant": _run({"ResFinder_genes": genes}, _steps("ResFinder_disinfectant_tier2.yaml"))}


def _lines(table):
    return sorted(table.select("sample_id", "gene").rows(), key=lambda r: (r[0], r[1] or ""))


def test_every_hit_keeps_one_line_and_says_the_kind_of_its_gene(made):
    assert made["genes"].height == made["resfinder"].height, "the lookup of the drugs multiplies no line and loses none"
    assert made["genes"].filter(pl.col("status") == "sample line")["gene_kind"].null_count() == len(CASES), "a sample line has no gene and no kind"
    kinds = {(r["sample_id"], r["gene"]): r["gene_kind"] for r in made["genes"].filter(pl.col("status") == "Detected").to_dicts()}
    assert kinds == {("amr", "blaA"): "antimicrobial", ("disinfectant_only", "qacX"): "biocide", ("both_kinds", "twoX"): "antimicrobial and biocide",
                     ("not_in_table", "newX"): "not in the drug table", ("mixed", "blaA"): "antimicrobial", ("mixed", "qacX"): "biocide"}
    assert made["genes"].filter(pl.col("gene") == "qacX")["predicted_phenotype"].to_list() == ["unknown[qacX_1]"] * 2, "the values of the hit are not rewritten"


def test_the_resistance_table_has_no_biocide_gene_and_loses_no_sample(made):
    table = made["amr"]
    assert _lines(table) == [("amr", "blaA"), ("both_kinds", "twoX"), ("disinfectant_only", None), ("mixed", "blaA"), ("no_gene", None), ("not_in_table", "newX")]
    only = table.filter(pl.col("sample_id") == "disinfectant_only").to_dicts()[0]
    assert [only[c] for c in ("predicted_phenotype", "identity", "overlap", "accession", "cge_predicted_phenotype", "gene_kind")] == [None] * 6
    assert only["status"] == "no reported result" and only["total_gene_count"] == 0 and only["country"] == "Norway"
    assert dict(table.select("sample_id", "total_gene_count").rows())["mixed"] == 1


def test_the_disinfectant_table_has_only_biocide_genes_and_loses_no_sample(made):
    table = made["disinfectant"]
    assert _lines(table) == [("amr", None), ("both_kinds", "twoX"), ("disinfectant_only", "qacX"), ("mixed", "qacX"), ("no_gene", None), ("not_in_table", None)]
    assert table.filter(pl.col("sample_id") == "amr")["status"].to_list() == ["no reported result"]


def test_the_figure_by_sequence_type_has_no_biocide_category_and_loses_no_sample(made):
    mlst = pl.DataFrame({"sample_id": list(CASES), "sequence_type": "1"})
    table = _run({"MLST": mlst, "ResFinder": made["resfinder"], "AMR_phenotype_reference": made["reference"]}, _steps("ResFinder_by_ST_tier1.yaml"))
    # every sample keeps its sample line (no gene); the second figure step drops it where the sample has a line with a gene
    assert sorted(table.rows(), key=lambda r: (r[0], r[2] or "")) == [
        ("amr", "1", None, None), ("amr", "1", "blaA", "class of Ampicillin"),
        ("both_kinds", "1", None, None), ("both_kinds", "1", "twoX", "class of Ampicillin"),
        ("disinfectant_only", "1", None, None),
        ("mixed", "1", None, None), ("mixed", "1", "blaA", "class of Ampicillin"),
        ("no_gene", "1", None, None),
        ("not_in_table", "1", None, None), ("not_in_table", "1", "newX", "not in the reference table")]


# -- the shipped data: the engine against a count written here ---------------------------------------------------------------

def _plain_hits():
    """The best hits of the shipped ResFinder file and the kind of each, from the raw files: [(sample, gene, kind)]."""
    reference = pl.read_csv(REFERENCE_FILE, separator="\t", infer_schema_length=0)
    kind_of = {k.strip().lower(): v for k, v in zip(reference["Predicted Phenotype"], reference["Kind"])}
    raw = pl.read_csv(RAW / "test_data_ResFinder_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    best = (raw.with_columns(pl.col("%Identity").cast(pl.Float64), pl.col("%Overlap").cast(pl.Float64))
            .filter((pl.col("%Identity") > 90) & (pl.col("%Overlap") > 80))
            .sort(["%Identity", "%Overlap"], descending=True, maintain_order=True)
            .unique(subset=["sample_id", "Gene"], keep="first", maintain_order=True))
    hits = []
    for row in best.to_dicts():
        drugs = row["Predicted Phenotype"]
        if drugs.startswith("unknown["):
            drugs = row["CGE Predicted Phenotype"]
        kinds = {kind_of.get(d.strip().lower()) for d in drugs.split(",")}
        hits.append((row["sample_id"], row["Gene"], "biocide" if kinds == {"biocide"} else "antimicrobial" if kinds == {"antimicrobial"} else f"other {kinds}"))
    return hits


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    work = tmp_path_factory.mktemp("disinfectant")
    clear_data_analysis_recipe_cache()
    orchestrator = DataOrchestrator(RECIPES)
    with contextlib.redirect_stdout(io.StringIO()):
        keys = orchestrator.compute_data_analysis_recipe_keys(DEMO)
        return {p: orchestrator.materialize_plot_table(DEMO, p, work, keys=keys).collect()
                for p in ("amr_heatmap", "disinfectant_heatmap", "qa_amr_genes_per_sample")}


def _samples():
    return set(pl.read_csv(RAW / "test_metadata_20260307_105756.tsv", separator="\t", infer_schema_length=0)["sample_id"])


@pytest.mark.parametrize("plot,kind,no_gene,found", [
    ("amr_heatmap", "antimicrobial", "no AMR gene reported", "predicted_phenotype"),
    ("disinfectant_heatmap", "biocide", "no disinfectant gene reported", "gene_finding")])
def test_each_heatmap_holds_the_genes_of_its_kind_and_every_sample(engine, plot, kind, no_gene, found):
    hits = _plain_hits()
    assert {k for _, _, k in hits} == {"antimicrobial", "biocide"}, "the demo data has no gene that is both or not in the table"
    table = engine[plot]
    samples = _samples()
    assert len(samples) == 42 and set(table["sample_id"]) == samples, "every sample has its row"
    shown = table.filter((pl.col("gene") != no_gene) & (pl.col(found) != "no reported result"))
    assert set(shown.select("sample_id", "gene").rows()) == {(s, g) for s, g, k in hits if k == kind}
    none = set(table.filter(pl.col(found) == no_gene)["sample_id"])
    assert none == samples - {s for s, _, k in hits if k == kind}
    genes = {g for _, g, k in hits if k == kind} | {no_gene}
    assert set(table["gene"]) == genes and table.height == len(samples) * (len(genes) - 1) + len(none), "one cell per sample and gene"
    assert set(table.filter(pl.col("gene") == no_gene)["sample_id"]) == none, "the grey column has a cell only where there is no such gene"


def test_the_number_of_genes_per_sample_counts_no_biocide_gene(engine):
    hits = _plain_hits()
    table = engine["qa_amr_genes_per_sample"]
    assert table.height == 42
    assert dict(table.select("sample_id", "n_amr_genes").rows()) == {s: sum(1 for h, _, k in hits if h == s and k == "antimicrobial") for s in _samples()}
    assert (table["n_amr_genes"].sum(), table.filter(pl.col("n_amr_genes") == 0).height) == (58, 18)
    subtitle = next(layer for layer in yaml.safe_load((RECIPES / DEMO / "plots/qa_amr_genes_per_sample.yaml").read_text())["layers"]
                    if layer["name"] == "plotnine_labs")["params"]["subtitle"]
    assert "18 with 0" in subtitle and "58 such genes" in subtitle, "the text of the figure says the numbers of its bars"
