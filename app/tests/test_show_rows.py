"""A line about rows not drawn knows its columns and cause, and "Show these rows" shows those rows in Audit mode and nothing else (D-1854, slices B and C).

The handler is run headless with fakes for Shiny's decorators; the figure is a real one of the plot engine. Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_show_rows.py -q
"""
import re
from types import SimpleNamespace

import polars as pl
import pytest
from shiny import reactive, render

from app.handlers import home_theater
from app.handlers import plot_rows_handlers as P
from app.modules import frame_widths
from app.shared.plot_rows_line import Cause, plot_lines
from app.tests.home_harness import Home
from app.tests.test_kept_colours_home_export import _fresh_cache, without_group_a, world_of  # noqa: F401
from utils.table_keys import clear_data_analysis_recipe_cache
from viz_factory.viz_factory import VizFactory

TABLE = pl.DataFrame({"sample_id": ["a", "b", "c", "d", "e"], "x": [1.0, 2.0, 3.0, 4.0, 5.0], "y": [1.0, None, 3.0, None, 5.0], "site": ["n", "n", "n", "n", "s"]})


def _plot(filters=()):
    entry = {"mapping": {"x": "x", "y": "y"}, "layers": [{"name": "plotnine_geom_point", "params": {}}], **({"filters": list(filters)} if filters else {})}
    return VizFactory().render(TABLE.lazy(), {"plots": {"p": entry}}, "p"), entry


def test_a_line_knows_the_columns_and_the_cause_of_its_rows():
    [line] = plot_lines(_plot()[0])
    assert line.rows == (1, 3) and line.causes == (Cause("no_value", ("y",)),)


class Page:
    """`define_plot_rows_server` with the values HOME hands it; the click is `input["show_rows_click"]`."""

    def __init__(self, monkeypatch, *, filters=(), audit=True, click_open=True):
        self.effects, self.outputs, self.notes, self.key, self.audit = {}, {}, [], ("one",), audit
        self.all_rows = False
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "Effect", lambda fn: self.effects.setdefault(fn.__name__, fn))
        monkeypatch.setattr(render, "ui", lambda fn: self.outputs.setdefault(fn.__name__, fn))
        figure, entry = _plot(filters)
        self.figure = figure
        picture = SimpleNamespace(figure=figure, not_drawn=tuple(plot_lines(figure)))
        built = SimpleNamespace(table=TABLE.lazy(), spec=entry)
        self.shown = reactive.Value(None)
        self.values = {"show_rows_click": ["r", "s", "p", 0]}
        inputs = type("Inputs", (), {"__getitem__": lambda _s, k: (lambda: self.values[k]), "show_rows_back": lambda _s: 1})()
        P.define_plot_rows_server(inputs, lambda fn: fn, None, shown_rows=self.shown, rows_key=lambda: self.key, figures={"p": (lambda: picture, lambda: built)},
                                  click_is_open=lambda clicked, p: click_open, notify=lambda words, **k: self.notes.append(words), in_audit=lambda: self.audit,
                                  all_rows=lambda: self.all_rows, describe=lambda p: ("The figure", "T1: Measures"))

    def run(self, name):
        with reactive.isolate():
            self.effects[name]()

    def rows(self):
        with reactive.isolate():
            return P.shown_rows_now(self.shown, lambda: self.key)


def test_the_rows_of_the_line_are_shown_with_their_ids_and_the_total(monkeypatch):
    page = Page(monkeypatch)
    page.run("_show")
    record = page.rows()
    assert record.rows["sample_id"].to_list() == ["b", "d"] and record.total == 5 and record.rows.columns == TABLE.columns
    with reactive.isolate():
        said = str(page.outputs["shown_rows_ui"]())
    assert "Only 2 of the 5 rows" in said and P.BACK in said and not page.notes


def test_the_rows_are_those_of_the_table_after_the_filters_of_the_plot(monkeypatch):
    page = Page(monkeypatch, filters=[{"column": "sample_id", "op": "ne", "value": "a"}])
    page.run("_show")
    assert page.rows().rows["sample_id"].to_list() == ["b", "d"] and page.rows().total == 4


def test_the_way_back_and_any_change_end_the_view(monkeypatch):
    page = Page(monkeypatch)
    page.run("_show")
    page.run("_back")
    assert page.rows() is None
    page.run("_show")
    page.key = ("another",)      # plot, place, data, recipe, trial or mode: they are all in the key
    assert page.rows() is None, "never shown for another screen, even before the effect ran"
    page.run("_close_when_changed")
    page.key = ("one",)
    assert page.rows() is None, "and it does not come back with the screen"


@pytest.mark.parametrize("given", [{"audit": False}, {"click_open": False}])
def test_nothing_is_shown_outside_audit_mode_or_for_a_click_that_is_out_of_date(monkeypatch, given):
    page = Page(monkeypatch, **given)
    page.run("_show")
    assert page.rows() is None
    assert P.offered(False) is P.SHOW_ROWS_IN_EXPLORATION is False and P.offered(True)


def test_the_line_and_the_title_say_what_the_grid_holds_above_100_rows(monkeypatch):
    page = Page(monkeypatch)
    page.shown.set(P.ShownRows(page.key, pl.DataFrame({"sample_id": [f"r{i}" for i in range(250)]}), 1000, "250 rows are not drawn.", "The figure", "T1: Measures"))
    with reactive.isolate():
        capped, record = str(page.outputs["shown_rows_ui"]()), page.shown.get()
        page.all_rows = True
        whole = str(page.outputs["shown_rows_ui"]())
    assert "first 100 of the 250 rows" in capped and "Only 250" not in capped
    assert "Only 250 of the 1000 rows" in whole
    assert P.rows_note(record, False) == "Rows not drawn: Showing 100 of 250 rows" and P.rows_note(record, True) == "Rows not drawn: 250 rows"
    assert "max. first 100 rows" in P.rows_title(record, False) and "max." not in P.rows_title(record, True)


class Wired:
    """The real `define_server` of HOME on the small world, with the real plot engine; the axis of the figure `p_join` ends at 3, so its row with score 4 is not drawn."""

    def __init__(self, tmp_path, monkeypatch, *, steps=()):
        world = world_of(tmp_path)
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        old = """        mapping: {x: group}
        layers: [{name: plotnine_geom_bar, params: {}}]
      p_steps:"""
        assert recipe.read_text().count(old) == 1
        recipe.write_text(recipe.read_text().replace(old, """        mapping: {x: group, y: score}
        layers: [{name: plotnine_geom_point, params: {}}, {name: plotnine_scale_y_continuous, params: {limits: [0, 3]}}]
      p_steps:"""))
        clear_data_analysis_recipe_cache()
        self.world, self.recipe, self.trial = world, recipe, {}
        real_trial = home_theater.define_trial_server
        monkeypatch.setattr(home_theater, "define_trial_server", lambda *a, **kw: (self.trial.update(kw), real_trial(*a, **kw)))
        self.handed = {}
        real = home_theater.define_plot_rows_server
        monkeypatch.setattr(home_theater, "define_plot_rows_server", lambda *a, **kw: (self.handed.update(kw), real(*a, **kw)))
        self.home = Home(world, monkeypatch, view="T3", mode="audit", flags=("interactivity_enabled", "t3_sandbox_enabled", "t3_audit_enabled"), subtab="subtab_p_join",
                         home_state={"audit_pipeline": list(steps), "audit_saves_count": 0})
        figure = VizFactory()
        self.home.factory.render.side_effect = lambda lf, recipe_dict, plot_id, **kw: figure.render(lf, recipe_dict, plot_id, **kw)

    def facts(self) -> list:
        with reactive.isolate():
            return re.findall(r"<li>(.*?)</li>", str(self.home.outputs["plot_facts_p_join"]()), re.S)

    def key(self):
        with reactive.isolate():
            return self.handed["rows_key"]()


@pytest.mark.parametrize("steps", [(), (without_group_a(),)], ids=["no audit line", "under the audit line"])
def test_home_draws_the_button_on_the_line_of_the_rows_and_on_no_other(tmp_path, monkeypatch, steps):
    items = Wired(tmp_path, monkeypatch, steps=steps).facts()
    with_button = [item for item in items if P.BUTTON_ONE in item]
    assert len(with_button) == 1, items
    assert "limit" in with_button[0] and len(items) == (2 if steps else 1), items
    if steps:
        assert "limit" not in items[0] and "spv-show-rows" not in items[0], "the audit line comes first and has no button"


def test_the_key_of_the_view_changes_with_what_is_on_the_screen(tmp_path, monkeypatch):
    wired = Wired(tmp_path, monkeypatch)
    home, seen = wired.home, [wired.key()]

    def changed(what):
        seen.append(wired.key())
        assert seen[-1] is not None and seen[-1] != seen[-2], what

    home.show("T1:J")
    changed("the table shown")
    with reactive.isolate():
        home.home_state.set({"audit_pipeline": [without_group_a()], "audit_saves_count": 1})
    changed("an audit step")
    home.set(subtab="subtab_p_table")
    changed("the open plot")
    home.inputs["sidebar_nav"] = "gallery"
    with reactive.isolate():
        home.effects["_sync_active_space"]()
    home.inputs["sidebar_nav"] = frame_widths.HOME
    with reactive.isolate():
        home.effects["_sync_active_space"]()
    changed("a visit to another user space")


@pytest.mark.parametrize("what", ["recipe", "data", "trial"])
def test_the_key_of_the_view_changes_with_the_recipe_the_data_and_a_trial(tmp_path, monkeypatch, what):
    wired = Wired(tmp_path, monkeypatch)
    before = wired.key()
    if what == "recipe":
        assert wired.recipe.read_text().count("ui_label: Tiny") == 1
        wired.recipe.write_text(wired.recipe.read_text().replace("ui_label: Tiny", "ui_label: Tiny, edited"))
        clear_data_analysis_recipe_cache()
    elif what == "data":
        wired.world.data_file.write_text(wired.world.data_file.read_text() + "s6\tA\t1\n")
        clear_data_analysis_recipe_cache()
    else:
        with reactive.isolate():
            wired.trial["trial_state"].set(SimpleNamespace(serial=7))
    after = wired.key()
    assert before is not None and after is not None and after != before


def test_rows_of_a_trial_say_trial_and_the_rows_say_what_the_filters_act_on(monkeypatch):
    page = Page(monkeypatch)
    plain = P.ShownRows(page.key, pl.DataFrame({"x": [1]}), 5, "line", "The figure", "T2: Sums", "J: Table, T1")
    trial = P.ShownRows(page.key, pl.DataFrame({"x": [1]}), 5, "line", "The figure", "T2: Sums", "J: Table, T1", True)
    assert "TRIAL, not applied" in P.rows_title(trial, True) and "TRIAL" not in P.rows_title(plain, True)
    page.shown.set(plain)
    with reactive.isolate():
        assert "Filters and Try act on J: Table, T1." in str(page.outputs["shown_rows_ui"]())


def test_home_shows_the_named_rows_in_the_data_preview_and_drops_them_at_a_change(tmp_path, monkeypatch):
    handed = {}
    monkeypatch.setattr(home_theater, "define_plot_rows_server", lambda *a, **kw: handed.update(kw))
    home = Home(world_of(tmp_path), monkeypatch, view="T3", mode="audit", flags=("interactivity_enabled", "t3_sandbox_enabled"), subtab="subtab_p_table")
    with reactive.isolate():
        whole = home.outputs["home_data_preview"]().data
        key = handed["rows_key"]()
        title = home.outputs["home_data_preview_title"]()
        handed["shown_rows"].set(P.ShownRows(key, pl.DataFrame({"only": [1, 2]}), 9, "line", "The figure", "T1: Measures"))
        assert home.outputs["home_data_preview"]().data.columns == ["only"]
        above = home.outputs["home_data_preview_title"]()
        assert "rows of T1: Measures that the figure \"The figure\" does not draw" in above and above != title
        assert "Rows not drawn: 2 rows" in str(home.outputs["home_data_preview_badge"]())
        assert "preview_col_selector" not in str(home.outputs["home_col_selector_ui"]()), "the chooser of the other table is not shown"
        figure, table_name, acts_on, trial = handed["describe"]("p_table")
        assert acts_on and acts_on in title and trial is False, "the rows say on which table the filters act"
        handed["shown_rows"].set(P.ShownRows(key, pl.DataFrame({"only": [1, 2]}), 9, "line", "The figure", "T1: Measures", acts_on, True))
        badge = str(home.outputs["home_data_preview_badge"]())
        assert "TRIAL, not applied" in badge and "spv-view-badge-trial" in badge and "Rows not drawn: 2 rows" in badge
        handed["shown_rows"].set(None)
        assert home.outputs["home_data_preview_title"]() == title, "the table shown before comes back"
        assert "preview_col_selector" in str(home.outputs["home_col_selector_ui"]())
        handed["shown_rows"].set(P.ShownRows(key, pl.DataFrame({"only": [1, 2]}), 9, "line", "The figure", "T1: Measures"))
    home.set(mode="exploration")
    with reactive.isolate():
        assert handed["rows_key"]() != key
        assert "only" not in home.outputs["home_data_preview"]().data.columns and len(whole)
