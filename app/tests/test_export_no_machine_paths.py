"""No file of an export names a folder of this computer: a bundle is given to others (the data file and recipe names are enough for its reader).
The real download generator is run headless; faults whose messages carry full paths are induced, and every member of the zip is searched."""
import io
import logging
import tempfile
import zipfile
from pathlib import Path
from unittest import mock

import polars as pl
import pytest

from app.handlers.export_handlers import _BYTE_FOR_BYTE_ENDINGS, _CLEANED_ENDINGS, blocked_export_zip, clean_refusal
from app.modules.session_part import SESSION_PART_DIR
from app.shared.machine_text import bundle_text
from app.modules.audit_log import AuditLog, NOT_ADDED
from app.modules.audit_log_use import record_added, record_not_done
from app.modules.export_fault import reader_reason
from app.modules.session_register import SessionFileRefused, read_register
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_cache_chain import World
from app.tests.test_audit_log_first import SESSION
from app.tests.test_export_audited_tables import step, world_of
from app.modules.id_check_run import IdCheckRun
from app.tests.test_export_download_path import _change_the_data_during_the_first_build, _download_function, _run
from app.tests.live_session import live_session
from utils.table_keys import clear_data_analysis_recipe_cache

PROJECT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _folders():
    return [str(PROJECT), str(Path.home()), tempfile.gettempdir()]


def _members(chunk: bytes):
    """Every member of the zip, a zip inside it (a .docx) opened too."""
    archive = zipfile.ZipFile(io.BytesIO(chunk))
    for name in archive.namelist():
        data = archive.read(name)
        yield name, data
        if data.startswith(b"PK"):
            yield from ((f"{name}/{inner}", inside) for inner, inside in _members(data))


def _assert_no_folder(chunk: bytes):
    found = [(name, folder, data[max(0, data.find(folder.encode()) - 120):data.find(folder.encode()) + 120]) for name, data in _members(chunk) for folder in _folders() if folder.encode() in data]
    assert not found, found[:5]


def _export(world, monkeypatch, notes=None, **kwargs):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, notes if notes is not None else [], monkeypatch, **kwargs))
    assert len(yielded) == 1
    return yielded[0]


def _refused(where: str):
    return mock.Mock(side_effect=PermissionError(13, "Permission denied", where))


def _texts_of(chunk: bytes):
    return {name.split("/", 1)[-1]: data.decode("utf-8", "replace") for name, data in _members(chunk)}


def test_an_export_with_faults_that_name_full_paths_holds_no_folder_of_this_computer(tmp_path, monkeypatch, caplog):
    world = World(tmp_path)
    in_project, in_temp, in_home = PROJECT / "data" / "secret table.tsv", tmp_path / "private" / "table.tsv", Path.home() / "lab" / "names.tsv"
    monkeypatch.setattr(world.orch, "materialize_tier1", _refused(str(in_temp)))
    monkeypatch.setattr("app.handlers.export_handlers.lineage_of_recipe", _refused(str(in_project)))
    monkeypatch.setattr("app.handlers.export_handlers._audit_log_of", _refused(str(in_home)))
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, [], monkeypatch)
    monkeypatch.setattr("app.handlers.export_handlers.run_group", lambda *a, **k: mock.Mock(stderr=f"ERROR: could not open {in_temp} and {in_home}", returncode=1))      # after the harness set its own
    chunk = _run(function)[0]
    _assert_no_folder(chunk)
    said = _texts_of(chunk)
    assert "data/secret table.tsv" in said["lineage/lineage_graph_ERROR.txt"], said["lineage/lineage_graph_ERROR.txt"]
    assert "table.tsv" in said["report_RENDER_FAILED.txt"] and "names.tsv" in said["report_RENDER_FAILED.txt"]
    assert any("table.tsv" in text for name, text in said.items() if name.endswith("_ERROR.txt") and name.startswith(("T/", "C/"))), list(said)
    assert str(in_temp) in caplog.text, "the log of the app keeps the full path"


def test_a_plot_that_fails_with_a_full_path_and_a_picture_with_its_keys(tmp_path, monkeypatch):
    world = World(tmp_path)
    monkeypatch.setattr("app.shared.engines.PlotEngines.render", mock.Mock(side_effect=ValueError(f"no font at {Path.home()}/fonts/a.ttf")))
    chunk = _export(world, monkeypatch)
    _assert_no_folder(chunk)
    said = _texts_of(chunk)
    assert any("no font at a.ttf" in text for name, text in said.items() if name.endswith("p_ERROR.txt")), list(said)
    assert "no font at a.ttf" in said["report.qmd"]


def test_an_export_without_faults_holds_no_folder_of_this_computer(tmp_path, monkeypatch):
    for fmt in ("png", "svg"):
        _assert_no_folder(_export(World(tmp_path / fmt), monkeypatch, extra_values={"export_plot_format": fmt}))


def test_a_refused_export_names_no_folder_of_this_computer(tmp_path, monkeypatch, caplog):
    world = World(tmp_path)
    monkeypatch.setattr("app.modules.recipe_guide_view.guide_view", mock.Mock(side_effect=MemoryError(f"while reading {tmp_path}/scratch/x.parquet")))
    monkeypatch.setattr("app.handlers.export_handlers.export_fault_text", mock.Mock(return_value=(f"not created: {tmp_path}/scratch/x.parquet cannot be read", True)))
    with caplog.at_level(logging.WARNING):
        chunk = _export(world, monkeypatch)
    _assert_no_folder(chunk)
    assert "x.parquet cannot be read" in _texts_of(chunk)["EXPORT_NOT_CREATED.txt"] and str(tmp_path) in caplog.text


def test_an_export_with_audit_steps_and_its_session_part_holds_no_folder_of_this_computer(tmp_path, monkeypatch):
    world = world_of(tmp_path)
    chunk = _export(world, monkeypatch, flags=FLAGS, **audit_kwargs(world, [step("T1:T")]))
    assert any(name.split("/", 1)[-1].startswith("session/") for name, _ in _members(chunk))
    _assert_no_folder(chunk)


def test_a_polars_reason_with_a_full_path_shows_the_file_name_in_the_readme_and_on_the_screen(tmp_path, monkeypatch):
    """The words Polars gives for a file it cannot scan name the whole path; README.txt and the notice keep the file name only."""
    words = f"expected file ending in PAR1\n\nResolved plan until failure:\n\tParquet SCAN [{tmp_path}/user/anchors/x.parquet]"
    world = World(tmp_path)
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=pl.exceptions.ComputeError(words)))
    notes = []
    chunk = _export(world, monkeypatch, notes)
    _assert_no_folder(chunk)
    said = _texts_of(chunk)
    assert "Parquet SCAN [x.parquet]" in said["README.txt"], said["README.txt"]
    screen = " ".join(m for _, m in notes)
    assert "Parquet SCAN [x.parquet]" in screen and str(tmp_path) not in "".join(m for t, m in notes if t == "error" and not m.startswith("A copy of this export")), screen      # that line names the server copy, on purpose


def test_a_truncated_session_file_is_told_as_a_damaged_file_of_the_session(tmp_path):
    folder = tmp_path / "s1"
    folder.mkdir()
    (folder / "session.json").write_text('{"session_id": "s1", ')
    with pytest.raises(SessionFileRefused) as refused:
        read_register(folder)
    assert reader_reason(refused.value).startswith("a file of the session is damaged")


def test_every_refusal_zip_is_cleaned_and_the_log_keeps_the_full_text(caplog):
    """The refusals that are written elsewhere (an audit step that cannot run, a changed recipe) pass here too."""
    shown = bundle_text(None)
    with caplog.at_level(logging.WARNING):
        chunk = clean_refusal(blocked_export_zip(f"the file {Path.home()}/lab/x.tsv changed"), shown)
    assert _texts_of(chunk)["EXPORT_NOT_CREATED.txt"] == "the file x.tsv changed" and f"{Path.home()}/lab/x.tsv" in caplog.text
    bundle = b"not a zip"
    assert clean_refusal(bundle, shown) is bundle


def test_no_file_the_app_writes_holds_a_folder_of_this_computer_whatever_error_text_it_composes(tmp_path, monkeypatch):
    """Every fault below carries a path of the project, of the home folder and of the temporary folder. The files are not listed: every member of the zip is searched."""
    words = f"cannot read {PROJECT}/data/a.tsv, {Path.home()}/lab/b.tsv and {tmp_path}/scratch/c.tsv"
    world = World(tmp_path)
    monkeypatch.setattr(world.orch, "materialize_tier1", mock.Mock(side_effect=ValueError(words)))
    for name in ("lineage_of_recipe", "_audit_log_of"):
        monkeypatch.setattr(f"app.handlers.export_handlers.{name}", mock.Mock(side_effect=ValueError(words)))
    monkeypatch.setattr("app.handlers.export_handlers.run_id_checks", mock.Mock(return_value=IdCheckRun(None, (), None, words, fault=ValueError(words))))
    monkeypatch.setattr("app.modules.recipe_guide_view.guide_view", mock.Mock(side_effect=ValueError(words)))
    monkeypatch.setattr("app.shared.engines.PlotEngines.render", mock.Mock(side_effect=ValueError(words)))
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, [], monkeypatch)
    monkeypatch.setattr("app.handlers.export_handlers.run_group", lambda *a, **k: mock.Mock(stderr=words, returncode=1))
    chunk = _run(function)[0]
    _assert_no_folder(chunk)
    said = _texts_of(chunk)
    assert "could not be made: cannot read data/a.tsv, b.tsv and c.tsv" in said["README.txt"], said["README.txt"]


def test_a_path_the_user_typed_in_a_reason_stays_as_typed(tmp_path, monkeypatch):
    typed = f"as agreed in {Path.home()}/notes/meeting.txt"
    world = world_of(tmp_path)
    chunk = _export(world, monkeypatch, flags=FLAGS, **audit_kwargs(world, [{**step("T1:T"), "reason": typed}]))
    said = _texts_of(chunk)
    assert typed in said["README.txt"] and typed in said["audit_steps.yaml"], said["README.txt"]


def test_the_texts_the_app_wrote_in_an_older_record_are_cleaned_in_the_views_and_the_chain_stays_as_stored(tmp_path, monkeypatch):
    """A step set aside and a line "not added" written by an older version hold a whole path: audit_log.md, audit_steps.yaml and README.txt name the file only;
    audit_log.jsonl is the log as stored (each record is hashed in a chain)."""
    old = f"{Path.home()}/lab/x.tsv"
    log_folder = tmp_path / "old"
    live_session(log_folder, SESSION)
    record_added(log_folder, {"session_id": SESSION}, "tiny", [step("T1:T")], what_words=lambda n: "a condition", place_words="T", initials="AB")
    record_not_done(log_folder, {"session_id": SESSION}, "tiny", [step("T1:T")], place_words=lambda n: "T", initials="AB", not_done=NOT_ADDED, why=f"cannot open {old}", shown=str)
    stored = AuditLog(next(log_folder.rglob("*.audit_log.jsonl")))
    monkeypatch.setattr("app.handlers.export_handlers._audit_log_of", lambda *a: stored)
    world = world_of(tmp_path / "w")
    aside = {**step("T1:T"), "id": "aside1", "set_aside": {"reason": f"cannot read {old}", "metadata_version": 2}}
    said = _texts_of(_export(world, monkeypatch, flags=FLAGS, **audit_kwargs(world, [step("T1:T"), aside])))
    for name in ("audit_log.md", "audit_steps.yaml", "README.txt"):
        assert str(Path.home()) not in said[name], name
    assert "cannot open x.tsv" in said["audit_log.md"] and "cannot read x.tsv" in said["audit_steps.yaml"]
    assert said["audit_log.jsonl"] == stored.path.read_text(encoding="utf-8") and old in said["audit_log.jsonl"]


def test_the_download_cleans_a_refusal_that_was_written_elsewhere(tmp_path, monkeypatch):
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    function = _download_function(world, view, [], monkeypatch)
    _change_the_data_during_the_first_build(world, monkeypatch)
    monkeypatch.setattr("app.handlers.export_handlers.blocked_export_notice", lambda *a, **k: f"the file {tmp_path}/scratch/x.tsv changed")
    chunk = _run(function)[0]
    assert _texts_of(chunk)["EXPORT_NOT_CREATED.txt"] == "the file x.tsv changed"


def test_every_member_the_app_writes_has_a_rule(tmp_path, monkeypatch):
    """A member is byte for byte or is cleaned text. A new kind (a binary with an unknown ending would stop the export) is seen here, not by a user."""
    chunks = [_export(World(tmp_path / fmt), monkeypatch, extra_values={"export_plot_format": fmt}) for fmt in ("png", "svg", "pdf")]
    world = world_of(tmp_path / "audit")
    chunks.append(_export(world, monkeypatch, flags=FLAGS, **audit_kwargs(world, [step("T1:T")])))
    failing = World(tmp_path / "fail")
    monkeypatch.setattr(failing.orch, "materialize_tier1", mock.Mock(side_effect=ValueError("no table")))
    monkeypatch.setattr("app.handlers.export_handlers.lineage_of_recipe", mock.Mock(side_effect=ValueError("no lineage")))
    chunks.append(_export(failing, monkeypatch))
    names = [n for chunk in chunks for n in zipfile.ZipFile(io.BytesIO(chunk)).namelist()]
    unruled = [n for n in names if f"/{SESSION_PART_DIR}/" not in n and not n.endswith(_BYTE_FOR_BYTE_ENDINGS + _CLEANED_ENDINGS) and not n.endswith("audit_log.md")]
    assert not unruled, unruled
