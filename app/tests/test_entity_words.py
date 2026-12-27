"""The word for what is counted is the recipe's own (item 643, D-0512): with `entity: {noun: farm, plural: farms}` the panel, the removal note and the line of the counts say farms; without the
section they say "entities". The report is in `test_audit_steps_table.py`; the guard against a fixed word is `test_no_fixed_sample_word.py`.

# @deps
# consumes: libs/utils/src/utils/entity_words.py, app/modules/incomplete_removal.py, app/modules/place_samples.py, app/handlers/audit_stack.py
# @end_deps
"""
import re

import pytest
from shiny import reactive

from utils.entity_words import SHOWN_MAX, EntityWords, entity_words
from app.handlers import audit_stack
from app.modules import incomplete_removal as removal
from app.modules.removal_facts import Line
from app.modules.place_samples import SampleCounts
from app.tests.test_audit_bin_check import OTHER, setup, world  # noqa: F401
from app.tests.test_audit_sections import _condition
from app.tests.test_no_fixed_sample_word import WORD

FARMS = {"entity": {"noun": "farm", "plural": "farms", "population": "T"}}


def test_the_words_are_the_recipes_and_entity_without_them():
    assert entity_words(FARMS) == EntityWords("farm", "farms")
    for nothing in ({}, None, {"entity": None}, {"entity": "farm"}, {"entity": {"noun": "farm"}}, {"entity": {"noun": " ", "plural": "farms"}}, {"entity": {"noun": 3, "plural": 4}}):
        assert entity_words(nothing) == EntityWords("entity", "entities"), nothing
    words = entity_words(FARMS)
    assert (words.counted(1), words.counted(0), words.counted(3), words.title()) == ("1 farm", "0 farms", "3 farms", "Farms")


def test_a_hostile_or_long_word_is_one_line_of_text_and_cut_where_shown():
    words = entity_words({"entity": {"noun": "a\n<b>\x00x", "plural": "y" * 200}})
    assert words.noun == "a <b> x" and words.plural == "y" * 200
    assert len(words.short().plural) == SHOWN_MAX and words.short().plural.endswith("\u2026") and words.short().noun == words.noun


def _note_text(entity):
    conditions = [_condition(holds=("P1", "P2"), counted=("P3",), totals_clean=("P4",), unknown=("P5",), not_checked=(removal.NotChecked("P6", removal.NOT_READ, "sample_id"),))]
    conditions += [_condition(counted=("P3",), one=True)]
    note = removal.note_of(conditions, None, str, str, entity=entity)
    said = [line for block in note.blocks for line in block.text()] + list(note.warnings) + [f"{head} {' '.join(map(str, items))}" for head, items in note.listed]
    return "\n".join(said).replace("sample_id", "").replace("Figure(", "")


@pytest.mark.parametrize("entity,noun", [(EntityWords("farm", "farms"), "farm"), (EntityWords(), "entit")])
def test_the_removal_note_speaks_of_the_word_of_the_recipe_and_never_of_samples(entity, noun):
    text = _note_text(entity)
    assert noun in text and not WORD.search(text), text


@pytest.mark.parametrize("recipe,title,line", [(FARMS, "Farms", "farms: 3 before, 2 after"), ({}, "Entities", "entities: 3 before, 2 after")])
def test_the_box_of_the_counts_in_the_panel(world, monkeypatch, recipe, title, line):  # noqa: F811
    home, _, _ = setup(world, monkeypatch, [OTHER])
    home.cfg.raw_config.pop("entity", None)
    home.cfg.raw_config.update(recipe)
    home.open_recipe["samples"] = lambda node: SampleCounts("sample_id", 3, 2)
    home.open_recipe.pop("incomplete", None)
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "audit_shown_place": "T1:T"})
        html = str(home.outputs["audit_nodes_tier3"]())
    text = re.sub(r"<[^>]*>", " ", html)
    assert line in text and title in text and not WORD.search(text), text
    assert "different values of sample_id" in html


def test_a_word_with_a_capital_of_its_own_stays_as_written_at_the_start_of_a_title():
    for plural, title in (("mRNA", "mRNA"), ("mRNA clones", "mRNA clones"), ("pH values", "pH values"), ("farms", "Farms"), ("isolates of E. coli", "Isolates of E. coli"), ("økter", "Økter")):
        assert EntityWords("x", plural).title() == title, plural


def test_the_full_words_are_given_for_the_hover_only_when_one_is_cut():
    assert EntityWords("farm", "farms").full_on_hover() is None
    long = EntityWords("farm", "y" * 200)
    assert long.full_on_hover() == "farm / " + "y" * 200


@pytest.mark.parametrize("plural", ["farms", "y" * 200])
def test_a_cut_word_in_a_removal_note_has_the_full_word_on_hover(world, monkeypatch, plural):  # noqa: F811
    monkeypatch.setattr(audit_stack, "trial_lines", lambda *a, **k: [Line("a sentence of the removal", (), "")])
    monkeypatch.setattr(audit_stack, "heading_warning", lambda facts, entity: None)
    home, _, _ = setup(world, monkeypatch, [OTHER])
    home.cfg.raw_config["entity"] = {"noun": "farm", "plural": plural, "population": "T"}
    home.open_recipe["samples"] = lambda node: SampleCounts("sample_id", 3, 2)
    condition = _condition(holds=("P1",))
    home.open_recipe["removal"] = lambda: (["a fact"], None)
    home.open_recipe["incomplete"] = lambda node, here: removal.note_of([condition], None, str, str, here, entity=entity_words(home.cfg.raw_config).short())
    with reactive.isolate():
        home.home_state.set({**home.home_state.get(), "audit_shown_place": "T1:T"})
        html = str(home.outputs["audit_nodes_tier3"]())
    block = re.search(r'<div class="spv-audit-incomplete-block"[^>]*>', html)
    assert block, html
    assert (f'title="farm / {plural}"' in block.group(0)) == (len(plural) > SHOWN_MAX), block.group(0)
    assert ("title=" in block.group(0)) == (len(plural) > SHOWN_MAX)
    removed = re.search(r'<div class="spv-trial-removal"[^>]*>', html)
    assert removed and (f'title="farm / {plural}"' in removed.group(0)) == (len(plural) > SHOWN_MAX), html
