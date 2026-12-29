"""The one switch for what the app reuses instead of computing again when an audit step is added (the kept plan of the recipe, the audited tables already built, what one drawing of the
cards keeps). Each reuse asks `computing_anew()`; inside `computing_everything_anew()` nothing is reused, so that the proof test (`app/tests/test_audit_reuse_proof.py`) can compare
"computed anew" with the normal way. Nothing in the app itself turns reuse off.

# @deps
# provides: function:computing_anew, function:computing_everything_anew
# consumed_by: app/tests/test_audit_reuse_proof.py
# @end_deps
"""
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Iterator

_ANEW: ContextVar[bool] = ContextVar("sparmvet_computing_anew", default=False)


def computing_anew() -> bool:
    return _ANEW.get()


@contextmanager
def computing_everything_anew() -> Iterator[None]:
    token = _ANEW.set(True)
    try:
        yield
    finally:
        _ANEW.reset(token)
