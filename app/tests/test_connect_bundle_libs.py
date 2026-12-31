"""The Posit Connect bundle holds every library of `libs/`: the wheels built (the list of release/profile.toml) and `requirements-connect.txt` (what Connect installs).

A library left out of one of them is missing on the server, and the app fails there only when it imports it (`test_lab` when TEST_LAB is on).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_connect_bundle_libs.py -q
"""
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _libraries() -> set:
    found = {p.parent.name for p in (ROOT / "libs").glob("*/pyproject.toml")}
    assert "utils" in found, "the folder of the libraries is not the one looked in"
    return found


def test_a_wheel_is_built_of_every_library():
    assert set(tomllib.loads((ROOT / "release" / "profile.toml").read_text(encoding="utf-8"))["release"]["libs"]) == _libraries()


def test_the_requirements_install_every_library():
    lines = (ROOT / "requirements-connect.txt").read_text(encoding="utf-8").splitlines()
    missing = (_libraries() | {"app"}) - {line.strip() for line in lines}
    assert not missing
