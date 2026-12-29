"""The test-only BLUEPRINT app (`blueprint_screen_app.py`) with the editable recipe text switched on.

# @deps
# consumes: app/tests/blueprint_screen_app.py
# consumed_by: app/tests/test_blueprint_unshown_changes_browser.py, app/tests/test_blueprint_field_help_browser.py
# @end_deps
"""
import os

os.environ["SPARMVET_TEST_BLUEPRINT_EDIT_TEXT"] = "1"

from app.tests.blueprint_screen_app import app  # noqa: E402,F401 - the switch is read when the app module is loaded
