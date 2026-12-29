"""What the app reuses instead of computing again, and the switch that turns every reuse off.

A result is kept under a key that stands for the CONTENT it was made from (never a file name alone, never a date), in memory, on the object of one browser session
(its `DataOrchestrator`), with a bound (`kept_result`). Kept today: the plan of the original recipe (`app.shared.plan_composer.kept_plan_book`), and the structure and
data checks of a recipe (`app.src.bootloader.Bootloader`: `copy_gate`, `data_status`; keys in `app.modules.check_key`).

A reuse asks `computing_anew()`; inside `computing_everything_anew()` nothing is reused, so that a proof test can compare "computed anew" with the normal way. Nothing in the
app itself turns reuse off.

# @deps
# provides: function:computing_anew, function:computing_everything_anew, function:kept_result
# consumed_by: app/shared/plan_composer.py, app/src/bootloader.py, app/tests/test_audit_reuse_proof.py, app/tests/test_kept_plan_book.py, app/tests/test_kept_recipe_checks.py
# @end_deps
"""
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Hashable, Iterator, Optional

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


def kept_result(owner: Any, store: str, bound: int, key_of: Callable[[], Optional[Hashable]], make: Callable[[], Any],
                worth_keeping: Callable[[Any], bool]) -> Any:
    """`make()`, kept on `owner` (in `owner.__dict__[store]`, at most `bound` results, the oldest dropped first) under `key_of()`.

    `key_of` reads the content the result is made from, now; None means that it cannot be told, and then nothing is kept. It is asked again after `make`: a result is kept
    only when the content is still the same (a change that is undone while the result is made stays unseen) and `worth_keeping(result)` says so."""
    key = None if computing_anew() else key_of()
    if key is None:
        return make()
    held = owner.__dict__.setdefault(store, {})
    if key in held:
        return held[key]
    result = make()
    if not worth_keeping(result) or key_of() != key:
        return result
    while len(held) >= bound:
        del held[next(iter(held))]
    held[key] = result
    return result
