"""BLUEPRINT takes the same data files as HOME: judged by the file NAME, only `.tsv` (D-1000; owner's answer 2026-12-20, no check of the content).

Three entries are tested: "New recipe from data files" (`UploadedFiles.add`), "Add a table" (`ScreenModel.add_table`) and "Data file for a table" (`ScreenModel.add_data_file`).
Each gives, for a `.csv`, a `.txt` and a `.TSV`, the sentence of `file_check.name_refusal` (the rule `check_file` uses), and a refused file changes nothing.
One test puts the same list of names to HOME's `check_file` and to BLUEPRINT: the verdicts are equal.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_tsv_only.py -q

# @deps
# consumes: app/shared/file_check.py, app/blueprint/new_recipe_flow.py, app/blueprint/screen_model.py, app/blueprint/scaffold.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2), .claude/knowledge/decision_ledger.md (D-1000)
# @end_deps
"""
import pytest

from app.blueprint.new_recipe_flow import UploadedFiles
from app.blueprint.scaffold import ScaffoldRefused, TableChoice
from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.shared.file_check import check_file, name_refusal
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from blueprint_arch.draft_session import DraftStore

TSV = b"id\tgene\n1\ta\n2\tb\n"
REFUSED = ["amr.csv", "amr.txt", "amr.TSV.csv", "amr.xlsx", "amr.parquet", "amr"]
SAME_AS_HOME = ["amr.tsv", "amr.TSV", "amr.Tsv", *REFUSED]       # `.TSV` is accepted: HOME judges the suffix in lower case
SCHEMA = {"null_values": [], "strip": True, "source": {"type": "local_tsv"}, "input_fields": {"id": {"type": "String"}, "gene": {"type": "String"}}}


def _model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _files_in(folder):
    return sorted(p.name for p in folder.rglob("*") if p.is_file())


@pytest.mark.parametrize("name", REFUSED)
def test_a_refused_name_adds_nothing_to_a_new_recipe_and_the_chosen_files_stay(name):
    up = UploadedFiles()
    try:
        up.add("first.tsv", TSV)
        with pytest.raises(ScaffoldRefused) as refused:
            up.add(name, TSV)
        assert str(refused.value) == name_refusal(name) and "tab-separated file (.tsv)" in str(refused.value)
        assert up.names == ["first.tsv"] and _files_in(up.folder) == ["first.tsv"]
    finally:
        up.close()


@pytest.mark.parametrize("name", ["amr.tsv", "amr.TSV"])
def test_a_tsv_in_any_case_is_taken_by_a_new_recipe(name):
    up = UploadedFiles()
    try:
        up.add(name, TSV)
        assert up.names == [name] and up.read()[0].rows == 2
    finally:
        up.close()


def test_an_empty_upload_list_has_nothing_to_read():
    up = UploadedFiles()
    try:
        assert up.read() == [] and up.names == []
    finally:
        up.close()


@pytest.mark.parametrize("name", REFUSED)
def test_a_refused_name_adds_no_table_to_an_open_recipe(tmp_path, name):
    m = _model(tmp_path)
    before = m.raw()
    f = tmp_path / name
    f.write_bytes(TSV)
    result = m.add_table(TableChoice(f, "id", table_id="extra"), "additional")
    assert isinstance(result, Refused) and name_refusal(name) in result.text
    assert m.raw() == before and not m.can_undo()


def test_a_tsv_in_capitals_adds_a_table_to_an_open_recipe(tmp_path):
    m = _model(tmp_path)
    f = tmp_path / "extra.TSV"
    f.write_bytes(TSV)
    assert isinstance(m.add_table(TableChoice(f, "id", table_id="extra"), "additional"), Done)


@pytest.mark.parametrize("name", REFUSED)
def test_a_refused_name_is_not_copied_as_the_data_of_a_table(tmp_path, name):
    m = _model(tmp_path)
    table = m.tables()[0]
    before_raw, folder = m.raw(), m.session.recipe_folder
    before_files = _files_in(folder)
    result = m.add_data_file(table, name, TSV)
    assert isinstance(result, Refused) and result.text == name_refusal(name)
    assert m.raw() == before_raw and _files_in(folder) == before_files


def test_a_tsv_in_capitals_is_copied_as_the_data_of_a_table(tmp_path):
    m = _model(tmp_path)
    assert isinstance(m.add_data_file(m.tables()[0], "DATA.TSV", TSV), Done)
    assert (m.session.recipe_folder / "data" / "DATA.TSV").is_file()


def test_a_name_with_no_table_is_still_refused_whatever_the_name(tmp_path):
    assert isinstance(_model(tmp_path).add_data_file("no_such_table", "x.tsv", TSV), Refused)


def test_home_and_blueprint_give_the_same_verdict_for_the_same_names(tmp_path):
    """HOME's `check_file` (the file is a good tsv) and BLUEPRINT's two entries agree on every name. The sentence is the one rule's, but BLUEPRINT has no dataset and no Data Import
    panel, so it does not use those two words (HOME's sentence is unchanged)."""
    m = _model(tmp_path)
    table = m.tables()[0]
    for i, name in enumerate(SAME_AS_HOME):
        f = tmp_path / f"home{i}" / name
        f.parent.mkdir()
        f.write_bytes(TSV)
        home = check_file(f, name, {"t": SCHEMA})
        up = UploadedFiles()
        try:
            try:
                up.add(name, TSV)
                new_recipe = ""
            except ScaffoldRefused as refused:
                new_recipe = str(refused)
        finally:
            up.close()
        added = m.add_data_file(table, name, TSV)
        copy = added.text if isinstance(added, Refused) else ""
        assert new_recipe == copy == (name_refusal(name) or ""), name
        assert "dataset" not in new_recipe and "Data Import" not in new_recipe, name
        assert bool(home.error) == (name not in ("amr.tsv", "amr.TSV", "amr.Tsv")), name
