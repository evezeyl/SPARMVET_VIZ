"""The bin of an audit step checks the steps that would remain BEFORE it removes anything (FROM-ONEPLOT-TRIAL, review of the bin; D-0817, D-0102, D-0920, D-0927).

A step for one plot makes a place; a step written AT that place needs the step that made it. Before: the bin removed the first step, saved the session, and the later step was left at a place the recipe
does not have: every audited table showed an error, the step had no card and no bin, and a Restore brought it back. Now:
- a removal that breaks the steps that remain is refused, with one sentence that names the steps to remove first as their cards name them; nothing is removed or saved (PROVISIONAL: refuse);
- a removal that breaks nothing goes on and is saved as before;
- when the steps already fail (a session saved in that state, an imported one), a removal is the way out and goes on;
- a step whose place is not in the recipe always has a card with its bin and a sentence that says why it is not applied.

The harness is `home_harness.Home` with the real `audit_stack.define_server` next to it.

Mutation index (each seen failing): MUTATION B1 `removal_refusal` returns None (no check); MUTATION B2 `removal_refusal` does not ask whether the steps work now (the way out is closed);
MUTATION B3 the orphan list in `audit_nodes_tier3` is empty (no card).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_bin_check.py -q
"""
from unittest import mock

import pytest
from shiny import reactive

from app.handlers import audit_stack
from app.tests.audit_nodes import filter_nodes
from app.tests.home_harness import Home, ViewWorld
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
MADE = "T2:audit_for_p_table"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class Clicks:
    """The `input` of the audit panel: the click count of each bin, nothing else."""

    def __init__(self):
        self.counts = {}

    def __getattr__(self, name):
        if name.startswith("t3_delete_"):
            return lambda: self.counts.get(name, 0)
        return lambda: None


DROP = {"id": "d0", "node_type": "drop_column", "params": {"column": "score"}, "reason": "no score", "place": "T1:T", "for_plot": "p_table", "created_at": "2026-11-24T10:00:00"}
LATER = {"id": "f9", "node_type": "filter_row", "params": {"column": "group", "op": "ne", "value": "zzz", "dtype": "String", "na": "remove"}, "reason": "later", "place": MADE, "created_at": "2026-11-24T10:00:01"}
OTHER = {"id": "f1", "node_type": "filter_row", "params": {"column": "score", "op": "ge", "value": 2, "dtype": "Int64", "na": "remove"}, "reason": "keep big", "place": "T1:T", "created_at": "2026-11-24T10:00:02"}


def setup(world, monkeypatch, steps):
    home = Home(world, monkeypatch, view="T3", mode="audit", flags=AUDIT, subtab="subtab_p_table", home_state={"audit_pipeline": steps, "audit_saves_count": 0})
    with reactive.isolate():
        home.effects["_sync_shape_key"]()
    clicks = Clicks()
    saved = []
    session_manager = mock.MagicMock()
    monkeypatch.setattr(audit_stack, "save_audit_session", lambda state, manager, notif_log=None: saved.append(state) or None)
    audit_stack.define_server(clicks, home._output, mock.MagicMock(), active_cfg=lambda: home.cfg, active_collection_id=lambda: "T", home_mode=home.mode, home_state=home.home_state,
                              session_manager=session_manager, notification_log=reactive.Value([]), bootloader=None, open_recipe=home.open_recipe)
    return home, clicks, saved


def press(home, clicks, node):
    clicks.counts[f"t3_delete_{audit_stack._delete_suffix(node)}"] = clicks.counts.get(f"t3_delete_{audit_stack._delete_suffix(node)}", 0) + 1
    with reactive.isolate():
        home.effects["_handle_delete"]()


def ids_in(home):
    with reactive.isolate():
        return [n["id"] for n in home.home_state.get()["audit_pipeline"]]


@pytest.fixture
def world(tmp_path):
    return ViewWorld(tmp_path)


def test_the_bin_of_the_step_that_made_a_place_is_refused_when_a_step_is_written_there(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [DROP, LATER])
    press(home, clicks, DROP)
    assert ids_in(home) == ["d0", "f9"] and saved == [], "nothing is removed or saved"
    refusal = [text for kind, text in home.notes if "was not removed" in text]
    assert refusal, home.notes     # names the step to remove first by its card words (the condition), one sentence
    assert "Remove that step first" in refusal[0] and "Nothing was changed" in refusal[0]


def test_the_later_step_is_removed_and_then_the_first(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [DROP, LATER])
    press(home, clicks, LATER)
    assert ids_in(home) == ["d0"] and len(saved) == 1
    press(home, clicks, DROP)
    assert ids_in(home) == [] and len(saved) == 2


def test_a_removal_that_breaks_nothing_goes_on(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [DROP, OTHER])
    press(home, clicks, DROP)
    assert ids_in(home) == ["f1"] and len(saved) == 1


def test_a_removal_is_the_way_out_when_the_steps_already_fail(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [LATER, OTHER])      # LATER sits at a place the recipe does not have (a session saved in that state)
    with reactive.isolate():
        assert home.open_recipe["check"]([LATER, OTHER]) is not None
    press(home, clicks, OTHER)
    assert ids_in(home) == ["f9"], "the removal of another step is not blocked by the one that fails"
    press(home, clicks, LATER)
    assert ids_in(home) == [] and len(saved) == 2


def test_a_step_at_a_place_the_recipe_does_not_have_has_a_card_with_its_bin(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [LATER])
    with reactive.isolate():
        html = str(home.outputs["audit_nodes_tier3"]())
    assert "Steps that cannot be placed" in html and f"t3_delete_{audit_stack._delete_suffix(LATER)}" in html
    assert "Not applied" in html and "is not in the recipe" in html


def test_the_check_of_the_steps_names_the_step_that_fails(world, monkeypatch):
    home, _, _ = setup(world, monkeypatch, [DROP, LATER])
    with reactive.isolate():
        assert home.open_recipe["check"]([DROP, LATER]) is None
        problem = home.open_recipe["check"]([LATER])
    assert problem is not None and problem.step_id == "f9"


def test_a_restore_judges_nothing_while_the_recipe_is_not_open_yet():
    """The recipe that is not usable yet is an empty stand-in; a stored step for one plot must not be refused as "the recipe has no plot" then (it was, at a Restore at the start: the step was lost)."""
    from app.modules.session_manager import split_key_drops
    kept, refused = split_key_drops([DROP, OTHER], {}, None)
    assert [n["id"] for n in kept] == ["d0", "f1"] and refused == []


# --- the four corrections of the second review (F1 to F4) ---

def _later(i, column, place=MADE, **more):
    return {"id": i, "node_type": "filter_row", "params": {"column": column, "op": "ne", "value": "zzz", "dtype": "String", "na": "remove"}, "reason": "r", "place": place,
            "created_at": f"2026-11-24T10:00:1{i[-1]}", **more}


def _refusals(home):
    return [text for kind, text in home.notes if "was not removed" in text]


def test_f1_a_drop_is_named_drop_and_the_place_reads_as_written_at(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [DROP, LATER])
    press(home, clicks, DROP)
    refusal = _refusals(home)[0]
    assert "Drop score" in refusal, refusal                       # the step that is not removed is a drop: named as one
    assert "written at T2: steps for this plot" in refusal and "Drop score, written at" in refusal, refusal      # the card says "Written at <place>"; the sentence did "at steps for this plot: Place, T2"


def test_f3_a_step_written_at_two_places_names_the_copy_that_fails(world, monkeypatch):
    working = dict(LATER, place="T1:T"); working.pop("for_plot", None)       # the same decision (same id) at a place that works, listed first
    home, clicks, saved = setup(world, monkeypatch, [working, DROP, LATER])
    press(home, clicks, DROP)
    refusal = _refusals(home)[0]
    assert "T2: steps for this plot" in refusal, refusal                                     # the copy that fails is the one at the made place
    assert refusal.count("group ≠ zzz") == 1, refusal                                # the copy that works is not named too


def test_f4_a_check_that_cannot_run_says_so_in_plain_words_and_the_bin_still_works(world, monkeypatch):
    home, clicks, saved = setup(world, monkeypatch, [DROP, OTHER])

    def boom(steps):
        raise KeyError("T3:xyz")
    home.open_recipe["check"] = boom
    press(home, clicks, OTHER)
    assert ids_in(home) == ["d0", "f1"] and saved == [], "the first press removes nothing"
    said = [text for kind, text in home.notes]
    assert said and "KeyError" not in said[-1] and "T3:xyz" not in said[-1], said
    assert "could not check" in said[-1] and "again" in said[-1], said[-1]      # plain words, and how to go on
    press(home, clicks, OTHER)
    assert ids_in(home) == ["d0"] and len(saved) == 1, "the second press removes it"
    assert any("not checked" in text for kind, text in home.notes), home.notes     # nothing silent: the notice says the rest was not checked
