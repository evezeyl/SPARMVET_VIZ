"""Keeps the Quarto version of the docs-pages workflow equal to the one the app ships (release/quarto.toml).

Run: ./.venv/bin/python -m pytest app/tests/test_docs_pages_quarto_pin.py -q
"""

import tomllib
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
QUARTO_TOML = REPO_ROOT / "release" / "quarto.toml"
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "docs-pages.yml"
SETUP_ACTION_PREFIX = "quarto-dev/quarto-actions/setup"


def _shipped_version() -> str:
    with QUARTO_TOML.open("rb") as handle:
        return tomllib.load(handle)["version"]


def _setup_steps() -> list[dict]:
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]
    return [s for s in steps if str(s.get("uses", "")).startswith(SETUP_ACTION_PREFIX)]


def test_build_job_has_one_quarto_setup_step():
    steps = _setup_steps()
    assert len(steps) == 1, f"expected one {SETUP_ACTION_PREFIX} step in jobs.build.steps, found {len(steps)}"


def test_quarto_setup_step_pins_the_shipped_version():
    steps = _setup_steps()
    assert len(steps) == 1, "the Quarto setup step is missing or duplicated"
    pinned = (steps[0].get("with") or {}).get("version")
    assert isinstance(pinned, str), f"with.version must be a string, got {pinned!r}"
    assert pinned == _shipped_version()
