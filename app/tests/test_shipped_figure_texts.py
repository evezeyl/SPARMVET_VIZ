"""The texts of the pictures of the shipped figures (item 533): a long explanation stands beside the picture (`figure_caption`, `figure_remarks`), not in it,
and at the export size and in a narrow HOME window no text lies outside the picture or on another text.

Left out of the overlap check: two labels of the DATA on each other (axis tick labels, numbers written in the plot). They crowd when there are many
samples or columns; the virulence figure is held to it all the same.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shipped_figure_texts.py -q

# @deps
# consumes: app/modules/orchestrator.py, app/modules/gallery_examples.py, app/shared/engines.py
# @end_deps
"""
import contextlib
import io
import itertools
import re
import subprocess
from functools import cache
from pathlib import Path

import matplotlib
import pytest
from matplotlib.offsetbox import AnchoredOffsetbox
from matplotlib.text import Text
from plotnine import theme

from app.modules import gallery_examples
from app.modules.orchestrator import DataOrchestrator
from app.shared.engines import PlotEngines
from utils.config_loader import ConfigManager
from utils.recipe_tiers import plot_entries
from utils.table_keys import clear_data_analysis_recipe_cache

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
SIZES = {"export 8x5 in": (8, 5), "700x440": (7, 4.4), "450x440": (4.5, 4.4)}
# Recipes that are meant to fail to build.
BROKEN = {"retest_bad_select_column", "retest_broken_header"}
# The words a shipped recipe still writes INSIDE the picture, by (recipe, plot): a short name of what is drawn and an abbreviation. A colour is
# said by the legend, not by words (item 544). Anything longer belongs in figure_caption or figure_remarks.
IN_THE_PICTURE = {
    ("1_test_data_ST22_dummy", "virulence_bar"): "One block per gene.",
    ("1_test_data_ST22_dummy", "predicted_mdr_by_country"): "Genes for 3+ antimicrobial categories; no susceptibility test",
    ("1_test_data_ST22_dummy", "predicted_mdr_by_source"): "Genes for 3+ antimicrobial categories; no susceptibility test",
    ("1_test_data_ST22_dummy", "virulence_by_sequence_type"): "Selected genes only. Number in a tile: samples",
    ("1_test_data_ST22_dummy", "resfinder_by_sequence_type"): "Number in a tile: samples",
    ("1_test_data_ST22_dummy", "qa_fanout_rows_per_sample"): "Inflated on purpose (issue 68): ResFinder hits x virulence genes",
    ("figshare_integration", "plot_a_phenotype_bar"): "NI = not interpretable",
}
# The sentences that stand beside each figure (figure_caption first, then figure_remarks), typed here so that none is lost or changed unnoticed.
BESIDE_THE_PICTURE = {
    ('1_test_data_ST22_dummy', 'predicted_mdr_by_country'): [
        'Predicted MDR: genes predict resistance in at least 3 antimicrobial categories (rule adapted from Magiorakos et al. 2012; no susceptibility test was done).',
        'Sulfonamides + trimethoprim = one category, counted only with genes against both.',
        'Streptomycin and spectinomycin count.',
        'Acquired genes only (no point mutations). A gene predicts resistance, it does not prove it.',
        'n: the samples in the table behind the figure. A sample with no reported gene counts as No.',
        'Groups are not ranked.',
    ],
    ('1_test_data_ST22_dummy', 'predicted_mdr_by_source'): [
        'Predicted MDR: genes predict resistance in at least 3 antimicrobial categories (rule adapted from Magiorakos et al. 2012; no susceptibility test was done).',
        'Sulfonamides + trimethoprim = one category, counted only with genes against both.',
        'Streptomycin and spectinomycin count.',
        'Acquired genes only (no point mutations). A gene predicts resistance, it does not prove it.',
        'n: the samples in the table behind the figure. A sample with no reported gene counts as No.',
        'Groups are not ranked.',
    ],
    ('1_test_data_ST22_dummy', 'plasmid_by_country'): [
        'Percentage of the samples of the country (n), those with no reported plasmid included.',
        'Reported: the hit passes the limits (identity above 90, overlap above 80) and no step removed it.',
        'No bar: no reported result.',
        'A sample can carry several plasmid types, so the bars of a country need not add up to 100 %.',
    ],
    ('1_test_data_ST22_dummy', 'amr_heatmap'): [
        'White: no reported result for this gene in this sample.',
        "Grey column 'no AMR gene reported': no reported result for any gene of this figure.",
        'Reported: the hit passes the limits (identity above 90, overlap above 80) and no step removed it.',
        'An empty place in the grey column says nothing about the sample.',
        'Navy blue: a predicted drug with no colour of its own in this figure; two such drugs look the same.',
    ],
    ('1_test_data_ST22_dummy', 'disinfectant_heatmap'): [
        'White: no reported result for this gene in this sample.',
        "Grey column 'no disinfectant gene reported': no reported result for any gene of this figure.",
        'Reported: the hit passes the limits (identity above 90, overlap above 80) and no step removed it.',
        'An empty place in the grey column says nothing about the sample.',
    ],
    ('1_test_data_ST22_dummy', 'virulence_bar'): [
        'A sample without any block has no reported result for a listed gene.',
    ],
    ('1_test_data_ST22_dummy', 'virulence_by_sequence_type'): [
        'Only selected virulence genes are drawn. Colour: share of the samples of the ST with the gene reported. Number: how many samples. n = samples of the ST.',
        'Empty cell: no reported result for the gene in that ST.',
        '"None of the 11 preselected genes reported" is not a gene: the sample has no reported result for a listed gene.',
    ],
    ('1_test_data_ST22_dummy', 'resfinder_by_sequence_type'): [
        'Colour: share of the samples of the ST with the gene reported. Number: how many samples. n = samples of the ST.',
        'Reported: the hit passes the limits (identity above 90, overlap above 80) and no step removed it.',
        'Empty cell: no reported result in that ST.',
        'A gene with two categories is shown in both.',
    ],
    ('1_test_data_ST22_dummy', 'qa_amr_genes_per_sample'): [
        'With the example data and without an audit step, expect 42 samples: 18 with 0 antimicrobial resistance genes, 58 such genes in total (best hits only)',
    ],
    ('1_test_data_ST22_dummy', 'qa_sequence_type_missing'): [
        'With the example data and without an audit step, expect 42 samples: 2 without a sequence type (shown as nan)',
    ],
    ('1_test_data_ST22_dummy', 'qa_year_label'): [
        'With the example data and without an audit step, expect 2022: 9, 2023: 8, 2024: 25 and never 2022.0',
    ],
    ('1_test_data_ST22_dummy', 'qa_l50_integer'): [
        'With the example data and without an audit step, expect values 4 to 14, 42 samples; L50 >= 8.5 keeps 9, not 8',
    ],
    ('1_test_data_ST22_dummy', 'qa_facet_by_mapping'): [
        'With the example data and without an audit step, expect 3 panels: France, Germany, Norway',
    ],
    ('1_test_data_ST22_dummy', 'qa_aggregated_no_key'): [
        'With the example data and without an audit step, expect 9 segments, 42 samples (Norway 2024: 19); no sample_id here',
    ],
    ('1_test_data_ST22_dummy', 'qa_population_zscore'): [
        'With the example data and without an audit step, expect z-scores over 42 samples (mean 0, sd 1 over all 42); a removal before the step shifts all of them',
    ],
    ('cgmlst_hamming', 'missing_alleles_categories'): [
        'Counts the isolates that are in at least one pair of the table.',
        'The categories are not a standard.',
    ],
    ('cgmlst_hamming', 'pct_typed'): [
        'Counts the isolates that are in at least one pair of the table.',
        'Read the axis range before reading a difference.',
    ],
    ('cgmlst_hamming', 'hamming_scatter'): [
        'Distance counts loci called in both isolates.',
        'Pairs are not independent; no test is made.',
    ],
    ('figshare_integration', 'plot_b_genotype_bar'): [
        'Empty tile: no sample of this host has a reported gene of this family',
    ],
    ('figshare_integration', 'plot_c_resistance_class'): [
        'Empty tile: no sample of this host has a reported gene of this class',
    ],
}
# Found and accepted: (recipe, plot, size). The x axis title of this figure is longer than a narrow window is wide (an axis title is not broken into lines).
KNOWN = {("cgmlst_hamming", "missing_alleles_categories", "450x440")}


def _tracked(*patterns) -> list[Path]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", *patterns], capture_output=True, text=True, check=True).stdout.split()
    return [ROOT / p for p in out]


def _recipes() -> dict:
    return {p.stem: p for p in _tracked("testing/recipes/*.yaml")
            if p.parent.name in ("recipes", "retest") and not p.name.endswith(".data.yaml") and p.stem not in BROKEN}


RECIPES = _recipes()
GALLERY = {p.parent.name: p.parent for p in _tracked("assets/gallery_data/*/data_analysis_recipe.yaml")}


@cache
def _raw(rid: str) -> dict:
    with contextlib.redirect_stdout(io.StringIO()):
        return ConfigManager(str(RECIPES[rid])).raw_config


@pytest.fixture(scope="module")
def table_of(tmp_path_factory):
    """(recipe or example id, plot id) -> (raw recipe, the table the plot reads), built once by the app's path."""
    built: dict = {}

    def get(rid: str, plot_id: str | None):
        if (rid, plot_id) not in built:
            work = tmp_path_factory.mktemp("figure_texts")
            with contextlib.redirect_stdout(io.StringIO()):
                if rid in GALLERY:
                    raw, found, table = gallery_examples._build(GALLERY[rid], work)
                else:
                    clear_data_analysis_recipe_cache()
                    raw, found = _raw(rid), plot_id
                    orchestrator = DataOrchestrator(RECIPES[rid].parent)
                    keys = orchestrator.compute_data_analysis_recipe_keys(rid)
                    table = orchestrator.materialize_plot_table(rid, plot_id, work, keys=keys)
                built[(rid, plot_id)] = raw, found, table.collect().lazy()
        return built[(rid, plot_id)]

    return get


def faults(figure) -> list:
    """Every text outside the picture, and every pair of texts on each other with at least one that is not a label of the data."""
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    data = {id(t) for axis in figure.axes for t in (*axis.get_xticklabels(), *axis.get_yticklabels(), *axis.texts)}
    texts = [(t, t.get_window_extent(renderer)) for t in figure.findobj(Text) if t.get_visible() and t.get_text().strip()]
    width, height = figure.bbox.width, figure.bbox.height
    found = [f"outside: {t.get_text()[:60]!r}" for t, b in texts if b.x0 < -1 or b.y0 < -1 or b.x1 > width + 1 or b.y1 > height + 1]
    for (a, p), (b, q) in itertools.combinations(texts, 2):
        if (id(a) not in data or id(b) not in data) and min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1:
            found.append(f"on each other: {a.get_text()[:40]!r} and {b.get_text()[:40]!r}")
    return found


def _drawn(table_of, rid, plot_id, size):
    raw, found, table = table_of(rid, plot_id)
    with contextlib.redirect_stdout(io.StringIO()):
        return (PlotEngines().render(table, raw, found) + theme(figure_size=SIZES[size], dpi=100)).draw()


FIGURES = [(rid, pid) for rid in sorted(RECIPES) for pid in plot_entries(_raw(rid))] + [(name, None) for name in sorted(GALLERY)]


def test_figures_are_found():
    assert len(GALLERY) >= 30 and len([f for f in FIGURES if f[1]]) >= 30


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("rid,plot_id", FIGURES, ids=[f"{r}-{p}" if p else r for r, p in FIGURES])
def test_no_text_is_outside_the_picture_or_on_another(table_of, rid, plot_id, size):
    found = faults(_drawn(table_of, rid, plot_id, size))
    if (rid, plot_id, size) in KNOWN:
        assert found, "this figure has no fault any more: take it out of KNOWN"
    else:
        assert not found


def test_the_virulence_figure_is_readable_in_a_narrow_window(table_of):
    """No text on any other, the numbers in the cells and the gene names included, and the columns have room."""
    figure = _drawn(table_of, "1_test_data_ST22_dummy", "virulence_by_sequence_type", "450x440")
    figure.canvas.draw()
    renderer = figure.canvas.get_renderer()
    boxes = [t.get_window_extent(renderer) for t in figure.findobj(Text) if t.get_visible() and t.get_text().strip()]
    assert not [1 for p, q in itertools.combinations(boxes, 2) if min(p.x1, q.x1) - max(p.x0, q.x0) > 1 and min(p.y1, q.y1) - max(p.y0, q.y0) > 1]
    genes = max(figure.axes, key=lambda a: a.get_window_extent(renderer).width).get_window_extent(renderer)
    assert genes.width > 150 and genes.height > 200


@pytest.mark.parametrize("rid", sorted(RECIPES))
def test_only_the_listed_short_words_are_written_under_a_title(rid):
    """A plot's caption or subtitle is the listed one, or there is none."""
    said = {}
    for plot_id, entry in plot_entries(_raw(rid)).items():
        for layer in entry.get("layers") or []:
            params = layer.get("params") or {}
            for key in ("subtitle", "caption"):
                if key in params:
                    said.setdefault((rid, plot_id), []).append(params[key])
    assert said == {k: [v] for k, v in IN_THE_PICTURE.items() if k[0] == rid}


@pytest.mark.parametrize("rid", sorted(RECIPES))
def test_the_listed_sentences_stand_beside_each_figure(rid):
    said = {}
    for plot_id, entry in plot_entries(_raw(rid)).items():
        caption = [entry["figure_caption"]] if entry.get("figure_caption") else []
        if caption or entry.get("figure_remarks"):
            said[(rid, plot_id)] = caption + list(entry.get("figure_remarks") or [])
    assert said == {k: v for k, v in BESIDE_THE_PICTURE.items() if k[0] == rid}


def test_the_limits_written_beside_the_figures_are_those_of_the_steps():
    """The figure texts are typed: the numbers in them are read from the steps that apply them, so that one cannot change without the other."""
    folder = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy"
    raw = _raw("1_test_data_ST22_dummy")
    entries = plot_entries(raw)
    for tool, plots in (("ResFinder", ("amr_heatmap", "disinfectant_heatmap", "resfinder_by_sequence_type")),
                        ("PlasmidFinder", ("plasmid_by_country",))):
        steps = (folder / "wrangling" / f"{tool}_wrangling_tier1.yaml").read_text()
        identity, overlap = re.search(r"pl\.col\('identity'\) > (\d+)\) & \(pl\.col\('overlap'\) > (\d+)\)", steps).groups()
        sentence = f"Reported: the hit passes the limits (identity above {identity}, overlap above {overlap}) and no step removed it."
        for plot_id in plots:
            assert sentence in entries[plot_id]["figure_remarks"], f"{plot_id}: {sentence}"
    categories = re.search(r"pl\.col\('categories_per_sample'\) >= (\d+)", (folder / "wrangling" / "one_row_per_sample.yaml").read_text()).group(1)
    for plot_id in ("predicted_mdr_by_country", "predicted_mdr_by_source"):
        assert f"{categories}+ antimicrobial categories" in IN_THE_PICTURE[("1_test_data_ST22_dummy", plot_id)]


# plot id -> (legend title, the colour of each group)
LEGENDS = {
    "missing_alleles_categories": ("Missing alleles", {"0-10": "#2e9e5b", "11-20": "#a8d672", "21-30": "#f28e2b", "31+": "#d62828"}),
    "pct_typed": ("Typed", {"95 % or more": "#2e9e5b", "90 to under 95 %": "#f28e2b", "under 90 %": "#d62828"}),
    "hamming_scatter": ("Hamming distance", {"7 or less": "#d62828", "more than 7": "#345beb"}),
}


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("plot_id", LEGENDS)
def test_the_colours_of_the_cgmlst_figures_are_in_a_legend(table_of, plot_id, size):
    """Item 544: each colour is named in a legend inside the picture, with the colour it has in the figure."""
    figure = _drawn(table_of, "cgmlst_hamming", plot_id, size)
    figure.canvas.draw()
    # the words of the legend boxes only: the same words may stand on an axis
    written = [t.get_text() for box in figure.findobj(AnchoredOffsetbox) for t in box.findobj(Text) if t.get_visible()]
    title, colours = LEGENDS[plot_id]
    raw, found, table = table_of("cgmlst_hamming", plot_id)
    with contextlib.redirect_stdout(io.StringIO()):
        plot = PlotEngines().render(table, raw, found)
        plot._build()
    aesthetic = "color" if plot_id == "hamming_scatter" else "fill"
    scale = plot.scales.get_scales(aesthetic)
    groups = list(colours)
    assert title in written
    assert [g for g in written if g in colours] == groups
    assert dict(zip(groups, scale.map(groups))) == colours
    assert set(plot.layers[0].data[aesthetic]) == set(colours.values())
