"""Fixtures and the failure log for every test of the repository (`libs` and `app/tests`).

# @deps
# consumes: libs/utils/src/utils/size_limits.py
# consumed_by: libs/utils/tests/test_size_limits.py, app/tests/test_early_failure_log.py
# doc: .claude/rules/rules_verification_testing.md#8
# @end_deps
"""
import os
from datetime import datetime
from pathlib import Path

import pytest

from utils import size_limits

# No test reaches the password store of the account that runs it: this process and every process a test starts (they
# inherit the variable) use the keyring library's own empty store. Assigned, not defaulted, so that a setting of the
# account cannot win; set before any test module can import `keyring`. Test: app/tests/test_no_real_password_store.py.
os.environ["PYTHON_KEYRING_BACKEND"] = "keyring.backends.null.Keyring"


@pytest.fixture(autouse=True)
def size_limits_put_back():
    """The size limits are one value for the whole process: what one test sets (also by running the app's `server()`) never reaches the next."""
    before = size_limits.current()
    yield
    size_limits.use(before)


FAILURE_LOG_ENV = "SPARMVET_TEST_FAILURE_LOG"


class FailureLog:
    """Writes each failed or broken test to a file at once, so that a long run tells its name before it ends."""

    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.open("a").close()

    def _write(self, report, when: str) -> None:
        if not report.failed:
            return
        crash = getattr(report.longrepr, "reprcrash", None)
        text = crash.message if crash else str(report.longrepr)
        first = next((line.strip() for line in text.splitlines() if line.strip()), "")
        # A collection error has no `reprcrash`; its first line is only "file:line: in <module>", the error is the "E " line.
        if when == "collect":
            first = next((line[1:].strip() for line in text.splitlines() if line.startswith("E ")), first)
        with self.path.open("a", encoding="utf-8") as out:
            out.write(f"{datetime.now().isoformat(timespec='seconds')}\t{report.nodeid}\t{when}\t{first}\n")

    def pytest_runtest_logreport(self, report):
        self._write(report, report.when)

    def pytest_collectreport(self, report):
        self._write(report, "collect")


def pytest_configure(config):
    # Only the controller writes: xdist hands it every report of its workers, and makes one for a worker that crashed.
    if hasattr(config, "workerinput"):
        return
    # Taken out of the environment, so that a pytest run that a test starts does not write its own failures here.
    path = os.environ.pop(FAILURE_LOG_ENV, "")
    if path:
        config.pluginmanager.register(FailureLog(Path(path).resolve()), "sparmvet-failure-log")
