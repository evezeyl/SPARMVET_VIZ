"""Every library the app can import, with any flag on, is in every shipped list: the release profile (zips and container image) and the Posit Connect bundle, and what it needs
is in the lock and in the Connect requirements. TEST_LAB is offered per deployment (D-1158, D-1185), so its library and its panels ship.

The imports are read from the source of `app/` and of the libraries it imports, whatever flag guards them. Posit Connect's wheel list: `test_connect_bundle_libs.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_shipped_libraries.py -q
"""
import ast
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LIBRARIES = {p.parent.name for p in (ROOT / "libs").glob("*/pyproject.toml")}


def _toml(path: str) -> dict:
    return tomllib.loads((ROOT / path).read_text(encoding="utf-8"))


def _imported(folder: Path) -> set:
    """The libraries imported by the source files of `folder` (tests left out), at any depth of the code."""
    found = set()
    for path in folder.rglob("*.py"):
        if "tests" in path.parts:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else []
            found |= {n.split(".")[0] for n in names} & LIBRARIES
    return found


def _needed() -> set:
    found, todo = set(), _imported(ROOT / "app")
    while todo:
        lib = todo.pop()
        found.add(lib)
        todo |= _imported(ROOT / "libs" / lib / "src") - found
    assert {"utils", "test_lab", "blueprint_arch"} <= found, "the imports of the app are not read"
    return found


def _name(requirement: str) -> str:
    return re.split(r"[<>=!~;\[ ]", requirement.strip(), maxsplit=1)[0].lower().replace("_", "-")


def _third_party() -> set:
    return {_name(d) for lib in _needed() for d in _toml(f"libs/{lib}/pyproject.toml")["project"]["dependencies"]} - {n.replace("_", "-") for n in LIBRARIES}


def test_the_release_profile_ships_every_library_the_app_can_import():
    assert not _needed() - set(_toml("release/profile.toml")["release"]["libs"])


def test_the_lock_of_the_release_holds_what_those_libraries_need():
    project = {_name(d) for d in _toml("pyproject.toml")["project"]["dependencies"]}
    locked = {p["name"] for p in _toml("uv.lock")["package"]}
    # the release installs the root project's dependencies (package = false): a need of a library that is not one of them is not installed
    assert not _third_party() - project
    assert not _third_party() - locked


# A need of a shipped library with no pin in requirements-connect.txt: the wheel still asks for it, so it is installed, in whatever version is current.
UNPINNED_ON_CONNECT = {"scikit-misc"}


def test_the_connect_requirements_hold_what_those_libraries_need():
    listed = {_name(line) for line in (ROOT / "requirements-connect.txt").read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")}
    assert _third_party() - listed == UNPINNED_ON_CONNECT


def test_the_release_holds_the_panels_test_lab_opens_with():
    excluded = next(c for c in _toml("release/profile.toml")["copy"] if c["src"] == "config/ui")["exclude"]
    assert not [name for name in excluded if name.startswith("testlab")]
