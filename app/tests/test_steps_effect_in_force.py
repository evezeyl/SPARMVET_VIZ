"""What the export counts under a figure is what the steps IN FORCE take away, also while a step is being tried, and the throwaway folder of the count is gone afterwards.

`app/tests/test_trial_never_leaves.py` proves that the export imports nothing of a trial; these tests look at what the count of `app/modules/steps_effect.py` gives the export with a
trial ON beside it.

# @deps
# consumes: app/modules/steps_effect.py, app/modules/audit_trial.py (PlaceTrial), app/handlers/export_handlers.py (figures_and_every), app/tests/test_session_part_writer.py (export, step)
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_effect_in_force.py -q
"""
import pytest

from app.handlers import export_handlers
from app.modules.app_root import app_folder
from app.modules.audit_trial import PlaceTrial
from app.modules.audit_view import PlaceAudit
from app.modules.figure_notes import figure_audit_line
from app.modules.steps_effect import StepsEffect, figures_and_every
from app.tests import test_session_part_writer as spw
from app.tests.test_export_unread_tables import Wide
from utils.entity_words import entity_words
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _node(step_id, value):
    return {**spw.step("T1:T", reason=f"keep without {value}", value=value), "id": step_id, "created_at": "t"}


IN_FORCE = [_node("inforce1", "A")]
TRIED = [_node("tried1", "B")]


def _files(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


class Scene:
    """A world with one step in force and another one being tried (its tables are on disk)."""

    def __init__(self, tmp_path):
        self.world = Wide(tmp_path)
        user = self.world.root / "user"
        self.tables, self.trial_root = app_folder(user, "tables"), app_folder(user, "audit_trial")
        self.expected = self.count(IN_FORCE)
        self.with_the_tried_step = self.count(IN_FORCE + TRIED)
        self.trial = PlaceTrial(self.world.orch, PlaceAudit(self.world.orch, self.tables, app_folder(user, "audit_tables")), self.trial_root)
        assert self.trial.try_step("tiny", IN_FORCE, TRIED).error is None
        self.trial_files = _files(self.trial.trial_dir)
        assert self.trial_files, "the trial must be ON, or the tests prove nothing"

    def count(self, steps):
        told, every, why = figures_and_every(self.world.orch, self.tables, self.trial_root, "tiny", [], steps)
        assert why == "" and every, why
        return every

    def nothing_left_but_the_trial(self):
        assert sorted(self.trial_root.iterdir()) == [self.trial.trial_dir]
        assert _files(self.trial.trial_dir) == self.trial_files


def _spy(monkeypatch):
    calls = []

    def spy(*args, **kwargs):
        out = figures_and_every(*args, **kwargs)
        calls.append((list(args[4]), [n["id"] for n in args[5]], out))
        return out

    monkeypatch.setattr(export_handlers, "figures_and_every", spy)
    return calls


def _figure_line(scene, every):
    plot = every[0].plot
    return figure_audit_line(plot, ["filter_row"], 0, every, entity_words({}))


def _holds(members, words):
    return any(words.encode() in data for data in members.values())


def test_with_a_trial_on_the_export_counts_the_steps_in_force_only(tmp_path, monkeypatch):
    scene = Scene(tmp_path)
    assert scene.expected != scene.with_the_tried_step, "the tried step must take something away, or counting it could not be seen"
    calls = _spy(monkeypatch)
    members, _ = spw.export(scene.world, monkeypatch, IN_FORCE)
    assert "EXPORT_NOT_CREATED.txt" not in members
    assert [(applied, ids) for applied, ids, _ in calls] == [([], ["inforce1"])]
    assert calls[0][2][1] == scene.expected
    assert _holds(members, _figure_line(scene, scene.expected)) and not _holds(members, _figure_line(scene, scene.with_the_tried_step))
    scene.nothing_left_but_the_trial()


def test_a_count_that_fails_after_its_tables_are_written_leaves_no_folder(tmp_path, monkeypatch):
    scene = Scene(tmp_path)
    written = []

    def fail(self, *args, **kwargs):
        written.append(_files(self.trial_dir))
        raise RuntimeError("made by the test")

    monkeypatch.setattr(StepsEffect, "_compare", fail)
    calls = _spy(monkeypatch)
    members, _ = spw.export(scene.world, monkeypatch, IN_FORCE)
    assert written and written[0], "the failure must come after tables were written, or the folder could not be left behind"
    assert calls[0][2] == (None, None, "RuntimeError: made by the test")
    assert "EXPORT_NOT_CREATED.txt" not in members and _holds(members, "cannot tell how many")
    scene.nothing_left_but_the_trial()
