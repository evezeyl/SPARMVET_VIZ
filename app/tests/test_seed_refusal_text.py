"""A refused seed is told to the user in the one error form, with the fix, where the user looks (SEED-HOLDS-1, S1).

`random_state: null`, the word random and any text that is not a whole number are refused (Eve, 2026-11-15: every seed
that is used is written). Three places show it, and each must say the problem AND the fix:

- the plot factory raises one `VisualizationError` built by `plot_failure()`: "Plot 'p', layer 1 (plotnine_geom_point): ... Fix: ...";
- HOME draws "Render error" + that message (the one error picture) in the plot's place, and the Blueprint preview shows "Render error: " + the same
  message (a test below runs HOME's render handler with a refused draw and reads the figure and the alerts panel);
- a recipe that writes it does not pass the load gate: HOME lists it among the rejected recipes with the checker's problem
  and its tip (`rejected_recipe_text`), and Blueprint's Validate shows the same problems.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_seed_refusal_text.py -q
"""
import re
from pathlib import Path

import matplotlib
import polars as pl
import pytest
from shiny import reactive

matplotlib.use("Agg")

from app.modules.data_analysis_recipe_validator import rejected_recipe_text
from app.shared.gate import validate_data_analysis_recipe
from app.tests.tiny_recipe import tiny_recipe, write_tiny
from utils.errors import VisualizationError
from viz_factory.viz_factory import VizFactory

ROOT = Path(__file__).resolve().parents[2]
TABLE = pl.DataFrame({"g": ["a", "b", "a", "b"], "v": [1.0, 2.0, 3.0, 4.0]})


def refusal(layers, plot_defaults=None) -> VisualizationError:
    recipe = {"plots": {"p": {"mapping": {"x": "g", "y": "v"}, "layers": layers}}, "plot_defaults": plot_defaults or {}}
    with pytest.raises(VisualizationError) as raised:
        VizFactory().render(TABLE, recipe, "p")
    return raised.value


@pytest.mark.parametrize("written", [None, "random", "abc", 1.5])
def test_the_factory_says_plot_layer_problem_and_fix_in_the_one_form(written):
    """A `modif_` layer brings its own seed, so a written value that is no number is the one refused: the form of S1."""
    error = refusal([{"name": "modif_geom_jitter", "params": {"random_state": written}}])
    text = str(error)
    assert re.match(r"^Plot 'p', layer 1 \(modif_geom_jitter\): random_state is .*, but a seed is a number from 0 to 4294967295\. Fix: write a number: random_state: 0", text), text
    assert error.tip.startswith("write a number: random_state: 0") and "Fix:" not in error.tip
    assert error.pipeline_error.who == "data_analysis_recipe_author" and error.pipeline_error.surface == "plot_overlay"


@pytest.mark.parametrize("written", [None, "random", "abc", 1.5])
def test_an_exact_layer_with_a_seed_that_is_no_number_says_problem_and_both_ways_to_fix(written):
    """D-1603: an exact random layer has no seed of its own, so its refusal also names plot_defaults as the other place for the seed."""
    error = refusal([{"name": "plotnine_geom_point", "params": {"position": "jitter", "random_state": written}}])
    text = str(error)
    assert re.match(r"^Plot 'p', layer 1 \(plotnine_geom_point\): plotnine_geom_point draws random numbers and brings no seed of its own: random_state is .*, but a seed is a number from 0 to 4294967295\. Fix: write random_state: 0 ", text), text
    assert "plot_defaults" in text and error.tip.startswith("write random_state: 0") and "Fix:" not in error.tip
    assert error.pipeline_error.who == "data_analysis_recipe_author" and error.pipeline_error.surface == "plot_overlay"


def test_an_exact_layer_with_no_seed_written_says_so_and_how_to_write_one():
    text = str(refusal([{"name": "plotnine_geom_point", "params": {"position": "jitter"}}]))
    assert re.match(r"^Plot 'p', layer 1 \(plotnine_geom_point\): plotnine_geom_point draws random numbers and brings no seed of its own: random_state is not written\. Fix: write random_state: 0 ", text), text
    assert "plot_defaults" in text


def test_the_layer_is_named_by_its_place_in_the_recipe():
    layers = [{"name": "plotnine_geom_point"}, {"name": "modif_geom_sina", "params": {"random_state": None}}]
    assert "layer 2 (modif_geom_sina)" in str(refusal(layers))


def test_a_refused_recipe_default_names_plot_defaults():
    text = str(refusal([{"name": "modif_geom_jitter"}], {"random_state": None}))
    assert text.startswith("Plot 'p', plot_defaults: random_state is None, but a seed is a number from 0 to 4294967295. Fix: write a number")


def test_home_shows_the_whole_message_of_a_render_error(tmp_path, monkeypatch):
    """The real render handler of HOME (`home_harness.Home`), with a plot library that refuses the draw: the figure in the plot's place and the line of the alerts panel both hold
    the problem and the fix."""
    from app.modules import plot_issue_reporter
    from app.tests.home_harness import Home, ViewWorld

    made = {}
    real = plot_issue_reporter.make_issue_reporter

    def keep(session, issues, log):
        made.update(session=session, log=log)
        return real(session, issues, log)

    monkeypatch.setattr(plot_issue_reporter, "make_issue_reporter", keep)
    home = Home(ViewWorld(tmp_path), monkeypatch, subtab="subtab_p_table")
    error = refusal([{"name": "modif_geom_jitter", "params": {"random_state": None}}])
    message = str(error)
    home.factory.render.side_effect = error
    with reactive.isolate():
        figure = home.outputs["plot_group_p_table"]()
    for call in made["session"].on_flushed.call_args_list:      # the alerts are written after the drawing
        call.args[0]()
    drawn = " ".join(t.get_text() for t in figure.texts).replace("\n", " ")
    assert "Plot 'p', layer 1 (modif_geom_jitter)" in drawn and "Fix: write a number: random_state: 0" in drawn, drawn
    with reactive.isolate():
        alerts = [e["msg"] for e in made["log"].get() if e["type"] == "error"]
    assert message in alerts, alerts


def test_home_shows_the_refusal_of_an_exact_layer_without_a_seed_as_it_is():
    layer = [{"name": "plotnine_geom_point", "params": {"position": "jitter"}}]
    message = str(refusal(layer))
    from app.modules.orchestrator import plot_read_error_text
    from app.modules.plot_error_figure import error_figure, readable_error
    home_text = plot_read_error_text({}, "p", refusal(layer))
    assert home_text == message
    shown = " ".join(t.get_text() for t in error_figure("Render error", readable_error(home_text)).texts).replace("\n", " ")
    assert "random_state is not written" in shown and "plot_defaults" in shown


def test_a_recipe_that_writes_it_is_rejected_by_the_gate_with_the_problem_and_the_tip(tmp_path):
    recipe = tiny_recipe()
    recipe["analysis_groups"]["g"]["plots"]["p"]["layers"] = [
        {"name": "plotnine_geom_bar", "params": {}}, {"name": "plotnine_geom_point", "params": {"position": "jitter", "random_state": None}}]
    problems = [str(p) for p in validate_data_analysis_recipe(write_tiny(tmp_path, recipe), name_check=None)]
    seed_problems = [p for p in problems if "a seed is a number" in p]
    assert len(seed_problems) == 1 and "write random_state: 0" in seed_problems[0], problems
    home_says = rejected_recipe_text("m", {"problems": problems, "contact": "the maker"})
    assert "a seed is a number" in home_says and "write random_state: 0" in home_says and "the maker" in home_says
