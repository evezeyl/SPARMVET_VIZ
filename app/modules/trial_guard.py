"""The guard that keeps a tried audit step out of a saved session, an export and the audit log (trial slice T0; ledger D-0327, D-0005, D-1581).

A tried step carries the placeholder reason `TRIAL_REASON` inside the trial's own copy only (`audit_trial.py`), and a step counted without being tried carries `COPY_REASON` inside the
throwaway copy only (`steps_effect.py`); the engine never lets either out. This module is the second line: the writer of a
saved session, the export and the writer of an audit-log record call `refuse_trial_steps` / `trial_steps_refusal`, so that if a later bug hands on a step of such a copy, the app stops with one plain
line instead of saving or exporting it. The two words live here (one place, no heavy import) and `audit_trial.py` and `steps_effect.py` read them from here: the export, session and log modules must not import
`audit_trial` or `audit_try` (`app/tests/test_trial_never_leaves.py`).

Pure of Shiny. PROVISIONAL words: the refusal sentence and its remedy (one sentence, true for a tried step and for a reason a user typed that equals a placeholder).

# @deps
# provides: constant:TRIAL_REASON, constant:COPY_REASON, function:is_trial_reason, function:trial_steps_refusal, function:refuse_trial_steps, exception:TrialStepRefused
# consumes: libs/utils/src/utils/error_notice.py (notice)
# consumed_by: app/modules/audit_trial.py, app/modules/steps_effect.py, app/modules/session_manager.py, app/modules/audit_log.py, app/handlers/export_handlers.py, app/tests/test_trial_never_leaves.py
# doc: .claude/design/studies/home_trial_exploration_2026-12/DESIGN.md (4.1), .claude/knowledge/decision_ledger.md (D-0327, D-0005, D-1581)
# @end_deps
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping

from utils.error_notice import notice

# The reason a tried step carries inside the trial copy only (`add_step` refuses an empty one). Never written to a session or an export. PROVISIONAL words.
TRIAL_REASON = "Trial: this step is being tried. It is not applied, not saved and not exported."
# The word that stands in for a reason in the throwaway copy of a count (`StepsEffect`); as much a placeholder as the one above. PROVISIONAL words.
COPY_REASON = "counted, never stored"
_PLACEHOLDERS = (TRIAL_REASON, COPY_REASON)


class TrialStepRefused(ValueError):
    """A tried step reached a place that writes a saved session, an export or the audit log."""


def _plain(text: Any) -> str:
    return " ".join(str(text or "").split()).casefold()


def is_trial_reason(reason: Any) -> bool:
    """True when `reason` IS one of the two placeholders (spaces and letter case do not matter). A reason that only contains the word "trial" is an ordinary reason."""
    return _plain(reason) in {_plain(word) for word in _PLACEHOLDERS}


def trial_steps_refusal(steps: Iterable[Mapping[str, Any]] | None) -> str:
    """"" when no step carries a placeholder reason, else the plain line that says the write was refused."""
    tried = [str(s.get("id") or "?") for s in (steps or []) if isinstance(s, Mapping) and is_trial_reason(s.get("reason"))]
    if not tried:
        return ""
    return notice(
        f"Nothing was written: {len(tried)} audit step(s) ({', '.join(tried)}) have as reason words the app keeps for its own trial and counting copies, so they are never saved, exported or logged",
        "Type another reason, or discard the trial")                                                     # PROVISIONAL words


def refuse_trial_steps(steps: Iterable[Mapping[str, Any]] | None) -> None:
    """Raise `TrialStepRefused` (with the plain line) when a step of `steps` carries a placeholder reason."""
    text = trial_steps_refusal(steps)
    if text:
        raise TrialStepRefused(text)
