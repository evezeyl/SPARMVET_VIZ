"""The right panel of Audit mode per tier (`app/modules/audit_tiers.py`; ledger D-0779): which tiers the item shown has, and the recipe's own steps of each, on the real demo recipe.

Mutation index (each seen failing): MUTATION K3 `recipe_lines` lists every step of the tier, the audit steps too (D-1280: told apart by the audit id); MUTATION K1 `tiers_of` gives a table shown at T1 the tier 2 too; MUTATION K2 `recipe_lines` reads the tier 1 for the tier 2.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_tiers.py -q

# @deps
# consumes: app/modules/audit_tiers.py, libs/utils/src/utils/table_keys.py (load_data_analysis_recipe)
# doc: .claude/knowledge/decision_ledger.md (D-0779)
# @end_deps
"""
from pathlib import Path

import pytest

import copy

from app.modules.audit_tiers import file_audit_lines, recipe_lines, tier_title, tier_value, tiers_of, tiers_open
from utils.table_keys import load_data_analysis_recipe


@pytest.fixture(scope="module")
def raw():
    return load_data_analysis_recipe(Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml").raw


def test_a_table_shown_at_tier_1_has_its_tier_1_only_and_at_tier_2_the_tiers_1_and_2():
    assert tiers_of("T1:ResFinder", "", None) == ("ResFinder", ("T1",))
    assert tiers_of("T2:ResFinder", "", None) == ("ResFinder", ("T1", "T2"))


def test_a_plot_shown_has_the_tiers_of_the_table_it_reads_and_its_own_tier_3_and_nothing_shown_has_none():
    assert tiers_of("", "amr_heatmap", "AMR_Profile_Joint") == ("AMR_Profile_Joint", ("T1", "T2", "T3"))
    assert tiers_of("", "", None) == (None, ())
    assert tiers_of("T1:X", "some_plot", "Y") == ("X", ("T1",)), "a table shown wins over the plot that was open"


def test_the_titles_count_the_recipe_and_the_audit_steps():
    assert tier_title("T1", 3, 1) == "Tier 1 (3 recipe steps, 1 audit step)"
    assert tier_title("T3", 0, 0) == "Tier 3 (the plot) (0 recipe steps, 0 audit steps)"


def test_the_recipe_lines_of_a_tier_are_the_recipes_own_steps(raw):
    lines = recipe_lines(raw, "T1", "ResFinder", "")
    assert lines, "the demo's ResFinder has tier 1 steps"
    assert all(": " in line for line in lines)
    assert recipe_lines(raw, "T1", "ResFinder", "") != recipe_lines(raw, "T2", "ResFinder", "") or recipe_lines(raw, "T2", "ResFinder", "") == [], "MUTATION K2: the tier 2 is not the tier 1"


def test_an_unknown_table_a_missing_table_or_a_plot_without_tier_3_give_no_line(raw):
    assert recipe_lines(raw, "T1", "NoSuchTable", "") == []
    assert recipe_lines(raw, "T1", None, "") == []
    assert recipe_lines(raw, "T3", None, "") == []
    assert recipe_lines(raw, "T3", "ResFinder", "no_such_plot") == []


def test_a_tier_the_user_folded_stays_folded_after_a_redraw_and_a_new_tier_opens():
    """D-0502 for the right panel. MUTATION F1 (`tiers_open` returns every shown tier) fails here."""
    first = ("T1", "T2", "T3")
    assert tiers_open(first, None, None) == ["audit_tier_T1", "audit_tier_T2", "audit_tier_T3"], "the first draw opens every tier"
    drawn = [tier_value(t) for t in first]
    assert tiers_open(first, drawn, ["audit_tier_T2"]) == ["audit_tier_T2"], "T1 and T3 were folded by the user: they stay folded"
    assert tiers_open(first, drawn, []) == [], "every tier folded is an answer, not 'not said yet'"
    assert tiers_open(first, drawn, None) == ["audit_tier_T1", "audit_tier_T2", "audit_tier_T3"], "the page has not said anything yet: the default"
    assert tiers_open(("T1",), drawn, ["audit_tier_T2"]) == [], "a tier that is no longer shown is not opened, and T1 was folded"
    assert tiers_open(("T1", "T2", "T3"), [tier_value("T1")], ["audit_tier_T1"]) == ["audit_tier_T1", "audit_tier_T2", "audit_tier_T3"], "T2 and T3 are new in this draw: they open"


def test_the_accordion_is_drawn_with_the_tiers_the_callback_names_open(raw):
    from app.handlers.audit_stack import _tier_accordion
    seen = []

    def only_t2(shown):
        seen.append(tuple(shown))
        return ["audit_tier_T2"]
    html = str(_tier_accordion(raw, "ResFinder", "", ("T1", "T2"), {}, only_t2))
    assert seen == [("T1", "T2")]
    t1 = html.split('data-value="audit_tier_T1"')[1].split('data-value="audit_tier_T2"')[0]
    t2 = html.split('data-value="audit_tier_T2"')[1]
    assert "show" not in t1.split("accordion-body")[0].split("accordion-collapse")[-1] and "show" in t2.split("accordion-body")[0].split("accordion-collapse")[-1], html[:2000]
    assert "audit_tier_T1" in str(_tier_accordion(raw, "ResFinder", "", ("T1",), {})), "no callback: every tier open, as before"


# ---------------------------------------------------------------------------------------------------------------------
# D-1280: the right panel tells an audit step from the recipe's own step by the audit id, in the ONE list of the tier
# ---------------------------------------------------------------------------------------------------------------------

AUDIT_FILTER = {"action": "modif_filter", "column": "identity", "op": "lt", "value": 99, "na": "remove", "id": "audit_1a2b3c4d_1", "comment": "low identity"}


def _with_audit_steps(raw):
    out = copy.deepcopy(raw)
    out["data_schemas"]["ResFinder"]["tier1"]["steps"].append(dict(AUDIT_FILTER))
    out["data_schemas"]["ResFinder"]["tier2"]["steps"].append({**AUDIT_FILTER, "id": "audit_1a2b3c4d_2", "comment": "again"})
    plot = next(e for g in out["analysis_groups"].values() for p, e in g["plots"].items() if p == "amr_heatmap")
    plot.setdefault("tier3", {"steps": []}).setdefault("steps", []).append({**AUDIT_FILTER, "id": "audit_1a2b3c4d_3", "comment": "plot level"})
    return out


@pytest.mark.parametrize("tier, table, plot_id, reason", [("T1", "ResFinder", "", "low identity"), ("T2", "ResFinder", "", "again"), ("T3", None, "amr_heatmap", "plot level")])
def test_an_audit_step_is_in_the_audit_lines_and_never_in_the_recipe_lines_at_every_tier(raw, tier, table, plot_id, reason):
    """MUTATION K3 (`recipe_lines` reads every step of the tier) fails here: the audit step would be listed as the recipe's own."""
    audited = _with_audit_steps(raw)
    own_before = recipe_lines(raw, tier, table, plot_id)
    assert recipe_lines(audited, tier, table, plot_id) == own_before, "the recipe's own lines do not change when an audit step is written"
    held = file_audit_lines(audited, tier, table, plot_id)
    assert len(held) == 1 and f"(reason: {reason})" in held[0]
    assert file_audit_lines(raw, tier, table, plot_id) == [], "a recipe with no audit step has none"


def test_a_step_without_an_audit_id_is_the_recipes_own_even_when_it_has_a_comment(raw):
    """The id is the mark (D-1280): a step with a comment but no audit id is the author's, a step whose id is not the audit form too."""
    audited = copy.deepcopy(raw)
    steps = audited["data_schemas"]["ResFinder"]["tier1"]["steps"]
    steps.append({**AUDIT_FILTER, "id": None})
    steps.append({k: v for k, v in AUDIT_FILTER.items() if k != "id"})
    assert len(recipe_lines(audited, "T1", "ResFinder", "")) == len(recipe_lines(raw, "T1", "ResFinder", "")) + 2
    assert file_audit_lines(audited, "T1", "ResFinder", "") == []


def test_the_audit_lines_of_a_tier_the_item_does_not_have_are_empty(raw):
    audited = _with_audit_steps(raw)
    assert file_audit_lines(audited, "T1", "NoSuchTable", "") == [] and file_audit_lines(audited, "T3", None, "") == [] and file_audit_lines(audited, "T1", None, "") == []
