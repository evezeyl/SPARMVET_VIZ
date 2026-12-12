"""GATE-GAP: HOME tells an unreadable template as a template problem, never as a session fault (wording PROVISIONAL).

Reachable: a template passed the structure check at start, its file is then broken on disk, and no session copy exists yet,
so `import_template` raises `TemplateUnreadable` before the next recheck (ADR-107, section 11a).
"""
from types import SimpleNamespace

from app.handlers.recipe_gate_handlers import COPY_PROBLEM, TEMPLATE_PROBLEM, view_data_status
from app.modules.recipe_copy import SessionOtherVersion, TemplateUnreadable


class Orch:
    def __init__(self, error):
        self.error = error

    def run_path(self, recipe_id):
        raise self.error

    def session_files(self, recipe_id):
        return {}

    def example_offer(self, recipe_id):      # W4b: no example data in these tests
        return False

    def is_copy_only(self, recipe_id):       # the real orchestrator (orchestrator.py is_copy_only): "r" is a template of the deployment, not a recipe that runs only on a session's copy
        return False


BOOT = SimpleNamespace(available_data_analysis_recipes={"r": object()})


def test_unreadable_template_is_told_as_template_problem():
    status = view_data_status(BOOT, Orch(TemplateUnreadable("the template r.yaml cannot be read now (boom)")), "r")
    assert not status.usable
    assert status.other[0].startswith(TEMPLATE_PROBLEM)
    assert not status.other[0].startswith(COPY_PROBLEM)
    assert "boom" in status.other[0]


def test_session_problems_stay_session_problems():
    status = view_data_status(BOOT, Orch(SessionOtherVersion("made with another version")), "r")
    assert status.other[0].startswith(COPY_PROBLEM)
