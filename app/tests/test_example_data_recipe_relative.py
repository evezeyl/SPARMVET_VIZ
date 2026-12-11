"""HOME reads the paths of an example-data file from the recipe's own folder (slice BP-S15a; D-1148, D-1156; spec check PA01).

What the design expects (each point is a test below; stated before the run, D-0561):
- the paths of a template's example-data file start at the folder of the recipe (D-1148) and may go up to a parent folder inside the project (D-1156); the shipped data stays
  in `testing/data`;
- the shipped example-data files were rewritten to recipe-relative paths that point to the SAME files: the absolute path of every listed file is the one it had before the
  change (`app/tests/golden/example_data_resolved.json`, recorded from the project-root-relative files before the change; compared through the reader and through HOME's
  orchestrator);
- a recipe folder that moves together with its data (a copy of the project tree somewhere else) still finds its data through its `../` paths; moved alone it names the
  missing file and waits (D-0764);
- a path that leaves the project, an absolute path, a home folder, a URL and a link that leaves the project are refused for their table only, in plain words;
- the origin recorded for a copy of an example file is a path from the PROJECT ROOT (`original_path`), so it names the file whatever folder the recipe is in;
- a pipeline's data file (D-1148 does not name it) keeps its paths relative to the project root.

Mutation index (each was made once and the named test failed; the report of BP-S15a lists the runs, tmpAI/reports/bp_s15a_builder.md):
  R1 `read_example_data` resolves a path against the project root, as before D-1148      -> test_every_shipped_example_data_file_resolves_to_the_same_files_as_before
  R2 `project_problems` is not asked (a `..` path is read wherever it goes)               -> test_a_path_that_leaves_the_project_is_refused_for_its_table_only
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


def test_every_shipped_example_data_file_resolves_to_the_same_files_as_before():
    """The record was made from the files as they were before D-1148 (paths relative to the project root, resolved against it): every table of every file still resolves to
    the same file, now through the folder of the recipe."""
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    checked = 0
    for rel, record in golden.items():
        file = ROOT / rel
        read = read_example_data(file, record["recipe_id"], None, project=ROOT)
        assert not read.problems, (rel, read.problems)
        assert set(read.entries) == set(record["tables"]), rel
        for table, expected in record["tables"].items():
            entry = read.entries[table]
            assert entry.usable, (rel, table, entry.problem)
            assert os.path.realpath(entry.path) == os.path.realpath(ROOT / expected), (rel, table, entry.path, expected)
            assert entry.from_project == expected, (rel, table)
            checked += 1
    assert checked == 111


def test_home_orchestrator_finds_the_same_files_for_the_shipped_templates():
    """The same record, through the code HOME uses (`DataOrchestrator.locate_dataset_file`, with the orchestrator's own example-data reader and no `example_base`)."""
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
    found = DataOrchestrator(moved / "recipes").locate_dataset_file("tpl", "A", {})
    assert found is not None and os.path.realpath(found) == os.path.realpath(moved / "data" / "a.tsv")


def test_a_recipe_folder_moved_alone_names_the_file_that_is_not_there(tmp_path):
    project = _world(tmp_path / "one")
    alone = tmp_path / "lonely" / "recipes"
    alone.parent.mkdir()
    shutil.copytree(project / "recipes", alone)
    (alone.parent / "pyproject.toml").write_text("[project]\nname = 'y'\n", encoding="utf-8")
    view = DataOrchestrator(alone)
    assert view.locate_dataset_file("tpl", "A", {}) is None
    assert "../data/a.tsv" in view.no_file_reason("tpl", "A") and "is not there" in view.no_file_reason("tpl", "A")


def test_a_project_with_no_pyproject_keeps_the_data_inside_the_recipe_folder(tmp_path):
    """With nothing that marks the project, the project is the recipe's own folder: a path to a sibling folder is refused, in plain words (D-1156)."""
    project = _world(tmp_path / "bare", with_pyproject=False)
    view = DataOrchestrator(project / "recipes")
    assert view.locate_dataset_file("tpl", "A", {}) is None
    assert "outside the project" in view.no_file_reason("tpl", "A")
    # the caller that knows the project names it
    assert DataOrchestrator(project / "recipes", example_base=project).locate_dataset_file("tpl", "A", {}) is not None


def test_a_path_that_leaves_the_project_is_refused_for_its_table_only(tmp_path):
    project = _world(tmp_path / "proj")
    (tmp_path / "secret.tsv").write_text("x\n", encoding="utf-8")
    os.symlink(tmp_path, project / "data" / "up")
    listing = example_data_file_of(project / "recipes" / "tpl.yaml")
    listing.write_text("recipe_id: tpl\ntables:\n  A:\n    path: ../data/a.tsv\n  B:\n    path: ../../secret.tsv\n  C:\n    path: /etc/passwd\n  D:\n    path: ~/x.tsv\n"
                       "  E:\n    path: https://example.org/a.tsv\n  F:\n    path: ../data/up/secret.tsv\n  G:\n    path: ../data/../data/a.tsv\n", encoding="utf-8")
    entries = read_example_data(listing, "tpl").entries
    assert [t for t, e in entries.items() if e.usable] == ["A", "G"]
    assert "outside the project" in entries["B"].problem and "outside the project" in entries["F"].problem
    assert "absolute" in entries["C"].problem and "home folder" in entries["D"].problem and "URL" in entries["E"].problem


def test_a_copy_records_its_original_path_from_the_project_root(tmp_path):
    """The register's `original_path` names the file from the project root, not as the recipe wrote it (`../data/a.tsv` says nothing without the recipe's folder)."""
    project = _world(tmp_path / "proj")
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
    view = DataOrchestrator(project / "recipes", pipeline_data=pipeline, example_base=project)
    read = view.pipeline_data_of("tpl")
    assert read.entries["A"].usable and os.path.realpath(read.entries["A"].path) == os.path.realpath(project / "data" / "a.tsv")
    assert not yaml.safe_load(pipeline.read_text())["tables"]["A"]["path"].startswith("..")
