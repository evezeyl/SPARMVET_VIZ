"""The Processing issues entry that names the sessions to choose from goes when the view is on one of them; other entries stay (ui_implementation_contract.md, "Result lines of the panels")."""
from shiny import reactive

from app.modules import plot_issue_reporter
from app.modules.recipe_copy import SeveralSessions
from app.tests.home_harness import Home, ViewWorld


def _run_effect(home):
    with reactive.isolate():
        home.effects["_drop_issues_that_waited_for_a_session"]()


def test_the_entry_of_a_session_to_choose_goes_when_one_is_chosen_and_the_other_entries_stay(tmp_path, monkeypatch):
    several = plot_issue_reporter.entry_of_error(SeveralSessions("Several sessions of the template tiny on this data are stored"), "DataOrchestrator", "materialize(plot_id='p')")
    other = plot_issue_reporter.entry_of_error(ValueError("a column is missing"), "DataOrchestrator", "materialize(plot_id='q')")
    issues = reactive.Value([several, other])
    home = Home(ViewWorld(tmp_path), monkeypatch, issues=issues, home_state={"session_id": ""})

    _run_effect(home)      # no session yet: the entry is true and stays
    with reactive.isolate():
        assert issues.get() == [several, other]
        home.home_state.set({**home.home_state.get(), "session_id": "s_chosen"})
    _run_effect(home)
    with reactive.isolate():
        assert issues.get() == [other]


def test_a_plot_that_cannot_be_read_for_several_sessions_is_marked_in_the_report_home_makes(tmp_path, monkeypatch):
    """The wiring: the entry HOME writes for a plot is the marked one."""
    told = []
    monkeypatch.setattr(plot_issue_reporter, "make_issue_reporter", lambda *a: lambda entry, message, kind="error", scope=None: told.append(entry))
    world = ViewWorld(tmp_path)
    home = Home(world, monkeypatch)

    def refuse(*a, **k):
        raise SeveralSessions("Several sessions of the template tiny on this data are stored")

    monkeypatch.setattr(world.orch, "recipe_file", refuse)
    with reactive.isolate():
        home.outputs["plot_group_p_join"]()
    assert told and all(e.get(plot_issue_reporter.AWAITS_SESSION) for e in told), told
