"""Every step card of the Pipeline Audit panel says at which table or plot, and tier, the step was written, in a section of its own (the owner, 2026-11-26).

What the panel looked like before: the recipe's own tier-2 steps were listed under "Inherited (Tier 2)" in blue; the audit steps were cards under "My Adjustments - <plot id>" (the heading was
drawn only when a card existed), and the line that said where a card was written was drawn only for a step at a table (`place and not place.startswith("T3:")`): a step at a plot's own tier 3
(the plot "Year Distribution") showed no place at all, and the line was small grey text. Now: the section heading is always shown, below the recipe steps and set apart; every card, pending or
committed, says "Written at T1: <table>" or "Written at T3: <label>" (HOME's name of a place, `utils.place_names`, D-1766), a table also how many plots are built from there.

Mutation (seen failing): MUTATION P1 `_place_banner` returns an empty span for a place that starts with "T3:" (the old behaviour).
"""
import re

from app.handlers.audit_stack import _place_banner

RAW = {
    "data_schemas": {"ResFinder": {"ui_label": "ResFinder results", "tier1": {"steps": []}}, "Bare_table": {"tier1": {"steps": []}}},
    "joins": {"MLST_with_metadata": {"ui_label": "MLST with metadata", "from": ["ResFinder", "Bare_table"], "tier1": {"steps": []}, "tier2": {"mlst_t2": {"from": "MLST_with_metadata", "steps": [{"action": "polars_head", "n": 5}]}}, "tier3": {"year_distribution_t3": {"ui_label": "Year Distribution", "from": "mlst_t2", "steps": [{"action": "polars_head", "n": 5}]}, "no_label_t3": {"from": "mlst_t2", "steps": [{"action": "polars_head", "n": 5}]}}}},
    "analysis_groups": {"g": {"ui_label": "G", "plots": {"year_distribution": {"ui_label": "Year Distribution", "from": "year_distribution_t3"}, "no_label": {"from": "no_label_t3"}}}},
}


def _text(tag) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(tag))).strip()


def test_a_step_at_a_plot_says_the_tier_and_the_label():
    assert _text(_place_banner("T3:year_distribution_t3", {"T3:year_distribution_t3": ["year_distribution"]}, RAW)) == "Written at T3: Year Distribution (of MLST_with_metadata) 1 plot is built from there Year Distribution."


def test_a_step_at_a_table_says_the_tier_the_table_and_how_many_plots():
    text = _text(_place_banner("T1:ResFinder", {"T1:ResFinder": ["a", "b", "c"]}, RAW))
    assert text == "Written at T1: ResFinder results 3 plots are built from there a, b, c."
    assert _text(_place_banner("T2:mlst_t2", {"T2:mlst_t2": ["p"]}, RAW)) == "Written at T2: mlst_t2 (of MLST_with_metadata) 1 plot is built from there p."


def test_the_plots_are_named_as_the_user_knows_them():
    """D-0409: a plot has one visible name, its `ui_label`; a plot with none, or one the recipe no longer has, is named as the box "Samples" names it (`display_names`), never left out."""
    text = _text(_place_banner("T1:ResFinder", {"T1:ResFinder": ["year_distribution", "no_label", "gone_plot"]}, RAW))
    assert text.endswith("3 plots are built from there Year Distribution, no label, gone plot.")      # MUTATION P2: the ids joined as they are


def test_two_plots_with_one_label_are_told_apart():
    raw = {**RAW, "analysis_groups": {"g": {"ui_label": "G", "plots": {"first": {"ui_label": "Counts", "from": "ResFinder"}, "second": {"ui_label": "Counts", "from": "ResFinder"}}}}}
    assert _text(_place_banner("T1:ResFinder", {"T1:ResFinder": ["first", "second"]}, raw)).endswith("there Counts (first), Counts (second).")


def test_a_table_no_plot_reads_says_that_no_figure_changes():
    text = _text(_place_banner("T1:Bare_table", {"T1:Bare_table": []}, RAW))
    assert text.startswith("Written at T1: Bare table No plot is built from there, so no figure changes.")


def test_a_step_with_no_place_is_not_silent():
    assert "no place is recorded" in _text(_place_banner("", {}, RAW))
