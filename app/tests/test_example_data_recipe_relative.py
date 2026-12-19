"""HOME reads the paths of an example-data file from the recipe's own folder (slice BP-S15a; D-1148, D-1156; spec check PA01).

What the design expects (each point is a test below; stated before the run, D-0561):
- the paths of a template's example-data file start at the folder of the recipe (D-1148) and may go up with `..`, be absolute or start with `~`; where they END must be an allowed
  folder (D-1596, which replaces D-1225 in part: the project folder, the folders of the deployment's `locations`, the folder of the pipeline data file; the tests below hand
  the allowed folders in as the app does); the shipped data stays in `testing/data`;
- the shipped example-data files were rewritten to recipe-relative paths that point to the SAME files: the absolute path of every listed file is the one it had before the
  change (`app/tests/golden/example_data_resolved.json`, recorded from the project-root-relative files before the change; compared through the reader and through HOME's
  orchestrator);
- a recipe folder that moves together with its data (a copy of the project tree somewhere else) still finds its data through its `../` paths; moved alone it names the
  missing file and waits (D-0764);
- a path that ends in an allowed folder is used (`..`, absolute, `~`, a link); one that ends outside is refused for its table only, with one plain line that names it (D-1596; the
  full cases are in `libs/utils/tests/test_data_folders.py` and `app/tests/test_data_path_limit.py`); a web address is refused for its table only, in plain words (D-1225);
- the origin recorded for a copy of an example file is a path from the PROJECT ROOT (`original_path`) when the file is inside it, so it names the file whatever folder the recipe is in;
- a pipeline's data file (D-1148 does not name it) keeps its paths relative to the project root.

Mutation index (each was made once and the named test failed; the report of BP-S15a lists the runs, tmpAI/reports/bp_s15a_builder.md):
  R1 `read_example_data` resolves a path against the project root, as before D-1148      -> test_every_shipped_example_data_file_resolves_to_the_same_files_as_before
  R2 the URL check is removed from `shape_problems`                                       -> test_a_url_is_refused_and_a_path_outside_the_project_is_used
  R3 `copy_listed` records the path as written (`../data/...`) instead of from the root   -> test_a_copy_records_its_original_path_from_the_project_root
  R4 the pipeline data file is read from its own folder                                    -> test_the_pipeline_data_file_keeps_its_paths_relative_to_the_project_root

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_example_data_recipe_relative.py -q
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest
import yaml

from app.modules import example_data_use as edu
from app.modules.orchestrator import DataOrchestrator
from utils.example_data import example_data_file_of, read_example_data

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = Path(__file__).resolve().parent / "golden" / "example_data_resolved.json"
SEARCHED = ("testing", "app", "libs", "assets", "config")


def _example_data_files() -> list[Path]:
    found = []
    for folder in SEARCHED:
        found += [p for p in (ROOT / folder).rglob("*.data.yaml") if "node_modules" not in p.parts]
    return sorted(found)


def _project_relative(path: Path) -> str:
    return os.path.relpath(os.path.realpath(path), os.path.realpath(ROOT))


def test_the_golden_record_lists_every_example_data_file_of_the_project():
    """A new example-data file must be added to the record (and so be checked), a removed one must leave it."""
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert sorted(golden) == sorted(_project_relative(p) for p in _example_data_files())


def test_every_shipped_example_data_file_resolves_to_the_same_files_as_before(monkeypatch):
    """The record was made from the files as they were before D-1148 (paths relative to the project root, resolved against it): every table of every file still resolves to
    the same file, now through the folder of the recipe."""
    monkeypatch.chdir(ROOT)      # `from_project` is from the folder the app runs from
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    checked = 0
    for rel, record in golden.items():
        file = ROOT / rel
        read = read_example_data(file, record["recipe_id"], None)
        assert not read.problems, (rel, read.problems)
        assert set(read.entries) == set(record["tables"]), rel
        for table, expected in record["tables"].items():
            entry = read.entries[table]
            assert entry.usable, (rel, table, entry.problem)
            assert os.path.realpath(entry.path) == os.path.realpath(ROOT / expected), (rel, table, entry.path, expected)
            assert entry.from_project == expected, (rel, table)
            checked += 1
    assert checked == 111


def test_home_orchestrator_finds_the_same_files_for_the_shipped_templates(monkeypatch):
    """The same record, through the code HOME uses (`DataOrchestrator.locate_dataset_file`, with the orchestrator's own example-data reader and no `example_base`)."""
    monkeypatch.chdir(ROOT)      # the project folder is the folder the app runs from
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    done = 0
    for rel, record in golden.items():
        file = ROOT / rel
        recipe = file.with_name(file.name[: -len(".data.yaml")] + ".yaml")
        if not recipe.is_file() or record["recipe_id"] != recipe.stem:
            continue      # a test fixture whose recipe is made by its test, not shipped next to the file
        view = DataOrchestrator(file.parent)
        for table, expected in record["tables"].items():
            found = view.locate_dataset_file(record["recipe_id"], table, {})
            assert found is not None and os.path.realpath(found) == os.path.realpath(ROOT / expected), (rel, table, found, expected)
            done += 1
    assert done >= 40


def _world(base: Path, with_pyproject: bool = True) -> Path:
    """A small project: `recipes/tpl.yaml` with its example-data file naming `../data/a.tsv`; returns the project folder."""
    base.mkdir(parents=True, exist_ok=True)
    if with_pyproject:
        (base / "pyproject.toml").write_text("[project]\nname = 'x'\n", encoding="utf-8")
    (base / "recipes").mkdir()
    (base / "data").mkdir()
    (base / "data" / "a.tsv").write_text("sample_id\tv\n1\t2\n", encoding="utf-8")
    (base / "recipes" / "tpl.yaml").write_text("id: tpl\n", encoding="utf-8")
    example_data_file_of(base / "recipes" / "tpl.yaml").write_text("recipe_id: tpl\ntables:\n  A:\n    path: ../data/a.tsv\n    comment: made for the test\n", encoding="utf-8")
    return base


def test_a_recipe_folder_moved_with_its_data_still_finds_its_data(tmp_path):
    project = _world(tmp_path / "one")
    moved = tmp_path / "somewhere" / "else" / "two"
    shutil.copytree(project, moved)
    shutil.rmtree(project)
    found = DataOrchestrator(moved / "recipes", allowed_data_folders=(moved,)).locate_dataset_file("tpl", "A", {})
    assert found is not None and os.path.realpath(found) == os.path.realpath(moved / "data" / "a.tsv")


def test_a_recipe_folder_moved_alone_names_the_file_that_is_not_there(tmp_path):
    project = _world(tmp_path / "one")
    alone = tmp_path / "lonely" / "recipes"
    alone.parent.mkdir()
    shutil.copytree(project / "recipes", alone)
    (alone.parent / "pyproject.toml").write_text("[project]\nname = 'y'\n", encoding="utf-8")
    view = DataOrchestrator(alone, allowed_data_folders=(alone.parent,))
    assert view.locate_dataset_file("tpl", "A", {}) is None
    assert "../data/a.tsv" in view.no_file_reason("tpl", "A") and "is not there" in view.no_file_reason("tpl", "A")


def test_a_sibling_folder_is_read_only_when_it_is_allowed(tmp_path):
    """D-1596: what marks the project is not a `pyproject.toml` but the folders the app is given; a sibling folder of the recipes is outside unless one of them holds it."""
    project = _world(tmp_path / "bare", with_pyproject=False)
    refused = DataOrchestrator(project / "recipes")
    assert refused.locate_dataset_file("tpl", "A", {}) is None
    assert "lies outside the folders the app may read data from" in refused.no_file_reason("tpl", "A") and "../data/a.tsv" in refused.no_file_reason("tpl", "A")
    allowed = DataOrchestrator(project / "recipes", allowed_data_folders=(project,))
    assert allowed.locate_dataset_file("tpl", "A", {}) is not None


def test_a_url_is_refused_and_a_path_outside_the_allowed_folders_is_refused_too(tmp_path):
    project = _world(tmp_path / "proj")
    (tmp_path / "secret.tsv").write_text("x\n", encoding="utf-8")
    os.symlink(tmp_path, project / "data" / "up")
    absolute = (project / "data" / "a.tsv").resolve()
    listing = example_data_file_of(project / "recipes" / "tpl.yaml")
    listing.write_text("recipe_id: tpl\ntables:\n  A:\n    path: ../data/a.tsv\n  B:\n    path: ../../secret.tsv\n  C:\n    path: " + str(absolute) + "\n  D:\n    path: ~/x.tsv\n"
                       "  E:\n    path: https://example.org/a.tsv\n  F:\n    path: ../data/up/secret.tsv\n  G:\n    path: ../data/../data/a.tsv\n", encoding="utf-8")
    entries = read_example_data(listing, "tpl", allowed=(project,)).entries
    assert [t for t, e in entries.items() if e.usable] == ["A", "C", "G"]
    assert "does not download" in entries["E"].problem
    assert "lies outside" in entries["D"].problem        # `~/x.tsv` leads to the home folder, which is not allowed here
    assert "lies outside" in entries["B"].problem and "../../secret.tsv" in entries["B"].problem      # `..` out of the allowed folder
    assert "lies outside" in entries["F"].problem        # a link inside the project that leads out: judged where it really ends
    assert entries["B"].path is None


def test_an_absolute_path_is_read_through_home_orchestrator(tmp_path):
    project = _world(tmp_path / "proj")
    listing = example_data_file_of(project / "recipes" / "tpl.yaml")
    listing.write_text(f"recipe_id: tpl\ntables:\n  A:\n    path: {(project / 'data' / 'a.tsv').resolve()}\n", encoding="utf-8")
    found = DataOrchestrator(project / "recipes", allowed_data_folders=(project,)).locate_dataset_file("tpl", "A", {})
    assert found is not None and os.path.realpath(found) == os.path.realpath(project / "data" / "a.tsv")


def test_a_home_folder_path_is_read_through_home_orchestrator(tmp_path, monkeypatch):
    """PROVISIONAL (D-1225): `~` is the user's home folder; it is read only when that folder is allowed (D-1596)."""
    project = _world(tmp_path / "proj")
    monkeypatch.setenv("HOME", str(tmp_path / "proj" / "data"))
    listing = example_data_file_of(project / "recipes" / "tpl.yaml")
    listing.write_text("recipe_id: tpl\ntables:\n  A:\n    path: ~/a.tsv\n", encoding="utf-8")
    found = DataOrchestrator(project / "recipes", allowed_data_folders=(project,)).locate_dataset_file("tpl", "A", {})
    assert found is not None and os.path.realpath(found) == os.path.realpath(project / "data" / "a.tsv")


def test_a_url_waits_with_one_plain_sentence_and_is_not_downloaded(tmp_path):
    project = _world(tmp_path / "proj")
    listing = example_data_file_of(project / "recipes" / "tpl.yaml")
    listing.write_text("recipe_id: tpl\ntables:\n  A:\n    path: https://example.org/a.tsv\n", encoding="utf-8")
    view = DataOrchestrator(project / "recipes")
    assert view.locate_dataset_file("tpl", "A", {}) is None
    assert "does not download" in view.no_file_reason("tpl", "A")


def test_a_copy_records_its_original_path_from_the_project_root(tmp_path, monkeypatch):
    """The register's `original_path` names the file from the project root (when it is inside), not as the recipe wrote it (`../data/a.tsv` says nothing without the recipe's folder)."""
    project = _world(tmp_path / "proj")
    monkeypatch.chdir(project)      # the folder the app runs from
    view = DataOrchestrator(project / "recipes", intake_dir=tmp_path / "intake")
    taken = edu.take_example_data(view, "tpl")
    assert not taken.not_imported and set(taken.imported) == {"A"}
    assert taken.imported["A"].original_path == "data/a.tsv"
    assert view.example_data_of("tpl").entries["A"].text == "../data/a.tsv"


def test_the_pipeline_data_file_keeps_its_paths_relative_to_the_project_root(tmp_path):
    """D-1148 names the example-data file of a template only: a pipeline's file (W6) is read from the project root, wherever the file lies."""
    project = _world(tmp_path / "proj")
    pipeline = project / "handoff" / "pipeline.yaml"
    pipeline.parent.mkdir()
    pipeline.write_text("recipe_id: tpl\ntables:\n  A:\n    path: data/a.tsv\n", encoding="utf-8")
    view = DataOrchestrator(project / "recipes", pipeline_data=pipeline, example_base=project, allowed_data_folders=(project,))
    read = view.pipeline_data_of("tpl")
    assert read.entries["A"].usable and os.path.realpath(read.entries["A"].path) == os.path.realpath(project / "data" / "a.tsv")
    assert not yaml.safe_load(pipeline.read_text())["tables"]["A"]["path"].startswith("..")
