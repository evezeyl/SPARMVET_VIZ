"""The id of the place "steps for this plot" has one spelling (D-1612)."""
import pytest

from utils.audit_place_id import AUDIT_PLACE_PREFIX, audit_place_id, is_audit_place_id, plot_of_audit_place


def test_the_id_round_trips_and_says_the_audit_made_it():
    pid = audit_place_id("p_one-2")
    assert pid.startswith(AUDIT_PLACE_PREFIX) and is_audit_place_id(pid)
    assert plot_of_audit_place(pid) == "p_one-2"


def test_two_plots_never_share_a_place_id():
    assert audit_place_id("a") != audit_place_id("b")


@pytest.mark.parametrize("name", ["j3", "audit_for_", "", None, 3])
def test_a_name_that_is_not_an_audit_place_is_told_so(name):
    assert not is_audit_place_id(name)


def test_the_plot_of_a_plain_name_and_the_id_of_no_plot_are_refused():
    with pytest.raises(ValueError):
        plot_of_audit_place("j3")
    with pytest.raises(ValueError):
        audit_place_id("")
