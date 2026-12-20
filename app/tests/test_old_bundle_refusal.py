"""An export bundle made by an older version of the app is refused with ONE message (D-1459, N6 point 4, IMPORT-OLD-BUNDLE-MESSAGE-1): the reason in one line and two lines that start
with "Suggestion:"; the app converts nothing and writes nothing. The bundle here is small and written by the test (no shipped recipe needed).

Breaks (each fails a test below):
B1  the refusal has one "Suggestion:" line only          -> test_the_message_holds_the_reason_and_two_suggestions
B2  the bundle's session part is read before the refusal  -> test_nothing_is_written_for_an_old_bundle
B3  the commit of the run record is not named             -> test_the_commit_of_the_run_record_is_named
"""
from __future__ import annotations

import io
import json
import zipfile

import pytest

from app.modules.session_manager import LegacySessionError, SessionImportRefused, SessionManager
from app.modules.session_register import SESSION_FORMAT_VERSION

TOP = "export_x"
SID = "s_20261201T100000_abcdef"


def bundle(version: int, commit: str | None = "abc1234"):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr(f"{TOP}/session/{SID}/session.json", json.dumps({"schema_version": version, "session_id": SID}))
        if commit is not None:
            zf.writestr(f"{TOP}/effective_run.yaml", f"git_commit: {commit}\n")
    return buffer.getvalue()


def tree(manager):
    app = manager.root.parent
    return sorted(p.relative_to(app.parent).as_posix() for p in app.rglob("*")) if app.exists() else []


def refuse(tmp_path, data):
    manager = SessionManager(tmp_path / "app")
    before = tree(manager)
    with pytest.raises((LegacySessionError, SessionImportRefused)) as err:
        manager.import_session_zip(data)
    assert tree(manager) == before, "nothing is written before the refusal"
    return str(err.value)


def test_the_message_holds_the_reason_and_two_suggestions(tmp_path):
    text = refuse(tmp_path, bundle(SESSION_FORMAT_VERSION - 1))
    lines = text.strip().splitlines()
    assert "older version of the app" in lines[0]
    assert [l.startswith("Suggestion:") for l in lines[1:]] == [True, True]
    assert "audit_steps.yaml" in lines[1] and "version of the app that made the bundle" in lines[2]


def test_the_commit_of_the_run_record_is_named(tmp_path):
    assert "abc1234" in refuse(tmp_path, bundle(SESSION_FORMAT_VERSION - 1))
    assert "effective_run.yaml" in refuse(tmp_path / "b", bundle(SESSION_FORMAT_VERSION - 1, commit=None))


def test_nothing_is_written_for_an_old_bundle(tmp_path):
    manager = SessionManager(tmp_path / "app")
    with pytest.raises((LegacySessionError, SessionImportRefused)):
        manager.import_session_zip(bundle(SESSION_FORMAT_VERSION - 1))
    assert not list((tmp_path / "app").rglob(SID)), "no session folder"


def test_a_session_zip_of_an_older_format_keeps_the_one_plain_line(tmp_path):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zf:
        zf.writestr(f"{SID}/session.json", json.dumps({"schema_version": SESSION_FORMAT_VERSION - 1, "session_id": SID}))
    text = refuse(tmp_path, buffer.getvalue())
    assert "older version of the app" in text and "Suggestion:" not in text
