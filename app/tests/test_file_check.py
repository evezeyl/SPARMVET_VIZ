"""The shared file check (slice TL6; D-1137, D-1162; design round 4, 2.2 and 7): HOME's Data Import and TEST_LAB use ONE definition of "this file can be the data of this table".

What is tested, and why each test can fail:
- the identity: HOME's `_check_one` calls `app.shared.file_check.check_file` (the very function, read from the module), and `data_import_check` has no copy of the rule left
  (it imports neither the ingestion's read nor a format rule);
- the differential test of section 7: both routes, `check_file` as TEST_LAB calls it and `check_candidates` as HOME's Data Import calls it, give the same verdict, the
  same kind and the same words on the fixtures (a good file, a wrong header, `2023.0` in a whole-number column, a short row, a repeated metadata id, UTF-16, Windows-1252),
  with TEST_LAB offered and not offered;
- HOME does not change: `data_import_verdicts.record()` (338 verdicts: every shipped data file, every Gallery example, the encoding and fault fixtures, the metadata and
  the metadata update) equals the recording made BEFORE the move (`golden/data_import_verdicts.json`);
- `check_file` itself: its order (format, the caller's `before_read`, the read, the repeated metadata id, the caller's `after_read`, the other tables), the words of each
  refusal, TEST_LAB in the way out of a file that is not UTF-8 only, no hook called after an earlier refusal, a call without tables.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_file_check.py -q
"""
import ast
import contextlib
import io
import json
from pathlib import Path

import pytest

from app.modules import data_import_check
from app.modules.data_import_check import Candidate, check_candidates
from app.shared import file_check
from app.shared.file_check import FileCheck, check_file, table_kind
from app.tests import data_import_verdicts
from app.tests import test_metadata_duplicate_ids as dup
from app.tests.test_data_import_check import T_OWN, U_OK, World
from app.modules.orchestrator import DataOrchestrator
from utils.table_keys import clear_data_analysis_recipe_cache

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "app" / "tests" / "golden" / "data_import_verdicts.json"
CP1252 = "Sample ID\tCountry\tYear\ns1\tNorge\t2020\ns2\tTromsø\t2021\n".encode("cp1252")


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def quiet(function, *args, **kwargs):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*args, **kwargs)


# -- the identity: one rule, by construction -------------------------------------------------------------------------------------------------------------

def test_home_check_one_calls_the_shared_check_file(tmp_path, monkeypatch):
    world = World(tmp_path)
    seen = []
    real = file_check.check_file

    def spy(path, shown_name, tables, **kwargs):
        seen.append((Path(path), shown_name, list(tables), sorted(kwargs)))
        return real(path, shown_name, tables, **kwargs)

    assert data_import_check.check_file is file_check.check_file, "HOME imports the shared function itself, not a copy or an alias"
    monkeypatch.setattr(data_import_check, "check_file", spy)
    candidate = world.upload("T.tsv", T_OWN, "T")
    (verdict,) = quiet(check_candidates, world.orch, "tiny", [candidate])
    assert verdict.ok and seen == [(candidate.tmp_path, "T.tsv", ["T"], ["after_read", "before_read", "session_copy", "test_lab_offered"])]


def test_home_has_no_copy_of_the_rule_left():
    """Read with `ast`: `data_import_check` imports neither the ingestion's read nor an error type of the rule, and defines none of the moved functions."""
    tree = ast.parse((ROOT / "app" / "modules" / "data_import_check.py").read_text(encoding="utf-8"))
    imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    defined = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert "ingestion.ingestor" not in imported and "app.shared.file_check" in imported
    assert not defined & {"table_kind", "_format_refusal", "_reason", "_split", "_repeated_metadata_ids", "_say"}, defined


# -- the differential test of section 7: TEST_LAB's route and HOME's route say the same ------------------------------------------------------------------

CASES = [
    ("a good file", T_OWN, "T", True),
    ("a wrong header", "Sample ID\tCountry\nS1\tNO\n", "T", False),
    ("the slugs for headers", "sample_id\tcountry\tyear\ns1\tNO\t2020\n", "T", False),
    ("2023.0 in a whole-number column", "Sample ID\tCountry\tYear\ns1\tNO\t2023.0\n", "T", False),
    ("a short row", "Sample ID\tCountry\tYear\ns1\tNO\t2020\ns2\tSE\n", "T", False),
    ("a long row", "Sample ID\tCountry\tYear\ns1\tNO\t2020\ts2\textra\n", "T", False),
    ("UTF-16", T_OWN.encode("utf-16"), "T", False),
    ("Windows-1252", CP1252, "T", False),
    ("a comma-separated name", T_OWN, "T", False),
]


@pytest.mark.parametrize("offered", [False, True], ids=["test_lab_off", "test_lab_on"])
def test_both_routes_give_the_same_verdict_on_the_fixtures(tmp_path, offered):
    world = World(tmp_path)
    schemas = world.orch.dataset_schemas("tiny")
    for label, content, table, accepted in CASES:
        name = "T.csv" if label == "a comma-separated name" else "T.tsv"
        candidate = world.upload(name, content, table)
        home = quiet(check_candidates, world.orch, "tiny", [candidate], offered)[0]
        shared = quiet(check_file, candidate.tmp_path, name, {table: schemas[table]}, test_lab_offered=offered)
        assert (home.ok, home.kind, home.error) == (shared.ok, shared.kind, shared.error), label
        assert home.ok == accepted, (label, home.error)
        assert accepted or home.error, label


def test_both_routes_give_the_same_verdict_on_a_repeated_metadata_id(tmp_path):
    path, _ = dup.make(tmp_path, "sample_id\tyear\ns1\t1\n")
    orchestrator = DataOrchestrator(tmp_path, example_base=tmp_path / "data")
    schemas = orchestrator.dataset_schemas("w")
    upload = tmp_path / "up.tsv"
    for text, accepted in (("sample_id\tyear\ns1\t2\n", True), ("sample_id\tyear\ns1\t1\ns1\t2\n", False)):
        upload.write_text(text)
        home = quiet(check_candidates, orchestrator, "w", [Candidate("meta.tsv", upload, "metadata_schema")])[0]
        shared = quiet(check_file, upload, "meta.tsv", {"metadata_schema": schemas["metadata_schema"]})
        assert (home.ok, home.kind) == (shared.ok, shared.kind) and home.ok == accepted
        # D-1911: HOME names the refused metadata file in the shared check's reason, which already speaks of the metadata file (this recipe has no guide to point to)
        assert accepted or shared.error.startswith("The metadata file has ")
        assert home.error == ("" if accepted else shared.error.replace("The metadata file ", "The metadata file 'meta.tsv' ", 1))
    assert "'s1' on lines 2, 3 (the rows differ in: year)" in shared.error


def test_the_rules_of_a_session_are_homes_only_and_say_so(tmp_path):
    """Design 7: TEST_LAB does not check what depends on a HOME session. A metadata file with an id the session does not have is a refusal of HOME's update rule (S7); the
    shared check, which knows no session, accepts the same file."""
    dup.make(tmp_path, "sample_id\tyear\ns1\t1\n")
    orchestrator = DataOrchestrator(tmp_path, example_base=tmp_path / "data")
    upload = tmp_path / "up.tsv"
    upload.write_text("sample_id\tyear\ns1\t1\ns2\t2\n")
    home = quiet(check_candidates, orchestrator, "w", [Candidate("meta.tsv", upload, "metadata_schema")])[0]
    shared = quiet(check_file, upload, "meta.tsv", {"metadata_schema": orchestrator.dataset_schemas("w")["metadata_schema"]})
    assert not home.ok and "'s2'" in home.error and shared.ok


def test_both_routes_name_the_other_table_that_reads_the_file(tmp_path):
    world = World(tmp_path, shared=True)
    schemas = world.orch.dataset_schemas("tiny")
    candidate = world.upload("U.tsv", U_OK, "U")
    home = quiet(check_candidates, world.orch, "tiny", [candidate])[0]
    shared = quiet(check_file, candidate.tmp_path, "U.tsv", {"U": schemas["U"], "S": schemas["S"]})
    assert not home.ok and (home.kind, home.error) == (shared.kind, shared.error)
    assert "also the data file of the table 'S'" in shared.error and home.shared == ()


# -- HOME does not change: the verdicts before the move are the verdicts now ------------------------------------------------------------------------------

def test_the_verdicts_of_data_import_are_those_recorded_before_the_move():
    recorded = json.loads(GOLDEN.read_text(encoding="utf-8"))
    differences = data_import_verdicts.compare(recorded, data_import_verdicts.record())
    assert not differences, "\n".join(differences[:5])


def test_the_recording_can_fail():
    """The comparison names a changed word, a case that went missing and a new case; the golden file covers the shipped data and the fixtures."""
    recorded = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert len(recorded) >= 300 and {k.split(":")[0] for k in recorded} == {"shipped", "gallery", "fixture", "metadata", "update"}
    assert any(v["ok"] for v in recorded.values()) and any(not v["ok"] for v in recorded.values())
    key = next(k for k, v in recorded.items() if not v["ok"])
    changed = {**recorded, key: {**recorded[key], "error": recorded[key]["error"] + " ."}}
    assert data_import_verdicts.compare(recorded, changed)[0].startswith(f"differs: {key}")
    assert data_import_verdicts.compare(recorded, {k: v for k, v in recorded.items() if k != key}) == [f"missing now: {key}"]
    assert data_import_verdicts.compare({k: v for k, v in recorded.items() if k != key}, recorded) == [f"new now: {key}"]


# -- check_file itself ------------------------------------------------------------------------------------------------------------------------------------

def schema_of(world, table):
    return world.orch.dataset_schemas("tiny")[table]


def test_check_file_needs_a_table(tmp_path):
    with pytest.raises(ValueError, match="at least one table"):
        check_file(tmp_path / "x.tsv", "x.tsv", {})


def test_a_schema_with_no_source_type_has_no_format_and_no_hook_runs(tmp_path):
    called = []
    result = check_file(tmp_path / "T.tsv", "T.tsv", {"T": {"input_fields": {}}}, before_read=lambda kind: called.append(kind), after_read=lambda read: called.append(read))
    assert result == FileCheck("", result.error) and "does not say the format of the dataset 'T'" in result.error and not called
    assert table_kind({"source": {"type": "local_tsv"}}) == "tsv" and table_kind({"source": {"type": "nope"}}) == "" and table_kind(None) == ""


def test_the_format_is_judged_by_the_name_and_before_the_file_is_read(tmp_path):
    world = World(tmp_path)
    missing = tmp_path / "does_not_exist.csv"          # never opened: the name alone refuses it
    result = check_file(missing, "T.csv", {"T": schema_of(world, "T")})
    assert not result.ok and result.kind == "tsv" and "comma-separated" in result.error and "Convert it to a tab-separated file" in result.error
    parquet = check_file(missing, "T.parquet", {"T": schema_of(world, "T")})
    assert "Parquet file" in parquet.error and "tab-separated" in parquet.error


def test_the_hooks_run_in_the_order_of_homes_check_and_stop_at_the_first_refusal(tmp_path):
    world = World(tmp_path)
    good = world.upload("T.tsv", T_OWN, "T").tmp_path
    bad = world.upload("T.tsv", "Sample ID\tCountry\nS1\tNO\n", "T").tmp_path
    order = []

    def before(kind):
        order.append(("before", kind))

    def after(read):
        order.append(("after", sorted(read.collect_schema().names())))

    assert check_file(good, "T.tsv", {"T": schema_of(world, "T")}, before_read=before, after_read=after).ok
    assert order == [("before", "tsv"), ("after", ["country", "sample_id", "year"])]
    order.clear()
    refused = check_file(bad, "T.tsv", {"T": schema_of(world, "T")}, before_read=before, after_read=after)
    assert not refused.ok and order == [("before", "tsv")], "after_read is never called for a file the ingestion refused"
    order.clear()
    early = check_file(bad, "T.tsv", {"T": schema_of(world, "T")}, before_read=lambda kind: "stop here", after_read=after)
    assert early == FileCheck("tsv", "stop here") and order == [], "a refusal of before_read comes before the read: the file is not read"
    late = check_file(good, "T.tsv", {"T": schema_of(world, "T"), "U": schema_of(world, "U")}, after_read=lambda read: "the caller says no")
    assert late == FileCheck("tsv", "the caller says no"), "the caller's refusal comes before the other tables are read (U would also refuse this file)"


def test_test_lab_is_named_only_for_a_file_that_is_not_utf8(tmp_path):
    world = World(tmp_path)
    cp = world.upload("T.tsv", CP1252, "T").tmp_path
    off, on = (check_file(cp, "T.tsv", {"T": schema_of(world, "T")}, test_lab_offered=flag) for flag in (False, True))
    assert "Test Lab" not in off.error and off.error.partition(file_check.SEPARATOR)[2] != file_check.TEST_LAB_WAY_OUT
    assert on.error.partition(file_check.SEPARATOR)[2] == file_check.TEST_LAB_WAY_OUT + file_check.UTF8_GUIDE_POINTER and on.error.partition(file_check.SEPARATOR)[0] == off.error.partition(file_check.SEPARATOR)[0]
    wrong = world.upload("T.tsv", "Sample ID\tCountry\nS1\tNO\n", "T").tmp_path
    for flag in (False, True):
        refused = check_file(wrong, "T.tsv", {"T": schema_of(world, "T")}, test_lab_offered=flag)
        assert file_check.HEADERS_WAY_OUT in refused.error and "Test Lab" not in refused.error


@pytest.mark.parametrize("name", ["T.csv", "T.xlsx", "T.xls"])
def test_a_csv_or_excel_file_names_the_test_lab_tool_that_converts_it(tmp_path, name):
    world = World(tmp_path)
    off, on = (check_file(tmp_path / name, name, {"T": schema_of(world, "T")}, test_lab_offered=flag) for flag in (False, True))
    assert "Test Lab" not in off.error
    assert on.error == off.error + file_check.TEST_LAB_CONVERT_POINTER


def test_only_the_metadata_table_is_judged_for_a_repeated_id(tmp_path):
    path, _ = dup.make(tmp_path, "sample_id\tyear\ns1\t1\n", data_text="sample_id\tyear\ns1\t1\ns1\t2\n")
    schemas = DataOrchestrator(tmp_path, example_base=tmp_path / "data").dataset_schemas("w")
    repeated = tmp_path / "repeated.tsv"
    repeated.write_text("sample_id\tyear\ns1\t1\ns1\t2\n")
    assert check_file(repeated, "a.tsv", {"A": schemas["A"]}).ok, "a repeat in a data table is not this check's business"
    refused = check_file(repeated, "meta.tsv", {"metadata_schema": schemas["metadata_schema"]})
    assert not refused.ok and "appear more than once" in refused.error and file_check.SEPARATOR in refused.error
    twin = check_file(repeated, "meta.tsv", {"A": schemas["A"], "metadata_schema": schemas["metadata_schema"]})
    assert not twin.ok and "appear more than once" in twin.error, "the metadata is judged also when it is a table that shares the file"


def test_a_utf8_file_with_a_byte_order_mark_is_accepted_and_its_first_column_is_clean(tmp_path):
    """The user guide `save_as_utf8_windows.qmd` says UTF-8 with a BOM also works: pin it."""
    f = tmp_path / "bom.tsv"
    f.write_bytes(b"\xef\xbb\xbf" + "sample_id\tcountry\nS1\tNorgeæøå\n".encode("utf-8"))
    schema = {"null_values": [], "strip": True, "source": {"type": "local_tsv"},
              "input_fields": {"sample_id": {"type": "String"}, "country": {"type": "String"}}}
    assert check_file(f, "bom.tsv", {"S": schema}) == FileCheck("tsv", "")
    wrong = {**schema, "input_fields": {"\ufeffsample_id": {"type": "String"}, "country": {"type": "String"}}}
    assert not check_file(f, "bom.tsv", {"S": wrong}).ok        # a column name that carries the mark does not match
