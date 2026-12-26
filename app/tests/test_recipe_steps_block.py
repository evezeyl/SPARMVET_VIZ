"""The block "Recipe steps" of the right panel (item 579): groups under headings, numbers that run on, formulas in the fold; no heading, one list as before."""
import copy

from app.modules.audit_sections import AuditFolds
from app.modules.recipe_steps_block import NO_STEPS, recipe_steps_block
from utils.recipe_guide import outline_of

RAW = {"data_schemas": {"a": {"source": {}, "input_fields": {"id": {"type": "String"}, "n": {"type": "Int64"}}, "tier1": {"steps": [
    {"action": "polars_drop_nulls", "subset": ["id"]},
    {"action": "polars_with_columns", "named_exprs": {"big": "pl.col('n')  >  5"}, "ui_label": "Keep <the> good", "description": "A hit counts above 5."},
    {"action": "polars_drop", "columns": ["n"]},
    {"action": "polars_unique", "subset": ["id"], "keep": "first", "maintain_order": True, "ui_label": "One per id"},
]}}}}


def _html(raw, folds=None, place="T1:a"):
    return str(recipe_steps_block(folds or AuditFolds(), "k", raw, place))


def test_without_a_heading_one_numbered_list_as_before():
    raw = copy.deepcopy(RAW)
    for step in raw["data_schemas"]["a"]["tier1"]["steps"]:
        step.pop("ui_label", None), step.pop("description", None)
    html = _html(raw)
    assert html.count("<ol") == 1 and html.count("audit-node-tier2") == 4
    assert "<details" not in html and "spv-step" not in html and " start=" not in html


def test_groups_headings_sentences_and_numbers_that_run_on():
    html = _html(RAW)
    assert html.count("audit-node-tier2") == 4
    assert "Keep &lt;the&gt; good" in html and "A hit counts above 5." in html and "One per id" in html
    assert html.count("<details") == 2 and "2 steps" in html and "1 step<" in html
    assert 'start="2"' in html and 'start="4"' in html
    assert html.index("are removed") < html.index("Keep &lt;the&gt; good") < html.index("A hit counts") < html.index("One per id")
    assert "big = pl.col(&#x27;n&#x27;) &gt; 5" in html or "big = pl.col('n') &gt; 5" in html
    assert " open" not in html      # the steps of a group are folded at first


def test_an_opened_group_stays_open():
    folds = AuditFolds()
    folds.set("k:g1", True)
    html = _html(RAW, folds)
    assert html.count('open=""') == 1 and 'data-fold="k:g1"' in html


def test_a_place_with_no_step_says_so():
    assert NO_STEPS in _html(RAW, place="T1:missing")


def test_the_guide_outline_holds_the_groups_only_where_a_heading_is():
    place = next(p for p in outline_of(RAW) if p.id == "T1:a")
    assert [(g.heading, g.start, g.end) for g in place.groups] == [("", 0, 1), ("Keep <the> good", 1, 3), ("One per id", 3, 4)]
    plain = copy.deepcopy(RAW)
    for step in plain["data_schemas"]["a"]["tier1"]["steps"]:
        step.pop("ui_label", None)
    assert next(p for p in outline_of(plain) if p.id == "T1:a").groups == ()
