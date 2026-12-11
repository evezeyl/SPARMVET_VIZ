"""One function finds the file of a dataset, for reading AND for hashing (SOURCE-LOOKUP-ONE-1), and a recipe
imported from a bundle finds its data by dataset id in the folder of its own import (IMPORT-PATH-1).

W5 (D-0967, D-0968): the recipe names no data file. Where there are no sessions (a script, a test of the engine) the file of a table is the one
the example-data file of the recipe lists (`<recipe id>.data.yaml`, D-1022); nothing else is ever read in its place: not a file named after the table
id in a data folder (`raw_data/<id>.tsv`), not a path of the recipe (it has none). In HOME (a view with sessions) only the session's copies are read.

Each candidate file holds different rows, so the test can tell WHICH file was read. The file that is read must be the
file that the data hash covers (`get_source_files`).

Mutation index (each made once by hand, the named test failed, then restored):
  L1  `locate_dataset_file` falls back on `<data folder>/<id>.tsv` again      -> test_a_file_named_after_the_table_is_never_read_in_its_place
  L2  the example-data file is read in a view with sessions                   -> test_a_view_with_sessions_never_reads_the_example_data_file_itself

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_dataset_lookup_one.py -q
"""
import os
from pathlib import Path

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe
from app.modules.orchestrator import DataOrchestrator, NoDataFile, NoSessionFile
from app.modules.session_manager import SessionManager
from utils.errors import IngestionError


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _tsv(path: Path, marker: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"sample_id\n{marker}\n")
    return path


def _listing(recipes_dir: Path, recipe_id: str, files: dict) -> Path:
    """The example-data file of a recipe: {table: path, relative to the project, the folder above the recipes folder}; it is written relative to the recipe's folder (D-1148)."""
    listing = recipes_dir / f"{recipe_id}.data.yaml"
    listing.write_text(f"recipe_id: {recipe_id}\ntables:\n" + "".join(f"  {t}: {{path: {os.path.relpath(recipes_dir.parent / p, recipes_dir)}}}\n" for t, p in files.items()))
    return listing


def _recipe(recipes_dir: Path, recipe_id: str = "tiny") -> Path:
    recipes_dir.mkdir(parents=True, exist_ok=True)
    entry = recipes_dir / f"{recipe_id}.yaml"
    entry.write_text(f"""id: {recipe_id}
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
    tier1: {{steps: []}}
    tier2: {{steps: []}}
joins:
  C:
    ingredients:
      - dataset_id: T
    tier1: {{steps: []}}
    tier2: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: C
        mapping: {{x: sample_id}}
        layers:
          - name: geom_bar
            params: {{}}
""")
    return entry


def _read(orch: DataOrchestrator, recipes_dir: Path, recipe_id: str = "tiny") -> str:
    """The marker of the file that the engine reads for dataset T of the recipe."""
    raw = load_data_analysis_recipe(recipes_dir / f"{recipe_id}.yaml").raw
    frame = orch.prepare_ingredient("T", raw["data_schemas"]["T"], recipe_id=recipe_id, recipe=raw)
    return frame.collect()["sample_id"].to_list()[0]


def _hashed_marker(orch: DataOrchestrator, recipe_id: str = "tiny") -> str:
    files = orch.get_source_files(recipe_id)
    return files["T"].read_text().splitlines()[1]


# --- the file the example-data file lists is read and hashed; nothing else ----------------------------------------

def test_the_file_the_example_data_file_lists_is_read_and_hashed(tmp_path):
    _tsv(tmp_path / "elsewhere" / "T.tsv", "listed")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "elsewhere/T.tsv"})
    orch = DataOrchestrator(recipes, example_base=tmp_path)
    assert _read(orch, recipes) == _hashed_marker(orch) == "listed"


def test_a_file_named_after_the_table_is_never_read_in_its_place(tmp_path):
    """D-0968: no hidden fallback. A `T.tsv` in the data folder (the old `raw_data/<id>.tsv`) and next to the recipe is never read: with no
    example-data file the table has NO file, it is named, and nothing is hashed."""
    _tsv(tmp_path / "raw" / "T.tsv", "from_raw_data")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _tsv(recipes / "T.tsv", "next_to_the_recipe")
    orch = DataOrchestrator(recipes, example_base=tmp_path / "raw")
    assert orch.get_source_files("tiny") == {}
    with pytest.raises(NoDataFile) as e:
        _read(orch, recipes)
    assert "'T'" in str(e.value) and "tiny.data.yaml" in str(e.value)


def test_a_listed_file_that_is_not_there_is_named_and_nothing_else_is_read(tmp_path):
    _tsv(tmp_path / "T.tsv", "would_be_wrong")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "gone/T.tsv"})
    orch = DataOrchestrator(recipes, example_base=tmp_path)
    assert orch.get_source_files("tiny") == {}
    with pytest.raises(NoDataFile) as e:
        _read(orch, recipes)
    assert "gone/T.tsv" in str(e.value)


def test_a_table_the_example_data_file_does_not_list_has_no_file(tmp_path):
    _tsv(tmp_path / "other.tsv", "x")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"Other": "other.tsv"})
    orch = DataOrchestrator(recipes, example_base=tmp_path)
    with pytest.raises(NoDataFile, match="lists no file for it"):
        _read(orch, recipes)


def test_a_listed_parquet_is_read_and_hashed(tmp_path):
    import polars as pl
    pl.DataFrame({"sample_id": ["from_parquet"]}).write_parquet(tmp_path / "T.parquet")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "T.parquet"})
    orch = DataOrchestrator(recipes, example_base=tmp_path)
    assert _read(orch, recipes) == "from_parquet"
    assert orch.get_source_files("tiny")["T"] == tmp_path / "T.parquet"


def test_a_view_with_sessions_never_reads_the_example_data_file_itself(tmp_path):
    """In HOME (an orchestrator with a copy opener) a template is read only from the session: the listed file is copied in by "Continue", never read
    in place (W4b, W5, D-0968)."""
    _tsv(tmp_path / "T.tsv", "listed")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "T.tsv"})

    class _Run:
        session_id = ""

        def ensure(self):
            return recipes / "tiny.yaml"

    orch = DataOrchestrator(recipes, example_base=tmp_path, copy_opener=lambda view, rid: _Run())
    assert orch.reads_only_session("tiny") is True
    assert orch.get_source_files("tiny") == {}
    with pytest.raises(NoSessionFile):
        _read(orch, recipes)


# --- a recipe imported from a bundle: its own data folder -------------------------------------------------------

def test_an_imported_recipe_reads_and_hashes_its_own_folder(tmp_path):
    """Even with an example-data file next to it that lists another file."""
    _tsv(tmp_path / "exporter_machine" / "T.tsv", "from_example_data")
    imports = tmp_path / "user" / "_imports"
    _tsv(imports / "tiny" / "data" / "T.tsv", "from_import")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "exporter_machine/T.tsv"})
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=imports)
    assert _read(orch, recipes) == _hashed_marker(orch) == "from_import"


def test_an_imported_recipe_with_a_missing_data_file_fails_and_never_reads_another_file(tmp_path):
    _tsv(tmp_path / "raw" / "T.tsv", "from_raw_data")
    imports = tmp_path / "user" / "_imports"
    (imports / "tiny" / "data").mkdir(parents=True)          # the import exists, its data file does not
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=imports)
    assert orch.get_source_files("tiny") == {}
    with pytest.raises(IngestionError) as e:
        _read(orch, recipes)
    assert "_imports" in str(e.value) or "import" in str(e.value).lower()


def test_two_imports_keep_separate_data_with_the_same_dataset_id(tmp_path):
    imports = tmp_path / "user" / "_imports"
    _tsv(imports / "tiny_a" / "data" / "T.tsv", "first")
    _tsv(imports / "tiny_b" / "data" / "T.tsv", "second")
    (tmp_path / "raw").mkdir()
    recipes = tmp_path / "recipes"
    _recipe(recipes, "tiny_a")
    _recipe(recipes, "tiny_b")
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=imports)
    assert _read(orch, recipes, "tiny_a") == _hashed_marker(orch, "tiny_a") == "first"
    assert _read(orch, recipes, "tiny_b") == _hashed_marker(orch, "tiny_b") == "second"


def test_a_recipe_without_an_import_folder_is_unchanged_by_the_imports_setting(tmp_path):
    _tsv(tmp_path / "data" / "T.tsv", "from_example_data")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": "data/T.tsv"})
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=tmp_path / "user" / "_imports")
    assert _read(orch, recipes) == _hashed_marker(orch) == "from_example_data"


def test_the_keys_of_an_imported_recipe_cover_the_files_it_reads(tmp_path):
    imports = tmp_path / "user" / "_imports"
    f = _tsv(imports / "tiny" / "data" / "T.tsv", "one")
    _tsv(tmp_path / "raw" / "T.tsv", "raw")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=imports)
    before = orch.compute_data_analysis_recipe_keys("tiny")
    assert before.data_batch_hash == SessionManager.compute_data_batch_hash({"T": f})
    f.write_text("sample_id\ntwo\n")
    after = orch.compute_data_analysis_recipe_keys("tiny")
    assert after.tier1_key_of("T") != before.tier1_key_of("T")
    # a change of a file that is not read changes nothing
    (tmp_path / "raw" / "T.tsv").write_text("sample_id\nchanged\n")
    assert orch.compute_data_analysis_recipe_keys("tiny").tier1_key_of("T") == after.tier1_key_of("T")


def test_materialize_tier1_of_an_imported_recipe_holds_the_import_rows(tmp_path):
    imports = tmp_path / "user" / "_imports"
    _tsv(imports / "tiny" / "data" / "T.tsv", "imported_row")
    _tsv(tmp_path / "raw" / "T.tsv", "raw_row")
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    orch = DataOrchestrator(recipes, example_base=tmp_path, imports_dir=imports)
    lf = orch.materialize_tier1("tiny", "C", tmp_path / "user" / "C.parquet")
    assert lf.collect()["sample_id"].to_list() == ["imported_row"]


def test_the_validator_checks_the_import_file_not_the_exporters_original(tmp_path):
    """The data check of an imported recipe reads the import's own copy: one value differs from the original
    that is still on the machine, and the problem found proves WHICH file was read."""
    from app.modules.home_data_check import validate_data_analysis_recipe_data
    original = _tsv(tmp_path / "exporter_machine" / "T.tsv", "ok")
    (tmp_path / "raw").mkdir()
    imports = tmp_path / "user" / "_imports"
    own = imports / "tiny" / "data" / "T.tsv"
    own.parent.mkdir(parents=True)
    own.write_text("other_column\nx\n")      # the import's copy lacks the declared column sample_id
    recipes = tmp_path / "recipes"
    _recipe(recipes)
    _listing(recipes, "tiny", {"T": str(original.relative_to(tmp_path))})
    problems = validate_data_analysis_recipe_data(recipes / "tiny.yaml", imports_dir=imports)
    assert any("sample_id" in p.problem for p in problems), problems
    own.write_text("sample_id\nok\n")
    assert validate_data_analysis_recipe_data(recipes / "tiny.yaml", imports_dir=imports) == []
