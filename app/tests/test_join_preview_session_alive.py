"""LIVE: an unexpected error in the Blueprint join preview does not end the user's session (D13).

The app of `join_preview_crash_app.py` raises a NameError inside the preview. The preview is a `reactive.Effect`; an
error that escapes it makes Shiny close the session. The test checks that the user sees the internal-error message
(not the user's-mistake one) and that the session still answers afterwards.

Run: PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_join_preview_session_alive.py -q
"""
import os
from pathlib import Path

import pytest
from app.tests.example_data_page import auto_continue
from playwright.sync_api import Page, expect
from shiny.pytest import create_app_fixture

from app.tests.test_shiny_smoke_blueprint import _navigate_to_blueprint, _wait_shiny

crash_app = create_app_fixture(str(Path(__file__).parent / "join_preview_crash_app.py"), scope="module")
broken_yaml_app = create_app_fixture(str(Path(__file__).parent / "join_preview_broken_yaml_app.py"), scope="module")

pytestmark = pytest.mark.skipif(os.environ.get("SPARMVET_APP_FEATURES", "developer") not in {"developer", "qa"},
                                reason="Blueprint requires developer or qa app features")


@pytest.fixture
def fresh_page(browser):
    """One new browser page per test: each test talks to its own app, and `_navigate_to_blueprint` reuses an open page."""
    page = browser.new_page()
    auto_continue(page)      # W4b: the example-data question is answered "Continue" (example_data_page.py)
    yield page
    page.close()


def _preview(page: Page, left_keys, right_keys) -> None:
    page.evaluate(
        """([lk, rk]) => {
            Shiny.setInputValue('joint_left_ingredient', 'a', {priority: 'event'});
            Shiny.setInputValue('joint_right_ingredient', 'b', {priority: 'event'});
            Shiny.setInputValue('joint_left_keys', lk, {priority: 'event'});
            Shiny.setInputValue('joint_right_keys', rk, {priority: 'event'});
            Shiny.setInputValue('btn_joint_preview', Math.random(), {priority: 'event'});
        }""", [left_keys, right_keys])
    _wait_shiny(page)


def _open_joint_designer(page: Page, url: str):
    _navigate_to_blueprint(page, url)
    # load the first component of the recipe: this sets the active data analysis recipe of the Blueprint
    page.wait_for_function("() => { var s = document.querySelector('#dataset_pipeline_selector'); return s && s.options.length > 0; }")
    page.evaluate("() => Shiny.setInputValue('btn_import_data_analysis_recipe', Math.random(), {priority: 'event'})")
    _wait_shiny(page, timeout=30_000)
    # a hidden output is not computed by Shiny: open the Joint Designer tab so that the preview box is rendered
    page.locator("#architect_internal_tabs a[data-value='joint_designer']").click()
    _wait_shiny(page)
    box = page.locator("#joint_preview_ui")
    expect(box).to_contain_text("No preview yet")
    return box


@pytest.mark.skip(reason="BP-S21: drives the old Joint Designer preview of the old screen (D-1368); the Joint Designer retires (design BLUEPRINT.md section 16 row 20) and BP-S19 does not rebuild it, so nothing replaces this session-alive test until a join preview is designed (current_limits.md); BP-S21 removes this test with the old code")
def test_an_unexpected_error_in_the_preview_keeps_the_session_alive(fresh_page: Page, crash_app):
    page = fresh_page
    box = _open_joint_designer(page, crash_app.url)

    _preview(page, ["k"], ["k"])  # the injected NameError
    expect(box).to_contain_text("an internal error, not your recipe")
    expect(box).not_to_contain_text("NameError")  # the fault is in the log, not blamed on the user

    assert page.evaluate("() => Shiny.shinyapp.$socket.readyState") == 1  # still open

    _preview(page, [], [])  # a different path of the same effect answers: the session is alive
    expect(box).to_contain_text("Select at least one key on each side.")


@pytest.fixture(scope="module", autouse=True)
def _broken_yaml_flag_path(tmp_path_factory):
    """The flag file that arms the fault of the broken-YAML app. A module fixture that runs before the app starts
    (fixtures of a wider scope go first), so the app process inherits the variable."""
    flag = tmp_path_factory.mktemp("flag") / "armed"
    mp = pytest.MonkeyPatch()
    mp.setenv("BROKEN_YAML_FLAG", str(flag))
    yield flag
    mp.undo()


@pytest.fixture
def broken_yaml_flag(_broken_yaml_flag_path):
    return _broken_yaml_flag_path


@pytest.mark.skip(reason="BP-S21: drives the old Joint Designer preview of the old screen (D-1368); the Joint Designer retires (design BLUEPRINT.md section 16 row 20) and BP-S19 does not rebuild it, so nothing replaces this session-alive test until a join preview is designed (current_limits.md); BP-S21 removes this test with the old code")
def test_a_broken_yaml_is_shown_as_the_recipe_problem_and_the_session_lives(fresh_page: Page, broken_yaml_flag, broken_yaml_app):
    page = fresh_page
    box = _open_joint_designer(page, broken_yaml_app.url)

    broken_yaml_flag.write_text("armed")  # from now on the loader meets a real broken file: ConfigManager calls sys.exit(1)
    _preview(page, ["k"], ["k"])
    expect(box).to_contain_text("Preview failed: cannot load data analysis recipe")
    expect(box).to_contain_text("Malformed YAML")
    expect(box).not_to_contain_text("internal error")

    assert page.evaluate("() => Shiny.shinyapp.$socket.readyState") == 1
    _preview(page, [], [])
    expect(box).to_contain_text("Select at least one key on each side.")
