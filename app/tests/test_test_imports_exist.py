"""Every import of `app.tests` in app/tests names a module or package that exists (headless guard).

Forms checked, in every .py file under app/tests, subfolders included:
1. `from app.tests.<dotted.module> import x`: the dotted module must be a file or package under app/tests;
2. `from app.tests import name`: `name` must be a module file or package under app/tests, or a name defined in
   app/tests/__init__.py (when that file exists);
3. `import app.tests.<dotted.module>`: same as 1.
If the dotted path of form 1 or 3 leaves a module file (`a.b` where `a.py` exists) the rest is an attribute and is not judged.

Why: a merge deleted a test module that another test still imported; the file then failed at collection and only the
full browser run noticed. This test finds it in the headless run.
"""
from __future__ import annotations

import ast
from pathlib import Path

TESTS = Path(__file__).resolve().parent


def _resolves(folder: Path, parts: list[str]) -> bool:
    """True when `parts` walks folders to a package or a module file (stops at the first module file)."""
    cur = folder
    for part in parts:
        if (cur / (part + ".py")).is_file():
            return True
        if (cur / part).is_dir():
            cur = cur / part
            continue
        return False
    return True


def _init_names(folder: Path) -> set[str]:
    init = folder / "__init__.py"
    if not init.is_file():
        return set()
    names: set[str] = set()
    for node in ast.parse(init.read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names.update(t.id for t in node.targets if isinstance(t, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).split(".")[0] for a in node.names)
    return names


def broken_imports(folder: Path) -> list[str]:
    bad = []
    init_names = _init_names(folder)
    for path in sorted(p for p in folder.rglob("*.py") if "__pycache__" not in p.parts):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        where = path.relative_to(folder)
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                parts = node.module.split(".")
                if parts[:2] != ["app", "tests"]:
                    continue
                if len(parts) == 2:
                    for alias in node.names:
                        if alias.name != "*" and alias.name not in init_names and not _resolves(folder, [alias.name]):
                            bad.append(f"{where}:{node.lineno} imports missing name app.tests.{alias.name}")
                elif not _resolves(folder, parts[2:]):
                    bad.append(f"{where}:{node.lineno} imports missing module {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    if parts[:2] == ["app", "tests"] and len(parts) > 2 and not _resolves(folder, parts[2:]):
                        bad.append(f"{where}:{node.lineno} imports missing module {alias.name}")
    return bad


def test_every_app_tests_import_names_an_existing_module():
    assert broken_imports(TESTS) == []


def test_the_guard_can_fail_on_from_module_import(tmp_path):
    (tmp_path / "test_a.py").write_text("from app.tests.test_gone import x\n")
    (tmp_path / "test_b.py").write_text("from app.tests.test_b import y\n")
    assert broken_imports(tmp_path) == ["test_a.py:1 imports missing module app.tests.test_gone"]


def test_the_guard_can_fail_on_from_package_import_name(tmp_path):
    (tmp_path / "helper.py").write_text("")
    (tmp_path / "test_a.py").write_text("from app.tests import helper, gone_name\n")
    assert broken_imports(tmp_path) == ["test_a.py:1 imports missing name app.tests.gone_name"]


def test_a_name_defined_in_the_package_init_passes(tmp_path):
    (tmp_path / "__init__.py").write_text("CONST = 1\n")
    (tmp_path / "test_a.py").write_text("from app.tests import CONST\n")
    assert broken_imports(tmp_path) == []


def test_the_guard_can_fail_on_plain_import(tmp_path):
    (tmp_path / "test_a.py").write_text("import app.tests.test_gone as g\nimport app.tests.test_a\n")
    assert broken_imports(tmp_path) == ["test_a.py:1 imports missing module app.tests.test_gone"]


def test_the_guard_walks_subfolders_and_resolves_dotted_modules(tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "mod.py").write_text("")
    (sub / "test_c.py").write_text("from app.tests.sub.mod import z\nfrom app.tests.sub.nomod import w\n")
    assert broken_imports(tmp_path) == ["sub/test_c.py:2 imports missing module app.tests.sub.nomod"]
