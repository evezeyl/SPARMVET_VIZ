"""Each table the engine builds from the demo recipe `1_test_data_ST22_dummy` (the two hit tables, the metadata, the reference table, their three joins and the three plots that count samples) equals the one written by hand (EQUALITY-CHECK-1; re-pointed on 2026-11-29).

PROVISIONAL. The hand-written side (`reference_1_test_data_ST22_dummy.py`) is plain Polars and plotnine, written from
the meaning of the recipe; see `README.md` for the independence rule. Data: the shipped clean files, and a deliberately
dirty copy (`make_dirty_data.py`). A case that differs today is not hidden here: it runs in `test_findings_open.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/equality -q
"""
import polars as pl
import pytest

from app.tests.equality import scenarios
from app.tests.equality.checks import all_cases, check
from app.tests.equality.open_findings import OPEN_FINDINGS

CASES = [c for c in all_cases() if c.id not in OPEN_FINDINGS]


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_engine_equals_hand_written(case):
    check(case)


def test_emptied_table_is_really_empty():
    """The scenario is only useful if the filter left no plasmid hit (and nothing else changed): every sample keeps ONE line, its sample line (D-0776, item 628); the sample the file does not know is added, also as a sample line."""
    hand = lambda name: scenarios.hand_table("emptied", name)  # noqa: E731
    for name in ("PlasmidFinder", "PlasmidFinder_with_metadata"):
        table = hand(name)
        assert table.height == 42 and set(table["status"].to_list()) == {"sample line"}
        assert table["plasmid_name"].null_count() == 42 and table["identity"].null_count() == 42  # no hit is left
    assert hand("ResFinder").height > 0 and hand("ResFinder_with_metadata").height > 0
    plot = scenarios.hand_plot_table("emptied", "plasmid_by_country")
    assert set(plot["plasmid_name"]) == {"no plasmid reported"} and plot["n_samples"].sum() == 42  # every sample is in the one bar of its country


def test_the_dirty_data_exercises_what_the_clean_data_does_not():
    """The dirty data must change the result: filters remove rows, keys have no match, values are missing, the multi-resistance rule meets its cases."""
    clean = lambda name: scenarios.hand_table("clean", name)  # noqa: E731
    dirty = lambda name: scenarios.hand_table("dirty", name)  # noqa: E731
    assert clean("ResFinder").height == 113 and clean("PlasmidFinder").height == 164  # the best hit rule keeps 71 of 91 and 122 of 148 hits (D-0757), plus one sample line for each of the 42 samples (item 628)
    assert dirty("metadata_schema").null_count().row(0) != (0, 0, 0, 0)  # missing values in the metadata
    assert dirty("metadata_schema").filter(pl.col("sample_id").is_not_null())["sample_id"].is_duplicated().any()
    # the files hold NaN hits, which the computer counts as above every threshold; none of them may reach a table (D-0113), so none can be a best hit or be counted
    files = scenarios.files_of("dirty")
    for key, table, column in (("amr", "ResFinder", "identity"), ("amr", "ResFinder", "overlap"), ("plasmid", "PlasmidFinder", "overlap")):
        read = pl.read_csv(files[key], separator="\t", infer_schema=False)
        assert read[f"%{column.capitalize()}"].str.to_lowercase().eq("nan").sum() > 0, (table, column)
        for name in (table, f"{table}_with_metadata"):
            assert dirty(name)[column].is_nan().sum() == 0, (name, column)
    # the left join with the metadata (D-0586, D-0633) loses no row of ResFinder: a key with no match stays with empty metadata, a duplicated key adds rows
    assert dirty("ResFinder_with_metadata").height >= dirty("ResFinder").height
    assert dirty("ResFinder").join(dirty("metadata_schema"), on="sample_id", how="anti").height > 0
    joined = dirty("ResFinder_with_metadata")
    # the gene kinds: biocide genes, genes not in the drug table; a sample with only biocide genes stays in both gene tables with an empty line
    assert {"antimicrobial", "biocide", "not in the drug table"} <= set(dirty("ResFinder_genes")["gene_kind"].drop_nulls())
    # the cases of the rule at least 3 antimicrobial categories: a sample with 3 (Yes), unknown[...] values never counted, a drug not in the reference table, a missing phenotype told
    assert set(scenarios.reference.one_row_per_sample(joined)["predicted_mdr"]) == {"Yes", "No"}
    assert {"non-detection", "not in the reference table"} <= set(joined["category_note"].drop_nulls())
    assert joined.filter(pl.col("status") == "Detected", pl.col("predicted_phenotype").is_null()).height > 0
    # a sample with no country in the metadata is a group of its own in the figures
    assert "no country" in scenarios.hand_plot_table("dirty", "predicted_mdr_by_country")["country"].to_list()


@pytest.mark.parametrize("scenario", scenarios.SCENARIOS_WITH_PLACES)
def test_every_named_place_of_the_covered_tables_has_a_comparison(scenario):
    """The named places that the recipe of each scenario writes in the covered tables are exactly the places compared with a hand-written one: a new place without a comparison fails here."""
    from utils.recipe_graph import build_graph
    from utils.recipe_loader import load_recipe
    recipes_dir, recipe_id, _, _ = scenarios.SCENARIOS[scenario]
    raw, _ = load_recipe(str(recipes_dir / f"{recipe_id}.yaml"))
    graph = build_graph(raw)
    written = {graph.node(n).name for n in graph.nodes() if graph.node(n).kind in ("T2", "T3") and graph.node(n).table in scenarios.ALL_TABLES}
    compared = set(scenarios.PLACES) | {pid for pid in scenarios.PLOTS}
    assert written <= compared, f"named places with no comparison with a hand-written one: {sorted(written - compared)}"
    assert set(scenarios.PLACES) == written, f"places compared but not written in the recipe: {sorted(set(scenarios.PLACES) - written)}"
