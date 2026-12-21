"""Exploration filters are cleared, with a notice, when the viewed table changes (D-0311, D-0178) - the REAL effect of the filter handlers.

D-0311: "exploration filters are cleared when the viewed tier changes; they are not kept, not checked and not carried silently". The effect
`_clear_filters_on_view_change` of `define_filter_audit_server` is run on the real HOME readers (`home_harness`). A change of the data
choice, of the source table, of the table the open plot reads (D-0505, D-0506), of the mode and of the recipe clears the staged and the applied rows and tells
the user; a change that leaves nothing to clear tells nothing (no notice for nothing); audited steps are never touched.

MUTATION C1 (the effect never clears): every clearing test fails. MUTATION C2 (the notice is told even for nothing): the quiet tests fail.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filters_cleared_on_view_change.py -q
"""
import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.home_harness import Home, ViewWorld

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
ROW = {"column": "score", "op": "ge", "value": 4, "dtype": "Int64", "na": "remove"}


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class Run:
    """HOME with the real filter handlers; `step()` runs the clearing effect once (the first run records the view)."""

    def __init__(self, tmp_path, monkeypatch, **home_args):
        self.home = Home(ViewWorld(tmp_path), monkeypatch, flags=home_args.pop("flags", AUDIT), **home_args)
        self.effect = self.home.filter_handlers(monkeypatch)["_clear_filters_on_view_change"]
        self.step()

    def step(self):
        with reactive.isolate():
            self.effect()

    def stage(self, pending=1, applied=1):
        with reactive.isolate():
            self.home.filters_pending.set([dict(ROW) for _ in range(pending)])
            self.home.filters_applied.set([dict(ROW) for _ in range(applied)])

    def rows(self):
        with reactive.isolate():
            return len(self.home.filters_pending.get()), len(self.home.filters_applied.get())

    def notices(self):
        return [m for _, m in self.home.notes if "filters" in m.lower()]


@pytest.fixture
def run(tmp_path, monkeypatch):
    return Run(tmp_path, monkeypatch)


@pytest.mark.parametrize("change,word", [
    ({"view": "T1"}, "data you view"),
    ({"mode": "audit"}, "Audit mode"),
    ({"subtab": "subtab_p_steps"}, "data you view"),    # p_steps reads its own named T3: the choice that shows the table of p_join is another choice (the first cause named is the data choice)
    ({"subtab": "subtab_p_table"}, "another table"),    # T
])
def test_a_change_of_the_view_clears_the_staged_and_the_applied_filters_and_says_so(run, change, word):
    run.stage(pending=2, applied=1)
    run.home.set(**change)
    run.step()
    assert run.rows() == (0, 0), "staged rows not yet applied are cleared too"
    [text] = run.notices()
    assert word in text and "removed" in text and "Audited steps are kept" in text


def test_a_plot_on_the_same_table_keeps_the_staged_and_the_applied_filters_and_says_nothing(run):
    """D-0505, D-0506: the filter belongs to the table. p_join and p_jitter both read J: nothing is cleared, no notice. MUTATION K1 (the plot id
    back in the key): this fails."""
    run.stage(pending=2, applied=1)
    with reactive.isolate():
        before = run.home.readers["current_view_key"]()
    run.home.set(subtab="subtab_p_jitter")
    run.step()
    assert run.rows() == (2, 1) and run.notices() == []
    with reactive.isolate():
        assert run.home.readers["current_view_key"]() == before, "the rows built on p_join still belong to the view of p_jitter"
    run.home.set(subtab="subtab_p_table")
    run.step()
    assert run.rows() == (0, 0) and "reads another table" in run.notices()[0]


def test_on_t2_a_plot_with_its_own_tier_3_steps_still_shares_the_table_of_its_neighbour(run):
    run.home.set(view="T2:j_t2")      # the choice names the place it shows; p_steps reads a named T3 built from that same named T2
    run.step()
    run.stage()
    run.home.set(subtab="subtab_p_steps")
    run.step()
    assert run.rows() == (1, 1) and run.notices() == []


def test_a_change_of_the_source_table_clears_them(tmp_path, monkeypatch):
    run = Run(tmp_path, monkeypatch, view="SRC", source="T")
    run.stage()
    run.home.set(source="M")
    run.step()
    assert run.rows() == (0, 0) and "source table" in run.notices()[0]


def test_a_change_of_the_source_table_while_not_viewing_the_source_changes_nothing(run):
    """The pick is part of the view only on Source: a pick made earlier does not make T3 another view."""
    run.stage()
    run.home.set(source="M")
    run.step()
    assert run.rows() == (1, 1) and run.notices() == []


def test_switching_back_to_exploration_clears_too(tmp_path, monkeypatch):
    run = Run(tmp_path, monkeypatch, mode="audit")
    run.stage(pending=1, applied=0)          # rows staged in Audit mode wait to be sent; the switch removes them
    run.home.set(mode="exploration")
    run.step()
    assert run.rows() == (0, 0) and "Exploration mode" in run.notices()[0]


def test_a_recipe_change_keeps_its_own_notice(run):
    run.stage()
    run.home.inputs["data_analysis_recipe_id"] = "other_recipe"
    run.step()
    assert run.rows() == (0, 0)
    assert run.notices() and "The filters of the previous recipe were removed" in run.notices()[0]


def test_no_notice_when_there_was_nothing_to_clear(run):
    for change in ({"view": "T1"}, {"mode": "audit"}, {"subtab": "subtab_p_steps"}, {"view": "T2"}):
        run.home.set(**change)
        run.step()
    assert run.notices() == [], "no notice for nothing"


def test_an_unchanged_view_clears_nothing_even_with_filters(run):
    run.stage()
    run.step()
    run.step()
    assert run.rows() == (1, 1) and run.notices() == []


def test_audited_steps_are_not_touched_by_a_view_change(tmp_path, monkeypatch):
    nodes = [{"id": "a", "node_type": "filter_row", "params": dict(ROW), "reason": "r"}]
    run = Run(tmp_path, monkeypatch, home_state={"audit_pipeline": nodes})
    run.stage()
    run.home.set(view="T1")
    run.step()
    with reactive.isolate():
        assert run.home.home_state.get()["audit_pipeline"] == nodes


def test_the_first_view_is_not_a_change(tmp_path, monkeypatch):
    """The effect has run once in `Run.__init__` (it recorded the view); a Run with rows already staged keeps them on its first step."""
    home = Home(ViewWorld(tmp_path), monkeypatch, flags=AUDIT)
    effect = home.filter_handlers(monkeypatch)["_clear_filters_on_view_change"]
    with reactive.isolate():
        home.filters_pending.set([dict(ROW)])
        effect()
        assert len(home.filters_pending.get()) == 1


def test_apply_does_not_exist_in_audit_mode_even_if_called(tmp_path, monkeypatch):
    """P-B4: the form of Audit mode builds audit steps, not previews: `_filter_apply` refuses in Audit mode (the button is not drawn either)."""
    run = Run(tmp_path, monkeypatch, mode="audit")
    apply = run.home.filter_effects["_filter_apply"]
    run.stage(pending=1, applied=0)
    with reactive.isolate():
        apply()
        assert len(run.home.filters_applied.get()) == 0
    run.home.set(mode="exploration")
    run.step()
    run.stage(pending=1, applied=0)
    with reactive.isolate():
        apply()
        assert len(run.home.filters_applied.get()) == 1


def test_the_buttons_follow_the_mode(tmp_path, monkeypatch):
    """Exploration: Apply and no Try. Audit mode: no Apply (FLOW-3: no Send to Audit either), and the button Try of a condition is on the row of the form's buttons, to the right of "+ Add" (D-1490): its
    slot `step_try_ui` and the line of why it is off (`step_try_why_ui`) are mounted by `filter_controls_ui` (the button itself is drawn by `step_bar_handlers`). MUTATION: the slot taken out of
    `filter_controls_ui` makes the Audit asserts fail; the slot drawn in Exploration makes the first assert fail."""
    def buttons(mode, view, shown=None, staged=0):
        run = Run(tmp_path / f"{mode}{view}{staged}", monkeypatch, mode=mode, view=view)
        if shown:
            run.home.show(shown)     # Audit mode (slice 3a): the table is the place shown, not a data choice
        run.stage(pending=staged, applied=0)
        with reactive.isolate():
            return str(run.home.outputs["filter_controls_ui"]())
    exploration = buttons("exploration", "T2")
    assert 'id="filter_apply"' in exploration and 'id="step_try_ui"' not in exploration and 'id="filter_try"' not in exploration and 'id="filter_send_to_audit"' not in exploration
    assert "never a plot" in exploration
    for html in (buttons("audit", "T3", staged=1), buttons("audit", "T2", shown="T2:J", staged=1), buttons("audit", "T3", staged=0)):
        assert 'id="filter_apply"' not in html and 'id="filter_try"' not in html and 'id="filter_send_to_audit"' not in html
        assert 'id="filter_add_row"' in html and 'id="step_try_ui"' in html and 'id="step_try_why_ui"' in html and "press Try, then write the reason in the Pipeline Audit panel" in html
        assert html.index('id="filter_add_row"') < html.index('id="step_try_ui"') < html.index('id="filter_reset"'), "Try is to the right of + Add, on the same row (D-1490)"


def test_one_function_says_whether_the_app_is_in_audit_mode(tmp_path, monkeypatch):
    """Review F4: HOME and the filter handlers share `home_theater._in_audit` (audit on AND interactive AND mode "audit"). With the audit flag on and
    interactivity off, a stale "audit" value is Exploration for both. MUTATION I1 (the handlers check the audit flag only): this fails."""
    run = Run(tmp_path, monkeypatch, mode="audit", view="T3", flags=("t3_sandbox_enabled",))
    with reactive.isolate():
        html = str(run.home.outputs["filter_controls_ui"]())
        assert 'id="filter_apply"' in html and 'id="step_try_ui"' not in html
        assert run.home.readers["in_audit"]() is False


def test_the_right_panel_summary_lists_audit_steps_only_never_the_exploration_filters(tmp_path, monkeypatch):
    """D-1497: the right panel lists audit steps only; the exploration filters stay in the Filters panel on the left. An exploration filter built on the view on screen is not in `filter_inventory_ui`
    (it was, as "Active Filters"); an audit row step of the open plot is. MUTATION R1 (the applied filters listed again) fails the first assert."""
    step = {"id": "s1", "node_type": "filter_row", "place": "T1:J", "reason": "r", "params": {"column": "length", "op": "gt", "value": 77, "na": "remove"}}
    run = Run(tmp_path, monkeypatch, mode="exploration", home_state={"active_plot_subtab": "subtab_p_join", "audit_pipeline": [step]})
    with reactive.isolate():
        key = run.home.readers["current_view_key"]()
        run.home.filters_applied.set([{**ROW, "view": key}])
        html = str(run.home.outputs["filter_inventory_ui"]())
    assert "score" not in html and "sidebar" not in html and "Active Filters" not in html, "an exploration filter is not listed in the right panel"
    assert "length" in html and "Audit steps" in html, "an audit row step is"
    with reactive.isolate():
        run.home.home_state.set({"active_plot_subtab": "subtab_p_join", "audit_pipeline": []})
        assert "<" not in str(run.home.outputs["filter_inventory_ui"]()).replace("<div></div>", ""), "no audit step: the exploration filter alone makes no list"
