"""create_test_deployment.py writes `users: one` (a test deployment is single-user; D-1157, D-1300) and says so in --help."""
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "assets" / "scripts" / "create_test_deployment.py"


def test_help_says_users_one():
    out = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, check=True).stdout
    assert "users: one" in out


def test_the_written_file_says_users_one_and_is_judged_one_user(tmp_path):
    subprocess.run([sys.executable, str(SCRIPT), "--data_analysis_recipe_id", "r", "--deployment_file", "x.yaml", "--description", "t"],
                   cwd=tmp_path, check=True, capture_output=True)
    deployment = yaml.safe_load((tmp_path / "testing" / "deployments" / "x.yaml").read_text(encoding="utf-8"))
    assert deployment["users"] == "one"
    from app.shared.helper_deployment import effective_users
    assert effective_users(deployment["users"]) == "one"
