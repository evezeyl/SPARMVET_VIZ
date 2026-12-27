"""The three figures of the shipped recipe `figshare_integration` equal a count made HERE from its three data files, not by the recipe: as opened and after removals in the audit.

Figure A: the tests with a clinical cut-off, each counted once, by antibiotic and result; n beside the antibiotic counts every result, NI included.
Figures B and C: the samples of each host with at least one reported gene of a family (class), out of the tested samples of the host; plasmid replicons are not counted.

The uses that "Do not do" of the guide forbids are tried too: each one gives a figure that differs from the count, and the way the guide says instead gives the count.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_figshare_figures_equal_the_data.py -q
"""
import contextlib
import io
import re
import shutil
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401
import yaml
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.shared.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from utils.recipe_graph import build_graph
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RID = "figshare_integration"
DATA = ROOT / "libs/transformer/tests/data"
FILES = {"fg_phenotypes": "fg_phenotypes.tsv", "fg_genotypes": "fg_genotypes.tsv", "metadata_schema": "fg_metadata.tsv"}
GUIDE = RECIPES / f"{RID}_readme.md"
FIGURES = ("plot_a_phenotype_bar", "plot_b_genotype_bar", "plot_c_resistance_class")
A, B, C = FIGURES
col = pl.col


# -- the count, from the data files --------------------------------------------------------------------------------------------

def read(path: Path) -> pl.DataFrame:
    """A file as the recipe reads it: all text, spaces and tabs at the start and end removed, the text NA of a family or class read as missing."""
    frame = pl.read_csv(path, separator="\t", infer_schema_length=0).with_columns(pl.all().str.strip_chars(" \t"))
    for name in ("gene_name_family", "resistance_class", "gene_identifier"):
        if name in frame.columns:
            frame = frame.with_columns(pl.when(col(name) != "NA").then(col(name)).alias(name))
    return frame


DATA_TABLES = {table: read(DATA / name) for table, name in FILES.items()}
P, G, M = DATA_TABLES["fg_phenotypes"], DATA_TABLES["fg_genotypes"], DATA_TABLES["metadata_schema"]
HOST = dict(M.select("sample_id", "host_animal_common").iter_rows())


def count_a(tests: pl.DataFrame) -> dict:
    """{(antibiotic, result): (tests with that result, all tests of the antibiotic)} of the results with a clinical cut-off."""
    clinical = [(a, r) for a, b, r in tests.select("mic_id", "breakpoint", "phenotype").iter_rows() if b == "clsi"]
    total: dict = {}
    for antibiotic, _ in clinical:
        total[antibiotic] = total.get(antibiotic, 0) + 1
    out: dict = {}
    for antibiotic, result in clinical:
        out[(antibiotic, result)] = (out.get((antibiotic, result), (0, 0))[0] + 1, total[antibiotic])
    return out


def count_genes(tests: pl.DataFrame, genes: pl.DataFrame, column: str, unnamed: str) -> dict:
    """{(host, family or class): (tested samples of the host with at least one such gene, tested samples of the host)}."""
    tested = set(tests["sample_id"])
    n: dict = {}
    for sample in tested:
        n[HOST.get(sample)] = n.get(HOST.get(sample), 0) + 1
    hits = {(s, value or unnamed) for s, kind, value in genes.select("sample_id", "gene_type", column).iter_rows() if s in tested and kind != "plasmid"}
    with_hit: dict = {}
    for sample, value in hits:
        key = (HOST.get(sample), value)
        with_hit[key] = with_hit.get(key, 0) + 1
    return {key: (number, n[key[0]]) for key, number in with_hit.items()}


def counts(tests: pl.DataFrame = P, genes: pl.DataFrame = G) -> dict:
    return {A: count_a(tests), B: count_genes(tests, genes, "gene_name_family", "family not stated"), C: count_genes(tests, genes, "resistance_class", "class not stated")}


def drawn(figure: str, table: pl.DataFrame) -> dict:
    """What a figure table of the recipe says, in the form of the counts above."""
    if figure == A:
        out = {}
        for antibiotic, result, tests, label in table.select("mic_id", col("test_result").cast(pl.String), "tests", "antibiotic_n").iter_rows():
            n = int(re.fullmatch(rf"{re.escape(antibiotic)} \(n=(\d+)\)", label).group(1))
            out[(antibiotic, result)] = (tests, n)
        return out
    out = {}
    for host, hit, with_, of, percent, shown in table.select("host_animal_common", "hit", "samples_with", "samples_of_host", "percent", "shown").iter_rows():
        assert shown == f"{with_}/{of}" and percent == pytest.approx(100 * with_ / of)
        out[(host, hit)] = (with_, of)
    return out


# -- the figures of the recipe -------------------------------------------------------------------------------------------------

class App:
    def __init__(self, work: Path, folder: Path = RECIPES, **options):
        with contextlib.redirect_stdout(io.StringIO()):
            self.orchestrator = DataOrchestrator(folder, **options)
            loaded = load_data_analysis_recipe(folder / f"{RID}.yaml")
            self.plans = compose_plan_book(self.orchestrator, RID, loaded, build_graph(loaded.raw))
        self.work, self.number = work, 0

    def figures(self, *steps) -> dict:
        """What the three figures say after the audit steps (`(place, column, operator, value)` each)."""
        nodes = [make_audit_step("filter_row", {"column": c, "op": o, "value": v, "na": "keep"}, reason="test", place=p, started_from=f"subtab_{A}") for p, c, o, v in steps]
        self.number += 1
        with contextlib.redirect_stdout(io.StringIO()):
            if not nodes:
                keys = self.orchestrator.compute_data_analysis_recipe_keys(RID)
                tables = {f: self.orchestrator.materialize_plot_table(RID, f, self.work / f"plain_{self.number}" / f, keys=keys).collect() for f in FIGURES}
            else:
                run = PlaceAudit(self.orchestrator, self.work / "original", self.work / f"audit_{self.number}").run_of(RID, nodes, self.plans)
                tables = {}
                for figure in FIGURES:
                    table = run.plot_table(figure)
                    tables[figure] = (run.original_plot_lazy(figure) if table is None else table).collect()
        return {figure: drawn(figure, table) for figure, table in tables.items()}


@pytest.fixture(scope="module")
def app(tmp_path_factory) -> App:
    return App(tmp_path_factory.mktemp("figshare"))


def test_without_a_step_the_figures_equal_the_count(app):
    assert app.figures() == counts()


SAMPLE = "e87003f65a020ebb3c47265141b6b683"     # a cat with results of both kinds and with genes
GENE = "mdf(A)"
HOSTNAME = "turkey"


def test_a_sample_removed_at_both_file_tables_leaves_every_figure(app):
    out = app.figures(("T1:fg_phenotypes", "sample_id", "ne", SAMPLE), ("T1:fg_genotypes", "sample_id", "ne", SAMPLE))
    expected = counts(P.filter(col("sample_id") != SAMPLE), G.filter(col("sample_id") != SAMPLE))
    assert out == expected
    assert all(expected[f] != counts()[f] for f in FIGURES), "the removal changes every figure, so it can be seen"


def test_a_gene_removed_at_the_gene_file_table_keeps_the_sample_in_n(app):
    out = app.figures(("T1:fg_genotypes", "gene", "ne", GENE))
    expected = counts(genes=G.filter(col("gene") != GENE))
    assert out == expected and expected[B] != counts()[B]
    assert {k: v[1] for k, v in expected[B].items()} == {k: counts()[B][k][1] for k in expected[B]}


def test_a_host_removed_at_both_joined_tables_leaves_every_figure(app):
    out = app.figures(("T1:tests_by_sample", "host_animal_common", "ne", HOSTNAME), ("T1:genes_by_sample", "host_animal_common", "ne", HOSTNAME))
    gone = [s for s, h in HOST.items() if h == HOSTNAME]
    assert gone
    assert out == counts(P.filter(~col("sample_id").is_in(gone)), G.filter(~col("sample_id").is_in(gone)))


# -- the uses the guide forbids ------------------------------------------------------------------------------------------------

def test_a_sample_removed_at_one_joined_table_only_stays_in_the_other_figures(app):
    out = app.figures(("T1:tests_by_sample", "sample_id", "ne", SAMPLE))
    assert out[A] == counts(P.filter(col("sample_id") != SAMPLE))[A]
    assert out[B] == counts()[B] and out[C] == counts()[C]


def test_genes_removed_by_a_condition_on_the_joined_gene_table_take_samples_out_of_n(app):
    out = app.figures(("T1:genes_by_sample", "gene_name_family", "eq", "tet"))
    true_n = {host: n for (host, _), (_, n) in counts()[B].items()}
    shown_n = {host: n for (host, _), (_, n) in out[B].items()}
    assert any(shown_n[host] < true_n[host] for host in shown_n), (shown_n, true_n)


def test_a_kind_of_result_removed_from_the_counted_table_stays_in_n(app):
    out = app.figures(("T2:results_per_antibiotic", "test_result", "ne", "NI"))
    assert out[A] == {k: v for k, v in counts()[A].items() if k[1] != "NI"}, "n still counts the NI tests"
    right = app.figures(("T1:tests_by_sample", "test_result", "ne", "NI"))
    assert right[A] == counts(P.filter(col("phenotype") != "NI"))[A] and right[B] == counts()[B] and right[C] == counts()[C]


def test_small_counts_removed_from_a_counted_gene_table_leave_an_empty_tile(app):
    out = app.figures(("T2:family_by_host", "samples_with", "ge", 5))
    expected = counts()[B]
    assert out[B] == {k: v for k, v in expected.items() if v[0] >= 5} and len(out[B]) < len(expected)


def test_a_sample_removed_at_the_gene_file_table_only_stays_in_every_n_and_in_the_antibiotic_figure(app):
    out = app.figures(("T1:fg_genotypes", "sample_id", "ne", SAMPLE))
    assert out == counts(genes=G.filter(col("sample_id") != SAMPLE))
    assert out[A] == counts()[A] and out[B] != counts()[B]
    assert all(out[B][key][1] == counts()[B][key][1] for key in out[B]), "the sample stays in n"


@pytest.mark.parametrize("column, file_column, value", [("test_result", "phenotype", "R"), ("mic_id", "mic_id", "ampicillin")])
def test_a_result_filter_changes_the_gene_figures_at_the_test_file_table_and_not_at_the_table_of_tests(app, column, file_column, value):
    kept = P.filter(col(file_column) == value)
    at_file = app.figures(("T1:fg_phenotypes", column, "eq", value))
    assert at_file == counts(kept), "n of the gene figures counts only the samples that keep a test"
    assert sum(n for _, n in set((key[0], v[1]) for key, v in at_file[B].items())) < len(HOST)
    at_table = app.figures(("T1:tests_by_sample", column, "eq", value))
    assert at_table[A] == counts(kept)[A]
    assert at_table[B] == counts()[B] and at_table[C] == counts()[C]


# -- what a sample with no line in a file does ------------------------------------------------------------------------------------

def test_a_sample_with_no_test_is_not_in_n_and_one_with_no_gene_line_is(tmp_path):
    no_test, no_gene = SAMPLE, "1d78369696b6699720537c43b5cefebb"
    folder = tmp_path / "recipes"
    shutil.copytree(RECIPES / RID, folder / RID)
    shutil.copy(RECIPES / f"{RID}.yaml", folder)
    tests, genes = P.filter(col("sample_id") != no_test), G.filter(col("sample_id") != no_gene)
    changed = {"fg_phenotypes": tests, "fg_genotypes": genes}
    lines = [f"recipe_id: {RID}", "tables:"]
    for table, name in FILES.items():
        path = folder / name
        if table in changed:
            pl.read_csv(DATA / name, separator="\t", infer_schema_length=0).filter(col("sample_id") != (no_test if table == "fg_phenotypes" else no_gene)).write_csv(path, separator="\t")
        else:
            shutil.copy(DATA / name, path)
        lines += [f"  {table}:", f"    path: {name}"]
    (folder / f"{RID}.data.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    out = App(tmp_path / "work", folder, allowed_data_folders=[tmp_path]).figures()
    assert out == counts(tests, genes)


# -- what the figures say about themselves ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("figure, words", [(B, "Empty tile: no sample of this host has a reported gene of this family"),
                                           (C, "Empty tile: no sample of this host has a reported gene of this class")])
def test_the_figure_says_beside_the_picture_what_its_mark_means(figure, words):
    plot = yaml.safe_load((RECIPES / RID / "plots" / f"{figure}.yaml").read_text(encoding="utf-8"))
    assert plot["figure_remarks"] == [words]


def test_the_abbreviation_of_the_antibiotic_figure_stays_in_the_picture():
    plot = yaml.safe_load((RECIPES / RID / "plots" / f"{A}.yaml").read_text(encoding="utf-8"))
    [labs] = [layer["params"] for layer in plot["layers"] if layer["name"] == "plotnine_labs"]
    assert labs["subtitle"] == "NI = not interpretable"


# -- the numbers the guide gives for the example data --------------------------------------------------------------------------

def test_the_numbers_of_the_guide_are_those_of_the_example_data():
    text = GUIDE.read_text(encoding="utf-8")
    clinical = P.filter(col("breakpoint") == "clsi")
    iq_only = set(P["mic_id"]) - set(clinical["mic_id"])
    samples_without = set(P["sample_id"]) - set(clinical["sample_id"])
    doxy = clinical.filter(col("mic_id") == "doxycycline")
    resistant, readable = doxy.filter(col("phenotype") == "R").height, doxy.filter(col("phenotype") != "NI").height
    assert f"{len(iq_only)} antibiotics have only \"iq\" results" in text
    assert f"{len(samples_without)} of the {P['sample_id'].n_unique()} samples have no result with a clinical cut-off" in text
    assert f"{resistant} resistant is {resistant / doxy.height:.0%} of all {doxy.height} tests, but {resistant / readable:.0%} of the {readable}".replace("%", " %") in text
    assert f"the smallest n is {min(n for _, n in count_a(P).values())}" in text


def test_the_hosts_the_guide_names_behind_each_bar_are_those_of_the_data():
    text = GUIDE.read_text(encoding="utf-8")
    behind: dict = {}
    for sample, antibiotic, breakpoint in P.select("sample_id", "mic_id", "breakpoint").iter_rows():
        if breakpoint == "clsi":
            behind.setdefault(antibiotic, set()).add(HOST[sample])
    rows: dict = {}
    for antibiotic, hosts in behind.items():
        rows.setdefault(", ".join(sorted(hosts)), []).append(antibiotic)
    for hosts, antibiotics in rows.items():
        assert f"| {hosts} | {', '.join(sorted(antibiotics))} |" in text, hosts
    assert not any("swine" in hosts for hosts in behind.values())
    swine = sum(1 for host in HOST.values() if host == "swine")
    assert f"none of its {swine} samples is in this figure" in text


def test_the_rows_the_guide_calls_near_100_percent_are_those_and_leaf_rust_is_what_the_file_holds():
    text = GUIDE.read_text(encoding="utf-8")
    for figure, named in ((B, {"MFS", "ampC"}), (C, {"MULTI-DRUG", "beta-lactam"})):
        shares: dict = {}
        for (_, hit), (with_, of) in counts()[figure].items():
            shares.setdefault(hit, []).append(with_ / of)
        assert {hit for hit, values in shares.items() if len(values) == len(set(HOST.values())) and min(values) > 0.9} == named
        assert all(name in text for name in named)
    for gene in ("mdf(A)", "blaEC"):
        rows = G.filter(col("gene") == gene)
        assert set(rows["gene_type"]) == {"chromosome"} and f"{rows['sample_id'].n_unique()} of the 980 samples" in text
    [leaf] = G.filter(col("resistance_class") == "LEAF RUST").select("gene", "sample_id").rows()
    assert leaf[0] == "rph" and HOST[leaf[1]] == "dog" and "one line, one dog sample, gene `rph`" in text
