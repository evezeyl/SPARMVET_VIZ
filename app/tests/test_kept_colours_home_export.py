"""The app hands the original table to the figure factory, so that the audited figure keeps the colours of the original (item 690).

What a person sees: the group that is left after a step has the colour it had before, on HOME, in Compare and in the export. The colours themselves are
tested in `libs/viz_factory/tests/test_kept_colours.py`; here: WHICH table each caller hands over as `colours_of`, and none when no step changes the table.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_kept_colours_home_export.py -q
"""
import io
import zipfile

import pytest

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
    assert original is not None and sorted(set(original.collect()["group"])) == ["A", "B"]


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
