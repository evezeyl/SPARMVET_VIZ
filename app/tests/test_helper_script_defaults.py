"""Defaults and examples of helper scripts in `assets/scripts/` that had gone wrong."""
import ast
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "assets" / "scripts"


def _help(script: str) -> str:
    return subprocess.run([sys.executable, str(SCRIPTS / script), "--help"], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout


def test_app_features_choices_of_a_test_deployment_are_the_files():
    listed = re.search(r"--app-features \{([^}]*)\}", _help("create_test_deployment.py")).group(1)
    assert sorted(listed.split(",")) == sorted(p.stem for p in (REPO / "config" / "app_features").glob("*.yaml"))


def test_the_input_file_of_the_scaffold_example_exists():
    doc = ast.get_docstring(ast.parse((SCRIPTS / "SF_create_data_analysis_recipe.py").read_text(encoding="utf-8")))
    named = re.findall(r"--data\s+(\S+)", doc)
    assert named
    assert [path for path in named if not (REPO / path).is_file()] == []


def test_figshare_stage_1_writes_its_tables_under_tmp_unless_a_folder_is_named(tmp_path):
    csv_dir = REPO / "testing" / "data" / "figshare.21737288" / "csv"
    subprocess.run([sys.executable, str(SCRIPTS / "figshare_triple_integration.py"), "--csv-dir", str(csv_dir)],
                   cwd=tmp_path, check=True, capture_output=True)
    written = sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*.tsv"))
    assert written == [f"tmp/integration/{name}.tsv"
                       for name in ("fg_genotypes", "fg_metadata", "fg_phenotypes", "figshare_join_check")]
