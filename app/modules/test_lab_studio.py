# @deps
# provides: class:TestLabStudio (a handle, no UI)
# consumed_by: app/handlers/home_theater.py, app/src/server.py
# doc: .claude/rules/rules_test_lab.md §6, .claude/design/spaces/TEST_LAB.md
# @end_deps
"""
TestLabStudio (test_lab_studio.py)

The handle of the TEST_LAB workspace.

Two-Category Law (ADR-045 + rules_test_lab.md §6):
  MUST NOT import shiny.reactive or register @render.* functions.
  Reactive wiring belongs in app/handlers/test_lab_handlers.py.
"""


class TestLabStudio:
    """TEST_LAB workspace handle: made only when `test_lab_enabled` is on (positive inclusion), handed to the handlers of Dummy data and Anonymise.

    It draws nothing: the screen of TEST_LAB (the menu, the open tool, the decisions) is `app/testlab/screen.py`, mounted by `app/src/ui.py`; the outputs of those two tools
    (`tl_*_ui`) are filled by `app/handlers/test_lab_handlers.py` and shown by the menu's choice (`other_tools_ui`).
    """

    def __init__(self):
        pass
