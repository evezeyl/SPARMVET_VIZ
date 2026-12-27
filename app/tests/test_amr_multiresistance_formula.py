"""Predicted multidrug resistance in the demo recipe (the categories of each hit: `ResFinder_with_metadata`, steps in `wrangling/ResFinder_Metadata_wrangling.yaml`; the answer of each
sample: its named T2 `one_row_per_sample`, `wrangling/one_row_per_sample.yaml`, item 628) and the three plots that count samples.

Rule written in the recipe (Eve, 2026-11-29 and 2026-12-24, item 518): a sample is predicted multidrug-resistant (from genes) when its detected hits predict resistance in
AT LEAST 3 antimicrobial categories (rule adapted from Magiorakos et al. 2012, doi 10.1111/j.1469-0691.2011.03570.x). The category of a drug, and whether it is an antimicrobial
or a biocide (column `Kind`), are those of the reference table `config/references/amr_phenotypes/test_amr_categories_phenotype.tsv`; a biocide is never counted. A predicted
phenotype `unknown[...]` is a non-detection: never a drug, never counted. Sulfonamides and trimethoprim are ONE category, `Folate pathway inhibitors`, counted only for a sample
with genes against both (items 492, 499); streptomycin and spectinomycin keep counting (item 500). A drug that is not in the table has no category: it is not counted, and it is
told (`category_note`, `hits_without_category`), never hidden.

This file runs the real shipped steps on small made-up tables where the rule decides the answer, then compares the engine on the shipped data with a plain-Polars
count written here from the raw files, and checks the numbers of the figures (samples, k of n, the Wilson interval) against SciPy.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_amr_multiresistance_formula.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from transformer.data_assembler import DataAssembler
from utils.config_loader import ConfigManager

ROOT = Path(__file__).resolve().parents[2]
PIPELINES = ROOT / "testing/recipes"
DEMO = "1_test_data_ST22_dummy"
FOLDER = PIPELINES / DEMO
FRAGMENT = FOLDER / "wrangling/ResFinder_Metadata_wrangling.yaml"
SAMPLE_FRAGMENT = FOLDER / "wrangling/one_row_per_sample.yaml"
REFERENCE_FRAGMENT = FOLDER / "wrangling/AMR_phenotype_reference_wrangling.yaml"
REFERENCE_FILE = ROOT / "config/references/amr_phenotypes/test_amr_categories_phenotype.tsv"
RAW = ROOT / "testing/data/1_test_data_ST22_dummy"

# the categories used by the made-up tables below, as the reference table spells them (capital letters: the key is made lower case by the recipe)
CATEGORY_OF = {"Ampicillin": "Beta-lactams", "Gentamicin": "Aminoglycosides", "Kanamycin": "Aminoglycosides", "Streptomycin": "Aminoglycosides",
               "Tetracycline": "Tetracyclines", "Trimethoprim": "Trimethoprim (Diaminopyrimidines)", "Sulfisoxazole": "Sulfonamides",
               "Chlorhexidine": "Biocides", "Hydrogen peroxide": "Oxidative stress agents"}
BIOCIDES = {"Chlorhexidine", "Hydrogen peroxide"}


def _steps(path=FRAGMENT):
    return yaml.safe_load(path.read_text())["steps"]


def _quiet(call, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return call(*args, **kwargs)


def _lines(hits):
    """Run the shipped steps on {sample: [phenotype or None, ...]}; a None phenotype is a line that is not a hit (status "sample line"). Returns the table of the join, one line per hit."""
    rows = []
    for sample, phenotypes in hits.items():
        for i, p in enumerate(phenotypes):
            rows.append((sample, None if p is None else f"g{i}", p, None if p is None else 95.0, None if p is None else 85.0, False, "sample line" if p is None else "Detected"))
    resfinder = pl.DataFrame(rows, schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "identity": pl.Float64, "overlap": pl.Float64,
                                           "ResFinder_not_in_original_data": pl.Boolean, "status": pl.String}, orient="row")
    meta = pl.DataFrame({"sample_id": list(hits), "source": "Layer", "year": [2024.0] * len(hits), "country": "Norway"})
    reference = pl.DataFrame({"phenotype_name": list(CATEGORY_OF), "amr_class": list(CATEGORY_OF.values()),
                              "drug_kind": ["biocide" if n in BIOCIDES else "antimicrobial" for n in CATEGORY_OF]})
    reference = _quiet(DataAssembler({"r": reference.lazy()}, recipe_id="t", join_id="r").assemble, _steps(REFERENCE_FRAGMENT)).collect()
    samples = meta.select("sample_id", pl.lit(False).alias("MLST_not_in_original_data"))      # the list of samples: the typing table, one line each
    assembler = DataAssembler({"MLST": samples.lazy(), "ResFinder": resfinder.lazy(), "metadata_schema": meta.lazy(), "AMR_phenotype_reference": reference.lazy()},
                              recipe_id="t", join_id="t")
    return _quiet(assembler.assemble, _steps()).collect()


def _samples(hits):
    """The named T2 of the answer, run on the table of the join: one row per sample."""
    assembler = DataAssembler({"t": _lines(hits).lazy()}, recipe_id="t", join_id="t")
    return _quiet(assembler.assemble, _steps(SAMPLE_FRAGMENT)).collect()


def _flags(hits):
    table = _samples(hits)
    assert table["sample_id"].to_list() == list(hits), "one row per sample, none is lost"
    return {r["sample_id"]: {r["predicted_mdr"]} for r in table.to_dicts()}


def test_the_comment_and_the_formula_say_the_same():
    text = SAMPLE_FRAGMENT.read_text()
    assert "AT LEAST 3 antimicrobial" in text and "Magiorakos" in text and "NON-DETECTION" in FRAGMENT.read_text()
    assert "pl.col('categories_per_sample') >= 3" in text
    assert "drop_nulls().n_unique().over('sample_id')" in text


def test_three_distinct_categories_are_multi_resistant_and_two_are_not():
    flags = _flags({
        "three": ["Ampicillin", "Tetracycline", "Gentamicin"],
        "two": ["Ampicillin", "Tetracycline"],
        "one": ["Ampicillin"],
        "three_with_repeats": ["Ampicillin", "Ampicillin", "Tetracycline", "Gentamicin", "Gentamicin"],
    })
    assert flags == {"three": {"Yes"}, "two": {"No"}, "one": {"No"}, "three_with_repeats": {"Yes"}}


def test_categories_are_counted_not_drugs():
    """Three drugs of ONE category (the aminoglycosides) are one category: not multi-resistant. The old rule (more than one distinct drug) said Yes."""
    assert _flags({"s": ["Gentamicin", "Kanamycin", "Streptomycin"]}) == {"s": {"No"}}
    assert _flags({"s": ["Gentamicin", "Kanamycin", "Tetracycline", "Ampicillin"]}) == {"s": {"Yes"}}


def test_an_unknown_value_is_a_non_detection_and_never_counted():
    """Two categories and any number of unknown[...] values are still two: a non-detection is not a drug."""
    flags = _flags({"s": ["Ampicillin", "Tetracycline", "unknown[qacE_1_X68232]", "unknown[sitABCD_1_AY598030]"]})
    assert flags == {"s": {"No"}}
    hits = {"s": ["Ampicillin", "Tetracycline", "unknown[qacE_1_X68232]", "unknown[sitABCD_1_AY598030]"]}
    assert _samples(hits)["hits_without_category"].to_list() == [2]
    assert sorted(_lines(hits).filter(pl.col("category_note").is_not_null())["category_note"].to_list()) == ["non-detection", "non-detection"]


def test_a_biocide_is_never_counted_even_as_a_predicted_drug():
    """Item 518: two antimicrobial categories and two biocide categories are two categories, not four. The biocide lines keep their category in `amr_category`."""
    hits = {"s": ["Ampicillin", "Tetracycline", "Chlorhexidine", "Hydrogen peroxide"]}
    assert _flags(hits) == {"s": {"No"}}
    assert _samples(hits)["categories_per_sample"].to_list() == [2]
    assert _lines(hits).filter(pl.col("drug_kind") == "biocide")["countable"].to_list() == ["", ""]
    assert _samples(hits)["hits_without_category"].to_list() == [0], "a biocide has a category in the table: it is not a hit without one"


def test_a_line_that_stands_for_a_sample_has_no_countable_value_and_a_hit_with_nothing_to_count_keeps_an_empty_text():
    """The box "Keep the rows with no value in this column" keeps a sample line only when it has no value; a hit that is a biocide or a non-detection is a hit."""
    hits = {"s": ["Ampicillin", "Chlorhexidine", "unknown[qacE_1_X68232]", None], "no_hit": [None]}
    assert _lines(hits)["countable"].to_list() == ["Beta-lactams", "", "", None, None]
    assert _samples(hits)["categories_per_sample"].to_list() == [1, 0]
    assert _samples(hits)["predicted_mdr"].to_list() == ["No", "No"]


def test_a_drug_with_a_category_and_no_kind_is_counted():
    """Only a drug that the table calls a biocide is left out: a line of the user's own table with an empty Kind still counts."""
    lines = _lines({"s": ["Ampicillin"]}).with_columns(pl.lit(None, dtype=pl.String).alias("drug_kind"))
    steps = [s for s in _steps() if "countable" in s.get("named_exprs", {})]
    again = lines.drop("countable").with_row_index("_hit").with_columns(countable=eval(steps[0]["named_exprs"]["countable"]))
    assert again["countable"].to_list() == ["Beta-lactams"]


def test_a_drug_that_is_not_in_the_reference_table_is_told_and_counted_as_without_category():
    hits = {"s": ["Ampicillin", "Tetracycline", "Amikacin"]}
    assert _flags(hits) == {"s": {"No"}}, "two categories: Amikacin has none in the table"
    assert _lines(hits).filter(pl.col("predicted_phenotype") == "Amikacin")["category_note"].to_list() == ["not in the reference table: Amikacin"]
    assert _samples(hits)["hits_without_category"].to_list() == [1]


def test_a_sample_with_no_hit_is_not_multi_resistant_and_has_no_category():
    hits = {"none": [None], "ok": ["Ampicillin"]}
    row = _samples(hits).filter(pl.col("sample_id") == "none")
    assert row["predicted_mdr"].to_list() == ["No"] and row["categories_per_sample"].to_list() == [0]
    assert row["category_note"].to_list() == [None] and row["hits_without_category"].to_list() == [0]


def test_spelling_blanks_and_capitals_of_the_drug_name_do_not_split_a_category():
    """tetracycline (ResFinder, lower case) and Tetracycline (the table) are the same drug; spaces around the name are removed."""
    assert _flags({"s": [" tetracycline ", "AMPICILLIN", "gentamicin"]}) == {"s": {"Yes"}}


def test_the_row_of_a_sample_is_its_first_hit_also_when_the_sample_line_comes_first():
    table = _samples({"s": [None, "Ampicillin", "Tetracycline", "Gentamicin"]})
    assert table["predicted_mdr"].to_list() == ["Yes"] and table["predicted_phenotype"].to_list() == ["Ampicillin"]


def test_a_hit_removed_before_the_answer_changes_the_answer_and_keeps_the_sample():
    """Item 628, B2: the answer is worked out from the hits that are left."""
    lines = _lines({"s": [None, "Ampicillin", "Tetracycline", "Gentamicin"]})
    left = lines.filter(pl.col("predicted_phenotype").is_null() | (pl.col("predicted_phenotype") != "Gentamicin"))
    again = _quiet(DataAssembler({"t": left.lazy()}, recipe_id="t", join_id="t").assemble, _steps(SAMPLE_FRAGMENT)).collect()
    assert again["sample_id"].to_list() == ["s"] and again["categories_per_sample"].to_list() == [2] and again["predicted_mdr"].to_list() == ["No"]


def test_the_threshold_decides_the_answer():
    """2 categories is not enough: the rule is 3. A sample with exactly 3 is Yes, so a change of `>= 3` to `> 3` or `>= 2` moves it."""
    assert _flags({"two": ["Ampicillin", "Tetracycline"], "three": ["Ampicillin", "Tetracycline", "Gentamicin"]}) == {"two": {"No"}, "three": {"Yes"}}


def test_sulfonamides_and_trimethoprim_count_as_one_category_only_together():
    """Items 492 and 499: one of the two alone counts for no category; both together count as ONE, also from two lines of the sample."""
    hits = {
        "sul_only": ["Sulfisoxazole"], "dfr_only": ["Trimethoprim"], "both": ["Sulfisoxazole", "Trimethoprim"],
        "both_and_two": ["Sulfisoxazole", "Ampicillin", "Trimethoprim", "Gentamicin"],
        "sul_and_two": ["Sulfisoxazole", "Ampicillin", "Gentamicin"],
        "dfr_and_two": ["Trimethoprim", "Ampicillin", "Gentamicin"],
        "both_and_one": ["Sulfisoxazole", "Trimethoprim", "Ampicillin"],
    }
    table = _samples(hits)
    got = {r["sample_id"]: (r["categories_per_sample"], r["predicted_mdr"]) for r in table.to_dicts()}
    assert got == {"sul_only": (0, "No"), "dfr_only": (0, "No"), "both": (1, "No"), "both_and_two": (3, "Yes"), "sul_and_two": (2, "No"),
                   "dfr_and_two": (2, "No"), "both_and_one": (2, "No")}
    assert table.filter(pl.col("sample_id") == "both")["counted_category"].to_list() == ["Folate pathway inhibitors"]
    assert set(_lines(hits).filter(pl.col("sample_id") == "both")["amr_category"]) == {"Sulfonamides", "Trimethoprim (Diaminopyrimidines)"}
    assert table.filter(pl.col("sample_id") == "sul_only")["counted_category"].to_list() == [None]


# A ResFinder cell may name several drugs ("drug a, drug b"). The demo files have none; a file of the user often has.

def test_two_drugs_of_two_categories_in_one_cell_count_for_both():
    hits = {"s": ["Ampicillin, Tetracycline", "Gentamicin"]}
    table = _lines(hits)
    assert _samples(hits)["categories_per_sample"].to_list() == [3] and _samples(hits)["predicted_mdr"].to_list() == ["Yes"]
    assert table["amr_category"].to_list() == ["Beta-lactams, Tetracyclines", "Aminoglycosides"] and table["category_note"].to_list() == [None, None]
    assert table["predicted_phenotype"].to_list() == ["Ampicillin, Tetracycline", "Gentamicin"], "one line per hit, the cell as it was written"
    assert _samples(hits)["counted_category"].to_list() == ["Beta-lactams, Tetracyclines"], "both categories of the first hit"


def test_two_drugs_of_one_category_in_one_cell_count_once():
    hits = {"s": ["Gentamicin, Kanamycin", "Ampicillin"]}
    assert _samples(hits)["categories_per_sample"].to_list() == [2] and _samples(hits)["predicted_mdr"].to_list() == ["No"]
    assert _lines(hits)["amr_category"].to_list() == ["Aminoglycosides", "Beta-lactams"] and _lines(hits)["countable"].to_list() == ["Aminoglycosides", "Beta-lactams"]


def test_a_drug_not_in_the_table_beside_one_that_is_is_named():
    hits = {"s": ["Ampicillin, Amikacin", "Tetracycline", "Gentamicin"]}
    assert _samples(hits)["categories_per_sample"].to_list() == [3], "the listed drug of the cell is counted"
    assert _lines(hits)["category_note"].to_list() == ["not in the reference table: Amikacin", None, None]
    assert _samples(hits)["hits_without_category"].to_list() == [1], "the hit has a note: one of its drugs is not counted"


def test_sulfonamide_and_trimethoprim_in_one_cell_count_as_the_pair():
    table = _samples({"s": ["Sulfisoxazole, Trimethoprim"]})
    assert table["sulfonamide_in_sample"].to_list() == [True] and table["trimethoprim_in_sample"].to_list() == [True]
    assert table["counted_category"].to_list() == ["Folate pathway inhibitors"] and table["categories_per_sample"].to_list() == [1]


def test_an_antimicrobial_and_a_biocide_in_one_cell_count_only_the_antimicrobial():
    hits = {"s": ["Ampicillin, Chlorhexidine"]}
    assert _lines(hits)["drug_kind"].to_list() == ["antimicrobial, biocide"] and _lines(hits)["countable"].to_list() == ["Beta-lactams"]
    table = _samples(hits)
    assert table["counted_category"].to_list() == ["Beta-lactams"] and table["categories_per_sample"].to_list() == [1] and table["category_note"].to_list() == [None]


# -- the shipped data: the engine against plain Polars written here ---------------------------------------------------------

def _best_hits() -> pl.DataFrame:
    """The detected hits of the shipped ResFinder file from the raw file with plain Polars: identity above 90, overlap above 80, the best hit per sample and gene (D-0757)."""
    raw = pl.read_csv(RAW / "test_data_ResFinder_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    return (raw.with_columns(pl.col("%Identity").cast(pl.Float64), pl.col("%Overlap").cast(pl.Float64))
            .filter((pl.col("%Identity") > 90) & (pl.col("%Overlap") > 80))
            .sort(["%Identity", "%Overlap"], descending=True, maintain_order=True)
            .unique(subset=["sample_id", "Gene"], keep="first", maintain_order=True))


def _plain_counts(threshold: int = 3):
    """Per sample of the metadata, from the raw files: {sample: (number of categories, multi-resistant?)}."""
    reference = pl.read_csv(REFERENCE_FILE, separator="\t", infer_schema_length=0)
    category = {k.strip().lower(): v for k, v, kind in zip(reference["Predicted Phenotype"], reference["AMR Category (Class)"], reference["Kind"]) if kind == "antimicrobial"}
    meta = pl.read_csv(RAW / "test_metadata_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    categories = {s: set() for s in meta["sample_id"]}
    for sample, phenotype in zip(_best_hits()["sample_id"], _best_hits()["Predicted Phenotype"]):
        if phenotype is not None and phenotype.strip().lower() in category:
            categories[sample].add(category[phenotype.strip().lower()])
    pair = {"Sulfonamides", "Trimethoprim (Diaminopyrimidines)"}
    counted = {s: (c - pair) | ({"Folate pathway inhibitors"} if pair <= c else set()) for s, c in categories.items()}
    return {s: (len(c), len(c) >= threshold) for s, c in counted.items()}


@pytest.fixture(scope="module")
def engine(tmp_path_factory):
    work = tmp_path_factory.mktemp("multires")
    clear_data_analysis_recipe_cache()
    orchestrator = DataOrchestrator(PIPELINES)
    raw = ConfigManager(str(PIPELINES / f"{DEMO}.yaml")).raw_config
    with contextlib.redirect_stdout(io.StringIO()):
        keys = orchestrator.compute_data_analysis_recipe_keys(DEMO)
        t1 = orchestrator.materialize_tier1(DEMO, "ResFinder_with_metadata", work / "rf.parquet", keys=keys).collect()
        per_sample = orchestrator.materialize_tier2(DEMO, "one_row_per_sample", work / "rf.parquet", keys=keys).collect()
        plots = {p: orchestrator.materialize_plot_table(DEMO, p, work, keys=keys).collect() for p in
                 ("predicted_mdr_by_country", "predicted_mdr_by_source", "plasmid_by_country")}
    return {"t1": t1, "per_sample": per_sample, "plots": plots, "raw": raw}


def test_shipped_data_the_engine_equals_the_plain_count_per_sample(engine):
    plain = _plain_counts()
    table = engine["per_sample"]
    assert table.height == len(plain) == 42
    assert {s: (n, n >= 3) for s, n in zip(table["sample_id"], table["categories_per_sample"])} == plain
    assert {s: flag == "Yes" for s, flag in zip(table["sample_id"], table["predicted_mdr"])} == {s: m for s, (_, m) in plain.items()}
    assert sum(m for _, m in plain.values()) == 5, "5 of the 42 samples have 3 categories (11 if sulfonamides and trimethoprim counted as two)"


def test_shipped_data_the_old_rule_and_the_threshold_would_give_other_numbers():
    """The rule moves the answer: with a threshold of 2 the demo has 12 samples, with 1 it has 24."""
    assert sum(m for _, m in _plain_counts(3).values()) == 5
    assert sum(m for _, m in _plain_counts(2).values()) == 12
    assert sum(m for _, m in _plain_counts(1).values()) == 24


def test_shipped_data_the_hits_without_a_category_are_the_non_detections_and_are_shown(engine):
    t1 = engine["t1"]
    detected = t1.filter(pl.col("status") == "Detected")
    assert detected.height == _best_hits().height == 71
    note = detected.filter(pl.col("category_note").is_not_null())
    assert note.height == 13 and set(note["category_note"]) == {"non-detection"}
    assert all(p.startswith("unknown[") for p in note["predicted_phenotype"])
    assert t1.filter(pl.col("status") == "sample line").height == 42
    assert t1.filter(pl.col("status") == "sample line")["category_note"].null_count() == 42
    assert t1.filter(pl.col("status") == "sample line")["countable"].null_count() == 42
    assert detected.filter(pl.col("countable") == "").height == 13, "the non-detections: hits, with nothing to count"


def test_shipped_data_every_drug_of_the_demo_has_a_category(engine):
    """The reference table was completed for the drugs of the demo data (kanamycin, sulfisoxazole for the dirty data): no antibiotic is left without a category."""
    t1 = engine["t1"]
    assert t1.filter(pl.col("category_note") == "not in the reference table").height == 0


def test_the_reference_table_has_one_category_for_each_drug():
    reference = pl.read_csv(REFERENCE_FILE, separator="\t", infer_schema_length=0)
    names = [n.strip().lower() for n in reference["Predicted Phenotype"]]
    assert len(names) == len(set(names)) == 19, "one row per drug: a drug listed twice would multiply the hits at the join"
    assert {"kanamycin", "sulfisoxazole"} <= set(names)
    assert set(reference["Kind"]) == {"antimicrobial", "biocide"}, "every drug says which of the two it is"
    biocide = {n for n, k in zip(names, reference["Kind"]) if k == "biocide"}
    assert biocide == {"benzylkonium chloride", "ethidium bromide", "chlorhexidine", "cetylpyridinium chloride", "hydrogen peroxide"}


# -- the figures count samples ---------------------------------------------------------------------------------------------

def _wilson(k, n):
    from scipy.stats import binomtest
    ci = binomtest(k, n).proportion_ci(confidence_level=0.95, method="wilson")
    return ci.low * 100, ci.high * 100


@pytest.mark.parametrize("plot,column", [("predicted_mdr_by_country", "country"), ("predicted_mdr_by_source", "source")])
def test_the_multi_resistance_figures_count_samples_k_of_n_with_a_wilson_interval(engine, plot, column):
    meta = pl.read_csv(RAW / "test_metadata_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    plain = _plain_counts()
    group_of = dict(zip(meta["sample_id"], meta["Country" if column == "country" else "Source"]))
    n, k = {}, {}
    for sample, (_, multi) in plain.items():
        n[group_of[sample]] = n.get(group_of[sample], 0) + 1
        k[group_of[sample]] = k.get(group_of[sample], 0) + int(multi)
    table = engine["plots"][plot]
    # one row per group and value, with both values counted: the bars add up to the samples of the group
    assert table["n_samples"].sum() == 42, "all samples of the metadata, no hit counted as No"
    for group, size in n.items():
        rows = table.filter(pl.col(column) == group)
        assert rows["n_samples"].sum() == size and set(rows["group_n"]) == {size} and set(rows["group_k"]) == {k[group]}
        yes = rows.filter(pl.col("predicted_mdr") == "Yes")["n_samples"].sum()
        assert yes == k[group]
        low, high = _wilson(k[group], size)
        assert set(rows["share_low"].round(1)) == {round(low, 1)} and set(rows["share_high"].round(1)) == {round(high, 1)}
        assert f"{k[group]} of {size} predicted MDR" in rows["group_label"][0]
    assert table[column].to_list() == sorted(table[column].to_list()), "the groups are not ranked: alphabetical order"


def test_the_plasmid_figure_counts_samples_not_hits_and_keeps_the_sample_with_no_hit(engine):
    table = engine["plots"]["plasmid_by_country"]
    plasmid = pl.read_csv(RAW / "test_data_PlasmidFinder_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    plasmid = (plasmid.with_columns(pl.col("%Identity").cast(pl.Float64), pl.col("%Overlap").cast(pl.Float64))
               .filter((pl.col("%Identity") > 90) & (pl.col("%Overlap") > 80)).select("sample_id", "Plasmid").unique())
    meta = pl.read_csv(RAW / "test_metadata_20260307_105756.tsv", separator="\t", infer_schema_length=0)
    size = dict(meta.group_by("Country").len().iter_rows())
    assert sum(size.values()) == 42
    plain = plasmid.join(meta, on="sample_id").group_by("Country", "Plasmid").agg(pl.col("sample_id").n_unique().alias("n")).sort("Country", "Plasmid")
    expected = [(f"{c} (n={size[c]})", p, n) for c, p, n in plain.iter_rows()]
    shown = (table.filter((pl.col("plasmid_name") != "no plasmid reported") & (pl.col("n_samples") > 0))
             .select("country_label", "plasmid_name", "n_samples").sort("country_label", "plasmid_name"))
    assert shown.rows() == expected, "the number of samples with each plasmid type, one sample counted once"
    assert table["share_of_samples_pct"].to_list() == [int(k * 1000 / n + 0.5) / 10 for k, n in zip(table["n_samples"], table["country_n"])]
    assert set(table["country_n"]) == set(size.values())
    # a sample with no plasmid hit (the absent one and the ones whose hits are all below the thresholds) stays visible as its own category
    no_hit = table.filter(pl.col("plasmid_name") == "no plasmid reported")
    with_hit = set(plasmid["sample_id"])
    assert no_hit["n_samples"].sum() == 42 - len(with_hit) == 5
    # hits are more than samples: some sample has the same plasmid type twice in the raw file, counted once
    raw_hits = pl.read_csv(RAW / "test_data_PlasmidFinder_20260307_105756.tsv", separator="\t", infer_schema_length=0).height
    assert raw_hits > shown["n_samples"].sum()


# The text of the two figures and the names, as decided (Eve, 2026-12-24, item 518): word for word, in figure_caption or figure_remarks (beside the picture,
# item 533); the sentence about n is the one of item 628 (the n of a figure is the samples in its table).
DECIDED_SENTENCES = (
    "Predicted MDR: genes predict resistance in at least 3 antimicrobial categories",
    "(rule adapted from Magiorakos et al. 2012; no susceptibility test was done).",
    "Sulfonamides + trimethoprim = one category, counted only with genes against both.",
    "Streptomycin and spectinomycin count.",
    "Acquired genes only (no point mutations).",
    "A gene predicts resistance, it does not prove it.",
    "n: the samples in the table behind the figure.",
    "A sample with no reported gene counts as No.",
    "Groups are not ranked.",
)


def test_the_plots_say_what_they_count():
    plots = FOLDER / "plots"
    for name, group in (("predicted_mdr_by_country", "Country"), ("predicted_mdr_by_source", "Source")):
        text = (plots / f"{name}.yaml").read_text()
        assert "Counts SAMPLES, not resistance gene hits" in text and "3 or more antimicrobial categories" in text
        assert "no susceptibility test was done" in text and "Biocides are not counted" in text
        assert "own tier 3" in text and "does not prove" in text and "not ranked" in text and "95% Wilson" in text
        entry = yaml.safe_load(text)
        labs = next(layer for layer in entry["layers"] if layer["name"] == "plotnine_labs")["params"]
        beside = " ".join([entry["figure_caption"], *entry["figure_remarks"]])
        for sentence in DECIDED_SENTENCES:
            assert sentence in beside, f"{name}: {sentence}"
        assert labs["title"] == f"Predicted multidrug resistance (from genes) by {group}" and labs["fill"] == "Predicted MDR"
    assert "percentage of ALL its samples" in (plots / "plasmid_counts_by_country.yaml").read_text()
