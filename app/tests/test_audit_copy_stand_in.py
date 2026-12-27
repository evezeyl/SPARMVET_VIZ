"""The stand-in list of actions of `libs/utils/tests/test_audit_copy.py` says about the row filter what the real registration says.

`utils` may not import `transformer`, so the tests of the audit copy carry their own list of actions; a stand-in that is stricter or looser than the app tests something the app does not do.

# @deps
# provides: —
# consumes: libs/utils/tests/test_audit_copy.py, libs/transformer/src/transformer/actions/modified.py, app/shared/catalogues.py
# consumed_by: —
# doc: .claude/design/recipe_format_spec.md
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_copy_stand_in.py -q
"""
import importlib.util
from pathlib import Path

from app.shared.catalogues import checker_catalogs

STAND_IN = Path(__file__).resolve().parents[2] / "libs/utils/tests/test_audit_copy.py"
CHECKED = ("widget", "options", "required", "multi", "any_scalar")     # what the checker judges a value by


def stand_in_actions() -> dict:
    spec = importlib.util.spec_from_file_location("audit_copy_stand_in", STAND_IN)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ACTIONS


def judged(schema: dict) -> tuple:
    return {name: {key: d[key] for key in CHECKED if key in d} for name, d in schema["params"].items()}, schema.get("rules", [])


def test_the_stand_in_row_filter_equals_the_registered_one():
    assert judged(stand_in_actions()["modif_filter"]) == judged(checker_catalogs()["actions"]["modif_filter"])
