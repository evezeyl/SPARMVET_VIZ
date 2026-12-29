"""The plan of the original recipe is composed once while the recipe and the content of every data file are the same, and again when either changes.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_kept_plan_book.py -q
"""
import pytest

from app.shared import plan_composer
from app.shared.reuse import computing_everything_anew
from app.tests.test_audit_reuse_proof import Copy
from utils.table_keys import load_data_analysis_recipe

RECIPE = "cgmlst_hamming"


@pytest.fixture
def composed(tmp_path, monkeypatch):
    """(copy of the recipe, orchestrator, ask(): a plan book as HOME and the audit ask for it, the list that grows at each composition)."""
    calls: list = []
    real = plan_composer.compose_plan_book

    def counting(*args, **kwargs):
        calls.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(plan_composer, "compose_plan_book", counting)
    copy = Copy(tmp_path, RECIPE)
    orch = copy.orchestrator()

    def ask():
        return plan_composer.kept_plan_book(orch, RECIPE, load_data_analysis_recipe(orch.recipe_file(RECIPE)))

    return copy, orch, ask, calls


def test_composed_once_while_nothing_changes(composed):
    _, _, ask, calls = composed
    assert ask() is ask()
    assert len(calls) == 1


def test_a_changed_data_file_of_the_same_name_size_and_time_composes_again(composed):
    copy, _, ask, calls = composed
    ask()
    copy.change_value(next(iter(copy.files)))
    ask()
    assert len(calls) == 2


def test_a_changed_recipe_text_composes_again(composed):
    copy, _, ask, calls = composed
    ask()
    copy.edit_recipe()
    ask()
    assert len(calls) == 2


def test_a_machine_fault_is_not_kept(composed, monkeypatch):
    _, _, ask, calls = composed
    monkeypatch.setattr("utils.plan_book.PlanBook.failures", lambda self: [plan_composer.PlanFailure("the disk is full", cause=plan_composer.CAUSE_OTHER)])
    ask()
    ask()
    assert len(calls) == 2


def test_the_switch_of_the_proof_composes_every_time(composed):
    _, _, ask, calls = composed
    with computing_everything_anew():
        ask()
        ask()
    assert len(calls) == 2
