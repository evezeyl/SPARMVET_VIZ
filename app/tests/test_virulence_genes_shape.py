"""VIRULENCE-GENES-SHAPE (Eve, 2026-12-01; GitHub issue #67): the virulence count of the demo recipe counts GENES, not table rows.

The VirulenceFinder results of the demo carry no identity and no coverage (overlap) column, so the best-hit rule of the AMR results (D-0757) cannot be applied to them. Her rule for
that case: one row per sample id, with one column that holds the unique virulence genes detected for that id joined into one string; the count counts genes. Built as the tier 3 of
the plot `virulence_bar` (the table `ST22_Anchor` has one row per sample, virulence gene and AMR gene hit, so counting its rows made a sample with more AMR hits look more virulent), and
`virulence_count` of `ST22_Anchor` counts the different genes of the sample.

What is checked: the data file has no identity or coverage column (the reason for the rule); the table of `virulence_bar` has one row per sample; its count and its text equal an
independent reading of the data file (strip, split, whitelist); the sample with the most table rows is not the sample with the most genes; `virulence_count` of the anchor is the same
number on every row of a sample; and, on a copy of the recipe with edited data, the edges: a gene written twice for one sample counts once, a sample with no gene of the list (only unlisted genes, no line in the
file, an empty text, an empty gene name) stays with an empty gene name and counts 0, the genes are in alphabetical order.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_virulence_genes_shape.py -q
"""
import contextlib
import io
import shutil
from pathlib import Path

import polars as pl
import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from app.tests.listed_data import copy_template, relist

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing" / "recipes"
RID = "1_test_data_ST22_dummy"
VF_FILE = ROOT / "testing" / "data" / "1_test_data_ST22_dummy" / "test_data_VIGAS_VirulenceFinder_20260307_105756.tsv"
WHITELIST = ROOT / "testing" / "data" / "1_test_data_ST22_dummy" / "Virulence_genes_APEC" / "Virulence_genes_APEC.tsv"
RAW = "virulence_finder_virulencegenes_proteinname"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def listed_genes() -> set:
    return set(pl.read_csv(WHITELIST, separator="\t")["Gene_name"].to_list())


def genes_by_sample(path: Path) -> dict:
    """The oracle: the genes of the list that each sample has, read from the data file with no recipe step."""
    d = pl.read_csv(path, separator="\t", infer_schema_length=0)
    long = d.select("sample_id", pl.col(RAW).str.split(",").alias("g")).explode("g").with_columns(
        pl.col("g").str.split(":").list.first().str.strip_chars().alias("gene")).filter(pl.col("gene").is_in(sorted(listed_genes())))
    return {s: sorted(set(g)) for s, g in long.group_by("sample_id").agg(pl.col("gene")).iter_rows()}


T2_OF = {"ST22_Anchor": "hits_by_virulence_count"}


def build(recipes_dir, plots=("virulence_bar",), tables=()):
    recipes_dir, base = recipes_dir if isinstance(recipes_dir, tuple) else (recipes_dir, ROOT)
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        work = recipes_dir.parent / "built"
        work.mkdir(exist_ok=True)
        o = DataOrchestrator(recipes_dir, example_base=base)
        keys = o.compute_data_analysis_recipe_keys(RID)
        for p in plots:
            out[p] = o.materialize_plot_table(RID, p, work, keys=keys).collect()
        for t in tables:
            anchor = work / f"{t}.parquet"
            o.materialize_tier1(RID, t, anchor, keys=keys).collect()
            out[t] = o.materialize_tier2(RID, T2_OF[t], anchor, keys=keys).collect()      # the named T2 of the table (one table, one T2 here)
    return out


def test_the_virulence_data_file_has_no_identity_and_no_coverage_column_of_a_gene():
    """The reason for the shape: with an identity and a coverage of each hit the best-hit rule of D-0757 would apply; this file has neither. Its two columns that say "coverage"
    (`reads_qc_coverage`, `readsqc_1_0_0_coverage`) are the sequencing depth of the sample, one value per sample, not the overlap of a gene hit; the only column about the virulence
    results is the one text with the genes and their protein names."""
    columns = [c.lower() for c in pl.read_csv(VF_FILE, separator="\t", n_rows=1, infer_schema_length=0).columns]
    assert [c for c in columns if "ident" in c or "overlap" in c] == []
    assert [c for c in columns if "cover" in c] == ["reads_qc_coverage", "readsqc_1_0_0_coverage"]
    assert [c for c in columns if "virulence" in c] == [RAW]
    d = pl.read_csv(VF_FILE, separator="\t", infer_schema_length=0)
    assert d.group_by("sample_id").agg(pl.col("reads_qc_coverage").n_unique()).get_column("reads_qc_coverage").max() == 1, "the depth is one value per sample, not per gene"


def test_the_table_of_the_bar_has_one_row_per_sample_and_its_count_and_text_are_the_genes_of_the_data_file(tmp_path):
    t = build(PIPELINES, tables=("ST22_Anchor",))
    bar, anchor = t["virulence_bar"], t["ST22_Anchor"]
    expected = genes_by_sample(VF_FILE)
    assert bar.columns == ["sample_id", "virulence_gene_count", "virulence_genes"]
    assert bar.height == bar["sample_id"].n_unique() == len(expected) == 42
    got = {r["sample_id"]: (r["virulence_gene_count"], r["virulence_genes"]) for r in bar.to_dicts()}
    assert got == {s: (len(g), ", ".join(g)) for s, g in expected.items()}
    assert all(v[1] == ", ".join(sorted(v[1].split(", "))) for v in got.values()), "the genes are in alphabetical order"
    # rows are not genes: the sample with most table rows (16632098: 45 rows, 5 AMR hits) has 9 genes, not 45
    rows = anchor.group_by("sample_id").len().sort("len", descending=True).row(0)
    assert rows == ("16632098", 45) and got["16632098"][0] == 9
    assert bar["virulence_gene_count"].max() == 11 and bar["virulence_gene_count"].sum() == 342


def test_virulence_count_of_the_anchor_is_the_number_of_different_genes_on_every_row_of_a_sample():
    anchor = build(PIPELINES, plots=(), tables=("ST22_Anchor",))["ST22_Anchor"]
    expected = genes_by_sample(VF_FILE)
    per = anchor.group_by("sample_id").agg(pl.col("virulence_count").n_unique().alias("values"), pl.col("virulence_count").first().alias("count"))
    assert per["values"].max() == 1, "every row of a sample carries the same count"
    assert {r["sample_id"]: r["count"] for r in per.to_dicts()} == {s: len(g) for s, g in expected.items()}


# -- edges, on a copy of the recipe with edited data ---------------------------------------------------------------

def edited_copy(tmp_path: Path, edit) -> tuple:
    """A copy of the demo recipe whose VirulenceFinder file is `edit(frame)`; returns (the folder of the recipe, the base of its example-data file). W5: the recipe
    names no data file, so the edited file is given in the example-data file of the copy (`relist`)."""
    recipes = tmp_path / "pipelines"
    copy_template(PIPELINES, recipes, RID)
    frame = edit(pl.read_csv(VF_FILE, separator="\t", infer_schema_length=0))
    data = tmp_path / "VirulenceFinder_edited.tsv"
    frame.write_csv(data, separator="\t")
    return recipes, relist(recipes / f"{RID}.yaml", tmp_path / "base", {"VirulenceFinder": data})


def test_a_gene_written_twice_for_a_sample_counts_once(tmp_path):
    victim = "16632098"

    def edit(frame):
        first = frame.filter(pl.col("sample_id") == victim).row(0, named=True)
        extra = {**first, RAW: first[RAW].split(":")[0] + ":  A second protein name for the same gene"}
        return pl.concat([frame, pl.DataFrame([extra], schema=frame.schema)])

    bar = build(edited_copy(tmp_path, edit))["virulence_bar"]
    expected = genes_by_sample(VF_FILE)[victim]
    row = bar.filter(pl.col("sample_id") == victim).row(0, named=True)
    assert row["virulence_gene_count"] == len(expected) and row["virulence_genes"] == ", ".join(expected)


# -- a sample with no listed gene stays (item 354; only the listed genes are counted, D-0905) -----------------------

ONLY_UNLISTED, NOT_IN_FILE, LISTED_AND_UNLISTED, EMPTY_TEXT, EMPTY_NAME = "16632098", "70113871", "93342950", "58753373", "51573804"
NO_LISTED_GENE = (ONLY_UNLISTED, NOT_IN_FILE, EMPTY_TEXT, EMPTY_NAME)     # each of them has more than one AMR hit


def made_up_virulence(frame):
    """ONLY_UNLISTED holds genes that are not on the list; NOT_IN_FILE has no line; LISTED_AND_UNLISTED gets an unlisted gene and an entry with no gene name
    beside its own; EMPTY_TEXT has an empty cell; EMPTY_NAME has an entry with a protein and no gene name."""
    sid = pl.col("sample_id")
    extra = frame.filter(sid == LISTED_AND_UNLISTED).head(1).with_columns(pl.lit("sitA:  Iron transport protein, :  A protein with no gene name").alias(RAW))
    changed = frame.filter(sid != NOT_IN_FILE).with_columns(
        pl.when(sid == ONLY_UNLISTED).then(pl.lit("sitA:  Iron transport protein, gad:  Glutamate decarboxylase"))
        .when(sid == EMPTY_TEXT).then(pl.lit(None, dtype=pl.String))
        .when(sid == EMPTY_NAME).then(pl.lit(":  A protein with no gene name"))
        .otherwise(pl.col(RAW)).alias(RAW))
    return pl.concat([changed, extra])


def amr_lines(anchor, sample) -> list:
    """The AMR hits of a sample as the anchor holds them, one entry per hit (the first virulence gene's lines, or the lines with no gene)."""
    rows = anchor.filter(pl.col("sample_id") == sample)
    first = rows["Selected_Virulence_Genes"][0]
    rows = rows.filter(pl.col("Selected_Virulence_Genes").eq_missing(first))
    return rows.select("gene", "identity", "overlap", "status", "phenotype").rows()


def ar1_table(recipes_dir) -> pl.DataFrame:
    """AR1_MLST_Serotype_Virulence (no T2, no plot): one row per sample and listed virulence gene."""
    recipes_dir, base = recipes_dir if isinstance(recipes_dir, tuple) else (recipes_dir, ROOT)
    with contextlib.redirect_stdout(io.StringIO()):
        work = recipes_dir.parent / "built_ar1"
        work.mkdir(exist_ok=True)
        o = DataOrchestrator(recipes_dir, example_base=base)
        return o.materialize_tier1(RID, "AR1_MLST_Serotype_Virulence", work / "a.parquet", keys=o.compute_data_analysis_recipe_keys(RID)).collect()


def test_ar1_keeps_a_sample_with_no_gene_of_the_list_with_an_empty_gene_name(tmp_path):
    shipped = ar1_table(PIPELINES)
    made = ar1_table(edited_copy(tmp_path, made_up_virulence))
    assert made["sample_id"].n_unique() == shipped["sample_id"].n_unique() == 42
    assert made.columns == shipped.columns and made.dtypes == shipped.dtypes
    for sample in NO_LISTED_GENE:
        row = made.filter(pl.col("sample_id") == sample)
        assert row.height == 1, f"{sample}: one line"
        assert row["selected_virulence_genes"].to_list() == [None] and row["vf_protein"].to_list() == [None]
        # the serotype comes with the VirulenceFinder file, so a sample with no line in it has none
        same = [c for c in made.columns if c not in ("selected_virulence_genes", "vf_protein") and not (c == "serotype" and sample == NOT_IN_FILE)]
        assert row.select(same).rows() == shipped.filter(pl.col("sample_id") == sample).head(1).select(same).rows()
    # listed and unlisted genes: only the listed ones; no other sample changes
    others = ~pl.col("sample_id").is_in(list(NO_LISTED_GENE))
    assert made.filter(others).equals(shipped.filter(others))
    assert set(made["selected_virulence_genes"].drop_nulls().to_list()) <= listed_genes()


def test_a_sample_with_no_gene_of_the_list_stays_with_an_empty_gene_name_and_counts_0(tmp_path):
    shipped = build(PIPELINES, tables=("ST22_Anchor",))["ST22_Anchor"]
    made = build(edited_copy(tmp_path, made_up_virulence), tables=("ST22_Anchor",))
    bar, anchor = made["virulence_bar"], made["ST22_Anchor"]
    counts = {r["sample_id"]: (r["virulence_gene_count"], r["virulence_genes"]) for r in bar.to_dicts()}
    assert bar.height == 42
    for sample in NO_LISTED_GENE:
        rows = anchor.filter(pl.col("sample_id") == sample)
        hits = amr_lines(shipped, sample)
        assert len(hits) > 1, "the case needs a sample with several AMR hits"
        assert rows.height == len(hits), f"{sample}: one line for each AMR hit"
        assert rows.select("gene", "identity", "overlap", "status", "phenotype").rows() == hits
        assert rows["Selected_Virulence_Genes"].to_list() == [None] * len(hits)
        assert rows["VF_protein"].to_list() == [None] * len(hits)
        assert rows["virulence_count"].to_list() == [0] * len(hits)
        assert counts[sample] == (0, ""), sample
    # listed and unlisted genes: only the listed ones, as before
    mixed = anchor.filter(pl.col("sample_id") == LISTED_AND_UNLISTED)
    assert mixed.equals(shipped.filter(pl.col("sample_id") == LISTED_AND_UNLISTED))
    expected = genes_by_sample(VF_FILE)[LISTED_AND_UNLISTED]
    assert counts[LISTED_AND_UNLISTED] == (len(expected), ", ".join(expected))
    # no other sample changes
    others = ~pl.col("sample_id").is_in([*NO_LISTED_GENE, LISTED_AND_UNLISTED])
    assert anchor.filter(others).sort("sample_id", maintain_order=True).equals(shipped.filter(others).sort("sample_id", maintain_order=True))
