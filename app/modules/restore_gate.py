"""The meeting point of a Restore and a half-written trial (D-1706, Eve 2026-12-23; no Shiny, no file).

A Restore replaces the audit steps on the screen. When a trial is written at some places and still pending at others, the places that are pending would be lost without a choice, so the Restore,
once its checks have passed and before anything is switched, asks the same question as Discard and a new Try ("N places have no step. Leave them out?"). The question and the trial are in `app/handlers/trial_handlers.py`; the Restore is in
`app/handlers/session_handlers.py`; neither imports the other. `home_theater.py` makes ONE `RestoreGate` and hands it to both: the trial handlers `register` their question, the session handlers
`ask` it before they restore.

# @deps
# provides: class:RestoreGate
# consumes: nothing (pure)
# consumed_by: app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/handlers/session_handlers.py, app/tests/test_restore_half_written_trial.py
# doc: .claude/knowledge/decision_ledger.md (D-1706), .claude/design/spaces/HOME.md
# @end_deps
"""

from __future__ import annotations

from typing import Callable, Optional


class RestoreGate:
    """Holds the question of the trial handlers; `ask` is what a Restore calls first."""

    def __init__(self) -> None:
        self._question: Optional[Callable[[Callable[[], None]], bool]] = None

    def register(self, question: Callable[[Callable[[], None]], bool]) -> None:
        """`question(then)` shows the question when a trial is half written and returns True (it runs `then` when the user agrees); it returns False, asking nothing, in every other state."""
        self._question = question

    def ask(self, then: Callable[[], None]) -> bool:
        """True when the question was shown: the caller does NOT restore now, `then` restores when the user agrees (and never when she keeps going). False: nothing to ask, restore now."""
        if self._question is None:
            return False
        return bool(self._question(then))
