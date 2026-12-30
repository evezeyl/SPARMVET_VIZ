"""The warning about lines that are in a data file more than once (D-0747) where the user meets it: the data check HOME and BLUEPRINT share, Data Import, the warning
of the opening with its log, and the export sentences. Nothing is removed and nothing is refused.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_repeated_lines_shown.py -q
"""
from pathlib import Path

import polars as pl
import pytest
import yaml

from utils.id_log import entry_text, log_path, read_log
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe
from utils.table_keys import clear_data_analysis_recipe_cache
from app.blueprint.check_service import CheckService
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.id_check_run import export_log_text, id_log_folder, run_id_checks
from app.modules.id_warning import ReadStatus, content_fingerprint, export_sentences, warning_lines
from app.modules.orchestrator import DataOrchestrator
from app.tests.live_session import live_session
from app.tests.test_data_import_check import World, run
from app.tests.test_id_completion_in_the_app import quiet, world

WHEN = "2026-12-28T10:00:00+01:00"
SID = "s_20261228T100000_abc123"
TWICE = "sample_id\tv\ns1\t1\ns2\t2\ns1\t1\n"      # lines 2 and 4 are the same


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def staged(tmp_path, metadata=None, **files):
    """A recipe with the table A (and the metadata when asked), with the given file texts."""
    orchestrator, recipe = world(tmp_path, {"A": ["s1", "s2"]}, metadata=["s1", "s2"] if metadata is not None else None)
    (tmp_path / "data" / "A.tsv").write_text(files.get("a", TWICE))
    if metadata is not None:
        (tmp_path / "data" / "meta.tsv").write_text(metadata)
    return orchestrator, recipe


def said(warnings):
    return [w for w in warnings if "same as another" in w]


# -- the data check of HOME and of BLUEPRINT ----------------------------------------------------------------------------

def test_the_data_check_of_home_warns_and_refuses_nothing(tmp_path):
    staged(tmp_path)
    check = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml")
    assert check.problems == [] and len(said(check.warnings)) == 1
    assert "Table 'A': 2 lines" in said(check.warnings)[0] and "lines 2 and 4" in said(check.warnings)[0]


def test_the_data_check_says_nothing_about_a_file_without_repeated_lines(tmp_path):
    staged(tmp_path, a="sample_id\tv\ns1\t1\ns1\t2\n")
    assert said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml").warnings) == []


def test_the_data_check_of_blueprint_says_the_same(tmp_path):
    staged(tmp_path)
    check = quiet(CheckService(name_check=None).data_check, tmp_path / "w.yaml")
    assert check.problems == [] and len(said(check.warnings)) == 1 and "lines 2 and 4" in said(check.warnings)[0]


def test_a_repeated_metadata_line_is_a_refusal_of_the_repeated_id_alone(tmp_path):
    staged(tmp_path, metadata="sample_id\tv\ns1\t1\ns1\t1\ns2\t2\n", a="sample_id\tv\ns1\t1\ns2\t2\n")
    check = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml")
    assert len(check.problems) == 1 and check.problems[0].table == "metadata_schema"
    assert said(check.warnings) == []


def test_the_data_check_of_home_warns_about_a_parquet_file(tmp_path):
    """A Parquet file has no row read on the way in: the warning comes from a read of its own."""
    data = tmp_path / "d"
    data.mkdir()
    pl.DataFrame({"x": [1, 2, 1]}).write_parquet(data / "t.parquet")
    recipe = minimal_recipe("w", schemas={"T": minimal_schema({"x": "Int64"}, label="t")})
    write_recipe(tmp_path / "w.yaml", recipe, data={"T": "d/t.parquet"})
    check = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml")
    assert check.problems == [] and len(said(check.warnings)) == 1 and "rows 1 and 3" in said(check.warnings)[0]


# -- Data Import --------------------------------------------------------------------------------------------------------

def test_data_import_accepts_the_file_and_says_the_lines(tmp_path):
    w = World(tmp_path)
    out = run(w, w.upload("U.tsv", "id\tvalue\nu1\t1\nu1\t1\n", "U"))
    assert out.ok and len(out.written) == 1
    assert "lines 2 and 3" in said(out.verdicts[0].warnings)[0]
    assert run(w, w.upload("U.tsv", "id\tvalue\nu1\t1\nu2\t1\n", "U")).verdicts[0].warnings == ()


# -- the opening, its log and the export --------------------------------------------------------------------------------

def opened(tmp_path, orchestrator, recipe):
    user = tmp_path / "user"
    live_session(user, SID)
    keys = quiet(orchestrator.compute_data_analysis_recipe_keys, "w")
    return quiet(run_id_checks, orchestrator, "w", recipe, keys, user, WHEN, session_id=SID), keys, user


def test_the_warning_of_the_opening_and_the_log_hold_the_lines(tmp_path):
    orchestrator, recipe = staged(tmp_path)
    run_, keys, user = opened(tmp_path, orchestrator, recipe)
    assert len(run_.repeated) == 1 and "lines 2 and 4" in run_.repeated[0]
    assert run_.repeated[0] in warning_lines(run_) and content_fingerprint(run_).endswith("+repeated_lines")
    entry = read_log(log_path(id_log_folder(user), SID))["entries"][-1]
    assert entry["repeated_lines"] == list(run_.repeated) and "Repeated lines: Table 'A'" in entry_text(entry)
    held = yaml.safe_load(export_log_text(user, SID, "w", run_, keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=WHEN))
    assert held["entries"][-1]["repeated_lines"] == list(run_.repeated)
    sentences = export_sentences(run_, ReadStatus(False))
    assert any("same as another line" in s for s in sentences)


def test_an_entry_of_the_log_made_without_the_warning_gets_a_new_entry_when_the_lines_are_found(tmp_path):
    orchestrator, recipe = staged(tmp_path)
    run_, keys, user = opened(tmp_path, orchestrator, recipe)
    path = log_path(id_log_folder(user), SID)
    log = yaml.safe_load(path.read_text())
    del log["entries"][-1]["repeated_lines"]                          # as a log written before D-0747 was built
    path.write_text(yaml.safe_dump(log, sort_keys=False))
    again, _, _ = opened(tmp_path, orchestrator, recipe)
    assert again.outcome.new and len(read_log(path)["entries"]) == 2


def test_the_export_log_adds_its_entry_when_the_log_of_the_session_holds_the_same_state_without_the_lines(tmp_path):
    orchestrator, recipe = staged(tmp_path)
    run_, keys, user = opened(tmp_path, orchestrator, recipe)
    path = log_path(id_log_folder(user), SID)
    log = yaml.safe_load(path.read_text())
    del log["entries"][-1]["repeated_lines"]                          # as a log written before D-0747 was built
    path.write_text(yaml.safe_dump(log, sort_keys=False))
    held = yaml.safe_load(export_log_text(user, SID, "w", run_, keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=WHEN))
    assert len(held["entries"]) == 2 and held["entries"][-1]["repeated_lines"] == list(run_.repeated)


def test_the_lines_of_a_table_that_takes_no_part_are_logged_and_told_in_the_export(tmp_path):
    data = tmp_path / "d"
    data.mkdir()
    (data / "t.tsv").write_text("x\n1\n1\n")
    recipe = minimal_recipe("w", schemas={"T": minimal_schema({"x": "Int64"}, label="t")})
    write_recipe(tmp_path / "w.yaml", recipe, data={"T": "d/t.tsv"})
    orchestrator = DataOrchestrator(tmp_path, example_base=data)
    run_, keys, user = opened(tmp_path, orchestrator, recipe)
    assert run_.report is None and len(run_.repeated) == 1
    entry = read_log(log_path(id_log_folder(user), SID))["entries"][-1]
    assert entry["ids"] is None and "Repeated lines" in entry_text(entry)
    sentences = export_sentences(run_, ReadStatus(False))
    assert "more than once" in sentences[0] and "ids of the tables" not in " ".join(sentences).lower().replace("log of the ids", "")
    assert export_log_text(user, SID, "w", run_, keys.data_analysis_recipe_sha256, keys.data_batch_hash, when=WHEN)


def test_the_warning_on_the_screen_says_what_it_is_about_when_the_ids_are_equal(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from shiny import reactive, render
    from app.handlers import id_warning_handlers as handlers

    orchestrator, recipe = staged(tmp_path)
    run_, keys, user = opened(tmp_path, orchestrator, recipe)
    drawn = {}
    monkeypatch.setattr(render, "ui", lambda fn: drawn.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    state = reactive.Value({"signature": "s", "recipe_id": "w", "recipe_sha256": keys.data_analysis_recipe_sha256, "data_batch_hash": keys.data_batch_hash,
                            "folder": id_log_folder(user), "session_id": SID, "run": run_})
    bootloader = SimpleNamespace(project_root=str(tmp_path), allowed_data_folders=(), get_location=lambda key: str(user), is_enabled=lambda flag: False,
                                 get_default_data_analysis_recipe=lambda: "w")
    handlers.define_server(SimpleNamespace(id_warning_read=None, id_warning_show=None, id_warning_hide=None), lambda fn: fn, None, bootloader=bootloader,
                           chosen_recipe=lambda: "w", safe_input=lambda _input, key, default: default, id_run_state=state)
    with reactive.isolate():
        html = str(drawn["id_warning_ui"]())
    assert handlers.REPEATED_TITLE in html and handlers.TITLE not in html and "lines 2 and 4" in html
