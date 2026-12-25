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

from app.blueprint import used_lists
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import SetValue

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
    assert not list(model.session.folder.glob("earlier-*"))


def test_a_column_of_a_place_is_listed_with_the_line_of_the_tree_it_opens(model):
    sel = model.selection("table:ResFinder")
    assert "identity" in used_lists.column_choices(model, sel)
    head, lines, notes = used_lists.column_uses_view(model, sel, "identity")
    assert head.startswith("Used in ") and not notes
    assert any("in a formula" in line.text and line.key == "tier:schema:ResFinder:tier1" for line in lines)
    assert used_lists.column_count(model, model.selection("fields:ResFinder"), "identity")[0] >= 1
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
