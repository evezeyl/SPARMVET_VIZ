"""The one sentence for a fault of the recipe (`utils.recipe_fault`), and the drop refusal that uses it when the cause is that a place cannot be built (FROM-EXPORT-FIX, P5).

MUTATION F1: `_recipe_fault_sentence` returns None: the drop is told as "a join the app does not follow / could not work out the columns", not as the recipe's fault.
"""
from utils.key_drop import FaultSentence, key_drop_unfollowed_sentence
from utils.lineage_records import DropFacts, JOIN_NOT_YET_FOLLOWED, PLAN_FAILED, Reason
from utils.recipe_fault import recipe_fault_words


def test_the_sentence_names_the_place_the_cause_and_that_removing_a_step_does_not_help():
    text = recipe_fault_words("T2:u2", ["audit_1"], "column not_a_column not found")
    assert text == ("The recipe is at fault, not an audit step: the place T2:u2 cannot be built (column not_a_column not found). "
                    "The audit step audit_1 cannot be judged because T2:u2 cannot be built. "
                    "Correct the recipe at T2:u2 (Validate in BLUEPRINT, or the person who runs this app); removing an audit step does not help.")


def test_several_steps_one_step_and_none_are_worded():
    assert "The audit steps audit_1, audit_2 cannot be judged" in recipe_fault_words("T1:T", ["audit_1", "audit_2"], "x")
    assert "cannot be judged" not in recipe_fault_words("T1:T", [], "x")
    assert "The drop of the column 'a' at T1:T cannot be judged because T2:u2 cannot be built." in recipe_fault_words("T2:u2", [], "x", judged="The drop of the column 'a' at T1:T")


def _facts(code, place="T1:T", column="gene", cause="recipe"):
    reason = Reason(code, (("sentence", "column z not found\nResolved plan until failure: ..."), ("node", "T2:u2"), ("cause", cause)))
    return (DropFacts(place, column, unfollowed=(reason,)), (), ())


def test_a_drop_that_cannot_be_followed_only_because_a_place_does_not_build_is_told_as_the_recipes_fault_with_the_same_words_as_the_export():
    said = key_drop_unfollowed_sentence([_facts(PLAN_FAILED)])
    assert isinstance(said, FaultSentence) and said.fault_place == "T2:u2"
    assert said == recipe_fault_words("T2:u2", [], "column z not found", judged="The drop of the column 'gene' at T1:T")
    assert "cannot be judged because T2:u2 cannot be built" in said and "removing an audit step does not help" in said


def test_a_drop_with_another_reason_to_be_unfollowed_keeps_its_own_words():
    said = key_drop_unfollowed_sentence([_facts(PLAN_FAILED), _facts(JOIN_NOT_YET_FOLLOWED)])
    assert not isinstance(said, FaultSentence)
    assert "The recipe is at fault" not in said


def test_a_failure_of_the_apps_own_reading_of_the_recipe_is_not_told_as_the_recipes_fault():
    """MUTATION F2: the `cause` test removed from `_recipe_fault_sentence`: the app's limit ("the recipe does not say what the step does, only names are read") would be told as a fault of the recipe."""
    said = key_drop_unfollowed_sentence([_facts(PLAN_FAILED, cause="limit")])
    assert not isinstance(said, FaultSentence) and "The recipe is at fault" not in said
    assert said.startswith("The app cannot YET follow the column 'gene' at T1:T")
