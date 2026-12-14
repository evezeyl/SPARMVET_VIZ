"""AUDIT-STEPS-HASH-REFUSAL (D-1296, replaces D-1272 where it let an altered file through): audit steps that do not match their hash are refused.

At Restore and at the import of a session zip, a save whose audit steps do not match the hash it recorded is refused with a plain line, nothing is applied or written, as the data and the
recipe already are. A save with NO hash is refused like one that does not match: an older file gets no exception. A correct save still restores and imports.

Mutation index (each seen failing):
  MUTATION H1  `steps_hash_refusal` returns None for a mismatch (the altered file goes through)
  MUTATION H2  `steps_hash_refusal` returns None when the stored hash is empty (the old file goes through)
  MUTATION H3  `import_session_zip` does not call `steps_hash_refusal`
  MUTATION H4  `_handle_session_actions` (Restore) does not call `steps_hash_refusal`

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_hash_refusal.py -q

# @deps
# provides: test:steps_hash_refusal
# consumes: app/modules/session_manager.py (steps_hash_refusal, import_session_zip), app/handlers/session_handlers.py (Restore), app/tests/test_session_errors_visible.py (Screen)
# consumed_by: CI
# doc: .claude/design/session_register.md
# @end_deps
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from shiny import reactive

from app.modules.session_manager import SessionImportLimits, SessionImportRefused, SessionManager, make_audit_step, steps_hash_refusal
from app.tests.register_seed import data_files, write_register
from app.tests.test_session_errors_visible import KEY, RESTORE, Screen

BIG = SessionImportLimits(max_zip_bytes=10**7, max_unpacked_bytes=10**8, where="the test")


def _step(reason="r"):
    return make_audit_step("filter_row", {"column": "x", "op": "eq", "value": 1}, reason=reason, place="T3:p")


def _save_file(sm: SessionManager, key: str = KEY) -> Path:
    return Path(sm.list_t3_ghosts(key)[0]["file"])


def _edit(path: Path, change) -> None:
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data))


def _alter_a_step(data):
    data["audit_pipeline"][0]["reason"] = "changed by hand"      # the hash stays the one of the old content


def _remove_hash(data):
    data.pop("audit_steps_sha256")


def _empty_hash(data):
    data["audit_steps_sha256"] = ""


def _alter_a_seed_pin(data):
    data["t3_plot_overrides"] = {"subtab_p1": {"random_state": 99}}


ALTERATIONS = [("a step altered", _alter_a_step), ("a seed pin altered", _alter_a_seed_pin), ("no hash", _remove_hash), ("an empty hash", _empty_hash)]


def _screen_with_a_save(tmp_path, monkeypatch):
    screen = Screen(tmp_path, monkeypatch, {RESTORE: 1})
    screen.manager.write_t3_ghost(KEY, audit_steps=[_step()], t3_plot_overrides={"subtab_p1": {"random_state": 7}})
    return screen


def _state(screen):
    with reactive.isolate():
        return dict(screen.home_state.get())


# --- the function ----------------------------------------------------------------------------------------------------------

def test_a_correct_save_is_not_refused(tmp_path):
    sm = SessionManager(tmp_path / "user")
    write_register(sm, KEY, data_files(tmp_path / "data"))
    sm.write_t3_ghost(KEY, audit_steps=[_step()])
    for action in ("restored", "imported"):
        assert steps_hash_refusal({"session_id": KEY}, sm.list_t3_ghosts(KEY)[0], action) is None


@pytest.mark.parametrize("name, change", ALTERATIONS)
def test_an_altered_or_hashless_save_is_refused_with_a_plain_line(tmp_path, name, change):
    """MUTATION H1 and H2 fail here."""
    sm = SessionManager(tmp_path / "user")
    write_register(sm, KEY, data_files(tmp_path / "data"))
    sm.write_t3_ghost(KEY, audit_steps=[_step()], t3_plot_overrides={"subtab_p1": {"random_state": 7}})
    _edit(_save_file(sm), change)
    for action in ("restored", "imported"):
        line = steps_hash_refusal({"session_id": KEY}, sm.list_t3_ghosts(KEY)[0], action)
        assert line and f"was not {action}" in line and "do not edit the files of a session by hand" in line, line
        assert ("checksum" in line)


# --- Restore ---------------------------------------------------------------------------------------------------------------

def test_a_correct_save_still_restores(tmp_path, monkeypatch):
    screen = _screen_with_a_save(tmp_path, monkeypatch)
    screen.run("_handle_session_actions")
    assert screen.texts("error") == [], screen.notes
    assert [n["reason"] for n in _state(screen)["audit_pipeline"]] == ["r"]


@pytest.mark.parametrize("name, change", ALTERATIONS)
def test_restore_refuses_an_altered_or_hashless_save_and_applies_nothing(tmp_path, monkeypatch, name, change):
    """MUTATION H4 fails here."""
    screen = _screen_with_a_save(tmp_path, monkeypatch)
    _edit(_save_file(screen.manager), change)
    before = _state(screen)
    screen.run("_handle_session_actions")
    errors = screen.texts("error")
    assert len(errors) == 1 and errors[0].startswith("❌ The save of ") and "so it was not restored" in errors[0], screen.notes
    assert screen.texts("message") == [] and screen.texts("warning") == []      # no "Session restored" line
    assert _state(screen) == before and "audit_pipeline" not in before


# --- the import of a session zip -------------------------------------------------------------------------------------------

def _session_zip(tmp_path, change=None) -> bytes:
    sm = SessionManager(tmp_path / "src")
    write_register(sm, KEY, data_files(tmp_path / "src_data"), recipe_id="tiny")
    sm.write_t3_ghost(KEY, audit_steps=[_step()], t3_plot_overrides={"subtab_p1": {"random_state": 7}})
    if change:
        _edit(_save_file(sm), change)
    return sm.export_session_zip(KEY)


def test_a_correct_session_zip_still_imports(tmp_path):
    target = SessionManager(tmp_path / "dst")
    assert target.import_session_zip(_session_zip(tmp_path), limits=BIG) == KEY
    assert target.list_t3_ghosts(KEY)[0]["audit_steps_sha256"]


@pytest.mark.parametrize("name, change", ALTERATIONS)
def test_import_refuses_an_altered_or_hashless_save_and_writes_nothing(tmp_path, name, change):
    """MUTATION H3 fails here."""
    target = SessionManager(tmp_path / "dst")
    with pytest.raises(SessionImportRefused) as exc:
        target.import_session_zip(_session_zip(tmp_path, change), limits=BIG)
    text = str(exc.value)
    assert text.startswith("The zip was refused and nothing was written") and "so it was not imported" in text and "by hand" in text
    assert not (target.root / KEY).exists()
    assert not [p for p in target.root.rglob("*") if p.is_file()] if target.root.exists() else True


def test_one_altered_save_among_correct_ones_refuses_the_whole_zip(tmp_path):
    sm = SessionManager(tmp_path / "src")
    write_register(sm, KEY, data_files(tmp_path / "src_data"), recipe_id="tiny")
    sm.write_t3_ghost(KEY, audit_steps=[_step("a")])
    sm.write_t3_ghost(KEY, audit_steps=[_step("b")])
    _edit(Path(sm.list_t3_ghosts(KEY)[1]["file"]), _alter_a_step)
    target = SessionManager(tmp_path / "dst")
    with pytest.raises(SessionImportRefused):
        target.import_session_zip(sm.export_session_zip(KEY), limits=BIG)
    assert not (target.root / KEY).exists()


def test_the_zip_member_bytes_are_what_is_judged(tmp_path):
    """The hash is read from the zip's own file, not from a copy already on disk."""
    good = _session_zip(tmp_path)
    altered = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(good)) as zin, zipfile.ZipFile(altered, "w") as zout:
        for info in zin.infolist():
            data = zin.read(info)
            if "/audit_" in info.filename and info.filename.endswith(".json"):
                d = json.loads(data)
                d["audit_pipeline"][0]["reason"] = "x"
                data = json.dumps(d).encode()
            zout.writestr(info, data)
    with pytest.raises(SessionImportRefused):
        SessionManager(tmp_path / "dst").import_session_zip(altered.getvalue(), limits=BIG)
