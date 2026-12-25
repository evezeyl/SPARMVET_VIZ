"""BLUEPRINT's two lists on a real draft session: "used in ..." and "these texts still say ..." (app/blueprint/used_lists.py).

# @deps
# provides: —
# consumes: app/blueprint/used_lists.py, app/blueprint/screen_model.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# consumed_by: —
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import re
from pathlib import Path

import pytest

from app.blueprint import used_lists, words
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.shared.catalogues import action_schemas
from blueprint_arch import draft_session
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import SetValue
from utils.recipe_uses import RecipeUses, whole_table_actions

ROOT = Path(__file__).resolve().parents[2]
RECIPE = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
LIMIT = ("data_schemas", "ResFinder", "tier1", "steps")


@pytest.fixture()
def model(tmp_path):
    store = DraftStore(tmp_path / "sessions")
    result = store.import_recipe(RECIPE, name="t")
    return ScreenModel(result.session, BlueprintSettings(folder=tmp_path / "sessions", ))


def _steps(model):
    return model.raw()["data_schemas"]["ResFinder"]["tier1"]["steps"]


def _raise_limit(model):
    index, step = next((i, s) for i, s in enumerate(_steps(model)) if "> 90" in str(s.get("named_exprs")))
    name, formula = next(iter(step["named_exprs"].items()))
    model.session.apply(SetValue(LIMIT + (index, "named_exprs", name), formula.replace("> 90", "> 95")))


def test_the_texts_that_still_say_the_old_limit_are_listed_and_go_away_after_undo(model):
    assert used_lists.old_texts(model) == used_lists.OldTexts()
    _raise_limit(model)
    found = used_lists.old_texts(model)
    guide = [t for t in found.texts if t.in_guide]
    told = {t.where for t in found.texts}
    assert {"T1: ResFinder, step 4, comment", "T1: ResFinder, step 9, comment"} <= told, told
    said = re.findall(r"(?<![\w.])90(?![\w]|[.,]\d)", RECIPE.with_name(RECIPE.stem + "_readme.md").read_text(encoding="utf-8"))
    assert guide and len(guide) <= len(said)                   # every listed sentence of the guide says 90
    assert all("90" in t.sentence for t in found.texts)
    assert found.guide_changed and {t.word for t in found.texts} == {"90"}
    assert all(t.opens == "" for t in guide)
    assert {t.opens for t in found.texts if not t.in_guide} <= {n.key for n in model.tree()} - {""}
    model.session.undo()
    assert used_lists.old_texts(model) == used_lists.OldTexts()


def test_a_text_said_to_be_right_stays_away_and_the_guide_reminder_ends_when_checked(model):
    _raise_limit(model)
    total = len(used_lists.old_texts(model).texts)
    first = used_lists.old_texts(model).texts[0]
    used_lists.this_is_right(model, first.key)
    used_lists.guide_checked(model)
    again = used_lists.old_texts(model)
    assert first.key not in [t.key for t in again.texts] and len(again.texts) == total - 1 and not again.guide_changed
    reopened = ScreenModel(model.session.__class__(model.session.folder), model.settings)
    assert used_lists.old_texts(reopened).texts == again.texts
    assert "old_words.json" not in {str(p.relative_to(model.session.recipe_folder)) for p in model.session.recipe_folder.rglob("*")}


def test_the_recipe_files_are_not_written_by_the_lists(model):
    _raise_limit(model)
    before = {p: p.read_bytes() for p in model.session.recipe_folder.rglob("*") if p.is_file()}
    found = used_lists.old_texts(model)
    used_lists.this_is_right(model, found.texts[0].key)
    assert before == {p: p.read_bytes() for p in model.session.recipe_folder.rglob("*") if p.is_file()}
    assert not list(model.session.folder.glob("earlier*"))


def test_a_column_of_a_place_is_listed_with_the_line_of_the_tree_it_opens(model):
    sel = model.selection("table:ResFinder")
    assert "identity" in used_lists.column_choices(model, sel)
    head, lines, notes = used_lists.column_uses_view(model, sel, "identity")
    assert re.fullmatch(r"\d+ uses? in \d+ places?", head) and not notes
    assert any("in a formula" in line.text and line.key == "tier:schema:ResFinder:tier1" for line in lines)
    uses, places, complete = used_lists.column_count(model, model.selection("fields:ResFinder"), "identity")
    assert complete and uses >= places >= 1 and head == used_lists.counted(uses, places) and uses == len(lines)
    readers, figures, problem = used_lists.place_lines(model, model.selection("tier:schema:ResFinder:tier1"))
    assert readers and figures and not problem
    assert all(line.key for line in readers + figures)


def test_home_does_not_read_these_lists():
    """HOME's judgement of a drop stays as it is (item 284.7, D-1640): nothing of this reading reaches it."""
    places = [ROOT / "app" / "handlers", ROOT / "app" / "modules", ROOT / "app" / "shared", ROOT / "libs" / "utils" / "src" / "utils" / "lineage_walk.py",
              ROOT / "libs" / "utils" / "src" / "utils" / "key_drop.py", ROOT / "libs" / "utils" / "src" / "utils" / "step_effects.py"]
    files = [f for p in places for f in (p.rglob("*.py") if p.is_dir() else [p])]
    assert len(files) > 20
    users = [str(f.relative_to(ROOT)) for f in files for word in ("recipe_uses", "old_words", "used_lists")
             if any(f"import {word}" in line or f"{word} import" in line for line in f.read_text(encoding="utf-8").splitlines())]
    assert not users


def test_each_earlier_state_is_read_once(model, monkeypatch):
    reads = []
    real = draft_session.load_recipe
    monkeypatch.setattr(draft_session, "load_recipe", lambda path, **kw: (reads.append(Path(path)), real(path, **kw))[1])

    def earlier_reads():
        return len([p for p in reads if "earlier-states" in p.parts])

    steps = _steps(model)
    index, name, formula = next((i, n, f) for i, s in enumerate(steps) for n, f in (s.get("named_exprs") or {}).items() if "> 90" in f)
    for change in range(1, 6):
        model.session.apply(SetValue(LIMIT + (index, "named_exprs", name), formula.replace("> 90", f"> {90 + change}")))
        used_lists.old_texts(model)
        assert earlier_reads() == change                     # one more change, one more read
    used_lists.old_texts(model)
    model.session.undo()
    used_lists.old_texts(model)
    assert earlier_reads() == 5                              # nothing new to read after a redraw or an undo

    reopened = ScreenModel(model.session.__class__(model.session.folder), model.settings)          # the session opened again, as after the app was stopped
    found = used_lists.old_texts(reopened)
    assert earlier_reads() == 5 and found.texts
    assert [s for s in reopened.session.earlier_recipes()] == [s for s in model.session.earlier_recipes()]

def test_the_earlier_states_read_back_as_they_were_written(model):
    steps = _steps(model)
    index, name, formula = next((i, n, f) for i, s in enumerate(steps) for n, f in (s.get("named_exprs") or {}).items() if "> 90" in f)
    for limit in (91, 92, 93):                               # the files have the same size each time
        model.session.apply(SetValue(LIMIT + (index, "named_exprs", name), formula.replace("> 90", f"> {limit}")))
    said = [state["data_schemas"]["ResFinder"]["tier1"]["steps"][index]["named_exprs"][name] for state in model.session.earlier_recipes()]
    assert said == [formula.replace("> 90", f"> {limit}") for limit in (90, 91, 92)]


def test_a_recipe_that_does_not_read_has_no_list_and_says_so(model):
    _raise_limit(model)
    model.session.recipe_file.write_text("info: [\n", encoding="utf-8")
    broken = ScreenModel(model.session.__class__(model.session.folder), model.settings)
    found = used_lists.old_texts(broken)
    assert not found.texts and "cannot be made" in found.problem


def test_every_summary_of_the_whole_table_in_the_registry_is_listed():
    summaries = whole_table_actions(action_schemas())
    assert {"polars_sum", "polars_mean", "polars_max"} <= summaries and "polars_group_by" not in summaries
    for action in summaries:
        raw = {"data_schemas": {"a": {"input_fields": {"gene": {"type": "String"}}, "tier1": {"steps": [{"action": action}]}}}}
        uses = RecipeUses(raw, summaries).column("DS:a", "gene")
        assert [u.how for u in uses.uses] == ["all"], action


def test_many_guide_sentences_of_one_word_are_closed_under_one_line_and_none_is_left_out():
    texts = tuple(used_lists.OldText("Guide", f"s{i}", "gene", f"g{i}", "", True) for i in range(used_lists.GROUPED_FROM)) + (
        used_lists.OldText("Guide", "t", "90", "h", "", True), used_lists.OldText("T1", "u", "gene", "i", "tier:x", False))
    shown, grouped = used_lists.guide_groups(texts)
    assert [t.key for t in shown] == ["h", "i"]
    assert [(word, len(held)) for word, held in grouped] == [("gene", used_lists.GROUPED_FROM)]


def test_a_table_or_step_says_in_how_many_places_it_is_used_and_no_second_count():
    assert used_lists.place_count(12) == "Used in 12 places."
    assert used_lists.place_count(1) == "Used in 1 place."
    assert used_lists.place_count(0) == words.PLACE_NOT_READ
