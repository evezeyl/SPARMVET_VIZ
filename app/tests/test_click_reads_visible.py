"""A click that cannot be read is told, not swallowed (VERIF-FIX-2, two places of check 8 F4; D-0050 "No silent error that is the rule."). The skip of a filter on a missing column is in `test_filter_missing_column.py`.

HOME: the "Reshuffle arrangement" click and the "Remove the pinned seed" click were read inside `try ... except Exception: return`.

An input that does not exist yet (`SilentException`) is the normal state and stays silent. What the code does after is not changed (the click still does nothing).

Mutation index (grep "MUTATION"; each seen failing):
  MUTATION C1  the Reshuffle click read goes back to `except Exception: return`
  MUTATION C2  the unpin click read goes back to `except Exception: return`

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_click_reads_visible.py -q
"""

import pytest
from shiny import reactive

from app.handlers import home_theater
from app.modules.audit_log_use import LogResult
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_session_errors_visible import FakeInput
from app.tests.test_session_keys_missing_told import Home


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _home_with_a_plot(tmp_path, monkeypatch, values):
    """HOME with the plot `p` of the tiny recipe and a fake input holding `values`."""
    fake = FakeInput(**values)
    home = Home(tmp_path, monkeypatch, input_object=fake,
                discovered={"tiny": None})
    return home, fake


@pytest.mark.parametrize("handler, button", [("_handle_reshuffle", "plot_reshuffle_click_p"), ("_handle_unpin", "plot_unpin_click_p")])
def test_a_click_that_cannot_be_read_is_told(tmp_path, monkeypatch, handler, button):
    """MUTATION C1 and MUTATION C2 fail here."""
    home, _ = _home_with_a_plot(tmp_path, monkeypatch, {button: RuntimeError("the input store is broken")})
    with reactive.isolate():
        home.functions[handler]()
    errors = home.texts("error")
    assert len(errors) == 1 and "input store is broken" in errors[0] and ". Suggestion:" in errors[0], home.notes


@pytest.mark.parametrize("handler", ["_handle_reshuffle", "_handle_unpin"])
def test_a_button_that_does_not_exist_yet_is_silent(tmp_path, monkeypatch, handler):
    """The control: SilentException is the normal state before the button is drawn."""
    home, _ = _home_with_a_plot(tmp_path, monkeypatch, {})
    with reactive.isolate():
        home.functions[handler]()
    assert home.notes == []


def test_a_reshuffle_click_that_can_be_read_still_pins_a_seed(tmp_path, monkeypatch):
    """The control: the success path is unchanged."""
    home, _ = _home_with_a_plot(tmp_path, monkeypatch, {"plot_reshuffle_click_p": ["tiny", ""]})
    monkeypatch.setattr(home_theater, "record_added", lambda *a, **k: LogResult(True, None))      # item 577: no pin without its line; this view has no session to write it in
    with reactive.isolate():
        home.functions["_handle_reshuffle"]()
        overrides = home.home_state.get()["plot_overrides"]
    assert "random_state" in overrides["subtab_p"] and home.notes == []
