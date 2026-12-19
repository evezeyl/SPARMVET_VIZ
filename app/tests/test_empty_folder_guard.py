"""The guard of the browser tests' `_empty_sessions_folder`: it empties a folder only when its RESOLVED path is inside the test's own place (symbolic links followed)."""
import pytest

from app.tests.conftest import empty_folder_inside


def _make(tmp_path):
    base = tmp_path / "browser_state"
    sessions = base / "w0" / "sessions"
    sessions.mkdir(parents=True)
    return base, sessions


def test_a_folder_inside_the_place_is_emptied(tmp_path):
    base, sessions = _make(tmp_path)
    (sessions / "a").mkdir()
    (sessions / "a" / "f.txt").write_text("x")
    (sessions / "b.json").write_text("{}")
    assert empty_folder_inside(sessions, base) == ["a", "b.json"]
    assert list(sessions.iterdir()) == []


def test_a_missing_folder_is_nothing_to_do(tmp_path):
    base, _ = _make(tmp_path)
    assert empty_folder_inside(base / "nope", base) == []


def test_a_link_to_another_folder_is_refused_and_that_folder_keeps_its_content(tmp_path):
    base, _ = _make(tmp_path)
    other = tmp_path / "real_user_data" / "sessions"
    other.mkdir(parents=True)
    (other / "keep.txt").write_text("precious")
    link = base / "w1_sessions"
    link.symlink_to(other, target_is_directory=True)
    with pytest.raises(AssertionError, match="refusing"):
        empty_folder_inside(link, base)
    assert (other / "keep.txt").read_text() == "precious"


def test_a_folder_outside_the_place_without_a_link_is_refused(tmp_path):
    base, _ = _make(tmp_path)
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "keep.txt").write_text("x")
    with pytest.raises(AssertionError):
        empty_folder_inside(other, base)
    assert (other / "keep.txt").exists()


def test_a_child_that_is_a_link_is_removed_as_a_link_and_its_target_stays(tmp_path):
    base, sessions = _make(tmp_path)
    target = tmp_path / "target"
    target.mkdir()
    (target / "keep.txt").write_text("x")
    (sessions / "lnk").symlink_to(target, target_is_directory=True)
    assert empty_folder_inside(sessions, base) == ["lnk"]
    assert (target / "keep.txt").exists()
