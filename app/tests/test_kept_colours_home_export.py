"""The app hands the original table to the figure factory, so that the audited figure keeps the colours of the original (item 690).

What a person sees: the group that is left after a step has the colour it had before, on HOME, in Compare and in the export. The colours themselves are
tested in `libs/viz_factory/tests/test_kept_colours.py`; here: WHICH table each caller hands over as `colours_of`, and none when no step changes the table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_kept_colours_home_export.py -q
"""
import io
import sys
import zipfile

import pytest
from shiny import reactive

import app.handlers.home_theater as home_theater
from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.home_harness import Home, ViewWorld
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "t3_audit_enabled")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def without_group_a(place="T1:T"):
    return make_audit_step("filter_row", {"column": "group", "op": "ne", "value": "A", "na": "keep"}, reason="leave out group A", place=place, started_from="subtab_p_table")


def world_of(root):
    world = ViewWorld(root)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("""        from: T
        mapping: {x: group}""", """        from: T
        mapping: {x: group, fill: group}"""))
    clear_data_analysis_recipe_cache()
    return world


def home(tmp_path, monkeypatch, nodes):
    return Home(world_of(tmp_path), monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table",
                home_state={"audit_pipeline": nodes, "audit_saves_count": 0})


def test_home_hands_over_the_original_table_when_a_step_changes_the_plots_table(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [without_group_a()])
    drawn = h.plot("p_table")
    assert sorted(set(drawn["group"])) == ["B"]
    original = h.drawn_kw["p_table"]["colours_of"]
    with reactive.isolate():
        assert original is not None and sorted(set(original().collect()["group"])) == ["A", "B"]


def test_home_hands_over_nothing_when_no_step_changes_the_table(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, [])
    h.plot("p_table")
    assert h.drawn_kw["p_table"].get("colours_of") is None


def test_the_export_draws_the_audited_figure_with_the_original_table_and_the_original_figure_without(tmp_path, monkeypatch):
    from viz_factory.viz_factory import VizFactory
    calls = []
    real = VizFactory.render

    def watched(self, df, recipe, plot_id, *a, **kw):
        of = kw.get("colours_of")
        of = of() if callable(of) else of
        calls.append((plot_id, sorted(set(df.lazy().collect()["group"])) if "group" in df.lazy().collect_schema().names() else None,
                      None if of is None else sorted(set(of.lazy().collect()["group"]))))
        return real(self, df, recipe, plot_id, *a, **kw)

    monkeypatch.setattr(VizFactory, "render", watched)
    world = world_of(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, [without_group_a()])))
    assert "EXPORT_NOT_CREATED.txt" not in "".join(zipfile.ZipFile(io.BytesIO(yielded[0])).namelist())
    drawn = [(groups, of) for plot, groups, of in calls if plot == "p_table"]
    assert (["B"], ["A", "B"]) in drawn, calls                       # the audited figure
    assert all(of is None for groups, of in drawn if groups == ["A", "B"]), calls      # the original figure


def trial_home(tmp_path, monkeypatch, applied=()):
    """HOME with a step being tried (leave out group A) on top of the applied steps `applied`; returns HOME."""
    held = {}
    monkeypatch.setattr(home_theater, "define_trial_server", lambda *a, **kw: held.update(kw))
    h = Home(world_of(tmp_path), monkeypatch, view="T3", mode="audit", flags=(*AUDIT, "comparison_mode_enabled"), subtab="subtab_p_table",
             home_state={"audit_pipeline": list(applied), "audit_saves_count": 0})
    with reactive.isolate():
        result = held["get_trial"]().try_step("tiny", list(applied), [{**without_group_a(), "reason": ""}])
        assert result.error is None, result.error
        held["trial_state"].set(result)
    return h


def test_a_trial_keeps_the_colours_of_the_original(tmp_path, monkeypatch):
    h = trial_home(tmp_path, monkeypatch)
    assert sorted(set(h.plot("p_table")["group"])) == ["B"]
    with reactive.isolate():
        assert sorted(set(h.drawn_kw["p_table"]["colours_of"]().collect()["group"])) == ["A", "B"]


def test_the_compare_pane_before_this_step_keeps_the_colours_of_the_original(tmp_path, monkeypatch):
    h = trial_home(tmp_path, monkeypatch)
    h.drawn.pop("p_table", None)
    with reactive.isolate():
        h.outputs["plot_group_p_table_cmp_base"]()
    original = h.drawn_kw["p_table"]["colours_of"]
    with reactive.isolate():
        assert original is not None and sorted(set(original().collect()["group"])) == ["A", "B"]


def test_an_original_that_cannot_be_read_leaves_the_audited_figure_in_the_export_and_says_it(tmp_path, monkeypatch):
    from app.modules.export_places import PlaceReader
    real = PlaceReader.plot

    def plot(self, plot_id, **kw):
        if sys._getframe(1).f_code.co_name == "<lambda>":   # the read made for the colours; the original figure itself is still read
            raise OSError("the original table cannot be read")
        return real(self, plot_id, **kw)

    monkeypatch.setattr(PlaceReader, "plot", plot)
    world = world_of(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, [without_group_a()])))
    bundle = zipfile.ZipFile(io.BytesIO(yielded[0]))
    names = bundle.namelist()
    assert any(n.endswith("/plots/p_table.png") for n in names), names
    report = bundle.read(next(n for n in names if n.endswith("/report.qmd"))).decode()
    assert "The colours of the original figure could not be read" in report and "can have another colour than in the original" in report
