"""
@deps
provides: test:virulence_by_sequence_type
consumes: testing/recipes/1_test_data_ST22_dummy.yaml, app/modules/orchestrator.py (DataOrchestrator.materialize_plot_table)
@end_deps

The demo figure "Virulence genes by sequence type" (decision of 2026-12-21, item 299): a frequency heatmap. A row is a sequence type (ST), a column is one of the
11 virulence genes of the APEC list, the colour is the share (%) of ALL the samples of the ST that carry the gene, the row label holds n and each tile holds the
count. A gene not found in an ST has no tile; the resistance status is not in the figure.

The traps this file holds (each with a number that can be wrong, so each test can fail):
  1. the count is of DIFFERENT samples, never of rows (issue #67: a sample has several virulence rows, and the old table had 476 rows for 42 samples);
  2. the denominator is ALL samples of the ST, also a sample that has no gene of the list (the table the plot reads starts from the typing table, a left join);
  3. n is in the row label (many STs have one or two samples);
  4. a sample whose ST is not determined is a row of its own ("Non Determined"), never dropped.

The data is read by the app's own path: the recipe in a work folder, the files of `testing/data` (a copy, so that a test can change a value).
"""
import shutil
from pathlib import Path

import polars as pl
from plotnine import theme
from app.tests.conftest import own_run_folder
import pytest
import yaml

from app.modules.orchestrator import DataOrchestrator
from utils.config_loader import ConfigManager
from utils.plot_render_recipe import plot_render_recipe
from utils.recipe_tiers import plot_entries
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.checked_plot import plot_name_advices, plot_warnings
from viz_factory.viz_factory import VizFactory

ROOT = Path(__file__).resolve().parents[2]
RECIPE_ID = "1_test_data_ST22_dummy"
PLOT = "virulence_by_sequence_type"
DATA = "1_test_data_ST22_dummy"
VF_FILE = "test_data_VIGAS_VirulenceFinder_20260307_105756.tsv"
APEC_GENES = {"astA", "cvaC", "hlyF", "iroN", "irp2", "iss", "iucC", "iutA", "ompT", "papC", "tsh"}
NO_GENE = "None of the 11 preselected genes reported"# the column of the samples with no listed gene (item 380; words PROVISIONAL)
LONE_ST_SAMPLE = "18156666"           # the only sample of ST 101 in the demo data; it has listed genes


def _build(work: Path, data_root: Path, plot: str = PLOT) -> pl.DataFrame:
    """The table the plot reads, built by the orchestrator from the recipe in `work` and the data under `data_root`."""
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    shutil.copyfile(ROOT / "testing/recipes" / f"{RECIPE_ID}.yaml", work / f"{RECIPE_ID}.yaml")
    shutil.copytree(ROOT / "testing/recipes" / RECIPE_ID, work / RECIPE_ID)
    listing = (ROOT / "testing/recipes" / f"{RECIPE_ID}.data.yaml").read_text(encoding="utf-8")
    listing = listing.replace("path: ../data/", f"path: {data_root}/").replace("path: ../../config/", f"path: {ROOT}/config/")      # the drug table of the resistance figure
    (work / f"{RECIPE_ID}.data.yaml").write_text(listing, encoding="utf-8")
    clear_data_analysis_recipe_cache()
    orch = DataOrchestrator(work)
    keys = orch.compute_data_analysis_recipe_keys(RECIPE_ID)
    return orch.materialize_plot_table(RECIPE_ID, plot, work, keys=keys).collect()


@pytest.fixture(scope="module")
def table(tmp_path_factory):
    yield _build(tmp_path_factory.mktemp("vbst") / "work", ROOT / "testing/data")
    clear_data_analysis_recipe_cache()


RESISTANCE_PLOT = "resfinder_by_sequence_type"


@pytest.fixture(scope="module")
def resistance_table(tmp_path_factory):
    yield _build(tmp_path_factory.mktemp("rbst") / "work", ROOT / "testing/data", RESISTANCE_PLOT)
    clear_data_analysis_recipe_cache()


def _edited(name: str, absent: bool, added_gene: str = ""):
    """The demo with the virulence rows of the lone ST 101 sample changed (absent False: to a gene that is not on the list) or removed (absent True: no row at all).
    `added_gene`: a made-up gene added to the lookup table and to the virulence results of another sample."""
    # inside the project: the app refuses a data file that ends outside the project folder (D-1225), and a temporary folder is outside
    base = own_run_folder(name)
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    shutil.copytree(ROOT / "testing/data/1_test_data_ST22_dummy", base / "data" / DATA)
    path = base / "data" / DATA / VF_FILE
    frame = pl.read_csv(path, separator="\t", infer_schema=False)
    assert frame.filter(pl.col("sample_id") == LONE_ST_SAMPLE).height > 0, "the edit must touch rows (a test of nothing otherwise)"
    gene_column = "virulence_finder_virulencegenes_proteinname"        # the wrangling of the table reads "<gene>: <protein>" from it
    if absent:
        frame = frame.filter(pl.col("sample_id") != LONE_ST_SAMPLE)
    else:
        frame = frame.with_columns(pl.when(pl.col("sample_id") == LONE_ST_SAMPLE).then(pl.lit("zzz:  not on the list")).otherwise(pl.col(gene_column)).alias(gene_column))
    if added_gene:
        carrier = frame.filter(pl.col("sample_id") != LONE_ST_SAMPLE)["sample_id"][0]
        frame = frame.with_columns(pl.when(pl.col("sample_id") == carrier).then(pl.col(gene_column) + pl.lit(f", {added_gene}:  made up")).otherwise(pl.col(gene_column)).alias(gene_column))
        lookup = base / "data" / DATA / "Virulence_genes_APEC" / "Virulence_genes_APEC.tsv"
        genes = pl.read_csv(lookup, separator="\t", infer_schema=False)
        pl.concat([genes, genes.head(1).with_columns(pl.lit(added_gene).alias("Gene_name"))]).write_csv(lookup, separator="\t")
    frame.write_csv(path, separator="\t")
    result = _build(base / "work", base / "data")
    clear_data_analysis_recipe_cache()
    shutil.rmtree(base, ignore_errors=True)
    return result


@pytest.fixture(scope="module")
def table_no_listed_gene():
    """The lone ST 101 sample has virulence rows, none of a gene on the list."""
    return _edited("test_virulence_by_st_unlisted", absent=False)


@pytest.fixture(scope="module")
def table_added_gene():
    """As `table_no_listed_gene`, and a gene that sorts after every other one is added to the lookup table and found in one sample."""
    return _edited("test_virulence_by_st_added", absent=False, added_gene="zzzZ")


@pytest.fixture(scope="module")
def table_no_virulence_row():
    """The lone ST 101 sample has no row in the virulence file at all (the typing file still lists it)."""
    return _edited("test_virulence_by_st_absent", absent=True)


def _filled(frame: pl.DataFrame) -> pl.DataFrame:
    """The tiles of the figure that hold a number: a combination of sequence type and gene that does not exist is an empty cell."""
    return frame.filter(pl.col("samples_with_gene").is_not_null())


def _rows_of(frame: pl.DataFrame, label: str) -> pl.DataFrame:
    return frame.filter(pl.col("sequence_type_label").cast(pl.String) == label)


def test_the_denominators_are_all_the_samples_of_the_demo(table):
    assert table.height == 18 * 12 == 216, "the figure's table holds every sequence type with every column, so that an empty cell is drawn"
    per_st = table.group_by("sequence_type_label").agg(pl.col("samples_in_sequence_type").first().alias("n"), pl.col("samples_in_sequence_type").n_unique().alias("kinds"))
    assert per_st["kinds"].to_list() == [1] * per_st.height, "one n per ST"
    assert per_st.height == 18 and per_st["n"].sum() == 42, "18 sequence types and 42 different samples, the samples of the typing table"


def test_the_count_is_of_different_samples_not_rows(table):
    """The virulence file has 930 rows for 41 samples (issue #67: rows are not samples). The tiles add up to 227 sample-gene pairs and to one tile count
    for each of the 3 samples with no listed gene (98666401: none of its rows is on the list; 84720965: the same; 74956817: no row in the file)."""
    assert table["samples_with_gene"].sum() == 230
    assert table.filter(pl.col("Selected_Virulence_Genes") != NO_GENE)["samples_with_gene"].sum() == 227
    assert (_filled(table)["samples_with_gene"] <= _filled(table)["samples_in_sequence_type"]).all(), "a count above n counts rows (issue #67)"


def test_the_share_is_of_all_the_samples_of_the_st_and_rounded_to_one_decimal(table):
    table = _filled(table)
    expected = (table["samples_with_gene"] * 100 / table["samples_in_sequence_type"]).round(1)
    assert table["share_of_samples_pct"].to_list() == expected.to_list()
    assert table["share_of_samples_pct"].min() == 20.0 and table["share_of_samples_pct"].max() == 100.0


def test_n_is_in_the_row_label_and_the_count_is_the_tile_text(table):
    empty = table.filter(pl.col("samples_with_gene").is_null())
    assert empty.height == 216 - 142 and empty["tile_count_label"].unique().to_list() == [""] and empty["share_of_samples_pct"].null_count() == empty.height, "an empty cell has no number and no colour"
    table = _filled(table)
    assert table.height == 142, "one filled tile per ST and gene that was found"
    for row in table.iter_rows(named=True):
        assert str(row["sequence_type_label"]).endswith(f" (n={row['samples_in_sequence_type']})")
        assert row["tile_count_label"] == str(row["samples_with_gene"])
    assert set(table["Selected_Virulence_Genes"].unique().to_list()) == APEC_GENES | {NO_GENE}, "the 11 genes of the list and the column of no listed gene"
    without = table.filter(pl.col("Selected_Virulence_Genes") == NO_GENE)
    assert sorted((str(label), n) for label, n in without.select("sequence_type_label", "samples_with_gene").rows()) == [("131 (n=4)", 1), ("141 (n=1)", 1), ("Non Determined (n=2)", 1)]


# Pinned tiles. The values were computed WITHOUT the recipe, from the raw files of the demo: the typing file (MLST, Sequence Type, one ST per sample),
# the VirulenceFinder file (the gene is the text before the colon of virulence_finder_virulencegenes_proteinname; a sample counts once per gene, however many
# rows it has) and the APEC gene list (11 genes). Count of different samples per ST and gene, share = count * 100 / n of ALL samples of the ST.
# A tile at 75 %, one at 50 %, two at 25 %, and the "Non Determined" row (the two samples whose ST is "-" in the typing file).
PINNED_TILES = [
    # (row label, gene, samples_with_gene, samples_in_sequence_type, share_of_samples_pct)
    ("95 (n=4)", "papC", 3, 4, 75.0),
    ("88 (n=2)", "hlyF", 1, 2, 50.0),
    ("Non Determined (n=2)", "astA", 1, 2, 50.0),
    ("131 (n=4)", "cvaC", 1, 4, 25.0),
    ("95 (n=4)", "cvaC", 1, 4, 25.0),
]


@pytest.mark.parametrize("label, gene, count, n, share", PINNED_TILES)
def test_pinned_tiles_equal_the_raw_file_counts(table, label, gene, count, n, share):
    tile = _filled(_rows_of(table, label)).filter(pl.col("Selected_Virulence_Genes") == gene)
    assert tile.height == 1, f"one tile for {label} and {gene}"
    row = tile.row(0, named=True)
    assert row["samples_with_gene"] == count
    assert row["samples_in_sequence_type"] == n
    assert row["share_of_samples_pct"] == share
    assert row["tile_count_label"] == str(count)


def test_a_sample_with_no_determined_st_is_a_row_not_a_dropped_sample(table):
    rows = _filled(_rows_of(table, "Non Determined (n=2)"))
    assert rows.height > 0 and rows["samples_in_sequence_type"].unique().to_list() == [2]
    assert "papC" not in rows["Selected_Virulence_Genes"].to_list(), "no sample of the unknown ST carries papC: no tile"


def test_the_resistance_status_is_not_in_the_figure(table):
    assert "status" not in table.columns and "phenotype" not in table.columns


def test_the_row_of_the_unknown_st_is_first_and_the_types_above_it_go_by_size(table):
    """Item 408. The first row is drawn at the bottom. 'Non Determined' is a value written by the MLST table: if the example data
    no longer holds it, this test fails, so that the row cannot silently move back among the sequence types."""
    rows = [(str(label).rsplit(" (n=", 1)[0], n) for label, n in table.select("sequence_type_label", "samples_in_sequence_type").unique(maintain_order=True).rows()]
    assert rows[0][0] == "Non Determined"
    known = [(n, st) for st, n in rows[1:]]
    assert known == sorted(known), "ascending n, then the name, so that the largest ST is drawn at the top"
    assert rows[0][1] > known[0][0], "the unknown row is at the bottom although it is not the smallest"
    assert "sequence_type_is_known" not in table.columns


def test_the_unknown_st_is_the_bottom_row_of_the_drawn_figure(table):
    figure = _draw(table)
    panel = min((a for a in figure.axes if a.get_xticklabels()), key=lambda a: a.get_position().x0)
    lowest = min(panel.get_yticklabels(), key=lambda t: t.get_window_extent().y0)
    assert lowest.get_text().startswith("Non Determined (n=")


def _row_panels(frame: pl.DataFrame, plot: str) -> list:
    """The row names of each panel of rows of the drawn figure, from the top panel to the bottom one."""
    panels = sorted((a for a in _draw(frame, plot).axes if any(t.get_text() for t in a.get_yticklabels())), key=lambda a: -a.get_position().y0)
    return [[t.get_text() for t in a.get_yticklabels()] for a in panels]


@pytest.mark.parametrize("fixture,plot", [("table", PLOT), ("resistance_table", RESISTANCE_PLOT)])
def test_the_row_of_the_unknown_st_has_a_panel_of_its_own_under_the_types(request, fixture, plot):
    """D-1809: at the bottom AND set apart; every other row stays together, in the same order."""
    frame = request.getfixturevalue(fixture)
    panels = _row_panels(frame, plot)
    assert len(panels) == 2
    above, below = panels
    assert below == ["Non Determined (n=2)"]
    in_table = [str(label) for label in frame["sequence_type_label"].unique(maintain_order=True)]
    assert above == in_table[1:]


@pytest.mark.parametrize("fixture,plot", [("table", PLOT), ("resistance_table", RESISTANCE_PLOT)])
def test_without_an_unknown_st_the_figure_has_one_panel_of_rows(request, fixture, plot):
    frame = request.getfixturevalue(fixture).filter(pl.col("sequence_type") != "Non Determined")
    panels = _row_panels(frame, plot)
    assert len(panels) == 1 and not [label for label in panels[0] if label.startswith("Non Determined")]


def test_a_sample_with_no_gene_of_the_list_stays_in_the_denominator(table_no_listed_gene, table):
    """The lone ST 101 sample has no listed gene. Its ST keeps n=1 and a row says so; the 42 samples stay the denominators (an inner join would give 41)."""
    rows = _filled(_rows_of(table_no_listed_gene, "101 (n=1)"))
    assert rows.height == 1
    assert rows["Selected_Virulence_Genes"].to_list() == [NO_GENE] and rows["samples_with_gene"].to_list() == [1] and rows["share_of_samples_pct"].to_list() == [100.0]
    per_st = table_no_listed_gene.group_by("sequence_type_label").agg(pl.col("samples_in_sequence_type").first().alias("n"))
    assert per_st["n"].sum() == 42
    assert NO_GENE not in _filled(_rows_of(table, "101 (n=1)"))["Selected_Virulence_Genes"].to_list(), "in the shipped data the sample of ST 101 has listed genes"
    assert table_no_listed_gene["samples_with_gene"].sum() == 230 - _filled(_rows_of(table, "101 (n=1)")).height + 1


def test_a_sample_with_no_virulence_row_at_all_stays_in_the_denominator(table_no_virulence_row):
    """The first join must keep the samples of the typing table: a sample the virulence file does not list is a sample with no listed gene, not a missing sample."""
    rows = _filled(_rows_of(table_no_virulence_row, "101 (n=1)"))
    assert rows["Selected_Virulence_Genes"].to_list() == [NO_GENE] and rows["samples_in_sequence_type"].to_list() == [1]
    assert table_no_virulence_row.group_by("sequence_type_label").agg(pl.col("samples_in_sequence_type").first().alias("n"))["n"].sum() == 42


def test_the_demo_recipe_has_no_old_virulence_variants_plot():
    text = (ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml").read_text(encoding="utf-8")
    assert "virulence_variants" not in text and "virulence_by_sequence_type" in text
    assert not (ROOT / "testing/recipes/1_test_data_ST22_dummy/plots/integration_plot.yaml").exists()


# -- the words of the column (items 355, 380) ---------------------------------------------------------------------------

def test_the_column_name_says_the_length_of_the_gene_list_and_every_text_that_names_it_agrees():
    """The name holds a number: it must be the number of genes of the list the recipe reads, in the step that writes it and in every text that repeats it."""
    genes = pl.read_csv(ROOT / "testing/data" / DATA / "Virulence_genes_APEC/Virulence_genes_APEC.tsv", separator="\t")["Gene_name"].drop_nulls().unique()
    name = f"None of the {genes.len()} preselected genes reported"
    folder = ROOT / "testing/recipes" / RECIPE_ID
    steps = yaml.safe_load((folder / "wrangling/Virulence_by_ST_tier2.yaml").read_text(encoding="utf-8"))["steps"]
    assert [s["value"] for s in steps if s["action"] == "polars_fill_null"] == [name]
    recipe_text = (ROOT / "testing/recipes" / f"{RECIPE_ID}.yaml").read_text(encoding="utf-8")
    start = name.removesuffix(" reported")     # the axis text breaks the start of the name in three lines; the last word stays on the third line
    assert f"str.replace('{start}', 'None of the {genes.len()}\\npreselected\\ngenes', literal=True)" in recipe_text, "the axis text writes the same name on three lines"
    plot = yaml.safe_load((folder / f"plots/{PLOT}.yaml").read_text(encoding="utf-8"))
    words = f'"{name}" is not a gene: the sample has no reported result for a listed gene.'
    assert words in plot["figure_remarks"] and words in plot["description"]
    guide = (ROOT / "testing/recipes" / f"{RECIPE_ID}_guide.md").read_text(encoding="utf-8")
    assert guide.count(f"`{name}`") == 2 and "(no listed gene)" not in guide


def test_the_axis_writes_the_long_name_on_three_lines_and_nothing_is_told_about_labels(table_no_listed_gene):
    """The column with no listed gene is read on the axis as three lines; every gene is written as the data writes it; the plot engine has nothing to say about labels."""
    raw = ConfigManager(str(ROOT / "testing/recipes" / f"{RECIPE_ID}.yaml")).raw_config
    plot = VizFactory().render(table_no_listed_gene.lazy(), plot_render_recipe(raw, PLOT, plot_entries(raw)[PLOT]), PLOT)
    assert not [w.problem for w in plot_warnings(plot) if "but the data writes" in w.problem]
    assert plot_name_advices(plot) == []
    figure = plot.draw()
    written = [t.get_text() for axis in figure.axes for t in axis.get_xticklabels()]
    assert NO_GENE.replace(" preselected genes", "\npreselected\ngenes") in written and NO_GENE not in written
    assert set(table_no_listed_gene["Selected_Virulence_Genes"].drop_nulls().to_list()) - {NO_GENE} <= set(written)


def test_no_gene_of_the_list_or_of_the_data_can_be_taken_for_the_column_name():
    """Only a gene of the list reaches the column of genes, and no gene name holds a space."""
    listed = pl.read_csv(ROOT / "testing/data" / DATA / "Virulence_genes_APEC/Virulence_genes_APEC.tsv", separator="\t")["Gene_name"].drop_nulls().to_list()
    found = pl.read_csv(ROOT / "testing/data" / DATA / VF_FILE, separator="\t", infer_schema_length=0)["virulence_finder_virulencegenes_proteinname"]
    names = found.str.split(",").explode().str.split(":").list.first().str.strip_chars().drop_nulls().unique().to_list()
    assert NO_GENE not in [*listed, *names]
    assert not [g for g in [*listed, *names] if " " in g]


def _draw(frame: pl.DataFrame, plot: str = PLOT):
    raw = ConfigManager(str(ROOT / "testing/recipes" / f"{RECIPE_ID}.yaml")).raw_config
    recipe = plot_render_recipe(raw, plot, plot_entries(raw)[plot])
    figure = (VizFactory().render(frame.lazy(), recipe, plot) + theme(figure_size=(8, 5), dpi=100)).draw()
    figure.canvas.draw()
    return figure


def _columns_drawn(frame: pl.DataFrame) -> list:
    """The gene axis of the figure, one list of labels per panel, the panels from left to right."""
    panels = sorted((a for a in _draw(frame).axes if a.get_xticklabels()), key=lambda a: a.get_position().x0)
    return [[t.get_text() for t in a.get_xticklabels()] for a in panels]


def test_the_column_of_no_listed_gene_is_right_of_every_gene_and_a_gene_added_to_the_list_appears(table_added_gene):
    """Item 380. The added gene sorts after every other name, so an order by alphabet cannot put the column last by chance."""
    genes, last = _columns_drawn(table_added_gene)
    assert genes == sorted(APEC_GENES, key=str) + ["zzzZ"]
    assert [" ".join(label.split()) for label in last] == [NO_GENE]


def test_without_that_column_the_figure_has_the_genes_alone():
    """The demo data has samples with no listed gene, so the case where every sample has one is a small made-up table of the columns the figure reads."""
    frame = pl.DataFrame({
        "sequence_type_label": ["1 (n=2)", "1 (n=2)", "2 (n=1)"],
        "Selected_Virulence_Genes": ["papC", "astA", "papC"],
        "gene_axis_text": ["papC", "astA", "papC"],
        "share_of_samples_pct": [50.0, 100.0, 100.0],
        "tile_count_label": ["1", "2", "1"],
        "after_the_genes": [0, 0, 0],
        "sequence_type_unknown": [0, 0, 0],
    }, schema_overrides={"sequence_type_label": pl.Categorical, "after_the_genes": pl.Int8, "sequence_type_unknown": pl.Int8})
    assert _columns_drawn(frame) == [["astA", "papC"]]
