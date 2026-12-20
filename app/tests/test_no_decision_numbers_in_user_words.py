"""A user must not meet a decision number (D-1428, ADR-097) in a text the app shows or writes for them (walk W3).

Held here: the words a recipe carries (`why`, `comment`, `description`, labels: any string VALUE of a shipped recipe, template or Gallery example), and the fixed texts of the export (README and
report). Comments of a YAML file (`#`) and docstrings are for developers and are not read.
NOT held here (reported, not decided): the sentences of the recipe check and of the graph, which cite decisions for the recipe maker (`.claude/...walk_polish.md`).

Mutation index (seen failing): put "(D-1428, N5)" back into the `why` of the demo recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_decision_numbers_in_user_words.py -q
"""
import ast
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
NUMBER = re.compile(r"\bD-\d{3,4}\b|\bADR-\d+\b")


class _Loader(yaml.SafeLoader):
    pass


_Loader.add_multi_constructor("!", lambda loader, suffix, node: None)      # `!include` is read by the app's own loader; here only the words of each file are read


def _strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _strings(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def _yaml_files():
    for folder in ("testing/recipes", "assets/gallery_data", "assets/template_data_analysis_recipes", "config/data_analysis_recipes"):
        base = ROOT / folder
        if base.is_dir():
            yield from sorted(p for p in base.rglob("*.y*ml") if "outdated" not in p.parts)


def test_no_value_of_a_shipped_recipe_holds_a_decision_number():
    found = []
    for path in _yaml_files():
        for where, text in _strings(yaml.load(path.read_text(encoding="utf-8"), Loader=_Loader)):
            if NUMBER.search(text):
                found.append(f"{path.relative_to(ROOT)}{where}: {text[:100]}")
    assert found == [], "a decision number in the words of a recipe:\n" + "\n".join(found)


def test_the_scan_sees_files_and_can_fail(tmp_path):
    """The scan reads a good number of files, and a string with a number is found (so an empty result means something)."""
    assert len(list(_yaml_files())) > 30
    sample = yaml.load("a:\n  why: 'repeated (D-1428, N5)'\n", Loader=_Loader)
    assert [t for _, t in _strings(sample) if NUMBER.search(t)] == ["repeated (D-1428, N5)"]


def test_the_fixed_texts_of_the_export_hold_no_decision_number():
    source = (ROOT / "app" / "handlers" / "export_handlers.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                  and isinstance(n.body[0], ast.Expr) and isinstance(getattr(n.body[0], "value", None), ast.Constant)}
    hits = [f"line {n.lineno}: {n.value[:80]!r}" for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings and NUMBER.search(n.value)]
    assert hits == [], "a decision number in a text the export writes:\n" + "\n".join(hits)
