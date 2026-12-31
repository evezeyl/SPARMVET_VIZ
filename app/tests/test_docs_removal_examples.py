"""D-2043: the five cases of the page `docs/user_guide/figures_after_a_removal.qmd` (a figure that says something false after a removal in the audit, and how the
recipe is corrected) are run here, so that the page cannot say what the app does not do.

Each audit step of the page is run on both example recipes through the app's own audit path. "Before" must say what the page calls false, "corrected" must say the
truth, and the truth is counted here from the invented files, not by a recipe. The numbers are compared with the tables of the page.

Not seen by this test: the browser, the words of the explanations, the look of a figure (it is drawn, not compared).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_docs_removal_examples.py -q
"""
# @deps
# consumes: docs/user_guide/figures_after_a_removal.qmd, docs/user_guide/figures_after_a_removal/removal_before.yaml, docs/user_guide/figures_after_a_removal/removal_corrected.yaml
# @end_deps
import contextlib
import csv
import io
import re
from pathlib import Path

import matplotlib
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from app.modules.audit_view import PlaceAudit
from app.modules.home_data_check import validate_data_analysis_recipe_data
from app.modules.name_budget import name_problem
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import make_audit_step
from app.shared.catalogues import checker_catalogs
from app.shared.gate import validate_data_analysis_recipe
from app.shared.plan_composer import compose_plan_book
from utils.recipe_graph import build_graph
from utils.recipe_loader import check_recipe_file
from utils.recipe_tiers import plot_entries
from utils.table_keys import load_data_analysis_recipe
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs/user_guide/figures_after_a_removal.qmd"
FOLDER = ROOT / "docs/user_guide/figures_after_a_removal"
VERSIONS = ("before", "corrected")
FIGURES = ["gene_grid", "gene_share", "many_classes", "gene_counts", "test_results"]


def rows(name: str) -> list[dict]:
    with open(FOLDER / "data" / name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


REGION = {r["sample_id"]: r["region"] for r in rows("samples.tsv")}
GENES = [(r["sample_id"], r["gene"], r["gene_class"], float(r["identity"])) for r in rows("genes.tsv")]
TESTS = [(r["sample_id"], r["result"]) for r in rows("tests.tsv")]

# the audit steps of the page: (place, column, operator, value, what happens to an empty value)
CASE = {1: [("T1:Genes", "identity", "ge", 95, "keep")],
        2: [("T1:genes_by_region", "gene", "ne", "gene_C", "keep")],
        3: [("T1:genes_by_region", "gene", "ne", "gene_D", "keep")],
        4: [("T2:gene_counts", "samples", "ge", 2, "keep")],
        5: [("T1:Genes", "gene", "ne", "gene_C", "keep")]}
S1_AT_GENES = [("T1:Genes", "sample_id", "ne", "S1", "keep")]
S1_AT_BOTH = [*S1_AT_GENES, ("T1:Tests", "sample_id", "ne", "S1", "keep")]
CLASS_2_UNTICKED = [("T1:Genes", "gene_class", "eq", "class_2", "remove")]
CLASS_2_TICKED = [("T1:Genes", "gene_class", "eq", "class_2", "keep")]


# -- the truth, counted from the files ----------------------------------------------------------------------------------------

def samples_of(region: str, samples=tuple(REGION)) -> set:
    return {s for s in samples if REGION[s] == region}


def true_share(genes: list, region: str, gene: str, samples=tuple(REGION)) -> str:
    there = samples_of(region, samples)
    return f"{len({s for s, g, *_ in genes if g == gene and s in there})} of {len(there)}"


def true_classes(genes: list, region: str) -> str:
    there = samples_of(region)
    return f"{sum(1 for s in there if len({c for x, _g, c, _i in genes if x == s}) >= 3)} of {len(there)}"


def true_tests(samples=tuple(REGION)) -> dict:
    return {result: sum(1 for s, r in TESTS if r == result and s in samples) for result in ("R", "S")}


# -- the run, through the app's own audit path --------------------------------------------------------------------------------

class App:
    def __init__(self, version: str, work: Path):
        self.recipe, self.work, self.number, self.done = f"removal_{version}", work, 0, {}
        with contextlib.redirect_stdout(io.StringIO()):
            self.orchestrator = DataOrchestrator(FOLDER)
            loaded = load_data_analysis_recipe(FOLDER / f"{self.recipe}.yaml")
            self.plans = compose_plan_book(self.orchestrator, self.recipe, loaded, build_graph(loaded.raw))
        self.plots = plot_entries(loaded.raw)

    def figures(self, steps=()) -> dict:
        """The table behind each figure after the steps."""
        key = repr(steps)
        if key not in self.done:
            nodes = [make_audit_step("filter_row", {"column": c, "op": o, "value": v, "na": e}, reason="test", place=p, started_from="subtab_gene_grid")
                     for p, c, o, v, e in steps]
            self.number += 1
            with contextlib.redirect_stdout(io.StringIO()):
                if nodes:
                    run = PlaceAudit(self.orchestrator, self.work / "original", self.work / f"audit_{self.number}").run_of(self.recipe, nodes, self.plans)
                    tables = {f: run.plot_table(f) for f in FIGURES}
                    self.done[key] = {f: (run.original_plot_lazy(f) if t is None else t).collect() for f, t in tables.items()}
                else:
                    keys = self.orchestrator.compute_data_analysis_recipe_keys(self.recipe)
                    self.done[key] = {f: self.orchestrator.materialize_plot_table(self.recipe, f, self.work / "plain" / f, keys=keys).collect() for f in FIGURES}
        return self.done[key]

    # what a reader reads in a figure
    def tile(self, steps, sample, gene):
        table = self.figures(steps)["gene_grid"].filter((pl.col("sample_id") == sample) & (pl.col("gene") == gene))
        return table["finding"].to_list()

    def share(self, steps, region, gene):
        return self.figures(steps)["gene_share"].filter((pl.col("region") == region) & (pl.col("gene") == gene))["label"].to_list()

    def classes(self, steps, region):
        return self.figures(steps)["many_classes"].filter(pl.col("region") == region)["label"].to_list()

    def count(self, steps, region, gene):
        return self.figures(steps)["gene_counts"].filter((pl.col("region") == region) & (pl.col("gene") == gene))["samples"].to_list()

    def tests(self, steps):
        return dict(self.figures(steps)["test_results"].select("result", "tests").iter_rows())


@pytest.fixture(scope="module")
def app(tmp_path_factory) -> dict:
    return {v: App(v, tmp_path_factory.mktemp(v)) for v in VERSIONS}


# -- the page -----------------------------------------------------------------------------------------------------------------

def table_under(heading: str) -> list[list[str]]:
    """The lines of the first table under a heading of the page, without its head."""
    [text] = [part for part in PAGE.read_text(encoding="utf-8").split("\n## ")[1:] if part.startswith(heading)]
    lines = [line for line in text.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


# -- the recipes themselves ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("version", VERSIONS)
def test_the_recipe_passes_the_check_with_no_advice_and_its_data_fits(version):
    path = FOLDER / f"removal_{version}.yaml"
    result = check_recipe_file(path, "run", catalogs=checker_catalogs())
    assert [p.text(path.name) for p in result.problems] == []
    assert not validate_data_analysis_recipe(path, name_check=name_problem)
    assert not validate_data_analysis_recipe_data(path)


@pytest.mark.parametrize("version", VERSIONS)
@pytest.mark.parametrize("case", [None, *CASE])
def test_every_figure_is_still_drawn_after_the_removal(app, version, case):
    tables = app[version].figures(CASE[case] if case else ())
    with contextlib.redirect_stdout(io.StringIO()):
        for figure in FIGURES:
            assert tables[figure].height
            spec = {"plots": {figure: app[version].plots[figure]}, "plot_defaults": {"theme": "modif_theme_bw"}}
            VizFactory().render(tables[figure], spec, figure).draw()


def test_without_a_step_the_first_four_figures_show_the_same_numbers(app):
    before, corrected = (app[v].figures() for v in VERSIONS)
    words = {"found": "reported", "not found": "no reported result"}
    order = ["sample_id", "gene"]
    assert (before["gene_grid"].with_columns(pl.col("finding").replace_strict(words)).select(*order, "finding").sort(order).rows()
            == corrected["gene_grid"].select(*order, "finding").sort(order).rows())
    for figure, columns in (("gene_share", ["region", "gene", "label", "percent"]), ("many_classes", ["region", "label", "percent"]), ("gene_counts", ["region", "gene", "samples"])):
        assert before[figure].select(columns).sort(columns).rows() == corrected[figure].select(columns).sort(columns).rows(), figure


def test_without_a_step_the_corrected_figures_are_the_count_of_the_files(app):
    a, names = app["corrected"], sorted({g for _s, g, *_ in GENES})
    reported = {(s, g) for s, g, *_ in GENES}
    assert set(a.figures()["gene_grid"].select("sample_id", "gene", "finding").iter_rows()) == {
        (s, g, "reported" if (s, g) in reported else "no reported result") for s in REGION for g in names}
    for region in ("North", "South"):
        assert a.classes((), region) == [true_classes(GENES, region)]
        for gene in names:
            true = true_share(GENES, region, gene)
            assert a.share((), region, gene) == ([] if true.startswith("0") else [true])
            assert a.count((), region, gene) == [int(true.split(" of ")[0])]
    assert a.tests(()) == true_tests()


# -- the five cases -----------------------------------------------------------------------------------------------------------

def test_case_1_the_words(app):
    [row] = table_under("Case 1")
    assert ("S2", "gene_B", "class_1", 92.0) in GENES and [g for g in GENES if g[3] < 95] == [("S2", "gene_B", "class_1", 92.0)]
    assert row[:3] == ["tile of S2 and gene_B", *(app[v].tile(CASE[1], "S2", "gene_B")[0] for v in VERSIONS)]
    assert row[3].startswith("found")


def test_case_2_the_total(app):
    left = [g for g in GENES if g[1] != "gene_C"]
    assert {s for s, *_ in GENES} - {s for s, *_ in left} == {"S3"}, "S3 has no other gene"
    [row] = table_under("Case 2")
    true = true_share(left, "South", "gene_A")
    said = {v: app[v].share(CASE[2], "South", "gene_A")[0] for v in VERSIONS}
    assert row == ["gene_A in South", said["before"], said["corrected"], true]
    assert said["corrected"] == true != said["before"]


def test_case_3_the_answer_worked_out_too_early(app):
    left = [g for g in GENES if g[1] != "gene_D"]
    table = table_under("Case 3")
    assert [r[0] for r in table] == ["North", "South"]
    for region, before, corrected, true in table:
        assert [before, corrected] == [app[v].classes(CASE[3], region)[0] for v in VERSIONS]
        assert true == corrected == true_classes(left, region) != before


def test_case_4_the_zero_that_was_removed(app):
    [row] = table_under("Case 4")
    assert true_share(GENES, "North", "gene_C") == "1 of 4" and row[3].startswith("1,")
    assert app["before"].count(CASE[4], "North", "gene_C") == [0] and row[1] == "0"
    assert app["corrected"].count(CASE[4], "North", "gene_C") == [] and row[2] == "no tile"


def test_case_5_the_repeated_lines(app):
    table = table_under("Case 5")
    true = true_tests()
    for line, steps in zip(table, ((), CASE[5]), strict=True):
        said = [app[v].tests(steps) for v in VERSIONS]
        assert line[1:] == [f"{t['R']} and {t['S']}" for t in (*said, true)]
        assert said[1] == true != said[0]


def test_every_case_is_true_in_all_the_corrected_figures(app):
    """The correction of one case does not break another figure: each count of the corrected recipe after each removal of genes is the true one."""
    kept = {1: lambda g: g[3] >= 95, 2: lambda g: g[1] != "gene_C", 3: lambda g: g[1] != "gene_D", 5: lambda g: g[1] != "gene_C"}
    a = app["corrected"]
    for case, keep in kept.items():
        left = [g for g in GENES if keep(g)]
        for region in ("North", "South"):
            assert a.classes(CASE[case], region) == [true_classes(left, region)], case
            for gene in {g[1] for g in left}:
                true = true_share(left, region, gene)
                assert a.share(CASE[case], region, gene) == ([] if true.startswith("0") else [true]), (case, region, gene)
        assert a.figures(CASE[case])["gene_grid"]["sample_id"].n_unique() == len(REGION)
        assert a.tests(CASE[case]) == true_tests()


# -- what the recipe cannot prevent -------------------------------------------------------------------------------------------

def test_each_row_of_do_not_do_is_false_and_its_other_way_is_true(app):
    a = app["corrected"]
    one_table, unticked, answer = table_under("What a recipe cannot prevent")
    without_s1 = tuple(s for s in REGION if s != "S1")

    assert one_table[1:3] == [f"Test results: R {a.tests(S1_AT_GENES)['R']}", f"R {true_tests(without_s1)['R']}"]
    assert a.tests(S1_AT_GENES) != true_tests(without_s1) == a.tests(S1_AT_BOTH)
    [share] = a.share(S1_AT_BOTH, "South", "gene_A")
    assert share == true_share(GENES, "South", "gene_A", without_s1)
    assert one_table[3].endswith(f"R {a.tests(S1_AT_BOTH)['R']}, and gene_A in South {share}")

    true = true_share(GENES, "North", "gene_C")
    [false], [right] = a.share(CLASS_2_UNTICKED, "North", "gene_C"), a.share(CLASS_2_TICKED, "North", "gene_C")
    assert false != true == right and {c for _s, g, c, _i in GENES if g == "gene_C"} == {"class_2"}
    assert unticked[1:] == [f"gene_C in North: {false}", true, f"tick the box: {right}"]

    [false] = a.classes(CLASS_2_TICKED, "North")
    assert answer[1:3] == [f"North: {false}", true_classes(GENES, "North")] and false != true_classes(GENES, "North") == a.classes((), "North")[0]


# -- the page shows the files that are run ------------------------------------------------------------------------------------

def test_the_page_shows_steps_that_the_recipes_include():
    text = PAGE.read_text(encoding="utf-8")
    shown = re.findall(r"\{\{< include figures_after_a_removal/(\S+) >\}\}", text)
    assert len(shown) == len(set(shown)) == 8
    for file in shown:
        version = file.split("/")[0]
        assert f"!include {file}\n" in (FOLDER / f"removal_{version}.yaml").read_text(encoding="utf-8"), file


def test_every_file_of_the_example_is_used():
    used = "".join((FOLDER / f"removal_{v}{end}").read_text(encoding="utf-8") for v in VERSIONS for end in (".yaml", ".data.yaml"))
    files = [p.relative_to(FOLDER).as_posix() for p in FOLDER.rglob("*") if p.is_file() and p.parent != FOLDER]
    assert files and not [f for f in files if f not in used]
