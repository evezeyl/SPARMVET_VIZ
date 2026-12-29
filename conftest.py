"""Fixtures for every test of the repository (`libs` and `app/tests`).

# @deps
# consumes: libs/utils/src/utils/size_limits.py
# consumed_by: libs/utils/tests/test_size_limits.py
# @end_deps
"""
import os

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
