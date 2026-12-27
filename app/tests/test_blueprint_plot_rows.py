"""BLUEPRINT says under the plot preview which rows the plot does not draw, and shows them (D-1854, D-1508 to D-1513).

The words are those of HOME (`app.shared.plot_rows_line`): the test builds the same plot as HOME does (HOME's table, HOME's engine plan) and compares the sentences.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_plot_rows.py -q

# @deps
# consumes: app/blueprint/preview_service.py, app/blueprint/screen.py, app/shared/plot_rows_line.py, app/tests/blueprint_recipe_fixture.py
# doc: .claude/knowledge/decision_ledger.md (D-1854, D-1508 to D-1513)
# @end_deps
"""
import math
from pathlib import Path

import matplotlib.pyplot as plt
import polars as pl
import pytest

from app.blueprint import words
from app.blueprint.preview_service import HEAD_ROWS, Drawn, NotDrawn, PreviewService
from app.blueprint.screen import plot_note_ui, shown_rows_ui
from app.modules.app_root import FOLDERS
from app.modules.orchestrator import DataOrchestrator
from app.shared.plan_composer import compose_plan_book
from app.shared.build import draw_plot, tier1_path_for
from app.shared.engines import PlotEngines
from app.shared.plot_rows_line import place_origins, plot_lines
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_preview_service import home_table, quiet
from blueprint_arch.draft_session import DraftStore
from utils.recipe_graph import build_graph
from utils.recipe_tiers import plot_entries
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

# the plot of the joined table C: x is the group, y the score (NaN, empty, and the line the completion adds)
POINTS = [("        from: C\n        mapping: {x: group}", "        from: C\n        mapping: {x: group, y: score}"), ("plotnine_geom_bar", "plotnine_geom_point")]
STEPS = dict(CLEAN, t2=[], c2=[], p3=[])


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def session_of(tmp_path: Path, changes=POINTS, **data):
    source = write_source(tmp_path / "source", STEPS, **data)
    text = source.read_text(encoding="utf-8")
    for old, new in changes:
        assert old in text, old
        text = text.replace(old, new)
    source.write_text(text, encoding="utf-8")
    return DraftStore(tmp_path / "app" / FOLDERS["blueprint"]).import_recipe(source).session


def drawn_of(session) -> Drawn:
    drawn = PreviewService(session).draw("p")
    assert isinstance(drawn, Drawn), getattr(drawn, "text", drawn)
    return drawn


def homes_lines(session, anchors: Path) -> list:
    """The lines HOME puts under the same plot: its own table and its own engine plan."""
    anchors.mkdir(parents=True, exist_ok=True)
    orch = DataOrchestrator(session.recipe_folder)
    rid = session.recipe_id
    loaded = load_data_analysis_recipe(orch.recipe_file(rid))
    lf = orch.materialize_tier1(rid, "C", tier1_path_for(anchors, rid, "C"), keys=orch.compute_data_analysis_recipe_keys(rid))
    graph, found = build_graph(loaded.raw), []
    draw_plot(PlotEngines(), loaded.raw, "p", lf, before_draw=lambda plot: found.extend(
        plot_lines(plot, place_origins(loaded.raw, graph, lambda: compose_plan_book(orch, rid, loaded), graph.plot_from("p")))))
    return found


RECIPES = sorted(p for p in (Path(__file__).resolve().parents[2] / "testing" / "recipes").glob("*.yaml") if not p.name.endswith(".data.yaml"))


@pytest.mark.parametrize("recipe", RECIPES, ids=lambda p: p.stem)
def test_every_plot_of_the_testing_recipes_says_what_home_says(tmp_path, recipe):
    """The lines, and where every column of the plot's table comes from (D-1512: the same sentence), for every plot of every testing recipe."""
    session = quiet(DraftStore(tmp_path / "blueprint").import_recipe, recipe).session
    service = PreviewService(session)
    anchors = tmp_path / "home"
    anchors.mkdir()
    orch = DataOrchestrator(session.recipe_folder)
    rid = session.recipe_id
    loaded = load_data_analysis_recipe(orch.recipe_file(rid))
    graph = build_graph(loaded.raw)
    plans = compose_plan_book(orch, rid, loaded, graph)
    differences, told = [], 0
    for plot_id in plot_entries(loaded.raw):
        mine = quiet(service.draw, plot_id)
        lf = quiet(home_table, orch, rid, anchors, service.place_of_plot(loaded.raw, plot_id)).lazy()
        homes_origins = place_origins(loaded.raw, graph, lambda: plans, graph.plot_from(plot_id))
        columns = lf.collect_schema().names()
        a, b = homes_origins(columns), quiet(service.origins_of_plot(loaded, plot_id), columns)
        told += sum(origin.kind != "unknown" for origin in a.values())
        if a != b:
            differences.append(f"{plot_id}: origins differ for {[c for c in columns if a.get(c) != b.get(c)]}")
        found: list = []
        try:
            figure = quiet(draw_plot, PlotEngines(), loaded.raw, plot_id, lf, before_draw=lambda plot, f=found, o=homes_origins: f.extend(plot_lines(plot, o)))
        except Exception:       # noqa: BLE001 - HOME refuses the plot: the preview refuses it too
            if isinstance(mine, Drawn):
                differences.append(f"{plot_id}: HOME refuses it and the preview draws it")
            continue
        plt.close(figure)
        if not isinstance(mine, Drawn):
            differences.append(f"{plot_id}: HOME draws it and the preview says {mine.text}")
            continue
        plt.close(mine.figure)
        if [line.text for line in mine.not_drawn] != [line.text for line in found]:
            differences.append(f"{plot_id}: HOME {[x.text for x in found]}, preview {[x.text for x in mine.not_drawn]}")
    assert differences == []
    assert told, "the engine's plan tells where columns come from"


def test_the_lines_are_homes_lines(tmp_path):
    session = session_of(tmp_path)
    mine, homes = drawn_of(session).not_drawn, homes_lines(session, tmp_path / "home")
    assert homes, "the messy data lose rows in this plot"
    assert [line.text for line in mine] == [line.text for line in homes]
    assert "a line was added there to complete the ids" in mine[0].text and "empty in the data" in mine[0].text


# another part of the draft is half written; the plot p itself is sound
SECOND_PLOT = "      q:\n        ui_label: Q\n{source}        mapping: {{x: group}}\n        layers: []\n"
HALF_WRITTEN = {
    "a second plot with a bad from": [("            params: {}\n", "            params: {}\n" + SECOND_PLOT.format(source="        from: no_such_table\n"))],
    "a second plot without from": [("            params: {}\n", "            params: {}\n" + SECOND_PLOT.format(source=""))],
    "an unused join that names a missing table": [("analysis_groups:\n", "  D:\n    ui_label: D\n    from: [T, no_such_table]\n    tier1: {steps: []}\nanalysis_groups:\n")],
}


@pytest.mark.parametrize("change", HALF_WRITTEN.values(), ids=HALF_WRITTEN)
def test_a_half_written_part_elsewhere_costs_only_the_split_by_cause(tmp_path, monkeypatch, change):
    mine = drawn_of(session_of(tmp_path / "half", changes=POINTS + change)).not_drawn
    monkeypatch.setattr(PreviewService, "origins_of_plot", lambda self, loaded, plot_id: lambda columns: {})
    plain = drawn_of(session_of(tmp_path / "sound")).not_drawn   # the sound recipe, with no origin told
    assert [(line.text, line.total) for line in mine] == [(line.text, line.total) for line in plain]
    assert mine[0].total == 4 and mine[0].head is not None


def test_a_fault_of_the_app_in_the_graph_is_still_told(tmp_path, monkeypatch):
    def broken(raw):
        raise TypeError("a fault of the app")
    monkeypatch.setattr("app.blueprint.preview_service.build_graph", broken)
    assert "the count failed inside the app" in drawn_of(session_of(tmp_path)).not_drawn[0].text


def test_the_shown_rows_are_the_rows_of_the_line(tmp_path):
    line = drawn_of(session_of(tmp_path)).not_drawn[0]
    assert line.head is not None and line.total == line.head.height
    # s9 has no line in T, s3 and s5 have an empty score, S2 has NaN: exactly these, with their ids (s4 has an empty group, which the axis draws as a place of its own)
    assert sorted(line.head["sample_id"].to_list()) == ["S2", "s3", "s5", "s9"]
    for row in line.head.iter_rows(named=True):
        assert row["score"] is None or math.isnan(row["score"])


def test_only_the_first_rows_are_kept_and_the_total_is_said(tmp_path):
    many = "sample_id\tgroup\tscore\n" + "".join(f"x{i}\tA\t\n" for i in range(HEAD_ROWS + 30)) + "k\tA\t1.0\n"
    line = drawn_of(session_of(tmp_path, t_data=many, m_data="sample_id\tcountry\nk\tNO\n")).not_drawn[0]
    assert (line.total, line.head.height) == (HEAD_ROWS + 30, HEAD_ROWS)
    assert f"The first {HEAD_ROWS} of {HEAD_ROWS + 30} rows" in str(shown_rows_ui(line))


def test_nothing_is_said_when_every_row_is_drawn(tmp_path):
    full = "sample_id\tgroup\tscore\ns1\tA\t1.0\ns2\tB\t2.0\n"
    drawn = drawn_of(session_of(tmp_path, t_data=full, m_data="sample_id\tcountry\ns1\tNO\ns2\tSE\n"))
    assert drawn.not_drawn == ()
    assert "Show these rows" not in str(plot_note_ui(drawn, show=str))


def test_a_layer_that_says_na_rm_is_silent(tmp_path):
    drawn = drawn_of(session_of(tmp_path, changes=POINTS + [("params: {}", "params: {na_rm: true}")]))
    assert drawn.not_drawn == ()


def test_the_note_has_the_line_and_the_button_and_the_rows_have_their_table(tmp_path):
    drawn = drawn_of(session_of(tmp_path))
    note = str(plot_note_ui(drawn, show=lambda i: f"pick({i})"))
    assert drawn.not_drawn[0].text.split(":")[0] in note and "Show these rows" in note and "pick(0)" in note
    rows = str(shown_rows_ui(drawn.not_drawn[0]))
    assert "All 4 rows" in rows and "<table" in rows and "s9" in rows


def test_a_line_of_one_row_says_this_row_as_home_does():
    one, two = NotDrawn("1 row is not drawn: x.", 1, pl.DataFrame({"a": [1]})), NotDrawn("2 rows are not drawn: x.", 2, pl.DataFrame({"a": [1, 2]}))
    note = str(plot_note_ui(Drawn("p", None, not_drawn=(one, two)), show=lambda i: f"pick({i})"))
    assert note.count("Show this row<") == 1 and note.count("Show these rows<") == 1
    assert words.close_rows(True) == "Close this row" and words.close_rows(False) == "Close these rows"
