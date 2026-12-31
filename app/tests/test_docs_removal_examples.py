"""D-2043: the six cases of the page `docs/user_guide/figures_after_a_removal.qmd` (a figure that says something false after a removal in the audit, and how the
recipe is corrected) are run here, so that the page cannot say what the app does not do.

Each audit step of the page is run on both example recipes through the app's own audit path, with the box "Keep the rows with no value in this column" first as the
app starts it, then the other way round. "Before" must say what the page calls false, "corrected" must say the truth in both states of the box, also after other
likely steps, and the truth is counted here from the invented files, not by a recipe. The numbers are compared with the tables of the page.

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
from utils.na_choice import default_na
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


READ = {"gene_grid": ["sample_id", "gene", "finding"], "gene_share": ["region", "gene", "label"], "many_classes": ["region", "label"],
        "gene_counts": ["region", "gene", "samples"], "test_results": ["result", "label"]}


def rows(name: str) -> list[dict]:
    with open(FOLDER / "data" / name, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


REGION = {r["sample_id"]: r["region"] for r in rows("samples.tsv")}
GENES = [(r["sample_id"], r["gene"], r["gene_class"], float(r["identity"])) for r in rows("genes.tsv")]
TESTS = [(r["sample_id"], r["result"]) for r in rows("tests.tsv")]

# An audit step: (table, column, operator, value). The box is never written here: `with_box` gives it the state the app starts in, or the other one.
GENES_T1, TESTS_T1, LIST_T1 = "T1:Genes", "T1:Tests", "T1:Sample_list"
NO_C, NO_D = (GENES_T1, "gene", "ne", "gene_C"), (GENES_T1, "gene", "ne", "gene_D")
ID_95, ID_98 = (GENES_T1, "identity", "ge", 95), (GENES_T1, "identity", "ge", 98)
SMALL_COUNTS = ("T2:gene_counts", "samples", "ge", 2)
ONLY_R = (TESTS_T1, "result", "eq", "R")
ONLY_CLASS_2 = (GENES_T1, "gene_class", "eq", "class_2")
PAGE_STEPS = {"none": [], "case 1 and 2": [ID_95], "case 2 and 5": [NO_C], "case 3": [NO_D], "case 4 at the genes": [ID_98], "case 6": [ONLY_R]}
OTHER_STEPS = {"another gene": [(GENES_T1, "gene", "ne", "gene_A")], "two genes, one after the other": [NO_C, NO_D], "a gene, then an identity": [NO_D, ID_98],
               "only one gene": [(GENES_T1, "gene", "eq", "gene_A")], "two genes named": [(GENES_T1, "gene", "in", ["gene_A", "gene_B"])],
               "genes of some samples": [ID_98, (GENES_T1, "gene_class", "ne", "class_1")], "only susceptible": [(TESTS_T1, "result", "eq", "S")],
               "a sample": [(LIST_T1, "sample_id", "ne", "S1")], "another sample, then a gene": [(LIST_T1, "sample_id", "ne", "N3"), NO_C],
               "a gene and a result": [NO_C, ONLY_R], "a class": [ONLY_CLASS_2]}
OPERATORS = {"ne": lambda a, b: a != b, "eq": lambda a, b: a == b, "ge": lambda a, b: a >= b, "in": lambda a, b: a in b}


def with_box(steps, as_the_app_starts=True) -> tuple:
    other = {"keep": "remove", "remove": "keep"}
    return tuple((*step, default_na(step[2]) if as_the_app_starts else other[default_na(step[2])]) for step in steps)


# -- the truth, counted from the files ----------------------------------------------------------------------------------------

def true_figures(steps) -> dict:
    """What each corrected figure has to say after the steps: a step at Genes takes away genes, one at Tests takes away tests, one at the list takes away samples."""
    samples, genes, tests = list(REGION), list(GENES), list(TESTS)
    for table, column, op, value in steps:
        def stays(cell, holds=OPERATORS[op], wanted=value):
            return holds(cell, wanted)
        if table == GENES_T1:
            at = ("sample_id", "gene", "gene_class", "identity").index(column)
            genes = [g for g in genes if stays(g[at])]
        elif table == TESTS_T1:
            tests = [t for t in tests if stays(t[("sample_id", "result").index(column)])]
        else:
            samples = [s for s in samples if stays(s)]
    genes = [g for g in genes if g[0] in samples]
    said = {figure: set() for figure in FIGURES}
    names = {g for _s, g, *_ in genes}
    pairs = {(s, g) for s, g, *_ in genes}
    said["gene_grid"] = {(s, g, "reported" if (s, g) in pairs else "no reported result") for s in samples for g in names}
    for region in {REGION[s] for s in samples}:
        there = [s for s in samples if REGION[s] == region]
        many = sum(1 for s in there if len({c for x, _g, c, _i in genes if x == s}) >= 3)
        said["many_classes"].add((region, f"{many} of {len(there)}"))
        for gene in names:
            if count := sum(1 for s in there if (s, gene) in pairs):
                said["gene_share"].add((region, gene, f"{count} of {len(there)}"))
                said["gene_counts"].add((region, gene, count))
    for result in {r for _s, r in tests}:
        count = len({s for s, r in tests if r == result and s in samples})
        if count:
            said["test_results"].add((result, f"{count} of {len(samples)}"))
    return said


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

    def said(self, steps=()) -> dict:
        """What a reader reads in each figure, as sets of lines."""
        return {f: set(t.select(READ[f]).iter_rows()) for f, t in self.figures(steps).items()}

    def cell(self, figure, steps, *place):
        """What one tile or bar of a figure says; None when it is not there."""
        found = [line[-1] for line in self.said(steps)[figure] if line[:-1] == place]
        assert len(found) <= 1
        return found[0] if found else None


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
@pytest.mark.parametrize("step", [*PAGE_STEPS, "small counts"])
def test_every_figure_is_still_drawn_after_the_removal(app, version, step):
    tables = app[version].figures(with_box(PAGE_STEPS.get(step, [SMALL_COUNTS])))
    with contextlib.redirect_stdout(io.StringIO()):
        for figure in FIGURES:
            assert tables[figure].height
            spec = {"plots": {figure: app[version].plots[figure]}, "plot_defaults": {"theme": "modif_theme_bw"}}
            VizFactory().render(tables[figure], spec, figure).draw()


@pytest.mark.parametrize("as_the_app_starts", [True, False], ids=["box as the app starts it", "box the other way"])
@pytest.mark.parametrize("name", [*PAGE_STEPS, *OTHER_STEPS])
def test_the_corrected_recipe_is_true_in_every_figure(app, name, as_the_app_starts):
    steps = {**PAGE_STEPS, **OTHER_STEPS}[name]
    assert app["corrected"].said(with_box(steps, as_the_app_starts)) == true_figures(steps)


def test_the_app_starts_the_box_as_the_page_says():
    assert [default_na(op) for op in ("ne", "not_in", "eq", "in", "ge", "gt", "le", "lt")] == ["keep"] * 2 + ["remove"] * 6


# -- the six cases ------------------------------------------------------------------------------------------------------------

def test_case_1_the_words(app):
    assert ("S2", "gene_B", "class_1", 92.0) in GENES and [g for g in GENES if g[3] < 95] == [("S2", "gene_B", "class_1", 92.0)]
    [row] = table_under("Case 1")
    assert row[:3] == ["tile of S2 and gene_B", *(app[v].cell("gene_grid", with_box([ID_95]), "S2", "gene_B") for v in VERSIONS)]
    assert row[1] == "not found" and row[3].startswith("found")


@pytest.mark.parametrize("number, steps", [(0, [NO_C]), (1, [ID_95])])
def test_case_2_the_total(app, number, steps):
    row = table_under("Case 2")[number]
    [true] = [line[-1] for line in true_figures(steps)["gene_share"] if line[:-1] == ("South", "gene_A")]
    said = [app[v].cell("gene_share", with_box(steps), "South", "gene_A") for v in VERSIONS]
    assert row[1:] == [*said, true] and said[1] == true != said[0]


def test_case_3_the_answer_worked_out_too_early(app):
    table = table_under("Case 3")
    assert [r[0] for r in table] == ["North", "South"]
    for region, before, corrected, true in table:
        assert [before, corrected] == [app[v].cell("many_classes", with_box([NO_D]), region) for v in VERSIONS]
        assert (region, true) in true_figures([NO_D])["many_classes"] and true == corrected != before


@pytest.mark.parametrize("number, steps", [(0, [SMALL_COUNTS]), (1, [ID_98])])
def test_case_4_the_zero_that_was_removed(app, number, steps):
    row = table_under("Case 4")[number]
    assert ("North", "gene_C", 1) in true_figures([])["gene_counts"]
    for as_the_app_starts in (True, False):
        assert app["before"].cell("gene_counts", with_box(steps, as_the_app_starts), "North", "gene_C") == 0
        assert app["corrected"].cell("gene_counts", with_box(steps, as_the_app_starts), "North", "gene_C") is None
    assert row[1:] == ["0", "no tile", "1, removed by the user"]
    assert "Empty place: no reported result, or a step removed it." in app["corrected"].plots["gene_counts"]["figure_remarks"]


def test_case_5_the_repeated_lines(app):
    for row, steps in zip(table_under("Case 5"), ([], [NO_C]), strict=True):
        said = [app[v].cell("test_results", with_box(steps), "R") for v in VERSIONS]
        [true] = [line[1] for line in true_figures(steps)["test_results"] if line[0] == "R"]
        assert row[1:] == [*said, true] and said[1] == true != said[0]


def test_case_6_only_one_value_is_kept(app):
    [row] = table_under("Case 6")
    said = [app[v].cell("test_results", with_box([ONLY_R]), "R") for v in VERSIONS]
    [(_, true)] = true_figures([ONLY_R])["test_results"]
    assert row[1:] == [*said, true] and said[1] == true
    assert len(set(said[0].split(" of "))) == 1, "before, the one value that is left is 100 %"


# -- what the corrected example does not prevent ------------------------------------------------------------------------------

def test_each_row_of_do_not_do_is_false_and_its_other_way_is_true(app):
    a = app["corrected"]
    sample, tested, result, one_gene, answer, one_class = [row[1:4] for row in table_under("What this example does not prevent")]

    def said(figure, steps, *place):
        both = {a.cell(figure, with_box(steps, state), *place) for state in (True, False)}
        assert len(both) == 1, "the page gives one number for both states of the box"
        return both.pop()

    def truth(figure, steps, *place):
        return next(line[-1] for line in true_figures(steps)[figure] if line[:-1] == place)

    without = [(LIST_T1, "sample_id", "ne", "S1")]
    false, true = said("gene_share", [(GENES_T1, "sample_id", "ne", "S1")], "South", "gene_A"), truth("gene_share", without, "South", "gene_A")
    assert sample[:2] == [f"gene_A in South: {false}", true] and false != true == said("gene_share", without, "South", "gene_A")
    assert sample[2].endswith(f"{true}, and R {said('test_results', without, 'R')}")

    false, true = said("test_results", [(TESTS_T1, "sample_id", "ne", "S1")], "R"), truth("test_results", without, "R")
    assert tested[:2] == [f"share of R: {false}", true] and false != true == said("test_results", without, "R")
    assert tested[2].endswith(f"R {true}")

    at_genes = [(GENES_T1, "gene", "eq", "gene_A")]
    false, true = said("gene_share", [("T1:samples_with_genes", "genes", "eq", "gene_A")], "North", "gene_A"), truth("gene_share", at_genes, "North", "gene_A")
    assert one_gene[:2] == [f"gene_A in North: {false}", true] and false != true == said("gene_share", at_genes, "North", "gene_A")
    assert one_gene[2].endswith(f": {true}")

    false, true = said("test_results", [("T1:samples_with_tests", "result", "eq", "R")], "R"), truth("test_results", [], "R")
    assert result[:2] == [f"share of R: {false}", true] and false != true == said("test_results", [ONLY_R], "R")
    assert result[2].endswith(f": {true}")

    true = truth("many_classes", [], "North")
    for row, steps in ((answer, [("T1:samples_with_genes", "classes", "ge", 3)]), (one_class, [ONLY_CLASS_2])):
        false = said("many_classes", steps, "North")
        assert row[:2] == [f"North: {false}", true] and false != true == said("many_classes", [], "North")
    assert any("left" in remark for remark in a.plots["many_classes"]["figure_remarks"])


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
