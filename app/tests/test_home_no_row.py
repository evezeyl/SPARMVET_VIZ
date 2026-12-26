"""The sentence under a HOME figure whose table has no row (question 117 A, item 680).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_no_row.py -q

# @deps
# consumes: app/handlers/home_theater.py, app/shared/plot_rows_line.py, libs/viz_factory/src/viz_factory/checked_plot.py
# @end_deps
"""
import contextlib
import io

import polars as pl
from shiny import reactive

from app.handlers import home_theater
from app.modules.audit_trial import PlaceTrial
from app.tests.home_harness import Home
from app.tests.plot_table_world import KEEP_FROM_2, Tier3World
from app.tests.test_empty_table_draws import _facet_world, _step
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.errors import NO_ROW_SENTENCE

FLAGS = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled")


def _home(world, monkeypatch, steps):
    home = Home(world, monkeypatch, mode="audit", flags=FLAGS, subtab="subtab_p_plain", home_state={"audit_pipeline": steps})
    from app.shared.engines import PlotEngines
    factory = PlotEngines()
    home.factory.render.side_effect = lambda lf, raw, plot_id, **kw: factory.render(lf, raw, plot_id, **kw)
    return home


def _under(home, output_id):
    with reactive.isolate():
        return str(home.outputs[output_id]())


def test_an_empty_figure_has_the_sentence_and_the_step_and_the_original_beside_it_has_none(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = Tier3World(tmp_path, tier2=(KEEP_FROM_2,))
        clear_data_analysis_recipe_cache()
        home = _home(world, monkeypatch, [_step(9)])
        audited, original = _under(home, "plot_facts_p_plain"), _under(home, "plot_facts_p_plain_cmp_base")
    assert NO_ROW_SENTENCE in audited and "After the audit step" in audited and "no row is left" in audited, audited
    assert NO_ROW_SENTENCE not in original, original
    clear_data_analysis_recipe_cache()


def test_a_figure_with_rows_has_no_sentence(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = Tier3World(tmp_path, tier2=(KEEP_FROM_2,))
        clear_data_analysis_recipe_cache()
        home = _home(world, monkeypatch, [])
        assert NO_ROW_SENTENCE not in _under(home, "plot_facts_p_plain")
    clear_data_analysis_recipe_cache()


def test_a_figure_that_cannot_be_drawn_says_it_itself_and_nothing_is_written_under_it(tmp_path, monkeypatch):
    with contextlib.redirect_stdout(io.StringIO()):
        world = _facet_world(tmp_path)          # plotnine cannot split an empty table into panels: the sentence is in the figure
        home = _home(world, monkeypatch, [_step(9)])
        assert NO_ROW_SENTENCE not in _under(home, "plot_facts_p_plain")
    clear_data_analysis_recipe_cache()


def test_beside_a_trial_the_left_picture_says_which_added_step_took_the_rows(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(home_theater, "define_trial_server", lambda *a, **kw: seen.update(kw))
    monkeypatch.setattr(PlaceTrial, "trial_plot", lambda self, plot_id: pl.LazyFrame())      # the step being tried reaches the plot
    with contextlib.redirect_stdout(io.StringIO()):
        world = Tier3World(tmp_path, tier2=(KEEP_FROM_2,))
        clear_data_analysis_recipe_cache()
        home = _home(world, monkeypatch, [_step(9)])
        with reactive.isolate():
            seen["trial_state"].set(object())
        left = _under(home, "plot_facts_p_plain_cmp_base")
        with reactive.isolate():
            seen["trial_left_original"].set(True)
        original = _under(home, "plot_facts_p_plain_cmp_base")
    assert NO_ROW_SENTENCE in left and "After the audit step" in left, left
    assert NO_ROW_SENTENCE not in original, original
    clear_data_analysis_recipe_cache()
