"""What every shipped plot draws: the column of each aesthetic, the columns it is split into panels by, and the title, written here by hand.

A stored picture says that a figure changed. It does not say which column is right. A plot coloured by another column, or with another title, is a figure
that says something else: the change must be written here too, where a reader of the diff sees the old and the new column. A new plot is listed here.
The aesthetics written inside a layer are named with the layer.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shipped_plots_state_their_columns.py -q
"""
import contextlib
import io
import subprocess
from pathlib import Path

from utils.config_loader import ConfigManager
from utils.recipe_tiers import plot_entries

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ("testing/recipes", "testing/recipes/retest")


def _recipes() -> dict[str, Path]:
    """{name: file} of every recipe that git tracks (a private, git-excluded recipe is never read) and of every Gallery example."""
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "testing/recipes/*.yaml", "assets/gallery_data/*/data_analysis_recipe.yaml"],
                         capture_output=True, text=True, check=True).stdout.split()
    found = {}
    for path in map(Path, out):
        if path.name == "data_analysis_recipe.yaml":
            found[path.parent.name] = path
        elif path.parent.as_posix() in FOLDERS and not path.name.endswith(".data.yaml"):
            found[path.stem] = path
    return found


def _says(spec: dict) -> tuple[str, str]:
    """(aesthetics and panel columns, title) of one plot entry."""
    said = [" ".join(f"{k}={v}" for k, v in sorted((spec.get("mapping") or {}).items()))]
    titles = []
    for layer in spec.get("layers") or []:
        params = layer.get("params") or {}
        inside = params.get("mapping", layer.get("mapping"))
        if isinstance(inside, dict):
            said.append(layer["name"] + ": " + " ".join(f"{k}={v}" for k, v in sorted(inside.items())))
        if "_facet_" in layer["name"]:
            said.append(layer["name"] + ": " + " ".join(f"{k}={params[k]}" for k in ("facets", "rows", "cols") if k in params))
        if layer["name"].endswith("_labs") and "title" in params:
            titles.append(params["title"])
    return " | ".join(part for part in said if part), " / ".join(titles)


EXPECTED = {
    ('area_simple', 'area_simple'): ('x=year y=cumulative_resistant', 'Resistant isolates recorded since 2018'),
    ('bar_grouped', 'bar_grouped'): ('fill=drug_class x=species y=resistance_rate', 'Resistance by species and antibiotic class'),
    ('bar_horizontal', 'bar_horizontal'): ('x=amr_class y=mean_resistance', 'Resistance by antibiotic class'),
    ('bar_simple', 'bar_simple'): ('fill=amr_class x=species', ''),
    ('beeswarm_sina', 'beeswarm_sina'): ('color=species x=species y=mic_value', 'MIC by species (sina plot)'),
    ('boxplot_faceted', 'boxplot_faceted'): ('fill=amr_class x=amr_class y=mic_value | plotnine_facet_wrap: facets=species', ''),
    ('boxplot_simple', 'boxplot_simple'): ('x=amr_class y=mic_value', ''),
    ('bubble', 'bubble'): ('color=species size=pct_resistant x=sample_size y=mean_resistance', ''),
    ('connected_scatter', 'connected_scatter'): ('color=drug_class group=drug_class label=year x=resistance_rate y=consumption_ddd', 'Antibiotic consumption and resistance, labelled by year'),
    ('density_2d_bin', 'density_2d_bin'): ('x=log_mic_drug_a y=log_mic_drug_b', 'Isolate counts, drug A against drug B'),
    ('density_simple', 'density_simple'): ('fill=species x=growth_index', ''),
    ('dumbbell', 'dumbbell'): ('color=year_label group=species x=resistance_rate y=species', 'Resistance, 2015 against 2023'),
    ('ecdf', 'ecdf'): ('color=species x=log2_mic', 'Cumulative distribution of MIC by species'),
    ('error_bar', 'error_bar'): ('color=species x=species y=mean_mic ymax=ci_high ymin=ci_low', 'Mean log2 MIC with 95% confidence interval by species'),
    ('freqpoly', 'freqpoly'): ('color=species x=log2_mic', 'MIC frequency polygon by species'),
    ('heatmap_correlation', 'heatmap_correlation'): ('fill=correlation label=correlation x=var1 y=var2', 'Correlation of the MIC of four drugs'),
    ('histogram_simple', 'histogram_simple'): ('x=mic_value', ''),
    ('jitter_strip', 'jitter_strip'): ('color=species x=species y=resistance_pct', ''),
    ('line_grouped', 'line_grouped'): ('color=species x=year y=mean_resistance', ''),
    ('line_simple', 'line_simple'): ('x=year y=mean_resistance', 'Resistance over time'),
    ('lollipop_advanced', 'lollipop_advanced'): ('x=species y=avg_growth ymax=avg_growth ymin=y_zero', ''),
    ('point_faceted', 'point_faceted'): ('x=date y=growth_index | plotnine_facet_wrap: facets=species', ''),
    ('point_simple', 'point_simple'): ('color=species x=date y=growth_index', ''),
    ('proportion_bar', 'proportion_bar'): ('fill=amr_class x=species y=count', ''),
    ('qq_plot', 'qq_plot'): ('color=species sample=log_mic', 'Q-Q plot of log2 MIC by species'),
    ('ridgeline_advanced', 'ridgeline_advanced'): ('fill=species x=growth_index | modif_facet_grid: rows=species', ''),
    ('scatter_smooth', 'scatter_smooth'): ('color=species x=year y=resistance_rate', 'Resistance trend with a linear fit'),
    ('stacked_area', 'stacked_area'): ('fill=species x=year y=count', 'Isolate counts over time by species (stacked)'),
    ('stacked_bar', 'stacked_bar'): ('fill=amr_class x=species y=count', ''),
    ('step_chart', 'step_chart'): ('color=drug_class x=year y=breakpoint_change', 'Illustrative breakpoint history'),
    ('tile_simple', 'tile_simple'): ('fill=mean_growth_index label=isolates x=species y=amr_class', ''),
    ('violin_boxplot', 'violin_boxplot'): ('fill=species x=species y=mic_value', 'MIC by species (violin and boxplot)'),
    ('violin_faceted', 'violin_faceted'): ('fill=species x=species y=mic_value | plotnine_facet_wrap: facets=amr_class', ''),
    ('violin_simple', 'violin_simple'): ('fill=amr_class x=amr_class y=mic_value', ''),
    ('1_test_data_ST22_dummy', 'qc_reads_horizontal_barplot'): ('fill=proportion_1 x=sample_id y=total_reads', 'Reads Quality & Taxonomy Proportion'),
    ('1_test_data_ST22_dummy', 'assembly_quality_dotplot'): ('fill=metric x=metric y=value | plotnine_facet_wrap: facets=~metric', 'Assembly Quality Metrics (Quast)'),
    ('1_test_data_ST22_dummy', 'predicted_mdr_by_country'): ('fill=predicted_mdr x=group_label y=n_samples', 'Predicted multidrug resistance (from genes) by Country'),
    ('1_test_data_ST22_dummy', 'predicted_mdr_by_source'): ('fill=predicted_mdr x=group_label y=n_samples', 'Predicted multidrug resistance (from genes) by Source'),
    ('1_test_data_ST22_dummy', 'plasmid_by_country'): ('fill=country_label x=plasmid_name y=share_of_samples_pct', 'Samples with each reported plasmid type, by Country'),
    ('1_test_data_ST22_dummy', 'phenotype_genome_length_fragmentation'): ('color=ST x=phenotype_count y=quality_value | plotnine_facet_wrap: facets=~ quality_metric', 'Phenotype Score correlation with Assembly Metrics'),
    ('1_test_data_ST22_dummy', 'amr_heatmap'): ("fill=predicted_phenotype x=gene y=sample_id | modif_facet_grid: cols=['no_hit_column']", 'Antimicrobial resistance genes in each sample, coloured by predicted drug'),
    ('1_test_data_ST22_dummy', 'disinfectant_heatmap'): ("fill=gene_finding x=gene y=sample_id | modif_facet_grid: cols=['no_hit_column']", 'Disinfectant / stress-tolerance genes (DisinFinder)'),
    ('1_test_data_ST22_dummy', 'virulence_bar'): ('fill=Selected_Virulence_Genes x=sample_id y=genes_in_block', 'Virulence genes per sample (APEC/STEC list)'),
    ('1_test_data_ST22_dummy', 'mlst_bar'): ('fill=country x=sequence_type', 'MLST Sequence Type Distribution by Country'),
    ('1_test_data_ST22_dummy', 'year_distribution'): ('fill=country x=year', 'Sample Count by Year (T1 = all years, T2 = 2023–2025 only)'),
    ('1_test_data_ST22_dummy', 'virulence_by_sequence_type'): ("fill=share_of_samples_pct label=tile_count_label x=gene_axis_text y=sequence_type_label | modif_facet_grid: rows=['sequence_type_unknown'] cols=['after_the_genes']", 'Virulence genes by sequence type'),
    ('1_test_data_ST22_dummy', 'resfinder_by_sequence_type'): ("fill=share_of_samples_pct label=tile_count_label x=gene y=sequence_type_label | modif_facet_grid: rows=['sequence_type_unknown'] cols=['category_heading']", 'Antimicrobial resistance genes reported by ResFinder, by sequence type'),
    ('1_test_data_ST22_dummy', 'miaou'): ('fill=source x=source y=value | plotnine_facet_wrap: facets=~metric', '🐱 Miaou — Assembly Metric Distributions by Source'),
    ('1_test_data_ST22_dummy', 'qa_amr_genes_per_sample'): ('fill=country x=n_amr_genes', 'QA: AMR genes per sample'),
    ('1_test_data_ST22_dummy', 'qa_sequence_type_missing'): ('x=ST', 'QA: samples per sequence type'),
    ('1_test_data_ST22_dummy', 'qa_year_label'): ('fill=country x=year_label', 'QA: samples per year (text label)'),
    ('1_test_data_ST22_dummy', 'qa_l50_integer'): ('x=L50', 'QA: samples per L50 (integer column)'),
    ('1_test_data_ST22_dummy', 'qa_facet_by_mapping'): ('facet_by=country fill=year_label x=year_label', 'QA: facet_by written in mapping'),
    ('1_test_data_ST22_dummy', 'qa_fanout_rows_per_sample'): ('x=sample_id y=rows_per_sample', 'QA EXHIBIT: rows per sample after joining two long tables'),
    ('1_test_data_ST22_dummy', 'qa_aggregated_no_key'): ('fill=year_label x=country y=n_samples', 'QA: samples per country and year (aggregated, no sample_id)'),
    ('1_test_data_ST22_dummy', 'qa_population_zscore'): ('x=country y=n50_zscore', 'QA: N50 z-score per sample (depends on all samples)'),
    ('3_test_no_joins', 'sequence_type_counts'): ('x=sequence_type', 'Sequence Type Counts (no join)'),
    ('cgmlst_hamming', 'missing_alleles_categories'): ('fill=category label=n_isolates x=category y=n_isolates', 'Number of isolates per category of missing alleles'),
    ('cgmlst_hamming', 'pct_typed'): ('fill=typed_group x=pct_typed', '% of alleles typed per isolate (relative to scheme size)'),
    ('cgmlst_hamming', 'hamming_scatter'): ('color=distance_group size=n_pairs x=missing_alleles_pair y=hamming', 'Hamming distances'),
    ('figshare_integration', 'plot_a_phenotype_bar'): ('fill=test_result x=antibiotic_n y=tests', 'Test results per antibiotic: clinical cut-off results only'),
    ('figshare_integration', 'plot_b_genotype_bar'): ('fill=percent label=shown x=host_animal_common y=hit', 'Samples with each gene family, by host'),
    ('figshare_integration', 'plot_c_resistance_class'): ('fill=percent label=shown x=host_animal_common y=hit', 'Samples with a gene of each class, by host'),
    ('retest_bad_select_column', 'bad_select_genes_bar'): ('x=gene', ''),
    ('retest_broken_header', 'broken_header_genes_bar'): ('x=gene', ''),
    ('retest_tier2', 'value_by_group'): ('x=group y=value', ''),
    ('retest_tier2', 'samples_per_year'): ('x=year', ''),
    ('retest_top_n_other', 'variants_bar'): ('x=variant_top3', ''),
    ('stress_test_master', 'stress_species_amr'): ('fill=amr_class x=species', 'STRESS TEST: Species x AMR Distribution'),
}


def test_every_shipped_plot_draws_the_columns_and_the_title_written_here():
    found = {}
    for name, path in _recipes().items():
        with contextlib.redirect_stdout(io.StringIO()):
            raw = ConfigManager(str(ROOT / path)).raw_config
        for plot_id, spec in plot_entries(raw).items():
            found[(name, plot_id)] = _says(spec)
    assert sorted(found) == sorted(EXPECTED), "a shipped plot was added or removed: write here what it draws"
    assert {plot: said for plot, said in found.items() if said != EXPECTED[plot]} == {}
