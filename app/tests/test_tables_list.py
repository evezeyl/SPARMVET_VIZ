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


def test_every_table_is_listed_and_no_plot(recipe):
    raw, graph = recipe
    entries = tables_listed(graph, raw)
    assert [e.id for e in entries] == graph.collections()
    assert not {e.id for e in entries} & set(graph.plots())


def test_the_metadata_is_listed_and_labelled(recipe):
    raw, graph = recipe
    meta = [e for e in tables_listed(graph, raw) if e.is_metadata]
    assert [e.id for e in meta] == ["metadata_schema"]
    assert meta[0].label == METADATA_LABEL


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


def test_a_click_on_the_open_plots_table_is_following_not_a_pick(recipe):
    _raw, graph = recipe
    tables = graph.collections()
    assert pick_from_choice("Quality_metrics", "QC_Reads_Anchor", tables) == "Quality_metrics"
    assert pick_from_choice("QC_Reads_Anchor", "QC_Reads_Anchor", tables) is None
    assert pick_from_choice("not_a_table", "QC_Reads_Anchor", tables) is None
    assert pick_from_choice(None, "QC_Reads_Anchor", tables) is None
    assert pick_from_choice("metadata_schema", "QC_Reads_Anchor", tables) == "metadata_schema"


def test_a_pick_that_is_no_table_of_the_recipe_falls_back(recipe):
    _raw, graph = recipe
    assert valid_pick("Quality_metrics", graph) == "Quality_metrics"
    assert valid_pick("a_table_of_another_recipe", graph) is None
    assert valid_pick(None, graph) is None


@pytest.mark.parametrize("view,offered,expected", [
    ("T3", None, "T3"),                      # no table picked: the choice is left as it is
    ("T3", ["SRC", "T1"], "T1"),             # a table with no T2 and no T3
    ("T2:x", ["SRC", "T1"], "T1"),           # a table with no named T2
    ("T2:x", ["SRC", "T1", "T2:y"], "T1"),   # a table with another named T2
    ("T2:y", ["SRC", "T1", "T2:y"], "T2:y"),  # a table with this named T2
    ("T3:x", ["SRC", "T1", "T2:a", "T2:b"], "T1"),   # a table with two named T2, no T3
    ("T2:b", ["SRC", "T1", "T2:a", "T2:b"], "T2:b"),
    ("T3:p", ["SRC", "T1", "T3:p"], "T3:p"),
    ("T1", ["SRC", "T1"], "T1"),
    ("SRC", ["SRC", "T1"], "SRC"),
])
def test_a_choice_the_picked_table_does_not_offer_reads_as_t1(view, offered, expected):
    assert exploration_view(view, offered) == expected


def test_the_offered_places_of_every_table_of_the_recipe_give_a_place_that_is_offered(recipe):
    from app.modules import place_path
    raw, graph = recipe
    for table in graph.collections():
        offered = [c.value for c in place_path.table_choices(graph, raw, table)]
        for view in ("T3", "T2:nothing", "T3:nothing", "SRC", "T1"):
            assert exploration_view(view, offered) in offered


def test_the_plots_of_a_table_are_its_whole_lineage_also_after_joins(recipe):
    raw, graph = recipe
    assert plots_of_table(graph, "QC_Reads_Anchor") == ("qc_reads_horizontal_barplot",)
    assert plots_of_table(graph, "Quality_metrics") == ()
    assert len(plots_of_table(graph, "ResFinder")) > 1, "a source table is read through the joins by several plots"
    assert "mlst_bar" in plots_of_table(graph, "MLST_with_metadata")
    assert plots_of_table(graph, "metadata_schema"), "the metadata is read through the joins"


def test_each_plot_button_names_the_plot_tab_and_its_group(recipe):
    raw, graph = recipe
    found = plot_buttons(raw, ["mlst_bar", "qc_reads_horizontal_barplot"])
    assert [f[0] for f in found] == ["mlst_bar", "qc_reads_horizontal_barplot"]
    groups = raw["analysis_groups"]
    for plot, group, label in found:
        assert groups[group]["plots"][plot]["ui_label"] == label


def test_a_plot_that_is_in_no_group_has_no_button_and_nothing_gives_no_button(recipe):
    raw, _graph = recipe
    assert plot_buttons(raw, ["no_such_plot"]) == []
    assert plot_buttons(raw, []) == []
    assert plot_buttons({}, ["mlst_bar"]) == []


def test_the_page_is_told_to_mark_a_table_only_when_it_does_not_show_it_already():
    """An update of a radio is reported back by Shiny as a choice (a `change`), so an update that repeats what the page shows, or that arrives after a newer click, undoes the click."""
    from app.modules.tables_list import mark_to_send
    assert mark_to_send("QC_Reads_Anchor", "MLST_with_metadata") == "QC_Reads_Anchor"      # a tab changed: the page shows the old table
    assert mark_to_send("Quality_metrics", "Quality_metrics") is None                       # the click is already shown: no echo
    assert mark_to_send("QC_Reads_Anchor", None) == "QC_Reads_Anchor"                       # nothing shown yet
    assert mark_to_send(None, "Quality_metrics") is None                                    # nothing to mark
