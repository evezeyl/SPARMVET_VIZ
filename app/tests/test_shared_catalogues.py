"""The pieces of `app/shared` and `libs/utils` that slice BP-S7 moved out of HOME are built in ONE place (D-1137; design round 2, sections 1.5 and 1.6).

1. The catalogues of the checker are the registries of the libraries, nothing added and nothing left out: every action with its form schema, every
   plot component with its form, what it is to plotnine and its engine, the old action names.
2. No module of HOME (`app/modules`, `app/handlers`, `app/src`) defines one of the moved functions or classes again, and no module imports the
   old places (a copy back, or a shim, would give two places for one thing). Read with `ast`.

# @deps
# consumes: app/shared/catalogues.py, app/shared/engines.py, app/shared/failure_kind.py, app/shared/notices.py, libs/utils/src/utils/timestamps.py, libs/utils/src/utils/error_notice.py
# doc: .claude/knowledge/decision_ledger.md (D-1137)
# @end_deps
"""
import ast
from pathlib import Path

import transformer.actions  # noqa: F401  (registers the actions)
import viz_factory  # noqa: F401  (registers the plot components)
from transformer.actions.base import ACTION_ENGINES, ACTION_SCHEMAS
from utils.step_migration import removed_action_catalog
from viz_factory.registry import COMPONENT_ENGINES, COMPONENT_SCHEMAS, PLOT_COMPONENTS

from app.shared.catalogues import action_schemas, checker_catalogs, component_schemas, engine_tables

ROOT = Path(__file__).resolve().parents[2]

# the names that live in one place now, and that place
MOVED = {
    "checker_catalogs": "app/shared/catalogues.py", "engine_tables": "app/shared/catalogues.py",
    "action_schemas": "app/shared/catalogues.py", "component_schemas": "app/shared/catalogues.py",
    "data_entry": "app/shared/engines.py", "plot_entry": "app/shared/engines.py", "PlotEngines": "app/shared/engines.py",
    "failure_kind": "app/shared/failure_kind.py",
    "make_notifier": "app/shared/notices.py", "scope_change": "app/shared/notices.py", "result_id": "app/shared/notices.py",
    "issue_entry": "libs/utils/src/utils/error_notice.py", "what_failed": "libs/utils/src/utils/error_notice.py",
}
# Not listed: `now_iso`, which `audit_trial` and `session_register` keep as a public function that calls `utils.timestamps.now_iso` (a
# delegation that existed before the move, read by their callers), and the general words `notice` and `sort_key`.
OLD_MODULES = ("app.modules.engine_registry", "app.modules.build_failure", "app.modules.notification_utils", "app.modules.result_lines",
               "app.modules.timestamps", "app.modules.error_notice")


def test_the_catalogues_are_the_registries():
    catalogs = checker_catalogs()
    assert catalogs["actions"] == ACTION_SCHEMAS and action_schemas() == ACTION_SCHEMAS
    assert catalogs["components"] == set(PLOT_COMPONENTS) and component_schemas() == COMPONENT_SCHEMAS
    assert catalogs["component_schemas"] == {name: COMPONENT_SCHEMAS[name] for name in PLOT_COMPONENTS}
    assert catalogs["component_kinds"] == {name: COMPONENT_SCHEMAS[name]["plotnine"] for name in PLOT_COMPONENTS}
    assert catalogs["themes"] == {name for name in PLOT_COMPONENTS if name.startswith("theme_")}
    assert catalogs["old_action_names"] == removed_action_catalog()
    assert engine_tables() == {"action_engines": ACTION_ENGINES, "component_engines": COMPONENT_ENGINES}
    assert catalogs["action_engines"] == ACTION_ENGINES and catalogs["component_engines"] == COMPONENT_ENGINES


def test_a_catalogue_is_a_copy_so_a_reader_cannot_change_the_registry():
    action_schemas().clear()
    component_schemas().clear()
    assert ACTION_SCHEMAS and COMPONENT_SCHEMAS


def _definitions_and_imports(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    defined = {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.col_offset == 0}
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
    return defined, imported


def moved_problems(root: Path):
    """The HOME files that define a moved name again at their top level, or import an old place."""
    problems = []
    for folder in ("app/modules", "app/handlers", "app/src"):
        for path in sorted((root / folder).rglob("*.py")):
            relative = path.relative_to(root).as_posix()
            defined, imported = _definitions_and_imports(path)
            for name in sorted(defined & set(MOVED)):
                problems.append(f"{relative}: defines {name} again; it lives in {MOVED[name]}")
            for module in sorted(m for m in imported if any(m == o or m.startswith(o + ".") for o in OLD_MODULES)):
                problems.append(f"{relative}: imports {module}, which moved")
    return problems


def test_home_defines_no_moved_name_again_and_imports_no_old_place():
    assert moved_problems(ROOT) == []


def test_the_check_finds_a_copy_back_and_an_old_import(tmp_path):
    (tmp_path / "app/modules").mkdir(parents=True)
    (tmp_path / "app/handlers").mkdir(parents=True)
    (tmp_path / "app/modules/a.py").write_text("def checker_catalogs():\n    return {}\n", encoding="utf-8")
    (tmp_path / "app/handlers/b.py").write_text("from app.modules.notification_utils import make_notifier\n", encoding="utf-8")
    (tmp_path / "app/handlers/ok.py").write_text("def helper():\n    def make_notifier():\n        return ''\n", encoding="utf-8")
    problems = moved_problems(tmp_path)
    assert any("a.py: defines checker_catalogs" in p for p in problems)
    assert any("b.py: imports app.modules.notification_utils" in p for p in problems)
    assert not any("ok.py" in p for p in problems)
