"""The warning about empty cells that the recipe does not call "no value" (D-1855) where the user meets it: the data check HOME and BLUEPRINT share and the
Alerts of the opening. It informs and refuses nothing. A recipe that names the empty text says nothing, and the app's own new recipes name it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_empty_cells_shown.py -q
"""
import pytest

from ingestion.ingestor import ingest
from utils.errors import IngestionError
from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe
from utils.table_keys import ENGINE_CACHE_VERSION, clear_data_analysis_recipe_cache
from app.blueprint.check_service import CheckService
from app.blueprint.scaffold import TableChoice
from app.handlers.opening_handlers import empty_cell_lines
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.modules.recipe_copy import CopyOpener
from app.shared.build import SESSION_COPY_ADVICE
from app.shared.file_check import check_file
from utils.recipe_fault import OWN_COPY_ADVICE
from app.tests.test_id_completion_in_the_app import quiet

TEXT = "sample_id\tnote\tcountry\ns1\t\tNO\ns2\tx\t\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def staged(tmp_path, null_values):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "t.tsv").write_text(TEXT)
    table = minimal_schema({"sample_id": "String", "note": "String", "country": "String"}, label="t", null_values=null_values)
    recipe = minimal_recipe("w", schemas={"T": table})
    write_recipe(tmp_path / "w.yaml", recipe, data={"T": "d/t.tsv"})
    return recipe


def said(warnings):
    return [w for w in warnings if "empty cells" in w]


def test_the_data_check_of_home_names_the_table_the_columns_and_the_counts(tmp_path):
    staged(tmp_path, [])
    check = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml")
    assert check.problems == []
    (line,) = said(check.warnings)
    assert "The table 'T'" in line and "note (1 cell)" in line and "country (1 cell)" in line and "null_values" in line


def test_the_data_check_of_blueprint_says_the_same(tmp_path):
    staged(tmp_path, [])
    check = quiet(CheckService(name_check=None).data_check, tmp_path / "w.yaml")
    assert check.problems == [] and len(said(check.warnings)) == 1


def test_a_recipe_that_names_the_empty_text_says_nothing(tmp_path):
    staged(tmp_path, [""])
    assert said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml").warnings) == []


def test_the_alerts_of_the_opening_hold_one_line_per_table(tmp_path):
    recipe = staged(tmp_path, [])
    orchestrator = DataOrchestrator(tmp_path, example_base=tmp_path)
    faults = []
    lines = quiet(empty_cell_lines, orchestrator, "w", recipe, lambda *a: faults.append(a))
    assert faults == [] and len(lines) == 1 and "The table 'T'" in lines[0]


def test_the_recipes_the_app_writes_name_the_empty_text():
    assert minimal_schema({"a": "String"})["null_values"] == [""]
    assert TableChoice.__dataclass_fields__["null_values"].default == ("",)


def test_tables_stored_before_this_change_are_not_served():
    assert ENGINE_CACHE_VERSION == "10"


# -- what the advice says: a session's own copy cannot be changed, and a column with its own list is named ---------------------

def test_the_warning_of_a_recipe_file_does_not_speak_of_sessions(tmp_path):
    staged(tmp_path, [])
    (line,) = said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml").warnings)
    assert "`null_values` of the table" in line and "session" not in line


def test_the_warning_of_a_session_copy_says_what_can_be_done(tmp_path):
    recipe = staged(tmp_path, [])
    (checked,) = said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml", session_copy=True).warnings)
    assert DataOrchestrator(tmp_path, copy_opener=CopyOpener(None)).runs_a_copy          # HOME's orchestrator: every recipe it reads is its own copy
    assert not DataOrchestrator(tmp_path).runs_a_copy
    view = DataOrchestrator(tmp_path, example_base=tmp_path)
    view.reads_a_copy = True
    (alert,) = quiet(empty_cell_lines, view, "w", recipe, lambda *a: None)
    for line in (checked, alert):
        assert line.endswith(SESSION_COPY_ADVICE) and "then start a new session" in line


def test_a_column_with_its_own_list_is_named_with_that_list(tmp_path):
    staged(tmp_path, [])
    recipe = minimal_recipe("own", schemas={"T": minimal_schema({"sample_id": "String", "note": "String", "country": {"type": "String", "null_values": ["NA"]}},
                                                                 label="t", null_values=[])})
    write_recipe(tmp_path / "own.yaml", recipe, data={"T": "d/t.tsv"})
    (line,) = said(quiet(check_data_analysis_recipe_data, tmp_path / "own.yaml").warnings)
    assert "`null_values` of the table and `null_values` of the column 'country' (it has its own list)" in line


def refused_table(tmp_path, field=None):
    (tmp_path / "n.tsv").write_text("sample_id\tn\ns1\t\n")
    return minimal_schema({"sample_id": "String", "n": field or {"type": "Int64"}}, label="t", null_values=[])


def test_the_refusal_names_the_list_of_the_column_that_has_its_own(tmp_path):
    with pytest.raises(IngestionError) as refused:
        quiet(ingest, tmp_path / "n.tsv", "T", refused_table(tmp_path, {"type": "Int64", "null_values": ["NA"]}))
    assert "`null_values` of the column 'n' (it has its own list)" in refused.value.tip and "of the table" not in refused.value.tip


@pytest.mark.parametrize("session_copy", [False, True])
def test_a_refused_upload_says_the_session_advice_only_for_a_session_copy(tmp_path, session_copy):
    result = quiet(check_file, tmp_path / "n.tsv", "n.tsv", {"T": refused_table(tmp_path)},
                  copy_advice=SESSION_COPY_ADVICE if session_copy else "")
    assert "empty cell" in result.error and (SESSION_COPY_ADVICE in result.error) is session_copy


@pytest.mark.parametrize("session_copy", [False, True])
def test_a_refused_read_of_the_data_check_says_the_session_advice_only_for_a_session_copy(tmp_path, session_copy):
    (tmp_path / "d").mkdir()
    schema = refused_table(tmp_path)
    (tmp_path / "n.tsv").rename(tmp_path / "d" / "t.tsv")
    write_recipe(tmp_path / "w.yaml", minimal_recipe("w", schemas={"T": schema}), data={"T": "d/t.tsv"})
    (problem,) = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml", session_copy=session_copy).problems
    assert (SESSION_COPY_ADVICE in problem.tip) is session_copy


def test_without_a_session_panel_the_warning_names_no_session(tmp_path):
    staged(tmp_path, [])
    (line,) = said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml", session_copy=True, session_panel=False).warnings)
    assert OWN_COPY_ADVICE in line and "session" not in line.lower() and "audit" not in line.lower()
