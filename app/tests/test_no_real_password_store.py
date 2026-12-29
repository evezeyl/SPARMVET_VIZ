"""No test process, and no process a test starts, can reach the password store of the account that runs the tests.

The root `conftest.py` sets `PYTHON_KEYRING_BACKEND` to the keyring library's own empty store before any test module is
imported; every process started by a test inherits it. Only the NAME of the store is asked here: nothing is read, written
or listed in any store.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_real_password_store.py -q
"""
import os
import subprocess
import sys

import pytest

from app.tests.subprocess_env import app_env

EMPTY_STORE = "keyring.backends.null.Keyring"
ASK = "import keyring; b = keyring.get_keyring(); print(type(b).__module__ + '.' + type(b).__qualname__)"


def test_the_test_process_has_the_empty_store():
    import keyring

    backend = type(keyring.get_keyring())
    assert f"{backend.__module__}.{backend.__qualname__}" == EMPTY_STORE


@pytest.mark.parametrize("environment", [lambda: None, app_env, lambda: dict(os.environ)], ids=["inherited", "app_env", "copy of os.environ"])
def test_a_process_a_test_starts_has_the_empty_store(environment):
    done = subprocess.run([sys.executable, "-c", ASK], env=environment(), capture_output=True, text=True, timeout=60)
    assert done.stdout.strip() == EMPTY_STORE, done.stderr[-500:]
