"""Item 628: the demo recipe was built so that a figure stays true after a removal in the audit. Without any audit step, every figure table is what it was before that
change, row by row and in the same order; only the words that replace "no hit" differ.

The recorded tables (`golden/demo_figure_tables_before_628.json`) are the 22 figure tables of the demo recipe at version 1.18. The words are mapped here, one by one: a
word that changes without being listed, a lost row, a new row or a changed number fails.
One column came later (D-1809) and is checked apart: `sequence_type_unknown` of the two heatmaps by sequence type, which only says which panel a row is drawn in.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_demo_figures_without_step.py -q
"""
import contextlib
import io
import json
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401
from app.modules.orchestrator import DataOrchestrator
from utils.recipe_tiers import plot_entries
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
DEMO = "1_test_data_ST22_dummy"
RECORDED = Path(__file__).parent / "golden" / "demo_figure_tables_before_628.json"

# old cell value -> new cell value (item 630: "no reported result" is true for a gene that was not found and for a hit that was removed)
WORDS = {
    "no hit": "no reported result",
    "no hit above the applied thresholds": "no reported result",
    "no AMR gene": "no AMR gene reported",
    "No AMR gene": "No AMR gene reported",
    "no disinfectant gene": "no disinfectant gene reported",
    "gene found": "gene reported",
    "gene found, no phenotype given": "gene reported, no phenotype given",
    "no plasmid hit": "no plasmid reported",
    "None of the 11 preselected genes": "None of the 11 preselected genes reported",
    "None of the 11\npreselected\ngenes": "None of the 11\npreselected\ngenes reported",
}


# the two figures whose table states the panel of each row (D-1809), and the sequence type that is set apart
PANEL_PLOTS = ("resfinder_by_sequence_type", "virulence_by_sequence_type")
PANEL_COLUMN, UNKNOWN_TYPE = "sequence_type_unknown", "Non Determined"


def without_panel_column(table: dict) -> dict:
    """The table without the panel column, after checking that it is 1 for the unknown sequence type and 0 for every other."""
    at, sequence_type = table["columns"].index(PANEL_COLUMN), table["columns"].index("sequence_type")
    assert [row[at] for row in table["rows"]] == [int(row[sequence_type] == UNKNOWN_TYPE) for row in table["rows"]]
    assert {row[at] for row in table["rows"]} == {0, 1}
    return {"columns": table["columns"][:at] + table["columns"][at + 1:], "rows": [row[:at] + row[at + 1:] for row in table["rows"]]}


def mapped(table: dict) -> dict:
    return {"columns": table["columns"], "rows": [[WORDS.get(v, v) if isinstance(v, str) else v for v in row] for row in table["rows"]]}


@pytest.fixture(scope="module")
def now(tmp_path_factory) -> dict:
    """Every figure table of the demo as it is now, written the way the recorded file was written."""
    work = tmp_path_factory.mktemp("figures")
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        orchestrator = DataOrchestrator(RECIPES)
        keys = orchestrator.compute_data_analysis_recipe_keys(DEMO)
        for plot in plot_entries(load_data_analysis_recipe(RECIPES / f"{DEMO}.yaml").raw):
            table = orchestrator.materialize_plot_table(DEMO, plot, work / plot, keys=keys).collect()
            table = table.with_columns(pl.col(pl.Categorical).cast(pl.String))
            out[plot] = {"columns": table.columns, "rows": [list(row) for row in table.iter_rows()]}
    return json.loads(json.dumps(out, ensure_ascii=False, default=str))


RECORD = json.loads(RECORDED.read_text(encoding="utf-8"))


def test_the_recorded_tables_are_the_figures_of_the_demo(now):
    assert sorted(now) == sorted(RECORD) and len(RECORD) == 22


@pytest.mark.parametrize("plot", sorted(RECORD))
def test_the_figure_table_is_the_recorded_one_with_the_words_mapped(now, plot):
    table = without_panel_column(now[plot]) if plot in PANEL_PLOTS else now[plot]
    assert table == mapped(RECORD[plot])


def test_the_mapping_is_not_needed_twice():
    """A new word is not itself mapped again: the table of words maps old to new only."""
    assert not set(WORDS.values()) & set(WORDS)
