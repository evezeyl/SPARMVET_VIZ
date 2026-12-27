"""A Windows junction is a link that `is_symlink()` does not see (`is_junction()` does): the app never removes or reads through
a link of any kind. Linux has no junction, so it is simulated on `pathlib.Path`."""
from __future__ import annotations

from pathlib import Path

import pytest

from app.modules import session_data, steps_effect
from app.modules.session_manager import SessionManager
from app.modules.session_part import session_part_members
from app.tests.register_seed import data_files, write_register
from blueprint_arch.draft_session import _files_of

KEY = "s_20261128T100215_aaaaaa"


@pytest.fixture
def junction(monkeypatch):
    """`junction(at, target)` makes `at` a junction to `target`: the app is told what Windows would tell it."""
    made: set = set()
    real_symlink, real_junction = Path.is_symlink, Path.is_junction
    monkeypatch.setattr(Path, "is_symlink", lambda self: False if str(self) in made else real_symlink(self))
    monkeypatch.setattr(Path, "is_junction", lambda self: True if str(self) in made else real_junction(self))

    def make(at: Path, target: Path) -> None:
        at.symlink_to(target, target_is_directory=True)
        made.add(str(at))
    make.mark = lambda folder: made.add(str(folder))      # a real folder the app is told is a junction (a walk then enters it unless it asks)
    return make


@pytest.fixture
def manager(tmp_path):
    made = SessionManager(tmp_path / "user")
    write_register(made, KEY, data_files(tmp_path / "data"))
    return made


@pytest.fixture
def outside(tmp_path):
    folder = tmp_path / "outside"
    (folder / "deeper").mkdir(parents=True)
    (folder / "mine.txt").write_text("mine")
    (folder / "deeper" / "mine.txt").write_text("mine")
    return folder


def _intact(folder: Path) -> bool:
    return (folder / "mine.txt").read_text() == "mine" and (folder / "deeper" / "mine.txt").read_text() == "mine"


def test_a_session_folder_that_is_a_junction_is_refused_and_its_target_untouched(manager, junction, tmp_path):
    moved = tmp_path / "another_disk"
    manager.folder_of(KEY).rename(moved)
    junction(manager.folder_of(KEY), moved)
    before = sorted(p.relative_to(moved) for p in moved.rglob("*"))
    with pytest.raises(OSError, match="is a link to another folder"):
        manager.delete_session(KEY)
    assert sorted(p.relative_to(moved) for p in moved.rglob("*")) == before


def test_a_junction_inside_a_session_is_removed_and_its_target_untouched(manager, junction, outside):
    junction(manager.folder_of(KEY) / "linked", outside)
    manager.delete_session(KEY)
    assert not manager.folder_of(KEY).exists() and _intact(outside)


def test_the_trial_folder_that_is_a_junction_is_not_emptied(junction, outside, tmp_path):
    root = tmp_path / steps_effect.TRIAL_FOLDER
    junction(root, outside)
    assert steps_effect.clean_trials(root) == [] and _intact(outside)


def test_a_trial_that_is_a_junction_is_not_entered(junction, outside, tmp_path):
    root = tmp_path / steps_effect.TRIAL_FOLDER
    root.mkdir()
    junction(root / "abc", outside)
    steps_effect.clean_trials(root)
    assert _intact(outside)


def test_the_intake_data_folder_that_is_a_junction_is_not_pruned(junction, outside, tmp_path):
    intake = tmp_path / "intake"
    intake.mkdir()
    junction(intake / session_data.DATA_FOLDER, outside)
    assert session_data.prune_intake(intake, set()) == [] and _intact(outside)


def test_a_zip_of_a_session_does_not_read_through_a_junction(manager, junction):
    folder = manager.folder_of(KEY)
    (folder / "linked").mkdir()
    (folder / "linked" / "not_mine.txt").write_text("x")
    junction.mark(folder / "linked")
    assert not [n for _, n in session_part_members(folder, KEY) if "not_mine" in n]
    assert "session.json" in _files_of(folder) and not [n for n in _files_of(folder) if "not_mine" in n]


def test_the_intake_folder_that_is_a_junction_is_not_cleaned(junction, outside, tmp_path):
    root = tmp_path / session_data.INTAKE_FOLDER_KEY
    junction(root, outside)
    assert session_data.clean_intake(root) == [] and _intact(outside)
