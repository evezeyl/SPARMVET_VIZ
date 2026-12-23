"""BLUEPRINT screen: after a rename or a delete of a named place the new selection is chosen by `pick`, the one path of every other choice of a node, so that no form of the old
selection (a step being edited, an add form, a waiting "Shared file" question, the rename or delete form) stays open (PLACE-RENAME-REVIEW-FIXES).

Headless: the screen is a closure of Shiny reactive values, so the test reads the code of the two handlers (an AST walk) and runs `pick`'s own clearing list: it fails when a handler
sets `selected` by itself.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_place_rename_selection_path.py -q

# @deps
# consumes: app/blueprint/screen.py
# @end_deps
"""
import ast
from pathlib import Path

SCREEN = Path(__file__).resolve().parents[1] / "blueprint" / "screen.py"


def _function(tree: ast.AST, name: str) -> ast.FunctionDef:
    found = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == name]
    assert len(found) == 1, name
    return found[0]


def _calls(node: ast.AST) -> list:
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name):
            out.append(f"{n.func.value.id}.{n.func.attr}")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            out.append(n.func.id)
    return out


def test_pick_clears_every_form_of_the_old_selection():
    calls = _calls(_function(ast.parse(SCREEN.read_text(encoding="utf-8")), "pick"))
    for needed in ("selected.set", "adding.set", "editing.set", "place_op.set", "pending.set"):
        assert needed in calls


def test_a_rename_and_a_delete_choose_the_new_selection_through_pick_and_never_set_it_themselves():
    tree = ast.parse(SCREEN.read_text(encoding="utf-8"))
    for name in ("_place_rename_do", "_delete"):
        calls = _calls(_function(tree, name))
        assert "pick" in calls, name
        assert "selected.set" not in calls, name
