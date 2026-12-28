"""No text the app raises or shows names a file that a release does not hold (the working folder `.claude/`, the scripts, the documentation sources, the
README of a library, the testing folder): a user does not have these files.

The text of a fix says in plain words what is wrong and how to correct it. Docstrings and comments may name them.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_internal_file_in_user_text.py -q
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES = sorted({p.name for folder in ("rules", "knowledge", "design", "workflows", "agents", "plans", "tasks")
                for p in (ROOT / ".claude" / folder).rglob("*.md")} - {"README.md", "example_meta.md"})
NAMED = re.compile(r"\.claude\b|\brules_(?!version\b)[a-z_]+|\bassets/scripts/|\bscripts/\w+\.py|\bdocs/[\w/]+\.(?:qmd|md|yaml)|\blibs/[\w/]+\.md|\btesting/deployments/|"
                   + "|".join(rf"\b{re.escape(name)}\b" for name in PAGES))
# Strings that are no text for a user: a list of source files that only a test reads, and the header of files that developer scripts write.
NOT_SHOWN = {"libs/utils/src/utils/engine_boundary.py", "libs/blueprint_arch/src/blueprint_arch/recipe_agent.py", "libs/utils/src/utils/from_migration.py"}
# The place the app itself looks for a settings file in a checkout: said as a place it searched, not as a file to read.
SEARCHED = {("app/src/bootloader.py", "testing/deployments/local.yaml"), ("app/src/bootloader.py", "testing/deployments/local.yaml (dev fallback)")}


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
    for text in ("run assets/scripts/x.py", "see libs/viz_factory/README.md", "docs/deployment/deployment_guide.qmd", "(rules_gallery_standards section 4)",
                 "copy testing/deployments/local.yaml.example"):
        assert named_in(f"x = {text!r}\n"), text


def test_no_text_of_the_app_or_the_libraries_names_such_a_file():
    files = [p for base in ("app", "libs") for p in sorted((ROOT / base).rglob("*.py")) if not {"tests", "build"} & set(p.relative_to(ROOT).parts)]
    assert len(files) > 100
    found = [f"{name}:{line}: {text[:80]!r}" for p in files for name in [str(p.relative_to(ROOT))] if name not in NOT_SHOWN
             for line, text in named_in(p.read_text(encoding="utf-8")) if (name, text) not in SEARCHED]
    assert not found, "\n".join(found)
