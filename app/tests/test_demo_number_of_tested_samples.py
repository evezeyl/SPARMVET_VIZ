"""In the figures of the demo recipe that give a percentage of the samples (predicted multidrug resistance, plasmid prevalence), n is the number of samples in the list of
samples, not the number of samples that have a hit left. The two tables behind them start from the table MLST (one line per sample, completed with every sample that the
metadata or a result file names); the hits come in by a left join, so a sample whose hits a step removes keeps its sample line (predicted MDR: No) or "no plasmid reported".

Removing hits at the joined table still lowers n, and so does a filter at MLST: the guide says at which table to remove hits.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_number_of_tested_samples.py -q
"""
import contextlib
import io
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import polars as pl
import pytest
import yaml

import transformer.actions  # noqa: F401  (loads the registry)
from app.modules.audit_run import run_audit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.shared.build import draw_plot
from app.shared.engines import PlotEngines
from transformer.data_assembler import DataAssembler
from utils import remove_from_all as rfa
from utils.audit_copy import add_step, start_audit
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPE_ID = "1_test_data_ST22_dummy"
RECIPES = ROOT / "testing" / "recipes"
AUD = "1a2b3c4d"

# France 4, Germany 10, Norway 28 samples; Broiler 13, Layer 19, Parent 10 (the metadata file of the demo)
COUNTRY = {"France": 4, "Germany": 10, "Norway": 28}
SOURCE = {"Broiler": 13, "Layer": 19, "Parent": 10}
MDR = {"France": 0, "Germany": 2, "Norway": 3}
NOTHING_LEFT = {"action": "modif_filter", "column": "identity", "op": "gt", "value": 1000.0, "na": "remove"}


def _quiet(call, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return call(*args, **kwargs)


class Demo:
    def __init__(self, root: Path):
        clear_data_analysis_recipe_cache()
        self.root = root
        self.orch = DataOrchestrator(RECIPES)
        self.loaded = load_data_analysis_recipe(RECIPES / f"{RECIPE_ID}.yaml")
        self.graph = build_graph(self.loaded.raw)
        self.plans = _quiet(compose_plan_book, self.orch, RECIPE_ID, self.loaded, self.graph)
        self.keys = _quiet(self.orch.compute_data_analysis_recipe_keys, RECIPE_ID)
        self.number = 0

    def opened(self, plot: str) -> pl.DataFrame:
        return _quiet(lambda: self.orch.materialize_plot_table(RECIPE_ID, plot, self.root / "orig", keys=self.keys).collect())

    def audited(self, place: str, step: dict):
        audit = start_audit(self.loaded.raw, AUD)
        add_step(audit, place, step, "review", self.plans)
        return self.run(audit)

    def run(self, audit):
        self.number += 1
        return _quiet(run_audit, self.orch, RECIPE_ID, audit.recipe, self.root / "orig", self.root / f"audit{self.number}")

    @staticmethod
    def plot(run, plot: str) -> pl.DataFrame:
        return _quiet(lambda: run.plot_table(plot).collect())


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    yield Demo(tmp_path_factory.mktemp("tested_samples"))
    clear_data_analysis_recipe_cache()


def mdr_numbers(table: pl.DataFrame, group: str) -> dict:
    """{group: (samples predicted multidrug-resistant, all samples of the group)} of the table of a predicted-MDR figure."""
    return {r[group]: (r["group_k"], r["group_n"]) for r in table.to_dicts()}


def plasmid_n(table: pl.DataFrame) -> dict:
    return dict(table.select("country", "country_n").unique().sort("country").iter_rows())


def test_as_opened_n_is_the_number_of_samples(demo):
    assert mdr_numbers(demo.opened("predicted_mdr_by_country"), "country") == {c: (MDR[c], n) for c, n in COUNTRY.items()}
    assert {s: n for s, (_, n) in mdr_numbers(demo.opened("predicted_mdr_by_source"), "source").items()} == SOURCE
    assert plasmid_n(demo.opened("plasmid_by_country")) == COUNTRY


def test_hits_removed_at_resfinder_keep_n_and_the_samples_are_not_multidrug_resistant(demo):
    run = demo.audited("T1:ResFinder", NOTHING_LEFT)
    by_country = demo.plot(run, "predicted_mdr_by_country")
    assert mdr_numbers(by_country, "country") == {c: (0, n) for c, n in COUNTRY.items()}
    assert {s: n for s, (_, n) in mdr_numbers(demo.plot(run, "predicted_mdr_by_source"), "source").items()} == SOURCE
    lines = _quiet(lambda: run.place_lazy("T1:ResFinder_with_metadata").collect())
    assert lines.height == 42 and lines["sample_id"].n_unique() == 42, "one line for each sample of the list, the sample line only"
    assert set(lines["status"]) == {"sample line"}
    assert lines["category_note"].drop_nulls().len() == 0, "a sample line has no note about a drug"
    samples = _quiet(lambda: run.place_lazy("T2:one_row_per_sample").collect())
    assert samples.height == 42 and samples["predicted_mdr"].to_list() == ["No"] * 42
    assert samples["categories_per_sample"].to_list() == [0] * 42 and samples["hits_without_category"].to_list() == [0] * 42
    assert lines["ResFinder_not_in_original_data"].drop_nulls().len() == 0, "empty: neither a line of the file nor one the app added"


def test_hits_removed_at_plasmidfinder_keep_n_and_read_as_no_plasmid_reported(demo):
    table = demo.plot(demo.audited("T1:PlasmidFinder", NOTHING_LEFT), "plasmid_by_country")
    assert plasmid_n(table) == COUNTRY
    assert set(table["plasmid_name"]) == {"no plasmid reported"} and table["share_of_samples_pct"].to_list() == [100.0] * 3


def test_hits_of_one_sample_removed_keep_it_in_n(demo):
    victim = "60582851"      # Norway, predicted multidrug-resistant
    run = demo.audited("T1:ResFinder", {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": victim, "na": "keep"})
    assert mdr_numbers(demo.plot(run, "predicted_mdr_by_country"), "country")["Norway"] == (MDR["Norway"] - 1, COUNTRY["Norway"])


def test_a_sample_removed_from_all_the_data_leaves_n(demo):
    audit = start_audit(demo.loaded.raw, AUD)
    option = rfa.describe(demo.loaded.raw, "sample_id", plans=demo.plans)
    _quiet(rfa.apply, audit, option, ["60582851"], "resequenced", plans=demo.plans)
    run = demo.run(audit)
    assert mdr_numbers(demo.plot(run, "predicted_mdr_by_country"), "country")["Norway"] == (MDR["Norway"] - 1, COUNTRY["Norway"] - 1)
    assert plasmid_n(demo.plot(run, "plasmid_by_country")) == {**COUNTRY, "Norway": COUNTRY["Norway"] - 1}


@pytest.mark.parametrize("place, plot", [("T1:ResFinder_with_metadata", "predicted_mdr_by_country"), ("T1:PlasmidFinder_with_metadata", "plasmid_by_country")])
def test_hits_removed_at_the_joined_table_do_lower_n(demo, place, plot):
    """The limit that the guide states: a step at the joined table removes the whole line, so a sample with no line left is no longer counted."""
    table = demo.plot(demo.audited(place, NOTHING_LEFT), plot)
    assert table.height == 0 or table["country_n" if "country_n" in table.columns else "group_n"].sum() < sum(COUNTRY.values())


@pytest.mark.parametrize("plot", ["predicted_mdr_by_country", "plasmid_by_country"])
def test_a_filter_at_mlst_takes_samples_out_of_the_list(demo, plot):
    table = demo.plot(demo.audited("T1:MLST", {"action": "modif_filter", "column": "sequence_type", "op": "ne", "value": "22", "na": "keep"}), plot)
    column = "country_n" if "country_n" in table.columns else "group_n"
    assert sum(dict(table.select("country", column).unique().iter_rows()).values()) < sum(COUNTRY.values())


def test_a_list_with_two_lines_for_a_sample_gives_one_line_per_hit():
    """MLST can hold a line per typing scheme: the list of samples is still one line per sample. A line with no sample id belongs to no sample."""
    folder = RECIPES / RECIPE_ID / "wrangling"
    mlst = pl.DataFrame({"sample_id": ["a", "a", "b", None], "scheme": ["x", "y", "x", "x"], "sequence_type": ["1", "2", "3", "4"], "MLST_not_in_original_data": [False] * 4})
    plasmid = pl.DataFrame({"sample_id": ["a", None], "plasmid_name": ["IncX", "IncY"], "status": ["Detected", "Detected"]})
    meta = pl.DataFrame({"sample_id": ["a", "b"], "country": ["Norway", "Norway"]})
    steps = yaml.safe_load((folder / "PlasmidFinder_Metadata_wrangling.yaml").read_text())["steps"]
    table = _quiet(lambda: DataAssembler({"MLST": mlst.lazy(), "PlasmidFinder": plasmid.lazy(), "metadata_schema": meta.lazy()}, recipe_id="t", join_id="t")
                   .assemble(steps).collect())
    assert table.select("sample_id", "plasmid_name", "status").rows() == [("a", "IncX", "Detected"), ("b", None, "sample line")]


# the export default (8 x 5 inches) and the plot area of HOME in a window about 1100 pixels wide (700 x 440 pixels at 96 per inch)
SIZES = {"export_8x5": (8.0, 5.0, 100), "home_700px": (700 / 96, 440 / 96, 96)}


@pytest.mark.parametrize("plot", ["predicted_mdr_by_country", "predicted_mdr_by_source"])
@pytest.mark.parametrize("size", SIZES)
def test_the_text_under_a_multidrug_bar_does_not_run_into_the_next(demo, plot, size):
    """With one decimal the line "(15.4%, 95% CI 4.3-42.2%)" ran into its neighbour in a narrow window: the share has a line of its own."""
    width, height, dpi = SIZES[size]
    figure = _quiet(draw_plot, PlotEngines(), demo.loaded.raw, plot, demo.opened(plot).lazy())
    figure.set_size_inches(width, height)
    _quiet(figure.savefig, io.BytesIO(), format="png", dpi=dpi)
    figure.set_dpi(dpi)
    renderer = figure.canvas.get_renderer()
    boxes = sorted((label.get_window_extent(renderer) for axes in figure.axes for label in axes.get_xticklabels() if label.get_text()),
                   key=lambda box: box.x0)
    plt.close(figure)
    assert len(boxes) == 3, "one text under each of the three bars"
    assert all(left.x1 < right.x0 for left, right in zip(boxes, boxes[1:])), [(round(b.x0), round(b.x1)) for b in boxes]
