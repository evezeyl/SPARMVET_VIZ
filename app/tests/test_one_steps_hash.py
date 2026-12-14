"""ES-0b ONE-STEPS-HASH (D-1330): one definition of the hash of a session's audit steps, used by save, export and restore.

The hash covers `audit_pipeline` and `t3_plot_overrides` (the Reshuffle seed pins) as the session file stores them.
"""
from __future__ import annotations

import ast
import datetime
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.handlers.export_handlers import build_export_provenance
from app.modules.session_manager import make_audit_step
from app.tests.register_seed import a_step, seed_session
from utils.table_keys import audit_steps_hash

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def sm(tmp_path):
    from app.modules.session_manager import SessionManager
    return SessionManager(tmp_path / "loc")


def _export_hash(steps, overrides) -> str:
    return build_export_provenance(
        now=datetime.datetime(2026, 12, 13, 12, 0, 0), data_analysis_recipe_id="tiny", safe_name="eve", app_features="qa",
        preset="web", dpi=300, screen_view="x", all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha="m" * 64,
        data_sha="d" * 64, bootloader=SimpleNamespace(available_data_analysis_recipes={}), stage_keys=None,
        audit_pipeline=steps, t3_plot_overrides=overrides,
    )["audit_steps_sha256"]


OVERRIDES = {"subtab_p1": {"random_state": 7}}


def test_save_export_and_restore_compute_the_same_value(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    sm.write_t3_ghost(sid, [a_step()], OVERRIDES)
    ghost = sm.list_t3_ghosts(sid)[0]
    stored_steps, stored_overrides = ghost["audit_pipeline"], ghost["t3_plot_overrides"]
    restore_value = audit_steps_hash(stored_steps, stored_overrides)      # what Restore recomputes from the file
    assert ghost["audit_steps_sha256"] == restore_value
    assert _export_hash(stored_steps, stored_overrides) == restore_value


def test_a_changed_seed_pin_changes_the_hash(sm, tmp_path):
    sid = seed_session(sm, tmp_path / "d")
    sm.write_t3_ghost(sid, [a_step()], {"subtab_p1": {"random_state": 1}})
    sm.write_t3_ghost(sid, [a_step()], {"subtab_p1": {"random_state": 2}})
    g = sm.list_t3_ghosts(sid)
    assert g[0]["audit_steps_sha256"] != g[1]["audit_steps_sha256"]
    assert _export_hash([], {"subtab_p1": {"random_state": 1}}) != _export_hash([], {"subtab_p1": {"random_state": 2}})
    assert audit_steps_hash([], {}) != audit_steps_hash([], {"subtab_p1": {"random_state": 1}})


def test_an_audit_step_change_changes_the_hash():
    a = make_audit_step("filter_row", {"column": "c", "op": "eq", "value": 1}, reason="r", place="T3:p")
    b = make_audit_step("exclusion_row", {"column": "c", "op": "eq", "value": 1}, reason="r", place="T3:p")
    assert audit_steps_hash([a], {}) != audit_steps_hash([b], {})


def test_a_session_saved_with_the_old_code_has_no_mismatch():
    """The value the save wrote before D-1330, computed here by hand (sorted keys, compact separators), must equal the one function."""
    steps = [{"node_type": "filter_row", "params": {"column": "year"}, "place": "T3:p1", "active": True}]
    old = hashlib.sha256(json.dumps({"audit_pipeline": steps, "t3_plot_overrides": OVERRIDES}, sort_keys=True, default=str,
                                    separators=(",", ":")).encode("utf-8")).hexdigest()
    assert audit_steps_hash(steps, OVERRIDES) == old
    assert audit_steps_hash(None, None) == audit_steps_hash([], {})


SKIP_DIR_NAMES = {"tests", "build", "dist", "__pycache__"}


def _is_skipped_dir(name: str) -> bool:
    return name in SKIP_DIR_NAMES or name.endswith(".egg-info") or name.startswith(".")


def _py_files():
    """The project's own source files: git-ignored build copies (`build/`, `dist/`, `*.egg-info`) and hidden folders are not judged."""
    for top in ("app", "libs", "assets", "scripts"):
        for p in (ROOT / top).rglob("*.py"):
            if any(_is_skipped_dir(part) for part in p.relative_to(ROOT).parts[:-1]):
                continue
            yield p


def test_no_second_definition_of_the_steps_hash_exists():
    """Only `utils.table_keys.audit_steps_hash` builds the hash of `audit_pipeline` + overrides: no other canonical_hash of a dict with the key
    `audit_pipeline`, and no other function named like the old ones."""
    offenders = []
    for p in _py_files():
        text = p.read_text(encoding="utf-8")
        if not any(word in text for word in ("audit_pipeline", "audit_steps_sha256", "audit_steps_hash")):
            continue
        if p.relative_to(ROOT).as_posix() == "libs/utils/src/utils/table_keys.py":
            continue      # the one definition
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name in {"audit_steps_hash", "audit_steps_sha256", "steps_hash"}:
                offenders.append(f"{p}:{node.lineno} def {node.name}")
            if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "canonical_hash":
                for arg in node.args:
                    if isinstance(arg, ast.Dict) and any(isinstance(k, ast.Constant) and k.value in {"audit_pipeline", "plot_seeds", "t3_plot_overrides"} for k in arg.keys):
                        offenders.append(f"{p}:{node.lineno} canonical_hash of the audit content")
    assert offenders == []


def test_save_export_and_restore_call_the_one_function():
    """Save, the export record and the session part compute the hash with `audit_steps_hash`; Restore and the ONE import reader (`session_import.import_zip`, ES-3) compare it through
    `steps_hash_refusal` (D-1296), which lives in session_manager and calls `audit_steps_hash`; the import reader computes it for its fingerprint and the duplicate rule through `steps_hash_of_save` (session_manager, D-1325), which is the only caller of `audit_steps_hash` there: import -> `steps_hash_of_save` -> `audit_steps_hash`."""
    def _tree(rel):
        return ast.parse((ROOT / rel).read_text(encoding="utf-8"))

    def _calls(rel, called, in_function=None):
        tree = _tree(rel)
        if in_function:
            tree = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == in_function)
        return any(isinstance(n, ast.Call) and getattr(n.func, "id", "") in called for n in ast.walk(tree))
    names = {
        "app/modules/session_manager.py": _calls("app/modules/session_manager.py", {"audit_steps_hash"}),
        "app/handlers/export_handlers.py": _calls("app/handlers/export_handlers.py", {"audit_steps_hash"}),
        "app/modules/session_part.py": _calls("app/modules/session_part.py", {"audit_steps_hash"}),
        "app/modules/session_import.py (fingerprint, through steps_hash_of_save)": _calls("app/modules/session_import.py", {"steps_hash_of_save"}),
        "app/modules/session_import.py (no second copy: it does not call audit_steps_hash itself)": not _calls("app/modules/session_import.py", {"audit_steps_hash"}),
        "app/modules/session_manager.py (steps_hash_of_save)": _calls("app/modules/session_manager.py", {"audit_steps_hash"}, "steps_hash_of_save"),
        "app/modules/session_import.py (import_zip compares)": _calls("app/modules/session_import.py", {"steps_hash_refusal"}, "import_zip"),
        "app/handlers/session_handlers.py (Restore)": _calls("app/handlers/session_handlers.py", {"steps_hash_refusal"}),
    }
    assert all(names.values()), names
    refusal = next(n for n in ast.walk(_tree("app/modules/session_manager.py")) if isinstance(n, ast.FunctionDef) and n.name == "steps_hash_refusal")
    assert any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "audit_steps_hash" for n in ast.walk(refusal))
    delegate = next(n for n in ast.walk(_tree("app/modules/session_manager.py")) if isinstance(n, ast.FunctionDef) and n.name == "import_session_zip")
    assert any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "import_zip" for n in ast.walk(delegate))
