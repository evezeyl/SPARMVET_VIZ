"""Fixtures for every test of the repository (`libs` and `app/tests`).

# @deps
# consumes: libs/utils/src/utils/size_limits.py
# consumed_by: libs/utils/tests/test_size_limits.py
# @end_deps
"""
import pytest

from utils import size_limits


@pytest.fixture(autouse=True)
def size_limits_put_back():
    """The size limits are one value for the whole process: what one test sets (also by running the app's `server()`) never reaches the next."""
    before = size_limits.current()
    yield
    size_limits.use(before)
