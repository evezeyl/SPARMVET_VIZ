"""The plan of the original recipe is composed once while the recipe and the content of every data file are the same, and again when either changes. A recipe that is not read
from a file (an audit copy) neither gets nor leaves a book, a data file changed while the plan is composed leaves none, and at most four books are kept.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_kept_plan_book.py -q
"""
import pytest

from app.shared import plan_composer
from app.shared.reuse import computing_everything_anew
from app.tests.test_audit_reuse_proof import Copy
from utils.table_keys import load_data_analysis_recipe, loaded_for_source_removal, loaded_from_resolved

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


def test_a_data_file_changed_while_the_plan_is_composed_leaves_no_book(composed, monkeypatch):
    copy, _, ask, calls = composed
    path = next(iter(copy.files.values()))
    before = path.read_bytes()
    counting = plan_composer.compose_plan_book

    def changing(*args, **kwargs):
        copy.change_value(next(iter(copy.files)))
        return counting(*args, **kwargs)

    monkeypatch.setattr(plan_composer, "compose_plan_book", changing)
    ask()
    monkeypatch.setattr(plan_composer, "compose_plan_book", counting)
    path.write_bytes(before)      # the old bytes again: the book composed from the other bytes must not be under their key
    ask()
    assert len(calls) == 2


@pytest.mark.parametrize("make_copy", [lambda original: loaded_from_resolved(original, original.raw), lambda original: loaded_for_source_removal(original, {})],
                         ids=["audit_copy", "source_removal"])
def test_a_recipe_that_is_not_read_from_a_file_neither_gets_nor_leaves_a_book(composed, make_copy):
    _, orch, ask, calls = composed
    original = load_data_analysis_recipe(orch.recipe_file(RECIPE))
    of_copy = plan_composer.kept_plan_book(orch, RECIPE, make_copy(original))
    of_original = ask()
    assert of_original is not of_copy and len(calls) == 2      # it left none under the key of the original
    assert plan_composer.kept_plan_book(orch, RECIPE, make_copy(original)) is not of_original      # and takes none of it
    assert len(calls) == 3
    assert ask() is of_original and len(calls) == 3


def test_at_most_four_books_are_kept_and_the_oldest_goes_first(composed):
    copy, orch, ask, calls = composed
    path = copy.recipes / f"{RECIPE}.yaml"
    text = path.read_text()

    def version(number: int):
        path.write_text(f"{text}\n# version {number}\n")
        return ask()

    for number in range(6):
        version(number)
    assert len(calls) == 6 and len(orch._kept_plan_books) == 4
    version(5)
    version(2)
    assert len(calls) == 6      # the four newest are kept
    version(1)
    assert len(calls) == 7
