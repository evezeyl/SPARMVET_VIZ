"""An empty table is valid (a filter or an audit removal may take every row): the figure of every Gallery example is drawn, with a colour or a fill mapped too.
Where plotnine cannot draw a figure of no row, the figure says so in one sentence and names no remedy; HOME and the export name the audit step that took the rows."""
import contextlib
import copy
import io
import zipfile
from pathlib import Path

import matplotlib
import pytest
import polars as pl

matplotlib.use("Agg")

import app.handlers.home_theater as home_theater  # noqa: E402
from app.modules.audit_run import run_audit  # noqa: E402
from app.modules.no_row_reason import why_no_row  # noqa: E402
from app.modules import no_row_reason  # noqa: E402
from app.modules.audit_view import PlaceAudit  # noqa: E402
from app.modules.no_row_reason import TRIAL_SENTENCE  # noqa: E402
from app.shared.opening_build import run_opening  # noqa: E402
from app.modules.session_manager import make_audit_step  # noqa: E402
from app.shared.build import draw_plot_proof  # noqa: E402
from app.tests.audit_export_harness import FLAGS, audit_kwargs  # noqa: E402
from app.tests.home_harness import Home  # noqa: E402
from app.tests.plot_table_world import KEEP_FROM_2, Tier3World  # noqa: E402
from app.tests.test_export_download_path import _download_function, _run  # noqa: E402
from app.modules.gallery_examples import _build, stage_example  # noqa: E402
from app.modules.orchestrator import DataOrchestrator  # noqa: E402
from app.shared.engines import PlotEngines  # noqa: E402
from app.shared.plot_rows_line import has_no_row  # noqa: E402
from assets.scripts import recipe_pictures  # noqa: E402
from utils.audit_copy import add_step, start_audit  # noqa: E402
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe  # noqa: E402
from viz_factory.checked_plot import draw_checked, show_draw_errors  # noqa: E402
from shiny import reactive  # noqa: E402
from viz_factory.errors import NO_ROW_SENTENCE, NoRowToDraw  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / "assets" / "gallery_data"
EXAMPLES = sorted(p.name for p in GALLERY.iterdir() if (p / "data_analysis_recipe.yaml").is_file())

# plotnine cannot draw these with no row (a facet, a log axis, a statistic that needs a value), with or without a colour
NOT_DRAWN_WITH_NO_ROW = {
    "beeswarm_sina", "boxplot_faceted", "boxplot_simple", "ecdf", "freqpoly", "point_faceted", "qq_plot", "ridgeline_advanced",
    "violin_boxplot", "violin_faceted", "violin_simple",
}


def _draw(table, raw, plot_id):
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            draw_checked(PlotEngines().render(table.lazy(), raw, plot_id), plot_id)
        finally:
            matplotlib.pyplot.close("all")


def _with_mapped(raw, plot_id, role, column):
    changed = copy.deepcopy(raw)
    group = next(g for g in changed["analysis_groups"].values() if plot_id in g["plots"])
    group["plots"][plot_id].setdefault("mapping", {}).setdefault(role, column)
    return changed


@pytest.mark.parametrize("example", EXAMPLES)
def test_a_gallery_figure_of_an_empty_table_is_drawn(example, tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        raw, plot_id, table = _build(GALLERY / example, tmp_path)
        empty = table.collect().head(0)
    cases = [raw] + [_with_mapped(raw, plot_id, role, empty.columns[0]) for role in ("fill", "color")]
    for case in cases:
        if example in NOT_DRAWN_WITH_NO_ROW:   # an entry that starts to draw fails here and leaves the set
            with pytest.raises(NoRowToDraw) as stopped:
                _draw(empty, case, plot_id)
            assert str(stopped.value) == NO_ROW_SENTENCE
        else:
            _draw(empty, case, plot_id)
            assert has_no_row(PlotEngines().render(empty.lazy(), case, plot_id)), "the figure of no row would get no sentence under it"


@pytest.mark.parametrize("example, role", [("bar_simple", "fill"), ("stacked_bar", "fill"), ("point_simple", "color")])
def test_an_audit_removal_that_takes_every_row_leaves_a_figure(example, role, tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        recipe_path = stage_example(GALLERY / example, tmp_path / "work")
        clear_data_analysis_recipe_cache()
        orchestrator = DataOrchestrator(recipe_path.parent)
        loaded = load_data_analysis_recipe(recipe_path)
        raw, plot_id, table = _build(GALLERY / example, tmp_path / "read")
        column = table.collect().columns[0]
        mapped = _with_mapped(raw, plot_id, role, column)
        audit = start_audit(loaded.raw, "1a2b3c4d")
        entry = next(g for g in raw["analysis_groups"].values() if plot_id in g["plots"])["plots"][plot_id]
        place = f"T1:{entry['from']}"
        values = table.collect()[column].unique().to_list()
        add_step(audit, place, {"action": "modif_filter", "column": column, "op": "not_in", "value": values, "na": "remove"}, "no row left")
        clear_data_analysis_recipe_cache()
        run = run_audit(orchestrator, example, audit.recipe, tmp_path / "anchors", tmp_path / "audit")
        removed = run.plot_table(plot_id).collect()
    assert removed.height == 0, "a removal that takes every row (a test of nothing otherwise)"
    _draw(removed, mapped, plot_id)
    clear_data_analysis_recipe_cache()


# the shipped plots that split into panels by a column: plotnine has no panel to make from no row
FACETED_SHIPPED_PLOTS = {
    "assembly_quality_dotplot", "phenotype_genome_length_fragmentation", "miaou", "qa_facet_by_mapping",   # facet_wrap or facet_by
    "amr_heatmap", "disinfectant_heatmap", "resfinder_by_sequence_type", "virulence_by_sequence_type",   # facet_grid
}


def test_every_shipped_figure_of_an_empty_table_is_drawn(tmp_path, monkeypatch):
    original = PlotEngines.render

    kept = []       # whether each figure of no row is told from a figure with rows, which is what puts the sentence under it

    def render_no_row(self, df, recipe, plot_id, **arguments):
        plot = original(self, df.head(0), recipe, plot_id, **arguments)
        kept.append(has_no_row(plot))
        return plot

    monkeypatch.setattr(PlotEngines, "render", render_no_row)
    recipes, _ = recipe_pictures.discover([ROOT / folder for folder in recipe_pictures.DEFAULT_RECIPE_DIRS])
    palettes = recipe_pictures.load_palettes(ROOT / recipe_pictures.DEFAULT_PALETTES)
    drawn, failed = [], {}
    for recipe_id, path in recipes:
        for record in recipe_pictures.draw_recipe(recipe_id, path, palettes, tmp_path, recipe_pictures.DEFAULT_SIZE, 1):
            if record["status"] == "drawn":
                drawn.append(record["key"])
            elif record["status"] == "error":   # "rejected" is HOME's gate on the recipe itself, not the drawing
                failed[record["plot"]] = record["error"]
    assert drawn, "no shipped figure was drawn (a test of nothing otherwise)"
    assert kept and all(kept)
    assert set(failed) == FACETED_SHIPPED_PLOTS, failed
    assert all(error.endswith(NO_ROW_SENTENCE) for error in failed.values()), failed


# --- the words ------------------------------------------------------------------------------------------------------------------------------------------------------
def _picture_words(figure):
    return " ".join(text.get_text() for text in figure.texts).replace("\n", " ")


def _violin(rows, **layers_extra):
    raw = {"plot_engine": "python-plotnine", "plot_defaults": {}, "plots": {"v": {"mapping": {"x": "g", "y": "v"}, "layers": [
        {"name": "plotnine_geom_violin"}, {"name": "modif_scale_y_continuous", "params": {"trans": "log2"}}], **layers_extra}}}
    return PlotEngines().render(pl.DataFrame(rows, schema={"g": pl.String, "v": pl.Float64}).lazy(), raw, "v")


def test_the_figure_in_home_holds_the_sentence_and_what_took_the_rows_and_no_remedy():
    seen = []
    with contextlib.redirect_stdout(io.StringIO()):
        plot = show_draw_errors(_violin({"g": [], "v": []}), on_error=seen.append, why_no_row=lambda: "After the audit step S, no row is left.")
        words = _picture_words(plot.draw())
    assert f"{NO_ROW_SENTENCE} After the audit step S, no row is left." in " ".join(words.split()), words
    assert "Fix" not in words and "Suggestion" not in words and "facet" not in words, words
    assert seen[0].pipeline_error.problem.startswith("Plot 'v': ")      # the Alerts panel says which plot


def test_a_violin_of_one_value_names_the_violin_and_remedies_that_draw():
    with contextlib.redirect_stdout(io.StringIO()):
        with pytest.raises(Exception) as stopped:
            draw_checked(_violin({"g": ["a"], "v": [4.0]}), "v")
    message = str(stopped.value)
    assert "two different values" in message and "plotnine_geom_point" in message and "trans" not in message, message
    with contextlib.redirect_stdout(io.StringIO()):
        draw_checked(_violin({"g": ["a", "a"], "v": [4.0, 8.0]}), "v")      # the first remedy
        draw_checked(_violin({"g": ["a"], "v": [4.0]}, layers=[{"name": "plotnine_geom_point"}, {"name": "modif_scale_y_continuous", "params": {"trans": "log2"}}]), "v")   # the second
    matplotlib.pyplot.close("all")


def _facet_world(root):
    """The staged recipe of `plot_table_world`, its plot `p_plain` split into panels (which plotnine cannot do with no row)."""
    world = Tier3World(root, tier2=(KEEP_FROM_2,))
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    head, plain = text.split("      p_plain:")
    recipe.write_text(head + "      p_plain:" + plain.replace("          - name: plotnine_geom_bar\n            params: {}\n",
                      "          - name: plotnine_geom_bar\n            params: {}\n          - name: plotnine_facet_wrap\n            params: {facets: sample_id}\n"))
    assert "plotnine_facet_wrap" in recipe.read_text()
    clear_data_analysis_recipe_cache()
    return world


def _step(value, column="score", op="ge"):
    return make_audit_step("filter_row", {"column": column, "op": op, "value": value, "dtype": "Int64", "na": "remove"}, reason="r", place="T1:T", started_from="subtab_p_plain")


def test_the_step_that_took_the_last_row_is_named_and_not_an_earlier_one(tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
        raw = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").raw
        some, rest = _step(4), _step(9)
        reason = why_no_row(world.orch, "tiny", world.anchors, raw, "p_plain", [some, rest])
        none = why_no_row(world.orch, "tiny", world.anchors, raw, "p_plain", [some])
    assert reason.startswith("After the audit step \"") and reason.endswith("no row is left.") and "9" in reason and "4" not in reason.split('"')[1], reason
    assert none == ""
    clear_data_analysis_recipe_cache()


def test_home_hands_the_step_to_the_figure(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
        home = Home(world, monkeypatch, mode="audit", flags=("interactivity_enabled", "t3_sandbox_enabled"), subtab="subtab_p_plain",
                    home_state={"audit_pipeline": [_step(9)]})
        handed = {}
        monkeypatch.setattr(home_theater, "show_draw_errors", lambda figure, **kw: handed.update(kw) or figure)
        assert home.plot("p_plain").height == 0
        reason = handed["why_no_row"]()
    assert reason.startswith('After the audit step "') and reason.endswith("no row is left."), reason
    clear_data_analysis_recipe_cache()


def test_an_empty_table_in_exploration_is_reported_with_where_it_was_found(tmp_path, monkeypatch):
    """The same figure on other data, recipe or session is another finding: the report carries them also with no audit step."""
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
        reported, handed = [], {}
        monkeypatch.setattr("app.modules.plot_issue_reporter.make_issue_reporter", lambda *a, **kw: lambda entry, message, kind="error", scope=None: reported.append(scope))
        home = Home(world, monkeypatch, mode="exploration", subtab="subtab_p_plain")
        monkeypatch.setattr(home_theater, "show_draw_errors", lambda figure, **kw: handed.update(kw) or figure)
        home.plot("p_plain")
        with reactive.isolate():
            handed["on_error"](NoRowToDraw("p_plain"))
    assert len(reported) == 1 and reported[0] is not None and len(reported[0]) == 3 and reported[0][2], reported
    clear_data_analysis_recipe_cache()


def test_the_export_says_the_same_sentence_at_the_place_of_the_figure(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
        view = world.orch.compute_data_analysis_recipe_keys("tiny")
        notes = []
        made = _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS, **audit_kwargs(world, [_step(9)])))
    archive = zipfile.ZipFile(io.BytesIO(made[0]))
    members = {n.split("/", 1)[-1]: archive.read(n).decode("utf-8", "replace") for n in archive.namelist() if n.endswith((".txt", ".qmd"))}
    stub = next(text for name, text in members.items() if name.endswith("p_plain_ERROR.txt"))
    for text in (stub, members["report.qmd"]):
        flat = " ".join(text.split()).replace("\\", "")
        assert NO_ROW_SENTENCE in flat and "no row is left" in flat, text[-800:]
    assert "facet" not in stub
    clear_data_analysis_recipe_cache()


def _counted_replays(monkeypatch):
    """The number of audit steps of each replay `why_no_row` makes."""
    no_row_reason._ANSWERS.clear()
    replays = []
    real = PlaceAudit.plot_lazy
    monkeypatch.setattr(PlaceAudit, "plot_lazy", lambda self, rid, pid, nodes, plans=None: replays.append(len(nodes)) or real(self, rid, pid, nodes, plans))
    return replays


def _ask(world, nodes, tried=False):
    raw = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").raw
    with contextlib.redirect_stdout(io.StringIO()):
        return why_no_row(world.orch, "tiny", world.anchors, raw, "p_plain", nodes, tried=tried)


def test_the_step_being_tried_is_named_only_when_the_table_had_rows_before_it(tmp_path):
    no_row_reason._ANSWERS.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
    assert _ask(world, [], tried=True) == TRIAL_SENTENCE
    assert _ask(world, [_step(4)], tried=True) == TRIAL_SENTENCE          # the added step leaves rows: the trial takes the rest
    assert "audit step" in _ask(world, [_step(9)], tried=True)            # an added step left no row: it is named, not the trial
    world.write_data("sample_id\tgroup\tscore\n")
    clear_data_analysis_recipe_cache()
    assert _ask(world, [], tried=True) == "" and _ask(world, [_step(4)], tried=True) == ""
    clear_data_analysis_recipe_cache()


def test_the_step_is_found_in_few_replays_and_the_answer_is_kept(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
    replays = _counted_replays(monkeypatch)
    nodes = [_step(n) for n in (0, 1, 2, 3, 4, 9, 0, 1)]                 # the sixth leaves no row
    first = _ask(world, nodes)
    assert '"' in first and "9" in first.split('"')[1], first
    assert 0 < len(replays) <= 4, replays
    replays.clear()
    assert _ask(world, nodes) == first and replays == [], "the same steps and data are not run again"
    assert _ask(world, nodes[:5] + nodes[6:]) == "" and replays, "other steps are"
    replays.clear()
    world.write_data("sample_id\tgroup\tscore\ns1\ta\t5\n")
    clear_data_analysis_recipe_cache()
    _ask(world, nodes)
    assert replays, "other data are"
    clear_data_analysis_recipe_cache()


def test_a_large_table_has_no_step_named(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
    replays = _counted_replays(monkeypatch)
    monkeypatch.setattr(no_row_reason, "ROW_LIMIT", 1)
    assert _ask(world, [_step(9)]) == "" and replays == []
    clear_data_analysis_recipe_cache()


def test_a_fault_of_the_replay_leaves_the_sentence_of_the_figure(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
    no_row_reason._ANSWERS.clear()

    def full(*args, **kwargs):
        raise OSError("No space left on device")

    monkeypatch.setattr(PlaceAudit, "plot_lazy", full)
    assert _ask(world, [_step(9)]) == ""
    seen = []
    with contextlib.redirect_stdout(io.StringIO()):
        plot = show_draw_errors(_violin({"g": [], "v": []}), on_error=seen.append, why_no_row=lambda: _ask(world, [_step(9)]))
        plot.draw(show=False)
    matplotlib.pyplot.close("all")
    assert [str(e) for e in seen] == [NO_ROW_SENTENCE]
    assert NoRowToDraw("p").pipeline_error.severity == "warning", "an empty table is valid: not listed as an error"
    clear_data_analysis_recipe_cache()


def test_the_opening_of_a_recipe_with_an_empty_data_table_has_no_problem(tmp_path):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)
        world.write_data("sample_id\tgroup\tscore\n")
        clear_data_analysis_recipe_cache()
        loaded = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
        keys = world.orch.compute_data_analysis_recipe_keys("tiny")
        drawn = []

        def draw(plot_id, table):
            drawn.append(plot_id)
            draw_plot_proof(PlotEngines(), loaded.raw, plot_id, table)

        result = run_opening(world.orch, "tiny", loaded.raw, keys, world.anchors, draw=draw)
    assert "p_plain" in drawn and result.problems == [] and not result.stopped, (result.problems, result.stopped)
    clear_data_analysis_recipe_cache()
