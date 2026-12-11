"""The scheduled recipe audit (`scripts/audit_recipe_check.py`, issue #81) fails when a recipe breaks the format.

The audit reuses the walk of `test_every_recipe_follows_the_spec.py`; these tests show that it can fail (a scratch copy of a
recipe with an engine key removed), that it passes on a good copy, that a planned fault of the retest is listed as expected and
not as a failure, that a declared refusal that stops happening is a failure, and that the Wednesday run of `run_audits.sh`
calls it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_recipe_check.py -q
"""
import importlib.util
import shutil
from pathlib import Path
from app.tests.listed_data import copy_recipes

ROOT = Path(__file__).resolve().parents[2]
RETEST = ROOT / "testing" / "recipes" / "retest"


def _audit():
    spec = importlib.util.spec_from_file_location("audit_recipe_check", ROOT / "scripts" / "audit_recipe_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _scratch_copy(tmp_path: Path) -> Path:
    work = tmp_path / "recipes"
    copy_recipes(ROOT / "testing" / "recipes", work)
    return work / "3_test_no_joins.yaml"


def test_the_audit_passes_on_a_good_recipe_and_fails_on_one_without_its_engine_key(tmp_path):
    audit = _audit()
    target = _scratch_copy(tmp_path)
    report = tmp_path / "good.md"
    assert audit.main(["--recipe", str(target), "--output", str(report)]) == 0
    assert "## Result: PASS" in report.read_text()
    text = target.read_text()
    assert "data_engine: python-polars\n" in text
    target.write_text(text.replace("data_engine: python-polars\n", "", 1))
    report = tmp_path / "bad.md"
    assert audit.main(["--recipe", str(target), "--output", str(report)]) == 1
    written = report.read_text()
    assert "## Result: FAIL" in written and "recipe_check [FAIL]" in written and "data_engine" in written


def test_a_planned_fault_of_the_retest_is_listed_as_expected_and_is_no_failure():
    audit = _audit()
    sections, failures = audit.run(RETEST / "retest_broken_header.yaml")
    rows = sections[0][1][0][1]
    assert failures == 0
    assert ("data_check", "EXPECTED") in [(check, status) for check, status, _ in rows]
    assert "EXPECTED REFUSAL" in audit.render(sections, failures)


def test_an_expected_refusal_that_the_check_no_longer_gives_makes_the_audit_fail():
    audit = _audit()
    status, text = audit._verdict([], "data_check", RETEST / "retest_broken_header.yaml")
    assert status == "FAIL" and "now accepts it" in text


def test_the_wednesday_run_calls_the_recipe_audit_and_the_old_assembler_audit_is_gone():
    runner = (ROOT / "scripts" / "run_audits.sh").read_text()
    assert "audit_recipe_check.py" in runner
    assert "audit_data_analysis_recipe_integrity" not in runner
    assert not (ROOT / "scripts" / "audit_data_analysis_recipe_integrity.py").exists()
