"""The complete run before the export for HOME (items 668 to 670, 696): a recipe is exported only when every table has example data, every table is built and every
figure drawn; each failure is named with its place; the verdict counts for exactly the state exported.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_complete_run.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/complete_run.py, app/blueprint/export_service.py
# doc: .claude/design/spaces/BLUEPRINT.md (6.2)
# @end_deps
"""
from datetime import date

import pytest

from app.blueprint.complete_run import RunLine, no_data_report
import yaml

from app.blueprint.screen_model import DATA_LEFT_OUT, STEP_MARK
from app.shared.opening_build import OpeningResult
from app.tests.test_blueprint_home_opening import _bad_figure, _data_file, _model

DAY = date(2026, 12, 26)


def _export(model, tmp_path, **kwargs):
    return model.export_for_home(tmp_path / "out", DAY, **kwargs)


def _add_step(model):
    model.add_step(next(model.selection(n.key) for n in model.tree() if n.kind == "tier"), {"action": "polars_head", "n": 2})


def _written(tmp_path):
    return sorted(p.relative_to(tmp_path / "out").as_posix() for p in (tmp_path / "out").rglob("*") if p.is_file()) if (tmp_path / "out").exists() else []


def test_a_figure_that_fails_stops_the_export_and_is_named_with_its_place(tmp_path):
    model = _model(tmp_path, _bad_figure)
    done, words = _export(model, tmp_path)
    assert not done and _written(tmp_path) == [] and "1 figure failed" in words and "Export session" in words
    report = model.run_report()
    assert not report.complete and [line.key for line in report.lines if "'p'" in line.text] == ["plot:p"]
    assert model.selection("plot:p") is not None
    assert not _export(model, tmp_path)[0], "a second press does not export it either"


def test_a_table_that_fails_is_named_with_its_step_and_the_line_opens_it(tmp_path):
    def cast(raw):
        raw["data_schemas"]["T"]["tier1"]["steps"].append({"action": "polars_cast", "columns": ["group"], "dtype": "Int64"})
    model = _model(tmp_path, cast)
    done, words = _export(model, tmp_path)
    assert not done and _written(tmp_path) == []
    report = model.run_report()
    steps = len(model.raw()["data_schemas"]["T"]["tier1"]["steps"])
    assert f"tier:schema:T:tier1{STEP_MARK}{steps - 1}" in [line.key for line in report.lines], [(line.key, line.text) for line in report.lines]


def test_a_complete_recipe_is_exported_and_the_counts_are_told(tmp_path):
    model = _model(tmp_path)
    done, words = _export(model, tmp_path)
    assert done, words
    assert model.run_report().complete and "1 figure drawn" in model.run_report().summary and "failed" not in model.run_report().summary
    assert any(name.endswith(".data.yaml") for name in _written(tmp_path))


def test_a_table_with_no_example_data_stops_the_export_and_is_named(tmp_path):
    model = _model(tmp_path)
    table = "T"
    _data_file(model, table).unlink()
    assert table in model.missing_data()
    done, words = _export(model, tmp_path)
    assert not done and _written(tmp_path) == [] and "no usable example data" in words and "invented data is enough" in words
    assert any(line.key and f"Table {table}" in line.text for line in model.run_report().lines)
    assert "no problem" not in model.opening_words()[0]


def test_one_run_for_one_state_and_a_change_needs_a_new_one(tmp_path, monkeypatch):
    model = _model(tmp_path)
    runs = []
    real = model.preview_service.opening
    monkeypatch.setattr(model.preview_service, "opening", lambda progress=None: runs.append(1) or real(progress))
    model.check_opening()
    assert _export(model, tmp_path)[0] and len(runs) == 1, "See why ran on this state: not run again"
    _add_step(model)
    model.run_complete()
    assert len(runs) == 2


def test_a_change_during_the_run_stops_the_export(tmp_path, monkeypatch):
    model = _model(tmp_path)
    real = model.preview_service.opening

    def change_meanwhile(progress=None):
        found = real(progress)
        _add_step(model)
        return found
    monkeypatch.setattr(model.preview_service, "opening", change_meanwhile)
    done, words = _export(model, tmp_path)
    assert not done and "changed during the run" in words and _written(tmp_path) == []


def test_a_fault_of_the_machine_is_said_as_that_and_run_again(tmp_path, monkeypatch):
    model = _model(tmp_path)
    runs = []
    monkeypatch.setattr(model.preview_service, "opening", lambda progress=None: runs.append(1) or OpeningResult(stopped="The computer failed (no space)."))
    done, words = _export(model, tmp_path)
    assert not done and "could not be finished" in words and "no space" in words and "failed)" not in words
    _export(model, tmp_path)
    assert len(runs) == 2


def test_the_data_can_be_left_out_and_the_sentence_for_the_guide_is_offered(tmp_path):
    model = _model(tmp_path)
    done, words = _export(model, tmp_path, with_data=False)
    assert done, words
    assert not any(name.endswith(".tsv") or name.endswith(".data.yaml") for name in _written(tmp_path)), _written(tmp_path)
    assert DATA_LEFT_OUT in words
    assert not any(name.endswith("_readme.md") for name in _written(tmp_path)), "no guide is written by the app"


def _cast(table, column, metadata=False):
    def change(raw):
        body = raw["metadata_schema"] if metadata else raw["data_schemas"][table]
        body.setdefault("tier1", {"steps": []})["steps"].append({"action": "polars_cast", "columns": [column], "dtype": "Int64"})
    return change


@pytest.mark.parametrize("table, column, key", [("metadata_schema", "country", "tier:schema:metadata_schema:tier1"), ("T", "group", "tier:schema:T:tier1")])
def test_a_step_that_fails_on_the_values_names_table_tier_step_and_reason(tmp_path, table, column, key):
    """Review finding 1: the metadata is read only through the join, and HOME's data check sees a failure of the first row; both must name the step, not the data alone."""
    model = _model(tmp_path, _cast(table, column, metadata=table == "metadata_schema"))
    done, words = _export(model, tmp_path)
    assert not done and _written(tmp_path) == [] and "either the step or the data" in words and "not about the recipe" not in words
    raw = model.raw()
    steps = (raw["metadata_schema"] if table == "metadata_schema" else raw["data_schemas"][table])["tier1"]["steps"]
    lines = {line.key: line.text for line in model.run_report().lines}
    assert f"{key}{STEP_MARK}{len(steps) - 1}" in lines, lines
    text = lines[f"{key}{STEP_MARK}{len(steps) - 1}"]
    assert "T1:" in text and "polars_cast" in text and column in text and "conversion" in text
    assert model.selection(key) is not None


@pytest.mark.parametrize("listed, said", [("data/gone.tsv", "is not there"), ("/etc/hostname", "lies outside the folders this app may read")])
def test_a_listed_file_that_is_missing_or_refused_is_named_with_why(tmp_path, listed, said):
    model = _model(tmp_path)
    listing = model.session.recipe_file.with_name(f"{model.session.recipe_file.stem}.data.yaml")
    raw = yaml.safe_load(listing.read_text(encoding="utf-8"))
    raw["tables"]["T"] = {"path": listed}
    listing.write_text(yaml.safe_dump(raw), encoding="utf-8")
    done, words = _export(model, tmp_path)
    assert not done and _written(tmp_path) == []
    lines = [line.text for line in model.run_report().lines if "Table T" in line.text]
    assert len(lines) == 1 and listed in lines[0] and said in lines[0], lines


def test_a_read_fault_is_not_said_as_a_folder_that_cannot_be_written(tmp_path, monkeypatch):
    model = _model(tmp_path)

    def unreadable():
        raise PermissionError(13, "Permission denied", "list.data.yaml")
    monkeypatch.setattr(model, "missing_data", unreadable)
    done, words = _export(model, tmp_path)
    assert not done and "could not be read or written" in words and "list.data.yaml" in words and _written(tmp_path) == []


@pytest.mark.parametrize("offered", [True, False])
def test_the_data_advice_names_test_lab_only_where_it_is(offered):
    words = no_data_report([RunLine("Table t: no file")], test_lab_offered=offered).summary
    assert "invented data is enough" in words and ("Test Lab" in words) is offered
