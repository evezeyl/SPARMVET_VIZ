"""The data choice of HOME and the two modes, run headless on the real `home_theater.define_server` (slice B, D-0310, D-0311, D-0016, D-0019).

`app/tests/home_harness.py` runs HOME with every part a fake except the recipe, the orchestrator and the keys. `ViewWorld` has two source
tables (T: its tier 1 keeps score <= 4; M), a join J of them (its named T2 `j_t2` keeps score >= 2) and three plots: `p_table` (on T), `p_join` (on `j_t2`),
`p_steps` (on the named T3 `p_steps_t3` of J, which reads `j_t2`: score >= 3 and drop `site`). The data choice is Source, T1, `T2:j_t2`, `T3:p_steps_t3`, and `T3` for a plot that
reads a table or a named T2 (the T3 equals that place).

What is proved:
- (d) Source, T1, T2, T3 each show the right table for a plot on a table, a plot on a join, a plot with its own tier-3 steps, a table without
  tier-2 steps; the plot and its T3 table hold the same rows.
- (a) in Exploration a filter changes the table of every view and never the plot; (f) in Audit mode T3 is the audited table, the plot is the
  audited plot, Compare's original pane is the Result, T1/T2/Source are the original tables, exploration filters change nothing.
- (e) Source: the list of source tables of the plot, the table read from its file, a missing file gives a plain error and the app stays usable.
- (c) the mode switch exists only with the audit flag, and Compare only in Audit mode.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_view_choices.py -q
"""
import re

import polars as pl
import pytest
from shiny import reactive

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.audit_nodes import audit_state, filter_nodes
from app.tests.home_harness import Home, ViewWorld, ids
from app.tests.listed_data import list_data

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
SCORE_GE_4 = {"column": "score", "op": "ge", "value": 4, "dtype": "Int64", "na": "remove"}
AUDITED_SCORE_LE_3 = filter_nodes([{"column": "score", "op": "le", "value": 3, "dtype": "Int64", "na": "remove"}])
T2_VIEW = "T2:j_t2"
T3_STEPS = "T3:p_steps_t3"


def state_for(plot: str, nodes: list) -> dict:
    """Steps for ONE plot: written at the named T2 the plot reads, with the mark `for_plot` (the audit then makes the place for that plot only)."""
    return audit_state(plot, nodes, place=T2_VIEW, for_plot=True)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return ViewWorld(tmp_path)


def table(home: Home, view: str, plot: str, source=None):
    """The table the data preview shows for `view` of `plot` (the real `home_data_preview` render function, its DataGrid)."""
    home.set(view=view, subtab=f"subtab_{plot}", source=source)
    with reactive.isolate():
        grid = home.outputs["home_data_preview"]()
    return grid.data


def stamped(home: Home, row: dict) -> dict:
    """The row as "+ Add" stages it: carrying the view key of the view on screen now (review F3)."""
    with reactive.isolate():
        return {**row, "view": home.readers["current_view_key"]()}


def test_a_data_choice_shows_the_right_table_for_a_plot_on_a_table_a_plot_on_a_join_and_a_plot_with_its_own_steps(world, monkeypatch):
    home = Home(world, monkeypatch, flags=("interactivity_enabled",))
    # a plot on a table (T): Source is the file as read (5 rows); T1 the table after its tier-1 step (4 rows); no tier-2 steps: T2 = T1 = T3
    assert ids(table(home, "SRC", "p_table", "T")) == ["s1", "s2", "s3", "s4", "s5"]
    for view in ("T1", "T3"):
        assert ids(table(home, view, "p_table")) == ["s1", "s2", "s3", "s4"], view
    # a plot on a join (J): its sources are T and M; T1 = the join after tier 1, T2 after tier 2 (score >= 2), T3 = T2 (no tier-3 steps)
    assert ids(table(home, "SRC", "p_join", "T")) == ["s1", "s2", "s3", "s4", "s5"]
    assert table(home, "SRC", "p_join", "M").columns == ["sample_id", "site"]
    assert ids(table(home, "T1", "p_join")) == ["s1", "s2", "s3", "s4"] and "site" in table(home, "T1", "p_join").columns
    assert ids(table(home, T2_VIEW, "p_join")) == ["s2", "s3", "s4"]
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3", "s4"]
    # a plot with its own tier-3 steps: T1 and T2 as the join's, T3 the plot's own table (score >= 3, `site` dropped)
    assert ids(table(home, "T1", "p_steps")) == ["s1", "s2", "s3", "s4"]
    assert ids(table(home, T2_VIEW, "p_steps")) == ["s2", "s3", "s4"]
    t3 = table(home, T3_STEPS, "p_steps")
    assert ids(t3) == ["s3", "s4"] and "site" not in t3.columns


def test_the_plot_and_the_t3_table_hold_the_same_rows_for_every_plot(world, monkeypatch):
    home = Home(world, monkeypatch)
    for plot in ("p_table", "p_join", "p_steps"):
        drawn = home.plot(plot)
        shown = table(home, T3_STEPS if plot == "p_steps" else "T3", plot)
        assert drawn.equals(shown), plot


def test_the_data_choice_starts_on_t3_and_the_mode_on_exploration_in_the_server():
    """P-B1 (PROVISIONAL): server.py starts the data choice on T3, the table the plot shows; the mode on Exploration."""
    import re
    from pathlib import Path
    server = (Path(__file__).resolve().parents[1] / "src" / "server.py").read_text()
    assert re.search(r'data_view = reactive\.Value\("T3"\)', server) and re.search(r'home_mode = reactive\.Value\("exploration"\)', server)


# -- (a) Exploration: a filter changes the table, never the plot ---------------------------------------------------

@pytest.mark.parametrize("view,source", [("SRC", "T"), ("T1", None), (T2_VIEW, None), ("T3", None)])
def test_an_exploration_filter_changes_the_table_of_the_view_shown_and_never_the_plot(world, monkeypatch, view, source):
    """MUTATION V1: the plot render applies the exploration filters again (the old "My view"): this fails on the plot rows."""
    home = Home(world, monkeypatch)
    before_plot = home.plot("p_join")
    before_table = table(home, view, "p_join", source)
    row = stamped(home, SCORE_GE_4)
    with reactive.isolate():
        home.filters_applied.set([row])
    after_table = table(home, view, "p_join", source)
    assert ids(after_table) == ["s4", "s5"] if view == "SRC" else ids(after_table) == ["s4"]
    assert after_table.height < before_table.height
    assert home.plot("p_join").equals(before_plot) and ids(home.plot("p_join")) == ["s2", "s3", "s4"]


def test_exploration_draws_the_result_even_when_audited_steps_exist(world, monkeypatch):
    """D-0019, D-0180: Exploration has ONE plot, the Result, with no audited step on it; the audited steps wait in Audit mode."""
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    home = Home(world, monkeypatch, flags=AUDIT, mode="exploration", home_state=state)
    assert ids(home.plot("p_join")) == ["s2", "s3", "s4"]
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3", "s4"], "the T3 table of Exploration holds no audited step either"


# -- (f) Audit mode ------------------------------------------------------------------------------------------------

def test_audit_mode_t3_is_the_audited_table_and_the_plot_is_the_audited_plot(world, monkeypatch):
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=state)
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3"], "T3 of Audit mode: the plot's table after the audited step (score <= 3)"
    assert ids(home.plot("p_join")) == ["s2", "s3"] and home.plot("p_join").equals(table(home, "T3", "p_join"))
    # the original pane of Compare is the Result: the plot's table with no audited step
    with reactive.isolate():
        home.outputs["plot_group_p_join_cmp_base"]()
    assert ids(home.drawn["p_join"]) == ["s2", "s3", "s4"]
    # the other plots have no audited step: their plot is their table
    assert ids(home.plot("p_steps")) == ["s3", "s4"]


@pytest.mark.parametrize("view,node", [("T1", "T1:J"), (T2_VIEW, T2_VIEW)])
def test_audit_mode_shows_the_original_tables_on_t1_and_t2_where_no_step_changes_them(world, monkeypatch, view, node):
    """Slice 3a: in Audit mode the table shown is the place shown (`T1:J`, `T2:J`), not a data choice. The audited step here is written at the plot's tier 3 only, so the tables of J are the originals."""
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    audit = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=state, subtab="subtab_p_join")
    exploration = Home(world, monkeypatch, flags=AUDIT, mode="exploration", home_state=state)
    audit.show(node)
    with reactive.isolate():
        shown = audit.outputs["home_data_preview"]().data
    assert shown.equals(table(exploration, view, "p_join"))


def test_audit_mode_ignores_the_data_choice_and_shows_the_audited_result_data_with_nothing_shown(world, monkeypatch):
    """The strip "Table to view" is hidden in Audit mode (slice 3a): a stale choice (here Source) changes nothing, the preview is the table the open plot reads, audited."""
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=state)
    assert ids(table(home, "SRC", "p_join", "T")) == ["s2", "s3"]


def test_exploration_filters_do_not_exist_in_audit_mode(world, monkeypatch):
    """A filter that survived in the reactive value (cleared by the effect in the app) changes neither the table nor the plot in Audit mode."""
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=state)
    row = stamped(home, SCORE_GE_4)
    with reactive.isolate():
        home.filters_applied.set([row])
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3"]
    home.show(T2_VIEW)
    with reactive.isolate():
        assert ids(home.outputs["home_data_preview"]().data) == ["s2", "s3", "s4"]
    assert ids(home.plot("p_join")) == ["s2", "s3"]


def test_without_the_audit_flag_the_mode_is_exploration_even_if_the_value_says_audit(world, monkeypatch):
    """No audit flag, no Audit mode: a stale value cannot put audited steps on a plot."""
    state = state_for("p_join", AUDITED_SCORE_LE_3)
    home = Home(world, monkeypatch, flags=("interactivity_enabled",), mode="audit", home_state=state)
    assert ids(home.plot("p_join")) == ["s2", "s3", "s4"] and ids(table(home, "T3", "p_join")) == ["s2", "s3", "s4"]


# -- (e) Source ----------------------------------------------------------------------------------------------------

def html(tag) -> str:
    return str(tag)


def test_the_second_list_names_the_source_tables_of_the_open_plot(world, monkeypatch):
    home = Home(world, monkeypatch, view="SRC", subtab="subtab_p_join")
    with reactive.isolate():
        listed = html(home.outputs["source_table_ui"]())
    assert 'id="source_table"' in listed and ">T<" in listed and ">M<" in listed
    home.set(subtab="subtab_p_table")
    with reactive.isolate():
        listed = html(home.outputs["source_table_ui"]())
    assert ">T<" in listed and ">M<" not in listed, "one table feeds this plot: the list still shows, with that one table"


def test_the_second_list_is_absent_unless_the_source_is_chosen(world, monkeypatch):
    home = Home(world, monkeypatch, view=T2_VIEW)
    with reactive.isolate():
        assert "source_table" not in html(home.outputs["source_table_ui"]())


def test_the_pick_that_does_not_feed_the_open_plot_falls_back_to_the_first_table_that_does(world, monkeypatch):
    home = Home(world, monkeypatch, view="SRC", subtab="subtab_p_table", source="M")   # M does not feed p_table
    assert table(home, "SRC", "p_table", "M").columns == ["sample_id", "group", "score"]


def test_the_source_table_is_read_with_its_declared_types(world, monkeypatch):
    home = Home(world, monkeypatch)
    schema = table(home, "SRC", "p_table", "T").schema
    assert schema["score"] == pl.Int64 and schema["sample_id"] == pl.String


def test_a_missing_source_file_is_a_plain_text_in_the_tables_place_and_the_app_stays_usable(world, monkeypatch):
    """The plain IngestionError text, not a traceback; the Source view of the other table still works."""
    (world.data_dir / "M.tsv").unlink()
    home = Home(world, monkeypatch)
    shown = table(home, "SRC", "p_join", "M")
    assert shown.columns == ["Error"] and "Source table 'M' could not be read" in shown["Error"][0]
    assert "Traceback" not in shown["Error"][0]
    # T and M both declare an entity id, so they take part in the completion of the ids: T cannot be built without the ids of M (D-0613), and says so in plain words, naming M.
    # The file of T as read (the Source view) does not need M.
    built = table(home, "T3", "p_table")
    assert built.columns == ["Error"] and "The ids of the table 'M' could not be read" in built["Error"][0] and "Traceback" not in built["Error"][0]
    assert ids(table(home, "SRC", "p_table", "T")) == ["s1", "s2", "s3", "s4", "s5"]


def test_the_badge_of_the_source_says_which_table_and_that_it_is_before_any_step(world, monkeypatch):
    home = Home(world, monkeypatch, view="SRC", subtab="subtab_p_join", source="M")
    with reactive.isolate():
        badge = html(home.outputs["home_data_preview_badge"]())
    assert "Viewing: Source" in badge and "table &#x27;M&#x27;" in badge.replace("'", "&#x27;") and "before any recipe step" in badge


# -- (c) the switch and Compare ------------------------------------------------------------------------------------

def test_the_compare_line_holds_the_switch_in_audit_mode_only(world, monkeypatch):
    exploration = Home(world, monkeypatch, flags=AUDIT, mode="exploration")
    with reactive.isolate():
        assert "audit_compare" not in html(exploration.outputs["compare_switch_ui"]())
    audit = Home(world, monkeypatch, flags=AUDIT, mode="audit")
    with reactive.isolate():
        row = html(audit.outputs["compare_switch_ui"]())
    assert 'id="audit_compare"' in row and "Compare with the original" in row
    assert "for now" not in row and "plot's table" not in row.replace("&#x27;", "'"), "the old sentence of the audit strip is gone"


def test_compare_needs_the_comparison_flag_even_in_audit_mode(world, monkeypatch):
    home = Home(world, monkeypatch, flags=("interactivity_enabled", "t3_sandbox_enabled"), mode="audit")
    with reactive.isolate():
        assert "audit_compare" not in html(home.outputs["compare_switch_ui"]())


def _strip(home: Home) -> str:
    """What `dynamic_tabs` draws and the strip "Table to view" (its own output since slice 3a: `data_strip_ui`)."""
    with reactive.isolate():
        return html(home.outputs["dynamic_tabs"]()) + html(home.outputs["data_strip_ui"]())


def test_the_mode_switch_exists_only_with_the_audit_flag(world, monkeypatch):
    from unittest import mock
    for flags, expected in ((AUDIT, True), (("interactivity_enabled",), False), (("interactivity_enabled", "comparison_mode_enabled"), False)):
        home = Home(world, monkeypatch, flags=flags)
        assert ('id="home_mode"' in _mode_row(home)) is expected, flags
        with reactive.isolate():      # the theater reads HOME's own value of the open user space
            drawn = html(home.outputs["dynamic_tabs"]())
        assert 'id="home_mode"' not in drawn, "the control is not drawn by the theater any more (MODE-ROW-REDRAW-1)"
        assert 'id="data_view"' in _strip(home), "the data choice exists whenever the strip does"


def _decisions(*nodes: tuple) -> dict:
    """HOME's state with committed audit steps: each item is `(decision id, place)`; two items with one id are ONE decision written at two places."""
    return {"audit_pipeline": [
        {"id": ident, "node_type": "filter_row", "params": {"column": "score", "op": "le", "value": 3, "dtype": "Int64", "na": "remove"}, "reason": "test",
         "place": place, "created_at": f"2026-11-26T10:00:0{i}"} for i, (ident, place) in enumerate(nodes)]}


def _pane_label(world, monkeypatch, plot: str, *nodes: tuple) -> str:
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", subtab=f"subtab_{plot}", home_state=_decisions(*nodes))
    with reactive.isolate():
        return html(home.outputs[f"plot_cmp_label_{plot}"]())


def test_the_audited_pane_counts_two_decisions_at_one_table_as_two_steps(world, monkeypatch):
    assert "Audited (after 2 steps)" in _pane_label(world, monkeypatch, "p_table", ("a", "T1:T"), ("b", "T1:T"))


def test_the_audited_pane_counts_one_decision_written_at_two_places_as_one_step(world, monkeypatch):
    """MUTATION (seen failing): without the de-duplication by decision id in `_audit_nodes_for` this counts 2 (nodes, not decisions)."""
    assert "Audited (after 1 step)" in _pane_label(world, monkeypatch, "p_join", ("a", "T1:J"), ("a", "T2:j_t2"))


def test_the_audited_pane_ignores_a_step_at_a_table_the_plot_is_not_built_from(world, monkeypatch):
    assert "Audited (no steps yet)" in _pane_label(world, monkeypatch, "p_table", ("a", "T1:M"))
    assert "Audited (after 1 step)" in _pane_label(world, monkeypatch, "p_join", ("a", "T1:M")), "the plot that IS built from that table counts it"


def _mode_row(home: Home) -> str:
    """The recipe banner and the mode row. With the audit on they are the outputs `home_mode_row_ui` and `home_mode_title_ui` (above `dynamic_tabs`,
    MODE-ROW-REDRAW-1; the effect `_sync_mode_row_shown` says the row exists); without the audit, the first element of what `dynamic_tabs` draws."""
    with reactive.isolate():
        home.effects["_sync_mode_row_shown"]()
        if "home_mode_row_ui" in home.outputs and html(home.outputs["home_mode_row_ui"]()).count("spv-mode-row"):
            return html(home.outputs["home_mode_row_ui"]()) + html(home.outputs["home_mode_title_ui"]())
        tree = home.outputs["dynamic_tabs"]()
    return html(tree.children[0])


def test_the_mode_control_sits_in_a_row_of_its_own_with_the_title_and_leaves_the_strip(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    row, text = _mode_row(home), _strip(home)
    assert "spv-mode-row" in row and 'id="home_mode"' in row and 'class="banner-title"' in row, "the title and the control are one row"
    assert 'role="radiogroup"' in row and 'aria-labelledby="home_mode-label"' in row and ">Mode</span>" in row, "a labelled group (the label is visually hidden)"
    strip = text[text.index("theater-header-strip"):]
    assert 'id="home_mode"' not in strip and "Mode:" not in text, "the radios left the strip"
    assert 'id="data_view"' in strip, "Table to view stays in the strip"
    assert 'value="exploration"' in row and 'value="audit"' in row


def test_the_mode_row_exists_when_the_recipe_name_is_hidden_and_then_holds_the_control_alone(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT)
    home.bootloader.show_recipe_name.return_value = False
    row = _mode_row(home)
    assert 'id="home_mode"' in row and "banner-title" not in row


def test_without_the_audit_there_is_no_control_and_the_banner_is_the_title_alone(world, monkeypatch):
    for flags in (("interactivity_enabled",), ("interactivity_enabled", "comparison_mode_enabled"), ()):
        home = Home(world, monkeypatch, flags=flags)
        row = _mode_row(home)
        assert "home_mode" not in row and "spv-mode-row" not in row and 'class="banner-title"' in row, flags
        home.bootloader.show_recipe_name.return_value = False
        assert "banner-title" not in _mode_row(home) and "home_mode" not in _mode_row(home), "the name hidden: no banner, no control"


def test_the_caption_tells_what_the_open_mode_does(world, monkeypatch):
    with reactive.isolate():
        exploration = html(Home(world, monkeypatch, flags=AUDIT, mode="exploration").outputs["mode_caption_ui"]())
        audit = html(Home(world, monkeypatch, flags=AUDIT, mode="audit").outputs["mode_caption_ui"]())
    assert "Nothing here is saved" in exploration and "never a plot" in exploration
    assert "change the plot and the export" in audit


def test_the_audited_pane_says_how_many_steps_reach_the_plot(world, monkeypatch):
    none = Home(world, monkeypatch, flags=AUDIT, mode="audit", subtab="subtab_p_join")
    with reactive.isolate():
        assert "Audited (no steps yet)" in html(none.outputs["plot_cmp_label_p_join"]())
    one = Home(world, monkeypatch, flags=AUDIT, mode="audit", subtab="subtab_p_join", home_state=state_for("p_join", AUDITED_SCORE_LE_3))
    with reactive.isolate():
        assert "Audited (after 1 step)" in html(one.outputs["plot_cmp_label_p_join"]())


def test_the_strip_is_absent_without_interactivity(world, monkeypatch):
    text = _strip(Home(world, monkeypatch, flags=()))
    assert 'id="home_mode"' not in text and 'id="data_view"' not in text and "theater-header-strip" not in text


def test_the_data_choice_names_the_places_of_the_open_plot_and_the_old_names_are_gone(world, monkeypatch):
    text = _strip(Home(world, monkeypatch, flags=AUDIT, subtab="subtab_p_steps"))
    for value in ("SRC", "T1", T2_VIEW, T3_STEPS):
        assert f'value="{value}"' in text
    for old in ("My view", "Raw", "Plot to show", "Data to show", 'id="plot_view"', 'id="tier_toggle"'):
        assert old not in text, old


# -- review fixes: the memo of Source reads (F1), the view key of a filter (F3) ----------------------------------------

def test_an_edit_of_how_a_source_table_is_declared_is_read_again_not_served_from_the_memo(world, monkeypatch):
    """F1: the memo of Source reads is keyed by the recipe's own hash too. MUTATION M1 (the hash left out of the key): the table is served as
    it was read under the old declaration (score as Int64) after the recipe now declares it as a String."""
    home = Home(world, monkeypatch, view="SRC", subtab="subtab_p_table", source="T")
    assert table(home, "SRC", "p_table", "T").schema["score"] == pl.Int64
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("score: {original_name: score, type: Int64", "score: {original_name: score, type: String", 1))
    clear_data_analysis_recipe_cache()
    assert table(home, "SRC", "p_table", "T").schema["score"] == pl.String


def test_a_filter_built_on_another_view_is_not_applied_by_the_preview(world, monkeypatch):
    """F3: a row carries the view key it was built on; the preview applies it only while the view is that one. A row built on T1 does nothing on
    T3, a row with no key does nothing anywhere, a row built on this view applies. MUTATION K1 (the preview applies every row): this fails."""
    home = Home(world, monkeypatch, view="T3", subtab="subtab_p_join")
    other = stamped(Home(world, monkeypatch, view="T1", subtab="subtab_p_join"), SCORE_GE_4)
    with reactive.isolate():
        home.filters_applied.set([other])
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3", "s4"], "a filter built on T1 is not applied on T3"
    with reactive.isolate():
        home.filters_applied.set([dict(SCORE_GE_4)])
    assert ids(table(home, "T3", "p_join")) == ["s2", "s3", "s4"], "a row with no view key is never applied"
    with reactive.isolate():
        home.filters_applied.set([stamped(home, SCORE_GE_4)])
    assert ids(table(home, "T3", "p_join")) == ["s4"]


def test_the_badge_counts_only_the_filters_of_this_view(world, monkeypatch):
    home = Home(world, monkeypatch, view="T3", subtab="subtab_p_join")
    other = stamped(Home(world, monkeypatch, view="T1", subtab="subtab_p_join"), SCORE_GE_4)
    with reactive.isolate():
        home.filters_applied.set([other])
        assert "preview filter" not in html(home.outputs["home_data_preview_badge"]())
        home.filters_applied.set([stamped(home, SCORE_GE_4)])
        assert "1 preview filter(s) on" in html(home.outputs["home_data_preview_badge"]())


def test_plus_add_stamps_the_row_with_the_view_it_was_built_on(world, monkeypatch):
    """The real `_filter_add_row` stages the row with the view key of the screen (the same `view_key` the clearing effect uses)."""
    inputs = {"fb_col": "score", "fb_op": "ge", "fb_value": 3}
    home = Home(world, monkeypatch, view=T2_VIEW, subtab="subtab_p_join", inputs=inputs)
    effects = home.filter_handlers(monkeypatch)
    home.inputs.update(home.box_sent())      # the page sends back what the drawn value box is for; without it "+ Add" refuses
    with reactive.isolate():
        effects["_filter_add_row"]()
        [row] = home.filters_pending.get()
        assert row["view"] == home.readers["current_view_key"]() == ("tiny", "exploration", T2_VIEW, None, T2_VIEW)
        assert row["column"] == "score" and row["op"] == "ge"


def test_the_data_strip_with_no_plot_open_and_no_table_picked_says_what_to_do_and_does_not_fail(world, monkeypatch):
    """No plot is open yet (the first draw before the tab is known): there is no place to choose from. A radio with no entry raises in the UI library, so the strip says what to do
    (found by the browser run of `test_demo_without_blueprint`). MUTATION: the guard left out, this raises."""
    home = Home(world, monkeypatch, subtab="")
    text = _strip(home)
    assert 'id="data_view"' not in text and "Open a plot or pick a table" in text
    open_plot = _strip(Home(world, monkeypatch, subtab="subtab_p_join"))
    assert 'id="data_view"' in open_plot and "Open a plot or pick a table" not in open_plot


@pytest.mark.parametrize("view", [T2_VIEW, "T3"])
def test_a_choice_the_picked_table_does_not_offer_shows_its_t1_and_raises_nothing(world, monkeypatch, view):
    """With a table picked and no plot open, a carried-over T2 or T3 of another table is read as T1 of the picked table: the T1 radio is selected and the table is that T1 (the table T
    has no named T2 and no named T3). MUTATION: `exploration_view` returns the view as it is: the radio has no selection and the render raises 'The choice ... is not a place'."""
    home = Home(world, monkeypatch, view=view, subtab="", inputs={"tables_pick": "M"})
    with reactive.isolate():
        home.effects["_track_table_pick"]()
    text = _strip(home)
    assert re.search(r'value="T1"[^>]*checked|checked[^>]*value="T1"', text), text[-600:]
    assert not re.search(r'value="%s"[^>]*checked' % re.escape(view), text)
    with reactive.isolate():
        shown = home.outputs["home_data_preview"]().data
    assert shown.height > 0


def _state_of(home: Home) -> tuple:
    """(the radio's checked value, the rows of the preview, the label of the preview) after one more draw; the preview must not be an error row."""
    text = _strip(home)
    found = re.findall(r'<input[^>]*name="data_view"[^>]*>', text)
    checked = [re.search(r'value="([^"]*)"', f).group(1) for f in found if " checked" in f]
    with reactive.isolate():
        shown = home.outputs["home_data_preview"]().data
        title = html(home.outputs["home_data_preview_title"]())
    assert "is not a place" not in str(shown.to_dicts()), shown
    return checked, shown, title


def _rows_of_choice(world, monkeypatch, choice: str, subtab: str) -> list:
    """The ids of the table that HOME shows when the choice is set outright (a fresh page: nothing carried over, the recipe file as it is now)."""
    fresh = Home(world, monkeypatch, view=choice, subtab=subtab, inputs={})
    with reactive.isolate():
        return ids(fresh.outputs["home_data_preview"]().data)


def test_a_choice_that_is_not_offered_now_is_read_as_the_choice_the_radio_shows_through_every_change(world, monkeypatch):
    """A sequence: pick a table with a T2, pick one without, end the pick, open another plot, change the recipe. After each step the radio shows ONE choice, the rows are that
    table and there is never an error row (the choice in force is one function: `exploration_view`). MUTATION: `exploration_view` returns the view as it is: the steps after the
    pick end show an Error row (reproduces 'The choice T2:j_t2 is not a place')."""
    home = Home(world, monkeypatch, view=T2_VIEW, subtab="subtab_p_table", inputs={})
    # 1. a table with a named T2 is picked while the plot on T is open: the T2 of J is offered
    home.inputs["tables_pick"] = "J"
    with reactive.isolate():
        home.effects["_track_table_pick"]()
    checked, shown, _ = _state_of(home)
    assert checked == [T2_VIEW] and shown.height > 0
    # 2. a table without a T2 is picked: the carried T2 is not offered, the radio shows T1 and the rows are that table
    home.inputs["tables_pick"] = "M"
    with reactive.isolate():
        home.effects["_track_table_pick"]()
    checked, shown, _ = _state_of(home)
    assert checked == ["T1"] and shown.height > 0
    # 3. the pick ends (a click on a tab): the open plot is p_table, on T, which has no T2; the carried choice is T2:j_t2, which that plot does not offer
    home.inputs.pop("tables_pick")
    with reactive.isolate():
        home.effects["_clear_pick_on_tab"]()
    checked, shown, _ = _state_of(home)
    assert len(checked) == 1 and checked != [T2_VIEW] and shown.height > 0, checked
    assert ids(shown) == _rows_of_choice(world, monkeypatch, checked[0], "subtab_p_table"), "the rows are the rows of the place the radio shows"
    one_choice = checked
    # 4. another plot, on the T2: it offers the T2 again, and the radio shows a choice it offers
    home.set(subtab="subtab_p_join")
    checked, shown, _ = _state_of(home)
    assert len(checked) == 1 and shown.height > 0
    assert ids(shown) == _rows_of_choice(world, monkeypatch, checked[0], "subtab_p_join"), "the rows are the rows of the place the radio shows"
    # 5. the recipe changes: p_join now reads J, not its T2: the carried T2 is no longer offered at all
    home.set(view=T2_VIEW)
    text = (world.data_analysis_recipes_dir / "tiny.yaml").read_text()
    head, tail = text.split("p_join:", 1)
    (world.data_analysis_recipes_dir / "tiny.yaml").write_text(head + "p_join:" + tail.replace("from: j_t2", "from: J", 1))
    clear_data_analysis_recipe_cache()
    from utils.table_keys import load_data_analysis_recipe
    home.cfg = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").config
    checked, shown, _ = _state_of(home)
    assert len(checked) == 1 and checked != [T2_VIEW] and shown.height > 0, checked
    assert ids(shown) == _rows_of_choice(world, monkeypatch, checked[0], "subtab_p_join"), "the rows are the rows of the place the radio shows (the recipe as it is now)"
    assert one_choice


def test_a_carried_t3_shows_the_only_named_t3_of_the_picked_table(world, monkeypatch):
    """D-1699, through HOME: the plot on the table T is open with "T3" chosen, the join J is picked, J has exactly one named T3: the radio marks it and the preview holds its rows."""
    home = Home(world, monkeypatch, view="T3", subtab="subtab_p_table", inputs={"tables_pick": "J"})
    with reactive.isolate():
        home.effects["_track_table_pick"]()
    text = _strip(home)
    assert re.search(r'value="%s"[^>]*checked|checked[^>]*value="%s"' % (T3_STEPS, T3_STEPS), text), text[-900:]
    with reactive.isolate():
        shown = home.outputs["home_data_preview"]().data
    assert ids(shown) == ["s3", "s4"] and "site" not in shown.columns


# -- the heading of the Filters panel names the table it acts on (ADR-099) ------------------------------------------

def heading(home: Home) -> str:
    with reactive.isolate():
        return home.outputs["filters_target_text"]()


def test_the_filters_heading_names_the_place_and_the_table_of_the_data_choice(world, monkeypatch):
    home = Home(world, monkeypatch, flags=("interactivity_enabled",), subtab="subtab_p_join", view="T1")
    assert heading(home) == ": T1 of J"
    home.set(view=T2_VIEW)
    assert heading(home) == ": T2: J second tier of J", "the words of the data choice, the label and not the id"
    home.set(view="SRC", source="M")
    assert heading(home) == ": Source of M", "the table of the Source choice is the source table picked, not the plot's"
    home.set(view="T1", subtab="subtab_p_table")
    assert heading(home) == ": T1 of T"


def test_the_filters_heading_names_a_table_by_its_ui_label_never_its_id(world, monkeypatch):
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("  T:\n    source", "  T:\n    ui_label: Isolate scores\n    source"))
    clear_data_analysis_recipe_cache()
    home = Home(world, monkeypatch, flags=("interactivity_enabled",), subtab="subtab_p_table", view="T1")
    assert heading(home) == ": T1 of Isolate scores"


def test_the_filters_heading_follows_the_item_shown_in_audit_mode_and_is_empty_without_interactivity(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", subtab="subtab_p_join", view="SRC")
    assert heading(home) == ": T2: J second tier of J", "the data choice is not read in Audit mode: the figure of the open plot draws this place"
    home.show("T1:J")
    assert heading(home) == ": T1 of J"
    assert heading(Home(world, monkeypatch, flags=(), subtab="subtab_p_join", view="T1")) == ""


# -- in Audit mode the heading names what a Try acts on (ADR-099) ---------------------------------------------------

K_TABLE = """  K:
    ui_label: Third table
    source: {type: local_tsv, path: unused}
    null_values: []
    strip: false
    completion: {marker: K_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {original_name: sample_id, type: String, is_entity_id: true}
    tier1: {steps: []}
"""


def audit_home(world, monkeypatch, *chosen, shown="T1:T", third_table=False, **inputs):
    if third_table:
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        (world.data_dir / "K.tsv").write_text((world.data_dir / "M.tsv").read_text())
        recipe.write_text(recipe.read_text().replace("joins:\n", K_TABLE.replace("unused", str(world.data_dir / "K.tsv")) + "joins:\n"))
        list_data(recipe, base=world.data_dir)
        clear_data_analysis_recipe_cache()
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", inputs={"lineage_chosen": list(chosen), **inputs})
    home.show(shown)
    return home


def test_the_audit_heading_names_one_place_as_the_table_shown(world, monkeypatch):
    assert heading(audit_home(world, monkeypatch)) == ": T1 of T"
    assert heading(audit_home(world, monkeypatch, "T1:T")) == ": T1 of T", "the one chosen place is the one shown"


def test_the_audit_heading_names_both_places_of_a_choice_of_two(world, monkeypatch):
    assert heading(audit_home(world, monkeypatch, "T1:T", "T1:M")) == ": T1: T and T1: M"


def test_the_audit_heading_names_the_first_of_three_chosen_places_and_counts_the_others(world, monkeypatch):
    home = audit_home(world, monkeypatch, "T1:T", "T1:M", "T1:K", third_table=True)
    assert heading(home) == ": T1: T and 2 other chosen places"


def test_the_audit_heading_follows_a_place_taken_away_and_names_nothing_a_try_would_refuse(world, monkeypatch):
    home = audit_home(world, monkeypatch, "T1:T", "T1:M")
    home.inputs["lineage_chosen"] = ["T1:T"]
    assert heading(home) == ": T1 of T"
    home.inputs["lineage_chosen"] = ["T1:M"]          # the place shown was taken away from the choice: Try refuses
    assert heading(home) == ""


def test_the_audit_heading_says_only_one_plot_when_the_step_reaches_one_plot(world, monkeypatch):
    home = audit_home(world, monkeypatch, shown=T2_VIEW)
    assert heading(home) == ": T2: J second tier of J"
    home.inputs["step_reach"] = "plot:p_join"
    assert heading(home) == ": only the data of On a join"


def test_the_exploration_heading_is_the_table_viewed_whatever_places_are_chosen(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT, subtab="subtab_p_join", view="T1", inputs={"lineage_chosen": ["T1:T", "T1:M"], "step_reach": "plot:p_join"})
    assert heading(home) == ": T1 of J"
