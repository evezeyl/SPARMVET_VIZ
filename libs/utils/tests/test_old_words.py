"""The "these texts still say ..." list (utils.old_words).

# @deps
# provides: —
# consumes: libs/utils/src/utils/old_words.py
# consumed_by: —
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import ast
import copy

import pytest

from utils.old_words import STEPS_CHANGED, old_words, recipe_mark


def _recipe(limit=90, *, plot_text="", why="", angle=90):
    return {
        "info": {"ui_label": "R", "description": "Made in 1990."},
        "data_schemas": {
            "hits": {"input_fields": {"gene": {"type": "String"}, "identity": {"type": "Float64"}}, "tier1": {"steps": [
                {"action": "polars_with_columns", "named_exprs": {"ok": f"pl.col('identity') > {limit}"}, "comment": "Keeps identity above 90."}]}},
            "other": {"input_fields": {"gene": {"type": "String"}}, "tier1": {"steps": [{"action": "modif_filter", "column": "gene", "op": "ne", "value": "aminoglycoside"}]}},
        },
        "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {
            "ui_label": "Hits", "from": "hits", "why": why, "mapping": {"x": "gene"},
            "layers": [{"name": "plotnine_geom_bar"}, {"name": "plotnine_theme", "params": {"angle": angle}},
                       {"name": "plotnine_labs", "params": {"caption": plot_text or "Hits above 90 (tier 3, 90% of rows)."}}]}}}},
    }


def test_a_changed_limit_lists_the_texts_of_the_place_and_of_what_is_built_from_it_and_the_guide():
    guide = "# Limits\nA hit stays above 90 identity. Version 1990 is old.\nSee step 90.\n"
    found = old_words([_recipe(90)], _recipe(95), guide)
    assert [(f.node, f.field, f.word) for f in found] == [
        ("T1:hits", "step 1, comment", "90"), ("P:p", "figure caption", "90"), ("guide", "Limits", "90")]
    assert found[2].sentence == "A hit stays above 90 identity."


def test_a_number_inside_a_word_a_version_or_a_tier_is_not_that_number():
    found = old_words([_recipe(3, plot_text="In 1990, T3 and tier 3 hold 13 rows, 3.5 each.")], _recipe(4, plot_text="In 1990, T3 and tier 3 hold 13 rows, 3.5 each."))
    assert [f.node for f in found] == []


def test_a_styling_number_of_a_layer_is_not_a_value_of_the_recipe():
    assert old_words([_recipe(95, angle=90)], _recipe(95, angle=45)) == ()


def test_a_value_that_is_back_or_not_changed_is_not_listed():
    assert old_words([_recipe(90)], _recipe(90)) == ()
    assert old_words([_recipe(90), _recipe(95)], _recipe(90)) == ()


def test_the_value_of_an_earlier_state_is_still_searched_after_a_second_change():
    found = old_words([_recipe(90), _recipe(95)], _recipe(97))
    assert {f.word for f in found} == {"90"}


def test_a_category_that_is_nowhere_any_more_is_searched_in_every_text():
    before = _recipe(why="Without the aminoglycoside genes.")
    after = copy.deepcopy(before)
    after["data_schemas"]["other"]["tier1"]["steps"][0]["value"] = "beta-lactam"
    assert [(f.node, f.field, f.word) for f in old_words([before], after)] == [("P:p", "why", "aminoglycoside")]


def test_a_renamed_column_is_listed_but_not_inside_a_longer_name_that_is_still_there():
    before = _recipe(why="One bar per gene. See gene_kind.")
    after = copy.deepcopy(before)
    for body in after["data_schemas"].values():
        body["input_fields"] = {("locus" if k == "gene" else k): v for k, v in body["input_fields"].items()}
    after["data_schemas"]["other"]["tier1"]["steps"][0]["column"] = "locus"
    after["data_schemas"]["hits"]["input_fields"]["gene_kind"] = {"type": "String"}
    after["analysis_groups"]["g"]["plots"]["p"]["mapping"]["x"] = "locus"
    found = old_words([before], after)
    assert [(f.word, f.sentence) for f in found] == [("gene", "One bar per gene.")]


def test_the_key_of_a_finding_changes_with_its_sentence_only():
    first = old_words([_recipe(90)], _recipe(95))[0]
    assert first.key == old_words([_recipe(90)], _recipe(97))[0].key
    changed = _recipe(95)
    changed["data_schemas"]["hits"]["tier1"]["steps"][0]["comment"] = "Keeps identity above 90 percent."
    assert old_words([_recipe(90)], changed)[0].key != first.key


def test_the_mark_of_a_recipe_changes_with_the_recipe():
    assert recipe_mark(_recipe(90)) == recipe_mark(_recipe(90)) != recipe_mark(_recipe(91))


def _limits(first, second, *, in_one_formula=False):
    steps = ([{"action": "modif_filter", "column": "identity", "op": "ge", "value": first, "comment": f"Keeps identity {first}."},
              {"action": "modif_filter", "column": "coverage", "op": "ge", "value": second}] if not in_one_formula else
             [{"action": "polars_remove", "predicates": f"(pl.col('identity') < {first}) | (pl.col('coverage') < {second})", "comment": "Limits 90 and 80."}])
    return {"info": {"ui_label": "R", "description": "At 90 identity and 80 coverage."}, "data_schemas": {"hits": {"input_fields": {"identity": {"type": "Float64"}}, "tier1": {"steps": steps}}}}


def test_a_later_change_of_another_place_does_not_make_the_list_of_an_earlier_one_go_away():
    def recipe(first, second):
        made = _limits(first, 1)
        made["data_schemas"]["other"] = _limits(second, 1)["data_schemas"]["hits"]
        made["info"]["description"] = "At 90 in one and 80 in the other."
        return made
    found = old_words([recipe(90, 80), recipe(95, 80)], recipe(95, 90))
    assert {f.word for f in found} == {"90", "80"}
    assert ("info", "description", "90") in [(f.node, f.field, f.word) for f in found]


@pytest.mark.parametrize("in_one_formula", [False, True])
def test_two_limits_that_were_swapped_are_both_listed(in_one_formula):
    found = old_words([_limits(90, 80, in_one_formula=in_one_formula)], _limits(80, 90, in_one_formula=in_one_formula))
    assert {f.word for f in found} == {"90", "80"}


def test_a_step_added_in_front_does_not_make_the_numbers_look_moved():
    before = _limits(90, 80)
    after = copy.deepcopy(before)
    after["data_schemas"]["hits"]["tier1"]["steps"].insert(0, {"action": "modif_filter", "column": "depth", "op": "ge", "value": 30})
    assert old_words([before], after) == ()


def test_a_guide_sentence_says_its_line_in_the_file():
    found = old_words([_recipe(90)], _recipe(95), "# Limits\n\nText.\nA hit stays above 90 identity.\n")
    assert [f.line for f in found if f.node == "guide"] == [4]


@pytest.mark.parametrize("calls", [500, 1500])
def test_a_formula_beyond_the_limits_of_the_recipe_check_is_searched_as_plain_text(calls, monkeypatch):
    def recipe(limit):
        made = _recipe(limit)
        made["data_schemas"]["hits"]["tier1"]["steps"][0]["named_exprs"]["ok"] = "pl.col('identity')" + ".abs()" * calls + f" > {limit}"
        return made

    monkeypatch.setattr(ast, "unparse", lambda node: pytest.fail("a formula this long is not taken apart"))
    assert [f.node for f in old_words([recipe(90)], recipe(95))] == ["T1:hits", "P:p"]


def test_a_heading_and_a_sentence_of_a_step_are_read():
    """Item 579: the words of a group of steps can name an old value too."""
    def with_texts(limit):
        recipe = _recipe(limit)
        recipe["data_schemas"]["hits"]["tier1"]["steps"][0].update(ui_label="Above 90 only", description="A hit needs 90 identity.", comment="")
        return recipe
    found = [(f.field, f.word) for f in old_words([with_texts(90)], with_texts(95), "") if f.node == "T1:hits"]
    assert found == [("step 1, ui_label", "90"), ("step 1, description", "90")]


def test_the_explanations_of_columns_are_read_and_are_no_values_of_the_recipe():
    """D-2016, D-2017: an explanation can name an old value too; a number that stands only in an explanation is no limit of the recipe."""
    def with_texts(limit):
        recipe = _recipe(limit)
        hits = recipe["data_schemas"]["hits"]
        hits["input_fields"]["identity"]["description"] = "Hits count above 90."
        hits["tier1"]["steps"][0].update(column_descriptions={"ok": "True above 90."}, comment="")
        return recipe
    found = [(f.field, f.word) for f in old_words([with_texts(90)], with_texts(95), "") if f.node == "T1:hits"]
    assert found == [("explanation of identity", "90"), ("step 1, explanation of ok", "90")]


def test_a_rewritten_explanation_is_no_value_that_went_away():
    def with_text(text):
        recipe = _recipe()
        recipe["data_schemas"]["hits"]["tier1"]["steps"][0]["column_descriptions"] = {"ok": text}
        return recipe
    assert old_words([with_text("resistant")], with_text("susceptible"), "The resistant hits.") == ()


def _grouped(*actions, heading="Keep the good hits", sentence="Hits above the limit.", ops=()):
    steps = [{"action": action} for action in actions]
    for step, op in zip((s for s in steps if s["action"] == "modif_filter"), ops):
        step["op"] = op
    steps[0].update({"ui_label": heading, "description": sentence})
    return {"info": {"ui_label": "R"}, "data_schemas": {"hits": {"input_fields": {"gene": {"type": "String"}}, "tier1": {"steps": steps}}}, "analysis_groups": {}}


@pytest.mark.parametrize("now", [
    _grouped("modif_filter", "polars_sort", "polars_unique"),           # added
    _grouped("modif_filter"),                                          # removed
    _grouped("polars_sort", "modif_filter"),                           # moved
    _grouped("modif_filter", "polars_head"),                           # another action
])
def test_a_heading_whose_steps_changed_is_listed(now):
    before = _grouped("modif_filter", "polars_sort")
    (found,) = old_words([before], now)
    assert (found.node, found.field, found.word) == ("T1:hits", f"step 1, {STEPS_CHANGED}", "")
    assert found.sentence == "Keep the good hits: Hits above the limit."


def test_a_changed_operator_under_a_heading_is_listed():
    found = old_words([_grouped("modif_filter", ops=("ge",))], _grouped("modif_filter", ops=("lt",)))
    assert [f.field for f in found] == [f"step 1, {STEPS_CHANGED}"]


@pytest.mark.parametrize("now", [
    _grouped("modif_filter", "polars_sort"),                                                   # nothing changed
    _grouped("modif_filter", "polars_head", sentence="The first hits."),                       # the sentence was written again with the change
    _grouped("modif_filter", "polars_head", heading="The first hits"),
])
def test_unchanged_steps_and_a_rewritten_text_are_not_listed(now):
    assert old_words([_grouped("modif_filter", "polars_sort")], now) == ()


def test_the_next_heading_ends_the_group_and_a_further_change_is_listed_again():
    def two(*first, second=("polars_sort",)):
        recipe = _grouped(*first)
        more = [{"action": a} for a in second]
        more[0]["ui_label"] = "Order"
        recipe["data_schemas"]["hits"]["tier1"]["steps"] += more
        return recipe
    before = two("modif_filter")
    (found,) = old_words([before], two("modif_filter", second=("polars_sort", "polars_head")))
    assert found.sentence == "Order"
    (again,) = old_words([before], two("modif_filter", second=("polars_sort", "polars_tail")))
    assert again.key != found.key


def test_a_step_added_and_removed_again_by_hand_leaves_the_heading_unlisted():
    first = _grouped("modif_filter", "polars_sort")
    more = _grouped("modif_filter", "polars_sort", "polars_head")
    assert old_words([first, more], _grouped("modif_filter", "polars_sort")) == ()
    assert len(old_words([first, _grouped("modif_filter", "polars_sort")], more)) == 1


@pytest.mark.parametrize("setting, was, now", [("how", "left", "inner"), ("na", "keep", "remove")])
def test_another_join_kind_or_missing_value_handling_lists_the_heading(setting, was, now):
    before, after = _grouped("polars_join"), _grouped("polars_join")
    for recipe, value in ((before, was), (after, now)):
        recipe["data_schemas"]["hits"]["tier1"]["steps"][0][setting] = value
    assert [f.field for f in old_words([before], after)] == [f"step 1, {STEPS_CHANGED}"]


@pytest.mark.parametrize("layer, field", [
    ({"name": "plotnine_labs", "params": {"x": "Each gene"}}, "figure x"),
    ({"name": "plotnine_ggtitle", "params": {"title": "Each gene"}}, "figure ggtitle title"),
    ({"name": "plotnine_ggtitle", "params": {"title": "T", "subtitle": "Each gene"}}, "figure ggtitle subtitle"),
    ({"name": "plotnine_xlab", "params": {"label": "Each gene"}}, "figure xlab label"),
    ({"name": "plotnine_ylab", "params": {"y": "Each gene"}}, "figure ylab y"),
    ({"name": "plotnine_scale_fill_brewer", "params": {"name": "Each gene"}}, "figure scale_fill_brewer name"),
    ({"name": "plotnine_annotate", "params": {"geom": "text", "label": "Each gene"}}, "figure annotate label"),
    ({"name": "plotnine_annotate", "params": {"geom": "text", "label": ["n = 2", "Each gene"]}}, "figure annotate label"),
    ({"name": "plotnine_guide_legend", "params": {"title": "Each gene", "mapping": "fill"}}, "figure guide_legend title"),
    ({"name": "plotnine_geom_text", "params": {"label": "Each gene"}}, "figure geom_text label"),
    (None, "figure title of the fill legend"),
])
def test_an_old_name_is_found_in_every_kind_of_figure_text(layer, field):
    before = _recipe()
    plot = before["analysis_groups"]["g"]["plots"]["p"]
    if layer is None:
        plot["guides"] = {"fill": {"title": "Each gene"}}
    else:
        plot["layers"].append(layer)
    after = copy.deepcopy(before)
    for body in after["data_schemas"].values():
        body["input_fields"] = {("locus" if k == "gene" else k): v for k, v in body["input_fields"].items()}
    after["data_schemas"]["other"]["tier1"]["steps"][0]["column"] = "locus"
    after["analysis_groups"]["g"]["plots"]["p"]["mapping"]["x"] = "locus"
    assert [(f.field, f.word) for f in old_words([before], after)] == [(field, "gene")]


FISH_AS_TWO_HALVES = "\ud83d\udc1f"          # what YAML gives for the two escapes "\\ud83d\\udc1f"
HALF = "\ud83d"


@pytest.mark.parametrize("written,shown", [(FISH_AS_TWO_HALVES, "\U0001f41f"), (HALF, "\ufffd")])
def test_a_recipe_with_a_character_written_in_halves_is_compared_and_its_texts_can_be_shown(written, shown):
    before, after = _recipe(90, why=f"Above 90 {written} identity."), _recipe(95, why=f"Above 90 {written} identity.")
    before["analysis_groups"]["g"]["plots"]["p"]["ui_label"] = after["analysis_groups"]["g"]["plots"]["p"]["ui_label"] = f"Hits {written}"
    recipe_mark(after)                                                                      # no error
    assert recipe_mark(after) != recipe_mark(before)
    found = old_words([before], after, f"# Limits {shown}\nAbove 90 {shown} identity.\n")
    said = [f.sentence for f in found if f.node == "P:p" and f.field == "why"]
    assert said == [f"Above 90 {shown} identity."]
    for finding in found:
        " ".join((finding.node, finding.field, finding.sentence, finding.word, finding.key)).encode("utf-8")


def test_a_word_written_in_halves_is_found_in_the_guide_that_holds_the_character():
    before, after = _recipe(), _recipe()
    before["data_schemas"]["other"]["tier1"]["steps"][0]["value"] = f"ab {FISH_AS_TWO_HALVES}"
    found = old_words([before], after, "Rows of ab \U0001f41f are removed.\n")
    assert [(f.node, f.word) for f in found] == [("guide", "ab \U0001f41f")]
