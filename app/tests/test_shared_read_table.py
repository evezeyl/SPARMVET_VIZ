"""The read of a source table lives in ONE place, `app/shared/build.py`, and HOME's orchestrator only says which file (D-1137; design round 2, section 1.2; slice BP-S8a).

What this tests, and what the design expects:
1. Identity: the orchestrator calls the shared functions themselves (`orchestrator.read_table is app.shared.build.read_table`, and the others), and no module of
   HOME (`app/modules`, `app/handlers`, `app/src`) defines one of the moved functions again or calls the ingestion's read, the full read check or the completion
   of the ids itself (read with `ast`): a copy back would give two reads that can differ.
2. The shared read works with no orchestrator and no session (BLUEPRINT's case): a `SourceFile` and a `locate` handed in give the same table as HOME's read of
   the same files, completion of the ids included.
3. The interface keeps HOME's half in HOME: the name in a message is the name handed in (`SourceFile.shown`), never the name of the file on disk; a table that
   takes part and has no file stops the completion with the plain reason that names it; a table that declares no entity id is not asked for its file by the
   repeated-ids check.
4. The memo: the same bytes are read in full once; changed bytes are read again; a file that is not UTF-8 is refused (D-1190) and the refusal is not kept.
The design expects all of them to hold; none depends on the structure being replaced (the old private methods of the orchestrator are not read).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shared_read_table.py -q

# @deps
# consumes: app/shared/build.py, app/modules/orchestrator.py, libs/utils/src/utils/id_completion.py, libs/ingestion/src/ingestion/ingestor.py
# doc: .claude/knowledge/decision_ledger.md (D-1137, D-0613, D-1190)
# @end_deps
"""
import ast
from pathlib import Path

import pytest

import app.modules.orchestrator as orchestrator_module
import app.shared.build as build
from app.shared.build import ReadMemo, SourceFile, duplicate_ids_of, id_report, read_plain, read_table
from app.tests.test_id_completion_in_the_app import quiet, world
from utils.errors import IngestionError

ROOT = Path(__file__).resolve().parents[2]
HOME_DIRS = ("app/modules", "app/handlers", "app/src")

# the functions that live in app/shared/build.py only
MOVED = ("read_plain", "read_table", "table_ids_as_read", "_validate_content", "_ids_of", "_ids_memo_key", "_completed", "_read_ids")
# the calls that are the read and the completion: only app/shared/build.py makes them (data_import_check reads an upload with `ingest_file`, its own check)
ONLY_IN_SHARED = ("ingest", "validate_read", "complete_table", "union_of")


def _home_files():
    for top in HOME_DIRS:
        yield from sorted((ROOT / top).rglob("*.py"))


def _called_name(node: ast.Call):
    func = node.func
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None


# -- 1. identity and no copy back -------------------------------------------------------------------

def test_the_orchestrator_calls_the_shared_read_itself():
    for name in ("read_plain", "read_table", "table_ids_as_read", "id_report", "duplicate_ids_of", "ReadMemo", "SourceFile"):
        assert getattr(orchestrator_module, name) is getattr(build, name), f"{name}: the orchestrator must use app.shared.build.{name}, not a copy"
    assert isinstance(orchestrator_module.DataOrchestrator(ROOT).read_memo, ReadMemo)


def test_no_home_module_defines_the_read_again_or_reads_and_completes_by_itself():
    found = []
    for path in _home_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        rel = path.relative_to(ROOT)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in MOVED:
                found.append(f"{rel}:{node.lineno} defines {node.name}")
            if isinstance(node, ast.Call) and _called_name(node) in ONLY_IN_SHARED:
                found.append(f"{rel}:{node.lineno} calls {_called_name(node)}")
            if isinstance(node, ast.ImportFrom) and node.module in ("ingestion.ingestor", "utils.id_completion"):
                for alias in node.names:
                    if alias.name in ONLY_IN_SHARED:
                        found.append(f"{rel}:{node.lineno} imports {alias.name}")
    assert not found, "the read of a source table is app/shared/build.py only:\n" + "\n".join(found)


def test_the_no_copy_back_check_can_fail(tmp_path):
    """The check above must see a copy: a planted HOME file that defines `read_table` and calls `ingest` is reported."""
    planted = "from ingestion.ingestor import ingest\n\ndef read_table(p, t, s):\n    return ingest(p, t, s)\n"
    tree = ast.parse(planted)
    names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)} & set(MOVED)
    calls = {_called_name(n) for n in ast.walk(tree) if isinstance(n, ast.Call)} & set(ONLY_IN_SHARED)
    assert names == {"read_table"} and calls == {"ingest"}


# -- 2. the shared read with no orchestrator --------------------------------------------------------

def _files_of(tmp_path, recipe):
    """{table: SourceFile} for the world of `test_id_completion_in_the_app.world`, the way BLUEPRINT would resolve them from its own list."""
    data = tmp_path / "data"
    out = {name: SourceFile(data / f"{name}.tsv", f"{name}.tsv") for name in recipe["data_schemas"]}
    if "metadata_schema" in recipe:
        out["metadata_schema"] = SourceFile(data / "meta.tsv", "meta.tsv")
    return out


def _schema(recipe, name):
    return recipe["metadata_schema"] if name == "metadata_schema" else recipe["data_schemas"][name]


def test_the_shared_read_with_a_locate_of_its_own_gives_homes_table(tmp_path):
    orchestrator, recipe = world(tmp_path, {"A": ["s1", "s2"], "B": ["s2", "s9"]}, metadata=["s1", "s2", "s3"])
    files = _files_of(tmp_path, recipe)
    memo = ReadMemo()

    def locate(table, schema):
        return files[table]

    for name in ("A", "B", "metadata_schema"):
        shared = quiet(read_table, files[name], name, _schema(recipe, name), recipe, locate, memo).collect()
        home = quiet(orchestrator._read_source, name, _schema(recipe, name), "w", recipe)[0].collect()
        assert shared.equals(home) and shared.columns == home.columns, name
    a = quiet(read_table, files["A"], "A", _schema(recipe, "A"), recipe, locate, memo).collect()
    assert a["sample_id"].to_list() == ["s1", "s2", "s3", "s9"], "A gets the ids of the metadata and of B it lacks"
    plain = quiet(read_plain, files["A"], "A", _schema(recipe, "A"), memo).collect()
    assert plain["sample_id"].to_list() == ["s1", "s2"], "the plain read adds nothing"
    assert quiet(id_report, recipe, locate, memo).as_dict() == quiet(orchestrator.id_report, "w", recipe).as_dict()


# -- 3. HOME's half stays HOME's --------------------------------------------------------------------

def test_a_message_names_the_file_handed_in_not_the_name_on_disk(tmp_path):
    (tmp_path / "3f2a9c1e0b7d.tsv").write_text("wrong_header\tv\ns1\t1\n")
    _, recipe = world(tmp_path, {"A": ["s1"]})
    with pytest.raises(IngestionError) as error:
        quiet(read_plain, SourceFile(tmp_path / "3f2a9c1e0b7d.tsv", "my_results.tsv"), "A", _schema(recipe, "A"), ReadMemo())
    assert "my_results.tsv" in str(error.value)


def test_a_table_that_takes_part_and_has_no_file_stops_the_completion_naming_it(tmp_path):
    _, recipe = world(tmp_path, {"A": ["s1"], "B": ["s2"]})
    files = _files_of(tmp_path, recipe)

    def locate(table, schema):
        if table == "B":
            raise IngestionError("The table 'B' has no data file in this session yet.")
        return files[table]

    with pytest.raises(IngestionError, match=r"The ids of the table 'B' could not be read.*no data file in this session"):
        quiet(read_table, files["A"], "A", _schema(recipe, "A"), recipe, locate, ReadMemo())


def test_the_repeated_ids_check_asks_no_file_of_a_table_with_no_entity_id(tmp_path):
    _, recipe = world(tmp_path, {"A": ["s1", "s1"]})
    asked = []

    def locate(table, schema):
        asked.append(table)
        return _files_of(tmp_path, recipe)[table]

    no_id = {k: v for k, v in _schema(recipe, "A").items() if k != "completion"}
    no_id["input_fields"] = {k: {kk: vv for kk, vv in f.items() if kk != "is_entity_id"} for k, f in no_id["input_fields"].items()}
    assert duplicate_ids_of("A", no_id, locate, ReadMemo()) == [] and asked == []
    repeated = quiet(duplicate_ids_of, "A", _schema(recipe, "A"), locate, ReadMemo())
    assert asked == ["A"] and [d.id for d in repeated] == ["s1"]


# -- 4. the memo ------------------------------------------------------------------------------------

def test_the_same_bytes_are_read_in_full_once_and_changed_bytes_again(tmp_path, monkeypatch):
    _, recipe = world(tmp_path, {"A": ["s1"]})
    file = _files_of(tmp_path, recipe)["A"]
    calls = []
    real = build.validate_read
    monkeypatch.setattr(build, "validate_read", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    memo = ReadMemo()
    for _ in range(3):
        quiet(read_plain, file, "A", _schema(recipe, "A"), memo)
    assert len(calls) == 1
    file.path.write_text("sample_id\tv\ns7\t0\n")
    assert quiet(read_plain, file, "A", _schema(recipe, "A"), memo).collect()["sample_id"].to_list() == ["s7"]
    assert len(calls) == 2


def test_a_file_that_is_not_utf8_is_refused_naming_the_file_and_the_refusal_is_not_kept(tmp_path):
    _, recipe = world(tmp_path, {"A": ["s1"]})
    file = _files_of(tmp_path, recipe)["A"]
    file.path.write_bytes("sample_id\tv\nG\xf8teborg\t1\n".encode("latin-1"))
    memo = ReadMemo()
    for _ in range(2):
        with pytest.raises(IngestionError, match=r"not UTF-8"):
            quiet(read_plain, file, "A", _schema(recipe, "A"), memo)
    assert not memo.read_ok
