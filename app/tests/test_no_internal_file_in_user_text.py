"""No text the app raises or shows names a file of the project's working folder (`.claude/`): a user does not have these files.

The text of a fix says in plain words what is wrong and how to correct it. Docstrings and comments may name them.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_internal_file_in_user_text.py -q
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = sorted({p.name for folder in ("rules", "knowledge", "design", "workflows", "agents", "plans", "tasks")
                for p in (ROOT / ".claude" / folder).rglob("*.md")} - {"README.md", "example_meta.md"})
NAMED = re.compile(r"\.claude\b|" + "|".join(rf"\b{re.escape(name)}\b" for name in PAGES))


def docstrings(tree: ast.AST) -> set:
    holders = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
    return {id(statement.value) for node in ast.walk(tree) if isinstance(node, holders) for statement in node.body
            if isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)}


def named_in(source: str) -> list:
    """(line, text) of every string of `source` that is not a docstring and names a page of the working folder."""
    tree = ast.parse(source)
    skip = docstrings(tree)
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip and NAMED.search(node.value)]


def test_the_search_finds_what_it_must_and_leaves_docstrings_and_comments():
    source = '"""See rules_viz_factory.md."""\n# rules_viz_factory.md\nraise ValueError(f"wrong {x}. See rules_viz_factory.md")\nr = ".claude/x"\n'
    assert sorted(line for line, _text in named_in(source)) == [3, 4]
    assert "rules_data_engine.md" in PAGES


def test_no_text_of_the_app_or_the_libraries_names_such_a_file():
    files = [p for base in ("app", "libs") for p in sorted((ROOT / base).rglob("*.py")) if not {"tests", "build"} & set(p.relative_to(ROOT).parts)]
    assert len(files) > 100
    found = [f"{p.relative_to(ROOT)}:{line}: {text[:80]!r}" for p in files for line, text in named_in(p.read_text(encoding="utf-8"))]
    assert not found, "\n".join(found)
