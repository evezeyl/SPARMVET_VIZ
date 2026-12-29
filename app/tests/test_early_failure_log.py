"""A failed or broken test is written to a file while the run goes on (`SPARMVET_TEST_FAILURE_LOG`, root `conftest.py`).

A copy of the real root `conftest.py` is run over a small sample file in a pytest process of its own.

# @deps
# consumes: conftest.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VARIABLE = "SPARMVET_TEST_FAILURE_LOG"

SAMPLE = '''
import os

import pytest


def test_passes():
    pass


def test_skips():
    pytest.skip("not here")


@pytest.mark.xfail(reason="known")
def test_known_fault():
    assert False


def test_fails():
    assert 1 == 2, "first line of Jane Doe\\nsecond line"


@pytest.fixture
def bad_setup():
    raise RuntimeError("setup broke")


def test_setup_error(bad_setup):
    pass


@pytest.fixture
def bad_teardown():
    yield
    raise RuntimeError("teardown broke")


def test_teardown_error(bad_teardown):
    pass


def test_the_variable_is_not_handed_on():
    assert os.environ.get("SPARMVET_TEST_FAILURE_LOG") is None
'''

WAITS = '''
import time
from pathlib import Path


def test_fails_first():
    raise ValueError("early")


def test_sees_it_in_the_file():
    log = Path(__file__).parent / "out" / "failures.log"
    for _ in range(200):
        if log.exists() and "test_fails_first" in log.read_text():
            return
        time.sleep(0.05)
    raise AssertionError("the failure was not written while the run went on")
'''


def run_sample(folder: Path, files: dict, *options: str, log: str | None = "out/failures.log") -> subprocess.CompletedProcess:
    shutil.copy(ROOT / "conftest.py", folder / "conftest.py")
    (folder / "pytest.ini").write_text("[pytest]\n")
    for name, text in files.items():
        (folder / name).write_text(text)
    env = {k: v for k, v in os.environ.items() if k != VARIABLE and not k.startswith("PYTEST_")}
    env["PYTHONPATH"] = str(ROOT / "libs" / "utils" / "src")
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"  # only xdist is needed, and the other installed plugins take seconds to load
    if log is not None:
        env[VARIABLE] = log
    return subprocess.run([sys.executable, "-m", "pytest", "-p", "xdist.plugin", "-p", "no:cacheprovider", "-q", *options, *files],
                          cwd=folder, env=env, capture_output=True, text=True, timeout=120)


def lines(folder: Path) -> list[list[str]]:
    return [line.split("\t") for line in (folder / "out" / "failures.log").read_text().splitlines()]


@pytest.mark.parametrize("options", [(), ("-n", "2")], ids=["one process", "xdist"])
def test_each_failure_and_error_is_written_once(tmp_path, options):
    done = run_sample(tmp_path, {"test_sample.py": SAMPLE}, *options)
    assert "1 failed" in done.stdout and "2 errors" in done.stdout, done.stdout + done.stderr
    found = lines(tmp_path)
    for line in found:
        datetime.fromisoformat(line[0])
    assert sorted(line[1:] for line in found) == [
        ["test_sample.py::test_fails", "call", "AssertionError: first line of Jane Doe"],
        ["test_sample.py::test_setup_error", "setup", "RuntimeError: setup broke"],
        ["test_sample.py::test_teardown_error", "teardown", "RuntimeError: teardown broke"],
    ]


@pytest.mark.parametrize("options", [(), ("-n", "1")], ids=["one process", "xdist"])
def test_the_line_is_there_while_the_run_goes_on(tmp_path, options):
    done = run_sample(tmp_path, {"test_waits.py": WAITS}, *options)
    assert "1 failed, 1 passed" in done.stdout, done.stdout + done.stderr


def test_a_worker_that_crashes_is_written(tmp_path):
    crash = "import os\n\n\ndef test_crashes():\n    os._exit(3)\n"
    run_sample(tmp_path, {"test_crash.py": crash}, "-n", "2")
    (line,) = lines(tmp_path)
    assert line[1:3] == ["test_crash.py::test_crashes", "???"]
    assert "crashed" in line[3]


@pytest.mark.parametrize("options", [(), ("-n", "2")], ids=["one process", "xdist"])
def test_a_file_that_cannot_be_collected_is_written_once(tmp_path, options):
    run_sample(tmp_path, {"test_broken.py": "import no_such_module_of_ola\n"}, *options)
    (line,) = lines(tmp_path)
    assert line[1:3] == ["test_broken.py", "collect"]
    assert "no_such_module_of_ola" in line[3]


def test_lines_are_added_to_an_existing_file(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "failures.log").write_text("earlier line\n")
    run_sample(tmp_path, {"test_sample.py": "def test_fails():\n    assert False\n"})
    found = lines(tmp_path)
    assert found[0] == ["earlier line"] and len(found) == 2


@pytest.mark.parametrize("log", [None, ""], ids=["not set", "empty"])
def test_without_the_variable_nothing_is_written(tmp_path, log):
    done = run_sample(tmp_path, {"test_sample.py": "def test_fails():\n    assert False\n"}, log=log)
    assert "1 failed" in done.stdout, done.stdout + done.stderr
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("test_file", ["libs/utils/tests/test_hashing_boundaries.py", "app/tests/test_early_failure_log.py"])
def test_the_runs_of_this_repository_load_it(tmp_path, test_file):
    log = tmp_path / "failures.log"
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    env[VARIABLE] = str(log)
    done = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--collect-only", "-q", test_file],
                          cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0, done.stdout + done.stderr
    assert log.read_text() == ""
