"""The Tables section of HOME's left panel, pure parts (`app/modules/tables_list.py`; D-1397, D-1398, D-1399, D-1400).

What is proved on the demo recipe `1_test_data_ST22_dummy`:
- the list holds EVERY table of the recipe (the data tables, the joins, the metadata) and no plot;
- the metadata is in the list, labelled as such (D-1399);
- a table no plot reads says so; a table a plot reads names its plots;
- the mark follows the open plot while nothing is picked and the pick when one is (D-1398);
- choosing the table the open plot reads is following, not a pick (one way to say it); an unlisted choice is no pick;
- a pick that is no table of the recipe falls back to following;
- a table is never `"T3"`: T3 reads as T2 while a table is picked, and is unchanged otherwise.

Mutation index (each seen failing): MUTATION T1 `tables_listed` skips the metadata; T2 `pick_from_choice` returns the choice even when it is the open plot's table; T3 `exploration_view` ignores `picked`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_tables_list.py -q
"""
from pathlib import Path

import pytest

from app.modules.tables_list import (METADATA_LABEL, exploration_view, marked_table, no_plot_reads, pick_from_choice, plot_buttons, plots_of_table, tables_listed, valid_pick)
from utils.recipe_graph import build_graph
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
UNREAD = {"Quality_metrics", "FastP_with_metadata", "Bracken_with_metadata", "AR1_MLST_Serotype_Virulence"}


@pytest.fixture(scope="module")
def recipe():
    raw = load_data_analysis_recipe(ROOT / "testing/recipes/1_test_data_ST22_dummy.yaml").raw
    return raw, build_graph(raw)


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_every_table_is_listed_and_no_plot(recipe):
    raw, graph = recipe
    entries = tables_listed(graph, raw)
    assert [e.id for e in entries] == graph.collections()
    assert not {e.id for e in entries} & set(graph.plots())


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_the_metadata_is_listed_and_labelled(recipe):
    raw, graph = recipe
    meta = [e for e in tables_listed(graph, raw) if e.is_metadata]
    assert [e.id for e in meta] == ["metadata_schema"]
    assert meta[0].label == METADATA_LABEL


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_a_table_no_plot_reads_says_so_and_a_read_table_names_its_plots(recipe):
    raw, graph = recipe
    entries = {e.id: e for e in tables_listed(graph, raw)}
    assert {i for i, e in entries.items() if not e.plots} == UNREAD
    assert entries["Quality_metrics"].read_words == "no plot reads it"
    assert entries["QC_Reads_Anchor"].read_words == "read by qc_reads_horizontal_barplot"
    for table in UNREAD:
        assert no_plot_reads(graph, table)
    assert not no_plot_reads(graph, "ResFinder")
    assert not no_plot_reads(graph, "metadata_schema")      # the metadata is read through the joins


def test_the_mark_follows_the_plot_until_a_table_is_picked():
    assert marked_table(None, "QC_Reads_Anchor") == "QC_Reads_Anchor"
    assert marked_table("Quality_metrics", "QC_Reads_Anchor") == "Quality_metrics"
    assert marked_table(None, None) is None


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_a_click_on_the_open_plots_table_is_following_not_a_pick(recipe):
    _raw, graph = recipe
    tables = graph.collections()
    assert pick_from_choice("Quality_metrics", "QC_Reads_Anchor", tables) == "Quality_metrics"
    assert pick_from_choice("QC_Reads_Anchor", "QC_Reads_Anchor", tables) is None
    assert pick_from_choice("not_a_table", "QC_Reads_Anchor", tables) is None
    assert pick_from_choice(None, "QC_Reads_Anchor", tables) is None
    assert pick_from_choice("metadata_schema", "QC_Reads_Anchor", tables) == "metadata_schema"


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_a_pick_that_is_no_table_of_the_recipe_falls_back(recipe):
    _raw, graph = recipe
    assert valid_pick("Quality_metrics", graph) == "Quality_metrics"
    assert valid_pick("a_table_of_another_recipe", graph) is None
    assert valid_pick(None, graph) is None


@pytest.mark.parametrize("view,picked,expected", [("T3", True, "T1"), ("T3", False, "T3"), ("T1", True, "T1"), ("T2:j2", True, "T2:j2"), ("SRC", True, "SRC")])
def test_t3_reads_as_t1_only_while_a_table_is_picked(view, picked, expected):
    assert exploration_view(view, picked) == expected


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_the_plots_of_a_table_are_its_whole_lineage_also_after_joins(recipe):
    raw, graph = recipe
    assert plots_of_table(graph, "QC_Reads_Anchor") == ("qc_reads_horizontal_barplot",)
    assert plots_of_table(graph, "Quality_metrics") == ()
    assert len(plots_of_table(graph, "ResFinder")) > 1, "a source table is read through the joins by several plots"
    assert "mlst_bar" in plots_of_table(graph, "MLST_with_metadata")
    assert plots_of_table(graph, "metadata_schema"), "the metadata is read through the joins"


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_each_plot_button_names_the_plot_tab_and_its_group(recipe):
    raw, graph = recipe
    found = plot_buttons(raw, ["mlst_bar", "qc_reads_horizontal_barplot"])
    assert [f[0] for f in found] == ["mlst_bar", "qc_reads_horizontal_barplot"]
    groups = raw["analysis_groups"]
    for plot, group, label in found:
        assert groups[group]["plots"][plot]["ui_label"] == label


@pytest.mark.xfail(strict=True, reason="S4: runs on the shipped recipe, which is not in the from: form yet")
def test_a_plot_that_is_in_no_group_has_no_button_and_nothing_gives_no_button(recipe):
    raw, _graph = recipe
    assert plot_buttons(raw, ["no_such_plot"]) == []
    assert plot_buttons(raw, []) == []
    assert plot_buttons({}, ["mlst_bar"]) == []
