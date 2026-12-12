"""pytest must keep only the temporary folders of failed tests of the last run (D-1249: /tmp is a RAM disk)."""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _opts():
    with open(ROOT / "pyproject.toml", "rb") as f:
        return tomllib.load(f)["tool"]["pytest"]["ini_options"]


def test_retention_policy_is_failed():
    assert _opts().get("tmp_path_retention_policy") == "failed"


def test_retention_count_is_one():
    assert _opts().get("tmp_path_retention_count") == 1
