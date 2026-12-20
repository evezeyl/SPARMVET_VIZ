"""HOME's gate is the same after its move to `app/shared/gate.py` (slice BP-S9; design round 2, row S9).

The verdict on a recipe and the check of its data moved out of `app/modules/data_analysis_recipe_validator.py`. What they say must not have moved: the record
`app/tests/golden/gate_baseline.json` was made BEFORE the move, by the old module, and holds the answer of every part of the gate on every shipped recipe, every Gallery
example as the app opens it, the retest recipes (two of them are faulty on purpose) and ten recipes with one fault each (`assets/scripts/gate_baseline.py` lists them).
The test makes the record again with the new modules and compares.

The comparison is shown to fail: each guard is broken once, on the recipes it judges, and the record then differs.

Also here: HOME's callers hand the rule of the stored names to the shared verdict (`name_check`); a caller that forgets it would judge the length of no name, and
nothing else would say so.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_gate_equality.py -q

# @deps
# consumes: assets/scripts/gate_baseline.py, app/tests/golden/gate_baseline.json, app/shared/gate.py, app/modules/home_data_check.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0773, D-1117), .claude/design/studies/blueprint_2026-12/round2/design.md (S9)
# @end_deps
"""
import ast
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "app" / "tests" / "golden" / "gate_baseline.json"

_spec = importlib.util.spec_from_file_location("gate_baseline", ROOT / "assets/scripts/gate_baseline.py")
baseline = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(baseline)


@pytest.fixture(scope="module")
def golden():
    return json.loads(GOLDEN.read_text(encoding="utf-8"))["recipes"]


def _differences(golden: dict, only: list[str]) -> list[str]:
    return baseline.differences({k: v for k, v in golden.items() if any(k.startswith(p) for p in only)}, baseline.build(ROOT, only)["recipes"])


def test_the_gate_says_what_it_said_before_the_move(golden):
    """Every recipe of the record: the checker's problems in three profiles, its advices, the engine load, the verdict with and without HOME's rules, the data check with and
    without the ids and in a session that holds its data only in itself, the sentences HOME tells, and the data check alone."""
    made = baseline.build(ROOT)["recipes"]
    assert baseline.differences(golden, made) == []
    assert len(golden) >= 50


def test_no_message_of_the_data_check_holds_the_absolute_root():
    """A machine path in a message tells others the folder names of the user's computer: the data check names a data file the short way, from the project folder (D-1596).
    Every recipe of the record, live: no sentence holds the absolute root of the project."""
    made = baseline.build(ROOT)["recipes"]
    text = json.dumps(made, ensure_ascii=False)
    # the record writes the root as <ROOT> and a temporary place as <TMP>, so the test looks for those marks
    assert "<ROOT>" not in text and str(ROOT) not in text and len(made) >= 50


def test_the_record_holds_what_it_must(golden):
    """A record that only holds clean recipes would prove little: the faulty ones are refused in it, for the reason each was made for."""
    refused = {k for k, v in golden.items() if v["validate_home"]}
    assert {"variant/v_id_differs", "variant/v_unknown_action", "variant/v_empty", "variant/v_not_yaml", "variant/v_unread_step",
            "variant/v_no_groups", "variant/v_missing_include"} <= refused
    assert any("[T05]" in p["problem"] for p in golden["variant/v_id_differs"]["validate_home"]), "the id that differs from the file name is refused"
    long_name = next(k for k in golden if k.startswith("variant/v_long_name"))
    assert any("too long for Windows" in p["problem"] for p in golden[long_name]["validate_home"]), "HOME's rule of the stored names is in the record"
    missing = golden["variant/v_data_missing_file"]["data_no_ids"]["status"]
    assert missing["missing"], "a data file that is not there is a missing file, not a refused one"
    assert golden["testing/recipes/retest/retest_broken_header.yaml"]["data_no_ids"]["status"]["wrong"], "a file that is there and does not fit is refused as a file"
    assert all(not v["validate_home"] for k, v in golden.items() if k.startswith("gallery/")), "every Gallery example passes HOME's gate"


# -- the comparison can fail: each guard broken once, on the recipes it judges ---------------------------------------------------

def test_a_gate_that_reads_fewer_steps_than_the_recipe_writes_is_caught(golden, monkeypatch):
    """The engine load counts the steps it read against the steps written; a reader that skips them is a fault of the app, never a pass."""
    from app.shared import gate
    monkeypatch.setattr(gate.DataWrangler, "tier_steps", staticmethod(lambda body, tier, audit=False: []))
    found = _differences(golden, ["testing/recipes/3_test_no_joins.yaml"])
    assert found and any("engine_load differs" in line for line in found)


def test_a_data_check_that_mistakes_a_missing_file_for_a_wrong_one_is_caught(golden, monkeypatch):
    from app.modules import home_data_check
    monkeypatch.setattr(home_data_check.HomeTableReader, "file_problem_kind", lambda self, recipe_id, table_id, schema: ("wrong_file", None))
    found = _differences(golden, ["variant/v_data_missing_file"])
    assert found and any("data_no_ids differs" in line for line in found)


def test_a_verdict_asked_without_the_rule_of_the_names_is_caught(golden, monkeypatch):
    monkeypatch.setattr(baseline, "name_problem", lambda raw, recipe_id: None)
    long_name = next(k for k in golden if k.startswith("variant/v_long_name"))
    found = _differences(golden, [long_name])
    assert found and any("validate_home differs" in line for line in found)


def test_a_checker_that_covers_less_than_home_requires_is_caught(golden, monkeypatch):
    from app.shared import gate
    monkeypatch.setattr(gate, "REQUIRED_COVERAGE", frozenset({"structure", "actions", "components", "engines", "columns", "nothing_the_checker_covers"}))
    found = _differences(golden, ["testing/recipes/3_test_no_joins.yaml"])
    assert found and any("checker_problems_run differs" in line for line in found)


# -- HOME's callers hand in the rule of the stored names ------------------------------------------------------------------------

GATE_CALLS = {"validate_data_analysis_recipe", "engine_load_problems"}


def calls_without_the_name_check(source: str) -> list[int]:
    """The lines of the calls of the shared verdict (`validate_data_analysis_recipe`, `engine_load_problems`) that do not pass `name_check`."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            callee = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", None)
            if callee in GATE_CALLS and not any(k.arg == "name_check" for k in node.keywords):
                found.append(node.lineno)
    return found


def test_every_caller_of_the_verdict_in_the_app_passes_the_rule_of_the_names():
    """HOME's gate, the bundle import, BLUEPRINT's Validate and the picture script judge the length of the stored names. The shared verdict does not, unless it is handed
    the rule: a new caller in `app/` or `assets/` that forgets it is found here. (The tests call the verdict without it, on purpose, when the names are not what they test.)"""
    offenders = []
    for top in ("app", "assets", "scripts"):
        for path in sorted((ROOT / top).rglob("*.py")):
            relative = path.relative_to(ROOT).as_posix()
            if "/tests/" in relative or relative == "app/shared/gate.py":
                continue
            offenders += [f"{relative}:{line}" for line in calls_without_the_name_check(path.read_text(encoding="utf-8"))]
    assert offenders == [], "a call of the shared verdict without the rule of the stored names: " + ", ".join(offenders)


def test_the_scan_for_a_forgotten_rule_can_fail():
    assert calls_without_the_name_check("validate_data_analysis_recipe(path, home_gate=True)\nengine_load_problems(path)") == [1, 2]
    assert calls_without_the_name_check("gate.validate_data_analysis_recipe(path, name_check=name_problem)") == []
    assert calls_without_the_name_check("engine_load_problems(path, name_check=None)") == []      # an explicit None is a decision, written at the call


def test_the_rule_of_the_names_is_a_required_keyword_of_the_verdict():
    """A caller that passes nothing is a TypeError, not a silent skip of the rule (D-1117, D-1120)."""
    import inspect
    from app.shared import gate
    for fn in (gate.validate_data_analysis_recipe, gate.engine_load_problems):
        parameter = inspect.signature(fn).parameters["name_check"]
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY and parameter.default is inspect.Parameter.empty, fn.__name__
