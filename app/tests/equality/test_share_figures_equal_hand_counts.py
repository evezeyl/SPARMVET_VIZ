"""The two share figures by sequence type (virulence genes; ResFinder genes) equal counts made BY HAND from the raw data files (EQUALITY-CHECK-1).

The hand side reads the files of the demo with the standard library only: nothing from `libs/` or `app/`, no Polars. It is written from the meaning of the recipe:
the sequence type of a sample is the typing file's (an empty or unknown one is "Non Determined"); n = all the samples of the metadata with that type; a sample counts once
per gene, however many rows it has; share = count * 100 / n, one decimal (half away from zero); a gene not found in a type is an empty cell. ResFinder: a hit needs identity
above 90 and overlap above 80; the best hit per sample and gene is the one with the highest identity, then overlap, then the lowest accession; its drugs are the predicted
phenotype, or for unknown[...] the second phenotype column; a biocide drug gives nothing; the category is the drug table's; a sample left with nothing is counted under
"No AMR gene reported". Clean data only: the figures are not part of the dirty scenarios.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/equality/test_share_figures_equal_hand_counts.py -q
"""
import csv
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from app.tests.equality.engine_black_box import run_engine

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "testing/data/1_test_data_ST22_dummy"
DRUG_TABLE = ROOT / "config/references/amr_phenotypes/test_amr_categories_phenotype.tsv"
RECIPE = "1_test_data_ST22_dummy"
NO_GENE_VIRULENCE = "None of the 11 preselected genes reported"
NO_GENE_RESISTANCE, NO_CATEGORY = "No AMR gene reported", "No AMR gene reported"
UNKNOWN = "Non Determined"
PLACES = {"gene_share_by_st": ("Virulence_by_ST", 2), "gene_share_grid": ("Virulence_by_ST", 3),
          "resistance_share_by_st": ("ResFinder_by_ST", 2), "resistance_share_grid": ("ResFinder_by_ST", 3)}


def rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def share(k: int, n: int) -> float:
    return math.floor(k * 1000 / n + 0.5) / 10


def sequence_types() -> dict:
    """sample -> sequence type, for every sample of the metadata."""
    typed = {r["sample_id"]: r["Sequence Type"].strip() for r in rows(DATA / "test_data_MLST_results_20260307_105756.tsv")}
    empty = {"", "-", "NA", "N/A", "None", "null", "NaN", "unknown"}
    out = {}
    for r in rows(DATA / "test_metadata_20260307_105756.tsv"):
        value = typed.get(r["sample_id"], "")
        out[r["sample_id"]] = UNKNOWN if value in empty else value
    return out


def virulence_genes() -> dict:
    """sample -> the listed genes found in it; a sample with none has the one value that says so."""
    listed = {r["Gene_name"] for r in rows(DATA / "Virulence_genes_APEC/Virulence_genes_APEC.tsv") if r["Gene_name"]}
    found = defaultdict(set)
    for r in rows(DATA / "test_data_VIGAS_VirulenceFinder_20260307_105756.tsv"):
        for part in r["virulence_finder_virulencegenes_proteinname"].split(","):
            gene = part.strip().strip('"').split(":")[0].strip()
            if gene in listed:
                found[r["sample_id"]].add(gene)
    return {sample: found[sample] or {NO_GENE_VIRULENCE} for sample in sequence_types()}


def best_hits() -> list[dict]:
    hits = []
    for number, r in enumerate(rows(DATA / "test_data_ResFinder_20260307_105756.tsv")):
        identity, overlap = float(r["%Identity"]), float(r["%Overlap"])
        if identity > 90 and overlap > 80:
            accession = r["Accession"].strip()
            accession = "" if accession == "-" else accession
            hits.append(((-identity, -overlap, accession == "", accession, number), r))
    best = {}
    for _key, r in sorted(hits, key=lambda h: h[0]):
        best.setdefault((r["sample_id"], r["Gene"]), r)
    return list(best.values())


def resistance_genes() -> dict:
    """sample -> the (category heading, gene) pairs of its antimicrobial resistance genes; a sample with none has the one pair that says so."""
    table = {r["Predicted Phenotype"].strip().lower(): r for r in rows(DRUG_TABLE)}
    found = defaultdict(set)
    for r in best_hits():
        predicted = r["Predicted Phenotype"]
        drugs = r["CGE Predicted Phenotype"] if predicted.startswith("unknown[") else predicted
        for drug in drugs.split(", "):
            known = table.get(drug.strip().lower())
            if known is not None and known["Kind"] == "biocide":
                continue
            category = known["AMR Category (Class)"] if known is not None else "not in the reference table"
            found[r["sample_id"]].add((heading(category), r["Gene"]))
    return {sample: found[sample] or {(heading(NO_CATEGORY), NO_GENE_RESISTANCE)} for sample in sequence_types()}


def heading(category: str) -> str:
    """The heading of a panel: the category without its text in brackets, on two lines at a slash."""
    return re.sub(r" \([^)]*\)", "", category).replace(" / ", " /\n")


def counted(genes_of: dict) -> tuple[dict, dict]:
    """(sequence type -> n, (sequence type, gene) -> the number of samples of the type that have it)."""
    types = sequence_types()
    n = Counter(types.values())
    pairs = Counter((types[sample], gene) for sample, genes in genes_of.items() for gene in genes)
    return dict(n), dict(pairs)


def label(st: str, n: int) -> str:
    return f"{st} (n={n})"


@pytest.fixture(scope="module")
def engine():
    result = run_engine(ROOT / "testing/recipes", RECIPE, ["Virulence_by_ST", "ResFinder_by_ST"], {}, places=PLACES)
    for name, frame in result.places.items():
        assert not isinstance(frame, BaseException), f"{name}: {frame}"
    return result.places


def test_the_virulence_counts_by_sequence_type_equal_the_hand_count(engine):
    n, pairs = counted(virulence_genes())
    got = [(r["sequence_type"], r["Selected_Virulence_Genes"], r["samples_with_gene"], r["samples_in_sequence_type"], r["share_of_samples_pct"])
           for r in engine["gene_share_by_st"].to_dicts()]
    assert sorted(got) == sorted((st, gene, k, n[st], share(k, n[st])) for (st, gene), k in pairs.items())


def test_the_virulence_grid_has_every_type_with_every_column_and_equals_the_hand_count(engine):
    n, pairs = counted(virulence_genes())
    genes = {gene for _st, gene in pairs}
    want = {(label(st, n[st]), gene): (pairs.get((st, gene)), None if (st, gene) not in pairs else share(pairs[st, gene], n[st])) for st in n for gene in genes}
    table = engine["gene_share_grid"].to_dicts()
    got = {(str(r["sequence_type_label"]), r["Selected_Virulence_Genes"]): (r["samples_with_gene"], r["share_of_samples_pct"]) for r in table}
    assert len(table) == len(want) and got == want
    assert all(r["tile_count_label"] == ("" if r["samples_with_gene"] is None else str(r["samples_with_gene"])) for r in table)


def test_the_resistance_counts_by_sequence_type_equal_the_hand_count(engine):
    n, pairs = counted(resistance_genes())
    got = [(r["sequence_type"], (r["category_heading"], r["gene"]), r["samples_with_gene"], r["samples_in_sequence_type"], r["share_of_samples_pct"])
           for r in engine["resistance_share_by_st"].to_dicts()]
    assert sorted(got) == sorted((st, pair, k, n[st], share(k, n[st])) for (st, pair), k in pairs.items())


def test_the_resistance_grid_has_every_type_with_every_gene_of_each_panel_and_equals_the_hand_count(engine):
    n, pairs = counted(resistance_genes())
    columns = {pair for _st, pair in pairs}
    want = {(label(st, n[st]), pair): (pairs.get((st, pair)), None if (st, pair) not in pairs else share(pairs[st, pair], n[st])) for st in n for pair in columns}
    table = engine["resistance_share_grid"].to_dicts()
    got = {(str(r["sequence_type_label"]), (str(r["category_heading"]), r["gene"])): (r["samples_with_gene"], r["share_of_samples_pct"]) for r in table}
    assert len(table) == len(want) and got == want
    assert all(r["tile_count_label"] == ("" if r["samples_with_gene"] is None else str(r["samples_with_gene"])) for r in table)


def test_the_hand_count_meets_the_cases_it_is_for():
    """A count of nothing would compare equal to nothing: the demo has a type with no determined value, a sample with no listed virulence gene, one with no resistance gene."""
    types = sequence_types()
    assert len(types) == 42 and UNKNOWN in types.values()
    assert any(genes == {NO_GENE_VIRULENCE} for genes in virulence_genes().values())
    assert any(pair[1] == NO_GENE_RESISTANCE for genes in resistance_genes().values() for pair in genes)
    assert any(len(genes) > 1 for genes in resistance_genes().values())
