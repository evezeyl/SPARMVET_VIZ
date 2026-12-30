"""BLUEPRINT's two lists on a real draft session: "used in ..." and "these texts still say ..." (app/blueprint/used_lists.py).

# @deps
# provides: —
# consumes: app/modules/audit_tiers.py, app/handlers/audit_stack.py, app/blueprint/used_lists.py, app/blueprint/screen_model.py, libs/blueprint_arch/src/blueprint_arch/draft_session.py
# consumed_by: —
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import ast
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
    said = re.findall(r"(?<![\w.])90(?![\w]|[.,]\d)", RECIPE.with_name(RECIPE.stem + "_guide.md").read_text(encoding="utf-8"))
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


# The one exception to the guard below. It is for the WORDS of a step, never for a judgement: the right panel of Audit mode says "Makes x" or "Changes x",
# which needs the column names before the step, and `RecipeUses.step_facts` is where they are told. The two tests after the guard hold what it rests on.
_WORDS_ONLY = ("app/modules/audit_tiers.py", "recipe_uses")
_LINE_MAKERS = {"recipe_lines", "recipe_groups", "file_audit_lines", "_facts_of"}      # the functions of audit_tiers that reach those names


def test_home_does_not_read_these_lists():
    """HOME's judgement of a drop stays as it is (item 284.7, D-1640): nothing of this reading reaches it."""
    places = [ROOT / "app" / "handlers", ROOT / "app" / "modules", ROOT / "app" / "shared", ROOT / "libs" / "utils" / "src" / "utils" / "lineage_walk.py",
              ROOT / "libs" / "utils" / "src" / "utils" / "key_drop.py", ROOT / "libs" / "utils" / "src" / "utils" / "step_effects.py"]
    files = [f for p in places for f in (p.rglob("*.py") if p.is_dir() else [p])]
    assert len(files) > 20
    users = [(str(f.relative_to(ROOT)), word) for f in files for word in ("recipe_uses", "old_words", "used_lists")
             if any(f"import {word}" in line or f"{word} import" in line for line in f.read_text(encoding="utf-8").splitlines())]
    assert users == [_WORDS_ONLY]


def test_the_exception_takes_only_the_names_before_a_step():
    """audit_tiers imports the class alone, and asks an object of it for `step_facts` (and for its graph, to find the place): no used list."""
    tree = ast.parse((ROOT / _WORDS_ONLY[0]).read_text(encoding="utf-8"))
    imported = [(n.module, a.name, a.asname) for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names if "recipe_uses" in f"{n.module}.{a.name}"]
    assert imported == [("utils.recipe_uses", "RecipeUses", None)]
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "RecipeUses"]
    bound = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and n.value in calls]
    mentions = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "RecipeUses"]
    assert len(calls) == len(bound) == len(mentions), "every object of the class is kept under a name, and the class is not handed on"
    names = {t.id for n in bound for t in n.targets}
    asked = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in names}
    assert asked == {"graph", "step_facts"}
    loads = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in names and isinstance(n.ctx, ast.Load)]
    assert len(loads) == sum(isinstance(n, ast.Attribute) and n.value in loads for n in ast.walk(tree)), "the object is not handed on"


def test_no_function_that_judges_takes_the_lines_made_with_those_names():
    """Only the drawing of the right panel asks audit_tiers for the lines: a function that judges a step or a drop would have to be named here first."""
    users = set()
    for path in [*(ROOT / "app").rglob("*.py"), *ROOT.glob("libs/*/src/**/*.py")]:
        relative = str(path.relative_to(ROOT))
        if relative.startswith("app/tests/"):
            continue

        def visit(node, inside, relative):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                inside = node.name
            name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
            if name in _LINE_MAKERS:
                users.add((relative, inside, name))
            if isinstance(node, ast.ImportFrom):
                users.update((relative, "import", a.name) for a in node.names if a.name in _LINE_MAKERS)
            for child in ast.iter_child_nodes(node):
                visit(child, inside, relative)

        visit(ast.parse(path.read_text(encoding="utf-8")), "", relative)
    assert users == {("app/modules/audit_tiers.py", "recipe_lines", "_facts_of"), ("app/modules/audit_tiers.py", "file_audit_lines", "_facts_of"),
                     ("app/handlers/audit_stack.py", "import", "recipe_lines"), ("app/handlers/audit_stack.py", "import", "file_audit_lines"),
                     ("app/handlers/audit_stack.py", "_tier_boxes", "recipe_lines"), ("app/handlers/audit_stack.py", "_tier_boxes", "file_audit_lines"),
                     ("app/modules/audit_tiers.py", "recipe_groups", "recipe_lines"), ("app/modules/recipe_steps_block.py", "import", "recipe_groups"),     # the block of the same panel, drawing only
                     ("app/modules/recipe_steps_block.py", "recipe_steps_block", "recipe_groups")}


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
    assert reopened.session.earlier() == model.session.earlier()

def test_the_earlier_states_read_back_as_they_were_written(model):
    steps = _steps(model)
    index, name, formula = next((i, n, f) for i, s in enumerate(steps) for n, f in (s.get("named_exprs") or {}).items() if "> 90" in f)
    for limit in (91, 92, 93):                               # the files have the same size each time
        model.session.apply(SetValue(LIMIT + (index, "named_exprs", name), formula.replace("> 90", f"> {limit}")))
    said = [state["data_schemas"]["ResFinder"]["tier1"]["steps"][index]["named_exprs"][name] for state in model.session.earlier().states]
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


# -- a long history of changes is read quickly -------------------------------------------------------------------------------------------------------------

def _change_limit(model, limit):
    index, name, formula = next((i, n, f) for i, s in enumerate(_steps(model)) for n, f in (s.get("named_exprs") or {}).items() if re.search(r"> 9\d", f))
    model.session.apply(SetValue(LIMIT + (index, "named_exprs", name), re.sub(r"> 9\d", f"> {limit}", formula)))


def _count_reads(monkeypatch):
    reads = []
    real = draft_session.load_recipe
    monkeypatch.setattr(draft_session, "load_recipe", lambda path, **kw: (reads.append(Path(path)), real(path, **kw))[1])
    return lambda: len([p for p in reads if "earlier-states" in p.parts])


def test_only_the_newest_changes_are_compared_and_the_list_says_so(model, monkeypatch):
    monkeypatch.setattr(draft_session, "EARLIER_CHANGES_READ", 2)
    reads = _count_reads(monkeypatch)
    for limit in (91, 92, 93, 94, 95):
        _change_limit(model, limit)
    history = model.session.earlier()
    assert (history.compared, history.changes, len(history.states)) == (2, 5, 2)
    assert reads() == 3                                      # the two newest, and the first state for the guide
    assert "> 90" in str(history.original)
    found = used_lists.old_texts(model)
    assert found.compared == words.OLD_COMPARED.format(n=2, total=5) and found.guide_changed
    assert not found.texts                                   # the texts say 90, which only an older state held
    assert len(list((model.session.folder / draft_session.STATES_DIR).glob("*.json"))) == 3
    _change_limit(model, 96)                                 # the state that is no longer among the newest is removed
    model.session.earlier()
    assert len(list((model.session.folder / draft_session.STATES_DIR).glob("*.json"))) == 3


def test_a_short_history_is_compared_whole_and_the_list_says_nothing_about_it(model):
    _change_limit(model, 91)
    history = model.session.earlier()
    assert (history.compared, history.changes) == (1, 1)
    assert used_lists.old_texts(model).compared == ""


def test_equal_texts_are_read_once(model, monkeypatch):
    reads = _count_reads(monkeypatch)
    for limit in (91, 90, 91, 90, 91):
        _change_limit(model, limit)
        used_lists.old_texts(model)
    assert reads() == 2 and len(model.session.earlier().states) == 5
    assert len(list((model.session.folder / draft_session.STATES_DIR).glob("*.json"))) == 2


def test_reading_stops_at_its_time_and_goes_on_at_the_next_one(model, monkeypatch):
    for limit in (91, 92, 93, 94):
        _change_limit(model, limit)
    reads = _count_reads(monkeypatch)
    monkeypatch.setattr(draft_session, "EARLIER_SECONDS", 0)
    assert model.session.earlier().compared == 1             # at least one new state each time
    assert model.session.earlier().compared == 2
    assert reads() == 3                                      # two states and the first one


def test_a_session_file_with_too_many_changes_is_refused(model, tmp_path):
    for limit in (91, 92, 93):
        _change_limit(model, limit)
    store = DraftStore(tmp_path / "sessions")
    archive = store.export_session(model.session.id, tmp_path / "s.zip")
    limits = draft_session.ImportLimits(max_zip_bytes=10**8, max_unpacked_bytes=10**9, max_members=50_000, max_changes=2)
    before = sorted(p.name for p in store.root.iterdir())
    with pytest.raises(draft_session.SessionRefused, match="3 changes.*at most 2.*Nothing was written"):
        store.import_session(archive, limits=limits)
    assert sorted(p.name for p in store.root.iterdir()) == before
    assert store.import_session(archive).session.changes()


@pytest.mark.parametrize("written,shown", [("\ud83d\udc1f", "\U0001f41f"), ("\ud83d", "\ufffd")])
def test_the_box_of_old_texts_holds_readable_text_when_a_name_has_a_character_written_in_halves(model, monkeypatch, written, shown):
    """`\\ud83d\\udc1f` in a recipe loads as two halves, which no page can be sent."""
    _raise_limit(model)
    raw = model.raw
    def halves():
        held = raw()
        held["info"]["description"] = f"Above 90 {written}."
        return held
    monkeypatch.setattr(model, "raw", halves)
    monkeypatch.setattr(used_lists, "_title", lambda m, node: f"Figure Name {written}")
    found = used_lists.old_texts(model)
    assert any(t.sentence == f"Above 90 {shown}." for t in found.texts), [t.sentence for t in found.texts]
    assert any(t.where.startswith(f"Figure Name {shown}") for t in found.texts)
    " ".join(part for t in found.texts for part in (t.where, t.sentence, t.word)).encode("utf-8")
