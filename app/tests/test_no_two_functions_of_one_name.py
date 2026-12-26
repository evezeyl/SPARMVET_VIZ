"""Two functions of one name in one module or class: the second silently replaces the first (item 690 review; it broke the refusals of 51 tests).

Read from the source of `libs` and `app` (ast). Only definitions that stand directly in a module or a class are compared, so a definition under
`if`, `try` or `else` is not; a property's setter and `typing.overload` are not a second function.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_two_functions_of_one_name.py -q
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def twice(tree: ast.AST) -> list:
    found = []
    for node in [tree, *(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))]:
        seen = set()
        for child in node.body:
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            marks = {ast.unparse(mark).split("(")[0].split(".")[-1] for mark in child.decorator_list}
            if marks & {"overload", "setter", "deleter", "getter", "register"}:
                continue
            if child.name in seen and child.name != "_":
                found.append((child.name, child.lineno))
            seen.add(child.name)
    return found


def test_the_reader_sees_a_second_function_and_not_a_setter():
    assert twice(ast.parse("def f(a): pass\ndef f(b): pass")) == [("f", 2)]
    assert twice(ast.parse("class C:\n  @property\n  def x(self): pass\n  @x.setter\n  def x(self, v): pass\nif 1:\n  def g(): pass\nelse:\n  def g(): pass")) == []


def test_no_module_of_libs_or_app_defines_one_name_twice():
    files = [path for folder in ("libs", "app") for path in (ROOT / folder).rglob("*.py") if ".venv" not in path.parts and "node_modules" not in path.parts]
    assert len(files) > 100
    found = {str(path.relative_to(ROOT)): twice(ast.parse(path.read_text(encoding="utf-8"))) for path in files}
    assert {path: names for path, names in found.items() if names} == {}
