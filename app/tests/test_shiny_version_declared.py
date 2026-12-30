"""Every place that declares Shiny asks for the version the app was tested with, and for no other.

# @deps
# consumes: app/pyproject.toml, pyproject.toml, uv.lock, requirements-connect.txt
# @end_deps

Why it matters: `app/modules/stale_outputs.py` (no value that is out of date is sent to the page) and `app/shared/upload_limit.py` (a file that is too large is refused before it is sent) use
inner parts of Shiny that may change in any release. With a wide range an installation got another Shiny, and these guards could stop working without a word.

To move to another version: change it in every place this test names, run `uv lock`, then the tests of the two files (`test_no_stale_output.py`, `test_upload_limit.py`) and the browser tests.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shiny_version_declared.py -q
"""
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.version import Version

REPO = Path(__file__).resolve().parents[2]
LOCK = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
LOCKED = Version(next(p["version"] for p in LOCK["package"] if p["name"] == "shiny"))


def _declarations() -> dict:
    """{where: requirement} of every line that asks for Shiny: the pyproject files of the app and the libraries, the constraints of uv, and the list Posit Connect installs from."""
    found = {}
    for path in [REPO / "pyproject.toml", REPO / "app/pyproject.toml", *sorted((REPO / "libs").glob("*/pyproject.toml"))]:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        project = data.get("project", {})
        lists = {"dependencies": project.get("dependencies", []), "constraints": data.get("tool", {}).get("uv", {}).get("constraint-dependencies", []),
                 **project.get("optional-dependencies", {})}
        found |= {f"{path.relative_to(REPO)} ({key})": Requirement(line) for key, lines in lists.items() for line in lines if Requirement(line).name == "shiny"}
    lines = [line.split("#")[0].strip() for line in (REPO / "requirements-connect.txt").read_text(encoding="utf-8").splitlines()]
    found |= {"requirements-connect.txt": Requirement(line) for line in lines if line.startswith("shiny") and Requirement(line).name == "shiny"}
    return found


def test_the_places_that_declare_shiny_are_found():
    assert {"pyproject.toml (dependencies)", "pyproject.toml (constraints)", "app/pyproject.toml (dependencies)", "requirements-connect.txt"} <= set(_declarations())


@pytest.mark.parametrize("where", sorted(_declarations()))
def test_the_declared_version_is_the_locked_one_and_no_other(where):
    asked = _declarations()[where].specifier
    major, minor, patch = LOCKED.release
    assert asked.contains(LOCKED), f"{where} asks for shiny{asked}, the lock holds {LOCKED}"
    others = [f"{major}.{minor}.{patch + 1}", f"{major}.{minor + 1}.0", f"{major + 1}.0.0", f"{major}.{minor - 1}.0", f"{major}.0.0"]
    assert [v for v in others if asked.contains(v)] == [], f"{where} asks for shiny{asked}: versions the app was not tested with are allowed"


def test_these_tests_run_with_the_locked_version():
    assert Version(version("shiny")) == LOCKED
