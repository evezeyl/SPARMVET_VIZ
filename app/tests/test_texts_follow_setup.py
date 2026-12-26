"""A sentence the user reads never offers a control, a panel or a mode that the setup does not have.

The sentences are built with the flags of each shipped app features file (`config/app_features/*.yaml`): data upload (`data_ingestion_enabled`) and the Session panel
(`session_management_enabled`). Blueprint is named only as one of two ways to correct a recipe, so those sentences need no flag."""
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.modules import session_data, template_notice as tn
from app.modules.data_analysis_recipe_validator import (NO_SESSION_FILE_WORDS, DataStatus, data_status_text,
                                                        rejected_recipe_text)
from app.modules.export_refusal import unavailable_export_text
from app.modules.held_files_view import WAITING_LINE
from app.modules.import_switch import DATA_UPLOAD_OFF, Uploads
from app.modules.orchestrator import DataOrchestrator, NoSessionFile, StoredFileMissing
from app.modules.recipe_copy import CopyError
from app.modules.session_choice import left_out_remedy, nothing_loaded_words, reopened_words
from app.modules.session_data import SessionFile, stored_data_problem
from app.modules.session_import import imported_line
from app.modules.session_manager import session_data_refusal
from app.tests import register_seed
from app.modules import session_register as sr

REPO = Path(__file__).resolve().parents[2]
SETUPS = sorted(p.stem for p in (REPO / "config" / "app_features").glob("*.yaml"))


class _PlainLoader(yaml.SafeLoader):
    """Reads the flags; the `!include` of the sidebar files is not followed."""


_PlainLoader.add_multi_constructor("!", lambda loader, suffix, node: None)


def _flags(setup: str) -> dict:
    return yaml.load((REPO / "config" / "app_features" / f"{setup}.yaml").read_text(encoding="utf-8"), Loader=_PlainLoader)["flags"]


def test_the_eight_setups_are_read_and_both_kinds_are_among_them():
    assert len(SETUPS) == 8, SETUPS
    for flag in ("data_ingestion_enabled", "metadata_ingestion_enabled", "session_management_enabled"):
        assert {bool(_flags(s)[flag]) for s in SETUPS} == {True, False}, flag


def _whole(error) -> str:
    """The sentence and its suggestion, as the user reads them."""
    return f"{error} {error.tip}"


def _upload_sentences(upload: bool, tmp_path, monkeypatch) -> list[str]:
    missing = DataStatus(missing=(f"The table 't' {NO_SESSION_FILE_WORDS}.",))
    elsewhere = DataStatus(missing=("The file 'x' is needed for the table 't' and is not there.",))
    stored = SessionFile(rel="data/x.tsv", path=tmp_path / "gone.tsv", sha256="a" * 64, origin="uploaded", original_name="x.tsv")
    files = register_seed.data_files(tmp_path / "first")
    register = sr.new_register("tiny", "a" * 64, files, session_id="tiny_0000")
    other = register_seed.data_files(tmp_path / "second", main="sample_id\tgene\nS9\tmecA\n")
    monkeypatch.setattr(session_data, "session_files_of_register", lambda *a, **k: {"amr": stored})      # a register whose copy is gone
    return [
        _whole(NoSessionFile("t", import_offered=upload)),
        _whole(StoredFileMissing("t", stored, import_offered=upload)),
        data_status_text("r", missing, has_example_data=True, uploads=Uploads(upload, upload)),
        data_status_text("r", missing, has_example_data=False, uploads=Uploads(upload, upload)),
        data_status_text("r", elsewhere, uploads=Uploads(upload, upload)),
        nothing_loaded_words(["t"], Uploads(upload, upload)),
        session_data_refusal(register, other, uploads=Uploads(upload, upload)),
        stored_data_problem(register, tmp_path / "empty", uploads=Uploads(upload, upload)),
        WAITING_LINE,
    ]


@pytest.mark.parametrize("setup", SETUPS)
def test_no_upload_is_offered_where_data_upload_is_off(setup, tmp_path, monkeypatch):
    upload = bool(_flags(setup)["data_ingestion_enabled"])
    for text in _upload_sentences(upload, tmp_path, monkeypatch):
        if upload:
            assert DATA_UPLOAD_OFF not in text, text
        else:
            assert "Data Import" not in text and "Upload a file" not in text and "upload the same" not in text.lower(), text
    if not upload:
        assert DATA_UPLOAD_OFF in _whole(NoSessionFile("t", import_offered=False))
    else:
        assert "Data Import" in _whole(NoSessionFile("t", import_offered=True))


def _session_sentences(sessions: bool, tmp_path) -> list[str]:
    manager = SimpleNamespace(read_register=lambda sid: {"label": "L", "recipe_name": "R"})
    question = tn.NewSessionQuestion(session_id="s", label="L", steps=0, where=(), kept_uploads=())
    notice = SimpleNamespace(label="R", parts=(), can_start_new=True, problems=(), changed_on="2026-01-01",
                             other_guide=True, texts_changed=False, only_words=False)      # with the line about the changed guide, so that it is judged too
    cannot_run = CopyError("the session's copy of its template is no longer there")
    return [
        imported_line(manager, "s", sessions_offered=sessions),
        unavailable_export_text("r", cannot_run, None, sessions_offered=sessions),
        reopened_words(sessions),
        left_out_remedy(sessions),
        " ".join(tn.question_lines(question, sessions_offered=sessions)),
        " ".join(tn.notice_lines(notice, sessions_offered=sessions)),
    ]


@pytest.mark.parametrize("setup", SETUPS)
def test_no_session_panel_is_named_where_the_setup_has_none(setup, tmp_path):
    sessions = bool(_flags(setup)["session_management_enabled"])
    for text in _session_sentences(sessions, tmp_path):
        if not sessions:
            assert "press Restore" not in text and "Restore reopens" not in text and "session list" not in text, text
            assert "Session panel" not in text or "no Session panel" in text, text
    if sessions:
        assert "press Restore" in _session_sentences(True, tmp_path)[0]


def _metadata_sentences(uploads: Uploads, tables: tuple, tmp_path, monkeypatch) -> list[str]:
    """What is said when the files of `tables` are missing."""
    missing = DataStatus(missing=tuple(f"The table '{t}' {NO_SESSION_FILE_WORDS}." for t in tables), missing_tables=tables)
    register = sr.new_register("tiny", "a" * 64, register_seed.data_files(tmp_path / "first"), session_id="tiny_0000")
    stored = SessionFile(rel="data/x.tsv", path=tmp_path / "gone.tsv", sha256="a" * 64, origin="uploaded", original_name="x.tsv")
    monkeypatch.setattr(session_data, "session_files_of_register", lambda *a, **k: {t: stored for t in tables})
    return [
        data_status_text("r", missing, has_example_data=True, uploads=uploads),
        data_status_text("r", missing, has_example_data=False, uploads=uploads),
        nothing_loaded_words(tables, uploads),
        stored_data_problem(register, tmp_path / "empty", uploads=uploads),
    ]


@pytest.mark.parametrize("setup", SETUPS)
def test_the_metadata_follows_its_own_switch(setup, tmp_path, monkeypatch):
    flags = _flags(setup)
    uploads = Uploads.of_setup(lambda f: bool(flags[f]))
    metadata, data = bool(flags["metadata_ingestion_enabled"]), bool(flags["data_ingestion_enabled"])
    for text in _metadata_sentences(uploads, ("metadata_schema",), tmp_path / "m", monkeypatch):
        assert ("Data Import" in text) == metadata, text
        assert (DATA_UPLOAD_OFF in text or "to allow the upload" in text) == (not metadata), text
    for text in _metadata_sentences(uploads, ("amr", "metadata_schema"), tmp_path / "b", monkeypatch):
        if data:
            assert DATA_UPLOAD_OFF not in text and "to allow the upload" not in text, text
        elif metadata:      # one of the two can be uploaded here: each table gets its own word
            assert "Data Import" in text and "'metadata_schema'" in text and "'amr'" in text, text
            assert DATA_UPLOAD_OFF in text or "to allow the upload" in text, text
        else:
            assert "Data Import" not in text, text
    orchestrator = DataOrchestrator(tmp_path, uploads=uploads)
    orchestrator.session_only.add("r")
    with pytest.raises(NoSessionFile) as told:
        orchestrator.locator("r")("metadata_schema", {})
    assert ("Data Import" in _whole(told.value)) == metadata


def test_a_recipe_that_fails_its_checks_names_a_way_that_exists_without_blueprint():
    record = {"problems": ["x"], "contact": "c"}
    texts = [rejected_recipe_text("r", record), rejected_recipe_text("r", {"problems": []}),
             unavailable_export_text("r", ValueError("boom"), None, sessions_offered=False)]
    for text in texts:
        assert "Open it in Blueprint" not in text and "Validate in Blueprint" not in text and "open the recipe in Blueprint" not in text, text
        assert "person who runs this app" in text or "failed its checks" not in text, text
