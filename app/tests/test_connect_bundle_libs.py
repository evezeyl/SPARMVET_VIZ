"""The Posit Connect bundle holds every library of `libs/`: the wheels built, the list the script checks and `requirements-connect.txt` (what Connect installs).

A library left out of one of them is missing on the server, and the app fails there only when it imports it (`test_lab` when TEST_LAB is on).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_connect_bundle_libs.py -q
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (ROOT / "assets" / "scripts" / "bundle_connect.sh").read_text(encoding="utf-8")


def _libraries() -> set:
    found = {p.parent.name for p in (ROOT / "libs").glob("*/pyproject.toml")}
    assert "utils" in found, "the folder of the libraries is not the one looked in"
    return found


def test_the_script_builds_a_wheel_of_every_library():
    command = re.search(r"pip wheel((?:\s*\\\n\s*\S+)+)", SCRIPT).group(1)
    assert set(re.findall(r"libs/(\w+)", command)) == _libraries()


def test_the_script_checks_that_every_library_is_in_the_requirements():
    listed = re.search(r"^for lib in (.+); do$", SCRIPT, re.MULTILINE).group(1).split()
    assert set(listed) == _libraries() | {"app"}


def test_the_requirements_install_every_library():
    lines = (ROOT / "requirements-connect.txt").read_text(encoding="utf-8").splitlines()
    missing = (_libraries() | {"app"}) - {line.strip() for line in lines}
    assert not missing
