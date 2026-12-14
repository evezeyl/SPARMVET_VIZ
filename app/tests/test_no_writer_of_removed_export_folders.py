"""The export writes the session and the results only (ES-6, ADR-108, D-1292, D-1311): no code writes the folders of the old export layout, and the functions that wrote the audit recipe or baked
steps and seeds into a recipe are gone.

What the design expects (stated before the run, D-0561): no string of the code of the app (not a docstring, not a test) names `audit_recipe/`, `data_analysis_recipes_reproducibility/`
or `data_reproducibility/` as a path, except the two files that only READ or REFUSE the old layout (the import that refuses an old zip, the install walk that asserts the folders are absent);
no function of the code has one of the removed names.

Mutation index (seen failing): MUTATION N1 a `zf.writestr("x/audit_recipe/y.yaml", ...)` put back in `app/handlers/export_handlers.py` fails
`test_no_code_names_a_removed_export_folder`; MUTATION N2 a function `bake_plot_seeds` put back in `app/modules/plot_seeds.py` fails `test_the_removed_functions_are_gone`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_writer_of_removed_export_folders.py -q
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCANNED = ("app", "libs", "assets/scripts", "scripts")
REMOVED_FOLDERS = ("audit_recipe/", "data_analysis_recipes_reproducibility/", "data_reproducibility/")
REMOVED_FUNCTIONS = {"audit_recipe_of", "audit_recipe_id", "audit_recipe_sentence", "bake_place_steps", "bake_plot_seeds", "seeds_added_to_recipe", "seed_recipe_note", "import_bundle"}
READERS_ONLY = {
    "app/modules/session_import.py": "reads the old layout in order to refuse it with a plain line (D-1298)",
    "assets/scripts/sandbox_walk.py": "asserts that the removed folders are absent from an export",
}


def _source_files():
    for top in SCANNED:
        for path in sorted((ROOT / top).rglob("*.py")):
            rel = path.relative_to(ROOT).as_posix()
            if "/tests/" in rel or "/.venv/" in rel or "/node_modules/" in rel:
                continue
            yield rel, ast.parse(path.read_text(encoding="utf-8"))


def _docstrings(tree) -> set:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                found.add(id(first.value))
    return found


def test_no_code_names_a_removed_export_folder():
    hits = []
    for rel, tree in _source_files():
        if rel in READERS_ONLY:
            continue
        skip = _docstrings(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
                hits += [f"{rel}:{node.lineno} names {folder}" for folder in REMOVED_FOLDERS if folder in node.value]
    assert not hits, "the export writes no folder of the old layout (D-1292, D-1311): " + "; ".join(hits)


def test_the_removed_functions_are_gone():
    hits = []
    for rel, tree in _source_files():
        hits += [f"{rel}:{n.lineno} defines {n.name}" for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in REMOVED_FUNCTIONS]
    assert not hits, "; ".join(hits)


def test_the_two_reader_files_exist_so_the_allowance_cannot_go_stale():
    assert all((ROOT / rel).is_file() for rel in READERS_ONLY)
