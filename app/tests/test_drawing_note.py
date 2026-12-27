"""The note the page gets before a figure is drawn (item 657): what it says, when it is sent, and that HOME and the plot path send it. Headless; the page's
side is `test_drawing_sign_browser.py`.

MUTATIONS each test is made to see: no `immediate=True` (the note would arrive after the figure); no announce in HOME's plot or in the Compare pane;
`before_draw` called after the draw or not at all; a note for a figure with no table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drawing_note.py -q
"""
from functools import partial
from types import SimpleNamespace

import polars as pl
import pytest
from shiny import reactive

import app.handlers.home_theater as home_theater
import app.shared.drawing_note as drawing_note
import app.tests.test_kept_colours_home_export as trial_world
from app.shared import build
from app.tests.home_harness import Home
from app.tests.plot_table_world import Tier3World
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _sent(monkeypatch) -> list:
    sent = []
    monkeypatch.setattr(drawing_note.ui, "insert_ui", lambda ui_, selector, where="beforeEnd", multiple=False, immediate=False, session=None:
                        sent.append(SimpleNamespace(html=str(ui_), selector=selector, immediate=immediate)))
    return sent


def test_the_note_names_the_full_output_id_the_figure_and_the_rows_and_goes_out_at_once(monkeypatch):
    sent = _sent(monkeypatch)
    session = SimpleNamespace(ns=lambda name: f"mod-{name}")
    drawing_note.announce_drawing(session, "plot_figure", "Counts <per> \"year\"", 48000)
    assert len(sent) == 1 and sent[0].immediate and sent[0].selector == f"#{drawing_note.NOTE_HOLDER}"
    html = sent[0].html
    assert 'data-output="mod-plot_figure"' in html and 'data-rows="48000"' in html
    assert "Counts &lt;per&gt; &quot;year&quot;" in html, "the name is text of the recipe, never markup"


def test_a_figure_with_no_table_is_not_announced(monkeypatch):
    sent = _sent(monkeypatch)
    drawing_note.announce_drawing(SimpleNamespace(ns=str), "plot_figure", "x", build.rows_of(SimpleNamespace()))
    drawing_note.announce_drawing(SimpleNamespace(ns=str), "plot_figure", "x", build.rows_of("figure"))
    assert sent == []
    assert build.rows_of(SimpleNamespace(data=pl.DataFrame({"a": [1, 2]}))) == 2
    assert build.rows_of(SimpleNamespace(data=pl.DataFrame({"a": []}))) == 0, "an empty table has 0 rows, which is said"


def test_the_shell_has_the_holder_and_loads_the_script():
    from htmltools import TagList
    from app.src.ui import app_ui
    rendered = TagList(app_ui).render()
    assert f'id="{drawing_note.NOTE_HOLDER}"' in rendered["html"]
    assert any("/drawing_sign.js" in str(d.head) for d in rendered["dependencies"] if d.head)      # `head_content` is a dependency of the page


def test_homes_plot_and_the_original_pane_announce_their_own_output_before_they_return(tmp_path, monkeypatch):
    home = Home(Tier3World(tmp_path), monkeypatch, view="T3", subtab="subtab_p_steps")
    monkeypatch.setattr(home_theater, "show_draw_errors", lambda figure, **kw: SimpleNamespace(data=pl.DataFrame({"a": [1, 2, 3]})))
    calls = []
    monkeypatch.setattr(home_theater, "announce_drawing", lambda session, output_id, name, rows: calls.append((output_id, name, rows)))
    with reactive.isolate():
        home.outputs["plot_group_p_steps"]()
        home.outputs["plot_group_p_steps_cmp_base"]()
    name = home.entry("p_steps")["ui_label"]
    assert calls == [("plot_group_p_steps", name, 3), ("plot_group_p_steps_cmp_base", name, 3)]


@pytest.mark.parametrize("compare, words", [(True, ("Audited", "Original")), (False, (None, None))], ids=["compare", "one pane"])
def test_in_compare_each_pane_says_which_one_is_being_drawn(tmp_path, monkeypatch, compare, words):
    home = Home(Tier3World(tmp_path), monkeypatch, view="T3", mode="audit", subtab="subtab_p_steps",
                flags=("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled"), inputs={"audit_compare": compare})
    monkeypatch.setattr(home_theater, "show_draw_errors", lambda figure, **kw: SimpleNamespace(data=pl.DataFrame({"a": [1]})))
    calls = []
    monkeypatch.setattr(home_theater, "announce_drawing", lambda session, output_id, name, rows: calls.append((output_id, name)))
    with reactive.isolate():
        home.effects["_track_compare_input"]()
        home.outputs["plot_group_p_steps"]()
        home.outputs["plot_group_p_steps_cmp_base"]()
    name = home.entry("p_steps")["ui_label"]
    audited, original = (name if word is None else f"{name} ({word})" for word in words)
    assert calls == [("plot_group_p_steps", audited), ("plot_group_p_steps_cmp_base", original)]


def test_in_compare_beside_a_trial_each_pane_says_which_one_is_being_drawn(tmp_path, monkeypatch):
    monkeypatch.setattr(trial_world, "Home", partial(Home, inputs={"audit_compare": True}))
    h = trial_world.trial_home(tmp_path, monkeypatch)
    monkeypatch.setattr(home_theater, "show_draw_errors", lambda figure, **kw: SimpleNamespace(data=pl.DataFrame({"a": [1]})))
    names = []
    monkeypatch.setattr(home_theater, "announce_drawing", lambda session, output_id, name, rows: names.append(name))
    with reactive.isolate():
        h.effects["_track_compare_input"]()
        h.outputs["plot_group_p_table"]()
        h.outputs["plot_group_p_table_cmp_base"]()
    name = h.entry("p_table")["ui_label"]
    assert names == [f"{name} (TRIAL)", f"{name} (Before this step)"]


def test_the_plot_path_calls_before_draw_between_building_and_drawing(monkeypatch):
    order = []
    monkeypatch.setattr("viz_factory.checked_plot.draw_checked", lambda plot, plot_id: order.append(("draw", plot)) or "figure")
    factory = SimpleNamespace(render=lambda lf, recipe, plot_id: order.append(("build", plot_id)) or "plot")
    raw = {"analysis_groups": {"g": {"plots": {"p": {"ui_label": "P"}}}}}
    assert build.draw_plot(factory, raw, "p", pl.DataFrame({"a": [1]}).lazy(), before_draw=lambda plot: order.append(("say", plot))) == "figure"
    assert order == [("build", "p"), ("say", "plot"), ("draw", "plot")]
