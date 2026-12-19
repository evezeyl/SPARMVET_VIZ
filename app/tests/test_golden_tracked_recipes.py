"""The recorder's default list holds only the recipes that git tracks (S0b fix): a private recipe (untracked or git-excluded) is never drawn or recorded.

A throwaway git repository in `tmp_path` holds one tracked recipe, one untracked, one git-excluded and an example-data file. One line says how many were skipped, never their names.
"""
import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load_script():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gb = _load_script()


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    folder = tmp_path / "recipes"
    folder.mkdir()
    for name in ("shipped", "private_unstaged", "private_excluded"):
        (folder / f"{name}.yaml").write_text("id: x\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    (tmp_path / ".git" / "info" / "exclude").write_text("private_excluded.yaml\n", encoding="utf-8")
    _git(tmp_path, "add", "--", "recipes/shipped.yaml")
    _git(tmp_path, "commit", "-q", "-m", "x")
    return folder


def test_only_tracked_recipes_are_listed_and_the_number_skipped_is_said(repo, capsys):
    assert gb.recipe_ids(repo) == ["shipped"]
    said = capsys.readouterr().out
    assert "2 recipe file(s)" in said
    assert "private_unstaged" not in said and "private_excluded" not in said          # the names are never printed


def test_nothing_is_said_when_nothing_is_skipped(repo, capsys):
    (repo / "private_unstaged.yaml").unlink()
    (repo / "private_excluded.yaml").unlink()
    assert gb.recipe_ids(repo) == ["shipped"]
    assert capsys.readouterr().out == ""


def test_a_folder_outside_git_stops_and_asks_for_names(tmp_path):
    (tmp_path / "a.yaml").write_text("id: a\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="--recipe-ids"):
        gb.recipe_ids(tmp_path)


def test_an_explicit_recipe_name_still_works(repo, monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(gb, "build", lambda folder, ids, with_plots, with_reads=True: seen.update(ids=ids) or {"recipes": {}})
    monkeypatch.setattr("sys.argv", ["golden_baseline.py", "--recipes-dir", str(repo), "--recipe-ids", "private_unstaged", "--out", str(tmp_path / "o.json")])
    assert gb.main() == 0
    assert seen["ids"] == ["private_unstaged"]
