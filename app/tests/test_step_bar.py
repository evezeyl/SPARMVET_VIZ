"""The step bar of HOME in Audit mode: its rules (`app/modules/step_bar.py`) and its outputs (`app/handlers/step_bar_handlers.py`) on the real reactive graph, without a browser (D-0663, D-0672).

What the design expects (D-0663, D-0672, D-1490, D-1491): the bar is the centre part of the entry that creates a step; it exists in Audit mode only; one kind of step at a time, and the button that is
pressed names the kind: Try of a condition (`step_try`, in the Filters panel, to the right of "+ Add") and the column drop's own Try (`step_try_drop`, beside the table); each is off with a plain
sentence when the step cannot be tried; there is no switch of the kind; the step in words and the reach are ONE information line; the bar draws its inside only when the mode changes (R4: typing,
choosing columns, staging rows never draw it again, only the small outputs read them); the drop names the columns the chooser does not select.

# @deps
# consumes: app/modules/step_bar.py, app/handlers/step_bar_handlers.py
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_bar.py -q
MUTATION (seen failing, then restored): `step_bar_ui` reads the staged rows (the draw-count test fails); `try_state` ignores the kind (the kind tests fail).
"""
import asyncio
from types import SimpleNamespace

import pytest

from shiny import reactive, render

import app.handlers.step_bar_handlers as step_bar_handlers
from app.modules.audit_try import KIND_DROP, KIND_FILTER
from app.modules.step_bar import (CONDITION_HINT, NEEDS_CONDITION, NEEDS_DESELECTED, NEEDS_PLACE_FOR_DROP, STEP_BAR_LABEL, drop_words, try_state)
from app.modules.audit_place_view import NOT_A_STEP_PLACE
from app.modules.source_view import TRY_REFUSAL
from app.tests.test_session_clicks_once import LiveInput

ROW = {"column": "identity", "op": "lt", "value": 99.0, "dtype": "Float64", "na": "remove"}
COLUMNS = ["identity", "length", "gene"]


# ── the rules ─────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_condition_can_be_tried_with_at_least_one_staged_row_and_says_why_not_without():
    assert try_state(KIND_FILTER, 0, "T3:p", COLUMNS, None) == (False, NEEDS_CONDITION, ())
    assert try_state(KIND_FILTER, 2, "T1:t", COLUMNS, None) == (True, "", ()), "a condition is tried at a table shown too"


@pytest.mark.parametrize("kind", [KIND_FILTER, KIND_DROP])
def test_a_source_file_shown_is_refused_for_both_kinds_before_anything_else(kind):
    """D-0842: the sentence of `source_view` comes FIRST, even with a staged row and a deselected column. MUTATION S1 (the guard removed from try_state) fails here."""
    assert try_state(kind, 3, "DS:ResFinder", COLUMNS, ["gene"]) == (False, TRY_REFUSAL, ())


def test_a_drop_needs_an_item_shown_a_table_at_t1_or_t2_or_the_result_data_of_a_plot_and_a_deselected_column():
    """D-0878: a drop is offered at a table place (T1, T2) as well as at the table a plot reads; never with nothing shown. MUTATION D1 fails here (the prefixes go back to T3 only)."""
    assert try_state(KIND_DROP, 0, None, COLUMNS, ["gene"]) == (False, NEEDS_PLACE_FOR_DROP, ())
    assert try_state(KIND_DROP, 0, "", COLUMNS, ["gene"]) == (False, NEEDS_PLACE_FOR_DROP, ())
    assert try_state(KIND_DROP, 0, "DS:metadata_schema", COLUMNS, ["gene"]) == (False, TRY_REFUSAL, ()), "a source file is not an audit place (D-0842): its own sentence"
    assert try_state(KIND_DROP, 0, "M:metadata_schema", COLUMNS, ["gene"]) == (False, NOT_A_STEP_PLACE, ()), "an id that is not a place (D-0632): the general sentence"
    for place in ("T1:t", "T2:t", "T3:p"):
        assert try_state(KIND_DROP, 0, place, COLUMNS, COLUMNS) == (False, NEEDS_DESELECTED, ()), f"{place}: every column selected, nothing to drop"
        assert try_state(KIND_DROP, 0, place, COLUMNS, None) == (False, NEEDS_DESELECTED, ()), f"{place}: no chooser on the page, nothing is deselected"
        assert try_state(KIND_DROP, 5, place, COLUMNS, ["identity", "gene"]) == (True, "", ("length",)), f"{place}: the staged rows are another step, a drop reads the chooser only"
    assert try_state(KIND_DROP, 0, "T1:t", COLUMNS, []) == (True, "", tuple(COLUMNS)), "an empty chooser deselects every column: all are named, nothing hidden"


def test_the_drop_is_told_in_words_with_the_columns_named():
    assert drop_words(()) == "No column is deselected: nothing to drop yet."
    assert drop_words(("length",)) == "Drop the column: length. No row is removed."
    assert drop_words(("length", "gene")) == "Drop the 2 columns: length, gene. No row is removed."


# ── the outputs ─────────────────────────────────────────────────────────────────────────────────────────────────

def _flush(times=4):
    async def go():
        for _ in range(times):
            await reactive.flush()
    asyncio.run(go())


def _world(monkeypatch, shown="T3:p"):
    found = {}
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    live = LiveInput()
    for name in ("preview_col_selector",):
        live.set(name, None)
    pending, mode, place = reactive.Value([]), reactive.Value(True), reactive.Value(shown)

    def output(fn):
        found[fn.__name__] = fn
        return fn
    step_bar_handlers.define_step_bar_server(
        live, output, SimpleNamespace(), in_audit=lambda: mode.get(),
        safe_input=lambda i, k, d: (live.values[k].get() if k in live.values and live.values[k].get() is not LiveInput.MISSING else d),
        pending_filters=pending, shown_place=lambda: place.get(), columns_at=lambda p: [(c, "String") for c in COLUMNS] if p else None)
    return SimpleNamespace(found=found, live=live, pending=pending, mode=mode, place=place)


def _html(w, name):
    with reactive.isolate():
        return str(w.found[name]())


def test_the_bar_is_empty_in_exploration_and_a_labelled_region_in_audit_mode(monkeypatch):
    w = _world(monkeypatch)
    html = _html(w, "step_bar_ui")
    assert f'aria-label="{STEP_BAR_LABEL}"' in html and 'role="region"' in html and 'id="shown_band_ui"' in html, "the band that names the item shown is the first line of the bar"
    assert 'name="step_kind"' not in html and "Condition on rows" not in html, "no switch of the kind: the button that is pressed names it (D-1490)"
    assert 'class="spv-stepbar-info' in html and 'id="step_bar_drop_actions_ui"' in html, "one information line, and the column drop's own Try beside the table"
    assert 'id="step_try"' not in html, "the Try of a condition is in the Filters panel, not in the bar"
    assert 'id="trial_panel_ui"' in html and "Counting the rows each place loses..." in html
    w.mode.set(False)
    for name in ("step_bar_ui", "step_bar_drop_actions_ui", "step_bar_drop_ui", "step_bar_condition_ui", "step_try_ui", "step_try_why_ui"):
        assert "<" not in _html(w, name).replace("<div></div>", "").replace("<span></span>", ""), f"{name} draws nothing in Exploration"


def test_try_of_a_condition_is_off_with_its_reason_and_on_once_the_step_can_be_tried(monkeypatch):
    """D-1490: the button Try of a condition (`step_try_ui`, mounted in the Filters panel) and the line under the row that says why it is off (`step_try_why_ui`)."""
    w = _world(monkeypatch)
    off = _html(w, "step_try_ui")
    assert 'id="step_try"' in off and "disabled" in off, "off while no row is staged"
    assert NEEDS_CONDITION in _html(w, "step_try_why_ui"), "never a silent grey"
    with reactive.isolate():
        w.pending.set([dict(ROW)])
    on = _html(w, "step_try_ui")
    assert "disabled" not in on and NEEDS_CONDITION not in _html(w, "step_try_why_ui")
    w.mode.set(False)
    assert 'id="step_try"' not in _html(w, "step_try_ui") and NEEDS_CONDITION not in _html(w, "step_try_why_ui"), "Exploration: no Try (its button is Apply)"


def test_the_column_drop_has_its_own_try_that_reads_the_column_chooser_and_names_the_columns(monkeypatch):
    """D-1490: `step_try_drop` is beside the table, in the bar; it is a different button from the Try of a condition, which a staged row does not enable."""
    w = _world(monkeypatch)
    drop = _html(w, "step_bar_drop_actions_ui")
    assert 'id="step_try_drop"' in drop and "disabled" in drop and NEEDS_DESELECTED in drop and "<" not in _html(w, "step_bar_drop_ui").replace("<div></div>", ""), "nothing deselected: off, with its reason, and no words of a drop nobody builds"
    with reactive.isolate():
        w.pending.set([dict(ROW)])
    assert "disabled" in _html(w, "step_bar_drop_actions_ui"), "a staged condition does not enable the drop's Try"
    assert "disabled" not in _html(w, "step_try_ui"), "and the drop's columns do not enable the condition's Try"
    w.live.set("preview_col_selector", ["identity", "gene"])
    assert "Drop the column: length." in _html(w, "step_bar_drop_ui") and "disabled" not in _html(w, "step_bar_drop_actions_ui")
    with reactive.isolate():
        w.place.set("T1:t")
    assert "Drop the column: length." in _html(w, "step_bar_drop_ui") and "disabled" not in _html(w, "step_bar_drop_actions_ui"), "a table at T1 is a place for a drop (D-0878)"
    with reactive.isolate():
        w.place.set(None)
    assert "<" not in _html(w, "step_bar_drop_ui").replace("<div></div>", "") and "disabled" in _html(w, "step_bar_drop_actions_ui") and "Show a place (the tier 1 of a table, a named T2 or a named T3)" in _html(w, "step_bar_drop_actions_ui"), "nothing shown: no drop, and the bar says why"


def test_the_condition_part_names_the_staged_rows_or_says_how_to_build_one(monkeypatch):
    w = _world(monkeypatch)
    assert CONDITION_HINT in _html(w, "step_bar_condition_ui")
    with reactive.isolate():
        w.pending.set([dict(ROW)])
    html = _html(w, "step_bar_condition_ui")
    assert "identity" in html and CONDITION_HINT not in html


def test_the_inside_of_the_bar_is_drawn_when_the_mode_changes_and_never_while_the_user_builds_a_step(monkeypatch):
    """R4: the bar mounts the fold-out; typing, staging rows and choosing columns must not draw it again (the fold-out would be lost).
    MUTATION: `step_bar_ui` reads `pending_filters` (or the chooser): the count below grows."""
    w = _world(monkeypatch)
    draws = []

    @reactive.Effect
    def _watch():
        w.found["step_bar_ui"]()
        draws.append(1)
    _flush()
    assert len(draws) == 1
    with reactive.isolate():
        w.pending.set([dict(ROW)])
    w.live.set("preview_col_selector", ["gene"])
    with reactive.isolate():
        w.place.set("T1:t")
    _flush()
    assert len(draws) == 1, "building a step does not draw the bar"
    with reactive.isolate():
        w.mode.set(False)
    _flush()
    assert len(draws) == 2, "a change of the mode does"


def test_both_try_buttons_have_the_primary_button_height():
    """Type 1 buttons are 32px high (rules_css_style_spec.md sections 3b and 4): the Try of a condition and the Try of a column drop share one rule."""
    from pathlib import Path
    css = (Path(__file__).resolve().parents[2] / "config" / "ui" / "theme.css").read_text()
    rule = next(line for line in css.splitlines() if line.startswith("#step_try"))
    assert "#step_try_drop" in rule and "height: 32px" in rule, "the column drop's own Try has the same height rule as the Try of a condition"
