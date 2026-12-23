"""The rules of the view badge (issue #17, slice B; the `from:` form, FROM-KEYWORD-FORMAT S5): what a panel shows, and when two views are the same.

The data choice has Source, T1, `T2: <ui_label>`, `T3: <ui_label>` and `T3` (the T3 that equals the place a plot reads, 259.5a, D-1461). The data badge names them; the plot badge says
what the plot is (the Result in Exploration; the audited plot in Audit mode). A plot holds no step, so its badge never claims "own steps" (D-1426). The equality of `T3` comes from
`place_path.Choice.equals`, built on the recipe graph, not from reading `tier2`/`tier3` of the recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_view_badge.py -q
"""
from dataclasses import FrozenInstanceError

import pytest

from app.modules import place_path
from app.modules.view_badge import AUDITED_TABLE_NOTE, SOURCE_NOTE, ViewBadge, plot_badge, view_badge
from app.tests import from_s5_recipes as fx
from utils.recipe_graph import build_graph

GRAPH = build_graph(fx.raw())
RAW = fx.raw()


def _equal_choice(plot_id):
    return [c for c in place_path.choices(GRAPH, RAW, plot_id) if c.value == place_path.T3_EQUAL][0]


def test_t1_view_has_no_notes():
    badge = view_badge("T1")
    assert badge.label == "Viewing: T1" and badge.notes == ()


def test_a_named_place_is_named_by_its_ui_label_and_claims_no_equality():
    choice = [c for c in place_path.choices(GRAPH, RAW, "p_3") if c.value == "T2:t2a"][0]
    badge = view_badge("T2", place_text=choice.text)
    assert badge.label == "Viewing: T2: Group A only" and badge.notes == ()


def test_t3_of_a_plot_that_reads_a_table_says_it_equals_t1():
    """The plot on table T has no named place: its T3 is its T1, and the badge says so with the words the data choice uses."""
    choice = _equal_choice("p_t")
    equals = place_path.place_text(GRAPH, RAW, choice.equals)
    assert equals == "T1"
    badge = view_badge("T3", equals)
    assert badge.label == "Viewing: T3" and badge.notes == ("T3 = T1",)


def test_t3_of_a_plot_that_reads_a_named_t2_says_which_one():
    choice = _equal_choice("p_a")
    equals = place_path.place_text(GRAPH, RAW, choice.equals)
    assert equals == "T2: Group A only"
    badge = view_badge("T3", equals)
    assert badge.notes == ("T3 = T2: Group A only",)


def test_a_plot_on_a_named_t3_has_no_equal_entry_so_the_badge_claims_no_equality():
    """`p_3` reads the named T3 t3a: the choice `T3: <ui_label>` is a table of its own, never "T3 = ..."."""
    assert not [c for c in place_path.choices(GRAPH, RAW, "p_3") if c.value == place_path.T3_EQUAL]
    badge = view_badge("T3", place_text="T3: First three of A")
    assert badge.label == "Viewing: T3: First three of A" and not any("=" in n for n in badge.notes)


def test_source_view_names_the_table_and_says_it_is_before_any_recipe_step():
    badge = view_badge("SRC", source_table="metadata")
    assert badge.label == "Viewing: Source"
    assert badge.notes[0] == "table 'metadata'" and SOURCE_NOTE in badge.notes
    assert not any("T2" in n or "T3" in n for n in badge.notes)


def test_no_old_view_name_is_used():
    for view in ("SRC", "T1", "T2", "T3"):
        for mode in ("exploration", "audit"):
            badge = view_badge(view, "T1" if view == "T3" else "", mode=mode, audited_steps=1)
            text = " ".join([badge.label, *badge.notes])
            assert "Raw" not in text and "Result" not in text and "My view" not in text
            assert "own steps" not in text


def test_audit_t3_with_audited_steps_says_it_is_the_audited_table_and_is_amber():
    badge = view_badge("T3", "T2: Group A only", mode="audit", audited_steps=2)
    assert badge.label == "Viewing: T3 (audited)" and badge.tone == "audited"
    assert AUDITED_TABLE_NOTE.format(n=2) in badge.notes
    assert "T3 = T2: Group A only" in badge.notes


def test_audit_t3_without_audited_steps_is_the_plain_t3():
    badge = view_badge("T3", "T1", mode="audit", audited_steps=0)
    assert badge.label == "Viewing: T3" and badge.tone == "plain" and badge.notes == ("T3 = T1",)


@pytest.mark.parametrize("audit_view,word,tone", [(True, "audited", "audited"), (False, "original", "plain")])
def test_a_named_place_in_audit_mode_says_whether_it_is_the_audited_or_the_original_table(audit_view, word, tone):
    badge = view_badge("T2", mode="audit", audit_view=audit_view, place_text="T2: Group A only")
    assert badge.label == f"Viewing: T2: Group A only, {word}" and badge.tone == tone


@pytest.mark.parametrize("view", ["SRC", "T1"])
def test_audit_mode_shows_the_original_tables_for_the_other_views(view):
    """The badge of Source and T1 does not change with the count of audit steps that reach a plot (a column drop may be tried at T1, D-0878; this badge only counts the plot's steps)."""
    exploration = view_badge(view, mode="exploration", source_table="t")
    audit = view_badge(view, mode="audit", audited_steps=3, source_table="t")
    assert audit == exploration


@pytest.mark.parametrize("view", ["SRC", "T1", "T2", "T3"])
def test_preview_filters_are_announced_as_changing_the_table_only(view):
    """ADR-098 (issue #56), D-0311: a filtered table must never pass for the reference data, and never changes a plot."""
    badge = view_badge(view, preview_filters=2)
    assert any("2 preview filter(s) on, not saved" in n and "never a plot" in n for n in badge.notes)


def test_no_preview_note_without_filters():
    assert not any("preview" in n for n in view_badge("T2").notes)


def test_no_preview_note_in_audit_mode():
    """Exploration filters do not exist in Audit mode; a count handed in is not announced."""
    assert not any("preview" in n for n in view_badge("T3", "T1", preview_filters=2, mode="audit").notes)


# -- the plot badge --------------------------------------------------------------------

def test_exploration_plot_without_a_place_told_is_plain():
    badge = plot_badge("exploration")
    assert badge.label == "Plot" and badge.tone == "plain" and badge.notes == ()   # no place told: no invented word


def test_exploration_plot_says_preview_filters_do_not_change_it():
    badge = plot_badge("exploration", preview_filters=2)
    assert badge.notes == ("2 preview filter(s) change the table only; this plot is not changed",)


def test_a_plot_badge_never_says_the_plot_has_steps_of_its_own():
    """A plot holds no step (D-1426): the old note "drawn from T3 = T2 plus this plot's own steps" is gone for every plot."""
    for mode in ("exploration", "audit"):
        assert not any("own steps" in n for n in plot_badge(mode, audited_steps=1).notes)


def test_audit_plot_without_steps_says_it_equals_the_place_it_reads():
    badge = plot_badge("audit", audited_steps=0, reads="T2: One row per sample")
    assert badge.label == "Plot: Audited" and badge.tone == "plain"
    assert badge.notes == ("no audited step for this plot yet: identical to T2: One row per sample",)


def test_audit_plot_with_steps_is_amber_and_counts_the_steps():
    badge = plot_badge("audit", audited_steps=2)
    assert badge.label == "Plot: Audited" and badge.tone == "audited" and badge.notes == ("2 audited step(s) on this plot",)


def test_audit_mode_plot_never_announces_exploration_filters():
    assert not any("preview" in n for n in plot_badge("audit", preview_filters=3).notes)


def test_badges_are_frozen_records():
    assert isinstance(view_badge("T1"), ViewBadge)
    with pytest.raises(FrozenInstanceError):
        view_badge("T1").label = "x"


# D-0488: the two facts of every data preview, how many rows and how many columns are hidden (PROVISIONAL words)
from app.modules.view_badge import PREVIEW_ROW_LIMIT, hidden_columns_note, row_count_note


def test_the_row_limit_is_one_number_of_100():
    assert PREVIEW_ROW_LIMIT == 100


@pytest.mark.parametrize("total,all_rows,text", [
    (0, False, "0 rows"),
    (1, False, "1 row"),
    (100, False, "100 rows"),                       # exactly the limit: nothing is cut
    (101, False, "Showing 100 of 101 rows"),
    (2340, False, "Showing 100 of 2340 rows"),
    (2340, True, "2340 rows"),                      # All rows on: the table is shown whole
    (5, True, "5 rows"),
])
def test_row_count_note(total, all_rows, text):
    assert row_count_note(total, all_rows) == text


def test_row_count_note_is_absent_when_the_count_is_unknown():
    assert row_count_note(None, False) is None      # the table could not be built: its error is shown in the table's place


@pytest.mark.parametrize("hidden,audit,text", [
    (0, False, None), (0, True, None),
    (1, False, "1 column hidden; add it back in the column chooser"),
    (3, False, "3 columns hidden; add them back in the column chooser"),
])
def test_hidden_columns_note_exploration(hidden, audit, text):
    assert hidden_columns_note(hidden, audit) == text


def test_hidden_columns_note_in_audit_t3_says_they_are_not_dropped():
    note = hidden_columns_note(3, True)
    assert "3 columns" in note and "not dropped" in note and "chooser" in note


def test_view_badge_carries_the_two_facts_after_the_other_notes():
    badge = view_badge("T3", "T1", 2, total_rows=2340, all_rows=False, hidden_columns=3)
    assert badge.notes[0] == "T3 = T1"
    assert badge.notes[-2:] == ("Showing 100 of 2340 rows", "3 columns hidden; add them back in the column chooser")


def test_view_badge_without_the_facts_is_unchanged():
    assert view_badge("T1").notes == ()
    assert view_badge("T1", total_rows=0).notes == ("0 rows",)


def test_the_plot_badge_names_the_place_the_plot_reads_not_the_word_result():
    """Walk W2: "Plot: Result" named a word no recipe has. The plot reads a place (its `from:`); the badge says which."""
    badge = plot_badge("exploration", reads="T3: First three of A")
    assert badge.label == "Plot reads T3: First three of A"
    assert "Result" not in badge.label
    audit = plot_badge("audit", reads="T3: First three of A")
    assert "Result" not in " ".join(audit.notes) and "T3: First three of A" in " ".join(audit.notes)
