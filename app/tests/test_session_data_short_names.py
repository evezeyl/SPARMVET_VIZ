"""D-1115: a data copy is named by the first 12 hex characters of the hash of its content; the full hash stays in the register where the content is checked (D-0744).

What must never happen: two different files in one folder under one name (the second silently replaced by, or read as, the first), or a session made before the change that stops working.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_data_short_names.py -q
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.modules.import_switch import Uploads
from app.modules import session_data
from app.modules.session_data import SHORT_HASH_LENGTH, copy_rel, place_for, put, sha256_of, stored_data_problem, session_files_of_register


def _source(tmp_path: Path, text: str, name: str = "up.tsv") -> Path:
    path = tmp_path / "src" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text)
    return path


def test_a_copy_is_named_by_the_first_characters_of_the_hash_and_the_register_gets_the_whole_hash(tmp_path):
    source = _source(tmp_path, "id\nx\n")
    stored, new = put(tmp_path / "session", source, "my samples.tsv", ".tsv")
    sha = hashlib.sha256(source.read_bytes()).hexdigest()
    assert new and stored.sha256 == sha and stored.rel == f"data/{sha[:SHORT_HASH_LENGTH]}.tsv" and stored.path.read_text() == "id\nx\n"
    assert len(stored.rel) == len("data/") + SHORT_HASH_LENGTH + len(".tsv")


def test_the_same_content_is_kept_once(tmp_path):
    source = _source(tmp_path, "a\n1\n")
    first, new_first = put(tmp_path / "session", source, "a.tsv", ".tsv")
    second, new_second = put(tmp_path / "session", _source(tmp_path, "a\n1\n", "other_name.tsv"), "other_name.tsv", ".tsv")
    assert new_first and not new_second and first.rel == second.rel
    assert len(list((tmp_path / "session" / "data").iterdir())) == 1


def test_two_different_files_with_the_same_start_of_the_hash_never_share_a_name(tmp_path, monkeypatch):
    """With a name of one character 17 files must meet: the collision of 12 characters is as rare as it is, but the code that handles it is the same and is tested here."""
    monkeypatch.setattr(session_data, "SHORT_HASH_LENGTH", 1)
    placed: dict[str, str] = {}
    for n in range(40):
        text = f"id\nrow{n}\n"
        stored, _ = put(tmp_path / "session", _source(tmp_path, text, f"f{n}.tsv"), f"f{n}.tsv", ".tsv")
        assert stored.rel not in placed or placed[stored.rel] == text, f"{stored.rel} holds two different contents"
        placed[stored.rel] = text
        assert stored.path.read_text() == text and sha256_of(stored.path) == stored.sha256
    assert len(placed) == 40, "every different content has its own file"
    assert any(len(Path(rel).stem) > 1 for rel in placed), "some of the 40 files needed a longer name than one character"


def test_the_longer_name_is_found_again_for_the_same_content(tmp_path, monkeypatch):
    monkeypatch.setattr(session_data, "SHORT_HASH_LENGTH", 1)
    contents = [f"id\nrow{n}\n" for n in range(40)]
    first = [put(tmp_path / "session", _source(tmp_path, t, f"a{i}.tsv"), "a.tsv", ".tsv")[0].rel for i, t in enumerate(contents)]
    again = [put(tmp_path / "session", _source(tmp_path, t, f"b{i}.tsv"), "b.tsv", ".tsv") for i, t in enumerate(contents)]
    assert [stored.rel for stored, _ in again] == first and not any(new for _, new in again), "no file is written twice"


def test_a_session_made_before_the_change_is_read_as_it_is_and_its_file_is_reused(tmp_path):
    folder = tmp_path / "session"
    source = _source(tmp_path, "id\nx\n")
    sha = sha256_of(source)
    legacy = folder / "data" / f"{sha}.tsv"
    legacy.parent.mkdir(parents=True)
    legacy.write_bytes(source.read_bytes())
    register = {"session_id": "s_20261201T000000_aaaaaa", "main_data": {"files": {"T": {"stored": True, "copy_path": f"data/{sha}.tsv", "sha256": sha, "original_name": "up.tsv"}}}}
    mapping = session_files_of_register(register, folder)
    assert mapping["T"].path == legacy and stored_data_problem(register, folder, uploads=Uploads(True, True)) is None, "the register names the place: the long name is read"
    stored, new = put(folder, _source(tmp_path, "id\nx\n", "again.tsv"), "again.tsv", ".tsv")
    assert not new and stored.path == legacy and stored.rel == f"data/{sha}.tsv", "the same bytes under the old name are reused, not copied again under a short one"


def test_a_copy_that_is_changed_outside_the_app_is_still_refused_at_restore_by_the_full_hash(tmp_path):
    """The short name only places the file; the CONTENT is checked against the whole hash of the register (D-0744)."""
    folder = tmp_path / "session"
    stored, _ = put(folder, _source(tmp_path, "id\nx\n"), "up.tsv", ".tsv")
    register = {"session_id": "s_20261201T000000_aaaaaa", "label": "x",
                "main_data": {"files": {"T": {"stored": True, "copy_path": stored.rel, "sha256": stored.sha256, "original_name": "up.tsv", "date": "2026-12-01"}}}}
    assert stored_data_problem(register, folder, uploads=Uploads(True, True)) is None
    stored.path.write_text("id\nCHANGED\n")
    assert "changed outside the app" in (stored_data_problem(register, folder, uploads=Uploads(True, True)) or "")


def test_a_file_at_the_short_name_that_is_another_content_is_not_taken_for_this_one(tmp_path):
    folder = tmp_path / "session"
    sha = hashlib.sha256(b"wanted").hexdigest()
    squatter = folder / copy_rel(sha, ".tsv")
    squatter.parent.mkdir(parents=True)
    squatter.write_text("another content that happens to be at the place")
    chosen = place_for(folder, sha, ".tsv")
    assert chosen != copy_rel(sha, ".tsv") and chosen.startswith(f"data/{sha[:SHORT_HASH_LENGTH]}") and len(Path(chosen).stem) > SHORT_HASH_LENGTH


def test_the_name_of_a_file_being_written_is_short_and_a_failed_write_leaves_nothing(tmp_path):
    target = tmp_path / "data" / "x.tsv"

    def fail(temporary):
        assert temporary.name.startswith(".") and temporary.name.endswith(".tmp") and len(temporary.name) == 1 + session_data.TEMPORARY_HEX + 4
        temporary.write_text("half")
        raise OSError("disk full")

    with pytest.raises(OSError):
        session_data.write_once(target, fail)
    assert not target.exists() and list(target.parent.iterdir()) == []
