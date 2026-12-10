"""The result lines of the panels: idle -> action -> ONE result -> idle (Eve, 2026-12-06; `ui_implementation_contract.md` section 14, "Result lines of the panels").

Headless: the ids, the moments of removal, the combination of what one action says, and the notifier that writes the line. The walk that proves it on the screen is
`test_cgmlst_walk_browser.py`.

Mutation index (each seen failing): MUTATION M1 `scope_change` removes the notices at a change of session; M2 `combine` keeps the first type instead of the most serious;
M3 the notifier of a panel shows without its id; M4 the notifier shows each message of an action alone.

Run: PYTHONPATH=.:$(ls -d libs/*/src | tr '\\n' ':') ./.venv/bin/python -m pytest app/tests/test_result_lines.py -q
"""
import re
from pathlib import Path

import pytest

from app.shared import notices
from app.shared.notices import PANELS, Scope, all_result_ids, combine, panel_ids, result_id, scope_change

REPO = Path(__file__).resolve().parents[2]


# -- ids -------------------------------------------------------------------------------------------------------------------------------

def test_every_panel_has_its_own_fixed_ids_and_no_two_are_equal():
    ids = all_result_ids()
    assert len(ids) == len(set(ids)) == sum(len(parts) for parts in PANELS.values())
    assert result_id("export") == "spv-result-export" and result_id("data_import", "steps") == "spv-result-data_import-steps"
    assert set(panel_ids("data_import")) == {"spv-result-data_import", "spv-result-data_import-steps", "spv-result-data_import-changed"}


def test_an_unknown_panel_or_part_is_refused_and_not_invented():
    with pytest.raises(ValueError):
        result_id("nowhere")
    with pytest.raises(ValueError):
        result_id("export", "steps")


# -- the moments of removal ------------------------------------------------------------------------------------------------------------

A = Scope("cgmlst_hamming", "exploration", "s_a")


def test_the_first_look_and_an_unchanged_scope_remove_nothing():
    assert scope_change(None, A) == scope_change(A, A) == scope_change(None, Scope()) and not scope_change(A, A).notices and not scope_change(A, A).areas


def test_a_change_of_recipe_or_of_mode_removes_every_line_and_every_area():
    for now in (Scope("other", "exploration", "s_a"), Scope("cgmlst_hamming", "audit", "s_a")):
        change = scope_change(A, now)
        assert change.notices and change.areas, now


def test_a_switch_from_one_session_to_another_removes_the_areas_but_not_the_lines():
    change = scope_change(A, Scope("cgmlst_hamming", "exploration", "s_b"))
    assert change.areas and not change.notices      # the action that switched writes its own line, which replaces the old one (M1)


def test_the_session_made_by_the_upload_itself_takes_nothing_away():
    # from no session to a session: the line of the upload that made it must stay
    change = scope_change(Scope("cgmlst_hamming", "exploration", ""), A)
    assert not change.areas and not change.notices


def test_leaving_a_session_for_none_is_a_switch_away_from_it():
    assert scope_change(A, Scope("cgmlst_hamming", "exploration", "")).areas


# -- one action, one line --------------------------------------------------------------------------------------------------------------

def test_combine_keeps_the_order_the_most_serious_type_and_the_longest_duration():
    lines, kind, duration = combine([("data loaded", "message", 8), ("restored", "success", 6), ("checksum differs", "warning", 15), ("done", "message", 5)])
    assert lines == ["data loaded", "restored", "checksum differs", "done"] and kind == "warning" and duration == 15
    assert combine([("a", "message", 5), ("b", "error", 3)])[1] == "error"      # M2


def test_a_sticky_duration_none_wins_over_a_number():
    assert combine([("a", "message", 5), ("b", "message", None)])[2] is None
    assert combine([("a", "message", None), ("b", "warning", 12)])[2] is None


def test_combine_of_nothing_is_no_line():
    assert combine([]) == ([], "message", 0)


# -- the notifier ----------------------------------------------------------------------------------------------------------------------

@pytest.fixture
def shown(monkeypatch):
    calls = []
    monkeypatch.setattr(notices.ui, "notification_show", lambda msg, **kw: calls.append((msg, kw)))
    return calls


def test_a_panel_notifier_always_uses_the_id_of_its_panel(shown):
    notify = notices.make_notifier(None, "export")
    notify("one")
    notify("two", type="warning", duration=9)
    assert [kw["id"] for _, kw in shown] == ["spv-result-export"] * 2      # the second REPLACES the first on the screen (M3)
    assert shown[1][1]["type"] == "warning" and shown[1][1]["duration"] == 9


def test_a_notifier_without_a_panel_is_a_plain_notification(shown):
    notices.make_notifier(None)("plain")
    assert "id" not in shown[0][1]


def test_what_one_action_says_is_shown_once_when_it_ends(shown):
    notify = notices.make_notifier(None, "session")
    with notify.action():
        notify("data loaded", type="message", duration=8)
        notify("restored", type="warning", duration=12)
        assert shown == [], "nothing is shown while the action runs"
    assert len(shown) == 1 and shown[0][1]["type"] == "warning" and shown[0][1]["duration"] == 12 and shown[0][1]["id"] == "spv-result-session"      # M4


def test_an_action_that_says_one_thing_shows_that_thing_as_it_is(shown):
    notify = notices.make_notifier(None, "session")
    with notify.action():
        notify("only", type="message", duration=4)
    assert shown[0][0] == "only"


def test_an_action_that_ends_by_an_error_still_shows_its_line_and_the_error_goes_on(shown):
    notify = notices.make_notifier(None, "session")
    with pytest.raises(RuntimeError):
        with notify.action():
            notify("before the error", type="message")
            raise RuntimeError("boom")
    assert len(shown) == 1 and shown[0][0] == "before the error"


def test_an_action_with_no_message_shows_nothing_and_a_nested_action_shows_once_at_the_end(shown):
    notify = notices.make_notifier(None, "session")
    with notify.action():
        pass
    assert shown == []
    with notify.action():
        notify("outer")
        with notify.action():
            notify("inner")
        assert shown == []
    assert len(shown) == 1


def test_the_decorator_makes_a_whole_function_one_action(shown):
    notify = notices.make_notifier(None, "data_import")

    @notify.as_one_result
    def finish(x):
        notify("a")
        notify("b")
        return x * 2

    assert finish(21) == 42 and len(shown) == 1


def test_every_message_is_still_kept_in_the_alerts_log_one_by_one(shown):
    class Log:
        def __init__(self): self.v = []
        def get(self): return self.v
        def set(self, v): self.v = v
    log = Log()
    notify = notices.make_notifier(log, "export")
    with notify.action():
        notify("a")
        notify("b")
    assert [e["msg"] for e in log.v] == ["a", "b"]


# -- where the panels' notifiers are made ----------------------------------------------------------------------------------------------

def test_the_notifiers_of_the_panels_name_their_panel():
    wanted = {"data_import_handlers": '"data_import"', "export_handlers": '"export"', "session_handlers": '"session"', "session_list_handlers": '"session"',
              "template_notice_handlers": '"session"', "example_data_handlers": '"session"', "trial_handlers": '"audit"', "metadata_update_handlers": '"data_import", "steps"'}
    for name, panel in wanted.items():
        text = (REPO / "app" / "handlers" / f"{name}.py").read_text(encoding="utf-8")
        assert re.search(r"make_notifier\(notification_log, " + re.escape(panel) + r"\)", text), f"{name} does not write its result lines with the id of its panel {panel}"
