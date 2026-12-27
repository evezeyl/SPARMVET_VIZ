"""The legends of two demo figures: no entry for "no listed gene" in the virulence bar, and a class that new data bring is still named (item 483)."""
import copy

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import polars as pl
import pytest

import transformer.actions  # noqa: F401  (loads the registry)
from transformer.data_assembler import DataAssembler
from utils.config_loader import ConfigManager
from utils.plot_render_recipe import plot_render_recipe
from utils.recipe_tiers import plot_entries
from viz_factory.viz_factory import VizFactory

RECIPE = "testing/recipes/1_test_data_ST22_dummy.yaml"
NOT_FOUND = "no reported result"
NO_GENE = "no AMR gene reported"      # the column of the samples with no antimicrobial resistance gene


def _draw(plot_id: str, table: pl.DataFrame):
    raw = ConfigManager(RECIPE).raw_config
    spec = copy.deepcopy(plot_render_recipe(raw, plot_id, plot_entries(raw)[plot_id]))
    figure = VizFactory().render(table.lazy(), spec, plot_id).draw()
    texts = [text.get_text() for text in figure.findobj(matplotlib.text.Text) if text.get_text()]
    plt.close(figure)
    return texts


def _bar_table(genes: dict[str, list[str]]) -> pl.DataFrame:
    """The table of the figure: one row per sample and listed gene, one row with no gene and no height for a sample with none."""
    rows = [(sample, gene, None if gene is None else 1, len(found)) for sample, found in genes.items() for gene in (found or [None])]
    return pl.DataFrame(rows, schema={"sample_id": pl.String, "Selected_Virulence_Genes": pl.String, "genes_in_block": pl.Int32,
                                      "virulence_gene_count": pl.UInt32}, orient="row")


def test_the_virulence_bar_lists_genes_only_keeps_a_sample_with_none_and_names_a_new_gene():
    genes = {"s1": ["astA", "tsh"], "s2": [], "s3": ["aNewGene"]}
    texts = _draw("virulence_bar", _bar_table(genes))
    assert {"astA", "tsh", "aNewGene"} <= set(texts)
    assert {"s1", "s2", "s3"} <= set(texts), "a sample with no listed gene keeps its place on the axis"
    assert not [text for text in texts if "(none" in text or text == "nan"]


def test_the_virulence_bar_names_more_genes_than_the_list_of_today():
    texts = _draw("virulence_bar", _bar_table({"s1": [f"gene{number:02d}" for number in range(20)]}))
    assert "gene19" in texts


def test_the_resistance_heatmap_says_in_words_what_a_white_cell_is_and_names_a_new_drug():
    rows = [("s1", "geneA", "newdrug", 0), ("s1", NO_GENE, NOT_FOUND, 1), ("s2", "geneA", NOT_FOUND, 0), ("s2", NO_GENE, NO_GENE, 1)]
    table = pl.DataFrame(rows, schema={"sample_id": pl.String, "gene": pl.String, "predicted_phenotype": pl.String, "no_hit_column": pl.Int8},
                         orient="row")
    texts = _draw("amr_heatmap", table)
    assert {"newdrug", NOT_FOUND, NO_GENE} <= set(texts)
    remarks = plot_entries(ConfigManager(RECIPE).raw_config)["amr_heatmap"]["figure_remarks"]
    assert "White: no reported result for this gene in this sample." in remarks
    assert "Reported: the hit passes the limits (identity above 90, overlap above 80) and no step removed it." in remarks
    assert not [text for text in texts if "White: no reported result" in text], "the words stand beside the picture, not in it"
    assert "Predicted drug" in texts and "predicted phenotype" not in texts, "the legend uses the words of the title"


@pytest.mark.parametrize("join,place,column,extra", [
    ("ResFinder_genes", "hits_no_hit_labelled", "no AMR gene reported", {"predicted_phenotype": ["drug", None]}),
    ("ResFinder_genes", "disinfectant_genes_per_sample", "no disinfectant gene reported", {})])
def test_the_grey_column_of_a_heatmap_has_a_cell_only_for_a_sample_with_no_such_gene(join, place, column, extra):
    """A white, framed cell in the grey column looked like one more gene with no result (item 532): a sample that has a gene has no cell there."""
    raw = ConfigManager(RECIPE).raw_config
    steps = raw["joins"][join]["tier3"][place]["steps"]
    table = pl.DataFrame({"sample_id": ["s1", "s2"], "gene": ["geneA", None], "gene_kind": ["antimicrobial", None], **extra, **SAMPLE_FACTS},
                         schema_overrides={"gene": pl.String})
    built = DataAssembler({"t": table.lazy()}, recipe_id="t", join_id="t").assemble(steps).collect()
    assert {(row["sample_id"], row["gene"]) for row in built.to_dicts()} == {("s1", "geneA"), ("s2", "geneA"), ("s2", column)}


@pytest.mark.parametrize("plot,column", [("amr_heatmap", "no AMR gene reported"), ("disinfectant_heatmap", "no disinfectant gene reported")])
def test_the_text_under_a_heatmap_says_what_the_grey_column_holds(plot, column):
    """A grey cell is a sample with no reported result for any gene of the figure; the empty places of that column say nothing."""
    raw = ConfigManager(RECIPE).raw_config
    entry = plot_entries(raw)[plot]
    assert f"Grey column '{column}': no reported result for any gene of this figure." in entry["figure_remarks"]
    assert "An empty place in the grey column says nothing about the sample." in entry["figure_remarks"]


def test_the_plasmid_axis_reaches_the_highest_bar():
    """A bar above the last label of the axis cannot be read; the axis is the whole scale of a percentage."""
    table = pl.DataFrame({"plasmid_name": ["IncA", "IncB"], "share_of_samples_pct": [71.4, 10.0], "country_label": ["Norway (n=28)"] * 2})
    texts = _draw("plasmid_by_country", table)
    assert "100" in texts and "0" in texts


# what belongs to a sample (not to a hit) in the table of the heatmap: a different value in each sample, so that a mix up shows
SAMPLE_FACTS = {"source": ["Broiler", "Layer"], "year": [2019, 2021], "country": ["NO", "SE"], "ResFinder_not_in_original_data": [False, True],
                "metadata_schema_not_in_original_data": [True, False], "total_gene_count": [3, 7]}


def test_a_gene_that_was_found_without_a_phenotype_is_not_shown_as_not_found():
    """The heatmap's own steps on a made table: the white words are for a gene a sample does not have, never for a hit whose phenotype is empty."""
    raw = ConfigManager(RECIPE).raw_config
    steps = raw["joins"]["ResFinder_genes"]["tier3"]["hits_no_hit_labelled"]["steps"]
    table = pl.DataFrame({"sample_id": ["s1", "s2"], "gene": ["geneA", "geneB"], "predicted_phenotype": [None, "drug"],
                          "gene_kind": ["antimicrobial", "antimicrobial"], **SAMPLE_FACTS})
    built = DataAssembler({"t": table.lazy()}, recipe_id="t", join_id="t").assemble(steps).collect()
    cells = {(row["sample_id"], row["gene"]): row["predicted_phenotype"] for row in built.to_dicts()}
    assert cells == {("s1", "geneA"): "gene reported, no phenotype given", ("s1", "geneB"): NOT_FOUND,
                     ("s2", "geneA"): NOT_FOUND, ("s2", "geneB"): "drug"}
    for row in built.to_dicts():                                    # the added lines know what their sample is, and nothing of a hit
        index = ["s1", "s2"].index(row["sample_id"])
        assert {name: row[name] for name in SAMPLE_FACTS} == {name: values[index] for name, values in SAMPLE_FACTS.items()}
        assert (row["gene_kind"] is None) == (row["predicted_phenotype"] == NOT_FOUND)

def test_a_gene_with_no_predicted_drug_is_not_called_a_drug_that_is_missing_from_the_table():
    """A gene with no predicted drug has the kind "not in the drug table": it keeps its own words and colour, not the navy blue of an unnamed drug."""
    raw = ConfigManager(RECIPE).raw_config
    steps = raw["joins"]["ResFinder_genes"]["tier3"]["hits_no_hit_labelled"]["steps"]
    table = pl.DataFrame({"sample_id": ["s1", "s2"], "gene": ["geneA", "geneB"], "predicted_phenotype": [None, "newdrug"],
                          "gene_kind": ["not in the drug table"] * 2, **SAMPLE_FACTS})
    built = DataAssembler({"t": table.lazy()}, recipe_id="t", join_id="t").assemble(steps).collect()
    cells = {(row["sample_id"], row["gene"]): row["predicted_phenotype"] for row in built.to_dicts()}
    assert cells[("s1", "geneA")] == "gene reported, no phenotype given"
    assert cells[("s2", "geneB")] == "newdrug (not in the drug table)"
    drawn = _tile_colours("amr_heatmap", "predicted_phenotype", NO_GENE, [cells[("s1", "geneA")], cells[("s2", "geneB")]])
    assert drawn["gene reported, no phenotype given"] == "#DDCC77"
    assert drawn["newdrug (not in the drug table)"] == "#0000A0"


def test_the_heatmap_fills_only_the_lines_it_adds():
    """Two lines with no sample id are no sample (D-0575): the fill of the added lines must not copy what one of them holds into the other."""
    raw = ConfigManager(RECIPE).raw_config
    steps = raw["joins"]["ResFinder_genes"]["tier3"]["hits_no_hit_labelled"]["steps"]
    table = pl.DataFrame({"sample_id": ["s1", None, None], "gene": ["geneA", "geneB", "geneB"], "predicted_phenotype": ["drug", "drug", "drug"],
                          "gene_kind": ["antimicrobial"] * 3, "source": ["Broiler", "Layer", None], "year": [2019, 2021, None], "country": ["NO", "SE", None],
                          "ResFinder_not_in_original_data": [False, False, None], "metadata_schema_not_in_original_data": [False, False, None],
                          "total_gene_count": [1, 1, None]})
    built = DataAssembler({"t": table.lazy()}, recipe_id="t", join_id="t").assemble(steps).collect()
    without_id = built.filter(pl.col("sample_id").is_null())
    assert sorted(without_id["source"].to_list(), key=str) == ["Layer", None] and sorted(without_id["total_gene_count"].to_list(), key=str) == [1, None]
    assert "_added" not in built.columns



WHITE, GREY = "#FFFFFF", "#BBBBBB"
HEATMAPS = [("amr_heatmap", NO_GENE, "trimethoprim", "sulfamethoxazole"),
            ("disinfectant_heatmap", "no disinfectant gene reported", "gene reported", "gene reported")]


def _tile_colours(plot_id: str, column: str, grey_name: str, values: list, original: list | None = None) -> dict:
    """{value: colour drawn} of a heatmap with one tile per value; `original`: the values of the figure before the audit step (item 690)."""
    def table(found):
        return pl.DataFrame({"sample_id": [f"s{n}" for n in range(len(found))], "gene": [grey_name if v == grey_name else "geneA" for v in found],
                             column: pl.Series(found, dtype=pl.Categorical), "no_hit_column": [int(v == grey_name) for v in found]})

    raw = ConfigManager(RECIPE).raw_config
    spec = copy.deepcopy(plot_render_recipe(raw, plot_id, plot_entries(raw)[plot_id]))
    figure = VizFactory().render(table(values).lazy(), spec, plot_id, colours_of=None if original is None else table(original).lazy())
    figure = copy.deepcopy(figure)
    figure._build()
    scale = figure.scales.get_scales("fill")
    drawn = dict(zip(values, scale.map(pd.Series(values, dtype=object))))
    assert set(figure.layers[0].data["fill"]) == set(drawn.values())
    return drawn


@pytest.mark.parametrize("plot_id,grey_name,drug,other", HEATMAPS)
@pytest.mark.parametrize("states", [("white", "grey"), ("grey",), ("white",), ()], ids=["both", "no white cell", "no grey column", "neither"])
def test_white_and_grey_stay_with_their_two_states_whatever_is_in_the_data(plot_id, grey_name, drug, other, states):
    """The text under the figure says what white and grey mean: without one of the two in the data, a result must not be drawn in its colour."""
    column = "gene_finding" if plot_id == "disinfectant_heatmap" else "predicted_phenotype"
    named = {"white": (NOT_FOUND, WHITE), "grey": (grey_name, GREY)}
    values = list(dict.fromkeys([named[state][0] for state in states] + [drug, other]))   # the order of the rows of the figure's table
    drawn = _tile_colours(plot_id, column, grey_name, values)
    for state in states:
        assert drawn[named[state][0]] == named[state][1]
    assert not [colour for value, colour in drawn.items() if value in (drug, other) and colour in (WHITE, GREY)]


def test_a_cell_left_white_by_an_audit_step_is_white_when_the_original_had_none():
    original = [NO_GENE, "trimethoprim", "sulfamethoxazole"]
    drawn = _tile_colours("amr_heatmap", "predicted_phenotype", NO_GENE, [NOT_FOUND, NO_GENE, "trimethoprim"], original=original)
    assert (drawn[NOT_FOUND], drawn[NO_GENE]) == (WHITE, GREY)
    assert drawn["trimethoprim"] not in (WHITE, GREY)


def test_every_antimicrobial_of_the_drug_table_has_a_colour_of_its_own():
    drugs = pl.read_csv("config/references/amr_phenotypes/test_amr_categories_phenotype.tsv", separator="\t")
    drugs = [name.lower() for name in drugs.filter(pl.col("Kind") == "antimicrobial")["Predicted Phenotype"]]
    colours = _tile_colours("amr_heatmap", "predicted_phenotype", NO_GENE, drugs)
    assert len(set(colours.values())) == len(drugs)
    assert not set(colours.values()) & {WHITE, GREY, "#0000A0"}


def test_a_drug_with_no_colour_of_its_own_is_navy_blue_and_told():
    """It is never drawn white or grey; the remarks of the figure say what navy blue is."""
    drawn = _tile_colours("amr_heatmap", "predicted_phenotype", NO_GENE, ["colistin", "trimethoprim"])
    assert drawn["colistin"] == "#0000A0" != drawn["trimethoprim"]
    raw = ConfigManager(RECIPE).raw_config
    remarks = plot_entries(raw)["amr_heatmap"]["figure_remarks"]
    assert any(r.startswith("Navy blue: a predicted drug with no colour of its own in this figure") for r in remarks)
