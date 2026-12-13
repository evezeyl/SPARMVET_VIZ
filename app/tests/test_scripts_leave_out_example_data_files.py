"""The scripts that walk a folder of recipes leave the example-data files (`<id>.data.yaml`, D-1022) out, as every discovery of the app does (W4b review F4).

What the design expects: an example-data file lies next to its template, is NOT a recipe, and no migration, listing or audit script reads, lists, rewrites or reports it. Each test puts a
template and its example-data file in one folder, runs the script over the folder and checks that the example-data file is never named and never changed (bytes and modification time).
One shared helper decides it (`utils.example_data.is_example_data_file`); a test that fails when the helper is not used in a script is the check that the exclusion is not forgotten.

Mutation: removing the `is_example_data_file` test from a script makes its test below fail (done once per script by the builder of the fix; the list is in `tmpAI/reports/w4b_fixes.md`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_scripts_leave_out_example_data_files.py -q
"""
from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = "3_test_no_joins"
DATA_TEXT = (ROOT / "testing" / "recipes" / f"{TEMPLATE}.data.yaml").read_text(encoding="utf-8") + "\njoin_manifests: x\n"      # one line an old-key migration would rewrite  # audit:allow-old-word


def _load(relative: str):
    path = ROOT / relative
    spec = importlib.util.spec_from_file_location("w4b_" + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def folder(tmp_path):
    """A folder with a template and its example-data file (the data file holds a line of an old key, so a script that read it as a recipe would rewrite it)."""
    base = tmp_path / "config" / "data_analysis_recipes"
    base.mkdir(parents=True)
    shutil.copy(ROOT / "testing" / "recipes" / f"{TEMPLATE}.yaml", base / f"{TEMPLATE}.yaml")
    data = base / f"{TEMPLATE}.data.yaml"
    data.write_text(DATA_TEXT, encoding="utf-8")
    os.utime(data, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    return SimpleNamespace(root=tmp_path, base=base, data=data, stamp=(DATA_TEXT.encode(), os.stat(data).st_mtime_ns))


def _untouched(folder) -> bool:
    return (folder.data.read_bytes(), os.stat(folder.data).st_mtime_ns) == folder.stamp


def test_the_big_move_dry_run_does_not_list_an_example_data_file(folder):
    module = _load("assets/scripts/dry_run_big_move.py")
    names = [p.name for p, _kind in module.recipe_files(folder.root)]
    assert f"{TEMPLATE}.yaml" in names and not any(n.endswith(".data.yaml") for n in names)


def test_the_plot_spec_migration_does_not_find_an_example_data_file(folder):
    module = _load("assets/scripts/migrate_plot_specs.py")
    names = [p.name for p in module._find_plot_yamls([folder.base])]
    assert f"{TEMPLATE}.yaml" in names and not any(n.endswith(".data.yaml") for n in names)


def test_the_data_analysis_recipe_migration_does_not_find_an_example_data_file(folder):
    module = _load("scripts/migrate_data_analysis_recipes.py")
    names = [p.name for p in module._find_yaml_files([str(folder.base)])]
    assert f"{TEMPLATE}.yaml" in names and not any(n.endswith(".data.yaml") for n in names)


def test_the_config_vocabulary_migration_does_not_rewrite_an_example_data_file(folder, capsys):
    module = _load("assets/scripts/migrate_config_vocabulary.py")
    module.run(SimpleNamespace(recipes=str(folder.base), sessions=None, gallery=None, apply=True))
    assert ".data.yaml" not in capsys.readouterr().out and _untouched(folder)


def test_the_recipe_format_migration_does_not_read_an_example_data_file(folder, monkeypatch):
    """The migrations of the format accept the file only when it looks like a recipe, and a data file passes their reading without a change today, so the path each migration is handed is
    recorded (the migrations themselves are the collaborators of the script and are replaced by a recorder)."""
    module = _load("assets/scripts/migrate_recipe_format.py")
    seen: list[str] = []

    def recorder(path, **_kwargs):
        seen.append(Path(path).name)
        return SimpleNamespace(lines=[], changed_files=[])

    monkeypatch.setattr(module, "migrate_recipe_file", recorder)
    monkeypatch.setattr(module, "migrate_contracts", recorder)
    monkeypatch.setattr(module, "migrate_strict_form", recorder)
    for run in ("A", "C", "D"):
        module.main([str(folder.base), "--run", run])
    assert f"{TEMPLATE}.yaml" in seen and not any(name.endswith(".data.yaml") for name in seen) and _untouched(folder)


def test_the_missing_values_declaration_does_not_read_an_example_data_file(folder, monkeypatch):
    module = _load("assets/scripts/declare_missing_values.py")
    seen: list[str] = []
    monkeypatch.setattr(module, "declare", lambda files, root, apply=False: seen.extend(Path(f).name for f in files) or [])
    module.main([str(folder.base), "--root", str(folder.root)])
    assert f"{TEMPLATE}.yaml" in seen and not any(name.endswith(".data.yaml") for name in seen) and _untouched(folder)


def test_the_engine_keys_migration_does_not_report_or_rewrite_an_example_data_file(folder):
    from utils import engine_keys_migration as ekm
    result = ekm.migrate([folder.base])
    assert not any(".data.yaml" in line for line in ekm.format_events(result)) and folder.data not in result.texts and _untouched(folder)


def test_the_contract_migration_does_not_count_an_example_data_file_as_an_include(folder):
    from utils import contract_migration as cm
    fragment = folder.base / TEMPLATE / "fragment.yaml"
    fragment.parent.mkdir(parents=True, exist_ok=True)
    fragment.write_text("steps: []\n", encoding="utf-8")
    folder.data.write_text(DATA_TEXT + f"note: !include {TEMPLATE}/fragment.yaml\n", encoding="utf-8")
    assert not cm._still_included(fragment, folder.base / f"{TEMPLATE}.yaml", cm._Files())
