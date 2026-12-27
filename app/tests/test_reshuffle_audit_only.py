"""Reshuffle belongs to Audit mode (D-0341, D-0019, D-0327): in Exploration the button is not shown and no pin is applied.

"The Reshuffle button of a plot with a random layer is offered only in Audit mode; in Exploration it is not shown, and the plot of Exploration is the
recipe's plot." The pin is an audit step (`home_state["plot_overrides"]`, passed to the render as `seed_pin`). Headless on the real HOME:

- with a pin stored, the Exploration plot is drawn with NO override and equals the "Original" pane of Compare; the audited plot of Audit mode is
  drawn with the pin;
- the button is absent in Exploration and offered in Audit mode (a plot with a random layer, no seed written); a stored pin is neither applied nor
  announced in Exploration (the seed line shows the seed the plot is drawn with);
- the click handler pins nothing in Exploration.

A click carries the recipe and session its button was drawn for (RESHUFFLE-AFTER-RECIPE-SWITCH): when another is open, nothing is written and it is said
(MUTATION R3, the check is left out: the last test fails).

MUTATION R1 (the render passes the pin in every mode): the render tests fail. MUTATION R2 (the button is offered in every mode): the button test
fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_reshuffle_audit_only.py -q
"""
from unittest import mock

import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.home_harness import Home, ViewWorld
from app.tests.live_session import live_session

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
PIN = {"subtab_p_jitter": {"random_state": 7}, "subtab_p_join": {"random_state": 7}}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def home(tmp_path, monkeypatch, mode, pinned, plot="p_jitter", input_=None, session_id=None, session_manager=None):
    state = {"plot_overrides": dict(PIN)} if pinned else {}
    if session_id:
        state["session_id"] = live_session(tmp_path / "user", session_id)
    return Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT, mode=mode, subtab=f"subtab_{plot}", home_state=state, input_=input_,
                session_manager=session_manager)


def clicks(name, recipe="tiny", session=""):
    """The input of a page whose button of the plot `p_table` was drawn for `recipe` and `session` and has been clicked."""
    fake = mock.MagicMock()
    getattr(fake, name).return_value = [recipe, session]
    return fake


def test_with_a_pin_stored_the_exploration_plot_is_drawn_without_it_and_the_audited_plot_with_it(tmp_path, monkeypatch):
    exploration = home(tmp_path / "e", monkeypatch, "exploration", pinned=True)
    exploration.plot("p_join")
    assert exploration.drawn_kw["p_join"].get("seed_pin") is None, "Exploration draws the recipe's plot"
    audit = home(tmp_path / "a", monkeypatch, "audit", pinned=True)
    audit.plot("p_join")
    assert audit.drawn_kw["p_join"].get("seed_pin") == {"random_state": 7}, "the audited plot carries the pin"


def test_the_exploration_plot_equals_the_original_pane_of_compare_when_a_pin_exists(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, "exploration", pinned=True)
    h.plot("p_join")
    exploration_rows, exploration_kw = h.drawn["p_join"], dict(h.drawn_kw["p_join"])
    with reactive.isolate():
        h.outputs["plot_group_p_join_cmp_base"]()
    assert h.drawn["p_join"].equals(exploration_rows)
    original_kw = dict(h.drawn_kw["p_join"])
    assert {k: v for k, v in exploration_kw.items() if k != "seed_pin"} == {k: v for k, v in original_kw.items() if k != "seed_pin"}
    assert exploration_kw.get("seed_pin") == original_kw.get("seed_pin") is None


def test_the_button_is_not_shown_in_exploration_and_is_offered_in_audit_mode(tmp_path, monkeypatch):
    for mode, offered in (("exploration", False), ("audit", True)):
        h = home(tmp_path / mode, monkeypatch, mode, pinned=False)
        with reactive.isolate():
            html = str(h.outputs["plot_reshuffle_p_jitter"]())
        assert ("plot_reshuffle_btn_p_jitter" in html) is offered, mode


def test_a_stored_pin_is_neither_applied_nor_announced_in_exploration(tmp_path, monkeypatch):
    exploration = home(tmp_path / "e", monkeypatch, "exploration", pinned=True)
    with reactive.isolate():
        line = str(exploration.outputs["plot_seed_p_jitter"]())
        assert "seed 0, default" in line and "pinned" not in line and "Remove the pinned seed" not in line
    audit = home(tmp_path / "a", monkeypatch, "audit", pinned=True)
    with reactive.isolate():
        line = str(audit.outputs["plot_seed_p_jitter"]())
        assert "seed 7" in line and "Remove the pinned seed" in line
        assert "plot_reshuffle_btn_p_jitter" not in str(audit.outputs["plot_reshuffle_p_jitter"]()), "already pinned: not offered again"


def pinned_after_click(tmp_path, monkeypatch, mode, session):
    manager = mock.MagicMock()
    manager.changed_elsewhere.return_value = False      # nobody else wrote the session (item 665)
    manager.deleted.return_value = False
    manager.folder_away.return_value = None
    manager.not_loaded.return_value = (0, 0)
    h = home(tmp_path, monkeypatch, mode, pinned=False, plot="p_table", input_=clicks("plot_reshuffle_click_p_table", session=session), session_id=session, session_manager=manager)
    with reactive.isolate():
        h.effects["_handle_reshuffle"]()
        overrides = h.home_state.get().get("plot_overrides", {})
    return "random_state" in overrides.get("subtab_p_table", {})


def test_a_pin_whose_line_cannot_be_written_in_the_log_is_not_made_and_the_app_asks(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr("shiny.ui.modal_show", lambda m: asked.append(m))
    assert pinned_after_click(tmp_path, monkeypatch, "audit", session="") is False, "a view with no session has no log (item 577)"
    assert asked


def test_the_click_pins_nothing_in_exploration_and_pins_in_audit_mode(tmp_path, monkeypatch):
    # the first plot of the recipe is p_table: its Reshuffle handler is the one captured by name
    for mode, pinned in (("exploration", False), ("audit", True)):
        assert pinned_after_click(tmp_path / mode, monkeypatch, mode, session="s_pin") is pinned, mode
    logs = list(tmp_path.rglob("s_pin.audit_log.jsonl"))
    assert len(logs) == 1 and logs[0].read_text(encoding="utf-8").count('"step_added"') == 1, "the line of the one pin, written in Audit mode only"


@pytest.mark.parametrize("recipe, session", [("another_recipe", ""), ("tiny", "another_session")])
@pytest.mark.parametrize("handler, name", [("_handle_reshuffle", "plot_reshuffle_click_p_table"), ("_handle_unpin", "plot_unpin_click_p_table")])
def test_a_click_drawn_for_another_recipe_or_session_writes_nothing_and_says_so(tmp_path, monkeypatch, handler, name, recipe, session):
    pinned = handler == "_handle_unpin"
    h = home(tmp_path, monkeypatch, "audit", pinned=False, plot="p_table", input_=clicks(name, recipe, session))
    with reactive.isolate():
        if pinned:
            h.home_state.set({"plot_overrides": {"subtab_p_table": {"random_state": 7}}})
        before = h.home_state.get()
        h.effects[handler]()
        assert h.home_state.get() == before
    assert len(h.notes) == 1 and "was not done for the plot 'p_table'" in h.notes[0][1], h.notes


def test_a_click_that_overtakes_the_change_of_recipe_writes_nothing(tmp_path, monkeypatch):
    """The selector already holds another recipe, but the audit steps in the state are still those of the recipe before (the sync has not run): a click drawn for the new recipe
    must not write into them. MUTATION R3: the `_steps_recipe` half of `_click_is_for_what_is_open` removed."""
    fake = mock.MagicMock()
    sessions = mock.MagicMock()
    sessions.location_4 = tmp_path / "user"      # where the sync writes its log: not a folder named after the mock, in the project
    h = home(tmp_path, monkeypatch, "audit", pinned=False, plot="p_table", input_=fake, session_manager=sessions)
    with reactive.isolate():
        h.effects["_sync_session_provenance"]()      # the steps in the state are now those of the recipe `tiny`
        h.inputs["data_analysis_recipe_id"] = "other_recipe"
        fake.plot_reshuffle_click_p_table.return_value = ["other_recipe", h.home_state.get().get("session_id") or ""]
        before = h.home_state.get()
        h.notes.clear()
        h.effects["_handle_reshuffle"]()
        assert h.home_state.get() == before
    assert len(h.notes) == 1 and "was not done for the plot 'p_table'" in h.notes[0][1], h.notes


def test_the_button_carries_the_recipe_and_session_it_is_drawn_for(tmp_path, monkeypatch):
    h = home(tmp_path, monkeypatch, "audit", pinned=False, session_id="s1")
    with reactive.isolate():
        html = str(h.outputs["plot_reshuffle_p_jitter"]())
    assert "plot_reshuffle_click_p_jitter" in html and "tiny" in html and "s1" in html
