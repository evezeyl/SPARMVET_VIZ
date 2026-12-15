"""Every `from app.tests.<module> import ...` in app/tests names a test module that exists (headless guard).

Why: a merge deleted a test module that another test still imported; the file then failed at collection and only the
full browser run noticed. This test finds it in the headless run.
"""
from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def broken_imports(folder: Path) -> list[str]:
    bad = []
    for path in sorted(folder.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                parts = node.module.split(".")
                if parts[:2] == ["app", "tests"] and len(parts) >= 3:
                    target = folder / (parts[2] + ".py")
                    if not target.is_file() and not (folder / parts[2] / "__init__.py").is_file():
                        bad.append(f"{path.name}:{node.lineno} imports missing module {node.module}")
    return bad


def test_every_app_tests_import_names_an_existing_module():
    assert broken_imports(TESTS) == []


def test_the_guard_can_fail(tmp_path):
    (tmp_path / "test_a.py").write_text("from app.tests.test_gone import x\n")
    (tmp_path / "test_b.py").write_text("from app.tests.test_b import y\nimport os\n")
    found = broken_imports(tmp_path)
    assert found == ["test_a.py:1 imports missing module app.tests.test_gone"]
