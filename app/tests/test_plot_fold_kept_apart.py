"""The fold of a plot panel belongs to its recipe, its plot and its mode (two recipes may use the same plot id, D-0771; Exploration and Audit mode each keep their own).

# @deps
# consumes: app/handlers/home_theater.py (the plot cell, its lines, _track_plot_collapse), app/handlers/trial_handlers.py (_follow_made_place), app/tests/home_harness.py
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


def test_the_empty_recipe_leaves_the_plot_cell_its_lines_and_its_fold_alone(tmp_path, monkeypatch):
    """Choosing the empty recipe draws the mounted outputs once more and a late report of a fold can still arrive: nothing raises, and no fold is written."""
    page = mock.MagicMock()
    getattr(page, f"plot_acc_{PLOT}").return_value = []
    h = Home(world_of(tmp_path), monkeypatch, mode="audit", flags=AUDIT, subtab=f"subtab_{PLOT}", input_=page)
    h.inputs["data_analysis_recipe_id"] = ""
    with reactive.isolate():
        for output in (f"plot_cell_{PLOT}", f"plot_facts_{PLOT}"):
            assert "accordion" not in str(h.outputs[output]())
        h.effects["_track_plot_collapse"]()
        assert not h.home_state.get().get("plot_collapse_state")


def test_the_empty_recipe_ends_the_wish_to_follow_a_made_place(tmp_path, monkeypatch):
    h = Home(world_of(tmp_path), monkeypatch, mode="audit", flags=AUDIT, subtab=f"subtab_{PLOT}")
    follow = h.effects["_follow_made_place"]
    wish = dict(zip(follow.__code__.co_freevars, (cell.cell_contents for cell in follow.__closure__)))["_follow"]
    h.inputs["data_analysis_recipe_id"] = ""
    with reactive.isolate():
        wish.set(({"id": "made"}, "tiny", "added"))
        follow()
        assert wish.get() is None


def test_the_empty_recipe_leaves_the_title_of_the_mode_row_empty(tmp_path, monkeypatch):
    """The title can be drawn before the effect that takes the mode row away has run: it says nothing, and nothing raises."""
    h = Home(world_of(tmp_path), monkeypatch, mode="audit", flags=AUDIT, subtab=f"subtab_{PLOT}")
    with reactive.isolate():
        h.effects["_sync_mode_row_shown"]()
        assert "banner-title" in str(h.outputs["home_mode_title_ui"]()), "the row is shown and holds a title"
        h.inputs["data_analysis_recipe_id"] = ""
        assert "banner-title" not in str(h.outputs["home_mode_title_ui"]())
