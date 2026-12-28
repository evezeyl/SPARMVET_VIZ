"""The sentence of an audit step that cannot be applied gives the way out of the refusal once, also when the message holds it already.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_tip_once.py -q
"""
from types import SimpleNamespace

import pytest

from app.modules import audit_run
from utils.errors import TransformationError

WAY_OUT = "Round first"
STEPS = [SimpleNamespace(step_id=name, place="T1:A", step={}) for name in ("audit_1", "audit_2")]


def refusal(message: str) -> TransformationError:
    return TransformationError(message, tip=WAY_OUT)


def stub(error):
    """The part of the audit run that the two sentences are made from: the steps are given, none fails without the audit, nothing is said about a removed column."""
    return SimpleNamespace(audit_raw={}, shown=lambda place: place, fails_without_audit=lambda attempt: False, removed_note=lambda *a, **k: "",
                           first_failing_with_error=lambda candidates, attempt: (candidates[0], error))


@pytest.mark.parametrize("message", [f"refused. {WAY_OUT}", "refused."], ids=["held-already", "not-held"])
def test_the_first_step_that_cannot_be_applied(monkeypatch, message):
    monkeypatch.setattr(audit_run, "all_audit_steps", lambda raw: STEPS)
    monkeypatch.setattr(audit_run, "failure_kind", lambda error: "recipe")
    error = refusal(message)
    with pytest.raises(audit_run.AuditRunError) as said:
        audit_run._Run.refuse(stub(error), error, ["T1:A"], None)
    assert str(said.value).count(WAY_OUT) == 1, said.value


@pytest.mark.parametrize("message", [f"refused. {WAY_OUT}", "refused."], ids=["held-already", "not-held"])
def test_the_steps_found_after_the_first(monkeypatch, message):
    monkeypatch.setattr(audit_run, "all_audit_steps", lambda raw: STEPS)
    error = refusal(message)
    found = audit_run._Run.later_failures(stub(error), "audit_1", ["T1:A"], None)
    assert [str(f).count(WAY_OUT) for f in found] == [1], found
