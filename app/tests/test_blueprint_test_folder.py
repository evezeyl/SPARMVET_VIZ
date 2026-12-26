"""A test module that starts a BLUEPRINT test app names the folder of its sessions in `BLUEPRINT_FOLDER`; without it the app stops at its start (KeyError), which only a
browser run shows. Read from the source, so that a headless run sees it.

# @deps
# consumes: app/tests/conftest.py (`_blueprint_folder_env`), app/tests/blueprint_screen_app.py, app/tests/blueprint_edit_text_app.py
# @end_deps
"""
import ast
from pathlib import Path

TESTS = Path(__file__).parent
APPS = {"blueprint_screen_app.py", "blueprint_edit_text_app.py"}


def _starts_a_blueprint_app(tree: ast.Module) -> bool:
    """The module makes a fixture of one of the apps, or takes `screen_app` from another test module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "create_app_fixture":
            if any(isinstance(part, ast.Constant) and part.value in APPS for part in ast.walk(node)):
                return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("app.tests.") and any(a.name == "screen_app" for a in node.names):
            return True
    return False


def _names_bound(tree: ast.Module) -> set:
    bound = set()
    for node in tree.body:
        if isinstance(node, ast.Assign):
            bound |= {t.id for t in node.targets if isinstance(t, ast.Name)}
        if isinstance(node, ast.ImportFrom):
            bound |= {a.asname or a.name for a in node.names}
    return bound


def test_every_module_that_starts_a_blueprint_app_names_its_folder():
    trees = {path.name: ast.parse(path.read_text(encoding="utf-8")) for path in sorted(TESTS.glob("test_*.py"))}
    starting = {name: tree for name, tree in trees.items() if _starts_a_blueprint_app(tree)}
    assert "test_blueprint_screen_browser.py" in starting and len(starting) > 10      # the reading finds them
    assert [name for name, tree in starting.items() if "BLUEPRINT_FOLDER" not in _names_bound(tree)] == []
