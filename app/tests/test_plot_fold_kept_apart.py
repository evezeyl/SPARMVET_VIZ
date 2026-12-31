"""The fold of a plot panel belongs to its recipe, its plot and its mode (two recipes may use the same plot id, D-0771; Exploration and Audit mode each keep their own).

# @deps
# consumes: app/handlers/home_theater.py (the plot cell, _track_plot_collapse), app/tests/home_harness.py
# @end_deps
"""
import asyncio
from unittest import mock

from shiny import reactive

from app.tests.home_harness import Home
from app.tests.test_figure_lines import AUDIT, world_of

PLOT = "p_table"
RealEffect = reactive.Effect      # taken before `Home` replaces the decorator, to run the tracker as the app does


def _is_open(h: Home) -> bool:
    with reactive.isolate():
        cell = str(h.outputs[f"plot_cell_{PLOT}"]())
    assert "accordion-collapse" in cell, cell
    return "collapse show" in cell


def test_a_fold_does_not_reach_another_recipe_or_the_other_mode(tmp_path, monkeypatch):
    page = mock.MagicMock()
    getattr(page, f"plot_acc_{PLOT}").return_value = []          # the page says: the panel of this plot is folded
    h = Home(world_of(tmp_path), monkeypatch, mode="exploration", flags=AUDIT, subtab=f"subtab_{PLOT}", input_=page)
    assert _is_open(h)
    with reactive.isolate():
        h.effects["_track_plot_collapse"]()
    assert not _is_open(h)

    h.set(mode="audit")
    assert _is_open(h), "the fold made in Exploration reached Audit mode"
    h.set(mode="exploration")
    assert not _is_open(h)

    h.inputs["data_analysis_recipe_id"] = "another_recipe"          # a recipe that has a plot of the same id
    assert _is_open(h), "the fold of one recipe reached the same plot id of another"
    h.inputs["data_analysis_recipe_id"] = "tiny"
    assert not _is_open(h)


def test_a_change_of_mode_or_recipe_does_not_write_the_old_fold_under_the_new_key(tmp_path, monkeypatch):
    """The real effect: the page keeps the last report of a panel that is gone, and `home_state` is written for many reasons that are not a report of the page."""
    page = mock.MagicMock()
    getattr(page, f"plot_acc_{PLOT}").return_value = []
    h = Home(world_of(tmp_path), monkeypatch, mode="exploration", flags=AUDIT, subtab=f"subtab_{PLOT}", input_=page)
    tracker = RealEffect(h.effects["_track_plot_collapse"])

    def folds() -> dict:
        with reactive.isolate():
            return dict(h.home_state.get().get("plot_collapse_state") or {})

    async def run():
        await reactive.flush()
        assert folds() == {f"tiny|exploration|{PLOT}": False}, "the report of the page is followed"
        for label, change in (("mode", lambda: h.set(mode="audit")), ("recipe", lambda: h.inputs.__setitem__("data_analysis_recipe_id", "another_recipe"))):
            async with reactive.lock():
                change()
                with reactive.isolate():
                    h.home_state.set({**h.home_state.get(), "active_plot_subtab": label})
            await reactive.flush()
            assert folds() == {f"tiny|exploration|{PLOT}": False}, f"a write of home_state after a change of {label} stored the old fold under the new key"

    try:
        asyncio.run(run())
    finally:
        tracker.destroy()
