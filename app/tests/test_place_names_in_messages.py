"""Every message names a place as HOME does ("T2: <label>", D-1704, D-1766), one test for each kind of message, and one that walks the message texts for the old forms.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_names_in_messages.py -q
MUTATION M1: `place_names.place_name` returns the node id -> every message test fails. MUTATION M2: an f-string "The tier 2 '{x}'" written back into `app/shared/build.py` -> the walk fails.
"""
import ast
import re
from pathlib import Path

import pytest

from app.modules import export_audit_check, opening_build
from app.modules.audit_log import EVENT_ADDED, EVENT_REMOVED  # noqa: F401 - the two events the log view names places in
from app.modules.audit_run import RecipeFault
from app.modules.session_manager import key_drop_notice, split_key_drops
from app.shared import build
from utils.key_drop import DropGate
from utils.place_names import place_namer
from utils.recipe_graph import build_graph

ROOT = Path(__file__).resolve().parents[2]

RAW = {
    "id": "r",
    "data_schemas": {
        "Prøver": {"ui_label": "Prøver fra Ås", "input_fields": {"id": {"type": "String", "is_entity_id": True}, "g": {"type": "String"}}, "tier1": {"steps": []},
                   "tier2": {"one": {"ui_label": "Per prøve", "from": "Prøver", "steps": [{"action": "polars_head", "n": 5}]}}},
        "other": {"input_fields": {"id": {"type": "String", "is_entity_id": True}}, "tier1": {"steps": []}},
    },
    "joins": {"J": {"ui_label": "Joined", "from": ["Prøver", "other"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "other", "on": ["id"], "how": "left", "maintain_order": "left_right"}]}}},
    "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "J"}}}},
}
NAME = "T1: Prøver fra Ås"


def test_a_column_drop_refused_names_the_place_as_home_does():
    said = DropGate(RAW).problem("T1:Prøver", ["id"])
    assert NAME in said and "T1: Joined" in said and "T1:Prøver" not in said and "(Table, T1)" not in said
    plain = DropGate(RAW).plain_refusal("T1:Prøver", ["id"])
    assert NAME in plain and "(Table, T1)" not in plain


def test_the_restore_notice_names_the_place_as_home_does_and_the_stored_step_keeps_its_id():
    step = {"id": "a1", "node_type": "drop_column", "place": "T1:Prøver", "params": {"column": "id"}, "reason": "r"}
    kept, refused = split_key_drops([step], RAW)
    assert not kept and refused[0]["place"] == "T1:Prøver", "the machine value stays the node id"
    assert f"written at {NAME}" in key_drop_notice(refused, 0)


def test_the_blocked_export_notice_names_the_place_as_home_does():
    failure = export_audit_check.StepFailure("a1", "T2:one", "no such column", "words", "r", [])
    said = export_audit_check.blocked_audit_notice([failure], place_namer(RAW, build_graph(RAW)))
    assert "The place: T2: Per prøve" in said and "T2:one" not in said


def test_a_fault_of_the_recipe_names_the_place_as_home_does_and_keeps_the_id():
    fault = RecipeFault("T2:one", ["a1"], "boom", "T2: Per prøve")
    assert "the place T2: Per prøve cannot be built" in str(fault) and fault.fault_place == "T2:one"


def test_the_opening_problems_name_the_place_as_home_does():
    label = opening_build._place_label
    assert label(RAW, opening_build.BuildItem(opening_build.TIER1, "Prøver", "k", "Prøver")) == NAME
    assert label(RAW, opening_build.BuildItem(opening_build.TIER2, "one", "k", "Prøver")) == "T2: Per prøve (table Prøver fra Ås)"


def test_a_build_error_and_its_tip_name_the_place_as_home_does():
    assert build._place_shown(RAW, "one", 2) == "T2: Per prøve"
    assert build._in_recipe(RAW, "one", 2) == "T2: Per prøve (its id there is 'one')"
    assert build._in_recipe(RAW, "other") == "T1: other"


OLD_FORMS = re.compile(r"\(tier [123]\)|\btier [23] '\{\}'|\btier 1 of the (?:table|join) '\{\}'|named T[23] '\{\}'|\(Table, T[123]\)|\b(?:Table|Place) \{\} \(tier")
# Texts for the terminal and for the check of a recipe FILE, which name ids and YAML paths on purpose.
ALLOWED_FILES = {"libs/utils/src/utils/recipe_branch.py", "libs/utils/src/utils/recipe_check.py"}


def _message_texts(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef))
                  and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    parts = {id(v) for n in ast.walk(tree) if isinstance(n, ast.JoinedStr) for v in n.values}
    printed = {id(a) for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "print" for a in n.args}
    for node in ast.walk(tree):
        if id(node) in docstrings or id(node) in parts or id(node) in printed:
            continue
        if isinstance(node, ast.JoinedStr):
            yield node.lineno, "".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            yield node.lineno, node.value


@pytest.mark.parametrize("folder", ["app", "libs"])
def test_no_message_text_names_a_place_the_old_way(folder):
    files = [p for p in (ROOT / folder).rglob("*.py") if "tests" not in p.parts and (folder == "app" or "src" in p.parts)]
    assert len(files) > 50, "the walk found the sources"
    found = [f"{p.relative_to(ROOT)}:{line}: {text[:100]}" for p in files if str(p.relative_to(ROOT)) not in ALLOWED_FILES
             for line, text in _message_texts(p) if OLD_FORMS.search(text)]
    assert not found, "\n".join(found)


def test_the_walk_can_fail():
    for text in ("Table {} (tier 1)", "The tier 2 '{}' cannot be applied", "the place x (Table, T1)", "named T3 '{}'"):
        assert OLD_FORMS.search(text), text
